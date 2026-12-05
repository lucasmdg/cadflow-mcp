"""Tests for MCP Server Tools/Resources/Prompts, Bearer Auth, CADFlow Studio UI, WebSockets, and CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cadflow_mcp.cli import build_client_config_payload
from cadflow_mcp.server import build_http_mcp_app, build_mcp_server
from cadflow_mcp.state import CADFlowSessionState
from cadflow_mcp.ui.app import create_studio_app


@pytest.mark.asyncio
async def test_mcp_server_tools_resources_and_prompts() -> None:
    mcp = build_mcp_server()

    tools = await mcp.list_tools()
    tool_names = {t.name for t in tools}
    expected_subset = {
        "setup_project_standards",
        "generate_floorplan_module",
        "generate_staircase",
        "generate_spur_gear",
        "generate_truss",
        "improvise_parametric_design",
        "calculate_areas_and_schedule",
        "generate_bom_and_cost_estimate",
        "calc_electrical_circuit",
        "calc_structural_beam",
        "generate_cad_exercise",
        "grade_cad_exercise",
        "video_to_cad_sketch",
        "capture_visual_feedback",
        "timelapse_export",
        "plugin_helical_stair_sculpture",
    }
    assert expected_subset.issubset(tool_names)
    assert len(tool_names) >= 38

    resources = await mcp.list_resources()
    uris = {str(r.uri) for r in resources}
    assert "cadflow://state/summary" in uris
    assert "cadflow://standards/layers" in uris
    assert "cadflow://lisp/snippets" in uris
    assert "cadflow://calculations/latest" in uris

    prompts = await mcp.list_prompts()
    prompt_names = {p.name for p in prompts}
    assert "design_minimalist_apartment" in prompt_names
    assert "structural_audit" in prompt_names
    assert "create_engineering_exam" in prompt_names
    assert "improvise_parametric_pavilion" in prompt_names


def test_http_mcp_bearer_auth_middleware() -> None:
    mcp = build_mcp_server()
    app = build_http_mcp_app(mcp, transport="sse", api_key="secret-cad-key")
    client = TestClient(app)

    res_unauth = client.get("/sse")
    assert res_unauth.status_code == 401


def test_studio_ui_endpoints_and_websocket(session_state: CADFlowSessionState) -> None:
    app = create_studio_app(session_state)
    client = TestClient(app)

    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "CADFLOW STUDIO" in r_home.text

    r_preset = client.post("/api/demo/apartment")
    assert r_preset.status_code == 200

    r_state = client.get("/api/state")
    assert r_state.status_code == 200
    payload = r_state.json()
    assert payload["stats"]["entity_count"] > 20
    assert payload["kpis"]["total_area_m2"] > 40.0

    r_svg = client.get("/api/preview.svg?theme=dark_blueprint")
    assert r_svg.status_code == 200
    assert "<svg" in r_svg.text

    r_dxf = client.get("/api/export/dxf")
    assert r_dxf.status_code == 200

    with client.websocket_connect("/ws") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "initial_state"


@pytest.mark.parametrize("client_name", ["antigravity", "claude", "codex", "cursor", "ollama"])
def test_cli_client_configs_valid_json(client_name: str, tmp_path: Path) -> None:
    fname, cfg = build_client_config_payload(client_name, repo_dir=tmp_path)
    assert fname.endswith(".json")
    dumped = json.dumps(cfg)
    assert json.loads(dumped) == cfg
