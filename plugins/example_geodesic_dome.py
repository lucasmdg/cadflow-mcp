"""CADFlow Hot-Reload Plugin: Parametric Geodesic Dome Structural Plan & Rings."""

from __future__ import annotations

import math
from typing import Any

from cadflow_mcp.plugins_loader import cadflow_plugin
from cadflow_mcp.state import GLOBAL_STATE, TrackedOperation


@cadflow_plugin(
    name="plugin_geodesic_dome_plan",
    description="Generate a Buckminster Fuller radial geodesic dome roof plan with triangulated lattice struts and tension rings.",
)
def plugin_geodesic_dome_plan(
    radius: float = 6.0,
    rings: int = 4,
    sectors: int = 16,
    origin_x: float = 0.0,
    origin_y: float = 0.0,
) -> dict[str, Any]:
    """Draw a triangulated geodesic dome projection with tension rings and hub nodes."""
    with TrackedOperation(
        "plugin_geodesic_dome_plan",
        {"radius": radius, "rings": rings, "sectors": sectors},
    ):
        b = GLOBAL_STATE.backend
        ox, oy = float(origin_x), float(origin_y)
        r_max = max(2.0, float(radius))
        n_rings = max(2, min(8, int(rings)))
        n_sec = max(8, min(36, int(sectors)))

        b.draw_circle((ox, oy), r_max, layer="S-COLS")
        b.draw_circle((ox, oy), r_max * 1.03, layer="A-WALL")

        ring_nodes: list[list[tuple[float, float]]] = [[(ox, oy)]]
        struts = 0

        for r_idx in range(1, n_rings + 1):
            phi = (math.pi * 0.5) * (r_idx / n_rings)
            r_cur = r_max * math.sin(phi)
            twist = (math.pi / n_sec) if (r_idx % 2 == 1) else 0.0
            pts: list[tuple[float, float]] = []
            for s_idx in range(n_sec):
                ang = (2.0 * math.pi * s_idx / n_sec) + twist
                nx = ox + r_cur * math.cos(ang)
                ny = oy + r_cur * math.sin(ang)
                pts.append((nx, ny))
                b.draw_circle((nx, ny), r_max * 0.012, layer="A-DOOR")

            # Ring polygon
            b.draw_lwpolyline(pts, closed=True, layer="P-IMPROV")
            struts += n_sec

            # Triangulated struts to previous ring
            prev = ring_nodes[-1]
            if len(prev) == 1:
                for p in pts:
                    b.draw_line(prev[0], p, layer="P-IMPROV")
                    struts += 1
            else:
                for s_idx in range(n_sec):
                    b.draw_line(pts[s_idx], prev[s_idx % len(prev)], layer="P-IMPROV")
                    b.draw_line(pts[s_idx], prev[(s_idx - 1) % len(prev)], layer="P-IMPROV")
                    struts += 2

            ring_nodes.append(pts)

        b.add_text(
            f"GEODESIC DOME // D={r_max*2:.1f}m · {n_rings} RINGS · {struts} STRUTS",
            (ox, oy - r_max * 1.16),
            height=r_max * 0.045,
            layer="T-NOTE",
            align="CENTER",
        )
        return {
            "plugin": "plugin_geodesic_dome_plan",
            "diameter_m": round(r_max * 2.0, 2),
            "rings": n_rings,
            "sectors": n_sec,
            "strut_count": struts,
        }
