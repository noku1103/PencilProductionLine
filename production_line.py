"""production_line.py - the production line state machine (the "brain").

The HMI only needs these methods:
    line.start()  line.stop()  line.reset()  line.snapshot()
    line.inject_fault("jam" | "overtemp")   (optional demo helper)

States: IDLE -> RUNNING -> STOPPED / FAULTED. A FAULTED machine can only be
restarted after reset().
"""
import logging
import math
import random
import threading
import time
from collections import Counter, deque
from datetime import datetime

import config
from influx_writer import InfluxWriter
from models import Defect, MachineState, Pencil
from quality_control import QualityControl
from stations import build_stations

log = logging.getLogger("line")


def _pick(options):
    values, weights = zip(*options)
    return random.choices(values, weights=weights, k=1)[0]


class ProductionLine:
    def __init__(self, writer=None, speed=1.0):
        self.stations = build_stations()
        self.qc = QualityControl()
        self.writer = writer if writer is not None else InfluxWriter()
        self.speed = speed

        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread = None
        self.events = deque(maxlen=200)
        self._reset_values()

    # ------------------------------------------------------------ internal helpers
    def _reset_values(self):
        with self._lock:
            self.state = MachineState.IDLE
            self.fault_message = None
            self.temperature = config.AMBIENT_TEMPERATURE_C
            self.produced = 0
            self.good = 0
            self.defective = 0
            self.defect_counts = Counter()
            self.production_time_s = 0.0
            self.current_station = None
            self.current_pencil = None
            self.last_defective = None
            self._serial = 0
            self._last_state_change = time.time()
            self._pending_fault = None
            self._temp_warned = False

    def _log(self, level, message):
        entry = {"time": datetime.now().strftime("%H:%M:%S"), "level": level, "message": message}
        self.events.append(entry)
        log.log({"INFO": logging.INFO, "WARNING": logging.WARNING,
                 "ERROR": logging.ERROR}.get(level, logging.INFO), message)

    def _set_state(self, state):
        self.state = state
        self._last_state_change = time.time()
        self._write_status()

    def _write_status(self):
        self.writer.write_machine_status(self.state, self.temperature, self.produced,
                                         self.good, self.defective, self.production_time_s)

    def _apply_idle_cooling(self):
        """Machine cools down exponentially while not running."""
        if self.state == MachineState.RUNNING:
            return
        elapsed = time.time() - self._last_state_change
        amb = config.AMBIENT_TEMPERATURE_C
        self.temperature = amb + (self.temperature - amb) * math.exp(
            -elapsed / config.COOLING_TIME_CONSTANT_S)
        self._last_state_change = time.time()

    def _new_pencil(self):
        self._serial += 1
        return Pencil(
            serial=self._serial,
            graphite_hardness=_pick(config.GRAPHITE_HARDNESS),
            eraser=_pick(config.ERASER_TYPES),
            body_pattern=_pick(config.BODY_PATTERNS),
            body_shape=_pick(config.BODY_SHAPES),
        )

    def _update_temperature(self):
        mean, std = config.HEATING_PER_STATION_C
        heat = random.gauss(mean, std)
        cooling = config.COOLING_RELAXATION * (self.temperature - config.AMBIENT_TEMPERATURE_C)
        self.temperature += heat - cooling

    def _check_machine_faults(self, station):
        """Return a fault message or None."""
        if self._pending_fault:
            msg, self._pending_fault = self._pending_fault, None
            return msg
        if self.temperature > config.OVERTEMP_LIMIT_C:
            return (f"Overtemperature at '{station.name}': {self.temperature:.1f} C "
                    f"(limit {config.OVERTEMP_LIMIT_C} C)")
        if random.random() < config.JAM_PROBABILITY:
            return f"Mechanical jam at '{station.name}'"
        return None

    # ------------------------------------------------------------ worker thread
    def _worker(self):
        while not self._stop_event.is_set():
            pencil = self._new_pencil()
            with self._lock:
                self.current_pencil = pencil
            if not self._build(pencil):
                break  # machine faulted
            time.sleep(0.05 / max(self.speed, 0.01))
        with self._lock:
            self.current_station = None

    def _build(self, pencil) -> bool:
        """Assemble one pencil. Returns False if the machine faulted."""
        t0 = time.time()
        for station in self.stations:
            with self._lock:
                self.current_station = station.name
            measurements = station.process(self.speed)

            with self._lock:
                self._update_temperature()
                if self.temperature > config.WARNING_TEMPERATURE_C and not self._temp_warned:
                    self._log("WARNING", f"High temperature: {self.temperature:.1f} C")
                    self._temp_warned = True
                elif self.temperature < config.WARNING_TEMPERATURE_C - 3:
                    self._temp_warned = False  # hysteresis: warn again only after cooling down
                fault = self._check_machine_faults(station)
                if fault:
                    pencil.status = "ABORTED"
                    self.production_time_s += time.time() - t0
                    self.fault_message = fault
                    self._log("ERROR", f"FAULT - {fault} (pencil #{pencil.serial} aborted)")
                    self.writer.write_pencil(pencil)
                    self._set_state(MachineState.FAULTED)
                    return False

            # quality control after every step
            pencil.measurements[station.name] = measurements
            defects = self.qc.inspect(station.name, measurements)
            if defects:
                with self._lock:
                    self._mark_defective(pencil, defects, time.time() - t0)
                return True
            pencil.completed_stations.append(station.name)

        with self._lock:
            pencil.status = "GOOD"
            self.produced += 1
            self.good += 1
            self.production_time_s += time.time() - t0
            self._log("INFO", f"Pencil #{pencil.serial} OK  [{pencil.variant}]")
            self.writer.write_pencil(pencil)
            self._write_status()
        return True

    def _mark_defective(self, pencil, defects, duration):
        pencil.status = "DEFECTIVE"
        pencil.defects = defects
        self.produced += 1
        self.defective += 1
        self.production_time_s += duration
        self.last_defective = pencil.to_dict()
        for d in defects:
            self.defect_counts[d.code] += 1
            self._log("WARNING", f"Pencil #{pencil.serial} DEFECTIVE at '{d.station}': {d.reason}")
        self.writer.write_pencil(pencil)
        self._write_status()

    # ------------------------------------------------------------ HMI commands
    def start(self) -> bool:
        with self._lock:
            if self.state == MachineState.RUNNING:
                return False
            if self.state == MachineState.FAULTED:
                self._log("WARNING", "Cannot start: machine is FAULTED. Press RESET first.")
                return False
            self._apply_idle_cooling()
        if self._thread and self._thread.is_alive():
            self._thread.join()
        with self._lock:
            self._stop_event.clear()
            self._set_state(MachineState.RUNNING)
            self._log("INFO", "Production started")
        self._thread = threading.Thread(target=self._worker, daemon=True, name="line-worker")
        self._thread.start()
        return True

    def stop(self) -> bool:
        """Stop after the pencil currently in production is finished."""
        with self._lock:
            if self.state != MachineState.RUNNING:
                return False
            self._stop_event.set()
            self._set_state(MachineState.STOPPED)
            self._log("INFO", "Production stopped (finishing current pencil)")
        return True

    def reset(self) -> bool:
        """Clear fault and counters. Not allowed while running."""
        with self._lock:
            if self.state == MachineState.RUNNING:
                self._log("WARNING", "Cannot reset while RUNNING. Press STOP first.")
                return False
        if self._thread and self._thread.is_alive():
            self._thread.join()
        was_faulted = self.fault_message is not None
        self._reset_values()
        with self._lock:
            self._log("INFO", "Machine reset" + (" - fault cleared" if was_faulted else ""))
            self._write_status()
        return True

    def inject_fault(self, kind="jam"):
        """Demo helper: force a fault during the next station cycle."""
        with self._lock:
            if kind == "overtemp":
                self.temperature = config.OVERTEMP_LIMIT_C + 1
            else:
                self._pending_fault = "Mechanical jam (injected for demo)"

    # ------------------------------------------------------------ data for HMI
    def snapshot(self) -> dict:
        with self._lock:
            self._apply_idle_cooling()
            rate = (self.defective / self.produced * 100) if self.produced else 0.0
            return {
                "state": self.state.value,
                "fault_message": self.fault_message,
                "temperature": round(self.temperature, 1),
                "current_station": self.current_station,
                "current_product": self.current_pencil.to_dict() if self.current_pencil else None,
                "produced": self.produced,
                "good": self.good,
                "defective": self.defective,
                "defect_rate_pct": round(rate, 1),
                "defect_breakdown": dict(self.defect_counts),
                "last_defective": self.last_defective,
                "production_time_s": round(self.production_time_s, 1),
                "events": list(self.events)[-20:],
            }
