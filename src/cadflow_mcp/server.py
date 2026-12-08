"""CADFlow MCP Server: Universal stdio, SSE, and Streamable HTTP Server with Tools, Resources, Prompts, and Plugins."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from mcp.server.mcpserver import Image, MCPServer
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from cadflow_mcp.backends.base import create_backend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators import engine as calc_engine
from cadflow_mcp.calculators import simulators as calc_sim
from cadflow_mcp.generators import architecture as gen_arch
from cadflow_mcp.generators import education as gen_edu
from cadflow_mcp.generators import engineering as gen_eng
from cadflow_mcp.generators import improvisation as gen_improv
from cadflow_mcp.generators import site_civil as gen_site
from cadflow_mcp.models import (
    ColorThemeName,
    RenderThemeName,
    StandardName,
    UnitsName,
    ViewportMode,
    build_standard_layers,
)
from cadflow_mcp.plugins_loader import load_plugins_from_directory
from cadflow_mcp.state import GLOBAL_STATE, TrackedOperation
from cadflow_mcp.vision import timelapse as vis_timelapse
from cadflow_mcp.vision import vectorizer as vis_vec

SERVER_INSTRUCTIONS = (
    "CADFlow MCP — Swiss Technical Precision Automation Suite for AutoCAD (COM/ActiveX) and Headless DXF. "
    "Always call `setup_project_standards` before creating new architectural or engineering sheets so layer "
    "hierarchies, lineweights, and linetypes adhere to ISO 13567 / Swiss Minimal standards. "
    "Use `capture_visual_feedback` to inspect your drawing visually and `audit_drawing_intelligence` to verify quality."
)


class BearerTokenMiddleware(BaseHTTPMiddleware):
    """Optional Bearer token security middleware for SSE / Streamable HTTP local AI deployments."""

    def __init__(self, app: Any, api_key: str) -> None:
        super().__init__(app)
        self.api_key = api_key

    async def dispatch(self, request: Request, call_next: Any) -> Any:
        if request.method == "OPTIONS" or request.url.path == "/health":
            return await call_next(request)
        auth_header = request.headers.get("Authorization", "")
        expected = f"Bearer {self.api_key}"
        if auth_header != expected:
            return JSONResponse({"error": "Unauthorized — invalid or missing Bearer token."}, status_code=401)
        return await call_next(request)


def build_mcp_server(plugins_dir: str | Path | None = None, profile: str = "default") -> MCPServer:
    """Create and configure the complete CADFlow MCP v5.0 server instance."""
    from cadflow_mcp.server_v5_extensions import (
        register_lazy_meta_tools,
        register_v5_domain_tools_resources_prompts,
    )

    mcp = MCPServer(
        name="cadflow-mcp",
        title="CADFlow MCP v5.0 — Universal CAD/BIM/GIS/3D & Studio Automation Suite",
        version="5.0.0",
        instructions=SERVER_INSTRUCTIONS,
        warn_on_duplicate_tools=False,
    )

    register_lazy_meta_tools(mcp)
    if profile.lower().strip() == "lazy":
        return mcp

    # =========================================================================
    # SYSTEM & SESSION MANAGEMENT TOOLS
    # =========================================================================

    @mcp.tool(description="Switch active CAD engine in hot-swap mode ('auto', 'dxf', or 'com') or reset drawing.")
    def switch_cad_backend(
        mode: Literal["auto", "dxf", "com"] = "auto",
        launch_autocad: bool = False,
    ) -> dict[str, Any]:
        backend = create_backend(mode=mode, launch_autocad=launch_autocad)
        GLOBAL_STATE.set_backend(backend)
        return {"active_backend": backend.backend_name, "mode_requested": mode}

    @mcp.tool(description="Reset active CAD workspace to a clean sheet with specified units ('mm', 'cm', 'm').")
    def reset_cad_drawing(units: UnitsName = "m") -> dict[str, Any]:
        with TrackedOperation("reset_cad_drawing", {"units": units}):
            GLOBAL_STATE.units = units
            return GLOBAL_STATE.backend.reset_drawing(units=units)

    @mcp.tool(description="Undo the most recent atomic CADFlow tool group.")
    def undo_last_operation() -> dict[str, Any]:
        ok = GLOBAL_STATE.backend.undo_last()
        GLOBAL_STATE.broadcast({"type": "drawing_updated", "tool": "undo_last_operation"})
        return {"undone": ok, "backend": GLOBAL_STATE.backend.backend_name}

    @mcp.tool(description="Save or render the active CAD drawing to .dxf, .png (300 DPI), .svg, or .pdf.")
    def export_drawing(
        output_path: str,
        theme: RenderThemeName = "dark_blueprint",
        dpi: int = 300,
    ) -> dict[str, Any]:
        with TrackedOperation("export_drawing", {"output_path": output_path, "theme": theme}, mutate_cad=False):
            out = Path(output_path)
            ext = out.suffix.lower()
            if ext == ".dxf":
                saved = GLOBAL_STATE.backend.save_dxf(out)
            else:
                saved = render_dxf_document(
                    GLOBAL_STATE.backend.export_ezdxf_doc(),
                    out,
                    theme=theme,
                    dpi=dpi,
                )
            return {"exported_path": str(saved), "format": ext.lstrip("."), "theme": theme}

    # =========================================================================
    # BLOCK A — VISUAL STANDARDS, LAYERS & PALETTES
    # =========================================================================

    @mcp.tool(
        description="Initialize professional CAD layer hierarchy (A-WALL, A-DOOR, A-WIND, A-FURN, A-DIMS, S-GRID, E-POWR, E-LITE, M-HVAC, P-PLUM, T-NOTE, T-TITLE, X-CALC, X-SOLU) and project units."
    )
    def setup_project_standards(
        standard: StandardName = "SWISS_MINIMAL",
        units: UnitsName = "m",
    ) -> dict[str, Any]:
        with TrackedOperation("setup_project_standards", {"standard": standard, "units": units}):
            GLOBAL_STATE.standard = standard
            GLOBAL_STATE.units = units
            GLOBAL_STATE.backend.set_units(units)
            specs = build_standard_layers(standard)
            for spec in specs:
                GLOBAL_STATE.backend.ensure_layer(spec)
            return {
                "standard": standard,
                "units": units,
                "layers_configured": [s.name for s in specs],
                "layer_count": len(specs),
            }

    @mcp.tool(description="Create, update, delete, lock/unlock, or show/hide a CAD layer.")
    def manage_layer(
        action: Literal["create", "update", "delete", "lock", "unlock", "hide", "show"],
        name: str,
        color_index: int = 7,
        true_color_rgb: tuple[int, int, int] | None = None,
        linetype: str = "CONTINUOUS",
        lineweight: int = 25,
        locked: bool = False,
        visible: bool = True,
        plottable: bool = True,
    ) -> dict[str, Any]:
        with TrackedOperation("manage_layer", {"action": action, "name": name}):
            return GLOBAL_STATE.backend.manage_layer(
                action=action,
                name=name,
                color_index=color_index,
                true_color_rgb=true_color_rgb,
                linetype=linetype,
                lineweight=lineweight,
                locked=locked,
                visible=visible,
                plottable=plottable,
            )

    @mcp.tool(description="Apply a curated Swiss/Technical color theme across CAD layers.")
    def apply_color_theme(theme: ColorThemeName = "architectural_minimal") -> dict[str, Any]:
        with TrackedOperation("apply_color_theme", {"theme": theme}):
            GLOBAL_STATE.color_theme = theme
            return GLOBAL_STATE.backend.apply_color_theme(theme)

    @mcp.tool(description="Set active viewport camera mode or zoom extents/window.")
    def set_viewport(
        mode: ViewportMode = "extents",
        bounds: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]:
        with TrackedOperation("set_viewport", {"mode": mode, "bounds": bounds}, mutate_cad=False):
            return GLOBAL_STATE.backend.set_viewport(mode=mode, bounds=bounds)

    # =========================================================================
    # BLOCK B — 2D/3D PRIMITIVES, MODIFIERS & PARAMETRIC GENERATORS
    # =========================================================================

    @mcp.tool(description="Draw a 2D or 3D line segment on a target layer.")
    def draw_line(
        start: tuple[float, float] | tuple[float, float, float],
        end: tuple[float, float] | tuple[float, float, float],
        layer: str = "A-WALL",
        linetype: str | None = None,
    ) -> dict[str, Any]:
        with TrackedOperation("draw_line", {"start": start, "end": end, "layer": layer}):
            hid = GLOBAL_STATE.backend.draw_line(start, end, layer=layer, linetype=linetype)
            return {"entity_id": hid, "layer": layer}

    @mcp.tool(description="Draw a lightweight 2D polyline with optional closure and constant width.")
    def draw_lwpolyline(
        points: list[tuple[float, float]],
        closed: bool = False,
        layer: str = "A-WALL",
        elevation: float = 0.0,
        constant_width: float = 0.0,
    ) -> dict[str, Any]:
        with TrackedOperation("draw_lwpolyline", {"vertices": len(points), "closed": closed, "layer": layer}):
            hid = GLOBAL_STATE.backend.draw_lwpolyline(
                points, closed=closed, layer=layer, elevation=elevation, constant_width=constant_width
            )
            return {"entity_id": hid, "vertices": len(points), "closed": closed}

    @mcp.tool(description="Draw a circle given center coordinates and radius.")
    def draw_circle(
        center: tuple[float, float],
        radius: float,
        layer: str = "A-WALL",
    ) -> dict[str, Any]:
        with TrackedOperation("draw_circle", {"center": center, "radius": radius, "layer": layer}):
            hid = GLOBAL_STATE.backend.draw_circle(center, radius, layer=layer)
            return {"entity_id": hid, "radius": radius}

    @mcp.tool(description="Draw a circular arc (counter-clockwise angles in degrees).")
    def draw_arc(
        center: tuple[float, float],
        radius: float,
        start_angle: float,
        end_angle: float,
        layer: str = "A-DOOR",
    ) -> dict[str, Any]:
        with TrackedOperation("draw_arc", {"center": center, "radius": radius, "angles": [start_angle, end_angle]}):
            hid = GLOBAL_STATE.backend.draw_arc(center, radius, start_angle, end_angle, layer=layer)
            return {"entity_id": hid}

    @mcp.tool(description="Draw a closed rectangle with optional corner fillet radius.")
    def draw_rectangle(
        corner1: tuple[float, float],
        corner2: tuple[float, float],
        layer: str = "A-WALL",
        fillet_radius: float = 0.0,
    ) -> dict[str, Any]:
        with TrackedOperation("draw_rectangle", {"c1": corner1, "c2": corner2, "layer": layer}):
            hid = GLOBAL_STATE.backend.draw_rectangle(corner1, corner2, layer=layer, fillet_radius=fillet_radius)
            return {"entity_id": hid, "layer": layer}

    @mcp.tool(description="Draw a smooth cubic spline passing through fit points.")
    def draw_spline(
        fit_points: list[tuple[float, float]],
        layer: str = "P-IMPROV",
        closed: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation("draw_spline", {"points": len(fit_points), "layer": layer}):
            hid = GLOBAL_STATE.backend.draw_spline(fit_points, layer=layer, closed=closed)
            return {"entity_id": hid}

    @mcp.tool(description="Fill a closed polygonal boundary with SOLID or ANSI31 hatch pattern.")
    def draw_hatch(
        boundary_points: list[tuple[float, float]],
        pattern: str = "ANSI31",
        scale: float = 1.0,
        angle: float = 0.0,
        layer: str = "A-WALL-PATT",
    ) -> dict[str, Any]:
        with TrackedOperation("draw_hatch", {"pattern": pattern, "layer": layer}):
            hid = GLOBAL_STATE.backend.draw_hatch(
                boundary_points, pattern=pattern, scale=scale, angle=angle, layer=layer
            )
            return {"entity_id": hid, "pattern": pattern}

    @mcp.tool(description="Add single-line technical text annotation.")
    def add_text(
        text: str,
        position: tuple[float, float],
        height: float = 0.25,
        rotation: float = 0.0,
        layer: str = "T-NOTE",
        align: str = "LEFT",
    ) -> dict[str, Any]:
        with TrackedOperation("add_text", {"text": text, "position": position, "layer": layer}):
            hid = GLOBAL_STATE.backend.add_text(
                text, position, height=height, rotation=rotation, layer=layer, align=align
            )
            return {"entity_id": hid}

    @mcp.tool(description="Add multi-line formatted technical MText paragraph.")
    def add_mtext(
        text: str,
        position: tuple[float, float],
        width: float = 10.0,
        char_height: float = 0.22,
        layer: str = "T-NOTE",
    ) -> dict[str, Any]:
        with TrackedOperation("add_mtext", {"width": width, "layer": layer}):
            hid = GLOBAL_STATE.backend.add_mtext(text, position, width=width, char_height=char_height, layer=layer)
            return {"entity_id": hid}

    @mcp.tool(description="Create an aligned CAD dimension between two points.")
    def add_aligned_dimension(
        p1: tuple[float, float],
        p2: tuple[float, float],
        distance: float = 0.6,
        layer: str = "A-DIMS",
        text_override: str | None = None,
    ) -> dict[str, Any]:
        with TrackedOperation("add_aligned_dimension", {"p1": p1, "p2": p2}):
            hid = GLOBAL_STATE.backend.add_aligned_dimension(
                p1, p2, distance=distance, layer=layer, text_override=text_override
            )
            return {"entity_id": hid}

    @mcp.tool(description="Create a horizontal (angle=0) or vertical (angle=90) linear CAD dimension.")
    def add_linear_dimension(
        p1: tuple[float, float],
        p2: tuple[float, float],
        base_offset: float = 0.8,
        angle: float = 0.0,
        layer: str = "A-DIMS",
    ) -> dict[str, Any]:
        with TrackedOperation("add_linear_dimension", {"p1": p1, "p2": p2, "angle": angle}):
            hid = GLOBAL_STATE.backend.add_linear_dimension(p1, p2, base_offset=base_offset, angle=angle, layer=layer)
            return {"entity_id": hid}

    @mcp.tool(description="Create a parallel offset copy of an existing line, circle, or polyline.")
    def offset_entity(
        entity_id: str,
        distance: float,
        side: Literal["outward", "inward"] = "outward",
        layer: str | None = None,
    ) -> dict[str, Any]:
        with TrackedOperation("offset_entity", {"entity_id": entity_id, "distance": distance, "side": side}):
            hid = GLOBAL_STATE.backend.offset_entity(entity_id, distance, side=side, layer=layer)
            return {"new_entity_id": hid}

    @mcp.tool(description="Trim and connect two intersecting lines with a tangent fillet arc.")
    def fillet_entities(
        entity_id_1: str,
        entity_id_2: str,
        radius: float,
        layer: str | None = None,
    ) -> dict[str, Any]:
        with TrackedOperation("fillet_entities", {"e1": entity_id_1, "e2": entity_id_2, "radius": radius}):
            return GLOBAL_STATE.backend.fillet_entities(entity_id_1, entity_id_2, radius, layer=layer)

    @mcp.tool(description="Replicate an entity into a rows x cols rectangular array.")
    def array_rectangular(
        entity_id: str,
        rows: int,
        cols: int,
        row_spacing: float,
        col_spacing: float,
    ) -> dict[str, Any]:
        with TrackedOperation("array_rectangular", {"entity_id": entity_id, "rows": rows, "cols": cols}):
            ids = GLOBAL_STATE.backend.array_rectangular(entity_id, rows, cols, row_spacing, col_spacing)
            return {"created_count": len(ids), "entity_ids": ids}

    @mcp.tool(description="Replicate an entity radially around a center point.")
    def array_polar(
        entity_id: str,
        center: tuple[float, float],
        count: int,
        fill_angle: float = 360.0,
        rotate_items: bool = True,
    ) -> dict[str, Any]:
        with TrackedOperation("array_polar", {"entity_id": entity_id, "center": center, "count": count}):
            ids = GLOBAL_STATE.backend.array_polar(
                entity_id, center, count, fill_angle=fill_angle, rotate_items=rotate_items
            )
            return {"created_count": len(ids), "entity_ids": ids}

    @mcp.tool(description="Extrude a closed 2D polygonal profile into a 3D mesh/solid prism.")
    def extrude_3d(
        profile_points: list[tuple[float, float]],
        height: float,
        elevation: float = 0.0,
        layer: str = "A-WALL",
    ) -> dict[str, Any]:
        with TrackedOperation("extrude_3d", {"vertices": len(profile_points), "height": height}):
            hid = GLOBAL_STATE.backend.extrude_3d(profile_points, height=height, elevation=elevation, layer=layer)
            return {"solid_id": hid, "height": height}

    @mcp.tool(description="Execute 3D boolean operation ('union', 'subtract', 'intersect') on two extruded 3D solids.")
    def boolean_3d(
        operation: Literal["union", "subtract", "intersect"],
        entity_id_a: str,
        entity_id_b: str,
        layer: str = "A-WALL",
    ) -> dict[str, Any]:
        with TrackedOperation("boolean_3d", {"operation": operation, "a": entity_id_a, "b": entity_id_b}):
            return GLOBAL_STATE.backend.boolean_3d(operation, entity_id_a, entity_id_b, layer=layer)

    @mcp.tool(
        description="Insert a reusable CAD block (built-ins: NORTH_ARROW, LUMINAIRE_LED, OUTLET_230V, LOUNGE_CHAIR, DESK_WORKSTATION, ELEV_DATUM)."
    )
    def insert_block(
        block_name: str,
        position: tuple[float, float],
        scale: float = 1.0,
        rotation: float = 0.0,
        layer: str = "A-FURN",
    ) -> dict[str, Any]:
        with TrackedOperation("insert_block", {"block_name": block_name, "position": position}):
            hid = GLOBAL_STATE.backend.insert_block(
                block_name, position, scale=scale, rotation=rotation, layer=layer
            )
            return {"entity_id": hid, "block_name": block_name}

    # --- High-Level Architectural & Engineering Generators ---

    @mcp.tool(
        description="Generate a complete Swiss-minimalist architectural floorplan module with double-leaf hatched walls, structural columns, 90° swing doors, glazed windows, room m² labels, and chained exterior dimensions."
    )
    def generate_floorplan_module(
        width: float = 12.6,
        depth: float = 8.8,
        wall_thickness: float = 0.28,
        partition_thickness: float = 0.12,
        hatch_pattern: str = "ANSI31",
        origin: tuple[float, float] = (0.0, 0.0),
        include_furniture: bool = True,
    ) -> dict[str, Any]:
        with TrackedOperation("generate_floorplan_module", {"width": width, "depth": depth, "origin": origin}):
            return gen_arch.generate_floorplan_module(
                GLOBAL_STATE.backend,
                width=width,
                depth=depth,
                wall_thickness=wall_thickness,
                partition_thickness=partition_thickness,
                hatch_pattern=hatch_pattern,
                origin=origin,
                include_furniture=include_furniture,
            )

    @mcp.tool(
        description="Calculate and draw an ergonomic staircase ('straight', 'L_shape', 'U_shape', 'spiral') verifying Blondel's Law (2C + H ≈ 62-64 cm)."
    )
    def generate_staircase(
        type: Literal["straight", "L_shape", "U_shape", "spiral"] = "straight",
        floor_height: float = 3.06,
        width: float = 1.20,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_staircase", {"type": type, "floor_height": floor_height, "width": width}):
            return gen_arch.generate_staircase(
                GLOBAL_STATE.backend,
                stair_type=type,
                floor_height=floor_height,
                width=width,
                origin=origin,
            )

    @mcp.tool(description="Generate a dimensioned structural grid with alphanumeric bubbles (A, B, C... / 1, 2, 3...).")
    def generate_structural_grid(
        x_axes: list[float],
        y_axes: list[float],
        bubble_radius: float = 0.42,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_structural_grid", {"x_axes": len(x_axes), "y_axes": len(y_axes)}):
            return gen_arch.generate_structural_grid(
                GLOBAL_STATE.backend,
                x_axes=x_axes,
                y_axes=y_axes,
                bubble_radius=bubble_radius,
                origin=origin,
            )

    @mcp.tool(description="Generate a Swiss-European minimalist technical title block (A4, A3, A2, A1, A0) with fold marks.")
    def generate_title_block(
        project: str = "CADFLOW ARCHITECTURAL SUITE",
        client: str = "STUDIO ZURICH",
        author: str = "CADFLOW MCP",
        discipline: str = "ARCHITECTURE",
        scale: str = "1:50",
        sheet_number: str = "A-101",
        paper_size: Literal["A4", "A3", "A2", "A1", "A0"] = "A3",
        origin: tuple[float, float] = (0.0, 0.0),
        drawing_scale_factor: float = 0.05,
    ) -> dict[str, Any]:
        with TrackedOperation("generate_title_block", {"project": project, "paper_size": paper_size, "sheet": sheet_number}):
            return gen_arch.generate_title_block(
                GLOBAL_STATE.backend,
                project=project,
                client=client,
                author=author,
                discipline=discipline,
                scale=scale,
                sheet_number=sheet_number,
                paper_size=paper_size,
                origin=origin,
                drawing_scale_factor=drawing_scale_factor,
            )

    @mcp.tool(description="Generate a parametric structural truss ('pratt', 'warren', 'howe') with numbered nodes and member schedule.")
    def generate_truss(
        type: Literal["pratt", "warren", "howe"] = "pratt",
        span: float = 16.0,
        height: float = 2.4,
        panels: int = 8,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_truss", {"type": type, "span": span, "height": height, "panels": panels}):
            return gen_eng.generate_truss(
                GLOBAL_STATE.backend,
                truss_type=type,
                span=span,
                height=height,
                panels=panels,
                origin=origin,
            )

    @mcp.tool(description="Generate an ISO 53 mechanical spur gear with involute tooth profile, pitch circle, keyway, and symmetry axes.")
    def generate_spur_gear(
        module: float = 4.0,
        teeth: int = 24,
        pressure_angle: float = 20.0,
        bore_diameter: float = 24.0,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_spur_gear", {"module": module, "teeth": teeth, "bore": bore_diameter}):
            return gen_eng.generate_spur_gear(
                GLOBAL_STATE.backend,
                module=module,
                teeth=teeth,
                pressure_angle=pressure_angle,
                bore_diameter=bore_diameter,
                origin=origin,
            )

    @mcp.tool(description="Generate clean orthogonal MEP routing ('electrical', 'telecom', 'hvac', 'plumbing') with flow arrows and legend.")
    def generate_mep_routing(
        waypoints: list[tuple[float, float]],
        system: Literal["electrical", "telecom", "hvac", "plumbing"] = "hvac",
        pipe_or_tray_width: float = 0.35,
    ) -> dict[str, Any]:
        with TrackedOperation("generate_mep_routing", {"system": system, "waypoints": len(waypoints)}):
            return gen_eng.generate_mep_routing(
                GLOBAL_STATE.backend,
                waypoints=waypoints,
                system=system,
                pipe_or_tray_width=pipe_or_tray_width,
            )

    @mcp.tool(
        description="Generative Creative Improvisation Mode: synthesize Voronoi facades, kinetic wave louvers, diagrid pavilions, or ergonomic slatted furniture + companion AutoLISP routine."
    )
    def improvise_parametric_design(
        pattern: Literal[
            "voronoi_facade",
            "kinetic_wave_louvers",
            "diagrid_pavilion",
            "parametric_furniture",
        ] = "voronoi_facade",
        width: float = 18.0,
        height: float = 10.0,
        density: int = 42,
        seed: int = 42,
        attractor: tuple[float, float] | None = None,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("improvise_parametric_design", {"pattern": pattern, "density": density, "seed": seed}):
            return gen_improv.improvise_parametric_design(
                GLOBAL_STATE.backend,
                pattern=pattern,
                width=width,
                height=height,
                density=density,
                seed=seed,
                attractor=attractor,
                origin=origin,
            )

    @mcp.tool(description="Validate balanced parentheses/strings and execute an AutoLISP expression.")
    def execute_autolisp(code: str) -> dict[str, Any]:
        with TrackedOperation("execute_autolisp", {"code": code}):
            return GLOBAL_STATE.backend.execute_autolisp(code)

    # =========================================================================
    # BLOCK C — PROFESSIONAL ENGINEERING & COST CALCULATORS
    # =========================================================================

    @mcp.tool(description="Compute net/gross areas, perimeters, and room schedule, optionally drawing a CAD schedule table.")
    def calculate_areas_and_schedule(
        layer_filter: str | None = None,
        draw_table_in_cad: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation(
            "calculate_areas_and_schedule",
            {"layer_filter": layer_filter, "draw_table": draw_table_in_cad},
            mutate_cad=draw_table_in_cad,
        ):
            return calc_engine.calculate_areas_and_schedule(
                GLOBAL_STATE.backend,
                layer_filter=layer_filter,
                draw_table_in_cad=draw_table_in_cad,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Generate automated Bill of Materials (BOM) and cost estimate, exporting CSV, JSON, and optional CAD table.")
    def generate_bom_and_cost_estimate(
        unit_prices: dict[str, float] | None = None,
        draw_table_in_cad: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation(
            "generate_bom_and_cost_estimate",
            {"draw_table": draw_table_in_cad},
            mutate_cad=draw_table_in_cad,
        ):
            return calc_engine.generate_bom_and_cost_estimate(
                GLOBAL_STATE.backend,
                unit_prices=unit_prices,
                draw_table_in_cad=draw_table_in_cad,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Calculate electrical circuit length (+15% reserve), design current, voltage drop ΔV%, and IEC normalized cable section.")
    def calc_electrical_circuit(
        layer_or_length: str | float,
        voltage: float = 230.0,
        power_watts: float = 4600.0,
        power_factor: float = 0.9,
        phases: Literal[1, 3] = 1,
        material: Literal["Cu", "Al"] = "Cu",
        draw_table_in_cad: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation(
            "calc_electrical_circuit",
            {"power_watts": power_watts, "phases": phases, "material": material},
            mutate_cad=draw_table_in_cad,
        ):
            return calc_engine.calc_electrical_circuit(
                GLOBAL_STATE.backend,
                layer_or_length=layer_or_length,
                voltage=voltage,
                power_watts=power_watts,
                power_factor=power_factor,
                phases=phases,
                material=material,
                draw_table_in_cad=draw_table_in_cad,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Calculate photometric lighting layout via the Lumen Method and optionally place LED fixtures in CAD.")
    def calc_lighting_lux(
        room_area: float,
        target_lux: float = 500.0,
        lumen_per_fixture: float = 3600.0,
        maintenance_factor: float = 0.8,
        auto_place_in_cad: bool = False,
        room_bounds: tuple[float, float, float, float] | None = None,
        draw_table_in_cad: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation(
            "calc_lighting_lux",
            {"room_area": room_area, "target_lux": target_lux, "auto_place": auto_place_in_cad},
            mutate_cad=(auto_place_in_cad or draw_table_in_cad),
        ):
            return calc_engine.calc_lighting_lux(
                GLOBAL_STATE.backend,
                room_area=room_area,
                target_lux=target_lux,
                lumen_per_fixture=lumen_per_fixture,
                maintenance_factor=maintenance_factor,
                auto_place_in_cad=auto_place_in_cad,
                room_bounds=room_bounds,
                draw_table_in_cad=draw_table_in_cad,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Calculate structural beam bending moment, shear force, and deflection verification against L/300.")
    def calc_structural_beam(
        span_m: float,
        load_kn_m: float,
        support_type: Literal["simply_supported", "cantilever"] = "simply_supported",
        E_gpa: float = 210.0,
        I_cm4: float = 8356.0,
        draw_table_in_cad: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation(
            "calc_structural_beam",
            {"span_m": span_m, "load_kn_m": load_kn_m, "support_type": support_type},
            mutate_cad=draw_table_in_cad,
        ):
            return calc_engine.calc_structural_beam(
                GLOBAL_STATE.backend,
                span_m=span_m,
                load_kn_m=load_kn_m,
                support_type=support_type,
                E_gpa=E_gpa,
                I_cm4=I_cm4,
                draw_table_in_cad=draw_table_in_cad,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Estimate thermal HVAC load in Watts, kW, BTU/h, and refrigeration tons.")
    def calc_hvac_load(
        volume_m3: float,
        climate_zone: str = "mediterranean",
        insulation_level: str = "high",
        occupants: int = 4,
        draw_table_in_cad: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation(
            "calc_hvac_load",
            {"volume_m3": volume_m3, "climate_zone": climate_zone, "occupants": occupants},
            mutate_cad=draw_table_in_cad,
        ):
            return calc_engine.calc_hvac_load(
                GLOBAL_STATE.backend,
                volume_m3=volume_m3,
                climate_zone=climate_zone,
                insulation_level=insulation_level,
                occupants=occupants,
                draw_table_in_cad=draw_table_in_cad,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Size hydraulic piping minimum internal diameter and select recommended commercial DN.")
    def calc_hydraulic_pipe(
        flow_l_s: float,
        max_velocity_m_s: float = 1.5,
        draw_table_in_cad: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation(
            "calc_hydraulic_pipe",
            {"flow_l_s": flow_l_s, "max_velocity": max_velocity_m_s},
            mutate_cad=draw_table_in_cad,
        ):
            return calc_engine.calc_hydraulic_pipe(
                GLOBAL_STATE.backend,
                flow_l_s=flow_l_s,
                max_velocity_m_s=max_velocity_m_s,
                draw_table_in_cad=draw_table_in_cad,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Run intelligent CAD health diagnostics (open walls, Layer 0 leaks, zero-length lines, text collisions).")
    def audit_drawing_intelligence(mark_issues_in_cad: bool = False) -> dict[str, Any]:
        with TrackedOperation("audit_drawing_intelligence", {"mark_issues": mark_issues_in_cad}, mutate_cad=mark_issues_in_cad):
            return calc_engine.audit_drawing_intelligence(
                GLOBAL_STATE.backend,
                mark_issues_in_cad=mark_issues_in_cad,
                state=GLOBAL_STATE,
            )

    # =========================================================================
    # BLOCK D — TECHNICAL EXERCISES & GEOMETRIC AUTO-GRADER
    # =========================================================================

    @mcp.tool(description="Generate a technical CAD exam sheet with title block, statement, datum, and hidden locked solution layer (X-SOLU).")
    def generate_cad_exercise(
        discipline: Literal["arquitectura", "mecanica", "estructuras", "instalaciones"] = "arquitectura",
        difficulty: Literal["basico", "intermedio", "avanzado", "examen"] = "intermedio",
        include_solution_layer: bool = True,
    ) -> dict[str, Any]:
        with TrackedOperation(
            "generate_cad_exercise",
            {"discipline": discipline, "difficulty": difficulty, "solution": include_solution_layer},
        ):
            return gen_edu.generate_cad_exercise(
                GLOBAL_STATE.backend,
                discipline=discipline,
                difficulty=difficulty,
                include_solution_layer=include_solution_layer,
            )

    @mcp.tool(description="Grade a student DXF file against a reference solution DXF on a 0–10 geometric rubric.")
    def grade_cad_exercise(
        student_dxf_path: str,
        solution_dxf_path: str,
        tolerance: float = 0.05,
    ) -> dict[str, Any]:
        with TrackedOperation("grade_cad_exercise", {"student": student_dxf_path, "tolerance": tolerance}, mutate_cad=False):
            return gen_edu.grade_cad_exercise(student_dxf_path, solution_dxf_path, tolerance=tolerance)

    # =========================================================================
    # BLOCK E — MULTIMODAL VIDEO, COMPUTER VISION & TIMELAPSE
    # =========================================================================

    @mcp.tool(
        description="Extract keyframes from a walkthrough/sketch video via OpenCV, run Canny + approxPolyDP simplification, and vectorize clean polylines onto CAD."
    )
    def video_to_cad_sketch(
        video_path: str,
        sample_fps: float = 1.0,
        edge_threshold: tuple[int, int] = (50, 150),
        simplify_epsilon: float = 2.0,
        perspective_correct: bool = False,
        target_layer: str = "V-TRACE",
    ) -> dict[str, Any]:
        with TrackedOperation(
            "video_to_cad_sketch",
            {"video_path": video_path, "sample_fps": sample_fps, "perspective_correct": perspective_correct},
        ):
            return vis_vec.video_to_cad_sketch(
                GLOBAL_STATE.backend,
                video_path=video_path,
                sample_fps=sample_fps,
                edge_threshold=edge_threshold,
                simplify_epsilon=simplify_epsilon,
                perspective_correct=perspective_correct,
                target_layer=target_layer,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Convert a raster photograph or scan of a blueprint/sketch into editable CAD polylines.")
    def image_to_cad_vector(
        image_path: str,
        scale_factor: float = 0.02,
        target_layer: str = "I-TRACE",
    ) -> dict[str, Any]:
        with TrackedOperation("image_to_cad_vector", {"image_path": image_path, "scale_factor": scale_factor}):
            return vis_vec.image_to_cad_vector(
                GLOBAL_STATE.backend,
                image_path=image_path,
                scale_factor=scale_factor,
                target_layer=target_layer,
            )

    @mcp.tool(
        description="Render the current CAD drawing to PNG and return it as visual MCP Image content so the AI can inspect and self-correct overlaps."
    )
    def capture_visual_feedback(theme: RenderThemeName = "dark_blueprint") -> Image:
        with TrackedOperation("capture_visual_feedback", {"theme": theme}, mutate_cad=False):
            png_path = vis_vec.capture_visual_feedback(
                GLOBAL_STATE.backend,
                theme=theme,
                state=GLOBAL_STATE,
            )
            return Image(path=png_path, format="png")

    @mcp.tool(description="Start recording step-by-step CAD evolution frames for timelapse generation.")
    def timelapse_start(
        session_name: str = "cadflow_evolution",
        theme: RenderThemeName = "dark_blueprint",
    ) -> dict[str, Any]:
        with TrackedOperation("timelapse_start", {"session_name": session_name, "theme": theme}, mutate_cad=False):
            return vis_timelapse.timelapse_start(session_name=session_name, theme=theme, state=GLOBAL_STATE)

    @mcp.tool(description="Manually capture a single timelapse frame of the current CAD state.")
    def timelapse_capture_frame() -> dict[str, Any]:
        with TrackedOperation("timelapse_capture_frame", {}, mutate_cad=False):
            frame = vis_timelapse.capture_timelapse_step(state=GLOBAL_STATE)
            return {
                "captured_frame": str(frame) if frame else None,
                "total_frames": len(GLOBAL_STATE.timelapse_frames),
            }

    @mcp.tool(description="Export recorded CAD timelapse frames as a smooth .mp4 video or .gif animation.")
    def timelapse_export(
        fps: int = 12,
        format: Literal["mp4", "gif"] = "gif",
        output_path: str | None = None,
    ) -> dict[str, Any]:
        with TrackedOperation("timelapse_export", {"fps": fps, "format": format}, mutate_cad=False):
            return vis_timelapse.timelapse_export(
                fps=fps,
                export_format=format,
                output_path=output_path,
                state=GLOBAL_STATE,
            )

    # =========================================================================
    # BLOCK G — CIVIL, BIOCLIMATIC, STEEL/RC DETAILING, CNC & SIMULATIONS
    # =========================================================================

    @mcp.tool(description="Generate a topographic site plan with major/minor contour isolines, elevation labels, and a graded building pad.")
    def generate_topographic_contours(
        width: float = 40.0,
        depth: float = 28.0,
        base_elevation: float = 100.0,
        relief_height: float = 8.0,
        contour_interval: float = 0.5,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_topographic_contours", {"width": width, "depth": depth, "interval": contour_interval}):
            return gen_site.generate_topographic_contours(
                GLOBAL_STATE.backend,
                width=width,
                depth=depth,
                base_elevation=base_elevation,
                relief_height=relief_height,
                contour_interval=contour_interval,
                origin=origin,
            )

    @mcp.tool(description="Draw a stereographic bioclimatic sun-path chart (solstices, equinox, hourly curves) for any latitude.")
    def generate_solar_sunpath_diagram(
        latitude_deg: float = 40.4,
        radius: float = 6.5,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_solar_sunpath_diagram", {"latitude": latitude_deg}):
            return gen_site.generate_solar_sunpath_diagram(
                GLOBAL_STATE.backend, latitude_deg=latitude_deg, radius=radius, origin=origin
            )

    @mcp.tool(description="Generate a parking layout with numbered stalls, wheel stops, drive aisle arrows, and an accessible PMR/ADA bay.")
    def generate_parking_layout(
        stalls_per_row: int = 8,
        rows: int = 2,
        stall_width: float = 2.5,
        stall_length: float = 5.0,
        aisle_width: float = 6.0,
        include_accessible_bay: bool = True,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_parking_layout", {"stalls_per_row": stalls_per_row, "rows": rows}):
            return gen_site.generate_parking_and_site_layout(
                GLOBAL_STATE.backend,
                stalls_per_row=stalls_per_row,
                rows=rows,
                stall_width=stall_width,
                stall_length=stall_length,
                aisle_width=aisle_width,
                include_accessible_bay=include_accessible_bay,
                origin=origin,
            )

    @mcp.tool(description="Draw an EN 10365 rolled steel section (IPE_200/300/400, HEB_200/260/300) with fillets, hatch, axes, and properties.")
    def generate_steel_profile_section(
        profile: Literal["IPE_200", "IPE_300", "IPE_400", "HEB_200", "HEB_260", "HEB_300"] = "IPE_300",
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_steel_profile_section", {"profile": profile}):
            return gen_site.generate_steel_profile_section(GLOBAL_STATE.backend, profile=profile, origin=origin)

    @mcp.tool(description="Generate a reinforced concrete isolated footing (plan + section A-A) with bottom rebar mesh, hooks, and column dowels.")
    def generate_foundation_footing(
        width_m: float = 2.2,
        depth_m: float = 2.2,
        height_m: float = 0.65,
        col_size_m: float = 0.40,
        rebar_spacing_m: float = 0.18,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_foundation_footing", {"width": width_m, "height": height_m}):
            return gen_site.generate_foundation_footing(
                GLOBAL_STATE.backend,
                width_m=width_m,
                depth_m=depth_m,
                height_m=height_m,
                col_size_m=col_size_m,
                rebar_spacing_m=rebar_spacing_m,
                origin=origin,
            )

    @mcp.tool(description="Generate a precision CNC/laser-cut aluminum front panel with M4 holes, OLED window, ports, and cooling slots.")
    def generate_cnc_enclosure_plate(
        width_mm: float = 220.0,
        height_mm: float = 140.0,
        corner_radius_mm: float = 8.0,
        mounting_hole_d_mm: float = 4.2,
        origin: tuple[float, float] = (0.0, 0.0),
    ) -> dict[str, Any]:
        with TrackedOperation("generate_cnc_enclosure_plate", {"width_mm": width_mm, "height_mm": height_mm}):
            return gen_site.generate_cnc_enclosure_plate(
                GLOBAL_STATE.backend,
                width_mm=width_mm,
                height_mm=height_mm,
                corner_radius_mm=corner_radius_mm,
                mounting_hole_d_mm=mounting_hole_d_mm,
                origin=origin,
            )

    @mcp.tool(description="Run a 1D Euler-Bernoulli FEM beam simulation returning V(x), M(x), δ(x) and an optional Swiss-style diagram PNG.")
    def simulate_beam_fem(
        span_m: float = 8.0,
        udl_kn_m: float = 12.0,
        point_loads: list[tuple[float, float]] | None = None,
        support_type: Literal["simply_supported", "cantilever", "fixed_fixed"] = "simply_supported",
        E_gpa: float = 210.0,
        I_cm4: float = 8356.0,
        render_chart_path: str | None = None,
        theme: RenderThemeName = "dark_blueprint",
    ) -> dict[str, Any]:
        with TrackedOperation("simulate_beam_fem", {"span_m": span_m, "udl": udl_kn_m, "support": support_type}, mutate_cad=False):
            return calc_sim.simulate_beam_fem(
                span_m=span_m,
                udl_kn_m=udl_kn_m,
                point_loads=point_loads,
                support_type=support_type,
                E_gpa=E_gpa,
                I_cm4=I_cm4,
                render_path=render_chart_path,
                theme=theme,
                state=GLOBAL_STATE,
            )

    @mcp.tool(description="Compute room acoustics: Sabine/Eyring RT60 at 500 Hz, target compliance, and extra absorber area required.")
    def calc_room_acoustics(
        length_m: float,
        width_m: float,
        height_m: float,
        floor_material: str = "wood_panel",
        wall_material: str = "plaster",
        ceiling_material: str = "acoustic_ceiling",
        room_use: str = "classroom",
    ) -> dict[str, Any]:
        with TrackedOperation("calc_room_acoustics", {"volume": round(length_m * width_m * height_m, 1), "use": room_use}, mutate_cad=False):
            return calc_sim.calc_room_acoustics(
                length_m, width_m, height_m, floor_material, wall_material, ceiling_material, room_use, state=GLOBAL_STATE
            )

    @mcp.tool(description="Estimate photovoltaic array size and monthly/annual yield, with optional monthly production chart.")
    def calc_solar_pv_yield(
        roof_area_m2: float,
        latitude_deg: float = 40.4,
        tilt_deg: float = 30.0,
        azimuth_deg: float = 180.0,
        panel_wp: float = 450.0,
        render_chart_path: str | None = None,
        theme: RenderThemeName = "dark_blueprint",
    ) -> dict[str, Any]:
        with TrackedOperation("calc_solar_pv_yield", {"roof_area": roof_area_m2, "lat": latitude_deg, "tilt": tilt_deg}, mutate_cad=False):
            return calc_sim.calc_solar_pv_yield(
                roof_area_m2=roof_area_m2,
                latitude_deg=latitude_deg,
                tilt_deg=tilt_deg,
                azimuth_deg=azimuth_deg,
                panel_wp=panel_wp,
                render_path=render_chart_path,
                theme=theme,
                state=GLOBAL_STATE,
            )

    # =========================================================================
    # AUTO-DISCOVER & REGISTER HOT-RELOAD PLUGINS (`plugins/*.py`)
    # =========================================================================

    loaded_plugins = load_plugins_from_directory(plugins_dir)
    for plugin in loaded_plugins:
        mcp.add_tool(plugin.func, name=plugin.name, description=plugin.description)

    # =========================================================================
    # BLOCK F — MCP RESOURCES & PREDEFINED ARCHITECTURAL/ENGINEERING PROMPTS
    # =========================================================================

    @mcp.resource(
        "cadflow://state/summary",
        name="CADFlow Session Summary",
        description="Live summary of active CAD backend, entity counts, bounding box, KPIs, and activity.",
        mime_type="application/json",
    )
    def resource_state_summary() -> str:
        return json.dumps(GLOBAL_STATE.summary_dict(), indent=2, ensure_ascii=False)

    @mcp.resource(
        "cadflow://standards/layers",
        name="CADFlow Layer Hierarchy",
        description="Active drawing layer definitions, ACI/RGB colors, lineweights, and linetypes.",
        mime_type="application/json",
    )
    def resource_standards_layers() -> str:
        return json.dumps(GLOBAL_STATE.backend.list_layers(), indent=2, ensure_ascii=False)

    @mcp.resource(
        "cadflow://lisp/snippets",
        name="Curated AutoLISP Snippets",
        description="Production-ready AutoLISP routines for batch layer cleanup, zoom extents, and parametric arrays.",
        mime_type="application/json",
    )
    def resource_lisp_snippets() -> str:
        snippets = {
            "purge_and_audit": '(command "_.-PURGE" "_A" "*" "_N" "_AUDIT" "_Y")',
            "zoom_extents_regen": '(command "_REGENALL" "_ZOOM" "_E")',
            "golden_spiral_nodes": (
                '(defun c:golden_nodes (/ i r a) (setq i 1) '
                '(repeat 34 (setq r (* 0.25 (sqrt i)) a (* i 2.39996)) '
                '(command "_CIRCLE" (list (* r (cos a)) (* r (sin a)) 0.0) 0.08) (setq i (1+ i))))'
            ),
        }
        return json.dumps(snippets, indent=2)

    @mcp.resource(
        "cadflow://calculations/latest",
        name="Latest Engineering Calculations",
        description="Most recent areas, BOM cost estimates, electrical, structural, HVAC, and hydraulic calculations.",
        mime_type="application/json",
    )
    def resource_calculations_latest() -> str:
        return json.dumps([c.model_dump() for c in GLOBAL_STATE.calculations], indent=2, ensure_ascii=False)

    @mcp.prompt(
        name="design_minimalist_apartment",
        description="End-to-end workflow prompt to design, dimension, illuminate, price, and visually audit a Swiss-minimalist apartment.",
    )
    def prompt_design_minimalist_apartment(width_m: float = 13.2, depth_m: float = 9.0, client_name: str = "Studio Basel") -> str:
        return (
            f"Design a Swiss-minimalist apartment ({width_m}m x {depth_m}m) for client '{client_name}' following these exact steps:\n"
            "1. Call `setup_project_standards(standard='SWISS_MINIMAL', units='m')`.\n"
            "2. Call `generate_title_block(project='RESIDENCE MINIMAL', client='" + client_name + "', paper_size='A2', drawing_scale_factor=0.055)`.\n"
            f"3. Call `generate_floorplan_module(width={width_m}, depth={depth_m}, origin=(3.5, 4.5), include_furniture=True)`.\n"
            "4. Call `generate_staircase(type='U_shape', floor_height=3.06, width=1.15, origin=(18.5, 5.5))`.\n"
            "5. Run `calculate_areas_and_schedule(draw_table_in_cad=True)` and `generate_bom_and_cost_estimate(draw_table_in_cad=True)`.\n"
            "6. Call `capture_visual_feedback(theme='dark_blueprint')` and `audit_drawing_intelligence()` to verify zero overlaps."
        )

    @mcp.prompt(
        name="structural_audit",
        description="Structural engineering verification workflow combining parametric truss/grid generation and Eurocode/CTE L/300 beam checks.",
    )
    def prompt_structural_audit(span_m: float = 16.0, load_kn_m: float = 18.5) -> str:
        return (
            f"Perform a complete structural CAD design and ELS deflection audit for a {span_m}m span carrying {load_kn_m} kN/m:\n"
            "1. Initialize `setup_project_standards(standard='ISO_13567', units='m')`.\n"
            f"2. Generate a Pratt truss with `generate_truss(type='pratt', span={span_m}, height={round(span_m/7.5, 2)}, panels=8)`.\n"
            f"3. Verify steel girder deflection via `calc_structural_beam(span_m={span_m}, load_kn_m={load_kn_m}, draw_table_in_cad=True)`.\n"
            "4. Visually verify output with `capture_visual_feedback(theme='swiss_paper')`."
        )

    @mcp.prompt(
        name="create_engineering_exam",
        description="Academic CAD instructor workflow to produce a graded engineering/architecture exam sheet with locked X-SOLU layer.",
    )
    def prompt_create_engineering_exam(discipline: str = "mecanica", difficulty: str = "examen") -> str:
        return (
            f"Generate an official university CAD exam sheet for discipline='{discipline}' at difficulty='{difficulty}':\n"
            "1. Call `reset_cad_drawing(units='mm' if '" + discipline + "' == 'mecanica' else 'm')`.\n"
            f"2. Call `generate_cad_exercise(discipline='{discipline}', difficulty='{difficulty}', include_solution_layer=True)`.\n"
            "3. Export student printable PDF/PNG via `export_drawing` in `swiss_paper` theme (confirming X-SOLU remains hidden)."
        )

    @mcp.prompt(
        name="improvise_parametric_pavilion",
        description="Creative generative architecture prompt combining Voronoi/diagrid shells, kinetic facades, and timelapse animation.",
    )
    def prompt_improvise_parametric_pavilion(pattern: str = "voronoi_facade") -> str:
        return (
            f"Improvise an exhibition parametric pavilion using pattern='{pattern}':\n"
            "1. Start recording with `timelapse_start(session_name='pavilion_improv', theme='dark_blueprint')`.\n"
            "2. Call `setup_project_standards(standard='DARK_BLUEPRINT', units='m')`.\n"
            "3. Create structural reference axes via `generate_structural_grid(x_axes=[0, 6, 12, 18], y_axes=[0, 5, 10])`.\n"
            f"4. Call `improvise_parametric_design(pattern='{pattern}', width=18.0, height=10.0, density=48)`.\n"
            "5. Export presentation animation via `timelapse_export(fps=10, format='gif')`."
        )

    register_v5_domain_tools_resources_prompts(mcp, profile=profile)
    return mcp


def build_http_mcp_app(
    mcp: MCPServer,
    transport: Literal["sse", "streamable-http"] = "sse",
    host: str = "127.0.0.1",
    api_key: str | None = None,
    cors_origins: list[str] | None = None,
) -> Starlette:
    """Build Starlette ASGI app for SSE or Streamable HTTP with optional Bearer Auth and CORS."""
    if transport == "sse":
        app = mcp.sse_app(host=host)
    else:
        app = mcp.streamable_http_app(host=host)

    origins = cors_origins or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    if api_key:
        app.add_middleware(BearerTokenMiddleware, api_key=api_key)
    return app
