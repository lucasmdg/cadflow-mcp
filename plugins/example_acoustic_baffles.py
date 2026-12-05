"""CADFlow Hot-Reload Plugin: Parametric Wave Acoustic Ceiling Baffles."""

from __future__ import annotations

import math
from typing import Any

from cadflow_mcp.plugins_loader import cadflow_plugin
from cadflow_mcp.state import GLOBAL_STATE, TrackedOperation


@cadflow_plugin(
    name="plugin_acoustic_baffle_array",
    description="Generate a parametric wave-modulated acoustic ceiling baffle section/elevation for auditoriums and studios.",
)
def plugin_acoustic_baffle_array(
    span_m: float = 12.0,
    baffle_count: int = 28,
    min_drop_m: float = 0.25,
    max_drop_m: float = 0.95,
    origin_x: float = 0.0,
    origin_y: float = 0.0,
) -> dict[str, Any]:
    """Draw a harmonic wave-modulated PET/timber acoustic ceiling baffle section."""
    with TrackedOperation(
        "plugin_acoustic_baffle_array",
        {"span_m": span_m, "baffle_count": baffle_count},
    ):
        b = GLOBAL_STATE.backend
        ox, oy = float(origin_x), float(origin_y)
        w = max(3.0, float(span_m))
        n = max(6, int(baffle_count))
        slab_y = oy + max_drop_m + 0.4
        b.draw_rectangle((ox - 0.2, slab_y), (ox + w + 0.2, slab_y + 0.22), layer="S-COLS")

        dx = w / (n - 1)
        total_area_m2 = 0.0
        bottom_curve: list[tuple[float, float]] = []
        for i in range(n):
            t = i / (n - 1)
            bx = ox + i * dx
            drop = min_drop_m + (max_drop_m - min_drop_m) * (0.5 + 0.5 * math.sin(t * 2.5 * math.pi))
            b.draw_rectangle((bx - 0.025, slab_y - drop), (bx + 0.025, slab_y), layer="P-IMPROV")
            bottom_curve.append((bx, slab_y - drop))
            total_area_m2 += drop * 2.0  # two-sided absorption per linear meter

        b.draw_spline(bottom_curve, layer="A-DOOR")
        return {
            "plugin": "plugin_acoustic_baffle_array",
            "baffle_count": n,
            "absorption_area_per_m_depth_m2": round(total_area_m2, 2),
        }
