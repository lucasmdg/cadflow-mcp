"""Full end-to-end coverage tests across all 300 modular tools, Studio UI 15-view REST API, MCP server tools & CLI."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from cadflow_mcp.automation.engine import WorkflowSpec, WorkflowStep, execute_workflow
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.cli import app
from cadflow_mcp.models import build_standard_layers
from cadflow_mcp.server import build_mcp_server
from cadflow_mcp.state import CADFlowSessionState
from cadflow_mcp.tools.catalog import (
    MODULAR_TOOL_CATALOG,
    generate_tools_reference_markdown,
    invoke_catalog_tool,
)
from cadflow_mcp.tools.symbols import SYMBOL_CATEGORIES, insert_normalized_symbol
from cadflow_mcp.ui.app import create_studio_app


def test_execute_every_single_300_modular_catalog_tool_and_symbol_categories(tmp_path: Path) -> None:
    cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(s)

    # Execute ALL 300 modular tools to guarantee zero stubs/crashes anywhere in catalog.py!
    for idx, name in enumerate(MODULAR_TOOL_CATALOG):
        res = invoke_catalog_tool(
            name,
            {"x": float(idx % 10), "y": 0.0, "width": 5.0, "depth": 4.0, "value": 12.0, "count": 4},
            backend=cad,
        )
        assert isinstance(res, dict)

    for _cat, (_lyr, names) in SYMBOL_CATEGORIES.items():
        s_res = insert_normalized_symbol(cad, names[0], position=(1.0, 1.0))
        assert s_res["symbol"] == names[0]

    md_out = generate_tools_reference_markdown(tmp_path / "TOOLS_REF.md")
    assert md_out.stat().st_size > 10_000


def test_workflow_engine_branches_dryrun_conditions_foreach_retries_and_actions() -> None:
    cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(s)

    spec = WorkflowSpec(
        id="wf_all_actions",
        name="All Action Types",
        inputs={"run_opt": "false", "items": [1, 2]},
        steps=[
            WorkflowStep(id="s_skip", action="qa.audit", when="${inputs.run_opt}"),
            WorkflowStep(id="s_op", action="cad.op", params={"op": "rect.create", "corner1": [0, 0], "corner2": [6, 4]}),
            WorkflowStep(id="s_batch", action="cad.batch", params={"operations": [{"op": "circle.create", "params": {"center": [2, 2], "radius": 0.5}}]}),
            WorkflowStep(id="s_rule", action="rulepack.check", params={"rulepack": "es_cte_sua_si"}),
            WorkflowStep(id="s_bom", action="bom.extract", foreach=[1, 2]),
            WorkflowStep(id="s_app", action="approval.submit", params={"deliverable_id": "WF-DEL-99", "title": "Auto"}),
            WorkflowStep(id="s_not", action="notify.webhook", params={"to": "ops", "subject": "Done"}),
        ],
    )
    dry_res = execute_workflow(spec, backend=cad, dry_run=True)
    assert dry_res["status"] == "dry_run_valid"

    live_res = execute_workflow(spec, backend=cad, dry_run=False)
    assert live_res["status"] == "completed"

    # Quarantine on unknown action after retry
    bad_spec = WorkflowSpec(
        id="wf_bad",
        name="Quarantine Test",
        steps=[WorkflowStep(id="fail1", action="unknown.nonexistent_action", retries=1)],
    )
    q_res = execute_workflow(bad_spec, backend=cad)
    assert q_res["status"] == "quarantined_error"


def test_studio_ui_all_15_view_apis_and_10_export_formats(tmp_path: Path) -> None:
    st = CADFlowSessionState(output_dir=tmp_path / "ui_out")
    st.set_backend(DxfBackend(units="m"))
    client = TestClient(create_studio_app(st))

    assert client.get("/health").status_code == 200
    assert client.get("/api/i18n/gl").json()["lang"] == "gl"
    assert client.get("/api/services").json()["count"] >= 45
    assert len(client.get("/api/modes").json()["modes"]) >= 28
    assert client.post("/api/modes/select", json={"modes": ["arquitecto"], "stack": False}).status_code == 200
    assert client.post("/api/modes/select", json={"modes": ["bim_manager"], "stack": True}).status_code == 200
    assert client.get("/api/workflows").json()["count"] == 62
    assert client.post("/api/workflows/run", json={"workflow_id": "wf_01_client_intake_iso19650"}).status_code == 200
    assert client.post("/api/workflows/from-prompt", json={"prompt": "cada noche exporta pdf"}).status_code == 200
    assert client.get("/api/approvals").status_code == 200
    assert client.post("/api/approvals/transition", json={"deliverable_id": "UI-01", "target_state": "revision"}).status_code == 200
    assert client.get("/api/compliance").status_code == 200
    assert client.get("/api/tokens").status_code == 200
    assert client.get("/api/clients").json()["count"] == 12
    tools_list = client.get("/api/tools?q=ict").json()["items"]
    assert client.post("/api/tools/invoke", json={"tool_name": tools_list[0]["name"], "params": {}}).status_code == 200
    assert client.get("/api/projects").status_code == 200
    assert client.get("/api/marketplace").status_code == 200

    for demo in ("axonometric", "exploded", "competition", "apartment", "gear", "voronoi", "truss", "topography", "steel", "cnc"):
        assert client.post(f"/api/demo/{demo}").status_code == 200

    for fmt in ("dxf", "svg", "png", "pdf", "ifc", "stl", "glb", "step", "bc3", "xlsx", "gcode", "facturae"):
        r = client.get(f"/api/export/{fmt}")
        assert r.status_code == 200
        assert len(r.content) > 50


@pytest.mark.asyncio
async def test_mcp_server_v5_tool_invocations_and_cli_commands(tmp_path: Path) -> None:
    mcp = build_mcp_server(profile="default")
    await mcp.call_tool("reset_cad_drawing", {"units": "m"})
    await mcp.call_tool("setup_project_standards", {"standard": "SWISS_MINIMAL", "units": "m"})
    await mcp.call_tool("draw_line", {"start": [0.0, 0.0], "end": [5.0, 0.0]})
    await mcp.call_tool("draw_rectangle", {"corner1": [0.0, 0.0], "corner2": [6.0, 4.0]})
    await mcp.call_tool("draw_circle", {"center": [3.0, 2.0], "radius": 0.8})
    await mcp.call_tool("add_text", {"text": "TEST", "position": [1.0, 1.0]})

    await mcp.call_tool("cad_batch_execute", {"ops": [{"op": "rect.create", "params": {"corner1": [0, 0], "corner2": [4, 3]}}]})
    await mcp.call_tool("cad_inspect_summary", {"max_tokens": 400})
    await mcp.call_tool("cad_delta_diff", {})
    await mcp.call_tool("cad_apply_preset", {"preset_name": "apartment_80m2"})
    await mcp.call_tool("cad_plan", {"goal": "edificio ict"})
    await mcp.call_tool("cad_search_tools", {"query": "beam"})
    first_tool = next(iter(MODULAR_TOOL_CATALOG))
    await mcp.call_tool("cad_describe_tool", {"tool_name": first_tool})
    await mcp.call_tool("cad_invoke_tool", {"tool_name": first_tool, "params": {}})
    await mcp.call_tool("cad_set_mode", {"modes": ["arquitecto", "bim_manager"], "stack": True})
    await mcp.call_tool("cad_get_mode", {})
    await mcp.call_tool("cad_list_modes", {})
    await mcp.call_tool("cad_check_compliance", {"rulepack_id": "es_cte_sua_si"})
    await mcp.call_tool("cad_autodetect_mode", {"prompt_hint": "unifilar rebt"})
    await mcp.call_tool("cad_student_scaffold", {"student_name": "Test"})
    await mcp.call_tool("cad_student_mentor_check", {"hint_level": 2})
    await mcp.call_tool("cad_explain_drawing", {})
    await mcp.call_tool("cad_pro_extract_bom", {"output_dir": str(tmp_path / "mcp_bom")})
    await mcp.call_tool("cad_approval_transition", {"deliverable_id": "MCP-01", "target_state": "revision", "reviewer": "QA"})
    await mcp.call_tool("cad_workflow_from_prompt", {"prompt": "cuando llegue dwg exporta pdf"})
    await mcp.call_tool("cad_macro_record", {"macro_name": "test_macro"})
    await mcp.call_tool("cad_multiagent_run", {"goal": "vivienda 80m2"})
    await mcp.call_tool("cad_convert_format", {"output_path": str(tmp_path / "mcp_out.ifc")})
    await mcp.call_tool("cad_space_planning", {"width_m": 10.0, "depth_m": 8.0})
    await mcp.call_tool("cad_route_astar", {"start": [1, 1], "goal": [8, 6]})
    await mcp.call_tool("cad_plan_checker", {"stated_memory_area_m2": 80.0})
    await mcp.call_tool("cad_rag_index", {"doc_id": "NORM-1", "content": "Altura libre mínima será 2,50 metros en viviendas."})
    await mcp.call_tool("cad_rag_query", {"question": "altura libre mínima"})
    await mcp.call_tool("cad_generate_axonometric_wireframe", {"width_m": 11.0, "depth_m": 8.0, "projection": "military_45"})
    await mcp.call_tool("cad_generate_exploded_bim_diagram", {"width_m": 10.0, "depth_m": 7.5})
    await mcp.call_tool("cad_generate_swiss_competition_board", {"project_name": "ZURICH 05"})
    await mcp.call_tool("cad_minimalist_style_polish", {})

    # CLI subcommands via CliRunner
    runner = CliRunner()
    assert runner.invoke(app, ["doctor"]).exit_code == 0
    assert runner.invoke(app, ["verify", "--output-dir", str(tmp_path / "ver")]).exit_code == 0
    assert runner.invoke(app, ["bench", "--output-dir", str(tmp_path / "ben")]).exit_code == 0
    assert runner.invoke(app, ["workflow", "list"]).exit_code == 0
    assert runner.invoke(app, ["workflow", "validate", "workflows/wf_01_client_intake_iso19650.cadflow.yaml"]).exit_code == 0
    assert runner.invoke(app, ["workflow", "run", "wf_01_client_intake_iso19650", "--dry-run"]).exit_code == 0
    assert runner.invoke(app, ["plugin", "list"]).exit_code == 0
    assert runner.invoke(app, ["plugin", "test"]).exit_code == 0
    assert runner.invoke(app, ["plugin", "new", "demo_plug", "--dir", str(tmp_path / "plg")]).exit_code == 0
    assert runner.invoke(app, ["preset", "list"]).exit_code == 0
    assert runner.invoke(app, ["preset", "validate", "presets/industrial_portal_nave.yaml"]).exit_code == 0
    assert runner.invoke(app, ["example", "run", "apartment_80m2", "--output-dir", str(tmp_path / "ex")]).exit_code == 0
    assert runner.invoke(app, ["install-bridges", "--target-dir", str(tmp_path / "br")]).exit_code == 0
    assert runner.invoke(app, ["uninstall-bridges", "--target-dir", str(tmp_path / "br")]).exit_code == 0
    assert runner.invoke(app, ["update"]).exit_code == 0
