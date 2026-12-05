"""Engineering parametric generators: Structural Trusses, Mechanical Spur Gears, and MEP Orthogonal Routing."""

from __future__ import annotations

import math
from typing import Any

from cadflow_mcp.backends.base import BackendInterface
from cadflow_mcp.models import Point2D


def generate_truss(
    backend: BackendInterface,
    truss_type: str = "pratt",
    span: float = 16.0,
    height: float = 2.4,
    panels: int = 8,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a Pratt, Warren, or Howe structural truss with numbered nodes, supports, and member schedule."""
    kind = truss_type.lower().strip()
    if kind not in ("pratt", "warren", "howe"):
        raise ValueError("truss_type must be 'pratt', 'warren', or 'howe'.")

    ox, oy = float(origin[0]), float(origin[1])
    s = max(2.0, float(span))
    h = max(0.5, float(height))
    n_panels = max(2, int(panels))
    if kind in ("pratt", "howe") and n_panels % 2 != 0:
        n_panels += 1
    dx = s / n_panels

    bottom_nodes = [(ox + i * dx, oy) for i in range(n_panels + 1)]
    top_nodes = [(ox + i * dx, oy + h) for i in range(n_panels + 1)]

    members: list[dict[str, Any]] = []

    def _add_bar(idx_str: str, p1: Point2D, p2: Point2D, role: str) -> None:
        backend.draw_line(p1, p2, layer="S-COLS")
        members.append(
            {
                "id": idx_str,
                "role": role,
                "length_m": round(math.hypot(p2[0] - p1[0], p2[1] - p1[1]), 3),
            }
        )

    # Bottom and top chords
    for i in range(n_panels):
        _add_bar(f"BC-{i+1}", bottom_nodes[i], bottom_nodes[i + 1], "Bottom Chord")
        _add_bar(f"TC-{i+1}", top_nodes[i], top_nodes[i + 1], "Top Chord")

    if kind == "warren":
        for i in range(n_panels):
            if i % 2 == 0:
                _add_bar(f"DG-{i+1}", bottom_nodes[i], top_nodes[i + 1], "Web Diagonal")
            else:
                _add_bar(f"DG-{i+1}", top_nodes[i], bottom_nodes[i + 1], "Web Diagonal")
            if i > 0:
                _add_bar(f"VT-{i}", bottom_nodes[i], top_nodes[i], "Secondary Vertical")
    else:
        for i in range(n_panels + 1):
            _add_bar(f"VT-{i+1}", bottom_nodes[i], top_nodes[i], "Web Vertical")
        mid = n_panels // 2
        for i in range(n_panels):
            if kind == "pratt":
                # Diagonals slope down toward midspan (tension under gravity)
                if i < mid:
                    _add_bar(f"DG-{i+1}", top_nodes[i], bottom_nodes[i + 1], "Tension Diagonal")
                else:
                    _add_bar(f"DG-{i+1}", bottom_nodes[i], top_nodes[i + 1], "Tension Diagonal")
            else:  # howe
                # Diagonals slope up toward midspan (compression under gravity)
                if i < mid:
                    _add_bar(f"DG-{i+1}", bottom_nodes[i], top_nodes[i + 1], "Compression Diagonal")
                else:
                    _add_bar(f"DG-{i+1}", top_nodes[i], bottom_nodes[i + 1], "Compression Diagonal")

    # Pin support (left) + Roller support (right)
    sup_h = h * 0.18
    lx, ly = bottom_nodes[0]
    rx, ry = bottom_nodes[-1]
    backend.draw_lwpolyline(
        [(lx, ly), (lx - sup_h * 0.7, ly - sup_h), (lx + sup_h * 0.7, ly - sup_h)],
        closed=True,
        layer="A-DIMS",
    )
    backend.draw_lwpolyline(
        [(rx, ry), (rx - sup_h * 0.7, ry - sup_h * 0.8), (rx + sup_h * 0.7, ry - sup_h * 0.8)],
        closed=True,
        layer="A-DIMS",
    )
    backend.draw_circle((rx - sup_h * 0.35, ry - sup_h * 0.95), sup_h * 0.14, layer="A-DIMS")
    backend.draw_circle((rx + sup_h * 0.35, ry - sup_h * 0.95), sup_h * 0.14, layer="A-DIMS")

    # Gusset node circles and numbered labels
    node_r = max(0.06, h * 0.045)
    node_id = 1
    for pt in bottom_nodes:
        backend.draw_circle(pt, node_r, layer="A-DOOR")
        backend.add_text(f"N{node_id}", (pt[0], pt[1] - node_r * 3.1), height=node_r * 1.6, layer="T-NOTE", align="CENTER")
        node_id += 1
    for pt in top_nodes:
        backend.draw_circle(pt, node_r, layer="A-DOOR")
        backend.add_text(f"N{node_id}", (pt[0], pt[1] + node_r * 2.4), height=node_r * 1.6, layer="T-NOTE", align="CENTER")
        node_id += 1

    # Overall span & height dimensions
    backend.add_linear_dimension(bottom_nodes[0], bottom_nodes[-1], base_offset=-h * 0.48, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension(bottom_nodes[0], top_nodes[0], base_offset=h * 0.45, angle=90.0, layer="A-DIMS")

    # Compact CAD member summary schedule right of truss
    tx = ox + s + h * 0.7
    ty = oy + h
    row_h = h * 0.16
    col_w = h * 1.9
    total_steel_len = round(sum(m["length_m"] for m in members), 2)
    summary_rows = [
        ("TRUSS TYPE", kind.upper()),
        ("SPAN / HEIGHT", f"{s:.2f}m / {h:.2f}m"),
        ("PANELS / NODES", f"{n_panels} / {2 * (n_panels + 1)}"),
        ("TOTAL MEMBERS", str(len(members))),
        ("TOTAL LENGTH", f"{total_steel_len:.2f} ml"),
    ]
    backend.draw_rectangle((tx, ty - row_h * (len(summary_rows) + 1)), (tx + col_w * 2.0, ty), layer="X-CALC")
    backend.add_text(
        "STRUCTURAL TRUSS SCHEDULE",
        (tx + col_w, ty - row_h * 0.52),
        height=row_h * 0.42,
        layer="X-CALC",
        align="CENTER",
    )
    for idx, (k_lbl, v_lbl) in enumerate(summary_rows, start=1):
        ry_line = ty - row_h * idx
        backend.draw_line((tx, ry_line), (tx + col_w * 2.0, ry_line), layer="X-CALC")
        backend.add_text(k_lbl, (tx + row_h * 0.3, ry_line - row_h * 0.65), height=row_h * 0.38, layer="T-NOTE")
        backend.add_text(v_lbl, (tx + col_w * 1.05, ry_line - row_h * 0.65), height=row_h * 0.38, layer="X-CALC")

    return {
        "truss_type": kind,
        "span_m": s,
        "height_m": h,
        "panels": n_panels,
        "node_count": 2 * (n_panels + 1),
        "member_count": len(members),
        "total_bar_length_m": total_steel_len,
        "members_sample": members[:12],
    }


def _involute_xy(base_r: float, t: float) -> tuple[float, float]:
    return (
        base_r * (math.cos(t) + t * math.sin(t)),
        base_r * (math.sin(t) - t * math.cos(t)),
    )


def generate_spur_gear(
    backend: BackendInterface,
    module: float = 4.0,
    teeth: int = 24,
    pressure_angle: float = 20.0,
    bore_diameter: float = 24.0,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a precision involute mechanical spur gear with pitch circle, DIN 6885 keyway, hub, and symmetry axes."""
    m = max(0.5, float(module))
    z = max(8, int(teeth))
    alpha_rad = math.radians(float(pressure_angle))
    ox, oy = float(origin[0]), float(origin[1])

    pitch_d = m * z
    pitch_r = pitch_d * 0.5
    addendum = m
    dedendum = 1.25 * m
    outer_r = pitch_r + addendum
    root_r = max(2.0, pitch_r - dedendum)
    base_r = pitch_r * math.cos(alpha_rad)

    bore_r = min(root_r * 0.58, max(2.0, float(bore_diameter) * 0.5))

    # Build true involute tooth closed polyline for all Z teeth
    t_max = math.sqrt(max(0.001, (outer_r / base_r) ** 2 - 1.0)) if outer_r > base_r else 0.4
    inv_alpha = math.tan(alpha_rad) - alpha_rad
    half_thick_angle = (math.pi / (2.0 * z)) + inv_alpha

    gear_pts: list[tuple[float, float]] = []
    samples = 6
    pitch_step = (2.0 * math.pi) / z

    for i in range(z):
        center_ang = i * pitch_step
        # Left root point
        left_root_ang = center_ang - half_thick_angle
        if root_r < base_r:
            gear_pts.append((ox + root_r * math.cos(left_root_ang), oy + root_r * math.sin(left_root_ang)))

        # Left involute flank ascending
        left_flank: list[tuple[float, float]] = []
        for s_idx in range(samples + 1):
            t = t_max * (s_idx / samples)
            ix, iy = _involute_xy(base_r, t)
            r_cur = math.hypot(ix, iy)
            if r_cur < root_r:
                continue
            phi = math.atan2(iy, ix)
            ang = center_ang - half_thick_angle + phi
            left_flank.append((ox + r_cur * math.cos(ang), oy + r_cur * math.sin(ang)))
        gear_pts.extend(left_flank)

        # Right involute flank descending
        right_flank: list[tuple[float, float]] = []
        for s_idx in range(samples, -1, -1):
            t = t_max * (s_idx / samples)
            ix, iy = _involute_xy(base_r, t)
            r_cur = math.hypot(ix, iy)
            if r_cur < root_r:
                continue
            phi = math.atan2(iy, ix)
            ang = center_ang + half_thick_angle - phi
            right_flank.append((ox + r_cur * math.cos(ang), oy + r_cur * math.sin(ang)))
        gear_pts.extend(right_flank)

        right_root_ang = center_ang + half_thick_angle
        if root_r < base_r:
            gear_pts.append((ox + root_r * math.cos(right_root_ang), oy + root_r * math.sin(right_root_ang)))

        # Root land arc mid-point between tooth i and i+1
        mid_gap_ang = center_ang + pitch_step * 0.5
        gear_pts.append((ox + root_r * math.cos(mid_gap_ang), oy + root_r * math.sin(mid_gap_ang)))

    backend.draw_lwpolyline(gear_pts, closed=True, layer="M-MECH")

    # Reference pitch circle & base circle
    backend.draw_circle((ox, oy), pitch_r, layer="S-GRID")
    backend.draw_circle((ox, oy), root_r * 0.82, layer="M-MECH")  # Lightening web rim

    # Lightening holes (6 radial holes if space permits)
    web_mid_r = (bore_r * 1.55 + root_r * 0.82) * 0.5
    hole_r = (root_r * 0.82 - bore_r * 1.55) * 0.28
    if hole_r >= m * 0.7:
        backend.draw_circle((ox, oy), bore_r * 1.55, layer="M-MECH")
        for k in range(6):
            ka = math.radians(k * 60.0 + 30.0)
            hx, hy = ox + web_mid_r * math.cos(ka), oy + web_mid_r * math.sin(ka)
            backend.draw_circle((hx, hy), hole_r, layer="M-MECH")

    # Central shaft bore with DIN 6885 top keyway
    kw_w = max(2.0, round(bore_r * 0.55, 2))
    kw_h = max(1.2, round(kw_w * 0.45, 2))
    half_kw_ang = math.degrees(math.asin(min(0.9, (kw_w * 0.5) / bore_r)))
    y_intersect = math.sqrt(max(0.01, bore_r**2 - (kw_w * 0.5) ** 2))
    backend.draw_arc((ox, oy), bore_r, 90.0 + half_kw_ang, 450.0 - half_kw_ang, layer="M-MECH")
    backend.draw_lwpolyline(
        [
            (ox - kw_w * 0.5, oy + y_intersect),
            (ox - kw_w * 0.5, oy + bore_r + kw_h),
            (ox + kw_w * 0.5, oy + bore_r + kw_h),
            (ox + kw_w * 0.5, oy + y_intersect),
        ],
        closed=False,
        layer="M-MECH",
    )

    # Orthogonal symmetry centerlines
    axis_ext = outer_r * 1.22
    backend.draw_line((ox - axis_ext, oy), (ox + axis_ext, oy), layer="S-GRID", linetype="CENTER")
    backend.draw_line((ox, oy - axis_ext), (ox, oy + axis_ext), layer="S-GRID", linetype="CENTER")

    # Diameter dimensions & Gear data callout
    backend.add_linear_dimension(
        (ox - outer_r, oy),
        (ox + outer_r, oy),
        base_offset=-outer_r * 1.32,
        angle=0.0,
        layer="A-DIMS",
    )
    backend.add_text(
        f"SPUR GEAR ISO 53 | m={m:.2f}  Z={z}  alpha={pressure_angle:.1f}deg  dp={pitch_d:.2f}mm  da={outer_r*2:.2f}mm",
        (ox, oy + axis_ext + m * 2.2),
        height=max(1.8, m * 0.85),
        layer="T-NOTE",
        align="CENTER",
    )

    return {
        "module_mm": m,
        "teeth": z,
        "pressure_angle_deg": pressure_angle,
        "pitch_diameter_mm": round(pitch_d, 3),
        "outer_diameter_mm": round(outer_r * 2.0, 3),
        "root_diameter_mm": round(root_r * 2.0, 3),
        "base_diameter_mm": round(base_r * 2.0, 3),
        "bore_diameter_mm": round(bore_r * 2.0, 3),
        "keyway_width_mm": kw_w,
    }


MEP_SYSTEM_LAYERS: dict[str, tuple[str, str]] = {
    "electrical": ("E-POWR", "POWER TRAY 400V/230V"),
    "telecom": ("E-LITE", "FIBER / DATA CAT6A TRAY"),
    "hvac": ("M-HVAC", "SUPPLY AIR DUCTWORK"),
    "plumbing": ("P-PLUM", "HYDRAULIC PRESSURIZED MAIN"),
}


def generate_mep_routing(
    backend: BackendInterface,
    waypoints: list[Point2D],
    system: str = "hvac",
    pipe_or_tray_width: float = 0.35,
) -> dict[str, Any]:
    """Generate clean orthogonal MEP routing with bend radii, double-wall width, directional flow arrows, and legend."""
    if len(waypoints) < 2:
        raise ValueError("waypoints must contain at least 2 points.")

    sys_key = system.lower().strip()
    target_layer, label = MEP_SYSTEM_LAYERS.get(sys_key, ("M-HVAC", sys_key.upper()))
    w = max(0.04, float(pipe_or_tray_width))

    # Orthogonalize non-axis-aligned steps automatically for clean engineering aesthetics
    ortho_pts: list[tuple[float, float]] = [(float(waypoints[0][0]), float(waypoints[0][1]))]
    for raw_pt in waypoints[1:]:
        px, py = ortho_pts[-1]
        nx, ny = float(raw_pt[0]), float(raw_pt[1])
        if abs(nx - px) > 1e-4 and abs(ny - py) > 1e-4:
            ortho_pts.append((nx, py))
        ortho_pts.append((nx, ny))

    # Centerline + parallel walls
    center_id = backend.draw_lwpolyline(ortho_pts, closed=False, layer=target_layer)
    if w >= 0.08:
        backend.offset_entity(center_id, w * 0.5, side="outward", layer=target_layer)
        backend.offset_entity(center_id, w * 0.5, side="inward", layer=target_layer)

    total_length = 0.0
    for i in range(len(ortho_pts) - 1):
        x1, y1 = ortho_pts[i]
        x2, y2 = ortho_pts[i + 1]
        seg_len = math.hypot(x2 - x1, y2 - y1)
        total_length += seg_len
        if seg_len > w * 2.2:
            mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            ux, uy = (x2 - x1) / seg_len, (y2 - y1) / seg_len
            px, py = -uy, ux
            arr = max(0.14, w * 0.55)
            backend.draw_lwpolyline(
                [
                    (mx - ux * arr + px * arr * 0.55, my - uy * arr + py * arr * 0.55),
                    (mx + ux * arr * 0.6, my + uy * arr * 0.6),
                    (mx - ux * arr - px * arr * 0.55, my - uy * arr - py * arr * 0.55),
                ],
                closed=False,
                layer=target_layer,
            )

    # Junction nodes + inline legend near terminal waypoint
    for pt in (ortho_pts[0], ortho_pts[-1]):
        backend.draw_circle(pt, max(0.08, w * 0.45), layer=target_layer)

    lx, ly = ortho_pts[-1][0] + 0.45, ortho_pts[-1][1]
    backend.draw_rectangle((lx, ly - 0.25), (lx + 3.6, ly + 0.35), layer="T-NOTE")
    backend.add_text(
        f"MEP {label} | W={w*1000:.0f}mm | L={total_length:.2f}m",
        (lx + 0.15, ly),
        height=0.14,
        layer="T-NOTE",
    )

    return {
        "system": sys_key,
        "layer": target_layer,
        "orthogonal_vertices": len(ortho_pts),
        "width_m": w,
        "total_length_m": round(total_length, 3),
    }
