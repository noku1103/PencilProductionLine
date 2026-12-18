"""quality_control.py - inspection performed after EVERY station.

Each measured value is compared with its tolerance. A violation creates a
Defect that says exactly which value failed and why.
"""
from models import Defect

# station -> parameter -> (min, max, unit, description)
TOLERANCES = {
    "Graphite Core Preparation": {
        "core_diameter_mm":     (1.92, 2.08, "mm", "Core diameter"),
        "core_length_mm":       (174.0, 176.0, "mm", "Core length"),
        "core_straightness_mm": (0.0, 0.25, "mm", "Core bent/cracked (straightness)"),
    },
    "Pencil Body Assembly": {
        "body_length_mm":     (175.0, 177.0, "mm", "Body length"),
        "glue_gap_mm":        (0.0, 0.15, "mm", "Glue gap between body halves"),
        "paint_coverage_pct": (96.0, 100.0, "%", "Paint coverage"),
    },
    "Pencil Shaping": {
        "tip_angle_deg":         (18.0, 26.0, "deg", "Tip angle"),
        "tip_length_mm":         (6.0, 8.0, "mm", "Tip length"),
        "eraser_shape_error_mm": (0.0, 0.30, "mm", "Eraser shape deviation"),
    },
    "Eraser & Holder Installation": {
        "ferrule_crimp_force_n":    (100.0, 140.0, "N", "Ferrule crimp force"),
        "eraser_pullout_force_n":   (40.0, 100.0, "N", "Eraser pull-out force"),
        "ferrule_misalignment_deg": (-3.0, 3.0, "deg", "Ferrule misalignment"),
    },
}


class QualityControl:
    def inspect(self, station: str, measurements: dict) -> list:
        """Return a list of Defects (empty list = station result is OK)."""
        defects = []
        for param, (low, high, unit, desc) in TOLERANCES[station].items():
            value = measurements[param]
            if value < low or value > high:
                side = "LOW" if value < low else "HIGH"
                defects.append(Defect(
                    station=station,
                    code=f"{param.upper()}_{side}",
                    parameter=param,
                    value=value,
                    reason=(f"{desc} too {side.lower()}: measured {value} {unit}, "
                            f"allowed {low} to {high} {unit}"),
                ))
        return defects
