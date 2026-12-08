"""Swiss Minimalist Axonometric Wireframe, Exploded BIM Diagram, Competition Board & Style Polish Generators."""

from __future__ import annotations

import math
from typing import Any, Literal

from cadflow_mcp.backends.base import BaseCADBackend
from cadflow_mcp.models import LayerSpec

AxonProjectionMode = Literal["isometric_30", "military_45", "cabinet_oblique"]


def _project_point(
    x: float,
    y: float,
    z: float,
    mode: AxonProjectionMode = "isometric_30",
    origin: tuple[float, float] = (0.0, 0.0),
) -> tuple[float, float]:
    """Project a 3D world point (x, y, z) onto a crisp 2D technical axonometric plane."""
    ox, oy = origin
    if mode == "military_45":
        ang = math.radians(45.0)
        px = ox + (x - y) * math.cos(ang)
        py = oy + (x + y) * math.sin(ang) * 0.65 + z
        return (round(px, 4), round(py, 4))
    if mode == "cabinet_oblique":
        ang = math.radians(30.0)
        px = ox + x + 0.5 * y * math.cos(ang)
        py = oy + z + 0.5 * y * math.sin(ang)
        return (round(px, 4), round(py, 4))
    # Default: Classic 30°/30° Swiss Isometric Wireframe
    cos30 = math.cos(math.radians(30.0))
    sin30 = 0.5
    px = ox + (x - y) * cos30
    py = oy + (x + y) * sin30 + z
    return (round(px, 4), round(py, 4))


def _ensure_swiss_axon_layers(backend: BaseCADBackend) -> None:
    """Configure ultra-fine Swiss hairline layer hierarchy for axonometric & competition drawings."""
    specs = [
        LayerSpec(name="A-AXON-GRID", color_index=4, true_color_rgb=(56, 189, 248), lineweight=9, linetype="CONTINUOUS"),
        LayerSpec(name="A-AXON-GUIDE", color_index=4, true_color_rgb=(34, 211, 238), lineweight=9, linetype="DASHED"),
        LayerSpec(name="A-AXON-WALL", color_index=7, true_color_rgb=(244, 244, 246), lineweight=25, linetype="CONTINUOUS"),
        LayerSpec(name="A-AXON-GLAZ", color_index=4, true_color_rgb=(125, 211, 252), lineweight=15, linetype="CONTINUOUS"),
        LayerSpec(name="A-AXON-ROOF", color_index=8, true_color_rgb=(161, 161, 170), lineweight=18, linetype="CONTINUOUS"),
        LayerSpec(name="A-AXON-DIMS", color_index=8, true_color_rgb=(113, 113, 122), lineweight=13, linetype="CONTINUOUS"),
    ]
    for sp in specs:
        backend.ensure_layer(sp)


def _draw_wireframe_box(
    backend: BaseCADBackend,
    x0: float,
    y0: float,
    z0: float,
    x1: float,
    y1: float,
    z1: float,
    mode: AxonProjectionMode,
    layer: str,
    origin: tuple[float, float] = (0.0, 0.0),
) -> int:
    b0 = [_project_point(x0, y0, z0, mode, origin), _project_point(x1, y0, z0, mode, origin), _project_point(x1, y1, z0, mode, origin), _project_point(x0, y1, z0, mode, origin)]
    b1 = [_project_point(x0, y0, z1, mode, origin), _project_point(x1, y0, z1, mode, origin), _project_point(x1, y1, z1, mode, origin), _project_point(x0, y1, z1, mode, origin)]
    backend.draw_lwpolyline(b0, closed=True, layer=layer)
    backend.draw_lwpolyline(b1, closed=True, layer=layer)
    for k in range(4):
        backend.draw_line(b0[k], b1[k], layer=layer)
    return 6


def generate_axonometric_wireframe(
    backend: BaseCADBackend,
    width_m: float = 12.0,
    depth_m: float = 9.0,
    wall_height_m: float = 2.9,
    projection: AxonProjectionMode = "isometric_30",
    grid_extension_cells: int = 7,
    origin: tuple[float, float] = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate an iconic Swiss-minimalist isometric architectural wireframe with extending cyan construction grid."""
    _ensure_swiss_axon_layers(backend)
    primitives = 0

    # 1. Extending cyan isometric construction grid (shifted toward right/front like classic Swiss CAD art)
    step = 1.5
    g_min_x, g_max_x = -step, width_m + grid_extension_cells * step
    g_min_y, g_max_y = -2 * step, depth_m + (grid_extension_cells // 2) * step

    gx = g_min_x
    while gx <= g_max_x + 1e-6:
        p1 = _project_point(gx, g_min_y, 0.0, projection, origin)
        p2 = _project_point(gx, g_max_y, 0.0, projection, origin)
        backend.draw_line(p1, p2, layer="A-AXON-GRID")
        primitives += 1
        gx += step

    gy = g_min_y
    while gy <= g_max_y + 1e-6:
        p1 = _project_point(g_min_x, gy, 0.0, projection, origin)
        p2 = _project_point(g_max_x, gy, 0.0, projection, origin)
        backend.draw_line(p1, p2, layer="A-AXON-GRID")
        primitives += 1
        gy += step

    # 2. Plinth slab
    primitives += _draw_wireframe_box(backend, -0.25, -0.25, -0.22, width_m + 0.25, depth_m + 0.25, 0.0, projection, "A-AXON-ROOF", origin)

    # 3. Interlocking modernist architectural volumes (L-courtyard pavilion)
    wt = 0.24
    volumes = [
        # Main living pavilion
        (0.0, 0.0, 0.0, width_m * 0.62, wt, wall_height_m, "A-AXON-WALL"),
        (0.0, 0.0, 0.0, wt, depth_m, wall_height_m, "A-AXON-WALL"),
        (0.0, depth_m - wt, 0.0, width_m, depth_m, wall_height_m, "A-AXON-WALL"),
        (width_m - wt, depth_m * 0.38, 0.0, width_m, depth_m, wall_height_m, "A-AXON-WALL"),
        # Elevated studio core (taller volume)
        (width_m * 0.42, depth_m * 0.38, 0.0, width_m * 0.92, depth_m * 0.38 + wt, wall_height_m * 1.22, "A-AXON-WALL"),
        (width_m * 0.42, depth_m * 0.38, 0.0, width_m * 0.42 + wt, depth_m * 0.92, wall_height_m * 1.22, "A-AXON-WALL"),
        # Courtyard glass curtain wall & mullions
        (width_m * 0.62, 0.0, 0.0, width_m, depth_m * 0.38, wall_height_m * 0.88, "A-AXON-GLAZ"),
    ]
    for vx0, vy0, vz0, vx1, vy1, vz1, lyr in volumes:
        primitives += _draw_wireframe_box(backend, vx0, vy0, vz0, vx1, vy1, vz1, projection, lyr, origin)

    # Vertical glazing mullions
    for m_idx in range(1, 5):
        mx = width_m * 0.62 + (width_m * 0.38) * (m_idx / 5.0)
        backend.draw_line(
            _project_point(mx, 0.0, 0.0, projection, origin),
            _project_point(mx, 0.0, wall_height_m * 0.88, projection, origin),
            layer="A-AXON-GLAZ",
        )
        primitives += 1

    # 4. Minimalist isometric extension & dimension lines
    off = 1.35
    d_a = _project_point(0.0, -off, 0.0, projection, origin)
    d_b = _project_point(width_m, -off, 0.0, projection, origin)
    backend.draw_line(_project_point(0.0, 0.0, 0.0, projection, origin), d_a, layer="A-AXON-DIMS")
    backend.draw_line(_project_point(width_m, 0.0, 0.0, projection, origin), d_b, layer="A-AXON-DIMS")
    backend.draw_line(d_a, d_b, layer="A-AXON-DIMS")
    mid_ab = ((d_a[0] + d_b[0]) * 0.5, (d_a[1] + d_b[1]) * 0.5 - 0.35)
    backend.add_text(f"{width_m:.2f} m", mid_ab, height=0.24, layer="A-AXON-DIMS", align="CENTER")

    d_c = _project_point(-off, 0.0, 0.0, projection, origin)
    d_d = _project_point(-off, depth_m, 0.0, projection, origin)
    backend.draw_line(_project_point(0.0, 0.0, 0.0, projection, origin), d_c, layer="A-AXON-DIMS")
    backend.draw_line(_project_point(0.0, depth_m, 0.0, projection, origin), d_d, layer="A-AXON-DIMS")
    backend.draw_line(d_c, d_d, layer="A-AXON-DIMS")
    mid_cd = ((d_c[0] + d_d[0]) * 0.5 - 0.45, (d_c[1] + d_d[1]) * 0.5)
    backend.add_text(f"{depth_m:.2f} m", mid_cd, height=0.24, layer="A-AXON-DIMS", align="CENTER")

    return {
        "generator": "axonometric_wireframe",
        "projection": projection,
        "dimensions_m": [width_m, depth_m, wall_height_m],
        "primitives_created": primitives + 8,
    }


def generate_exploded_bim_axonometric(
    backend: BaseCADBackend,
    width_m: float = 10.0,
    depth_m: float = 7.5,
    tier_gap_m: float = 4.6,
    origin: tuple[float, float] = (0.0, 0.0),
) -> dict[str, Any]:
    """Generate a 4-tier exploded axonometric BIM coordination diagram with vertical dashed projection lines."""
    _ensure_swiss_axon_layers(backend)
    mode: AxonProjectionMode = "isometric_30"

    z_tier0 = 0.0
    z_tier1 = tier_gap_m
    z_tier2 = tier_gap_m * 2.0
    z_tier3 = tier_gap_m * 3.0

    # Tier 0: Structural Foundation Slab & Column Grid
    _draw_wireframe_box(backend, 0.0, 0.0, z_tier0 - 0.30, width_m, depth_m, z_tier0, mode, "A-AXON-ROOF", origin)
    for gx in (0.0, width_m * 0.5, width_m):
        backend.draw_line(_project_point(gx, -0.8, z_tier0, mode, origin), _project_point(gx, depth_m + 0.8, z_tier0, mode, origin), layer="A-AXON-GRID")
    for gy in (0.0, depth_m * 0.5, depth_m):
        backend.draw_line(_project_point(-0.8, gy, z_tier0, mode, origin), _project_point(width_m + 0.8, gy, z_tier0, mode, origin), layer="A-AXON-GRID")

    # Tier 1: Architectural Walls & Glazed Core
    _draw_wireframe_box(backend, 0.0, 0.0, z_tier1, width_m, 0.22, z_tier1 + 2.6, mode, "A-AXON-WALL", origin)
    _draw_wireframe_box(backend, 0.0, 0.0, z_tier1, 0.22, depth_m, z_tier1 + 2.6, mode, "A-AXON-WALL", origin)
    _draw_wireframe_box(backend, width_m * 0.45, 0.22, z_tier1, width_m * 0.45 + 0.20, depth_m, z_tier1 + 2.6, mode, "A-AXON-WALL", origin)
    _draw_wireframe_box(backend, 0.22, depth_m - 0.18, z_tier1, width_m, depth_m, z_tier1 + 2.4, mode, "A-AXON-GLAZ", origin)

    # Tier 2: MEP / ICT / HVAC Backbone Loop
    mep_pts = [
        _project_point(1.2, 1.2, z_tier2 + 0.4, mode, origin),
        _project_point(width_m - 1.2, 1.2, z_tier2 + 0.4, mode, origin),
        _project_point(width_m - 1.2, depth_m - 1.2, z_tier2 + 0.4, mode, origin),
        _project_point(width_m * 0.5, depth_m - 1.2, z_tier2 + 0.4, mode, origin),
    ]
    backend.draw_lwpolyline(mep_pts, closed=False, layer="A-AXON-GLAZ")
    _draw_wireframe_box(backend, 0.8, 0.8, z_tier2, 2.2, 2.0, z_tier2 + 1.1, mode, "A-AXON-GLAZ", origin)

    # Tier 3: Space-Frame Structural Roof & PV Canopy
    _draw_wireframe_box(backend, -0.4, -0.4, z_tier3, width_m + 0.4, depth_m + 0.4, z_tier3 + 0.35, mode, "A-AXON-WALL", origin)
    for k in range(1, 6):
        rx = (width_m / 6.0) * k
        backend.draw_line(
            _project_point(rx, -0.4, z_tier3 + 0.35, mode, origin),
            _project_point(rx, depth_m + 0.4, z_tier3 + 0.35, mode, origin),
            layer="A-AXON-ROOF",
        )

    # Vertical dashed cyan projection lines connecting all 4 tiers at corners
    for cx, cy in ((0.0, 0.0), (width_m, 0.0), (width_m, depth_m), (0.0, depth_m)):
        backend.draw_line(
            _project_point(cx, cy, z_tier0, mode, origin),
            _project_point(cx, cy, z_tier3, mode, origin),
            layer="A-AXON-GUIDE",
            linetype="DASHED",
        )

    # Minimalist tier labels
    labels = [
        (z_tier0, "01 // FOUNDATION & GRID"),
        (z_tier1 + 1.1, "02 // ARCHITECTURAL ENVELOPE"),
        (z_tier2 + 0.5, "03 // MEP · ICT · REBT"),
        (z_tier3 + 0.2, "04 // ROOF SPACE-FRAME"),
    ]
    for z_val, text in labels:
        lp = _project_point(width_m + 1.6, 0.0, z_val, mode, origin)
        backend.add_text(text, lp, height=0.26, layer="A-AXON-DIMS")

    return {
        "generator": "exploded_bim_axonometric",
        "tiers": 4,
        "tier_gap_m": tier_gap_m,
    }


def generate_swiss_competition_board(
    backend: BaseCADBackend,
    project_name: str = "PAVILION ZURICH // 04",
    width_m: float = 10.8,
    depth_m: float = 7.6,
) -> dict[str, Any]:
    """Compose a complete Golden-Ratio Swiss Architectural Competition Panel (Plan + Elevation + Axonometric + Legend)."""
    from cadflow_mcp.generators.architecture import generate_floorplan_module, generate_structural_grid

    _ensure_swiss_axon_layers(backend)

    # Outer razor-thin A1 sheet border (36m x 22m modelspace composition)
    backend.draw_rectangle((0.0, 0.0), (36.0, 22.0), layer="A-AXON-DIMS")
    backend.draw_line((0.0, 2.2), (36.0, 2.2), layer="A-AXON-DIMS")
    backend.draw_line((18.5, 2.2), (18.5, 22.0), layer="A-AXON-DIMS")

    # Top-Left Quadrant: Architectural Floorplan + Structural Grid
    generate_structural_grid(backend, [0.0, width_m * 0.5, width_m], [0.0, depth_m * 0.5, depth_m], origin=(2.4, 11.2))
    generate_floorplan_module(backend, width=width_m, depth=depth_m, origin=(2.4, 11.2), include_furniture=True)
    backend.add_text("01 · GROUND FLOOR PLAN  1:100", (2.4, 10.1), height=0.26, layer="A-AXON-DIMS")

    # Bottom-Left Quadrant: Minimalist South Elevation & Section Profile
    ex, ey = 2.4, 4.2
    backend.draw_line((ex - 1.0, ey), (ex + width_m + 1.5, ey), layer="A-AXON-WALL")
    backend.draw_rectangle((ex, ey), (ex + width_m, ey + 3.1), layer="A-AXON-WALL")
    backend.draw_rectangle((ex + width_m * 0.42, ey), (ex + width_m * 0.90, ey + 3.85), layer="A-AXON-WALL")
    for m in range(1, 7):
        gx = ex + (width_m / 7.0) * m
        backend.draw_line((gx, ey), (gx, ey + 3.1), layer="A-AXON-GLAZ")
    backend.add_text("02 · SOUTH LONGITUDINAL ELEVATION  1:100", (2.4, 3.2), height=0.26, layer="A-AXON-DIMS")

    # Right Half: Full Swiss Isometric Wireframe with Cyan Construction Grid
    generate_axonometric_wireframe(
        backend,
        width_m=width_m * 0.85,
        depth_m=depth_m * 0.85,
        wall_height_m=2.8,
        grid_extension_cells=5,
        origin=(26.2, 7.2),
    )
    backend.add_text("03 · AXONOMETRIC SPATIAL PROJECTION", (19.6, 3.2), height=0.26, layer="A-AXON-DIMS")

    # Minimalist Swiss Footer Strip (Zero clutter)
    backend.add_text(project_name, (1.2, 0.95), height=0.38, layer="A-AXON-WALL")
    backend.add_text(
        f"NET AREA: {round(width_m * depth_m * 0.86, 1)} M2   //   ISO 13567 · CTE-SUA   //   CADFLOW MCP v5.0",
        (18.5, 0.98),
        height=0.24,
        layer="A-AXON-DIMS",
    )

    return {
        "generator": "swiss_competition_board",
        "project": project_name,
        "views_composed": ["floorplan", "south_elevation", "isometric_wireframe", "minimal_title_strip"],
    }


def apply_minimalist_style_polish(backend: BaseCADBackend) -> dict[str, Any]:
    """Normalize all active layers to quiet Swiss hairline weights & slate-cyan technical palette."""
    _ensure_swiss_axon_layers(backend)
    doc = backend.export_ezdxf_doc()
    polished = 0
    weight_map = {
        "S-GRID": (9, (56, 189, 248)),
        "A-DIMS": (13, (113, 113, 122)),
        "A-FURN": (15, (161, 161, 170)),
        "A-WIND": (15, (125, 211, 252)),
        "A-DOOR": (18, (212, 212, 216)),
        "A-WALL": (30, (244, 244, 246)),
        "T-TITLE": (18, (244, 244, 246)),
        "T-NOTE": (15, (161, 161, 170)),
    }
    for layer in doc.layers:
        lname = layer.dxf.name.upper()
        if lname in weight_map:
            lw, rgb = weight_map[lname]
            layer.dxf.lineweight = lw
            layer.rgb = rgb
            polished += 1
    return {"polished_layers": polished, "palette": "swiss_obsidian_hairline"}
