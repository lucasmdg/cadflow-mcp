"""Architectural parametric generators: Floorplans, Blondel Staircases, Structural Grids, Swiss Title Blocks."""

from __future__ import annotations

import datetime
import math
from typing import Any

from cadflow_mcp.backends.base import BackendInterface
from cadflow_mcp.models import Point2D

PAPER_DIMENSIONS_MM: dict[str, tuple[float, float]] = {
    "A4": (297.0, 210.0),
    "A3": (420.0, 297.0),
    "A2": (594.0, 420.0),
    "A1": (841.0, 594.0),
    "A0": (1189.0, 841.0),
}


def draw_door_90(
    backend: BackendInterface,
    hinge: Point2D,
    width: float = 0.90,
    orientation_deg: float = 0.0,
    swing_ccw: bool = True,
    layer: str = "A-DOOR",
) -> None:
    """Draw an architectural door leaf, jamb ticks, and 90-degree swing arc."""
    hx, hy = hinge
    rad_closed = math.radians(orientation_deg)
    open_angle = orientation_deg + (90.0 if swing_ccw else -90.0)
    rad_open = math.radians(open_angle)

    # Door leaf in open 90-degree position
    tip_x = hx + width * math.cos(rad_open)
    tip_y = hy + width * math.sin(rad_open)
    backend.draw_line((hx, hy), (tip_x, tip_y), layer=layer)

    # Thin door thickness rectangle
    leaf_t = 0.045
    nx = -leaf_t * math.sin(rad_open)
    ny = leaf_t * math.cos(rad_open)
    backend.draw_lwpolyline(
        [(hx, hy), (tip_x, tip_y), (tip_x + nx, tip_y + ny), (hx + nx, hy + ny)],
        closed=True,
        layer=layer,
    )

    # Jamb threshold ticks
    latch_x = hx + width * math.cos(rad_closed)
    latch_y = hy + width * math.sin(rad_closed)
    backend.draw_circle((hx, hy), 0.03, layer=layer)
    backend.draw_circle((latch_x, latch_y), 0.02, layer=layer)

    start_a, end_a = (orientation_deg, open_angle) if swing_ccw else (open_angle, orientation_deg)
    backend.draw_arc((hx, hy), width, start_a % 360.0, end_a % 360.0, layer=layer)


def draw_glazed_window(
    backend: BackendInterface,
    p1: Point2D,
    p2: Point2D,
    wall_thickness: float = 0.28,
    layer: str = "A-WIND",
) -> None:
    """Draw a Swiss-style triple-line glazed window assembly within an exterior wall."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    half = wall_thickness * 0.5

    # Outer frame bounds
    c1 = (p1[0] - nx * half, p1[1] - ny * half)
    c2 = (p2[0] - nx * half, p2[1] - ny * half)
    c3 = (p2[0] + nx * half, p2[1] + ny * half)
    c4 = (p1[0] + nx * half, p1[1] + ny * half)
    backend.draw_lwpolyline([c1, c2, c3, c4], closed=True, layer=layer)

    # Double glazing centerlines
    for offset in (-0.03, 0.03):
        backend.draw_line(
            (p1[0] + nx * offset, p1[1] + ny * offset),
            (p2[0] + nx * offset, p2[1] + ny * offset),
            layer=layer,
        )


def generate_floorplan_module(
    backend: BackendInterface,
    width: float = 12.6,
    depth: float = 8.8,
    wall_thickness: float = 0.28,
    partition_thickness: float = 0.12,
    hatch_pattern: str = "ANSI31",
    origin: Point2D = (0.0, 0.0),
    include_furniture: bool = True,
    rooms_override: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate a complete architectural floorplan with double-leaf hatched walls, columns, doors, windows, room m² tags, and chained exterior dimensions."""
    ox, oy = float(origin[0]), float(origin[1])
    w = max(5.0, float(width))
    d = max(4.5, float(depth))
    wt = max(0.15, float(wall_thickness))
    pt = max(0.08, float(partition_thickness))

    # Outer and inner perimeter of double-leaf facade wall
    outer = [(ox, oy), (ox + w, oy), (ox + w, oy + d), (ox, oy + d)]
    inner = [(ox + wt, oy + wt), (ox + w - wt, oy + wt), (ox + w - wt, oy + d - wt), (ox + wt, oy + d - wt)]
    backend.draw_lwpolyline(outer, closed=True, layer="A-WALL")
    backend.draw_lwpolyline(inner, closed=True, layer="A-WALL")

    # Cavity insulation centerline
    mid_wt = wt * 0.5
    backend.draw_lwpolyline(
        [
            (ox + mid_wt, oy + mid_wt),
            (ox + w - mid_wt, oy + mid_wt),
            (ox + w - mid_wt, oy + d - mid_wt),
            (ox + mid_wt, oy + d - mid_wt),
        ],
        closed=True,
        layer="A-WALL-PATT",
    )

    # Hatch four facade wall strips cleanly leaving window bands legible
    wall_strips = [
        [(ox, oy), (ox + w * 0.28, oy), (ox + w * 0.28, oy + wt), (ox, oy + wt)],
        [(ox + w * 0.72, oy), (ox + w, oy), (ox + w, oy + wt), (ox + w * 0.72, oy + wt)],
        [(ox, oy + d - wt), (ox + w * 0.30, oy + d - wt), (ox + w * 0.30, oy + d), (ox, oy + d)],
        [(ox + w * 0.68, oy + d - wt), (ox + w, oy + d - wt), (ox + w, oy + d), (ox + w * 0.68, oy + d)],
        [(ox, oy + wt), (ox + wt, oy + wt), (ox + wt, oy + d - wt), (ox, oy + d - wt)],
        [(ox + w - wt, oy + wt), (ox + w, oy + wt), (ox + w, oy + d - wt), (ox + w - wt, oy + d - wt)],
    ]
    for strip in wall_strips:
        backend.draw_hatch(strip, pattern=hatch_pattern, scale=0.25, angle=45.0, layer="A-WALL-PATT")

    # Structural reinforced concrete columns (3x2 modular grid)
    col_size = wt * 1.15
    col_x = [ox + wt * 0.5, ox + w * 0.54, ox + w - wt * 0.5]
    col_y = [oy + wt * 0.5, oy + d * 0.52, oy + d - wt * 0.5]
    columns_drawn = 0
    for cx in col_x:
        for cy in col_y:
            hs = col_size * 0.5
            c_pts = [(cx - hs, cy - hs), (cx + hs, cy - hs), (cx + hs, cy + hs), (cx - hs, cy + hs)]
            backend.draw_lwpolyline(c_pts, closed=True, layer="S-COLS")
            backend.draw_hatch(c_pts, pattern="SOLID", layer="S-COLS")
            columns_drawn += 1

    # Interior double-line partitions creating 4 curated architectural zones:
    # 1) Living / Dining Studio (Left 54% full-depth open plan or split)
    # 2) Master Suite (Top-Right)
    # 3) Technical Study / Bedroom 2 (Bottom-Right)
    # 4) Bathroom / Core (Center-Right)
    split_x = ox + w * 0.54
    split_y1 = oy + d * 0.42
    split_y2 = oy + d * 0.66

    # Vertical main spine wall with door openings
    seg_v = [
        (oy + wt, split_y1 - 0.55),
        (split_y1 + 0.35, split_y2 - 0.55),
        (split_y2 + 0.35, oy + d - wt),
    ]
    for y_start, y_end in seg_v:
        if y_end > y_start:
            p_rect = [
                (split_x - pt * 0.5, y_start),
                (split_x + pt * 0.5, y_start),
                (split_x + pt * 0.5, y_end),
                (split_x - pt * 0.5, y_end),
            ]
            backend.draw_lwpolyline(p_rect, closed=True, layer="A-WALL")

    # Horizontal partitions on right wing
    for hy_pos in (split_y1, split_y2):
        h_rect = [
            (split_x + pt * 0.5, hy_pos - pt * 0.5),
            (ox + w - wt, hy_pos - pt * 0.5),
            (ox + w - wt, hy_pos + pt * 0.5),
            (split_x + pt * 0.5, hy_pos + pt * 0.5),
        ]
        backend.draw_lwpolyline(h_rect, closed=True, layer="A-WALL")

    # Closed net room boundaries (on A-FURN / invisible room calculation boundaries on A-WALL)
    rooms = rooms_override or [
        {
            "code": "R-01",
            "name": "SALON / ESTUDIO",
            "bounds": (ox + wt, oy + wt, split_x - pt * 0.5, oy + d - wt),
        },
        {
            "code": "R-02",
            "name": "DESPACHO TECNICO",
            "bounds": (split_x + pt * 0.5, oy + wt, ox + w - wt, split_y1 - pt * 0.5),
        },
        {
            "code": "R-03",
            "name": "BANO PRINCIPAL",
            "bounds": (split_x + pt * 0.5, split_y1 + pt * 0.5, ox + w - wt, split_y2 - pt * 0.5),
        },
        {
            "code": "R-04",
            "name": "SUITE PRINCIPAL",
            "bounds": (split_x + pt * 0.5, split_y2 + pt * 0.5, ox + w - wt, oy + d - wt),
        },
    ]

    room_schedule: list[dict[str, Any]] = []
    for rm in rooms:
        rx0, ry0, rx1, ry1 = rm["bounds"]
        rw = max(0.5, rx1 - rx0)
        rd = max(0.5, ry1 - ry0)
        r_area = round(rw * rd, 2)
        rcx, rcy = (rx0 + rx1) * 0.5, (ry0 + ry1) * 0.5

        # Closed room boundary polyline on A-AREA for exact area queries
        backend.draw_lwpolyline(
            [(rx0, ry0), (rx1, ry0), (rx1, ry1), (rx0, ry1)],
            closed=True,
            layer="A-FURN",
        )
        backend.add_text(rm["name"], (rcx, rcy + 0.22), height=0.20, layer="T-NOTE", align="CENTER")
        backend.add_text(f"{r_area:.2f} m2", (rcx, rcy - 0.12), height=0.16, layer="A-DIMS", align="CENTER")
        room_schedule.append(
            {
                "code": rm["code"],
                "name": rm["name"],
                "net_area_m2": r_area,
                "perimeter_m": round(2.0 * (rw + rd), 2),
            }
        )

    # Architectural 90-degree doors (main entrance + 3 interior doors)
    draw_door_90(backend, (ox + w * 0.32, oy + wt), width=0.95, orientation_deg=0.0, swing_ccw=True)
    draw_door_90(backend, (split_x + pt * 0.5, split_y1 - 0.55), width=0.82, orientation_deg=90.0, swing_ccw=False)
    draw_door_90(backend, (split_x + pt * 0.5, split_y1 + 0.35), width=0.72, orientation_deg=90.0, swing_ccw=False)
    draw_door_90(backend, (split_x + pt * 0.5, split_y2 + 0.35), width=0.82, orientation_deg=90.0, swing_ccw=False)

    # Glazed exterior windows
    draw_glazed_window(backend, (ox + w * 0.45, oy + wt * 0.5), (ox + w * 0.70, oy + wt * 0.5), wt)
    draw_glazed_window(backend, (ox + w * 0.32, oy + d - wt * 0.5), (ox + w * 0.66, oy + d - wt * 0.5), wt)
    draw_glazed_window(backend, (ox + wt * 0.5, oy + d * 0.28), (ox + wt * 0.5, oy + d * 0.72), wt)
    draw_glazed_window(backend, (ox + w - wt * 0.5, oy + d * 0.72), (ox + w - wt * 0.5, oy + d * 0.90), wt)

    if include_furniture:
        # Minimalist architectural furniture blocks
        backend.insert_block("LOUNGE_CHAIR", (ox + wt + 1.4, oy + d - wt - 1.5), scale=1.1, rotation=0.0, layer="A-FURN")
        backend.insert_block("LOUNGE_CHAIR", (ox + wt + 2.6, oy + d - wt - 1.5), scale=1.1, rotation=0.0, layer="A-FURN")
        backend.insert_block("DESK_WORKSTATION", (ox + w - wt - 1.5, oy + wt + 1.2), scale=1.0, rotation=0.0, layer="A-FURN")
        # Dining table + bed outline
        backend.draw_rectangle((ox + wt + 1.2, oy + wt + 1.4), (ox + wt + 3.2, oy + wt + 2.4), layer="A-FURN", fillet_radius=0.06)
        backend.draw_rectangle(
            (ox + w - wt - 2.3, oy + d - wt - 2.2),
            (ox + w - wt - 0.3, oy + d - wt - 0.4),
            layer="A-FURN",
            fillet_radius=0.05,
        )
        backend.insert_block("NORTH_ARROW", (ox + w + 1.8, oy + d - 0.9), scale=1.0, rotation=0.0, layer="T-NOTE")

    # Chained exterior dimensions (Bottom & Left)
    dim_off_1 = -0.85
    dim_off_2 = -1.55
    backend.add_linear_dimension((ox, oy), (split_x, oy), base_offset=dim_off_1, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension((split_x, oy), (ox + w, oy), base_offset=dim_off_1, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, oy), (ox + w, oy), base_offset=dim_off_2, angle=0.0, layer="A-DIMS")

    backend.add_linear_dimension((ox, oy), (ox, split_y1), base_offset=0.85, angle=90.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, split_y1), (ox, split_y2), base_offset=0.85, angle=90.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, split_y2), (ox, oy + d), base_offset=0.85, angle=90.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, oy), (ox, oy + d), base_offset=1.55, angle=90.0, layer="A-DIMS")

    gross_area = round(w * d, 2)
    net_area = round(sum(r["net_area_m2"] for r in room_schedule), 2)
    return {
        "module": "floorplan",
        "gross_area_m2": gross_area,
        "net_area_m2": net_area,
        "efficiency_ratio": round(net_area / gross_area, 3),
        "columns_count": columns_drawn,
        "doors_count": 4,
        "windows_count": 4,
        "rooms": room_schedule,
    }


def generate_staircase(
    backend: BackendInterface,
    stair_type: str = "straight",
    floor_height: float = 3.06,
    width: float = 1.20,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Calculate and draw an ergonomic staircase checking Blondel's Law (2C + H ≈ 62–64 cm)."""
    ox, oy = float(origin[0]), float(origin[1])
    h_total = max(0.6, float(floor_height))
    w = max(0.8, float(width))

    # Optimal riser target ~ 0.175 m -> Blondel 2C + H = 0.63 m
    num_risers = max(3, round(h_total / 0.175))
    riser_m = h_total / num_risers
    tread_m = round(max(0.26, min(0.32, 0.63 - 2.0 * riser_m)), 4)
    blondel_cm = round((2.0 * riser_m + tread_m) * 100.0, 2)
    blondel_ok = 60.0 <= blondel_cm <= 65.0
    num_treads = max(2, num_risers - 1)

    kind = stair_type.lower().strip()
    if kind == "spiral":
        outer_r = max(1.0, w)
        inner_r = round(outer_r * 0.22, 3)
        backend.draw_circle((ox, oy), outer_r, layer="A-STAIR")
        backend.draw_circle((ox, oy), inner_r, layer="A-STAIR")
        sweep_deg = 300.0
        step_deg = sweep_deg / num_risers
        for i in range(num_risers + 1):
            ang = math.radians(i * step_deg)
            backend.draw_line(
                (ox + inner_r * math.cos(ang), oy + inner_r * math.sin(ang)),
                (ox + outer_r * math.cos(ang), oy + outer_r * math.sin(ang)),
                layer="A-STAIR",
            )
        mid_r = (inner_r + outer_r) * 0.55
        backend.draw_arc((ox, oy), mid_r, 0.0, sweep_deg, layer="A-DIMS")
        backend.add_text(
            f"SPIRAL {num_risers}C x {riser_m*100:.1f}cm | 2C+H={blondel_cm:.1f}cm",
            (ox, oy - outer_r - 0.35),
            height=0.14,
            layer="T-NOTE",
            align="CENTER",
        )
    elif kind == "u_shape":
        half_treads = max(2, num_treads // 2)
        flight_len = half_treads * tread_m
        gap = 0.20
        total_w = 2.0 * w + gap
        # Flight 1 + Landing + Flight 2
        backend.draw_rectangle((ox, oy), (ox + flight_len, oy + w), layer="A-STAIR")
        backend.draw_rectangle((ox + flight_len, oy), (ox + flight_len + w, oy + total_w), layer="A-STAIR")
        backend.draw_rectangle((ox, oy + w + gap), (ox + flight_len, oy + total_w), layer="A-STAIR")
        for i in range(1, half_treads):
            tx = ox + i * tread_m
            backend.draw_line((tx, oy), (tx, oy + w), layer="A-STAIR")
            backend.draw_line((tx, oy + w + gap), (tx, oy + total_w), layer="A-STAIR")
        # Climb line
        backend.draw_circle((ox + 0.12, oy + w * 0.5), 0.06, layer="A-DIMS")
        backend.draw_lwpolyline(
            [
                (ox + 0.12, oy + w * 0.5),
                (ox + flight_len + w * 0.5, oy + w * 0.5),
                (ox + flight_len + w * 0.5, oy + w + gap + w * 0.5),
                (ox + 0.15, oy + w + gap + w * 0.5),
            ],
            closed=False,
            layer="A-DIMS",
        )
        backend.add_text(
            f"ESC U | {num_risers}P | H={tread_m*100:.1f} C={riser_m*100:.1f} (2C+H={blondel_cm:.1f}cm)",
            (ox, oy - 0.30),
            height=0.14,
            layer="T-NOTE",
        )
    elif kind == "l_shape":
        n1 = max(2, num_treads // 2)
        n2 = max(2, num_treads - n1)
        len1 = n1 * tread_m
        len2 = n2 * tread_m
        backend.draw_rectangle((ox, oy), (ox + len1, oy + w), layer="A-STAIR")
        backend.draw_rectangle((ox + len1, oy), (ox + len1 + w, oy + w), layer="A-STAIR")
        backend.draw_rectangle((ox + len1, oy + w), (ox + len1 + w, oy + w + len2), layer="A-STAIR")
        for i in range(1, n1):
            backend.draw_line((ox + i * tread_m, oy), (ox + i * tread_m, oy + w), layer="A-STAIR")
        for j in range(1, n2):
            backend.draw_line((ox + len1, oy + w + j * tread_m), (ox + len1 + w, oy + w + j * tread_m), layer="A-STAIR")
        backend.draw_lwpolyline(
            [(ox + 0.1, oy + w * 0.5), (ox + len1 + w * 0.5, oy + w * 0.5), (ox + len1 + w * 0.5, oy + w + len2 - 0.1)],
            closed=False,
            layer="A-DIMS",
        )
        backend.add_text(
            f"ESC L | {num_risers}P | 2C+H={blondel_cm:.1f}cm",
            (ox, oy - 0.30),
            height=0.14,
            layer="T-NOTE",
        )
    else:
        flight_len = num_treads * tread_m
        backend.draw_rectangle((ox, oy), (ox + flight_len, oy + w), layer="A-STAIR")
        # Handrail offsets
        backend.draw_line((ox, oy + 0.05), (ox + flight_len, oy + 0.05), layer="A-STAIR")
        backend.draw_line((ox, oy + w - 0.05), (ox + flight_len, oy + w - 0.05), layer="A-STAIR")
        for i in range(1, num_treads):
            tx = ox + i * tread_m
            backend.draw_line((tx, oy), (tx, oy + w), layer="A-STAIR")
        # Upward climb line + arrow
        ym = oy + w * 0.5
        backend.draw_circle((ox + 0.12, ym), 0.06, layer="A-DIMS")
        backend.draw_line((ox + 0.12, ym), (ox + flight_len - 0.10, ym), layer="A-DIMS")
        backend.draw_lwpolyline(
            [(ox + flight_len - 0.28, ym + 0.12), (ox + flight_len - 0.10, ym), (ox + flight_len - 0.28, ym - 0.12)],
            closed=False,
            layer="A-DIMS",
        )
        backend.add_linear_dimension((ox, oy), (ox + flight_len, oy), base_offset=-0.45, angle=0.0, layer="A-DIMS")
        backend.add_text(
            f"{num_risers} CONTRAHUELLAS x {riser_m*100:.2f}cm | HUELLA {tread_m*100:.1f}cm | BLONDEL={blondel_cm:.1f}cm",
            (ox, oy + w + 0.22),
            height=0.14,
            layer="T-NOTE",
        )

    return {
        "stair_type": kind,
        "floor_height_m": h_total,
        "width_m": w,
        "num_risers": num_risers,
        "num_treads": num_treads,
        "riser_cm": round(riser_m * 100.0, 2),
        "tread_cm": round(tread_m * 100.0, 2),
        "blondel_2c_plus_h_cm": blondel_cm,
        "blondel_compliant": blondel_ok,
    }


def generate_structural_grid(
    backend: BackendInterface,
    x_axes: list[float],
    y_axes: list[float],
    bubble_radius: float = 0.42,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a structural reference grid with alphanumeric bubbles (A, B, C... / 1, 2, 3...) and dimensions."""
    ox, oy = float(origin[0]), float(origin[1])
    xs = sorted(ox + float(x) for x in x_axes)
    ys = sorted(oy + float(y) for y in y_axes)
    if len(xs) < 2 or len(ys) < 2:
        raise ValueError("x_axes and y_axes must each contain at least 2 coordinate positions.")

    ext = bubble_radius * 3.0
    x_min, x_max = xs[0], xs[-1]
    y_min, y_max = ys[0], ys[-1]

    x_labels: list[str] = []
    for idx, x in enumerate(xs):
        lbl = chr(ord("A") + (idx % 26)) + (str(idx // 26) if idx >= 26 else "")
        x_labels.append(lbl)
        backend.draw_line((x, y_min - ext), (x, y_max + ext), layer="S-GRID", linetype="CENTER")
        for by in (y_min - ext - bubble_radius, y_max + ext + bubble_radius):
            backend.draw_circle((x, by), bubble_radius, layer="S-GRID")
            backend.add_text(lbl, (x, by), height=bubble_radius * 0.85, layer="T-NOTE", align="CENTER")

    y_labels: list[str] = []
    for jdx, y in enumerate(ys):
        lbl = str(jdx + 1)
        y_labels.append(lbl)
        backend.draw_line((x_min - ext, y), (x_max + ext, y), layer="S-GRID", linetype="CENTER")
        for bx in (x_min - ext - bubble_radius, x_max + ext + bubble_radius):
            backend.draw_circle((bx, y), bubble_radius, layer="S-GRID")
            backend.add_text(lbl, (bx, y), height=bubble_radius * 0.85, layer="T-NOTE", align="CENTER")

    for i in range(len(xs) - 1):
        backend.add_linear_dimension((xs[i], y_max), (xs[i + 1], y_max), base_offset=ext * 0.55, angle=0.0, layer="A-DIMS")
    for j in range(len(ys) - 1):
        backend.add_linear_dimension((x_max, ys[j]), (x_max, ys[j + 1]), base_offset=-ext * 0.55, angle=90.0, layer="A-DIMS")

    return {
        "x_axes_labels": x_labels,
        "y_axes_labels": y_labels,
        "bay_count": (len(xs) - 1) * (len(ys) - 1),
    }


def generate_title_block(
    backend: BackendInterface,
    project: str = "CADFLOW ARCHITECTURAL SUITE",
    client: str = "STUDIO ZURICH / PRIVATE CLIENT",
    author: str = "CADFLOW MCP ENGINE",
    discipline: str = "ARCHITECTURE & ENGINEERING",
    scale: str = "1:50",
    sheet_number: str = "A-101",
    paper_size: str = "A3",
    origin: Point2D = (0.0, 0.0),
    drawing_scale_factor: float = 0.05,
) -> dict[str, Any]:
    """Generate a Swiss-European minimalist technical title block with DIN fold marks and inner frame."""
    p_key = paper_size.upper().strip()
    raw_w, raw_h = PAPER_DIMENSIONS_MM.get(p_key, PAPER_DIMENSIONS_MM["A3"])
    w = raw_w * drawing_scale_factor
    h = raw_h * drawing_scale_factor
    ox, oy = float(origin[0]), float(origin[1])

    margin = w * 0.025
    left_bind = w * 0.045

    # Outer paper trim & inner architectural frame
    backend.draw_rectangle((ox, oy), (ox + w, oy + h), layer="T-TITLE")
    ix0, iy0 = ox + left_bind, oy + margin
    ix1, iy1 = ox + w - margin, oy + h - margin
    backend.draw_rectangle((ix0, iy0), (ix1, iy1), layer="T-TITLE")

    # DIN 824 fold marks along outer margin
    tick = margin * 0.55
    for fx_frac in (0.25, 0.50, 0.75):
        fx = ox + w * fx_frac
        backend.draw_line((fx, oy), (fx, oy + tick), layer="T-TITLE")
        backend.draw_line((fx, oy + h - tick), (fx, oy + h), layer="T-TITLE")
    for fy_frac in (0.33, 0.66):
        fy = oy + h * fy_frac
        backend.draw_line((ox, fy), (ox + tick, fy), layer="T-TITLE")
        backend.draw_line((ox + w - tick, fy), (ox + w, fy), layer="T-TITLE")

    # Bottom-right Swiss horizontal studio cartouche
    tb_w = (ix1 - ix0) * 0.44
    tb_h = (iy1 - iy0) * 0.14
    tx0, ty0 = ix1 - tb_w, iy0
    backend.draw_rectangle((tx0, ty0), (ix1, ty0 + tb_h), layer="T-TITLE")

    # Internal minimalist dividers
    row1 = ty0 + tb_h * 0.36
    row2 = ty0 + tb_h * 0.68
    col_mid = tx0 + tb_w * 0.62
    col_sheet = tx0 + tb_w * 0.82
    backend.draw_line((tx0, row1), (ix1, row1), layer="T-TITLE")
    backend.draw_line((tx0, row2), (ix1, row2), layer="T-TITLE")
    backend.draw_line((col_mid, ty0), (col_mid, row2), layer="T-TITLE")
    backend.draw_line((col_sheet, ty0), (col_sheet, ty0 + tb_h), layer="T-TITLE")

    th_lbl = tb_h * 0.068
    th_val = tb_h * 0.092
    th_sheet = tb_h * 0.155
    pad = tb_w * 0.018
    today_iso = datetime.date.today().isoformat()

    backend.add_text("PROJECT", (tx0 + pad, ty0 + tb_h - th_lbl * 1.45), height=th_lbl, layer="A-DIMS")
    backend.add_text(project.upper()[:38], (tx0 + pad, row2 + tb_h * 0.08), height=th_val, layer="T-TITLE")

    backend.add_text("CLIENT", (tx0 + pad, row2 - th_lbl * 1.45), height=th_lbl, layer="A-DIMS")
    backend.add_text(client.upper()[:28], (tx0 + pad, row1 + tb_h * 0.08), height=th_val * 0.88, layer="T-NOTE")

    backend.add_text("DISCIPLINE", (col_mid + pad, row2 - th_lbl * 1.45), height=th_lbl, layer="A-DIMS")
    backend.add_text(discipline.upper()[:14], (col_mid + pad, row1 + tb_h * 0.08), height=th_val * 0.82, layer="T-NOTE")

    backend.add_text("AUTHOR / SYSTEM", (tx0 + pad, row1 - th_lbl * 1.45), height=th_lbl, layer="A-DIMS")
    backend.add_text(author.upper()[:28], (tx0 + pad, ty0 + tb_h * 0.09), height=th_val * 0.85, layer="T-NOTE")

    backend.add_text("SCALE / DATE", (col_mid + pad, row1 - th_lbl * 1.45), height=th_lbl, layer="A-DIMS")
    backend.add_text(f"{scale} | {today_iso}", (col_mid + pad, ty0 + tb_h * 0.09), height=th_val * 0.76, layer="T-NOTE")

    backend.add_text("SHEET", (col_sheet + pad, ty0 + tb_h - th_lbl * 1.45), height=th_lbl, layer="A-DIMS")
    backend.add_text(sheet_number.upper()[:7], ((col_sheet + ix1) * 0.5, ty0 + tb_h * 0.46), height=th_sheet, layer="T-TITLE", align="CENTER")
    backend.add_text(p_key, ((col_sheet + ix1) * 0.5, ty0 + tb_h * 0.14), height=th_lbl * 1.05, layer="A-DIMS", align="CENTER")

    return {
        "paper_size": p_key,
        "frame_bounds": [round(ox, 3), round(oy, 3), round(ox + w, 3), round(oy + h, 3)],
        "usable_canvas": [round(ix0, 3), round(iy0 + tb_h + margin, 3), round(ix1, 3), round(iy1, 3)],
        "sheet_number": sheet_number,
        "scale": scale,
    }
