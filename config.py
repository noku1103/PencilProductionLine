"""config.py - central settings for the pencil production line simulation.

Change values here to tune the simulation without touching the logic.
"""

# ---------------------------------------------------------------- product variants
# (value, weight) - the standard variant gets the highest weight
GRAPHITE_HARDNESS = [("HB", 50), ("2B", 10), ("3B", 8), ("4B", 7),
                     ("2H", 10), ("3H", 8), ("4H", 7)]
ERASER_TYPES = [("rectangular", 40), ("classic pink", 20), ("white cylindrical", 15),
                ("yellow sun", 10), ("black wedge", 10), ("red flower", 5)]
BODY_PATTERNS = [("yellow plain", 40), ("red polka dot", 15), ("black zigzag", 15),
                 ("purple vertical lines", 15), ("blue stars", 15)]
BODY_SHAPES = [("hexagonal", 55), ("round", 20), ("triangular", 15), ("rectangular", 10)]

# ---------------------------------------------------------------- station timing
# Seconds per station at speed factor 1.0 (a speed of 10 makes everything 10x faster)
CYCLE_TIMES_S = {
    "Graphite Core Preparation": 1.0,
    "Pencil Body Assembly": 1.5,
    "Pencil Shaping": 1.2,
    "Eraser & Holder Installation": 1.3,
}

# ---------------------------------------------------------------- machine behaviour
AMBIENT_TEMPERATURE_C = 22.0
WARNING_TEMPERATURE_C = 60.0       # logged as a warning
OVERTEMP_LIMIT_C = 70.0            # machine FAULTS above this
HEATING_PER_STATION_C = (0.7, 0.3) # (mean, std) of heat added per station cycle
COOLING_RELAXATION = 0.02          # how quickly the machine cools while running
COOLING_TIME_CONSTANT_S = 120.0    # cooling time constant while stopped/idle
JAM_PROBABILITY = 0.002            # chance per station cycle of a mechanical jam

# Multiplies the measurement noise. 1.0 = about 1-3 % defects, 2.0 = many more defects.
NOISE_FACTOR = 1.0

# ---------------------------------------------------------------- InfluxDB (env overrides)
import os

INFLUX_ENABLED = os.getenv("INFLUX_ENABLED", "true").lower() == "true"
INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "pencil-line-dev-token")
INFLUX_ORG = os.getenv("INFLUX_ORG", "srh")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "pencil_line")
