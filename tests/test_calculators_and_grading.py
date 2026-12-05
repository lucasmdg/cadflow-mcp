"""Tests for Engineering Calculators, BOM Cost Estimator, CAD Diagnostics, and Exercise Auto-Grader."""

from __future__ import annotations

from pathlib import Path

import pytest

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.calculators.engine import (
    audit_drawing_intelligence,
    calc_electrical_circuit,
    calc_hvac_load,
    calc_hydraulic_pipe,
    calc_lighting_lux,
    calc_structural_beam,
    calculate_areas_and_schedule,
    generate_bom_and_cost_estimate,
)
from cadflow_mcp.generators.architecture import generate_floorplan_module
from cadflow_mcp.generators.education import generate_cad_exercise, grade_cad_exercise
from cadflow_mcp.models import build_standard_layers
from cadflow_mcp.state import CADFlowSessionState


def test_all_calculators_and_cad_tables(dxf_backend: DxfBackend, session_state: CADFlowSessionState) -> None:
    for spec in build_standard_layers("SWISS_MINIMAL"):
        dxf_backend.ensure_layer(spec)

    generate_floorplan_module(dxf_backend, width=12.0, depth=8.0)

    areas = calculate_areas_and_schedule(dxf_backend, draw_table_in_cad=True, state=session_state)
    assert areas["total_net_area_m2"] > 50.0
    assert areas["cad_table"] is not None

    bom = generate_bom_and_cost_estimate(dxf_backend, draw_table_in_cad=True, state=session_state)
    assert bom["estimated_total_eur"] > 1000.0
    assert Path(bom["csv_export_path"]).exists()
    assert Path(bom["json_export_path"]).exists()

    elec = calc_electrical_circuit(
        dxf_backend,
        layer_or_length=32.0,
        voltage=230.0,
        power_watts=5500.0,
        phases=1,
        material="Cu",
        draw_table_in_cad=True,
        state=session_state,
    )
    assert elec["design_length_with_15pct_reserve_m"] == pytest.approx(36.8)
    assert elec["recommended_section_mm2"] >= 4.0
    assert elec["normative_compliant"] is True

    lux = calc_lighting_lux(
        dxf_backend,
        room_area=42.0,
        target_lux=500.0,
        auto_place_in_cad=True,
        draw_table_in_cad=True,
        state=session_state,
    )
    assert lux["installed_fixtures"] >= lux["minimum_fixtures"]
    assert len(lux["placed_coordinates"]) == lux["installed_fixtures"]

    beam = calc_structural_beam(
        dxf_backend,
        span_m=6.0,
        load_kn_m=12.0,
        support_type="simply_supported",
        E_gpa=210.0,
        I_cm4=8356.0,
        draw_table_in_cad=True,
        state=session_state,
    )
    assert beam["max_bending_moment_knm"] == pytest.approx(54.0)
    assert beam["sls_compliant"] is True

    hvac = calc_hvac_load(dxf_backend, volume_m3=180.0, occupants=6, draw_table_in_cad=True, state=session_state)
    assert hvac["total_load_btu_h"] > 15000

    pipe = calc_hydraulic_pipe(dxf_backend, flow_l_s=2.5, max_velocity_m_s=1.5, draw_table_in_cad=True, state=session_state)
    assert pipe["commercial_inner_mm"] >= pipe["minimum_internal_diameter_mm"]
    assert pipe["velocity_compliant"] is True

    diag = audit_drawing_intelligence(dxf_backend, state=session_state)
    assert diag["health_score_100"] >= 85


def test_exercise_generation_and_grading(tmp_path: Path) -> None:
    exam_backend = DxfBackend()
    ex = generate_cad_exercise(exam_backend, discipline="estructuras", difficulty="examen", include_solution_layer=True)
    assert ex["solution_locked_and_hidden"] is True
    layers = {lyr["name"]: lyr for lyr in exam_backend.list_layers()}
    assert layers["X-SOLU"]["locked"] is True
    assert layers["X-SOLU"]["visible"] is False

    # Reference solution vs exact student vs degraded student
    sol_backend = DxfBackend()
    generate_floorplan_module(sol_backend, width=10.0, depth=7.0)
    sol_path = sol_backend.save_dxf(tmp_path / "solution.dxf")

    perfect_grade = grade_cad_exercise(sol_path, sol_path, tolerance=0.05)
    assert perfect_grade["score_10"] == pytest.approx(10.0)
    assert perfect_grade["passed"] is True

    incomplete_backend = DxfBackend()
    incomplete_backend.draw_rectangle((0, 0), (5, 4), layer="0")
    inc_path = incomplete_backend.save_dxf(tmp_path / "student_bad.dxf")
    low_grade = grade_cad_exercise(inc_path, sol_path, tolerance=0.05)
    assert low_grade["score_10"] < 5.0
    assert len(low_grade["errors"]) >= 2
