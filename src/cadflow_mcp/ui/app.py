"""FastAPI + WebSocket Server for CADFlow Studio UI with Live Viewport, Telemetry, KPIs, and Exports."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response

from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators import engine as calc_engine
from cadflow_mcp.calculators import simulators as calc_sim
from cadflow_mcp.generators import architecture as gen_arch
from cadflow_mcp.generators import engineering as gen_eng
from cadflow_mcp.generators import improvisation as gen_improv
from cadflow_mcp.generators import site_civil as gen_site
from cadflow_mcp.models import RenderThemeName, build_standard_layers
from cadflow_mcp.state import GLOBAL_STATE, CADFlowSessionState, TrackedOperation

STATIC_DIR = Path(__file__).parent / "static"


def create_studio_app(state: CADFlowSessionState | None = None) -> FastAPI:
    """Instantiate the CADFlow Studio UI FastAPI application."""
    st = state or GLOBAL_STATE
    app = FastAPI(
        title="CADFlow Studio UI",
        version="1.0.0",
        description="Swiss-Minimalist Real-Time CAD Viewport, MCP Telemetry & Engineering KPI Dashboard",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "cadflow-studio-ui", "backend": st.backend.backend_name}

    @app.get("/", response_class=HTMLResponse)
    async def index() -> HTMLResponse:
        html_path = STATIC_DIR / "index.html"
        return HTMLResponse(html_path.read_text(encoding="utf-8"))

    @app.get("/api/state")
    async def api_state() -> dict[str, Any]:
        data = st.summary_dict()
        data["layers"] = st.backend.list_layers()
        return data

    @app.get("/api/preview.svg")
    async def api_preview_svg(
        theme: RenderThemeName = Query(default="dark_blueprint"),
    ) -> Response:
        stats = st.backend.get_drawing_stats()
        if stats.get("entity_count", 0) == 0:
            bg = "#09090B" if theme == "dark_blueprint" else "#FAFAFA"
            fg = "#52525B" if theme == "dark_blueprint" else "#71717A"
            empty_svg = (
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 560">'
                f'<rect width="960" height="560" fill="{bg}"/>'
                f'<text x="480" y="275" text-anchor="middle" fill="{fg}" '
                f'font-family="JetBrains Mono, monospace" font-size="13" letter-spacing="1.5">'
                f"CADFLOW VIEWPORT READY // AWAITING MCP GEOMETRY"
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
        if clean_fmt not in ("dxf", "svg", "png", "pdf"):
            raise HTTPException(status_code=400, detail="Unsupported format. Choose dxf, svg, png, or pdf.")

        export_dir = st.output_dir / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        out_path = export_dir / f"cadflow_sheet_{theme}.{clean_fmt}"

        if clean_fmt == "dxf":
            st.backend.save_dxf(out_path)
            media_type = "application/dxf"
        else:
            render_dxf_document(st.backend.export_ezdxf_doc(), out_path, theme=theme, dpi=300)
            media_map = {
                "svg": "image/svg+xml",
                "png": "image/png",
                "pdf": "application/pdf",
            }
            media_type = media_map[clean_fmt]

        return FileResponse(path=out_path, filename=out_path.name, media_type=media_type)

    @app.get("/api/media/{filename}")
    async def api_media_file(filename: str) -> FileResponse:
        safe_name = Path(filename).name
        candidate = st.media_dir / safe_name
        if not candidate.exists():
            # Also check docs/assets fallback for showcase media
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
            st.backend.reset_drawing(units="mm" if p == "gear" else "m")
            for spec in build_standard_layers("SWISS_MINIMAL"):
                st.backend.ensure_layer(spec)

            if p == "gear":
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
                st.backend.reset_drawing(units="mm")
                for spec in build_standard_layers("SWISS_MINIMAL"):
                    st.backend.ensure_layer(spec)
                res = gen_site.generate_steel_profile_section(st.backend, profile="IPE_300", origin=(0.0, 0.0))
                gen_site.generate_steel_profile_section(st.backend, profile="HEB_260", origin=(360.0, 0.0))
            elif p == "cnc":
                st.backend.reset_drawing(units="mm")
                for spec in build_standard_layers("SWISS_MINIMAL"):
                    st.backend.ensure_layer(spec)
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
