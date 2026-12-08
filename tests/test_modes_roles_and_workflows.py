"""Tests for 28 Profession Modes, Student/Professor/Pro Roles, 62 YAML Workflows, SQLite Queue & Multi-Agent QA."""

from __future__ import annotations

from pathlib import Path

import pytest

from cadflow_mcp.automation.engine import (
    WorkflowSpec,
    WorkflowSQLiteQueue,
    WorkflowStep,
    cad_macro_record,
    cad_workflow_from_prompt,
    execute_workflow,
    export_workflow_json_schema,
    run_multiagent_studio_pipeline,
    validate_workflow_file,
)
from cadflow_mcp.automation.library import build_builtin_workflow_specs, materialize_workflows_to_disk
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.generators.architecture import generate_floorplan_module
from cadflow_mcp.generators.engineering import generate_truss
from cadflow_mcp.models import build_standard_layers
from cadflow_mcp.modes import (
    MODES_BY_ID,
    ActiveModeSession,
    autodetect_mode_from_context,
    compute_mode_catalog_tokens,
)
from cadflow_mcp.roles import (
    DeliverableApprovalRegistry,
    cad_explain_drawing,
    cad_pro_dwg_diff,
    cad_pro_extract_bom,
    cad_professor_batch_grade,
    cad_professor_similarity_check,
    cad_student_mentor_check,
    cad_student_scaffold,
)


def test_all_28_modes_stacking_custom_yaml_and_token_budgets() -> None:
    assert len(MODES_BY_ID) == 28
    for m in MODES_BY_ID.values():
        toks = compute_mode_catalog_tokens(m)
        assert toks <= m.max_catalog_tokens
        assert len(m.prompts) >= 5

    sess = ActiveModeSession()
    all_m = sess.all_modes()
    # Includes 28 builtin + custom modes/mi_estudio.yaml
    assert len(all_m) >= 29
    assert "jefe_estudio" in all_m

    prof = sess.set_modes(["arquitecto", "ingeniero_telecom_ict"])
    assert prof["active_modes"] == ["arquitecto", "ingeniero_telecom_ict"]
    assert prof["catalog_tokens"] <= prof["budget_tokens"]

    with pytest.raises(KeyError):
        sess.set_modes(["nonexistent_mode_99"])

    det = autodetect_mode_from_context("diseñar esquema RITI y canalización FTTH GPON")
    assert "ingeniero_telecom_ict" in det["suggested_modes"]


def test_student_mentor_professor_grading_invariant_similarity_and_pro_approvals(tmp_path: Path) -> None:
    # 1. Student mode: scaffold + progressive hints 1..3 NEVER gives direct solution
    stu_cad = DxfBackend(units="m")
    scaf = cad_student_scaffold(stu_cad, student_name="Lucía Gómez", specialty="arquitectura")
    assert scaf["scaffold_ready"] is True

    # Draw unclosed polyline on wrong layer '0' to trigger pedagogical hints
    stu_cad.draw_line((0, 0), (4, 0), layer="0")
    stu_cad.draw_lwpolyline([(0, 0), (3, 0), (3, 2)], closed=False, layer="A-WALL")
    for lvl in (1, 2, 3):
        chk = cad_student_mentor_check(stu_cad, hint_level=lvl)
        assert chk["gives_direct_solution"] is False
        assert chk["hint_level"] == lvl
        assert len(chk["guidance_items"]) >= 2

    guide = cad_explain_drawing(stu_cad)
    assert len(guide["recommended_construction_sequence"]) >= 4

    # 2. Professor batch grading + translation/scale-invariant similarity matrix
    sub_dir = tmp_path / "submissions"
    sub_dir.mkdir()
    sol_cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        sol_cad.ensure_layer(s)
    generate_floorplan_module(sol_cad, width=10.0, depth=8.0)
    sol_p = tmp_path / "solution.dxf"
    sol_cad.save_dxf(sol_p)

    # Submission A: exact base
    sol_cad.save_dxf(sub_dir / "alumno_a.dxf")

    # Submission B: scaled x2 and translated (+35, +20) copy -> invariant similarity MUST detect high similarity!
    copy_cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        copy_cad.ensure_layer(s)
    generate_floorplan_module(copy_cad, width=20.0, depth=16.0, origin=(35.0, 20.0))
    copy_cad.save_dxf(sub_dir / "alumno_b_scaled_shifted.dxf")

    # Submission C: completely independent truss drawing -> MUST have lower similarity!
    ind_cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        ind_cad.ensure_layer(s)
    generate_truss(ind_cad, truss_type="pratt", span=16.0, height=2.4, panels=8)
    ind_cad.save_dxf(sub_dir / "alumno_c_independent.dxf")

    grade_res = cad_professor_batch_grade(
        submissions_dir=sub_dir,
        solution_dxf_path=sol_p,
        output_dir=tmp_path / "graded",
        anonymize_gdpr=True,
    )
    assert grade_res["graded_count"] == 3
    assert Path(grade_res["acta_xlsx"]).exists()
    assert Path(grade_res["acta_md"]).exists()

    sim_res = cad_professor_similarity_check(
        [sub_dir / "alumno_a.dxf", sub_dir / "alumno_b_scaled_shifted.dxf", sub_dir / "alumno_c_independent.dxf"],
        anonymize_gdpr=True,
        heatmap_output_path=tmp_path / "heatmap.png",
    )
    mat = sim_res["similarity_matrix"]
    # Similarity(A, B_scaled_shifted) > Similarity(A, C_independent)
    assert mat[0][1] > mat[0][2]
    assert mat[0][1] >= 0.75
    assert "never an automated academic verdict" in sim_res["legal_notice"]
    assert (tmp_path / "heatmap.png").exists()

    # 3. Professional BOM + Rev A/B Visual Diff + Immutable Approval Lock
    bom_res = cad_pro_extract_bom(sol_cad, tmp_path / "bom_out")
    assert Path(bom_res["bc3_export_path"]).exists()
    assert Path(bom_res["xlsx_export_path"]).exists()

    diff_res = cad_pro_dwg_diff(
        sub_dir / "alumno_a.dxf",
        sub_dir / "alumno_c_independent.dxf",
        output_diff_png=tmp_path / "diff.png",
    )
    assert diff_res["added_count"] > 0
    assert (tmp_path / "diff.png").exists()

    reg = DeliverableApprovalRegistry()
    reg.register_deliverable("DEL-01", "Plano Estructura", sol_cad.compute_state_hash())
    with pytest.raises(ValueError):
        reg.transition("DEL-01", "emitido", "Director")  # Cannot skip revision & aprobado!
    reg.transition("DEL-01", "revision", "Revisor BIM")
    reg.transition("DEL-01", "aprobado", "Director Técnico")
    final_rec = reg.transition("DEL-01", "emitido", "Colegiado Firmante")
    assert final_rec["locked"] is True

    # Once 'emitido', any overwrite or further transition MUST raise PermissionError
    with pytest.raises(PermissionError):
        reg.register_deliverable("DEL-01", "Intento Sobrescritura", "000")
    with pytest.raises(PermissionError):
        reg.transition("DEL-01", "borrador", "Actor")


def test_62_workflows_sqlite_queue_checkpoints_nl_safety_and_multiagent(tmp_path: Path) -> None:
    schema = export_workflow_json_schema(tmp_path / "workflow.schema.json")
    assert "properties" in schema

    specs = build_builtin_workflow_specs()
    assert len(specs) == 62

    written = materialize_workflows_to_disk(tmp_path / "wfs")
    assert len(written) == 62
    val = validate_workflow_file(written[0])
    assert val["valid"] is True

    # Dry-run & real execution with checkpoint resume
    cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(s)

    ckpts: dict = {}
    r1 = execute_workflow(specs["wf_01_client_intake_iso19650"], backend=cad, checkpoint_store=ckpts)
    assert r1["status"] == "completed"
    # Second run with same checkpoint_store resumes steps from checkpoints
    r2 = execute_workflow(specs["wf_01_client_intake_iso19650"], backend=cad, checkpoint_store=ckpts)
    assert all(s["status"] == "resumed_from_checkpoint" for s in r2["step_logs"])

    # Human approval pause gate
    gated = WorkflowSpec(
        id="wf_gate_test",
        name="Gate Test",
        steps=[WorkflowStep(id="s1", action="qa.audit", requires_approval=True)],
    )
    paused = execute_workflow(gated, backend=cad, human_approved=False)
    assert paused["status"] == "awaiting_human_approval"
    done = execute_workflow(gated, backend=cad, human_approved=True)
    assert done["status"] == "completed"

    # Natural-language -> YAML safety invariant: approved_to_activate MUST be False and execution blocked until approved!
    nl = cad_workflow_from_prompt("Cuando llegue un correo con IFC revisa clash y responde al cliente")
    assert nl["approved_to_activate"] is False
    with pytest.raises(PermissionError):
        execute_workflow(nl["yaml"], backend=cad, human_approved=False)
    ok_after_human = execute_workflow(nl["yaml"], backend=cad, human_approved=True)
    assert ok_after_human["status"] == "completed"

    # Macro recorder
    macro = cad_macro_record("Limpieza Estudio", [{"tool_name": "qa_preflight_iso128"}])
    assert macro["steps_captured"] == 1

    # Persistent SQLite Queue + crash recovery
    q = WorkflowSQLiteQueue(tmp_path / "queue.sqlite3")
    jid = q.enqueue("wf_02_client_dwg_clean_pdf", {"client": "ACME"}, priority=1)
    claimed = q.claim_next()
    assert claimed is not None and claimed["job_id"] == jid
    # Simulate process crash while 'running' -> resume_interrupted puts it back in 'queued'
    recovered = q.resume_interrupted()
    assert recovered == 1
    claimed2 = q.claim_next()
    assert claimed2 is not None
    q.finish(jid, {"ok": True}, ok=True)
    assert q.list_jobs()[0]["status"] == "completed"

    # Multi-agent pipeline (Planner -> Drafter -> Checker -> Estimator -> Documenter -> Coordinator)
    ma = run_multiagent_studio_pipeline("vivienda 80m2 con verificación ISO", backend=cad)
    assert ma["coordinator_status"] == "ready_for_human_review"
    assert len(ma["agent_decisions"]) == 5
