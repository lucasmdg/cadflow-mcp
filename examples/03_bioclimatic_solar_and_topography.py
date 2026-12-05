"""Example 03: Bioclimatic Site Masterplan — Topographic Contours, Sun-Path Diagram, Parking & Solar PV Yield."""

from pathlib import Path

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators.simulators import calc_solar_pv_yield
from cadflow_mcp.generators import site_civil as site
from cadflow_mcp.models import build_standard_layers


def run_example(out_dir: Path = Path("workspace_out/examples")) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    cad = DxfBackend(units="m")
    for spec in build_standard_layers("DARK_BLUEPRINT"):
        cad.ensure_layer(spec)

    site.generate_topographic_contours(cad, width=40.0, depth=26.0, contour_interval=0.5, origin=(0.0, 0.0))
    site.generate_solar_sunpath_diagram(cad, latitude_deg=40.4, radius=7.5, origin=(52.0, 13.0))
    pv = calc_solar_pv_yield(roof_area_m2=90.0, latitude_deg=40.4, render_path=out_dir / "03_pv_monthly.png")
    render_dxf_document(cad.export_ezdxf_doc(), out_dir / "03_bioclimatic_site.png", theme="dark_blueprint", dpi=300)
    print(f"Annual PV Yield: {pv['annual_yield_kwh']:,.0f} kWh ({pv['installed_kwp']} kWp)")


if __name__ == "__main__":
    run_example()
