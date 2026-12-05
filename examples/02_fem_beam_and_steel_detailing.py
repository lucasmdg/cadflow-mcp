"""Example 02: Structural Engineering Suite — Pratt Truss, Euler-Bernoulli FEM Beam, Steel Profiles & RC Footing."""

from pathlib import Path

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators.simulators import simulate_beam_fem
from cadflow_mcp.generators import engineering as eng
from cadflow_mcp.generators import site_civil as site
from cadflow_mcp.models import build_standard_layers


def run_example(out_dir: Path = Path("workspace_out/examples")) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    cad = DxfBackend(units="m")
    for spec in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(spec)

    eng.generate_truss(cad, truss_type="pratt", span=16.0, height=2.2, panels=8, origin=(0.0, 4.0))
    site.generate_foundation_footing(cad, width_m=2.2, depth_m=2.2, height_m=0.65, origin=(0.0, 0.0))
    fem = simulate_beam_fem(
        span_m=10.0,
        udl_kn_m=14.0,
        point_loads=[(5.0, 22.0)],
        I_cm4=23130.0,
        render_path=out_dir / "02_fem_beam_diagrams.png",
    )
    render_dxf_document(cad.export_ezdxf_doc(), out_dir / "02_structural_details.png", theme="dark_blueprint", dpi=300)
    print(f"FEM Max Deflection: {fem['max_deflection_mm']} mm (SLS OK={fem['sls_compliant']})")


if __name__ == "__main__":
    run_example()
