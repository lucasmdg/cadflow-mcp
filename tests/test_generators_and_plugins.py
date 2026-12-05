"""Tests for Architectural, Mechanical, Structural, MEP, Generative Improvisation, and Plugin Generators."""

from __future__ import annotations

import pytest

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.generators.architecture import (
    generate_floorplan_module,
    generate_staircase,
    generate_structural_grid,
    generate_title_block,
)
from cadflow_mcp.generators.engineering import (
    generate_mep_routing,
    generate_spur_gear,
    generate_truss,
)
from cadflow_mcp.generators.improvisation import improvise_parametric_design
from cadflow_mcp.plugins_loader import load_plugins_from_directory


def test_architectural_generators(dxf_backend: DxfBackend) -> None:
    grid = generate_structural_grid(dxf_backend, x_axes=[0, 5, 10], y_axes=[0, 4, 8])
    assert grid["bay_count"] == 4
    assert grid["x_axes_labels"] == ["A", "B", "C"]

    fp = generate_floorplan_module(dxf_backend, width=12.0, depth=8.5)
    assert fp["gross_area_m2"] == pytest.approx(102.0)
    assert fp["net_area_m2"] > 60.0
    assert len(fp["rooms"]) == 4

    for st_type in ("straight", "L_shape", "U_shape", "spiral"):
        stair = generate_staircase(dxf_backend, stair_type=st_type, floor_height=3.06, width=1.20)
        assert stair["blondel_compliant"] is True
        assert 60.0 <= stair["blondel_2c_plus_h_cm"] <= 65.0

    tb = generate_title_block(dxf_backend, paper_size="A2", sheet_number="A-201")
    assert tb["paper_size"] == "A2"
    assert tb["sheet_number"] == "A-201"


def test_engineering_and_improvisation_generators(dxf_backend: DxfBackend) -> None:
    for t_type in ("pratt", "warren", "howe"):
        truss = generate_truss(dxf_backend, truss_type=t_type, span=16.0, height=2.2, panels=8)
        assert truss["member_count"] > 20

    gear = generate_spur_gear(dxf_backend, module=4.0, teeth=24, bore_diameter=22.0)
    assert gear["pitch_diameter_mm"] == pytest.approx(96.0)
    assert gear["outer_diameter_mm"] == pytest.approx(104.0)

    mep = generate_mep_routing(dxf_backend, waypoints=[(0, 0), (5, 3), (10, 3)], system="hvac")
    assert mep["orthogonal_vertices"] >= 4
    assert mep["total_length_m"] == pytest.approx(13.0)

    for pat in ("voronoi_facade", "kinetic_wave_louvers", "diagrid_pavilion", "parametric_furniture"):
        imp = improvise_parametric_design(dxf_backend, pattern=pat, width=14.0, height=8.0, density=24)
        assert imp["elements_created"] > 10
        assert "(defun" in imp["generated_autolisp"]


def test_hot_reload_plugin_discovery() -> None:
    plugins = load_plugins_from_directory()
    names = {p.name for p in plugins}
    assert "plugin_helical_stair_sculpture" in names
    plugin = next(p for p in plugins if p.name == "plugin_helical_stair_sculpture")
    res = plugin.func(outer_radius=1.5, steps=16)
    assert res["steps"] == 16
