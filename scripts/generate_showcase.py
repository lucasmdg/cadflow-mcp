"""Automated Visual Showcase Generator for CADFlow MCP.

Generates:
  - docs/assets/architecture.svg          (Swiss-minimalist system architecture vector diagram)
  - docs/assets/plan_apartment_dark.png   (300 DPI Dark Blueprint architectural sheet)
  - docs/assets/mech_gear_swiss.png       (300 DPI Swiss Paper mechanical gear sheet)
  - docs/assets/parametric_improv.png     (300 DPI Generative Voronoi + Helical sculpture sheet)
  - docs/assets/demo_timelapse.gif        (Step-by-step animated CAD construction GIF)
  - docs/assets/ui_dashboard_dark.png     (Real browser capture of CADFlow Studio UI in Obsidian mode)
  - docs/assets/ui_dashboard_light.png    (Real browser capture of CADFlow Studio UI in Swiss Paper mode)
"""

from __future__ import annotations

import socket
import threading
import time
from pathlib import Path

import uvicorn
from PIL import Image as PILImage
from PIL import ImageDraw

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators import engine as calc_engine
from cadflow_mcp.generators import (
    architecture as gen_arch,
)
from cadflow_mcp.generators import (
    engineering as gen_eng,
)
from cadflow_mcp.generators import (
    improvisation as gen_improv,
)
from cadflow_mcp.models import MediaAsset, build_standard_layers
from cadflow_mcp.plugins_loader import load_plugins_from_directory
from cadflow_mcp.state import GLOBAL_STATE, CADFlowSessionState, TrackedOperation
from cadflow_mcp.ui.app import create_studio_app
from cadflow_mcp.vision.timelapse import (
    capture_timelapse_step,
    timelapse_export,
    timelapse_start,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = REPO_ROOT / "docs" / "assets"


def generate_architecture_svg(dest: Path) -> None:
    """Create a razor-sharp Swiss Technical Precision SVG architecture diagram."""
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 480" width="1120" height="480">
  <defs>
    <style>
      .bg { fill: #09090B; }
      .card { fill: #111114; stroke: #27272A; stroke-width: 1; }
      .card-accent { fill: #111114; stroke: #22D3EE; stroke-width: 1.2; }
      .subcard { fill: #18181C; stroke: #27272A; stroke-width: 1; }
      .title { fill: #FAFAFA; font-family: 'Inter', -apple-system, Segoe UI, sans-serif; font-size: 13px; font-weight: 600; letter-spacing: 0.06em; }
      .label { fill: #FAFAFA; font-family: 'Inter', -apple-system, Segoe UI, sans-serif; font-size: 12px; font-weight: 500; }
      .mono { fill: #A1A1AA; font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.5px; }
      .cyan { fill: #22D3EE; font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.5px; }
      .amber { fill: #F59E0B; font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.5px; }
      .wire { stroke: #3F3F46; stroke-width: 1.2; fill: none; }
      .wire-cyan { stroke: #22D3EE; stroke-width: 1.3; fill: none; stroke-dasharray: 4 3; }
      .grid { stroke: #141418; stroke-width: 0.7; }
    </style>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#22D3EE"/>
    </marker>
  </defs>

  <rect width="1120" height="480" class="bg"/>
  <g class="grid">
    <line x1="0" y1="80" x2="1120" y2="80"/><line x1="0" y1="160" x2="1120" y2="160"/>
    <line x1="0" y1="240" x2="1120" y2="240"/><line x1="0" y1="320" x2="1120" y2="320"/>
    <line x1="0" y1="400" x2="1120" y2="400"/><line x1="280" y1="0" x2="280" y2="480"/>
    <line x1="560" y1="0" x2="560" y2="480"/><line x1="840" y1="0" x2="840" y2="480"/>
  </g>

  <text x="36" y="38" class="title">CADFLOW MCP // SYSTEM ARCHITECTURE</text>
  <text x="36" y="56" class="mono">SWISS TECHNICAL PRECISION · DUAL CAD ENGINE · MULTIMODAL VISION</text>

  <!-- Column 1: AI Clients -->
  <rect x="36" y="88" width="220" height="352" class="card"/>
  <text x="54" y="116" class="cyan">01 // AI &amp; AGENT CLIENTS</text>
  <rect x="54" y="134" width="184" height="52" class="subcard"/>
  <text x="68" y="156" class="label">Google Antigravity</text>
  <text x="68" y="174" class="mono">stdio · native MCP</text>

  <rect x="54" y="198" width="184" height="52" class="subcard"/>
  <text x="68" y="220" class="label">Claude Code / Cursor</text>
  <text x="68" y="238" class="mono">stdio · Windsurf · Codex</text>

  <rect x="54" y="262" width="184" height="76" class="subcard"/>
  <text x="68" y="284" class="label">Local Sovereign LLMs</text>
  <text x="68" y="302" class="mono">Ollama · LM Studio · vLLM</text>
  <text x="68" y="320" class="amber">SSE &amp; Streamable HTTP</text>

  <rect x="54" y="352" width="184" height="68" class="subcard"/>
  <text x="68" y="374" class="label">CLI Configurator</text>
  <text x="68" y="394" class="cyan">$ cadflow init --client all</text>

  <!-- Column 2: MCP Core -->
  <rect x="316" y="88" width="440" height="352" class="card-accent"/>
  <text x="336" y="116" class="cyan">02 // CADFLOW MCP SERVER CORE (40+ TOOLS)</text>

  <rect x="336" y="134" width="192" height="86" class="subcard"/>
  <text x="350" y="156" class="label">Standards &amp; Architecture</text>
  <text x="350" y="175" class="mono">ISO 13567 Layers · Grids</text>
  <text x="350" y="192" class="mono">Floorplans · Blondel Stairs</text>
  <text x="350" y="209" class="mono">Swiss DIN Title Blocks</text>

  <rect x="544" y="134" width="192" height="86" class="subcard"/>
  <text x="558" y="156" class="label">Mechanical, Structural, MEP</text>
  <text x="558" y="175" class="mono">Pratt / Warren / Howe</text>
  <text x="558" y="192" class="mono">ISO 53 Involute Spur Gears</text>
  <text x="558" y="209" class="mono">Orthogonal MEP + AutoLISP</text>

  <rect x="336" y="234" width="192" height="86" class="subcard"/>
  <text x="350" y="256" class="label">Normative Calculators</text>
  <text x="350" y="275" class="mono">Areas · BOM Cost CSV/CAD</text>
  <text x="350" y="292" class="mono">REBT ΔV% · Beam ELS L/300</text>
  <text x="350" y="309" class="mono">Lumen Lux · HVAC · DN Pipe</text>

  <rect x="544" y="234" width="192" height="86" class="subcard"/>
  <text x="558" y="256" class="label">Vision, Video &amp; Improv</text>
  <text x="558" y="275" class="mono">OpenCV Video Keyframe CAD</text>
  <text x="558" y="292" class="mono">Visual Self-Correction PNG</text>
  <text x="558" y="309" class="mono">Voronoi + MP4/GIF Timelapse</text>

  <rect x="336" y="334" width="400" height="86" class="subcard"/>
  <text x="350" y="356" class="label">Education Grader + Hot-Reload @cadflow_plugin Engine</text>
  <text x="350" y="376" class="mono">Exam Generator (Locked X-SOLU) · Geometric Grader (/10) · plugins/*.py</text>
  <text x="350" y="396" class="cyan">Resources: cadflow://state/summary · standards/layers · calculations/latest</text>

  <!-- Column 3: Dual Backends & Studio UI -->
  <rect x="816" y="88" width="268" height="168" class="card"/>
  <text x="834" y="114" class="cyan">03 // DUAL CAD BACKENDS</text>
  <rect x="834" y="128" width="232" height="52" class="subcard"/>
  <text x="848" y="148" class="label">Live AutoCAD COM (Win32)</text>
  <text x="848" y="166" class="mono">STA · VARIANT · Atomic Ctrl+Z</text>
  <rect x="834" y="188" width="232" height="52" class="subcard"/>
  <text x="848" y="208" class="label">Headless Pro DXF (ezdxf)</text>
  <text x="848" y="226" class="mono">300 DPI PNG · Vector SVG · PDF</text>

  <rect x="816" y="272" width="268" height="168" class="card"/>
  <text x="834" y="298" class="cyan">04 // CADFLOW STUDIO UI</text>
  <rect x="834" y="314" width="232" height="108" class="subcard"/>
  <text x="848" y="336" class="label">FastAPI + Live WebSockets</text>
  <text x="848" y="356" class="mono">Interactive Pan/Zoom SVG</text>
  <text x="848" y="374" class="mono">Real-Time MCP Latency Stream</text>
  <text x="848" y="392" class="amber">Obsidian #09090B / Paper #FAFAFA</text>

  <!-- Connectors -->
  <line x1="256" y1="210" x2="312" y2="210" class="wire-cyan" marker-end="url(#arrow)"/>
  <line x1="256" y1="300" x2="312" y2="300" class="wire-cyan" marker-end="url(#arrow)"/>
  <line x1="756" y1="175" x2="812" y2="175" class="wire-cyan" marker-end="url(#arrow)"/>
  <line x1="756" y1="355" x2="812" y2="355" class="wire-cyan" marker-end="url(#arrow)"/>
</svg>
"""
    dest.write_text(svg, encoding="utf-8")


def build_apartment_showcase_and_timelapse(state: CADFlowSessionState) -> None:
    """Generate `plan_apartment_dark.png` AND step-by-step `demo_timelapse.gif`."""
    print("[1/4] Generating Apartment Dark Blueprint & Step-by-Step Timelapse GIF...")
    b = DxfBackend(units="m")
    state.set_backend(b)
    for spec in build_standard_layers("DARK_BLUEPRINT"):
        b.ensure_layer(spec)

    timelapse_start(session_name="showcase_timelapse", theme="dark_blueprint", auto_capture_on_tools=False, state=state)

    # Step 1: Swiss Title Block Frame (A1 scaled cleanly around apartment + schedule)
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

    # Step 2: Structural Grid
    gen_arch.generate_structural_grid(
        b,
        x_axes=[0.0, 6.8, 12.6],
        y_axes=[0.0, 3.7, 5.8, 8.8],
        bubble_radius=0.38,
        origin=(0.0, 0.0),
    )
    capture_timelapse_step(state, dpi=150)

    # Step 3: Complete Floorplan Module
    gen_arch.generate_floorplan_module(
        b,
        width=12.6,
        depth=8.8,
        wall_thickness=0.28,
        origin=(0.0, 0.0),
        include_furniture=True,
    )
    capture_timelapse_step(state, dpi=150)

    # Step 4: U-Shape Blondel Staircase Core
    gen_arch.generate_staircase(
        b,
        stair_type="U_shape",
        floor_height=3.06,
        width=1.10,
        origin=(15.2, 5.8),
    )
    capture_timelapse_step(state, dpi=150)

    # Step 5: Orthogonal MEP HVAC Supply Routing + Photometric LED Matrix
    gen_eng.generate_mep_routing(
        b,
        waypoints=[(1.6, 7.4), (9.8, 7.4), (9.8, 2.0)],
        system="hvac",
        pipe_or_tray_width=0.28,
    )
    calc_engine.calc_lighting_lux(
        b,
        room_area=52.0,
        target_lux=450.0,
        auto_place_in_cad=True,
        room_bounds=(0.5, 0.5, 6.5, 8.3),
        state=state,
    )
    capture_timelapse_step(state, dpi=150)

    # Step 6: Embedded Engineering Surface Schedule Table inside upper-right A1 sheet
    areas_data = calc_engine.calculate_areas_and_schedule(b, draw_table_in_cad=False, state=state)
    sched_rows = [
        [z["id"], z["layer"], f"{z['area_m2']:.2f} m2", f"{z['perimeter_m']:.2f} m"]
        for z in areas_data["zones"][:8]
    ]
    sched_rows.append(
        ["TOTAL", "NET / GROSS", f"{areas_data['total_net_area_m2']:.2f} m2", f"{areas_data['estimated_gross_area_m2']:.2f} m2"]
    )
    calc_engine.draw_cad_schedule_table(
        b,
        title="CUADRO DE SUPERFICIES",
        headers=["ID", "CAPA", "SUP. UTIL", "PERIMETRO"],
        rows=sched_rows,
        origin=(22.5, 29.0),
        scale_override=0.68,
    )
    calc_engine.generate_bom_and_cost_estimate(b, state=state)
    calc_engine.calc_electrical_circuit(b, layer_or_length=38.0, power_watts=5750.0, state=state)
    calc_engine.audit_drawing_intelligence(b, state=state)
    capture_timelapse_step(state, dpi=150)

    render_dxf_document(
        b.export_ezdxf_doc(),
        ASSETS_DIR / "plan_apartment_dark.png",
        theme="dark_blueprint",
        dpi=300,
        show_grid=True,
    )
    gif_info = timelapse_export(
        fps=2,
        export_format="gif",
        output_path=ASSETS_DIR / "demo_timelapse.gif",
        target_size=(1200, 800),
        state=state,
    )
    print(f"   -> Saved plan_apartment_dark.png & demo_timelapse.gif ({gif_info['frames_compiled']} frames)")


def build_mechanical_gear_showcase() -> None:
    """Generate `mech_gear_swiss.png` in crisp Swiss Paper aesthetic."""
    print("[2/4] Generating Mechanical Spur Gear Swiss Paper Sheet...")
    b = DxfBackend(units="mm")
    for spec in build_standard_layers("SWISS_MINIMAL"):
        b.ensure_layer(spec)

    gen_arch.generate_title_block(
        b,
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
    gen_eng.generate_spur_gear(
        b,
        module=4.5,
        teeth=28,
        pressure_angle=20.0,
        bore_diameter=28.0,
        origin=(-36.0, 16.0),
    )
    # Companion pinion gear with clean clearance
    pitch_r1 = 0.5 * 4.5 * 28
    pitch_r2 = 0.5 * 4.5 * 16
    gen_eng.generate_spur_gear(
        b,
        module=4.5,
        teeth=16,
        pressure_angle=20.0,
        bore_diameter=18.0,
        origin=(-36.0 + pitch_r1 + pitch_r2 + 2.2, 16.0),
    )

    render_dxf_document(
        b.export_ezdxf_doc(),
        ASSETS_DIR / "mech_gear_swiss.png",
        theme="swiss_paper",
        dpi=300,
        show_grid=True,
    )
    print("   -> Saved mech_gear_swiss.png")


def build_parametric_improv_showcase() -> None:
    """Generate `parametric_improv.png` showcasing Voronoi facade + Pratt Truss + Helical Plugin."""
    print("[3/4] Generating Generative Parametric Improvisation Sheet...")
    b = DxfBackend(units="m")
    for spec in build_standard_layers("DARK_BLUEPRINT"):
        b.ensure_layer(spec)

    gen_improv.improvise_parametric_design(
        b,
        pattern="voronoi_facade",
        width=18.0,
        height=9.5,
        density=54,
        seed=108,
        attractor=(11.5, 5.8),
        origin=(0.0, 3.6),
    )
    gen_eng.generate_truss(
        b,
        truss_type="pratt",
        span=18.0,
        height=2.2,
        panels=10,
        origin=(0.0, 0.0),
    )

    # Also invoke the hot-reload helical stair plugin beside the pavilion!
    GLOBAL_STATE.set_backend(b)
    plugins = load_plugins_from_directory()
    for p in plugins:
        if p.name == "plugin_helical_stair_sculpture":
            p.func(outer_radius=1.85, inner_column_radius=0.30, steps=20, origin_x=22.2, origin_y=7.8)

    render_dxf_document(
        b.export_ezdxf_doc(),
        ASSETS_DIR / "parametric_improv.png",
        theme="dark_blueprint",
        dpi=300,
        show_grid=True,
    )
    print("   -> Saved parametric_improv.png")


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _capture_ui_with_playwright(port: int) -> bool:
    """Attempt real browser screenshots using Playwright (Edge/Chrome/Chromium)."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = None
        for channel in ("msedge", "chrome", None):
            try:
                browser = (
                    p.chromium.launch(channel=channel, headless=True)
                    if channel
                    else p.chromium.launch(headless=True)
                )
                break
            except Exception:
                continue
        if browser is None:
            return False

        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5)
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            page.wait_for_timeout(900)
            page.screenshot(path=str(ASSETS_DIR / "ui_dashboard_dark.png"))

            page.goto(f"http://127.0.0.1:{port}/?mode=light", wait_until="networkidle")
            page.wait_for_timeout(900)
            page.screenshot(path=str(ASSETS_DIR / "ui_dashboard_light.png"))
            return True
        finally:
            browser.close()


def _fallback_render_ui_snapshot(mode: str, dest: Path) -> None:
    """High-precision PIL fallback renderer if headless Chromium is unavailable in CI."""
    w, h = 1440, 900
    dark = mode == "dark"
    bg = (9, 9, 11) if dark else (244, 244, 245)
    surf = (17, 17, 20) if dark else (250, 250, 250)
    border = (39, 39, 42) if dark else (228, 228, 231)
    fg = (250, 250, 250) if dark else (9, 9, 11)
    cyan = (34, 211, 238) if dark else (2, 132, 199)

    im = PILImage.new("RGB", (w, h), bg)
    drw = ImageDraw.Draw(im)
    drw.rectangle([0, 0, w, 48], fill=surf, outline=border)
    drw.text((24, 18), f"CADFLOW STUDIO // {mode.upper()} MODE", fill=fg)
    plan_src = ASSETS_DIR / ("plan_apartment_dark.png" if dark else "mech_gear_swiss.png")
    if plan_src.exists():
        with PILImage.open(plan_src) as pimg:
            pimg.thumbnail((920, 560))
            im.paste(pimg, (40, 80))
    drw.rectangle([1000, 48, w, h], fill=surf, outline=border)
    drw.text((1024, 72), "MCP ACTIVITY STREAM // LIVE", fill=cyan)
    im.save(dest)


def capture_studio_ui_screenshots(state: CADFlowSessionState) -> None:
    """Start live FastAPI Studio UI server and capture real Dark & Light screenshots."""
    print("[4/4] Capturing Real CADFlow Studio UI Screenshots (Dark Obsidian & Light Paper)...")
    # Populate realistic MCP telemetry entries in `state` for the Studio UI screenshot
    with TrackedOperation("setup_project_standards", {"standard": "SWISS_MINIMAL", "units": "m"}, mutate_cad=False, state=state):
        pass
    with TrackedOperation("generate_structural_grid", {"x_axes": [0, 6.8, 12.6], "y_axes": [0, 3.7, 8.8]}, mutate_cad=False, state=state):
        pass
    with TrackedOperation("generate_floorplan_module", {"width": 12.6, "depth": 8.8, "doors": 4}, mutate_cad=False, state=state):
        pass
    with TrackedOperation("generate_staircase", {"type": "U_shape", "floor_height": 3.06}, mutate_cad=False, state=state):
        pass
    with TrackedOperation("calc_electrical_circuit", {"power_watts": 5750, "material": "Cu"}, mutate_cad=False, state=state):
        pass
    with TrackedOperation("generate_bom_and_cost_estimate", {"format": "CSV+CAD"}, mutate_cad=False, state=state):
        pass
    with TrackedOperation("audit_drawing_intelligence", {"health_score": 100}, mutate_cad=False, state=state):
        pass

    gif_file = ASSETS_DIR / "demo_timelapse.gif"
    if gif_file.exists():
        state.record_media(
            MediaAsset(
                kind="timelapse_gif",
                title="Apartment Evolution Timelapse",
                path=str(gif_file),
                filename=gif_file.name,
            )
        )

    port = _find_free_port()
    ui_app = create_studio_app(state)
    cfg = uvicorn.Config(ui_app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(cfg)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    time.sleep(0.8)

    try:
        captured = _capture_ui_with_playwright(port)
        if captured:
            print("   -> Captured real Chromium/Edge screenshots: ui_dashboard_dark.png & ui_dashboard_light.png")
        else:
            _fallback_render_ui_snapshot("dark", ASSETS_DIR / "ui_dashboard_dark.png")
            _fallback_render_ui_snapshot("light", ASSETS_DIR / "ui_dashboard_light.png")
            print("   -> Generated fallback Studio snapshots: ui_dashboard_dark.png & ui_dashboard_light.png")
    finally:
        server.should_exit = True


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    generate_architecture_svg(ASSETS_DIR / "architecture.svg")

    showcase_state = CADFlowSessionState(output_dir=REPO_ROOT / "workspace_out")
    build_apartment_showcase_and_timelapse(showcase_state)
    build_mechanical_gear_showcase()
    build_parametric_improv_showcase()

    # Re-bind apartment showcase backend with real timed operations for Studio UI capture
    ui_state = CADFlowSessionState(output_dir=REPO_ROOT / "workspace_out")
    apt_backend = DxfBackend(units="m")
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
    with TrackedOperation("calc_electrical_circuit", {"power_watts": 5750, "material": "Cu"}, mutate_cad=False, state=ui_state):
        calc_engine.calc_electrical_circuit(apt_backend, layer_or_length=38.0, power_watts=5750.0, state=ui_state)
    with TrackedOperation("audit_drawing_intelligence", {"mark_issues_in_cad": False}, mutate_cad=False, state=ui_state):
        calc_engine.audit_drawing_intelligence(apt_backend, state=ui_state)

    gif_file = ASSETS_DIR / "demo_timelapse.gif"
    if gif_file.exists():
        ui_state.record_media(
            MediaAsset(
                kind="timelapse_gif",
                title="Apartment Evolution Timelapse",
                path=str(gif_file),
                filename=gif_file.name,
            )
        )

    port = _find_free_port()
    ui_app = create_studio_app(ui_state)
    cfg = uvicorn.Config(ui_app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(cfg)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    time.sleep(0.8)

    try:
        captured = _capture_ui_with_playwright(port)
        if captured:
            print("   -> Captured real Chromium/Edge screenshots: ui_dashboard_dark.png & ui_dashboard_light.png")
        else:
            _fallback_render_ui_snapshot("dark", ASSETS_DIR / "ui_dashboard_dark.png")
            _fallback_render_ui_snapshot("light", ASSETS_DIR / "ui_dashboard_light.png")
            print("   -> Generated fallback Studio snapshots: ui_dashboard_dark.png & ui_dashboard_light.png")
    finally:
        server.should_exit = True
    print("\nAll CADFlow MCP visual showcase assets generated successfully in docs/assets/!")


if __name__ == "__main__":
    main()
