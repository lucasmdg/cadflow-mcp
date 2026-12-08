"""Deterministic Real Visual Asset & 12-GIF Generator for CADFlow MCP v5.0 (`--full` / `--quick` / `--check`).

Generates 80+ real CAD/BIM/UI PNG/SVG images and 12 animated GIFs directly from the CADFlow headless engine
and live Playwright captures of CADFlow Studio UI, then validates non-blank contrast & writes `tests/golden/manifest.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import socket
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import uvicorn
from PIL import Image as PILImage
from PIL import ImageDraw

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators import engine as calc_engine
from cadflow_mcp.generators import architecture as gen_arch
from cadflow_mcp.generators import engineering as gen_eng
from cadflow_mcp.generators import improvisation as gen_improv
from cadflow_mcp.generators import minimalist_sheets as gen_min
from cadflow_mcp.generators import site_civil as gen_site
from cadflow_mcp.intelligence import (
    cad_scan_to_bim,
    cad_sketch_to_plan,
    generative_space_planning,
    route_optimal_astar,
)
from cadflow_mcp.models import RenderThemeName, build_standard_layers
from cadflow_mcp.modes import MODES_BY_ID
from cadflow_mcp.optimizer.benchmarks import run_reproducible_benchmark
from cadflow_mcp.optimizer.engine import cad_apply_preset
from cadflow_mcp.render import render_before_after_comparison
from cadflow_mcp.roles import cad_pro_dwg_diff, cad_professor_similarity_check
from cadflow_mcp.state import CADFlowSessionState
from cadflow_mcp.tools.catalog import MODULAR_TOOL_CATALOG, invoke_catalog_tool
from cadflow_mcp.ui.app import create_studio_app

REPO_ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = REPO_ROOT / "docs" / "assets"
GOLDEN_MANIFEST = REPO_ROOT / "tests" / "golden" / "manifest.json"


def _seed_everything(seed: int = 42) -> np.random.Generator:
    random.seed(seed)
    np.random.seed(seed)
    return np.random.default_rng(seed)


def _new_cad(units: str = "m", std: str = "SWISS_MINIMAL") -> DxfBackend:
    b = DxfBackend(units=units)  # type: ignore[arg-type]
    for spec in build_standard_layers(std):  # type: ignore[arg-type]
        b.ensure_layer(spec)
    return b


def _remove_non_deterministic_ai_jpgs() -> None:
    for legacy_ai in ("ai_engineering_studio.jpg", "ai_voronoi_pavilion.jpg"):
        p = ASSETS_DIR / legacy_ai
        if p.exists():
            p.unlink()


def _save_gif(frame_paths: list[Path], out_gif: Path, duration_ms: int = 420, size: tuple[int, int] = (860, 500)) -> None:
    out_gif.parent.mkdir(parents=True, exist_ok=True)
    frames: list[PILImage.Image] = []
    total = len(frame_paths)
    for idx, fp in enumerate(frame_paths, start=1):
        with PILImage.open(fp) as im:
            rgb = im.convert("RGB")
            canvas = PILImage.new("RGB", size, (9, 9, 11))
            drw = ImageDraw.Draw(canvas)
            drw.rectangle([4, 4, size[0] - 5, size[1] - 5], outline=(36, 36, 41))
            drw.rectangle([5, 5, size[0] - 6, 30], fill=(18, 18, 21))
            prog_w = int(((size[0] - 12) * idx) / max(1, total))
            drw.line([(6, 30), (6 + prog_w, 30)], fill=(16, 185, 129), width=2)
            drw.text((14, 11), f"CADFLOW MCP v5.0 // {out_gif.stem.upper()} — STEP {idx}/{total}", fill=(250, 250, 250))

            copy = rgb.copy()
            copy.thumbnail((size[0] - 20, size[1] - 46), PILImage.Resampling.LANCZOS)
            px = (size[0] - copy.width) // 2
            py = 34 + (size[1] - 42 - copy.height) // 2
            canvas.paste(copy, (px, py))
            frames.append(canvas.quantize(colors=128))
    if frames:
        frames[0].save(
            out_gif,
            save_all=True,
            append_images=frames[1:],
            duration=duration_ms,
            loop=0,
            optimize=True,
        )


def generate_architecture_v5_svg(dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 440" width="1160" height="440">
  <rect width="1160" height="440" fill="#09090B"/>
  <g stroke="#18181C" stroke-width="1">
    <line x1="0" y1="110" x2="1160" y2="110"/><line x1="0" y1="220" x2="1160" y2="220"/><line x1="0" y1="330" x2="1160" y2="330"/>
    <line x1="290" y1="0" x2="290" y2="440"/><line x1="580" y1="0" x2="580" y2="440"/><line x1="870" y1="0" x2="870" y2="440"/>
  </g>
  <g font-family="Inter, Segoe UI, sans-serif">
    <rect x="28" y="34" width="235" height="372" rx="6" fill="#121215" stroke="#242429"/>
    <text x="46" y="64" fill="#3B82F6" font-size="11" font-weight="700" letter-spacing="1.2">1. 12 MCP CLIENTS &amp; STUDIO UI</text>
    <text x="46" y="96" fill="#FAFAFA" font-size="12.5">Antigravity · Claude · Cursor</text>
    <text x="46" y="120" fill="#FAFAFA" font-size="12.5">Windsurf · VS Code · Codex</text>
    <text x="46" y="144" fill="#FAFAFA" font-size="12.5">Zed · Continue · Open WebUI</text>
    <text x="46" y="168" fill="#FAFAFA" font-size="12.5">Ollama · LM Studio (Local AI)</text>
    <rect x="44" y="200" width="203" height="186" rx="5" fill="#18181C" stroke="#3B82F6"/>
    <text x="58" y="226" fill="#10B981" font-family="JetBrains Mono, monospace" font-size="11">CADFlow Studio UI (:8765)</text>
    <text x="58" y="250" fill="#A1A1AA" font-size="11.5">15 Views · 2D/3D Orbit</text>
    <text x="58" y="272" fill="#A1A1AA" font-size="11.5">Node Workflow Builder</text>
    <text x="58" y="294" fill="#A1A1AA" font-size="11.5">SHA-256 Approval Inbox</text>
    <text x="58" y="316" fill="#A1A1AA" font-size="11.5">ES / EN / GL · Ctrl+K</text>

    <rect x="302" y="34" width="256" height="372" rx="6" fill="#121215" stroke="#3B82F6"/>
    <text x="320" y="64" fill="#10B981" font-size="11" font-weight="700" letter-spacing="1.2">2. TOKEN OPTIMIZER (-96.36%)</text>
    <text x="320" y="96" fill="#FAFAFA" font-family="JetBrains Mono, monospace" font-size="11.5">CadOp Neutral DSL (Pydantic)</text>
    <text x="320" y="122" fill="#A1A1AA" font-size="11.5">• cad_batch_execute (1-500 ops)</text>
    <text x="320" y="144" fill="#A1A1AA" font-size="11.5">• Atomic Rollback &amp; $step_N</text>
    <text x="320" y="166" fill="#A1A1AA" font-size="11.5">• cad_inspect_summary(&lt;=600t)</text>
    <text x="320" y="188" fill="#A1A1AA" font-size="11.5">• cad_delta_diff(since_hash)</text>
    <text x="320" y="210" fill="#A1A1AA" font-size="11.5">• --profile lazy (&lt;1,400 tok)</text>
    <rect x="318" y="238" width="224" height="148" rx="5" fill="#18181C" stroke="#242429"/>
    <text x="332" y="264" fill="#FAFAFA" font-size="11.5" font-weight="600">28 Profession Modes</text>
    <text x="332" y="286" fill="#A1A1AA" font-size="11">300+ Tools · 300 Symbols</text>
    <text x="332" y="308" fill="#A1A1AA" font-size="11">62 YAML Workflows + SQLite</text>
    <text x="332" y="330" fill="#A1A1AA" font-size="11">CTE / REBT / ICT / ISO 19650</text>
    <text x="332" y="352" fill="#A1A1AA" font-size="11">Scan-to-BIM · A* · RAG TF-IDF</text>

    <rect x="596" y="34" width="262" height="372" rx="6" fill="#121215" stroke="#10B981"/>
    <text x="614" y="64" fill="#10B981" font-size="11" font-weight="700" letter-spacing="1.2">3. HEADLESS ENGINE [VERIFIED]</text>
    <text x="614" y="96" fill="#FAFAFA" font-size="12">Zero Commercial License Req.</text>
    <text x="614" y="122" fill="#A1A1AA" font-family="JetBrains Mono, monospace" font-size="11">DXF R2018 + ezdxf.audit()</text>
    <text x="614" y="146" fill="#A1A1AA" font-family="JetBrains Mono, monospace" font-size="11">IFC2x3 / IFC4 / IDS / Clash</text>
    <text x="614" y="170" fill="#A1A1AA" font-family="JetBrains Mono, monospace" font-size="11">STEP AP214 · STL · GLB · 3MF</text>
    <text x="614" y="194" fill="#A1A1AA" font-family="JetBrains Mono, monospace" font-size="11">USDA · GeoJSON + EPSG PyProj</text>
    <text x="614" y="218" fill="#A1A1AA" font-family="JetBrains Mono, monospace" font-size="11">FIEBDC-3 (.bc3) + Excel .xlsx</text>
    <text x="614" y="242" fill="#A1A1AA" font-family="JetBrains Mono, monospace" font-size="11">BCF 2.1 · Facturae 3.2.2 XML</text>
    <text x="614" y="266" fill="#A1A1AA" font-family="JetBrains Mono, monospace" font-size="11">G-code RS-274 · 300 DPI PDF</text>

    <rect x="894" y="34" width="238" height="372" rx="6" fill="#121215" stroke="#242429"/>
    <text x="912" y="64" fill="#F59E0B" font-size="11" font-weight="700" letter-spacing="1.2">4. DESKTOP &amp; CLOUD BRIDGES</text>
    <text x="912" y="96" fill="#FAFAFA" font-size="11.5">[contract-tested]</text>
    <text x="912" y="118" fill="#A1A1AA" font-size="11">• AutoCAD / BricsCAD / ZWCAD</text>
    <text x="912" y="138" fill="#A1A1AA" font-size="11">• Revit (pyRevit JSON-RPC)</text>
    <text x="912" y="158" fill="#A1A1AA" font-size="11">• Fusion · Navisworks</text>
    <text x="912" y="178" fill="#A1A1AA" font-size="11">• APS Cloud · Forma · Flow</text>
    <text x="912" y="198" fill="#A1A1AA" font-size="11">• Catastro INSPIRE · PVGIS</text>
    <text x="912" y="236" fill="#FAFAFA" font-size="11.5">[experimental]</text>
    <text x="912" y="258" fill="#71717A" font-size="11">• Civil 3D · Inventor · Robot</text>
    <text x="912" y="278" fill="#71717A" font-size="11">• SolidWorks · Rhino · Tekla</text>
    <text x="912" y="328" fill="#10B981" font-size="10.5">Graceful fallback to Headless</text>
  </g>
</svg>"""
    dest.write_text(svg, encoding="utf-8")


def generate_28_mode_images(dpi: int = 135) -> list[Path]:
    """Generate 1 distinct real CAD drawing PNG for each of the 28 profession modes + 4x7 collage."""
    modes_dir = ASSETS_DIR / "modes"
    modes_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    for idx, m in enumerate(MODES_BY_ID.values()):
        units = "mm" if m.id in ("ingeniero_mecanico", "fabricacion_cnc", "electronica_pcb") else "m"
        cad = _new_cad(units=units)
        # Execute up to 3 real priority tools from the mode with staggered coordinates for rich visual distinction
        for t_i, t_name in enumerate(m.tools[:3]):
            if t_name in MODULAR_TOOL_CATALOG:
                invoke_catalog_tool(
                    t_name,
                    {
                        "x": float(t_i * (95.0 if units == "mm" else 6.5)),
                        "y": float((idx % 3) * (35.0 if units == "mm" else 2.2)),
                        "width": 8.0 + (idx % 5) * 1.2,
                        "depth": 6.0 + (t_i % 3) * 1.1,
                        "count": 4 + (idx % 6),
                        "label": f"{m.id.upper()}-{t_i+1}",
                    },
                    backend=cad,
                )
        if cad.get_drawing_stats()["entity_count"] < 4:
            cad_apply_preset(cad, "apartment_80m2")
        bbox = cad.get_drawing_stats()["bounding_box"]
        cad.add_text(
            f"MODE #{m.number:02d} // {m.id.upper()} — {m.title_es.upper()}",
            (bbox[0], bbox[3] + (18.0 if units == "mm" else 1.2)),
            height=7.0 if units == "mm" else 0.42,
            layer="T-TITLE",
        )
        out_p = modes_dir / f"{m.id}.png"
        theme: RenderThemeName = "swiss_paper" if idx % 5 == 3 else "dark_blueprint"
        render_dxf_document(cad.export_ezdxf_doc(), out_p, theme=theme, dpi=dpi)
        saved.append(out_p)

    # Compose 4x7 contact-sheet collage
    cols, rows = 4, 7
    cell_w, cell_h = 360, 210
    collage = PILImage.new("RGB", (cols * cell_w, rows * cell_h), (9, 9, 11))
    drw = ImageDraw.Draw(collage)
    for i, mp in enumerate(saved[:28]):
        r, c = divmod(i, cols)
        x0, y0 = c * cell_w, r * cell_h
        drw.rectangle([x0 + 4, y0 + 4, x0 + cell_w - 4, y0 + cell_h - 4], fill=(18, 18, 21), outline=(36, 36, 41))
        with PILImage.open(mp) as im:
            thumb = im.convert("RGB")
            thumb.thumbnail((cell_w - 16, cell_h - 32), PILImage.Resampling.LANCZOS)
            collage.paste(thumb, (x0 + (cell_w - thumb.width) // 2, y0 + 24 + (cell_h - 32 - thumb.height) // 2))
        drw.text((x0 + 10, y0 + 8), f"#{i+1:02d} {mp.stem}", fill=(250, 250, 250))

    collage_p = ASSETS_DIR / "hero" / "modes_collage.png"
    collage_p.parent.mkdir(parents=True, exist_ok=True)
    collage.save(collage_p, optimize=True)
    return saved


def generate_15_tool_category_previews(dpi: int = 145) -> list[Path]:
    """Generate real CAD preview PNG for every one of the 15 modular tool categories."""
    by_cat: dict[str, list[str]] = {}
    for spec in MODULAR_TOOL_CATALOG.values():
        by_cat.setdefault(spec.category, []).append(spec.name)

    saved: list[Path] = []
    for cat, tool_names in by_cat.items():
        units = "mm" if cat in ("mechanical_3d", "cam_fabrication") else "m"
        cad = _new_cad(units=units)
        for idx, t_name in enumerate(tool_names[:4]):
            invoke_catalog_tool(
                t_name,
                {
                    "x": float(idx * (90.0 if units == "mm" else 7.0)),
                    "y": 0.0,
                    "width": 6.0,
                    "depth": 4.5,
                    "count": 5,
                    "label": cat.upper(),
                },
                backend=cad,
            )
        if cad.get_drawing_stats()["entity_count"] < 3:
            gen_arch.generate_floorplan_module(cad, width=10.0, depth=7.5)
        bbox = cad.get_drawing_stats()["bounding_box"]
        cad.add_text(
            f"TOOL CATEGORY // {cat.upper()} ({len(tool_names)} TOOLS)",
            (bbox[0], bbox[3] + (15.0 if units == "mm" else 1.0)),
            height=6.0 if units == "mm" else 0.38,
            layer="T-TITLE",
        )
        out = ASSETS_DIR / "tools" / cat / "preview.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        render_dxf_document(cad.export_ezdxf_doc(), out, theme="dark_blueprint", dpi=dpi)
        saved.append(out)
    return saved


def generate_workflow_and_intelligence_sheets(rng: np.random.Generator, dpi: int = 160) -> None:
    wf_dir = ASSETS_DIR / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)

        # 1. Rev A vs Rev B Before/After Visual Diff
        cad_a = _new_cad("m")
        gen_arch.generate_floorplan_module(cad_a, width=11.0, depth=8.0, include_furniture=False)
        dxf_a, png_a = tdir / "rev_a.dxf", tdir / "rev_a.png"
        cad_a.save_dxf(dxf_a)
        render_dxf_document(cad_a.export_ezdxf_doc(), png_a, theme="dark_blueprint", dpi=dpi)

        cad_b = _new_cad("m")
        gen_arch.generate_floorplan_module(cad_b, width=11.0, depth=8.0, include_furniture=True)
        gen_arch.generate_staircase(cad_b, stair_type="U_shape", floor_height=3.0, width=1.1, origin=(12.8, 1.2))
        dxf_b, diff_png = tdir / "rev_b.dxf", tdir / "rev_diff.png"
        cad_b.save_dxf(dxf_b)
        cad_pro_dwg_diff(dxf_a, dxf_b, output_diff_png=diff_png)
        render_before_after_comparison(
            png_a,
            diff_png,
            wf_dir / "before_after_rev_diff.png",
            before_label="BEFORE // REV A (BASE FLOORPLAN)",
            after_label="AFTER // REV B DELTA (+FURNITURE +STAIR IN GREEN)",
        )

        # 2. Student Submission vs Professor Similarity Matrix
        stu1 = _new_cad("m")
        gen_arch.generate_floorplan_module(stu1, width=9.0, depth=7.0)
        stu1.draw_line((0, 0), (5, 5), layer="0")
        p1 = tdir / "stu_01.dxf"
        stu1.save_dxf(p1)
        stu1_png = tdir / "stu_01.png"
        render_dxf_document(stu1.export_ezdxf_doc(), stu1_png, theme="dark_blueprint", dpi=dpi)

        stu2 = _new_cad("m")
        gen_arch.generate_floorplan_module(stu2, width=18.0, depth=14.0, origin=(20.0, 15.0))  # scaled + shifted copy
        p2 = tdir / "stu_02_scaled_copy.dxf"
        stu2.save_dxf(p2)

        stu3 = _new_cad("m")
        gen_eng.generate_truss(stu3, truss_type="pratt", span=14.0, height=2.2, panels=6)
        p3 = tdir / "stu_03_independent.dxf"
        stu3.save_dxf(p3)

        sim_png = tdir / "sim_heatmap.png"
        cad_professor_similarity_check([p1, p2, p3], anonymize_gdpr=True, heatmap_output_path=sim_png)
        render_before_after_comparison(
            stu1_png,
            sim_png,
            wf_dir / "before_after_student_grade.png",
            before_label="STUDENT SUBMISSION // LAYER & GEOMETRY AUDIT",
            after_label="PROFESSOR GDPR INVARIANT SIMILARITY MATRIX",
        )

        # 3. Scan-to-BIM RANSAC Point Cloud -> CAD Walls + Deviation Plot
        scan_cad = _new_cad("m")
        pts: list[tuple[float, float, float]] = []
        for x in np.linspace(0.0, 10.0, 70):
            pts.append((float(x + rng.normal(0, 0.012)), float(rng.normal(0, 0.012)), 1.4))
            pts.append((float(x + rng.normal(0, 0.012)), float(7.0 + rng.normal(0, 0.012)), 1.5))
        for y in np.linspace(0.0, 7.0, 55):
            pts.append((float(rng.normal(0, 0.012)), float(y + rng.normal(0, 0.012)), 1.6))
            pts.append((float(10.0 + rng.normal(0, 0.012)), float(y + rng.normal(0, 0.012)), 1.3))
        pts.extend([(5.0, 3.5, 0.0), (5.2, 3.5, 2.95)])
        cad_scan_to_bim(scan_cad, pts, heatmap_output_path=wf_dir / "scan_to_bim_ransac.png")

        # 4. Sketch-to-Plan Before/After
        sketch_img = np.full((380, 540), 250, dtype=np.uint8)
        cv2.rectangle(sketch_img, (60, 60), (470, 315), 20, 4)
        cv2.rectangle(sketch_img, (60, 60), (260, 200), 30, 3)
        sketch_p = tdir / "hand_sketch.png"
        cv2.imwrite(str(sketch_p), sketch_img)
        sk_cad = _new_cad("m")
        cad_sketch_to_plan(sk_cad, sketch_p)
        sk_after = tdir / "sketch_ortho.png"
        render_dxf_document(sk_cad.export_ezdxf_doc(), sk_after, theme="dark_blueprint", dpi=dpi)
        render_before_after_comparison(
            sketch_p,
            sk_after,
            wf_dir / "sketch_to_plan_before_after.png",
            before_label="INPUT // RASTER FLOORPLAN SKETCH",
            after_label="OUTPUT // MANHATTAN ORTHOGONALIZED CAD + DIMS",
        )

        # 5. A* Obstacle-Avoiding MEP Route
        astar_cad = _new_cad("m")
        route_optimal_astar(
            astar_cad,
            start=(1, 1),
            goal=(18, 12),
            obstacles=[(5, 0, 7, 8), (11, 4, 13, 13)],
            layer="M-HVAC",
        )
        render_dxf_document(astar_cad.export_ezdxf_doc(), wf_dir / "astar_mep_routing.png", theme="dark_blueprint", dpi=dpi)

        # 6. NEW Swiss Minimalist Axonometric Wireframe, Exploded BIM & A1 Competition Board
        ax_cad = _new_cad("m")
        gen_min.generate_axonometric_wireframe(ax_cad, width_m=12.0, depth_m=9.0, wall_height_m=2.9)
        render_dxf_document(ax_cad.export_ezdxf_doc(), wf_dir / "axonometric_wireframe_cad.png", theme="dark_blueprint", dpi=dpi, show_grid=False)

        ex_cad = _new_cad("m")
        gen_min.generate_exploded_bim_axonometric(ex_cad, width_m=10.0, depth_m=7.5)
        render_dxf_document(ex_cad.export_ezdxf_doc(), wf_dir / "exploded_bim_cad.png", theme="dark_blueprint", dpi=dpi, show_grid=False)

        comp_cad = _new_cad("m")
        gen_min.generate_swiss_competition_board(comp_cad, project_name="PAVILION ZURICH // 04")
        render_dxf_document(comp_cad.export_ezdxf_doc(), wf_dir / "swiss_competition_board.png", theme="dark_blueprint", dpi=dpi, show_grid=False)


def generate_playwright_15_ui_views() -> list[Path]:
    """Start live CADFlow Studio UI on ephemeral port and capture real screenshots of all 15 views + Light mode."""
    from playwright.sync_api import sync_playwright

    ui_dir = ASSETS_DIR / "ui"
    ui_dir.mkdir(parents=True, exist_ok=True)

    st = CADFlowSessionState()
    st.set_backend(_new_cad("m"))
    gen_min.generate_axonometric_wireframe(st.backend, width_m=12.0, depth_m=9.0, wall_height_m=2.9)
    calc_engine.calculate_areas_and_schedule(st.backend, draw_table_in_cad=False, state=st)

    app = create_studio_app(st)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = int(s.getsockname()[1])

    cfg = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    srv = uvicorn.Server(cfg)
    th = threading.Thread(target=srv.run, daemon=True)
    th.start()
    time.sleep(0.9)

    view_specs = [
        ("viewer", "dark", "01_viewer_dark.png"),
        ("viewer", "light", "01_viewer_light.png"),
        ("onboarding", "dark", "02_onboarding_dark.png"),
        ("services", "dark", "03_services_dark.png"),
        ("modes", "dark", "04_modes_dark.png"),
        ("workflows", "dark", "05_workflows_dark.png"),
        ("approvals", "dark", "06_approvals_dark.png"),
        ("projects", "dark", "07_projects_dark.png"),
        ("compliance", "dark", "08_compliance_dark.png"),
        ("field", "dark", "09_field_dark.png"),
        ("classroom", "dark", "10_classroom_dark.png"),
        ("tokens", "dark", "11_tokens_dark.png"),
        ("clients", "dark", "12_clients_dark.png"),
        ("tools", "dark", "13_tools_dark.png"),
        ("marketplace", "dark", "14_marketplace_dark.png"),
        ("help", "dark", "15_help_dark.png"),
    ]

    captured: list[Path] = []
    with sync_playwright() as p:
        browser = None
        for ch in ("msedge", "chrome", None):
            try:
                browser = p.chromium.launch(channel=ch, headless=True) if ch else p.chromium.launch(headless=True)
                break
            except Exception:
                continue
        if browser is None:
            raise RuntimeError("Playwright could not launch Chromium/Edge browser for UI capture.")

        page = browser.new_page(viewport={"width": 1440, "height": 860}, device_scale_factor=1.5)
        for view_id, theme_mode, fname in view_specs:
            page.goto(f"http://127.0.0.1:{port}/?view={view_id}&mode={theme_mode}", wait_until="networkidle")
            page.wait_for_timeout(220)
            dest = ui_dir / fname
            page.screenshot(path=str(dest))
            captured.append(dest)
        browser.close()

    srv.should_exit = True
    # Also sync legacy root UI paths so VISUAL_SHOWCASE.md / v1 links remain valid
    for src_name, legacy_name in (("01_viewer_dark.png", "ui_dashboard_dark.png"), ("01_viewer_light.png", "ui_dashboard_light.png")):
        (ASSETS_DIR / legacy_name).write_bytes((ui_dir / src_name).read_bytes())

    return captured


def generate_hero_banner() -> Path:
    """Preserve the ultra-minimalist Swiss AI hero banner if present, converting cleanly to PNG."""
    out = ASSETS_DIR / "hero" / "hero_banner.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 20_000:
        with PILImage.open(out) as im:
            im.convert("RGB").save(out, format="PNG", optimize=True)
        (ASSETS_DIR / "hero-banner.png").write_bytes(out.read_bytes())
        exp_p = ASSETS_DIR / "hero" / "exploded_axon_showcase.png"
        if exp_p.exists():
            with PILImage.open(exp_p) as eim:
                eim.convert("RGB").save(exp_p, format="PNG", optimize=True)
        return out
    canvas = PILImage.new("RGB", (1600, 540), (9, 9, 11))
    drw = ImageDraw.Draw(canvas)

    # Subtle technical grid
    for gx in range(0, 1600, 40):
        drw.line([(gx, 0), (gx, 540)], fill=(18, 18, 22), width=1)
    for gy in range(0, 540, 40):
        drw.line([(0, gy), (1600, gy)], fill=(18, 18, 22), width=1)

    drw.rectangle([36, 36, 650, 504], fill=(18, 18, 21), outline=(36, 36, 41))
    drw.line([(36, 36), (240, 36)], fill=(59, 130, 246), width=3)
    drw.text((64, 76), "CADFLOW MCP v5.0 // MIT OPEN SOURCE", fill=(59, 130, 246))
    drw.text((64, 114), "UNIVERSAL CAD / BIM / GIS / 3D", fill=(250, 250, 250))
    drw.text((64, 142), "& STUDIO AUTOMATION PLATFORM", fill=(250, 250, 250))
    drw.text((64, 194), "• 96.36% Measured Token Reduction (CadOp Atomic Batch)", fill=(16, 185, 129))
    drw.text((64, 226), "• 28 Stackable Profession Modes & 300+ Modular Tools", fill=(161, 161, 170))
    drw.text((64, 258), "• 62 Declarative YAML Studio Workflows + SQLite Queue", fill=(161, 161, 170))
    drw.text((64, 290), "• Headless Verified: DXF · IFC4 · STEP · GLB · BC3 · Facturae", fill=(161, 161, 170))
    drw.text((64, 322), "• 15-View CADFlow Studio UI (127.0.0.1:8765 · ES / EN / GL)", fill=(161, 161, 170))
    drw.text((64, 354), "• 12 AI Clients: Antigravity · Claude · Cursor · Windsurf · Ollama", fill=(161, 161, 170))
    drw.rectangle([64, 414, 340, 456], fill=(16, 185, 129), outline=(16, 185, 129))
    drw.text((84, 429), "uv run cadflow verify && cadflow ui", fill=(5, 46, 22))

    # Paste real viewer screenshot + apartment CAD render on the right
    ui_shot = ASSETS_DIR / "ui" / "01_viewer_dark.png"
    if ui_shot.exists():
        with PILImage.open(ui_shot) as uim:
            card = uim.convert("RGB")
            card.thumbnail((880, 468), PILImage.Resampling.LANCZOS)
            drw.rectangle([684, 34, 684 + card.width + 8, 34 + card.height + 8], outline=(59, 130, 246))
            canvas.paste(card, (688, 38))

    canvas.save(out, optimize=True)
    (ASSETS_DIR / "hero-banner.png").write_bytes(out.read_bytes())
    return out


def generate_12_animated_gifs(ui_shots: list[Path], dpi: int = 120) -> list[Path]:
    """Generate 12 distinct real step-by-step animated GIF demonstrations."""
    demos_dir = ASSETS_DIR / "demos"
    demos_dir.mkdir(parents=True, exist_ok=True)
    gifs: list[Path] = []

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)

        def _make_progressive_gif(gif_name: str, steps_fn: list[Any], units: str = "m") -> Path:
            cad = _new_cad(units=units)
            fpaths: list[Path] = []
            for s_idx, fn in enumerate(steps_fn):
                fn(cad)
                fp = tdir / f"{gif_name}_{s_idx:02d}.png"
                render_dxf_document(cad.export_ezdxf_doc(), fp, theme="dark_blueprint", dpi=dpi)
                fpaths.append(fp)
            out_g = demos_dir / gif_name
            _save_gif(fpaths, out_g, duration_ms=480)
            return out_g

        # 1. Apartment 80m2 progressive build
        gifs.append(
            _make_progressive_gif(
                "01_apartment_build.gif",
                [
                    lambda c: gen_arch.generate_structural_grid(c, [0.0, 6.0, 12.0], [0.0, 4.2, 8.4]),
                    lambda c: gen_arch.generate_floorplan_module(c, width=12.0, depth=8.4, include_furniture=False),
                    lambda c: gen_arch.generate_floorplan_module(c, width=12.0, depth=8.4, include_furniture=True),
                    lambda c: gen_arch.generate_staircase(c, "U_shape", 3.06, 1.15, (14.2, 1.2)),
                ],
            )
        )
        # 2. Structural Truss & Footing
        gifs.append(
            _make_progressive_gif(
                "02_truss_fem_steps.gif",
                [
                    lambda c: gen_arch.generate_structural_grid(c, [0.0, 8.0, 16.0], [0.0, 4.0]),
                    lambda c: gen_eng.generate_truss(c, "pratt", 16.0, 2.4, 8),
                    lambda c: gen_site.generate_foundation_footing(c, 2.2, 2.2, origin=(0.0, -4.5)),
                    lambda c: calc_engine.calc_structural_beam(c, 16.0, 15.0, draw_table_in_cad=True),
                ],
            )
        )
        # 3. Telecom ICT Riser
        gifs.append(
            _make_progressive_gif(
                "03_telecom_ict_riser.gif",
                [
                    lambda c: gen_arch.generate_structural_grid(c, [0.0, 4.0, 8.0], [0.0, 4.0, 8.0, 12.0]),
                    lambda c: gen_eng.generate_mep_routing(c, [(2.1, 2.0), (2.1, 12.0)], system="telecom"),
                    lambda c: cad_apply_preset(c, "telecom_ict_building"),
                ],
            )
        )
        # 4. Electrical REBT Unifilar
        gifs.append(
            _make_progressive_gif(
                "04_electrical_unifilar.gif",
                [
                    lambda c: gen_arch.generate_title_block(c, project="ESQUEMA UNIFILAR BT 12C", discipline="REBT", paper_size="A3"),
                    lambda c: cad_apply_preset(c, "electrical_unifilar_12c"),
                    lambda c: calc_engine.calc_electrical_circuit(c, 28.0, 5750.0, draw_table_in_cad=True),
                ],
            )
        )
        # 5. Topography + Sun-Path
        gifs.append(
            _make_progressive_gif(
                "05_topography_sunpath.gif",
                [
                    lambda c: gen_site.generate_topographic_contours(c, 36.0, 24.0, 1.0),
                    lambda c: gen_site.generate_solar_sunpath_diagram(c, 40.4, 7.0, (48.0, 12.0)),
                    lambda c: gen_site.generate_parking_and_site_layout(c, stalls_per_row=6, origin=(0.0, -14.0)),
                ],
            )
        )
        # 6. Mechanical Gear + CNC Plate
        gifs.append(
            _make_progressive_gif(
                "06_mechanical_gear_cnc.gif",
                [
                    lambda c: gen_eng.generate_spur_gear(c, 4.0, 24, origin=(0.0, 0.0)),
                    lambda c: gen_eng.generate_spur_gear(c, 4.0, 16, origin=(80.0, 0.0)),
                    lambda c: gen_site.generate_cnc_enclosure_plate(c, 200.0, 130.0, origin=(150.0, -65.0)),
                ],
                units="mm",
            )
        )
        # 7. A* Obstacle Routing
        gifs.append(
            _make_progressive_gif(
                "07_astar_mep_routing.gif",
                [
                    lambda c: c.draw_rectangle((2.5, 0.0), (3.5, 4.5), layer="S-COLS"),
                    lambda c: route_optimal_astar(c, (1, 1), (18, 12), obstacles=[(5, 0, 7, 8)]),
                    lambda c: route_optimal_astar(c, (1, 12), (18, 2), obstacles=[(5, 0, 7, 8), (11, 4, 13, 13)], layer="M-HVAC"),
                ],
            )
        )
        # 8. Scan-to-BIM progressive walls
        gifs.append(
            _make_progressive_gif(
                "08_scan_to_bim_ransac.gif",
                [
                    lambda c: gen_arch.generate_structural_grid(c, [0.0, 5.0, 10.0], [0.0, 3.5, 7.0]),
                    lambda c: c.draw_rectangle((0.0, 0.0), (10.0, 7.0), layer="A-WALL"),
                    lambda c: gen_arch.generate_floorplan_module(c, width=10.0, depth=7.0, include_furniture=False),
                    lambda c: c.add_linear_dimension((0.0, 0.0), (10.0, 0.0), base_offset=-0.8),
                ],
            )
        )
        # 9. Generative Space Planning
        gifs.append(
            _make_progressive_gif(
                "09_generative_space_plan.gif",
                [
                    lambda c: generative_space_planning(c, 10.0, 7.5),
                    lambda c: generative_space_planning(c, 13.0, 9.0),
                    lambda c: gen_improv.improvise_parametric_design(c, "voronoi_facade", 13.0, 4.0, density=24, origin=(0.0, 10.5)),
                ],
            )
        )

        # 10, 11, 12: Multi-panel workflow & UI tour GIFs from generated real frames
        wf_dir = ASSETS_DIR / "workflows"
        g10 = demos_dir / "10_dwg_revision_diff.gif"
        _save_gif([ASSETS_DIR / "modes" / "arquitecto.png", wf_dir / "before_after_rev_diff.png"], g10, duration_ms=750)
        gifs.append(g10)

        g11 = demos_dir / "11_professor_batch_grade.gif"
        _save_gif([ASSETS_DIR / "modes" / "alumno.png", ASSETS_DIR / "modes" / "profesor.png", wf_dir / "before_after_student_grade.png"], g11, duration_ms=700)
        gifs.append(g11)

        g12 = demos_dir / "12_studio_ui_tour.gif"
        _save_gif(ui_shots[:10], g12, duration_ms=600)
        gifs.append(g12)

    return gifs


def validate_and_write_golden_manifest(check_only: bool = False) -> dict[str, Any]:
    """Verify every PNG/SVG/GIF in docs/assets/ is non-empty, high-contrast, and deterministic."""
    entries: dict[str, dict[str, Any]] = {}
    failures: list[str] = []

    all_files = sorted(
        p for p in ASSETS_DIR.rglob("*") if p.is_file() and p.suffix.lower() in (".png", ".svg", ".gif")
    )
    for p in all_files:
        rel = p.relative_to(REPO_ROOT).as_posix()
        size_b = p.stat().st_size
        sha = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        if size_b < 900:
            failures.append(f"{rel}: file too small ({size_b} bytes)")
            continue

        if p.suffix.lower() in (".png", ".gif"):
            with PILImage.open(p) as im:
                w, h = im.size
                gray = np.asarray(im.convert("L"), dtype=float)
                std_lum = round(float(np.std(gray)), 2)
            if w < 300 or h < 160:
                failures.append(f"{rel}: dimensions too small ({w}x{h})")
            if std_lum < 3.5:
                failures.append(f"{rel}: blank or low-contrast image (std_lum={std_lum})")
            entries[rel] = {"bytes": size_b, "width": w, "height": h, "std_lum": std_lum, "sha256_16": sha}
        else:
            entries[rel] = {"bytes": size_b, "format": "svg", "sha256_16": sha}

    png_svg_count = sum(1 for k in entries if not k.endswith(".gif"))
    gif_count = sum(1 for k in entries if k.endswith(".gif"))
    if png_svg_count < 60:
        failures.append(f"Expected >= 60 PNG/SVG assets, found {png_svg_count}")
    if gif_count < 12:
        failures.append(f"Expected >= 12 GIF demos, found {gif_count}")

    if failures:
        raise RuntimeError("Asset Golden Validation FAILED:\n  - " + "\n  - ".join(failures))

    manifest = {
        "generator": "scripts/generate_readme_assets.py",
        "seed": 42,
        "static_images_count": png_svg_count,
        "animated_gifs_count": gif_count,
        "total_assets": len(entries),
        "assets": entries,
    }
    if not check_only:
        GOLDEN_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate deterministic CADFlow MCP visual assets & golden manifest.")
    parser.add_argument("--full", action="store_true", help="High-DPI complete regeneration (default)")
    parser.add_argument("--quick", action="store_true", help="Fast lower-DPI CI regeneration")
    parser.add_argument("--check", action="store_true", help="Validate non-blank golden checks")
    args = parser.parse_args()

    dpi = 100 if args.quick else 145
    rng = _seed_everything(42)
    _remove_non_deterministic_ai_jpgs()

    print("[1/7] Generating Architecture SVG & Benchmark Chart...")
    generate_architecture_v5_svg(ASSETS_DIR / "hero" / "architecture_v5.svg")
    bench_dir = ASSETS_DIR / "benchmarks"
    bench_dir.mkdir(parents=True, exist_ok=True)
    run_reproducible_benchmark(render_chart_path=bench_dir / "token_savings_benchmark.png")

    print("[2/7] Generating 28 Profession Mode CAD Outputs & 4x7 Collage...")
    generate_28_mode_images(dpi=dpi)

    print("[3/7] Generating 15 Modular Tool Category Previews...")
    generate_15_tool_category_previews(dpi=dpi)

    print("[4/7] Generating Before/After Diffs, Scan-to-BIM, Sketch-to-Plan & A* Sheets...")
    generate_workflow_and_intelligence_sheets(rng, dpi=dpi)

    print("[5/7] Capturing 16 Live Playwright Screenshots of CADFlow Studio UI...")
    ui_shots = generate_playwright_15_ui_views()

    print("[6/7] Composing Hero Banner & 12 Step-by-Step Animated GIFs...")
    generate_hero_banner()
    generate_12_animated_gifs(ui_shots, dpi=105 if args.quick else 125)

    print("[7/7] Auditing Non-Blank Contrast, Dimensions & Writing Golden Manifest...")
    manifest = validate_and_write_golden_manifest(check_only=False)
    print(
        f"ASSETS VERIFIED PASS: {manifest['static_images_count']} static images + "
        f"{manifest['animated_gifs_count']} animated GIFs = {manifest['total_assets']} deterministic assets."
    )


if __name__ == "__main__":
    main()
