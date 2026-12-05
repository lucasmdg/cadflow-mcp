"""Complete Visual Simulation & Showcase Generator for CADFlow MCP (Open Source MIT Edition).

Generates:
  Core Assets (`docs/assets/`):
    - architecture.svg
    - plan_apartment_dark.png
    - mech_gear_swiss.png
    - parametric_improv.png
    - demo_timelapse.gif
    - ui_dashboard_dark.png     (Upgraded ultra-minimalist Obsidian UI)
    - ui_dashboard_light.png    (Upgraded Swiss Paper UI)
    - ui_dashboard_topo.png     (Live UI running Topography + Sun-Path + Solar PV)

  12 Function-by-Function Simulations (`docs/assets/functions/`):
    - 01_staircases_blondel.png
    - 02_trusses_comparison.png
    - 03_fem_beam_simulation.png
    - 04_steel_profiles.png
    - 05_rc_foundation_footing.png
    - 06_cnc_enclosure_plate.png
    - 07_topographic_contours.png
    - 08_solar_sunpath_diagram.png
    - 09_solar_pv_yield_chart.png
    - 10_parking_and_mep.png
    - 11_generative_4x_matrix.png
    - 12_vision_and_exam_sheet.png
"""

from __future__ import annotations

import socket
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import uvicorn
from PIL import Image as PILImage
from PIL import ImageDraw

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators import engine as calc_engine
from cadflow_mcp.calculators import simulators as calc_sim
from cadflow_mcp.generators import architecture as gen_arch
from cadflow_mcp.generators import education as gen_edu
from cadflow_mcp.generators import engineering as gen_eng
from cadflow_mcp.generators import improvisation as gen_improv
from cadflow_mcp.generators import site_civil as gen_site
from cadflow_mcp.models import MediaAsset, build_standard_layers
from cadflow_mcp.plugins_loader import load_plugins_from_directory
from cadflow_mcp.state import GLOBAL_STATE, CADFlowSessionState, TrackedOperation
from cadflow_mcp.ui.app import create_studio_app
from cadflow_mcp.vision.timelapse import (
    capture_timelapse_step,
    timelapse_export,
    timelapse_start,
)
from cadflow_mcp.vision.vectorizer import image_to_cad_vector

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = REPO_ROOT / "docs" / "assets"
FN_DIR = ASSETS_DIR / "functions"


def _new_cad(units: str = "m", std: str = "DARK_BLUEPRINT") -> DxfBackend:
    b = DxfBackend(units=units)  # type: ignore[arg-type]
    for spec in build_standard_layers(std):  # type: ignore[arg-type]
        b.ensure_layer(spec)
    return b


def generate_architecture_svg(dest: Path) -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 490" width="1120" height="490">
  <defs>
    <style>
      .bg { fill: #09090B; }
      .card { fill: #0E0E11; stroke: #232329; stroke-width: 1; }
      .card-accent { fill: #0E0E11; stroke: #22D3EE; stroke-width: 1.2; }
      .subcard { fill: #141418; stroke: #232329; stroke-width: 1; }
      .title { fill: #FAFAFA; font-family: 'Inter', -apple-system, Segoe UI, sans-serif; font-size: 13px; font-weight: 600; letter-spacing: 0.08em; }
      .label { fill: #FAFAFA; font-family: 'Inter', -apple-system, Segoe UI, sans-serif; font-size: 11.5px; font-weight: 500; }
      .mono { fill: #A1A1AA; font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; }
      .cyan { fill: #22D3EE; font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; }
      .amber { fill: #F59E0B; font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; }
      .wire-cyan { stroke: #22D3EE; stroke-width: 1.2; fill: none; stroke-dasharray: 4 3; }
      .grid { stroke: #121216; stroke-width: 0.7; }
    </style>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#22D3EE"/>
    </marker>
  </defs>
  <rect width="1120" height="490" class="bg"/>
  <g class="grid">
    <line x1="0" y1="80" x2="1120" y2="80"/><line x1="0" y1="160" x2="1120" y2="160"/>
    <line x1="0" y1="240" x2="1120" y2="240"/><line x1="0" y1="320" x2="1120" y2="320"/>
    <line x1="0" y1="400" x2="1120" y2="400"/><line x1="280" y1="0" x2="280" y2="490"/>
    <line x1="560" y1="0" x2="560" y2="490"/><line x1="840" y1="0" x2="840" y2="490"/>
  </g>
  <text x="36" y="38" class="title">CADFLOW MCP // OPEN SOURCE MIT ARCHITECTURE</text>
  <text x="36" y="56" class="mono">50+ MCP TOOLS · DUAL CAD ENGINE · FEM &amp; SOLAR SIMULATORS · MULTIMODAL VISION</text>

  <rect x="36" y="86" width="220" height="368" class="card"/>
  <text x="54" y="114" class="cyan">01 // UNIVERSAL CLIENTS</text>
  <rect x="54" y="130" width="184" height="54" class="subcard"/>
  <text x="68" y="152" class="label">Google Antigravity</text>
  <text x="68" y="170" class="mono">stdio · native MCP</text>
  <rect x="54" y="196" width="184" height="54" class="subcard"/>
  <text x="68" y="218" class="label">Claude Code / Cursor</text>
  <text x="68" y="236" class="mono">stdio · Codex · Windsurf</text>
  <rect x="54" y="262" width="184" height="78" class="subcard"/>
  <text x="68" y="284" class="label">Local Sovereign LLMs</text>
  <text x="68" y="302" class="mono">Ollama · LM Studio · vLLM</text>
  <text x="68" y="320" class="amber">SSE &amp; Streamable HTTP</text>
  <rect x="54" y="354" width="184" height="80" class="subcard"/>
  <text x="68" y="376" class="label">Swiss CLI &amp; Doctor</text>
  <text x="68" y="396" class="cyan">$ cadflow init --client all</text>
  <text x="68" y="414" class="mono">$ cadflow serve --ui</text>

  <rect x="312" y="86" width="448" height="368" class="card-accent"/>
  <text x="332" y="114" class="cyan">02 // CADFLOW MCP SERVER CORE (50+ TOOLS)</text>
  <rect x="332" y="130" width="200" height="92" class="subcard"/>
  <text x="346" y="150" class="label">Architecture &amp; Urban Site</text>
  <text x="346" y="168" class="mono">Floorplans · Blondel Stairs</text>
  <text x="346" y="185" class="mono">Topography · Sun-Path Chart</text>
  <text x="346" y="202" class="mono">ADA Parking · Swiss Titleblocks</text>

  <rect x="544" y="130" width="196" height="92" class="subcard"/>
  <text x="558" y="150" class="label">Structural, Mech &amp; CNC</text>
  <text x="558" y="168" class="mono">Pratt / Warren / Howe Truss</text>
  <text x="558" y="185" class="mono">IPE/HEB Steel · RC Footings</text>
  <text x="558" y="202" class="mono">ISO 53 Gears · CNC Plates</text>

  <rect x="332" y="234" width="200" height="92" class="subcard"/>
  <text x="346" y="254" class="label">Simulators &amp; Calculators</text>
  <text x="346" y="272" class="mono">Euler-Bernoulli Beam FEM</text>
  <text x="346" y="289" class="mono">REBT ΔV% · Sabine RT60</text>
  <text x="346" y="306" class="mono">Solar PV Yield · BOM CSV</text>

  <rect x="544" y="234" width="196" height="92" class="subcard"/>
  <text x="558" y="254" class="label">Vision, Video &amp; Improv</text>
  <text x="558" y="272" class="mono">OpenCV Video-to-CAD Trace</text>
  <text x="558" y="289" class="mono">Visual Self-Correction PNG</text>
  <text x="558" y="306" class="mono">Voronoi · Geodesic · GIF/MP4</text>

  <rect x="332" y="338" width="408" height="96" class="subcard"/>
  <text x="346" y="360" class="label">Academic Exam Grader + Hot-Reload @cadflow_plugin Registry</text>
  <text x="346" y="380" class="mono">Locked X-SOLU Layer · /10 Geometric Rubric · Helical / Geodesic / Acoustic Plugins</text>
  <text x="346" y="400" class="cyan">Resources: state/summary · standards/layers · lisp/snippets · calculations/latest</text>

  <rect x="816" y="86" width="268" height="174" class="card"/>
  <text x="834" y="112" class="cyan">03 // DUAL CAD BACKENDS</text>
  <rect x="834" y="126" width="232" height="54" class="subcard"/>
  <text x="848" y="146" class="label">Live AutoCAD COM (Win32)</text>
  <text x="848" y="164" class="mono">STA · VARIANT · Atomic Ctrl+Z</text>
  <rect x="834" y="188" width="232" height="54" class="subcard"/>
  <text x="848" y="208" class="label">Headless Pro DXF (ezdxf)</text>
  <text x="848" y="226" class="mono">300 DPI PNG · Vector SVG · PDF</text>

  <rect x="816" y="276" width="268" height="178" class="card"/>
  <text x="834" y="302" class="cyan">04 // CADFLOW STUDIO UI</text>
  <rect x="834" y="318" width="232" height="118" class="subcard"/>
  <text x="848" y="340" class="label">Dieter Rams Precision UI</text>
  <text x="848" y="360" class="mono">Leica Fiducials · Layer Swatches</text>
  <text x="848" y="378" class="mono">Latency Spark-Bars · 1-Click DXF</text>
  <text x="848" y="398" class="amber">Obsidian #09090B / Paper #FAFAFA</text>

  <line x1="256" y1="215" x2="308" y2="215" class="wire-cyan" marker-end="url(#arrow)"/>
  <line x1="256" y1="305" x2="308" y2="305" class="wire-cyan" marker-end="url(#arrow)"/>
  <line x1="760" y1="175" x2="812" y2="175" class="wire-cyan" marker-end="url(#arrow)"/>
  <line x1="760" y1="360" x2="812" y2="360" class="wire-cyan" marker-end="url(#arrow)"/>
</svg>
"""
    dest.write_text(svg, encoding="utf-8")


def build_core_showcases(state: CADFlowSessionState) -> None:
    print("[Core 1/3] Generating Apartment Dark Blueprint & Timelapse GIF...")
    b = _new_cad("m", "DARK_BLUEPRINT")
    state.set_backend(b)
    timelapse_start(session_name="showcase_timelapse", theme="dark_blueprint", auto_capture_on_tools=False, state=state)

    gen_arch.generate_title_block(
        b,
        project="ZURICH MINIMALIST PAVILION",
        client="ETH STUDIO ZURICH",
        author="CADFLOW MCP v1.0",
        discipline="ARCH + MEP",
        scale="1:50",
        sheet_number="A-101",
        paper_size="A1",
        origin=(-4.2, -4.2),
        drawing_scale_factor=0.064,
    )
    capture_timelapse_step(state, dpi=150)

    gen_arch.generate_structural_grid(b, x_axes=[0.0, 6.8, 12.6], y_axes=[0.0, 3.7, 5.8, 8.8], bubble_radius=0.38)
    capture_timelapse_step(state, dpi=150)

    gen_arch.generate_floorplan_module(b, width=12.6, depth=8.8, wall_thickness=0.28, include_furniture=True)
    capture_timelapse_step(state, dpi=150)

    gen_arch.generate_staircase(b, stair_type="U_shape", floor_height=3.06, width=1.10, origin=(15.2, 5.8))
    capture_timelapse_step(state, dpi=150)

    gen_eng.generate_mep_routing(b, waypoints=[(1.6, 7.4), (9.8, 7.4), (9.8, 2.0)], system="hvac", pipe_or_tray_width=0.28)
    calc_engine.calc_lighting_lux(b, room_area=52.0, target_lux=450.0, auto_place_in_cad=True, room_bounds=(0.5, 0.5, 6.5, 8.3), state=state)
    capture_timelapse_step(state, dpi=150)

    areas_data = calc_engine.calculate_areas_and_schedule(b, draw_table_in_cad=False, state=state)
    sched_rows = [[z["id"], z["layer"], f"{z['area_m2']:.2f} m2", f"{z['perimeter_m']:.2f} m"] for z in areas_data["zones"][:8]]
    sched_rows.append(["TOTAL", "NET / GROSS", f"{areas_data['total_net_area_m2']:.2f} m2", f"{areas_data['estimated_gross_area_m2']:.2f} m2"])
    calc_engine.draw_cad_schedule_table(
        b, title="CUADRO DE SUPERFICIES", headers=["ID", "CAPA", "SUP. UTIL", "PERIMETRO"], rows=sched_rows, origin=(22.5, 29.0), scale_override=0.68
    )
    capture_timelapse_step(state, dpi=150)

    render_dxf_document(b.export_ezdxf_doc(), ASSETS_DIR / "plan_apartment_dark.png", theme="dark_blueprint", dpi=300)
    timelapse_export(fps=2, export_format="gif", output_path=ASSETS_DIR / "demo_timelapse.gif", target_size=(1200, 800), state=state)

    print("[Core 2/3] Generating Mechanical Spur Gear Swiss Paper Sheet...")
    b_mech = _new_cad("mm", "SWISS_MINIMAL")
    gen_arch.generate_title_block(
        b_mech,
        project="PRECISION GEAR DRIVE ISO 53",
        client="SWISS MECHATRONICS LAB",
        author="CADFLOW MCP MECHANICAL",
        discipline="MECHANICAL",
        scale="1:1",
        sheet_number="M-014",
        paper_size="A3",
        origin=(-145.0, -115.0),
        drawing_scale_factor=0.84,
    )
    gen_eng.generate_spur_gear(b_mech, module=4.5, teeth=28, bore_diameter=28.0, origin=(-36.0, 16.0))
    gen_eng.generate_spur_gear(b_mech, module=4.5, teeth=16, bore_diameter=18.0, origin=(-36.0 + 0.5 * 4.5 * 44 + 2.2, 16.0))
    render_dxf_document(b_mech.export_ezdxf_doc(), ASSETS_DIR / "mech_gear_swiss.png", theme="swiss_paper", dpi=300)

    print("[Core 3/3] Generating Generative Voronoi + Truss + Plugins Sheet...")
    b_imp = _new_cad("m", "DARK_BLUEPRINT")
    gen_improv.improvise_parametric_design(b_imp, pattern="voronoi_facade", width=18.0, height=9.5, density=54, seed=108, attractor=(11.5, 5.8), origin=(0.0, 3.6))
    gen_eng.generate_truss(b_imp, truss_type="pratt", span=18.0, height=2.2, panels=10, origin=(0.0, 0.0))
    GLOBAL_STATE.set_backend(b_imp)
    for p in load_plugins_from_directory():
        if p.name == "plugin_helical_stair_sculpture":
            p.func(outer_radius=1.85, inner_column_radius=0.30, steps=20, origin_x=22.2, origin_y=9.8)
        elif p.name == "plugin_geodesic_dome_plan":
            p.func(radius=2.6, rings=3, sectors=14, origin_x=22.2, origin_y=3.4)
    render_dxf_document(b_imp.export_ezdxf_doc(), ASSETS_DIR / "parametric_improv.png", theme="dark_blueprint", dpi=300)


def build_12_function_simulations(state: CADFlowSessionState) -> None:
    FN_DIR.mkdir(parents=True, exist_ok=True)
    print("[Sim 01/12] Staircases Blondel Typologies...")
    b1 = _new_cad("m", "DARK_BLUEPRINT")
    gen_arch.generate_staircase(b1, stair_type="straight", floor_height=3.06, width=1.20, origin=(0.0, 5.0))
    gen_arch.generate_staircase(b1, stair_type="L_shape", floor_height=3.06, width=1.15, origin=(7.5, 4.2))
    gen_arch.generate_staircase(b1, stair_type="U_shape", floor_height=3.06, width=1.15, origin=(0.0, 0.0))
    gen_arch.generate_staircase(b1, stair_type="spiral", floor_height=3.06, width=1.65, origin=(10.2, 1.4))
    render_dxf_document(b1.export_ezdxf_doc(), FN_DIR / "01_staircases_blondel.png", theme="dark_blueprint", dpi=240)

    print("[Sim 02/12] Structural Trusses Comparison (Pratt, Warren, Howe)...")
    b2 = _new_cad("m", "DARK_BLUEPRINT")
    gen_eng.generate_truss(b2, truss_type="pratt", span=16.0, height=2.2, panels=8, origin=(0.0, 9.0))
    gen_eng.generate_truss(b2, truss_type="warren", span=16.0, height=2.2, panels=8, origin=(0.0, 4.5))
    gen_eng.generate_truss(b2, truss_type="howe", span=16.0, height=2.2, panels=8, origin=(0.0, 0.0))
    render_dxf_document(b2.export_ezdxf_doc(), FN_DIR / "02_trusses_comparison.png", theme="dark_blueprint", dpi=240)

    print("[Sim 03/12] Euler-Bernoulli FEM Beam V(x)/M(x)/Deflection Simulation...")
    calc_sim.simulate_beam_fem(
        span_m=10.0,
        udl_kn_m=14.0,
        point_loads=[(3.5, 22.0), (7.0, 15.0)],
        support_type="simply_supported",
        E_gpa=210.0,
        I_cm4=23130.0,
        render_path=FN_DIR / "03_fem_beam_simulation.png",
        theme="dark_blueprint",
        state=state,
    )

    print("[Sim 04/12] Rolled Steel Profiles EN 10365 (IPE 300, HEB 260, IPE 400)...")
    b4 = _new_cad("mm", "SWISS_MINIMAL")
    gen_site.generate_steel_profile_section(b4, profile="IPE_300", origin=(0.0, 0.0))
    gen_site.generate_steel_profile_section(b4, profile="HEB_260", origin=(360.0, 0.0))
    gen_site.generate_steel_profile_section(b4, profile="IPE_400", origin=(760.0, 0.0))
    render_dxf_document(b4.export_ezdxf_doc(), FN_DIR / "04_steel_profiles.png", theme="swiss_paper", dpi=240)

    print("[Sim 05/12] Reinforced Concrete Isolated Footing Plan + Section A-A...")
    b5 = _new_cad("m", "DARK_BLUEPRINT")
    gen_site.generate_foundation_footing(b5, width_m=2.4, depth_m=2.4, height_m=0.70, col_size_m=0.45, rebar_spacing_m=0.16)
    render_dxf_document(b5.export_ezdxf_doc(), FN_DIR / "05_rc_foundation_footing.png", theme="dark_blueprint", dpi=240)

    print("[Sim 06/12] Precision CNC Anodized Enclosure Front Plate...")
    b6 = _new_cad("mm", "SWISS_MINIMAL")
    gen_site.generate_cnc_enclosure_plate(b6, width_mm=240.0, height_mm=145.0, corner_radius_mm=8.0)
    render_dxf_document(b6.export_ezdxf_doc(), FN_DIR / "06_cnc_enclosure_plate.png", theme="swiss_paper", dpi=240)

    print("[Sim 07/12] Topographic Contours & Graded Building Pad...")
    b7 = _new_cad("m", "DARK_BLUEPRINT")
    gen_site.generate_topographic_contours(b7, width=42.0, depth=28.0, contour_interval=0.5)
    render_dxf_document(b7.export_ezdxf_doc(), FN_DIR / "07_topographic_contours.png", theme="dark_blueprint", dpi=240)

    print("[Sim 08/12] Stereographic Solar Sun-Path Bioclimatic Diagram...")
    b8 = _new_cad("m", "DARK_BLUEPRINT")
    gen_site.generate_solar_sunpath_diagram(b8, latitude_deg=40.4, radius=7.5)
    render_dxf_document(b8.export_ezdxf_doc(), FN_DIR / "08_solar_sunpath_diagram.png", theme="dark_blueprint", dpi=240)

    print("[Sim 09/12] Solar Photovoltaic Monthly Yield Simulation Chart...")
    calc_sim.calc_solar_pv_yield(
        roof_area_m2=95.0,
        latitude_deg=40.4,
        tilt_deg=32.0,
        azimuth_deg=180.0,
        panel_wp=450.0,
        render_path=FN_DIR / "09_solar_pv_yield_chart.png",
        theme="dark_blueprint",
        state=state,
    )

    print("[Sim 10/12] Urban Parking Layout (PMR/ADA) + Orthogonal MEP Systems...")
    b10 = _new_cad("m", "DARK_BLUEPRINT")
    gen_site.generate_parking_and_site_layout(b10, stalls_per_row=7, rows=2, include_accessible_bay=True, origin=(0.0, 0.0))
    gen_eng.generate_mep_routing(b10, waypoints=[(0.0, 19.5), (10.0, 19.5), (10.0, 23.0), (19.0, 23.0)], system="electrical", pipe_or_tray_width=0.30)
    calc_engine.calc_electrical_circuit(b10, layer_or_length=42.0, power_watts=8800.0, draw_table_in_cad=True, state=state)
    render_dxf_document(b10.export_ezdxf_doc(), FN_DIR / "10_parking_and_mep.png", theme="dark_blueprint", dpi=240)

    print("[Sim 11/12] 4x Generative Improvisation Matrix + Plugins...")
    b11 = _new_cad("m", "DARK_BLUEPRINT")
    gen_improv.improvise_parametric_design(b11, pattern="voronoi_facade", width=14.0, height=7.5, density=36, origin=(0.0, 10.5))
    gen_improv.improvise_parametric_design(b11, pattern="kinetic_wave_louvers", width=14.0, height=7.5, density=26, origin=(17.5, 10.5))
    gen_improv.improvise_parametric_design(b11, pattern="diagrid_pavilion", width=14.0, height=7.5, density=30, origin=(0.0, 0.0))
    gen_improv.improvise_parametric_design(b11, pattern="parametric_furniture", width=14.0, height=7.5, density=26, origin=(17.5, 0.0))
    render_dxf_document(b11.export_ezdxf_doc(), FN_DIR / "11_generative_4x_matrix.png", theme="dark_blueprint", dpi=240)

    print("[Sim 12/12] Academic CAD Exam Sheet + OpenCV Vectorizer...")
    b12 = _new_cad("m", "SWISS_MINIMAL")
    gen_edu.generate_cad_exercise(b12, discipline="arquitectura", difficulty="examen", include_solution_layer=True)
    # Show vectorized raster sketch next to exam sheet
    tmp_sketch = state.output_dir / "demo_sketch.png"
    canvas = np.full((260, 380, 3), 255, dtype=np.uint8)
    cv2.rectangle(canvas, (30, 30), (350, 230), (0, 0, 0), 3)
    cv2.circle(canvas, (190, 130), 65, (0, 0, 0), 3)
    cv2.line(canvas, (30, 130), (350, 130), (0, 0, 0), 2)
    cv2.imwrite(str(tmp_sketch), canvas)
    image_to_cad_vector(b12, tmp_sketch, scale_factor=0.032, target_layer="V-TRACE")
    render_dxf_document(b12.export_ezdxf_doc(), FN_DIR / "12_vision_and_exam_sheet.png", theme="swiss_paper", dpi=240)


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def capture_upgraded_studio_ui_screenshots() -> None:
    print("[UI] Capturing Upgraded Ultra-Minimalist CADFlow Studio UI (Dark, Light & Topography Live)...")
    ui_state = CADFlowSessionState(output_dir=REPO_ROOT / "workspace_out")
    apt_backend = _new_cad("m", "DARK_BLUEPRINT")
    ui_state.set_backend(apt_backend)

    with TrackedOperation("setup_project_standards", {"standard": "SWISS_MINIMAL", "units": "m"}, state=ui_state):
        for spec in build_standard_layers("DARK_BLUEPRINT"):
            apt_backend.ensure_layer(spec)
    with TrackedOperation("generate_structural_grid", {"x_axes": [0, 6.8, 12.6], "y_axes": [0, 4.5, 8.8]}, state=ui_state):
        gen_arch.generate_structural_grid(apt_backend, x_axes=[0.0, 6.8, 12.6], y_axes=[0.0, 4.5, 8.8])
    with TrackedOperation("generate_floorplan_module", {"width": 12.6, "depth": 8.8, "furniture": True}, state=ui_state):
        gen_arch.generate_floorplan_module(apt_backend, width=12.6, depth=8.8, include_furniture=True)
    with TrackedOperation("generate_staircase", {"type": "U_shape", "floor_height": 3.06}, state=ui_state):
        gen_arch.generate_staircase(apt_backend, stair_type="U_shape", floor_height=3.06, width=1.10, origin=(15.0, 1.5))
    with TrackedOperation("calculate_areas_and_schedule", {"draw_table_in_cad": True}, state=ui_state):
        calc_engine.calculate_areas_and_schedule(apt_backend, draw_table_in_cad=True, state=ui_state)
    with TrackedOperation("generate_bom_and_cost_estimate", {"format": "CSV+JSON"}, mutate_cad=False, state=ui_state):
        calc_engine.generate_bom_and_cost_estimate(apt_backend, state=ui_state)
    with TrackedOperation("simulate_beam_fem", {"span_m": 10.0, "udl_kn_m": 14.0}, mutate_cad=False, state=ui_state):
        calc_sim.simulate_beam_fem(span_m=10.0, udl_kn_m=14.0, I_cm4=23130.0, state=ui_state)
    with TrackedOperation("audit_drawing_intelligence", {"mark_issues_in_cad": False}, mutate_cad=False, state=ui_state):
        calc_engine.audit_drawing_intelligence(apt_backend, state=ui_state)

    gif_file = ASSETS_DIR / "demo_timelapse.gif"
    if gif_file.exists():
        ui_state.record_media(
            MediaAsset(kind="timelapse_gif", title="Apartment Evolution", path=str(gif_file), filename=gif_file.name)
        )

    port = _find_free_port()
    ui_app = create_studio_app(ui_state)
    server = uvicorn.Server(uvicorn.Config(ui_app, host="127.0.0.1", port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    time.sleep(0.9)

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = None
            for channel in ("msedge", "chrome", None):
                try:
                    browser = p.chromium.launch(channel=channel, headless=True) if channel else p.chromium.launch(headless=True)
                    break
                except Exception:
                    continue

            if browser is not None:
                try:
                    page = browser.new_page(viewport={"width": 1480, "height": 900}, device_scale_factor=1.6)
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    page.wait_for_timeout(900)
                    page.screenshot(path=str(ASSETS_DIR / "ui_dashboard_dark.png"))

                    page.goto(f"http://127.0.0.1:{port}/?mode=light", wait_until="networkidle")
                    page.wait_for_timeout(900)
                    page.screenshot(path=str(ASSETS_DIR / "ui_dashboard_light.png"))

                    # Trigger Live Topography + Solar Sun-Path preset inside the Studio UI!
                    page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
                    page.click("button:has-text('Topo + Solar')")
                    page.wait_for_timeout(1600)
                    page.screenshot(path=str(ASSETS_DIR / "ui_dashboard_topo.png"))
                    print("   -> Saved ui_dashboard_dark.png, ui_dashboard_light.png & ui_dashboard_topo.png")
                finally:
                    browser.close()
            else:
                for mode_n, fname in (("dark", "ui_dashboard_dark.png"), ("light", "ui_dashboard_light.png"), ("dark", "ui_dashboard_topo.png")):
                    im = PILImage.new("RGB", (1480, 900), (9, 9, 11) if mode_n == "dark" else (250, 250, 250))
                    ImageDraw.Draw(im).text((30, 20), "CADFLOW STUDIO", fill=(34, 211, 238))
                    im.save(ASSETS_DIR / fname)
    finally:
        server.should_exit = True


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    FN_DIR.mkdir(parents=True, exist_ok=True)
    generate_architecture_svg(ASSETS_DIR / "architecture.svg")
    st = CADFlowSessionState(output_dir=REPO_ROOT / "workspace_out")
    build_core_showcases(st)
    build_12_function_simulations(st)
    capture_upgraded_studio_ui_screenshots()
    print("\nAll 20+ CADFlow MCP visual assets & UI screenshots generated successfully!")


if __name__ == "__main__":
    main()
