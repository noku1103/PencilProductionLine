"""models.py - data structures shared by all modules."""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum


class MachineState(str, Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    STOPPED = "STOPPED"
    FAULTED = "FAULTED"


# Numeric codes are handy for Grafana state timelines / value mappings
STATE_CODES = {
    MachineState.IDLE: 0,
    MachineState.RUNNING: 1,
    MachineState.STOPPED: 2,
    MachineState.FAULTED: 3,
}


@dataclass
class Defect:
    """Why a pencil was rejected."""
    station: str
    code: str          # e.g. CORE_DIAMETER_MM_HIGH
    parameter: str
    value: float
    reason: str        # human readable explanation shown in the HMI / report

    def to_dict(self):
        return asdict(self)


@dataclass
class Pencil:
    serial: int
    graphite_hardness: str
    eraser: str
    body_pattern: str
    body_shape: str
    measurements: dict = field(default_factory=dict)   # station -> {parameter: value}
    completed_stations: list = field(default_factory=list)
    defects: list = field(default_factory=list)
    status: str = "IN_PROGRESS"                        # GOOD | DEFECTIVE | ABORTED
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def variant(self) -> str:
        return (f"{self.graphite_hardness} | {self.eraser} eraser | "
                f"{self.body_pattern} | {self.body_shape} body")

    def to_dict(self):
        return {
            "serial": self.serial,
            "variant": self.variant,
            "graphite_hardness": self.graphite_hardness,
            "eraser": self.eraser,
            "body_pattern": self.body_pattern,
            "body_shape": self.body_shape,
            "status": self.status,
            "completed_stations": list(self.completed_stations),
            "defects": [d.to_dict() for d in self.defects],
        }
