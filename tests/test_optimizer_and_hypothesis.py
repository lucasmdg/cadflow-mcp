"""Comprehensive tests for CADFlow Token Optimizer, CadOp DSL, BaseCADBackend, Registry & Hypothesis properties."""

from __future__ import annotations

from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from cadflow_mcp.backends.base import CadOp, create_backend, validate_autolisp_syntax
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.registry import ECOSYSTEM_CATALOG, GLOBAL_REGISTRY, CapabilityMatrix
from cadflow_mcp.exporters.formats import transform_crs_coords
from cadflow_mcp.models import build_standard_layers
from cadflow_mcp.optimizer.benchmarks import run_reproducible_benchmark
from cadflow_mcp.optimizer.engine import (
    PROFILE_TOKEN_BUDGETS,
    SemanticResultCache,
    TokenUsageTracker,
    cad_apply_preset,
    cad_batch_execute,
    cad_delta_diff,
    cad_inspect_summary,
    cad_plan,
    estimate_tokens,
)
from cadflow_mcp.server import build_mcp_server


def test_base_backend_contract_all_cadops_snapshot_restore_export_import_inspect(tmp_path: Path) -> None:
    assert validate_autolisp_syntax(';| block comment |; (command "_LINE" "0,0" "1,1" "")')[0] is True
    assert validate_autolisp_syntax(';| unclosed block')[0] is False
    assert validate_autolisp_syntax('"unclosed string')[0] is False
    assert validate_autolisp_syntax(')')[0] is False
    assert validate_autolisp_syntax(';; comment only')[0] is False

    b = create_backend("dxf")
    assert b.connect()["connected"] is True
    assert b.health()["status"] == "healthy"
    assert "draw2d" in b.capabilities()

    h0 = b.compute_state_hash()
    snap = b.snapshot("init")
    assert snap["state_hash"] == h0

    # Exercise EVERY CadOp verb in BaseCADBackend.execute()
    r_rect = b.execute(CadOp(id="s2", op="rect.create", layer="A-WALL", params={"corner1": [0.0, 0.0], "corner2": [8.0, 6.0]}))
    rect_id = r_rect["entity_id"]
    b.export_ezdxf_doc().blocks.new("TEST_BLK").add_circle((0.0, 0.0), 0.25)

    ops = [
        CadOp(op="layer.ensure", params={"name": "A-WALL", "color_index": 7}),
        CadOp(op="line.create", layer="A-WALL", params={"start": [0.0, 3.0], "end": [8.0, 3.0]}),
        CadOp(op="polyline.create", layer="A-WALL", params={"points": [[0, 0], [8, 0], [8, 6]], "closed": False}),
        CadOp(op="wall.create", params={"path": [[0.0, 0.0], [6.0, 0.0]], "thickness": 0.25}),
        CadOp(op="circle.create", layer="A-FURN", params={"center": [4.0, 3.0], "radius": 0.9}),
        CadOp(op="arc.create", layer="A-DOOR", params={"center": [2.0, 0.0], "radius": 0.85, "start_angle": 0.0, "end_angle": 90.0}),
        CadOp(op="hatch.create", params={"boundary_points": [[0, 0], [2, 0], [2, 2], [0, 2]]}),
        CadOp(op="text.create", layer="T-NOTE", params={"text": "SALA", "position": [4.0, 4.5]}),
        CadOp(op="dim.linear", layer="A-DIMS", params={"p1": [0.0, 0.0], "p2": [8.0, 0.0], "base_offset": -0.6}),
        CadOp(op="dim.aligned", layer="A-DIMS", params={"p1": [0.0, 0.0], "p2": [8.0, 6.0], "distance": 0.5}),
        CadOp(op="offset", params={"entity_id": rect_id, "distance": 0.25}),
        CadOp(op="block.insert", params={"block_name": "TEST_BLK", "position": [2.0, 2.0]}),
        CadOp(op="solid.extrude", layer="A-WALL", params={"profile_points": [[0, 0], [2, 0], [2, 2], [0, 2]], "height": 2.8}),
        CadOp(op="door.create", params={"hinge": [1.0, 0.0], "width": 0.9}),
        CadOp(op="window.create", params={"p1": [3.0, 0.0], "p2": [4.5, 0.0]}),
        CadOp(op="floorplan.generate", params={"width": 10.0, "depth": 7.5}),
        CadOp(op="stair.create", params={"type": "straight", "floor_height": 3.0, "width": 1.1}),
        CadOp(op="grid.create", params={"x_axes": [0.0, 5.0], "y_axes": [0.0, 4.0]}),
        CadOp(op="titleblock.create", params={"project": "DEMO", "paper_size": "A3"}),
        CadOp(op="truss.create", params={"type": "pratt", "span": 12.0, "height": 2.0, "panels": 6}),
        CadOp(op="gear.create", params={"module": 3.0, "teeth": 18, "bore_diameter": 16.0}),
        CadOp(op="mep.route", params={"waypoints": [[0.0, 0.0], [5.0, 0.0], [5.0, 4.0]], "system": "hvac"}),
        CadOp(op="topo.contour", params={"width": 20.0, "depth": 16.0, "interval": 1.0}),
        CadOp(op="sunpath.create", params={"latitude_deg": 40.4, "radius": 5.0}),
        CadOp(op="parking.create", params={"stalls_per_row": 4, "rows": 1}),
        CadOp(op="steel.section", params={"profile": "IPE_300"}),
        CadOp(op="footing.create", params={"width_m": 1.8, "depth_m": 1.8}),
        CadOp(op="cnc.plate", params={"width_mm": 180.0, "height_mm": 110.0}),
        CadOp(op="improv.design", params={"pattern": "voronoi_facade", "width": 10.0, "height": 6.0, "density": 14}),
    ]
    for op in ops:
        res = b.execute(op)
        assert res["ok"] is True

    insp = b.inspect({"layer": "A-WALL", "limit": 10, "offset": 0})
    assert insp["total_matching"] >= 3
    insp_bbox = b.inspect({"bbox": [-5.0, -5.0, 25.0, 25.0], "entity_type": "LINE"})
    assert insp_bbox["total_matching"] >= 1

    # Export & import roundtrip across all BaseCADBackend.export() formats
    for fmt in ("dxf", "png", "svg", "pdf", "ifc", "stl", "step", "usda", "geojson", "gcode"):
        out_p = tmp_path / f"export_test.{fmt}"
        exp_res = b.export(fmt, {"path": str(out_p), "dpi": 90})
        assert out_p.exists()
        assert isinstance(exp_res, dict)

    b2 = DxfBackend()
    assert b2.import_(tmp_path / "export_test.dxf")
    assert b2.import_(tmp_path / "export_test.geojson")["features_imported"] >= 1
    assert "polylines_vectorized" in b2.import_(tmp_path / "export_test.png")
    with pytest.raises(ValueError):
        b2.import_(tmp_path / "export_test.step")

    # Restore snapshot rolls back cleanly
    with pytest.raises(KeyError):
        b.restore("missing_snap")
    restored = b.restore(snap["snapshot_id"])
    assert restored["restored"] == snap["snapshot_id"]
    assert b.compute_state_hash() == h0
    assert b.disconnect()["connected"] is False


def test_batch_execute_variables_foreach_when_dryrun_and_atomic_rollback() -> None:
    b = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        b.ensure_layer(s)

    dry = cad_batch_execute(
        b,
        [
            {"op": "rect.create", "params": {"corner1": [0, 0], "corner2": [5, 4]}},
            {"op": "circle.create", "foreach": {"var": "cx", "items": [1.0, 2.0, 3.0]}, "params": {"center": ["$cx", 2.0], "radius": 0.3}},
        ],
        dry_run=True,
    )
    assert dry["dry_run"] is True
    assert dry["estimated_primitive_ops"] == 4
    assert b.get_drawing_stats()["entity_count"] == 0

    batch_ops = [
        {"id": "room", "op": "rect.create", "layer": "A-WALL", "params": {"corner1": [0.0, 0.0], "corner2": [10.0, 6.0]}},
        {"id": "skip_me", "op": "circle.create", "when": "false", "params": {"center": [0, 0], "radius": 1.0}},
        {"id": "run_if_room", "op": "text.create", "when": "$room.ok", "params": {"text": "REF:$room.entity_id", "position": [5.0, 3.0]}},
        {
            "id": "cols",
            "op": "circle.create",
            "layer": "S-COLS",
            "foreach": {"var": "px", "items": [1.5, 5.0, 8.5]},
            "params": {"center": ["$px", 3.0], "radius": 0.25},
        },
    ]
    tk = TokenUsageTracker(session_budget=200)
    res = cad_batch_execute(b, batch_ops, tracker=tk)
    assert res["ok"] is True
    assert res["ops"] == 5
    assert tk.metrics()["savings_pct"] > 50.0

    # continue_on_error=True branch
    res_cont = cad_batch_execute(
        b,
        [{"op": "nonexistent.invalid_verb", "params": {}}, {"op": "line.create", "params": {"start": [0, 0], "end": [1, 1]}}],
        continue_on_error=True,
    )
    assert res_cont["ok"] is True

    # Atomic rollback: if step 2 fails when continue_on_error=False, step 1 MUST be rolled back completely!
    hash_before_fail = b.compute_state_hash()
    count_before_fail = b.get_drawing_stats()["entity_count"]
    with pytest.raises(RuntimeError, match="Atomic batch rolled back"):
        cad_batch_execute(
            b,
            [
                {"op": "line.create", "params": {"start": [0, 0], "end": [20, 20]}},
                {"op": "nonexistent.invalid_verb", "params": {}},
            ],
        )
    assert b.compute_state_hash() == hash_before_fail
    assert b.get_drawing_stats()["entity_count"] == count_before_fail

    with pytest.raises(ValueError):
        cad_batch_execute(b, [])
    with pytest.raises(ValueError):
        cad_batch_execute(b, [{"op": "line.create", "params": {"start": [0, 0], "end": [1, 1]}}] * 501)


def test_inspect_summary_budget_delta_diff_cache_presets_plan_and_benchmark(tmp_path: Path) -> None:
    b = DxfBackend(units="m")
    cache = SemanticResultCache()
    assert estimate_tokens("") == 0

    base_diff = cad_delta_diff(b, since_hash="unknown_old_hash")
    assert base_diff["warnings"]
    h_init = base_diff["hash"]

    for name in ("apartment_80m2", "telecom_ict_building", "electrical_unifilar_12c", "rack_19inch_42u"):
        r = cad_apply_preset(b, name, overrides={"project": "TEST"})
        assert r["ok"] is True

    with pytest.raises(ValueError):
        cad_apply_preset(b, "unknown_preset_xyz")

    summary = cad_inspect_summary(b, max_tokens=110, cache=cache)
    assert summary["tokens"] <= 150
    summary_cached = cad_inspect_summary(b, max_tokens=110, cache=cache)
    assert summary_cached == summary
    assert cache.hits == 1

    diff = cad_delta_diff(b, since_hash=h_init)
    assert diff["created_count"] > 10
    # Mutate & delete an entity to verify modified/deleted delta branches
    all_ents = list(b.msp)
    if all_ents:
        all_ents[0].dxf.layer = "T-NOTE"
        if len(all_ents) > 1:
            b.msp.delete_entity(all_ents[1])
    diff2 = cad_delta_diff(b, since_hash=diff["hash"])
    assert len(diff2["modified"]) >= 1 or len(diff2["deleted"]) >= 1

    for kw in ("ict fibra", "unifilar rebt", "topografia parcela", "cercha nave", "vivienda"):
        pl = cad_plan(kw)
        assert pl["step_count"] >= 2

    bench = run_reproducible_benchmark(output_dir=tmp_path, render_chart_path=tmp_path / "bench.png")
    assert bench["overall_token_savings_pct"] >= 80.0
    assert (tmp_path / "bench.png").exists()


@pytest.mark.asyncio
async def test_lazy_profile_catalog_token_budget_and_registry() -> None:
    lazy_mcp = build_mcp_server(profile="lazy")
    tools = await lazy_mcp.list_tools()
    serialized = [{"name": t.name, "desc": t.description} for t in tools]
    assert len(tools) == 11
    assert estimate_tokens(serialized) <= PROFILE_TOKEN_BUDGETS["lazy"]

    assert len(ECOSYSTEM_CATALOG) >= 45
    mat = CapabilityMatrix()
    draw_providers = mat.providers_for("draw2d")
    assert draw_providers[0].verification_tier == "verified"
    detected = GLOBAL_REGISTRY.detect_all()
    assert len(detected) == len(ECOSYSTEM_CATALOG)
    fallback = GLOBAL_REGISTRY.resolve_backend("draw2d", preferred="nonexistent_cad")
    assert fallback is not None


@settings(max_examples=25)
@given(
    dx=st.floats(min_value=-500.0, max_value=500.0, allow_nan=False, allow_infinity=False),
    dy=st.floats(min_value=-500.0, max_value=500.0, allow_nan=False, allow_infinity=False),
    w=st.floats(min_value=0.5, max_value=120.0, allow_nan=False, allow_infinity=False),
    h=st.floats(min_value=0.5, max_value=120.0, allow_nan=False, allow_infinity=False),
)
def test_hypothesis_rectangle_area_translation_invariance(dx: float, dy: float, w: float, h: float) -> None:
    b = DxfBackend(units="m")
    b.draw_rectangle((dx, dy), (dx + w, dy + h), layer="A-WALL")
    area = b.get_drawing_stats()["closed_polylines_area"]
    assert abs(area - (w * h)) <= max(1e-2, (w * h) * 1e-3)


@settings(max_examples=15)
@given(
    x_off=st.floats(min_value=-2000.0, max_value=2000.0, allow_nan=False, allow_infinity=False),
    y_off=st.floats(min_value=-2000.0, max_value=2000.0, allow_nan=False, allow_infinity=False),
)
def test_hypothesis_crs_utm_wgs84_roundtrip(x_off: float, y_off: float) -> None:
    orig = [(440320.0 + x_off, 4474210.0 + y_off)]
    lonlat = transform_crs_coords(orig, "EPSG:25830", "EPSG:4326")
    back = transform_crs_coords(lonlat, "EPSG:4326", "EPSG:25830")
    assert abs(back[0][0] - orig[0][0]) < 0.05
    assert abs(back[0][1] - orig[0][1]) < 0.05
