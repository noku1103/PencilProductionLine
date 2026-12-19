"""influx_writer.py - sends production data to InfluxDB (for Grafana).

If InfluxDB is not reachable the simulation keeps running; the writer just
logs one warning and disables itself, so you can develop without Docker.

Measurements written:
  machine_status : state, state_code, temperature, produced, good, defective, production_time_s
  pencil         : one point per finished pencil (status, defect reason, variant tags)
"""
import logging

import config
from models import STATE_CODES

log = logging.getLogger("influx")


class InfluxWriter:
    def __init__(self, enabled=None):
        self.enabled = config.INFLUX_ENABLED if enabled is None else enabled
        self._client = None
        self._write_api = None
        self._Point = None
        if self.enabled:
            self._connect()

    def _connect(self):
        try:
            from influxdb_client import InfluxDBClient, Point
            from influxdb_client.client.write_api import SYNCHRONOUS
            self._Point = Point
            self._client = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN,
                                          org=config.INFLUX_ORG, timeout=2000)
            buckets_api = self._client.buckets_api()
            if buckets_api.find_bucket_by_name(config.INFLUX_BUCKET) is None:
                buckets_api.create_bucket(bucket_name=config.INFLUX_BUCKET,
                                           org=config.INFLUX_ORG)
                log.info("Created InfluxDB bucket %s", config.INFLUX_BUCKET)
            self._write_api = self._client.write_api(write_options=SYNCHRONOUS)
            log.info("InfluxDB writer ready (%s)", config.INFLUX_URL)
        except Exception as exc:  # library missing or bad config
            log.warning("InfluxDB disabled: %s", exc)
            self.enabled = False

    def _write(self, point):
        if not self.enabled:
            return
        try:
            self._write_api.write(bucket=config.INFLUX_BUCKET, org=config.INFLUX_ORG, record=point)
        except Exception as exc:
            log.warning("InfluxDB write failed, disabling writer: %s", exc)
            self.enabled = False

    def write_machine_status(self, state, temperature, produced, good, defective, production_time_s):
        if not self.enabled:
            return
        point = (self._Point("machine_status")
                 .tag("machine", "pencil_line_1")
                 .field("state", state.value)
                 .field("state_code", STATE_CODES[state])
                 .field("temperature", float(temperature))
                 .field("produced", int(produced))
                 .field("good", int(good))
                 .field("defective", int(defective))
                 .field("production_time_s", float(production_time_s)))
        self._write(point)

    def write_pencil(self, pencil):
        if not self.enabled:
            return
        reason = "; ".join(d.code for d in pencil.defects) or "none"
        point = (self._Point("pencil")
                 .tag("machine", "pencil_line_1")
                 .tag("status", pencil.status)
                 .tag("graphite_hardness", pencil.graphite_hardness)
                 .tag("eraser", pencil.eraser)
                 .tag("body_pattern", pencil.body_pattern)
                 .tag("body_shape", pencil.body_shape)
                 .field("serial", pencil.serial)
                 .field("defect_codes", reason)
                 .field("is_defective", 1 if pencil.status == "DEFECTIVE" else 0))
        self._write(point)

    def close(self):
        if self._client:
            self._client.close()
