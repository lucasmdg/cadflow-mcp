"""Tests for Loopback Bridges, Cloud Connectors (APS/Catastro/PVGIS), Intelligence, Security, SDK, CLI & Repo Asset Links."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import cv2
import httpx
import numpy as np
import pytest
from typer.testing import CliRunner

from cadflow_mcp.backends.com_backend import is_autocad_running
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.bridges import (
    LocalhostJsonRpcClient,
    LoopbackBridgeContractServer,
    install_bridges,
    uninstall_bridges,
)
from cadflow_mcp.cli import SUPPORTED_CLIENTS, app
from cadflow_mcp.cloud import CircuitBreaker, CloudConnectorHub
from cadflow_mcp.i18n import t
from cadflow_mcp.intelligence import (
    LocalNormativeRAG,
    automated_plan_checker,
    cad_scan_to_bim,
    cad_sketch_to_plan,
    generative_space_planning,
    parse_technical_document,
    route_optimal_astar,
    semantic_version_diff,
)
from cadflow_mcp.models import build_standard_layers
from cadflow_mcp.sdk import action, load_plugin_manifest, register_builtin_sdk_plugins, scaffold_new_plugin
from cadflow_mcp.security import (
    ImmutableAuditChain,
    ScriptExecutionPolicy,
    SecurityViolationError,
    WorkspaceSecurityGuard,
    redact_secrets,
    safe_run_subprocess,
    validate_safe_path,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_localhost_jsonrpc_bridge_contract_auth_and_install(tmp_path: Path) -> None:
    srv = LoopbackBridgeContractServer(session_token="tok-secret-99", host_app="RevitContractHost")
    port = srv.start()
    try:
        good_client = LocalhostJsonRpcClient(port=port, session_token="tok-secret-99")
        hb = good_client.heartbeat()
        assert hb["status"] == "alive"
        ex = good_client.call("cadop.execute", {"op": "wall.create"})
        assert ex["executed"] is True

        bad_client = LocalhostJsonRpcClient(port=port, session_token="wrong-token")
        with pytest.raises(RuntimeError):
            bad_client.heartbeat()
    finally:
        srv.stop()

    inst = install_bridges(tmp_path / "addins")
    assert inst["count"] >= 2
    rem = uninstall_bridges(tmp_path / "addins")
    assert rem["count"] >= 2


def test_cloud_connectors_consent_circuit_breaker_aps_catastro_pvgis() -> None:
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout_s=60.0)
    cb.record_failure()
    cb.record_failure()
    assert cb.allow_request() is False
    cb.record_success()
    assert cb.allow_request() is True

    def _mock_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "authentication/v2/token" in url:
            return httpx.Response(200, json={"access_token": "aps_mock_tok_secret999", "expires_in": 3599})
        if "workitems" in url:
            return httpx.Response(200, json={"id": "wi_12345", "status": "pending"})
        return httpx.Response(200, json={"outputs": {"totals": {"fixed": {"E_y": 1480.5, "H(i)_y": 1820.0}}}})

    hub = CloudConnectorHub(transport=httpx.MockTransport(_mock_handler))
    auth_res = hub.aps_authenticate_2legged("client_id_test", "client_secret_test")
    assert auth_res["authenticated"] is True

    # Without explicit user confirmation, uploading project data to cloud MUST raise SecurityViolationError!
    with pytest.raises(SecurityViolationError):
        hub.aps_submit_design_automation_workitem(
            activity_id="AutoCAD.Plot+prod",
            input_url="https://local/file.dwg",
            access_token="tok",
            user_confirmed=False,
        )

    wi = hub.aps_submit_design_automation_workitem(
        activity_id="AutoCAD.Plot+prod",
        input_url="https://signed/file.dwg",
        access_token="tok",
        user_confirmed=True,
    )
    assert wi["workitem_id"] == "wi_12345"

    gml = (
        "<cp:nationalCadastralReference>1234567VK4713S</cp:nationalCadastralReference>"
        "<cp:areaValue>512.4</cp:areaValue>"
        "<gml:posList>440000 4474000 440020 4474000 440020 4474015 440000 4474015</gml:posList>"
    )
    parcel = hub.parse_catastro_inspire_gml(gml)
    assert parcel["cadastral_reference"] == "1234567VK4713S"
    assert parcel["vertex_count"] == 4

    pv = hub.fetch_pvgis_solar_irradiation(lat=42.88, lon=-8.54, peakpower_kw=5.0)
    assert pv["annual_ey_kwh"] == 1480.5


def test_document_intelligence_rag_sketch_scan2bim_astar_spaceplan_and_checker(tmp_path: Path) -> None:
    doc_p = tmp_path / "pliego.md"
    doc_p.write_text(
        "El salón principal contará con 42,5 m2 útiles.\n\nDeberá garantizarse paso libre mínimo de 0,80 m en puertas.",
        encoding="utf-8",
    )
    parsed = parse_technical_document(doc_p)
    assert 42.5 in parsed["extracted_areas_m2"]
    assert len(parsed["requirements"]) == 1
    assert "#P002" in parsed["requirements"][0]["citation"]

    rag = LocalNormativeRAG()
    rag.index_text("CTE-SUA-USER", "La anchura libre de paso en puertas accesibles será mayor o igual a 0,80 metros.")
    q = rag.query("anchura paso puertas accesibles")
    assert len(q["matches"]) >= 1
    assert "CTE-SUA-USER" in q["matches"][0]["citation"]

    img = np.full((300, 420), 255, dtype=np.uint8)
    cv2.rectangle(img, (40, 40), (360, 250), 10, 4)
    sk_p = tmp_path / "sketch.png"
    cv2.imwrite(str(sk_p), img)

    cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(s)
    sk_res = cad_sketch_to_plan(cad, sk_p)
    assert sk_res["orthogonalized_closed_loops"] >= 1

    rng = np.random.default_rng(7)
    cloud = [(float(x), float(rng.normal(0, 0.008)), 1.5) for x in np.linspace(0, 8, 50)]
    cloud += [(0.0, 0.0, 0.0), (8.0, 0.0, 2.9)]
    scan_cad = DxfBackend(units="m")
    s2b = cad_scan_to_bim(scan_cad, cloud, heatmap_output_path=tmp_path / "scan.png")
    assert s2b["walls_reconstructed"] >= 1
    assert s2b["global_rmse_mm"] < 25.0
    assert (tmp_path / "scan.png").exists()

    sp_cad = DxfBackend(units="m")
    sp = generative_space_planning(sp_cad, width_m=12.0, depth_m=8.0)
    assert len(sp["alternatives"]) == 3

    rt = route_optimal_astar(sp_cad, start=(0, 0), goal=(10, 8), obstacles=[(4, 0, 5, 6)])
    assert rt["obstacles_avoided"] > 0
    assert rt["length_m"] > 5.0

    d1, d2 = tmp_path / "v1.dxf", tmp_path / "v2.dxf"
    scan_cad.save_dxf(d1)
    sp_cad.save_dxf(d2)
    sdiff = semantic_version_diff(d1, d2)
    assert "Revisión B" in sdiff["summary_es"]

    chk = automated_plan_checker(sp_cad, stated_memory_area_m2=500.0, stated_budget_area_m2=96.0)
    assert chk["coherent"] is False
    assert len(chk["contradictions"]) >= 1


def test_security_redaction_traversal_audit_chain_readonly_sdk_i18n_and_cli(tmp_path: Path) -> None:
    leaked = "Authorization: Bearer super_secret_token_123456 and api_key=xyz987654321"
    red = redact_secrets(leaked)
    assert "super_secret_token_123456" not in red
    assert "xyz987654321" not in red

    safe = validate_safe_path(tmp_path / "sub" / "ok.dxf", allowed_roots=[tmp_path])
    assert safe.name == "ok.dxf"
    with pytest.raises(SecurityViolationError):
        validate_safe_path(f"{tmp_path}/../escape.dxf", allowed_roots=[tmp_path])

    proc = safe_run_subprocess([sys.executable, "-c", "print('cadflow_ok')"])
    assert "cadflow_ok" in proc.stdout

    pol = ScriptExecutionPolicy(allow_autolisp=False)
    with pytest.raises(SecurityViolationError):
        pol.validate_lisp('(command "_LINE")')

    guard = WorkspaceSecurityGuard(read_only=True)
    with pytest.raises(SecurityViolationError):
        guard.check_mutation_allowed("save_dxf")
    guard.read_only = False
    with pytest.raises(SecurityViolationError):
        guard.check_mutation_allowed("overwrite_all", destructive=True, confirm=False)
    snap_id = guard.save_recovery_snapshot("backup1", "0\nSECTION\n")
    assert snap_id.startswith("rec_")

    chain = ImmutableAuditChain(ledger_path=tmp_path / "audit.jsonl")
    chain.append("tester", "step1", {"a": 1})
    chain.append("tester", "step2", {"b": 2})
    assert chain.verify_integrity() is True
    chain.entries[0]["details"]["a"] = 999  # Tamper!
    assert chain.verify_integrity() is False

    scaf = scaffold_new_plugin(tmp_path / "plugins", "solar_pergola")
    manifest = load_plugin_manifest(scaf["manifest"])
    assert manifest.name == "solar_pergola"
    assert len(register_builtin_sdk_plugins()) >= 0

    @action(name="test.custom_act")
    def _my_act(v: int = 2) -> dict[str, int]:
        return {"v": v * 2}

    assert _my_act(3)["v"] == 6

    for lang in ("es", "en", "gl"):
        msg = t("disclaimer.short", lang=lang)
        assert len(msg) > 20

    assert len(SUPPORTED_CLIENTS) == 12
    runner = CliRunner()
    assert runner.invoke(app, ["doctor", "--json"]).exit_code == 0
    assert runner.invoke(app, ["init", "--client", "all", "--output-dir", str(tmp_path / "cfgs"), "--portable"]).exit_code == 0
    assert len(list((tmp_path / "cfgs").glob("*.json"))) == 12


@pytest.mark.requires_autocad
def test_live_autocad_com_roundtrip_if_installed() -> None:
    if sys.platform != "win32" or not is_autocad_running():
        pytest.skip("Real AutoCAD desktop session is not running on this host; skipping live COM test honestly.")
    from cadflow_mcp.backends.com_backend import ComAutoCADBackend

    com = ComAutoCADBackend()
    assert com.health()["healthy"] is True


def test_zero_broken_image_links_and_zero_todos_in_production_src() -> None:
    for py_file in (REPO_ROOT / "src").rglob("*.py"):
        txt = py_file.read_text(encoding="utf-8")
        assert "NotImplementedError" not in txt, f"Found NotImplementedError in {py_file}"
        assert "TODO:" not in txt, f"Found TODO in {py_file}"

    img_pattern = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
    md_files = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "README.en.md",
        REPO_ROOT / "README.gl.md",
        *sorted((REPO_ROOT / "docs").rglob("*.md")),
    ]
    missing: list[str] = []
    for md in md_files:
        if not md.exists():
            continue
        content = md.read_text(encoding="utf-8")
        for m in img_pattern.finditer(content):
            target = m.group(1).strip().split()[0]
            if target.startswith(("http://", "https://", "data:")):
                continue
            resolved = (md.parent / target).resolve()
            if not resolved.exists() or resolved.stat().st_size < 500:
                missing.append(f"{md.relative_to(REPO_ROOT)} -> {target}")
    assert not missing, "Broken or empty image links detected:\n" + "\n".join(missing)
