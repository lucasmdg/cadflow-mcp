"""Example CADFlow Hot-Reload Plugin: Parametric Helical / Spiral Staircase Tower."""

from __future__ import annotations

import math
from typing import Any

from cadflow_mcp.plugins_loader import cadflow_plugin
from cadflow_mcp.state import GLOBAL_STATE, TrackedOperation


@cadflow_plugin(
    name="plugin_helical_stair_sculpture",
    description="Draw a bespoke sculptural helical staircase with central structural column, baluster nodes, and handrail arc.",
)
def plugin_helical_stair_sculpture(
    outer_radius: float = 1.65,
    inner_column_radius: float = 0.28,
    total_rotation_deg: float = 330.0,
    steps: int = 18,
    origin_x: float = 0.0,
    origin_y: float = 0.0,
) -> dict[str, Any]:
    """Generate a sculptural spiral staircase plan with baluster posts and geometric annotations."""
    with TrackedOperation(
        "plugin_helical_stair_sculpture",
        {"outer_radius": outer_radius, "steps": steps, "rotation": total_rotation_deg},
    ):
        backend = GLOBAL_STATE.backend
        ox, oy = float(origin_x), float(origin_y)
        r_out = max(0.9, float(outer_radius))
        r_in = max(0.12, min(r_out * 0.45, float(inner_column_radius)))
        n_steps = max(6, int(steps))
        rot = max(90.0, min(360.0, float(total_rotation_deg)))

        # Central steel column + outer stringer arc
        backend.draw_circle((ox, oy), r_in, layer="S-COLS")
        backend.draw_circle((ox, oy), r_in * 0.72, layer="S-COLS")
        backend.draw_arc((ox, oy), r_out, 0.0, rot, layer="A-STAIR")
        backend.draw_arc((ox, oy), r_out - 0.06, 0.0, rot, layer="A-DOOR")

        step_angle = rot / n_steps
        for i in range(n_steps + 1):
            ang = math.radians(i * step_angle)
            ix, iy = ox + r_in * math.cos(ang), oy + r_in * math.sin(ang)
            ex, ey = ox + r_out * math.cos(ang), oy + r_out * math.sin(ang)
            backend.draw_line((ix, iy), (ex, ey), layer="A-STAIR")

            # Perimeter baluster post
            bx, by = ox + (r_out - 0.03) * math.cos(ang), oy + (r_out - 0.03) * math.sin(ang)
            backend.draw_circle((bx, by), 0.025, layer="M-MECH")

        # Walking line at 2/3 radius
        walk_r = r_in + (r_out - r_in) * 0.66
        backend.draw_arc((ox, oy), walk_r, 0.0, rot, layer="A-DIMS")
        walk_tread_cm = round((math.radians(step_angle) * walk_r) * 100.0, 2)

        backend.add_text(
            f"HELICAL PLUGIN // R={r_out:.2f}m | {n_steps} TREADS | H_walk={walk_tread_cm:.1f}cm",
            (ox, oy - r_out - 0.35),
            height=0.14,
            layer="T-NOTE",
            align="CENTER",
        )

        return {
            "plugin": "plugin_helical_stair_sculpture",
            "outer_radius_m": r_out,
            "inner_column_radius_m": r_in,
            "steps": n_steps,
            "walking_line_tread_cm": walk_tread_cm,
        }
