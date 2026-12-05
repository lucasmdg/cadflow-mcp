"""Civil, Bioclimatic, Structural Detailing & Precision CNC Generators."""

from __future__ import annotations

import math
from typing import Any

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cadflow_mcp.backends.base import BackendInterface
from cadflow_mcp.models import Point2D

# Eurocode EN 10365 Standard Steel Profiles: (h_mm, b_mm, tw_mm, tf_mm, r_mm, area_cm2, Iy_cm4, Wel_y_cm3, mass_kg_m)
STEEL_PROFILES_DB: dict[str, tuple[float, float, float, float, float, float, float, float, float]] = {
    "IPE_200": (200.0, 100.0, 5.6, 8.5, 12.0, 28.5, 1943.0, 194.0, 22.4),
    "IPE_300": (300.0, 150.0, 7.1, 10.7, 15.0, 53.8, 8356.0, 557.0, 42.2),
    "IPE_400": (400.0, 180.0, 8.6, 13.5, 21.0, 84.5, 23130.0, 1160.0, 66.3),
    "HEB_200": (200.0, 200.0, 9.0, 15.0, 18.0, 78.1, 5696.0, 570.0, 61.3),
    "HEB_260": (260.0, 260.0, 10.0, 17.5, 24.0, 118.4, 14920.0, 1150.0, 93.0),
    "HEB_300": (300.0, 300.0, 11.0, 19.0, 27.0, 149.1, 25170.0, 1680.0, 117.0),
}


def generate_topographic_contours(
    backend: BackendInterface,
    width: float = 40.0,
    depth: float = 28.0,
    base_elevation: float = 100.0,
    relief_height: float = 8.0,
    contour_interval: float = 0.5,
    building_pad_bounds: tuple[float, float, float, float] | None = None,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a topographic site plan with major/minor elevation isolines, spot elevations, slope arrows, and optional graded pad."""
    ox, oy = float(origin[0]), float(origin[1])
    w = max(10.0, float(width))
    d = max(8.0, float(depth))
    dz = max(0.2, float(contour_interval))

    nx, ny = 70, 50
    xs = np.linspace(ox, ox + w, nx)
    ys = np.linspace(oy, oy + d, ny)
    xg, yg = np.meshgrid(xs, ys)

    # Smooth natural dual-ridge + valley topography
    xn = (xg - ox) / w
    yn = (yg - oy) / d
    zg = (
        base_elevation
        + relief_height * 0.58 * np.exp(-((xn - 0.28) ** 2 / 0.12 + (yn - 0.68) ** 2 / 0.14))
        + relief_height * 0.45 * np.exp(-((xn - 0.78) ** 2 / 0.16 + (yn - 0.30) ** 2 / 0.12))
        + relief_height * 0.22 * (xn * 0.6 + yn * 0.4)
    )

    pad = building_pad_bounds or (ox + w * 0.36, oy + d * 0.32, ox + w * 0.66, oy + d * 0.64)
    px0, py0, px1, py1 = pad
    pad_elev = round(float(np.mean(zg)), 2)

    # Flatten terrain across graded building pad with smooth embankment transition
    dist_x = np.maximum(0.0, np.maximum(px0 - xg, xg - px1))
    dist_y = np.maximum(0.0, np.maximum(py0 - yg, yg - py1))
    dist_pad = np.hypot(dist_x, dist_y)
    blend = np.clip(dist_pad / 2.6, 0.0, 1.0)
    zg = pad_elev * (1.0 - blend) + zg * blend

    z_min = float(np.min(zg))
    z_max = float(np.max(zg))
    levels = np.arange(math.floor(z_min / dz) * dz, math.ceil(z_max / dz) * dz + dz * 0.5, dz)

    # Extract contour polylines cleanly via offscreen matplotlib contour generator
    fig, ax = plt.subplots()
    cs = ax.contour(xg, yg, zg, levels=levels)
    plt.close(fig)

    minor_count = 0
    major_count = 0
    for lvl_idx, level_val in enumerate(cs.levels):
        is_major = (lvl_idx % 4 == 0)
        target_layer = "A-WALL" if is_major else "S-GRID"
        segs = cs.allsegs[lvl_idx]
        for seg in segs:
            if len(seg) < 3:
                continue
            pts = [(round(float(p[0]), 3), round(float(p[1]), 3)) for p in seg]
            backend.draw_lwpolyline(pts, closed=False, layer=target_layer)
            if is_major:
                major_count += 1
                mid = pts[len(pts) // 2]
                backend.add_text(f"+{level_val:.1f}", mid, height=w * 0.011, layer="A-DIMS", align="CENTER")
            else:
                minor_count += 1

    # Site boundary + Graded Building Pad + Cut/Fill batter ticks
    backend.draw_rectangle((ox, oy), (ox + w, oy + d), layer="T-TITLE")
    backend.draw_rectangle((px0, py0), (px1, py1), layer="A-DOOR")
    backend.draw_hatch([(px0, py0), (px1, py0), (px1, py1), (px0, py1)], pattern="ANSI31", scale=0.6, layer="A-WALL-PATT")
    backend.add_text(
        f"GRADED PAD FFL +{pad_elev:.2f}m",
        ((px0 + px1) * 0.5, (py0 + py1) * 0.5),
        height=w * 0.015,
        layer="T-NOTE",
        align="CENTER",
    )

    # Embankment batter ticks around pad
    step_t = max(1.2, (px1 - px0) / 8.0)
    tx = px0 + step_t * 0.5
    while tx < px1:
        backend.draw_line((tx, py1), (tx, py1 + 0.65), layer="A-DIMS")
        backend.draw_line((tx, py0), (tx, py0 - 0.65), layer="A-DIMS")
        tx += step_t

    backend.insert_block("NORTH_ARROW", (ox + w - 2.2, oy + d - 2.2), scale=1.8, layer="T-NOTE")
    backend.add_linear_dimension((ox, oy), (ox + w, oy), base_offset=-1.5, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, oy), (ox, oy + d), base_offset=1.5, angle=90.0, layer="A-DIMS")

    return {
        "site_dimensions_m": [w, d],
        "elevation_range_m": [round(z_min, 2), round(z_max, 2)],
        "pad_elevation_m": pad_elev,
        "contour_interval_m": dz,
        "major_contours": major_count,
        "minor_contours": minor_count,
    }


def generate_solar_sunpath_diagram(
    backend: BackendInterface,
    latitude_deg: float = 40.4,
    radius: float = 6.5,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a stereographic architectural sun-path bioclimatic chart for a specific latitude."""
    ox, oy = float(origin[0]), float(origin[1])
    lat = max(-66.0, min(66.0, float(latitude_deg)))
    lat_rad = math.radians(lat)
    r_horizon = max(2.5, float(radius))

    # Horizon circle + Altitude rings (15°, 30°, 45°, 60°, 75°)
    backend.draw_circle((ox, oy), r_horizon, layer="A-WALL")
    backend.draw_circle((ox, oy), r_horizon * 1.05, layer="S-GRID")
    for alt_deg in (15, 30, 45, 60, 75):
        alt_rad = math.radians(alt_deg)
        # Stereographic projection radius: R * cos(alt) / (1 + sin(alt))
        r_alt = r_horizon * math.cos(alt_rad) / (1.0 + math.sin(alt_rad))
        backend.draw_circle((ox, oy), r_alt, layer="S-GRID")
        backend.add_text(f"{alt_deg}°", (ox + 0.12, oy + r_alt + 0.08), height=r_horizon * 0.032, layer="A-DIMS")

    # Azimuth radial lines every 30° + Cardinal directions
    for az_deg in range(0, 360, 30):
        # Compass azimuth: 0=North (+Y), 90=East (+X), 180=South (-Y), 270=West (-X)
        ang = math.radians(90.0 - az_deg)
        backend.draw_line(
            (ox, oy),
            (ox + r_horizon * 1.05 * math.cos(ang), oy + r_horizon * 1.05 * math.sin(ang)),
            layer="S-GRID",
        )

    cardinals = [("N", 0.0), ("E", 90.0), ("S", 180.0), ("W", 270.0)]
    for lbl, az in cardinals:
        ang = math.radians(90.0 - az)
        px = ox + r_horizon * 1.16 * math.cos(ang)
        py = oy + r_horizon * 1.16 * math.sin(ang)
        backend.add_text(lbl, (px, py), height=r_horizon * 0.065, layer="T-TITLE", align="CENTER")

    def _solar_stereographic_xy(decl_deg: float, hour_solar: float) -> tuple[float, float] | None:
        decl = math.radians(decl_deg)
        hra = math.radians((hour_solar - 12.0) * 15.0)
        sin_alt = math.sin(lat_rad) * math.sin(decl) + math.cos(lat_rad) * math.cos(decl) * math.cos(hra)
        if sin_alt <= 0.0:
            return None
        alt = math.asin(min(1.0, sin_alt))
        cos_az = (math.sin(decl) - math.sin(alt) * math.sin(lat_rad)) / (max(1e-6, math.cos(alt) * math.cos(lat_rad)))
        cos_az = max(-1.0, min(1.0, cos_az))
        az_from_north = math.acos(cos_az)
        if hra > 0:
            az_from_north = 2.0 * math.pi - az_from_north
        r_proj = r_horizon * math.cos(alt) / (1.0 + math.sin(alt))
        theta_xy = math.pi * 0.5 - az_from_north
        return (ox + r_proj * math.cos(theta_xy), oy + r_proj * math.sin(theta_xy))

    # Plot Summer Solstice (+23.44°), Equinox (0°), Winter Solstice (-23.44°)
    seasons = [
        ("JUN 21 (+23.4°)", 23.44, "E-POWR"),
        ("MAR/SEP 21 (0°)", 0.0, "A-DOOR"),
        ("DEC 21 (-23.4°)", -23.44, "M-HVAC"),
    ]
    noon_altitudes: dict[str, float] = {}
    for s_name, decl_val, lyr in seasons:
        arc_pts: list[tuple[float, float]] = []
        for step in range(97):
            hr = 4.0 + (16.0 * step / 96.0)
            pt = _solar_stereographic_xy(decl_val, hr)
            if pt is not None:
                arc_pts.append(pt)
        if len(arc_pts) >= 3:
            backend.draw_lwpolyline(arc_pts, closed=False, layer=lyr)
        noon_alt = 90.0 - abs(lat - decl_val)
        noon_altitudes[s_name] = round(noon_alt, 2)

    # Hourly solar time curves (7h to 17h)
    for hr_int in range(7, 18):
        hr_pts: list[tuple[float, float]] = []
        for d_step in np.linspace(-23.44, 23.44, 15):
            pt = _solar_stereographic_xy(float(d_step), float(hr_int))
            if pt is not None:
                hr_pts.append(pt)
        if len(hr_pts) >= 2:
            backend.draw_lwpolyline(hr_pts, closed=False, layer="A-DIMS")
            top_pt = hr_pts[-1]
            backend.draw_circle(top_pt, r_horizon * 0.015, layer="E-POWR")
            backend.add_text(f"{hr_int}h", (top_pt[0], top_pt[1] + r_horizon * 0.035), height=r_horizon * 0.034, layer="T-NOTE", align="CENTER")

    backend.add_text(
        f"STEREOGRAPHIC SUN-PATH // LATITUDE {lat:.2f}°",
        (ox, oy - r_horizon * 1.28),
        height=r_horizon * 0.052,
        layer="T-NOTE",
        align="CENTER",
    )

    return {
        "latitude_deg": lat,
        "radius_m": r_horizon,
        "solar_noon_altitudes_deg": noon_altitudes,
    }


def generate_parking_and_site_layout(
    backend: BackendInterface,
    stalls_per_row: int = 8,
    rows: int = 2,
    stall_width: float = 2.50,
    stall_length: float = 5.00,
    aisle_width: float = 6.00,
    include_accessible_bay: bool = True,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate an architectural parking layout with numbered stalls, wheel stops, circulation arrows, and PMR/ADA accessible bay."""
    ox, oy = float(origin[0]), float(origin[1])
    n_stalls = max(2, int(stalls_per_row))
    n_rows = 2 if int(rows) >= 2 else 1
    sw = max(2.3, float(stall_width))
    sl = max(4.5, float(stall_length))
    aw = max(5.0, float(aisle_width))

    transfer_w = 1.50 if include_accessible_bay else 0.0
    total_w = n_stalls * sw + transfer_w
    total_d = sl * n_rows + aw

    # Asphalt lot perimeter + landscaped islands
    backend.draw_rectangle((ox - 0.8, oy - 0.8), (ox + total_w + 0.8, oy + total_d + 0.8), layer="A-WALL", fillet_radius=0.5)

    stall_counter = 0
    for r_idx in range(n_rows):
        y_base = oy if r_idx == 0 else (oy + sl + aw)
        wheel_y = (y_base + 0.55) if r_idx == 0 else (y_base + sl - 0.55)
        cur_x = ox

        for s_idx in range(n_stalls):
            stall_counter += 1
            is_pmr = include_accessible_bay and r_idx == 0 and s_idx == 0
            backend.draw_rectangle((cur_x, y_base), (cur_x + sw, y_base + sl), layer="A-FURN")
            # Concrete wheel stop bumper
            backend.draw_rectangle((cur_x + 0.35, wheel_y - 0.08), (cur_x + sw - 0.35, wheel_y + 0.08), layer="S-COLS")
            lbl = "PMR-01" if is_pmr else f"P-{stall_counter:02d}"
            backend.add_text(
                lbl,
                (cur_x + sw * 0.5, y_base + sl * 0.5),
                height=0.22,
                layer="A-DOOR" if is_pmr else "T-NOTE",
                align="CENTER",
            )
            cur_x += sw

            if is_pmr:
                # Hatched ADA/PMR transfer aisle
                t_poly = [(cur_x, y_base), (cur_x + transfer_w, y_base), (cur_x + transfer_w, y_base + sl), (cur_x, y_base + sl)]
                backend.draw_lwpolyline(t_poly, closed=True, layer="A-DOOR")
                backend.draw_hatch(t_poly, pattern="ANSI31", scale=0.35, angle=45.0, layer="A-DOOR")
                cur_x += transfer_w

    # Drive aisle centerline & circulation arrows
    aisle_mid_y = oy + sl + aw * 0.5
    backend.draw_line((ox, aisle_mid_y), (ox + total_w, aisle_mid_y), layer="S-GRID", linetype="DASHED")
    for frac in (0.25, 0.75):
        ax_p = ox + total_w * frac
        backend.draw_line((ax_p - 0.8, aisle_mid_y + 1.1), (ax_p + 0.8, aisle_mid_y + 1.1), layer="A-DIMS")
        backend.draw_lwpolyline(
            [(ax_p + 0.45, aisle_mid_y + 1.35), (ax_p + 0.8, aisle_mid_y + 1.1), (ax_p + 0.45, aisle_mid_y + 0.85)],
            closed=False,
            layer="A-DIMS",
        )

    backend.add_linear_dimension((ox, oy), (ox + total_w, oy), base_offset=-1.3, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, oy), (ox, oy + total_d), base_offset=1.3, angle=90.0, layer="A-DIMS")

    return {
        "total_stalls": stall_counter,
        "accessible_pmr_stalls": 1 if include_accessible_bay else 0,
        "footprint_m": [round(total_w, 2), round(total_d, 2)],
        "gross_lot_area_m2": round(total_w * total_d, 2),
    }


def generate_steel_profile_section(
    backend: BackendInterface,
    profile: str = "IPE_300",
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate an EN 10365 structural steel rolled I/H section with root fillets, section hatch, centroidal axes, and mechanical properties."""
    key = profile.upper().strip().replace("-", "_").replace(" ", "_")
    if key not in STEEL_PROFILES_DB:
        key = "IPE_300"
    h, b, tw, tf, r, area_cm2, iy_cm4, wel_cm3, mass_kg = STEEL_PROFILES_DB[key]
    ox, oy = float(origin[0]), float(origin[1])

    hw = h * 0.5
    bw = b * 0.5
    htw = tw * 0.5

    # Build 2D I/H profile closed contour with smooth root fillet arcs
    def _arc_pts(cx: float, cy: float, rad: float, a0: float, a1: float, steps: int = 5) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for s in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * (s / steps))
            out.append((ox + cx + rad * math.cos(ang), oy + cy + rad * math.sin(ang)))
        return out

    contour: list[tuple[float, float]] = [
        (ox - bw, oy - hw),
        (ox + bw, oy - hw),
        (ox + bw, oy - hw + tf),
    ]
    contour.extend(_arc_pts(htw + r, -hw + tf + r, r, 270.0, 180.0))
    contour.extend(_arc_pts(htw + r, hw - tf - r, r, 180.0, 90.0))
    contour.extend(
        [
            (ox + bw, oy + hw - tf),
            (ox + bw, oy + hw),
            (ox - bw, oy + hw),
            (ox - bw, oy + hw - tf),
        ]
    )
    contour.extend(_arc_pts(-htw - r, hw - tf - r, r, 90.0, 0.0))
    contour.extend(_arc_pts(-htw - r, -hw + tf + r, r, 0.0, -90.0))
    contour.append((ox - bw, oy - hw + tf))

    backend.draw_lwpolyline(contour, closed=True, layer="S-COLS")
    backend.draw_hatch(contour, pattern="ANSI31", scale=max(1.0, h * 0.04), angle=45.0, layer="A-WALL-PATT")

    # Centroidal axes Y-Y and Z-Z
    ext = h * 0.65
    backend.draw_line((ox - bw * 1.35, oy), (ox + bw * 1.35, oy), layer="S-GRID", linetype="CENTER")
    backend.draw_line((ox, oy - ext), (ox, oy + ext), layer="S-GRID", linetype="CENTER")
    backend.add_text("y", (ox + bw * 1.42, oy), height=h * 0.045, layer="A-DIMS", align="CENTER")
    backend.add_text("z", (ox, oy + ext + h * 0.05), height=h * 0.045, layer="A-DIMS", align="CENTER")

    # Overall dimensions (mm)
    backend.add_linear_dimension((ox - bw, oy - hw), (ox + bw, oy - hw), base_offset=-h * 0.16, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension((ox - bw, oy - hw), (ox - bw, oy + hw), base_offset=b * 0.28, angle=90.0, layer="A-DIMS")

    backend.add_text(
        f"{key.replace('_', ' ')} // A={area_cm2}cm2  Iy={iy_cm4:.0f}cm4  Wel={wel_cm3:.0f}cm3  G={mass_kg}kg/m",
        (ox, oy - hw - h * 0.28),
        height=h * 0.042,
        layer="T-NOTE",
        align="CENTER",
    )

    return {
        "profile": key,
        "height_mm": h,
        "width_mm": b,
        "web_tw_mm": tw,
        "flange_tf_mm": tf,
        "area_cm2": area_cm2,
        "inertia_Iy_cm4": iy_cm4,
        "elastic_modulus_Wel_cm3": wel_cm3,
        "mass_kg_m": mass_kg,
    }


def generate_foundation_footing(
    backend: BackendInterface,
    width_m: float = 2.20,
    depth_m: float = 2.20,
    height_m: float = 0.65,
    col_size_m: float = 0.40,
    rebar_spacing_m: float = 0.18,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a reinforced concrete isolated pad footing (Plan + Elevation Section with bottom rebar & column dowels)."""
    ox, oy = float(origin[0]), float(origin[1])
    w = max(1.0, float(width_m))
    d = max(1.0, float(depth_m))
    h = max(0.35, float(height_m))
    c = max(0.25, min(w * 0.5, float(col_size_m)))
    cover = 0.05

    # 1) PLAN VIEW (Bottom-Left)
    backend.draw_rectangle((ox, oy), (ox + w, oy + d), layer="S-COLS")
    pcx, pcy = ox + w * 0.5, oy + d * 0.5
    backend.draw_rectangle((pcx - c * 0.5, pcy - c * 0.5), (pcx + c * 0.5, pcy + c * 0.5), layer="S-COLS")
    backend.draw_hatch(
        [(pcx - c * 0.5, pcy - c * 0.5), (pcx + c * 0.5, pcy - c * 0.5), (pcx + c * 0.5, pcy + c * 0.5), (pcx - c * 0.5, pcy + c * 0.5)],
        pattern="SOLID",
        layer="S-COLS",
    )

    # Rebar grid lines in plan
    n_bars_x = max(4, int((w - 2 * cover) / rebar_spacing_m) + 1)
    n_bars_y = max(4, int((d - 2 * cover) / rebar_spacing_m) + 1)
    for i in range(n_bars_x):
        bx = ox + cover + i * ((w - 2 * cover) / (n_bars_x - 1))
        backend.draw_line((bx, oy + cover), (bx, oy + d - cover), layer="A-DOOR")
    for j in range(n_bars_y):
        by = oy + cover + j * ((d - 2 * cover) / (n_bars_y - 1))
        backend.draw_line((ox + cover, by), (ox + w - cover, by), layer="E-POWR")

    backend.add_linear_dimension((ox, oy), (ox + w, oy), base_offset=-0.35, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, oy), (ox, oy + d), base_offset=0.35, angle=90.0, layer="A-DIMS")
    backend.add_text("PLANTA ZAPATA HA-25", (pcx, oy - 0.62), height=0.11, layer="T-NOTE", align="CENTER")

    # 2) ELEVATION SECTION VIEW (Right of Plan)
    sx = ox + w + 1.10
    sy = oy + 0.35
    # 10 cm lean blinding concrete (Hormigón de limpieza HL-150)
    backend.draw_rectangle((sx - 0.10, sy - 0.10), (sx + w + 0.10, sy), layer="A-WALL-PATT")
    # Main RC footing block + Column stub
    backend.draw_rectangle((sx, sy), (sx + w, sy + h), layer="S-COLS")
    scx = sx + w * 0.5
    col_stub_h = 0.95
    backend.draw_lwpolyline(
        [(scx - c * 0.5, sy + h), (scx - c * 0.5, sy + h + col_stub_h), (scx + c * 0.5, sy + h + col_stub_h), (scx + c * 0.5, sy + h)],
        closed=False,
        layer="S-COLS",
    )

    # Bottom flexural reinforcement bar with 90° end hooks + transverse bar dots
    ry = sy + cover
    hook_h = h * 0.45
    backend.draw_lwpolyline(
        [(sx + cover, ry + hook_h), (sx + cover, ry), (sx + w - cover, ry), (sx + w - cover, ry + hook_h)],
        closed=False,
        layer="A-DOOR",
    )
    for i in range(n_bars_x):
        bx = sx + cover + i * ((w - 2 * cover) / (n_bars_x - 1))
        backend.draw_circle((bx, ry + 0.022), 0.014, layer="E-POWR")

    # Column starter dowels (Esperas con patilla) & stirrups
    for sign in (-1.0, 1.0):
        dx_bar = scx + sign * (c * 0.5 - cover)
        backend.draw_lwpolyline(
            [(dx_bar + sign * 0.22, ry + 0.04), (dx_bar, ry + 0.04), (dx_bar, sy + h + col_stub_h - 0.05)],
            closed=False,
            layer="A-DOOR",
        )
    for st_i in range(5):
        sty = sy + h + 0.12 + st_i * 0.18
        backend.draw_line((scx - c * 0.5 + cover, sty), (scx + c * 0.5 - cover, sty), layer="E-POWR")

    backend.add_linear_dimension((sx + w, sy), (sx + w, sy + h), base_offset=-0.35, angle=90.0, layer="A-DIMS")
    backend.add_text(
        f"SECCION A-A // {n_bars_x}Ø16 c/{int(rebar_spacing_m*100)}cm B500S",
        (scx, sy - 0.35),
        height=0.11,
        layer="T-NOTE",
        align="CENTER",
    )

    concrete_vol = round(w * d * h, 3)
    return {
        "footing_dimensions_m": [w, d, h],
        "column_size_m": c,
        "concrete_volume_m3": concrete_vol,
        "rebar_mesh_count": [n_bars_x, n_bars_y],
    }


def generate_cnc_enclosure_plate(
    backend: BackendInterface,
    width_mm: float = 220.0,
    height_mm: float = 140.0,
    corner_radius_mm: float = 8.0,
    mounting_hole_d_mm: float = 4.2,
    origin: Point2D = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a precision CNC / Laser-cut anodized aluminum instrument front plate with M4 bosses, OLED cutout, ports, and cooling louvers."""
    ox, oy = float(origin[0]), float(origin[1])
    w = max(80.0, float(width_mm))
    h = max(60.0, float(height_mm))
    cr = min(w * 0.15, float(corner_radius_mm))
    hd = max(2.0, float(mounting_hole_d_mm))

    # Outer filleted plate profile
    backend.draw_rectangle((ox, oy), (ox + w, oy + h), layer="M-MECH", fillet_radius=cr)

    # 4 Corner M4 mounting holes + countersink circles + crosshairs
    inset = max(cr + 4.0, 10.0)
    mount_pts = [
        (ox + inset, oy + inset),
        (ox + w - inset, oy + inset),
        (ox + w - inset, oy + h - inset),
        (ox + inset, oy + h - inset),
    ]
    for mx, my in mount_pts:
        backend.draw_circle((mx, my), hd * 0.5, layer="M-MECH")
        backend.draw_circle((mx, my), hd * 0.95, layer="A-DIMS")
        backend.draw_line((mx - hd * 1.4, my), (mx + hd * 1.4, my), layer="S-GRID", linetype="CENTER")
        backend.draw_line((mx, my - hd * 1.4), (mx, my + hd * 1.4), layer="S-GRID", linetype="CENTER")

    # OLED Display precision window (Top-Left)
    oled_x0, oled_y0 = ox + w * 0.12, oy + h * 0.52
    oled_w, oled_h = w * 0.36, h * 0.28
    backend.draw_rectangle((oled_x0, oled_y0), (oled_x0 + oled_w, oled_y0 + oled_h), layer="A-DOOR", fillet_radius=1.5)
    backend.add_text("OLED VIEWPORT", (oled_x0 + oled_w * 0.5, oled_y0 + oled_h * 0.5), height=3.2, layer="T-NOTE", align="CENTER")

    # Rotary Encoder shaft bore + key flat + USB-C & RJ45 cutouts (Bottom-Left)
    enc_x, enc_y = ox + w * 0.20, oy + h * 0.26
    backend.draw_circle((enc_x, enc_y), 3.6, layer="M-MECH")
    backend.draw_circle((enc_x, enc_y), 11.0, layer="S-GRID")
    # USB-C stadium slot
    usb_x, usb_y = ox + w * 0.38, oy + h * 0.22
    backend.draw_rectangle((usb_x, usb_y), (usb_x + 9.2, usb_y + 3.4), layer="A-DOOR", fillet_radius=1.6)
    # RJ45 Ethernet cutout
    rj_x, rj_y = ox + w * 0.36, oy + h * 0.32
    backend.draw_rectangle((rj_x, rj_y), (rj_x + 16.0, rj_y + 13.5), layer="A-DOOR", fillet_radius=0.5)

    # Thermal ventilation stadium slots array (Right half)
    slot_x0 = ox + w * 0.58
    slot_w = w * 0.28
    slot_h = 3.2
    n_slots = 8
    for s_i in range(n_slots):
        sy = oy + h * 0.22 + s_i * ((h * 0.56) / (n_slots - 1))
        backend.draw_rectangle((slot_x0, sy), (slot_x0 + slot_w, sy + slot_h), layer="M-MECH", fillet_radius=1.5)

    backend.add_linear_dimension((ox, oy), (ox + w, oy), base_offset=-14.0, angle=0.0, layer="A-DIMS")
    backend.add_linear_dimension((ox, oy), (ox, oy + h), base_offset=14.0, angle=90.0, layer="A-DIMS")
    backend.add_text(
        f"CNC AL-6061-T6 PANEL // {w:.1f}x{h:.1f}mm // TOL ISO 2768-mK",
        (ox + w * 0.5, oy + h + 8.0),
        height=3.6,
        layer="T-NOTE",
        align="CENTER",
    )

    return {
        "plate_dimensions_mm": [w, h],
        "mounting_holes": 4,
        "ventilation_slots": n_slots,
        "material_spec": "AL-6061-T6 Anodized",
    }
