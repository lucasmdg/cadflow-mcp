"""Example 01: Complete Swiss Minimalist Villa — Architecture, MEP, Lighting, BOM & Diagnostics."""

from pathlib import Path

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators import engine as calc
from cadflow_mcp.generators import architecture as arch
from cadflow_mcp.generators import engineering as eng
from cadflow_mcp.models import build_standard_layers


def run_example(out_dir: Path = Path("workspace_out/examples")) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    cad = DxfBackend(units="m")
    for spec in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(spec)

    arch.generate_structural_grid(cad, x_axes=[0.0, 6.8, 12.6], y_axes=[0.0, 4.4, 8.8])
    arch.generate_floorplan_module(cad, width=12.6, depth=8.8, include_furniture=True)
    arch.generate_staircase(cad, stair_type="U_shape", floor_height=3.06, width=1.15, origin=(15.0, 4.8))
    eng.generate_mep_routing(cad, waypoints=[(1.5, 7.5), (10.2, 7.5), (10.2, 1.8)], system="hvac")
    calc.calc_lighting_lux(cad, room_area=52.0, target_lux=450.0, auto_place_in_cad=True, room_bounds=(0.4, 0.4, 6.4, 8.4))
    calc.calculate_areas_and_schedule(cad, draw_table_in_cad=True)
    bom = calc.generate_bom_and_cost_estimate(cad, export_dir=out_dir)

    cad.save_dxf(out_dir / "01_swiss_villa.dxf")
    render_dxf_document(cad.export_ezdxf_doc(), out_dir / "01_swiss_villa.png", theme="dark_blueprint", dpi=300)
    print(f"Villa BOM Estimate: {bom['estimated_total_eur']:,.2f} EUR -> {out_dir / '01_swiss_villa.png'}")


if __name__ == "__main__":
    run_example()
