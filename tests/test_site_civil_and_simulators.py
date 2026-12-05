"""Tests for Block G: civil/site, bioclimatic, steel/RC detailing, CNC, FEM beam, acoustics, and PV simulators."""

from __future__ import annotations

from pathlib import Path

import pytest

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.calculators.simulators import (
    calc_room_acoustics,
    calc_solar_pv_yield,
    simulate_beam_fem,
)
from cadflow_mcp.generators.site_civil import (
    generate_cnc_enclosure_plate,
    generate_foundation_footing,
    generate_parking_and_site_layout,
    generate_solar_sunpath_diagram,
    generate_steel_profile_section,
    generate_topographic_contours,
)
from cadflow_mcp.state import CADFlowSessionState


def test_site_and_detailing_generators(dxf_backend: DxfBackend) -> None:
    topo = generate_topographic_contours(dxf_backend, width=30.0, depth=20.0, contour_interval=0.5)
    assert topo["major_contours"] + topo["minor_contours"] > 10

    sun = generate_solar_sunpath_diagram(dxf_backend, latitude_deg=40.4)
    # Solar noon altitude on Jun 21 at 40.4°N = 90 - |40.4 - 23.44| = 73.04°
    assert sun["solar_noon_altitudes_deg"]["JUN 21 (+23.4°)"] == pytest.approx(73.04, abs=0.01)

    park = generate_parking_and_site_layout(dxf_backend, stalls_per_row=6, rows=2)
    assert park["total_stalls"] == 12
    assert park["accessible_pmr_stalls"] == 1

    steel = generate_steel_profile_section(dxf_backend, profile="HEB_260")
    assert steel["inertia_Iy_cm4"] == pytest.approx(14920.0)

    footing = generate_foundation_footing(dxf_backend, width_m=2.0, depth_m=2.0, height_m=0.6)
    assert footing["concrete_volume_m3"] == pytest.approx(2.4)

    cnc = generate_cnc_enclosure_plate(dxf_backend)
    assert cnc["mounting_holes"] == 4


def test_fem_beam_matches_analytical(session_state: CADFlowSessionState, tmp_path: Path) -> None:
    ss = simulate_beam_fem(span_m=6.0, udl_kn_m=12.0, I_cm4=8356.0, render_path=tmp_path / "beam.png", state=session_state)
    assert ss["max_moment_knm"] == pytest.approx(54.0, rel=1e-3)
    assert ss["max_shear_kn"] == pytest.approx(36.0, rel=1e-3)
    analytical = 5 * 12 * 6000**4 / (384 * 210000 * 8356e4)
    assert ss["max_deflection_mm"] == pytest.approx(analytical, rel=1e-3)
    assert Path(ss["chart_path"]).exists()

    cant = simulate_beam_fem(span_m=3.0, udl_kn_m=10.0, support_type="cantilever", state=session_state)
    assert cant["max_moment_knm"] == pytest.approx(45.0, rel=1e-3)

    pl = simulate_beam_fem(span_m=8.0, udl_kn_m=0.0001, point_loads=[(4.0, 20.0)], state=session_state)
    assert pl["max_moment_knm"] == pytest.approx(40.0, rel=1e-2)


def test_acoustics_and_pv(session_state: CADFlowSessionState, tmp_path: Path) -> None:
    ac = calc_room_acoustics(10.0, 8.0, 3.2, state=session_state)
    assert 0.3 < ac["rt60_sabine_s"] < 1.0

    loud = calc_room_acoustics(20.0, 15.0, 6.0, "concrete", "concrete", "concrete", "classroom", state=session_state)
    assert loud["acoustic_compliant"] is False
    assert loud["recommended_extra_absorber_m2"] > 50

    pv = calc_solar_pv_yield(60.0, latitude_deg=40.4, render_path=tmp_path / "pv.png", state=session_state)
    assert pv["panels"] == 25
    assert 1100 < pv["specific_yield_kwh_kwp"] < 1900
    assert len(pv["monthly_kwh"]) == 12
    assert Path(pv["chart_path"]).exists()
