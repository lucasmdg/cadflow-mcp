"""FastAPI + WebSocket Server for CADFlow Studio UI v5.0 (15 Views, 127.0.0.1:8765, Trilingual ES/EN/GL)."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel

from cadflow_mcp import PROFESSIONAL_DISCLAIMER_ES, __version__
from cadflow_mcp.automation.engine import cad_workflow_from_prompt, execute_workflow
from cadflow_mcp.automation.library import build_builtin_workflow_specs
from cadflow_mcp.backends.registry import GLOBAL_REGISTRY
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators import engine as calc_engine
from cadflow_mcp.calculators import simulators as calc_sim
from cadflow_mcp.exporters.formats import (
    export_bc3_budget,
    export_facturae_xml,
    export_gcode_25d,
    export_ifc_document,
    export_mesh_3d,
    export_step_ap214,
    export_xlsx_schedule,
)
from cadflow_mcp.generators import architecture as gen_arch
from cadflow_mcp.generators import engineering as gen_eng
from cadflow_mcp.generators import improvisation as gen_improv
from cadflow_mcp.generators import minimalist_sheets as gen_min
from cadflow_mcp.generators import site_civil as gen_site
from cadflow_mcp.i18n import CATALOGS as TRANSLATIONS
from cadflow_mcp.models import RenderThemeName, build_standard_layers
from cadflow_mcp.modes import GLOBAL_MODES, compute_mode_catalog_tokens
from cadflow_mcp.optimizer.benchmarks import run_reproducible_benchmark
from cadflow_mcp.optimizer.engine import GLOBAL_TOKEN_TRACKER
from cadflow_mcp.plugins_loader import load_plugins_from_directory
from cadflow_mcp.presets import list_presets
from cadflow_mcp.roles import GLOBAL_APPROVALS, ApprovalState
from cadflow_mcp.rulepacks import evaluate_rulepack, list_rulepacks
from cadflow_mcp.security import GLOBAL_SECURITY
from cadflow_mcp.state import GLOBAL_STATE, CADFlowSessionState, TrackedOperation
from cadflow_mcp.tools.catalog import MODULAR_TOOL_CATALOG, invoke_catalog_tool, search_catalog_tools

STATIC_DIR = Path(__file__).parent / "static"
_CACHED_BENCH: dict[str, Any] | None = None


class ModeSelectBody(BaseModel):
    modes: list[str]
    stack: bool = False


class WorkflowRunBody(BaseModel):
    workflow_id: str
    dry_run: bool = False


class PromptWorkflowBody(BaseModel):
    prompt: str


class ApprovalTransitionBody(BaseModel):
    deliverable_id: str
    target_state: ApprovalState
    reviewer: str = "Arquitecto Director"
    comment: str = ""
    title: str = "Plano Ejecución P01"


class ToolInvokeBody(BaseModel):
    tool_name: str
    params: dict[str, Any] = {}


def create_studio_app(state: CADFlowSessionState | None = None) -> FastAPI:
    """Instantiate the CADFlow Studio UI v5.0 FastAPI application."""
    st = state or GLOBAL_STATE
    app = FastAPI(
        title="CADFlow Studio UI",
        version=__version__,
        description="Universal CAD/BIM/GIS/3D & Studio Automation Operating System",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if not GLOBAL_APPROVALS.items:
        GLOBAL_APPROVALS.register_deliverable(
            "EXP-2026-ARQ-01",
            "Proyecto Básico y de Ejecución — Vivienda 80m2 + ICT",
            st.backend.compute_state_hash(),
            author="Estudio CADFlow",
        )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "service": "cadflow-studio-ui",
            "version": __version__,
            "backend": st.backend.backend_name,
        }

    @app.get("/", response_class=HTMLResponse)
    async def index() -> HTMLResponse:
        html_path = STATIC_DIR / "index.html"
        return HTMLResponse(html_path.read_text(encoding="utf-8"))

    @app.get("/api/i18n/{lang}")
    async def api_i18n(lang: str) -> dict[str, Any]:
        code = lang.lower().strip()
        if code not in TRANSLATIONS:
            code = "es"
        strings = dict(TRANSLATIONS.get(code, TRANSLATIONS["es"]))  # type: ignore[call-overload]
        return {"lang": code, "strings": strings, "disclaimer": PROFESSIONAL_DISCLAIMER_ES}

    @app.get("/api/state")
    async def api_state() -> dict[str, Any]:
        data = st.summary_dict()
        data["version"] = __version__
        data["layers"] = st.backend.list_layers()
        data["active_modes"] = GLOBAL_MODES.get_active_profile()
        data["disclaimer"] = PROFESSIONAL_DISCLAIMER_ES
        return data

    @app.get("/api/services")
    async def api_services() -> dict[str, Any]:
        svcs = GLOBAL_REGISTRY.detect_all()
        tiers = {"verified": 0, "contract-tested": 0, "experimental": 0}
        for s in svcs:
            t = str(s["verification_tier"])
            tiers[t] = tiers.get(t, 0) + 1
        return {"count": len(svcs), "tier_counts": tiers, "services": svcs}

    @app.get("/api/modes")
    async def api_modes() -> dict[str, Any]:
        all_m = GLOBAL_MODES.all_modes()
        items = [
            {
                "id": m.id,
                "number": m.number,
                "title_es": m.title_es,
                "title_en": m.title_en,
                "group": m.group,
                "tone": m.tone,
                "max_catalog_tokens": m.max_catalog_tokens,
                "measured_tokens": compute_mode_catalog_tokens(m),
                "rulepacks": list(m.rulepacks),
                "tools": list(m.tools),
                "workflows": list(m.workflows),
                "prompts": list(m.prompts),
                "image": f"/api/assets/modes/{m.id}.png",
            }
            for m in all_m.values()
        ]
        return {"active": GLOBAL_MODES.get_active_profile(), "modes": items}

    @app.post("/api/modes/select")
    async def api_modes_select(body: ModeSelectBody) -> dict[str, Any]:
        if body.stack:
            merged = list(dict.fromkeys([*GLOBAL_MODES.active_ids, *body.modes]))
            return GLOBAL_MODES.set_modes(merged)
        return GLOBAL_MODES.set_modes(body.modes)

    @app.get("/api/workflows")
    async def api_workflows() -> dict[str, Any]:
        specs = build_builtin_workflow_specs()
        items = [
            {
                "id": w.id,
                "name": w.name,
                "category": w.category,
                "mode": w.mode,
                "triggers": [t.type for t in w.triggers],
                "token_budget": w.token_budget,
                "steps": [{"id": s.id, "action": s.action, "agent": s.agent} for s in w.steps],
            }
            for w in specs.values()
        ]
        return {"count": len(items), "workflows": items}

    @app.post("/api/workflows/run")
    async def api_workflows_run(body: WorkflowRunBody) -> dict[str, Any]:
        specs = build_builtin_workflow_specs()
        if body.workflow_id not in specs:
            raise HTTPException(status_code=404, detail=f"Workflow '{body.workflow_id}' not found.")
        return execute_workflow(specs[body.workflow_id], backend=st.backend, dry_run=body.dry_run)

    @app.post("/api/workflows/from-prompt")
    async def api_workflows_from_prompt(body: PromptWorkflowBody) -> dict[str, Any]:
        return cad_workflow_from_prompt(body.prompt)

    @app.get("/api/approvals")
    async def api_approvals() -> dict[str, Any]:
        return {
            "deliverables": list(GLOBAL_APPROVALS.items.values()),
            "audit_chain_valid": GLOBAL_SECURITY.audit_chain.verify_integrity(),
            "audit_tail": GLOBAL_SECURITY.audit_chain.entries[-12:],
        }

    @app.post("/api/approvals/transition")
    async def api_approvals_transition(body: ApprovalTransitionBody) -> dict[str, Any]:
        if body.deliverable_id not in GLOBAL_APPROVALS.items:
            GLOBAL_APPROVALS.register_deliverable(
                body.deliverable_id,
                body.title,
                st.backend.compute_state_hash(),
                author=body.reviewer,
            )
        try:
            return GLOBAL_APPROVALS.transition(
                body.deliverable_id,
                body.target_state,
                reviewer=body.reviewer,
                comment=body.comment,
            )
        except (PermissionError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/compliance")
    async def api_compliance() -> dict[str, Any]:
        packs = ["es_cte_sua_si", "es_rebt_rd842_2002", "es_ict_rd346_2011", "iso_19650_128_7200"]
        reports = [evaluate_rulepack(st.backend, pid) for pid in packs]
        return {"reports": reports, "disclaimer": PROFESSIONAL_DISCLAIMER_ES}

    @app.get("/api/tokens")
    async def api_tokens() -> dict[str, Any]:
        global _CACHED_BENCH
        if _CACHED_BENCH is None:
            _CACHED_BENCH = run_reproducible_benchmark()
        return {
            "live_session": GLOBAL_TOKEN_TRACKER.metrics(),
            "benchmark": _CACHED_BENCH,
        }

    @app.get("/api/clients")
    async def api_clients() -> dict[str, Any]:
        from cadflow_mcp.cli import SUPPORTED_CLIENTS, build_client_config_payload

        configs: list[dict[str, Any]] = []
        for cl in SUPPORTED_CLIENTS:
            fname, payload = build_client_config_payload(cl, portable=True)
            configs.append({"client": cl, "filename": fname, "config": payload})
        return {"count": len(configs), "clients": configs}

    @app.get("/api/tools")
    async def api_tools(
        q: str = Query(default=""),
        category: str | None = Query(default=None),
        limit: int = Query(default=60, le=350),
    ) -> dict[str, Any]:
        categories = sorted({spec.category for spec in MODULAR_TOOL_CATALOG.values()})
        matches = search_catalog_tools(query=q, category=category or None, limit=limit)
        return {
            "total_catalog": len(MODULAR_TOOL_CATALOG),
            "categories": categories,
            "items": matches,
        }

    @app.post("/api/tools/invoke")
    async def api_tools_invoke(body: ToolInvokeBody) -> dict[str, Any]:
        if body.tool_name not in MODULAR_TOOL_CATALOG:
            raise HTTPException(status_code=404, detail=f"Unknown tool '{body.tool_name}'")
        with TrackedOperation(body.tool_name, body.params):
            return invoke_catalog_tool(body.tool_name, body.params, backend=st.backend)

    @app.get("/api/projects")
    async def api_projects() -> dict[str, Any]:
        bom = calc_engine.generate_bom_and_cost_estimate(st.backend)
        projects = [
            {
                "code": "EXP-2026-014",
                "name": "Vivienda Unifamiliar Pasiva + ICT",
                "client": "Promotora Atlántica S.L.",
                "phase": "Proyecto de Ejecución",
                "hours_logged": 46.5,
                "pem_eur": round(max(68400.0, float(bom.get("estimated_total_eur", 0.0))), 2),
                "status": "En Revisión",
            },
            {
                "code": "EXP-2026-019",
                "name": "Nave Logística Pórticos IPE-360 (1.200 m²)",
                "client": "Logística Noroeste",
                "phase": "Cálculo Estructural & Mediciones BC3",
                "hours_logged": 31.0,
                "pem_eur": 312500.00,
                "status": "Aprobado",
            },
            {
                "code": "EXP-2026-022",
                "name": "Reforma Local Comercial + REBT + Climatización",
                "client": "Grupo Retail Centro",
                "phase": "Licencia Municipal",
                "hours_logged": 18.5,
                "pem_eur": 44900.00,
                "status": "Emitido",
            },
        ]
        return {"projects": projects, "active_bom": bom}

    @app.get("/api/marketplace")
    async def api_marketplace() -> dict[str, Any]:
        plugins = load_plugins_from_directory()
        return {
            "plugins": [{"name": p.name, "description": p.description, "source": str(p.source_file)} for p in plugins],
            "presets": list_presets(),
            "rulepacks": list_rulepacks(),
            "workflow_count": len(build_builtin_workflow_specs()),
        }

    @app.get("/api/preview.svg")
    async def api_preview_svg(
        theme: RenderThemeName = Query(default="dark_blueprint"),
    ) -> Response:
        stats = st.backend.get_drawing_stats()
        if stats.get("entity_count", 0) == 0:
            bg = "#09090B" if theme == "dark_blueprint" else "#FAFAFA"
            fg = "#71717A" if theme == "dark_blueprint" else "#52525B"
            empty_svg = (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540">'
                f'<rect width="960" height="540" fill="{bg}"/>'
                f'<g stroke="{fg}" stroke-opacity="0.16" stroke-width="1">'
                f'<line x1="0" y1="270" x2="960" y2="270"/><line x1="480" y1="0" x2="480" y2="540"/></g>'
                f'<text x="480" y="266" text-anchor="middle" fill="{fg}" '
                f'font-family="JetBrains Mono, monospace" font-size="13" letter-spacing="1.4">'
                f"CADFLOW VIEWPORT READY // SELECT PRESET OR CONNECT MCP CLIENT"
                f"</text></svg>"
            )
            return Response(content=empty_svg, media_type="image/svg+xml")

        with tempfile.TemporaryDirectory() as tmpdir:
            svg_file = Path(tmpdir) / "live_preview.svg"
            render_dxf_document(
                st.backend.export_ezdxf_doc(),
                svg_file,
                theme=theme,
                dpi=180,
                show_grid=True,
            )
            svg_bytes = svg_file.read_bytes()
        return Response(
            content=svg_bytes,
            media_type="image/svg+xml",
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/api/export/{fmt}")
    async def api_export(
        fmt: str,
        theme: RenderThemeName = Query(default="dark_blueprint"),
    ) -> FileResponse:
        clean_fmt = fmt.lower().strip().lstrip(".")
        allowed = ("dxf", "svg", "png", "pdf", "ifc", "stl", "glb", "step", "bc3", "xlsx", "gcode", "facturae")
        if clean_fmt not in allowed:
            raise HTTPException(status_code=400, detail=f"Unsupported format. Choose one of: {', '.join(allowed)}")

        export_dir = st.output_dir / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        ext = "xml" if clean_fmt == "facturae" else clean_fmt
        out_path = export_dir / f"cadflow_export_{theme}.{ext}"
        doc = st.backend.export_ezdxf_doc()

        if clean_fmt == "dxf":
            st.backend.save_dxf(out_path)
            media_type = "application/dxf"
        elif clean_fmt in ("svg", "png", "pdf"):
            render_dxf_document(doc, out_path, theme=theme, dpi=300)
            media_type = {"svg": "image/svg+xml", "png": "image/png", "pdf": "application/pdf"}[clean_fmt]
        elif clean_fmt == "ifc":
            export_ifc_document(doc, out_path)
            media_type = "application/octet-stream"
        elif clean_fmt in ("stl", "glb"):
            export_mesh_3d(doc, out_path)
            media_type = "model/gltf-binary" if clean_fmt == "glb" else "model/stl"
        elif clean_fmt == "step":
            export_step_ap214(doc, out_path)
            media_type = "application/STEP"
        elif clean_fmt == "bc3":
            bom = calc_engine.generate_bom_and_cost_estimate(st.backend)
            export_bc3_budget(
                bom["items"]
                or [{"code": "P01", "unit": "ud", "description": "Partida CAD", "quantity": 1.0, "unit_price_eur": 120.0}],
                out_path,
            )
            media_type = "text/plain"
        elif clean_fmt == "xlsx":
            bom = calc_engine.generate_bom_and_cost_estimate(st.backend)
            export_xlsx_schedule(
                bom["items"]
                or [{"code": "P01", "unit": "ud", "description": "Partida CAD", "quantity": 1.0, "unit_price_eur": 120.0}],
                out_path,
            )
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        elif clean_fmt == "gcode":
            export_gcode_25d(doc, out_path)
            media_type = "text/plain"
        else:
            export_facturae_xml(
                output_path=out_path,
                invoice_number="FAC-2026-001",
                seller_name="Estudio Técnico CADFlow S.L.P.",
                seller_tax_id="B12345678",
                buyer_name="Promotora Atlántica S.L.",
                buyer_tax_id="B87654321",
                lines=[{"description": "Honorarios Proyecto Técnico CAD/BIM", "quantity": 1.0, "unit_price": 4500.0}],
            )
            media_type = "application/xml"

        return FileResponse(path=out_path, filename=out_path.name, media_type=media_type)

    @app.get("/api/assets/{subpath:path}")
    async def api_docs_assets(subpath: str) -> FileResponse:
        repo_assets = (Path(__file__).resolve().parents[3] / "docs" / "assets").resolve()
        candidate = (repo_assets / subpath).resolve()
        if not str(candidate).startswith(str(repo_assets)) or not candidate.exists():
            raise HTTPException(status_code=404, detail="Asset not found.")
        return FileResponse(path=candidate)

    @app.get("/api/media/{filename}")
    async def api_media_file(filename: str) -> FileResponse:
        safe_name = Path(filename).name
        candidate = st.media_dir / safe_name
        if not candidate.exists():
            repo_asset = Path(__file__).resolve().parents[3] / "docs" / "assets" / safe_name
            if repo_asset.exists():
                candidate = repo_asset
            else:
                raise HTTPException(status_code=404, detail="Media asset not found.")
        return FileResponse(path=candidate)

    @app.post("/api/demo/{preset}")
    async def api_trigger_preset(preset: str) -> dict[str, Any]:
        """Interactive Studio quick-generator for instant architectural/engineering testing."""
        p = preset.lower().strip()
        with TrackedOperation(f"studio_preset_{p}", {"preset": p}):
            st.backend.reset_drawing(units="mm" if p in ("gear", "steel", "cnc") else "m")
            for spec in build_standard_layers("SWISS_MINIMAL"):
                st.backend.ensure_layer(spec)

            if p == "axonometric":
                res = gen_min.generate_axonometric_wireframe(st.backend, width_m=12.0, depth_m=9.0, wall_height_m=2.9)
            elif p == "exploded":
                res = gen_min.generate_exploded_bim_axonometric(st.backend, width_m=10.0, depth_m=7.5)
            elif p == "competition":
                res = gen_min.generate_swiss_competition_board(st.backend, project_name="PAVILION ZURICH // 04")
            elif p == "gear":
                res = gen_eng.generate_spur_gear(st.backend, module=4.5, teeth=28, bore_diameter=26.0)
            elif p == "voronoi":
                res = gen_improv.improvise_parametric_design(
                    st.backend, pattern="voronoi_facade", width=18.0, height=10.0, density=46
                )
            elif p == "truss":
                res = gen_eng.generate_truss(st.backend, truss_type="pratt", span=16.0, height=2.4, panels=8)
                calc_sim.simulate_beam_fem(span_m=16.0, udl_kn_m=14.0, I_cm4=48200.0, state=st)
            elif p == "topography":
                res = gen_site.generate_topographic_contours(st.backend, width=42.0, depth=28.0, contour_interval=0.5)
                gen_site.generate_solar_sunpath_diagram(st.backend, latitude_deg=40.4, radius=7.5, origin=(54.0, 14.0))
                calc_sim.calc_solar_pv_yield(roof_area_m2=85.0, latitude_deg=40.4, state=st)
                calc_engine.audit_drawing_intelligence(st.backend, state=st)
            elif p == "steel":
                res = gen_site.generate_steel_profile_section(st.backend, profile="IPE_300", origin=(0.0, 0.0))
                gen_site.generate_steel_profile_section(st.backend, profile="HEB_260", origin=(360.0, 0.0))
            elif p == "cnc":
                res = gen_site.generate_cnc_enclosure_plate(st.backend, width_mm=220.0, height_mm=140.0)
            else:
                gen_arch.generate_structural_grid(
                    st.backend, x_axes=[0.0, 6.8, 12.6], y_axes=[0.0, 4.5, 8.8], origin=(0.0, 0.0)
                )
                res = gen_arch.generate_floorplan_module(st.backend, width=12.6, depth=8.8, origin=(0.0, 0.0))
                gen_arch.generate_staircase(
                    st.backend, stair_type="U_shape", floor_height=3.06, width=1.15, origin=(15.0, 1.2)
                )
                calc_engine.calculate_areas_and_schedule(st.backend, draw_table_in_cad=True, state=st)
                calc_engine.generate_bom_and_cost_estimate(st.backend, state=st)
                calc_engine.calc_electrical_circuit(
                    st.backend, layer_or_length=34.0, power_watts=5750.0, state=st
                )
                calc_engine.audit_drawing_intelligence(st.backend, state=st)
        return {"status": "ok", "preset": p, "result": res}

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket) -> None:
        await ws.accept()
        queue = st.subscribe()
        try:
            await ws.send_json({"type": "initial_state", "state": st.summary_dict()})
            while True:
                msg = await queue.get()
                await ws.send_json(msg)
        except WebSocketDisconnect:
            pass
        finally:
            st.unsubscribe(queue)

    return app


__all__ = ["create_studio_app"]
