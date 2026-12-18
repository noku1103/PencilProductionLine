"""stations.py - the four assembly stations of the pencil line.

Each station simulates its process (a delay) and returns simulated sensor
measurements. Quality control (quality_control.py) judges those measurements.
"""
import random
import time

import config


class Station:
    name = "Station"
    # parameter -> (nominal value, standard deviation, physical min, physical max)
    # The physical limits stop impossible values (e.g. paint coverage above 100 %).
    spec: dict = {}

    def process(self, speed: float = 1.0) -> dict:
        """Run the station and return the measured values."""
        time.sleep(config.CYCLE_TIMES_S[self.name] / max(speed, 0.01))
        result = {}
        for param, (nominal, sigma, phys_min, phys_max) in self.spec.items():
            value = random.gauss(nominal, sigma * config.NOISE_FACTOR)
            result[param] = round(min(max(value, phys_min), phys_max), 3)
        return result


class GraphiteCorePreparation(Station):
    """Step 1: prepare the graphite core."""
    name = "Graphite Core Preparation"
    spec = {
        "core_diameter_mm": (2.00, 0.030, 0.0, 1e9),
        "core_length_mm": (175.0, 0.25, 0.0, 1e9),
        "core_straightness_mm": (0.10, 0.045, 0.0, 1e9),
    }


class PencilBodyAssembly(Station):
    """Step 2: glue the core into the two body halves."""
    name = "Pencil Body Assembly"
    spec = {
        "body_length_mm": (176.0, 0.40, 0.0, 1e9),
        "glue_gap_mm": (0.05, 0.030, 0.0, 1e9),
        "paint_coverage_pct": (98.0, 1.00, 0.0, 100.0),
    }


class PencilShaping(Station):
    """Step 3: shape the body, sharpen the tip and shape the eraser end."""
    name = "Pencil Shaping"
    spec = {
        "tip_angle_deg": (22.0, 1.5, 0.0, 90.0),
        "tip_length_mm": (7.0, 0.35, 0.0, 1e9),
        "eraser_shape_error_mm": (0.10, 0.06, 0.0, 1e9),
    }


class EraserInstallation(Station):
    """Step 4: crimp the eraser holder (ferrule) and press in the eraser."""
    name = "Eraser & Holder Installation"
    spec = {
        "ferrule_crimp_force_n": (120.0, 8.0, 0.0, 1e9),
        "eraser_pullout_force_n": (60.0, 6.0, 0.0, 1e9),
        "ferrule_misalignment_deg": (0.0, 1.0, -90.0, 90.0),
    }


def build_stations():
    return [GraphiteCorePreparation(), PencilBodyAssembly(),
            PencilShaping(), EraserInstallation()]
