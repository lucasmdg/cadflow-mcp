"""End-to-end tests for IFC4/IDS/Clash, STEP, STL/GLB/3MF, USDA, GeoJSON, BC3, XLSX, BCF, Facturae, G-code, 300+ Tools & Rulepacks."""

from __future__ import annotations

import zipfile
from pathlib import Path

import openpyxl

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.exporters.formats import (
    convert_cad_format,
    detect_ifc_clashes,
    export_bc3_budget,
    export_bcf_issue_zip,
    export_facturae_xml,
    export_gcode_25d,
    export_geojson,
    export_ifc_document,
    export_mesh_3d,
    export_step_ap214,
    export_usda_scene,
    export_xlsx_schedule,
    parse_bc3_budget,
    validate_ifc_ids,
)
from cadflow_mcp.models import build_standard_layers
from cadflow_mcp.optimizer.engine import cad_apply_preset
from cadflow_mcp.presets import list_presets, validate_preset_file
from cadflow_mcp.render import (
    export_standalone_3d_html_viewer,
    render_before_after_comparison,
    render_dxf_document,
    render_multipage_pdf,
)
from cadflow_mcp.rulepacks import evaluate_rulepack, list_rulepacks
from cadflow_mcp.tools.catalog import (
    MODULAR_TOOL_CATALOG,
    describe_catalog_tool,
    invoke_catalog_tool,
    search_catalog_tools,
)
from cadflow_mcp.tools.symbols import insert_normalized_symbol, list_all_symbols


def test_multiformat_headless_exporters_roundtrip(tmp_path: Path) -> None:
    cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(s)
    cad_apply_preset(cad, "apartment_80m2")
    # Add an intentional MEP pipe crossing a structural column to test IFC clash detection
    cad.draw_rectangle((2.0, 2.0), (2.6, 2.6), layer="S-COLS")
    cad.draw_rectangle((2.1, 2.1), (2.5, 2.5), layer="M-HVAC")

    dxf_p = tmp_path / "model.dxf"
    cad.save_dxf(dxf_p)
    doc = cad.export_ezdxf_doc()

    # 1. IFC4 + IDS + Clash
    ifc_p = tmp_path / "model.ifc"
    export_ifc_document(doc, ifc_p, schema="IFC4")
    ids = validate_ifc_ids(ifc_p)
    assert ids["ids_compliant"] is True
    clashes = detect_ifc_clashes(ifc_p)
    assert clashes["clash_count"] >= 1

    # 2. 3D Meshes (STL, OBJ, GLB, 3MF), STEP AP214, USDA
    for ext in ("stl", "obj", "glb", "3mf"):
        m_res = export_mesh_3d(doc, tmp_path / f"mesh.{ext}")
        assert (tmp_path / f"mesh.{ext}").stat().st_size > 100
        assert m_res["face_count"] > 4

    step_res = export_step_ap214(doc, tmp_path / "part.step")
    assert "ISO-10303-21" in (tmp_path / "part.step").read_text(encoding="utf-8")
    assert step_res["points_encoded"] >= 4

    usda_res = export_usda_scene(doc, tmp_path / "scene.usda")
    assert "#usda 1.0" in (tmp_path / "scene.usda").read_text(encoding="utf-8")
    assert usda_res["faces"] > 4

    # 3. GeoJSON with EPSG transformation
    gj_res = export_geojson(doc, tmp_path / "map.geojson", source_epsg="EPSG:25830")
    assert gj_res["feature_count"] > 5

    # 4. FIEBDC-3 (.bc3) + independent parser
    items = [
        {"code": "CAP01_A", "unit": "m2", "description": "Tabiquería seca", "quantity": 50.0, "unit_price_eur": 38.0, "subtotal_eur": 1900.0},
        {"code": "CAP02_B", "unit": "ud", "description": "Puerta paso", "quantity": 6.0, "unit_price_eur": 240.0, "subtotal_eur": 1440.0},
    ]
    bc3_p = export_bc3_budget(items, tmp_path / "budget.bc3")
    parsed = parse_bc3_budget(bc3_p)
    assert parsed["valid_fiebdc3"] is True
    assert abs(parsed["computed_pem_eur"] - (50 * 38 + 6 * 240)) < 0.01

    # 5. XLSX with live formulas (=D*E, =SUM)
    xlsx_p = export_xlsx_schedule(items, tmp_path / "schedule.xlsx")
    wb = openpyxl.load_workbook(xlsx_p, data_only=False)
    ws = wb.active
    assert ws is not None
    formulas = [str(ws.cell(r, c).value) for r in range(1, ws.max_row + 1) for c in range(1, ws.max_column + 1)]
    assert any(v.startswith("=SUM(") for v in formulas)

    # 6. BCF 2.1 zip, Facturae v3.2.2 XML & G-code RS-274
    bcf_p = export_bcf_issue_zip(clashes["clashes"], tmp_path / "issues.bcfzip")
    assert bcf_p.exists()
    with zipfile.ZipFile(tmp_path / "issues.bcfzip") as zf:
        assert "bcf.version" in zf.namelist()

    fac = export_facturae_xml(
        invoice_number="F-2026-99",
        seller_name="Estudio A",
        seller_tax_id="B11111111",
        buyer_name="Cliente B",
        buyer_tax_id="B22222222",
        lines=[{"description": "Proyecto Básico", "quantity": 1.0, "unit_price": 3000.0}],
        output_path=tmp_path / "factura.xml",
    )
    assert fac["total_eur"] == 3630.0
    assert "Facturae" in (tmp_path / "factura.xml").read_text(encoding="utf-8")

    gc = export_gcode_25d(doc, tmp_path / "cut.gcode")
    assert gc["toolpaths"] >= 1
    assert "M30" in (tmp_path / "cut.gcode").read_text(encoding="utf-8")

    # 7. Universal converter + multipage PDF + Before/After + 3D HTML viewer
    for target_ext in ("ifc", "stl", "step", "usda", "geojson", "gcode", "png"):
        conv = convert_cad_format(dxf_p, tmp_path / f"conv.{target_ext}")
        assert conv["fidelity_score"] > 0.8

    pdf_p = render_multipage_pdf([(doc, "PLANTA BAJA"), (doc, "INSTALACIONES")], tmp_path / "booklet.pdf")
    assert pdf_p.stat().st_size > 2000

    p_a = render_dxf_document(doc, tmp_path / "a.png", dpi=100)
    p_b = render_dxf_document(doc, tmp_path / "b.png", theme="swiss_paper", dpi=100)
    ba_p = render_before_after_comparison(p_a, p_b, tmp_path / "ba.png")
    assert ba_p.stat().st_size > 4000

    html_p = export_standalone_3d_html_viewer([{"x": 0, "y": 0, "w": 6, "d": 4, "h": 3}], tmp_path / "viewer3d.html")
    assert "<canvas" in html_p.read_text(encoding="utf-8")


def test_300_modular_tools_300_symbols_presets_and_rulepacks() -> None:
    assert len(MODULAR_TOOL_CATALOG) >= 300
    for spec in MODULAR_TOOL_CATALOG.values():
        assert len(spec.description) <= 120

    all_syms = list_all_symbols()
    assert len(all_syms) >= 300

    cad = DxfBackend(units="m")
    ins = insert_normalized_symbol(cad, all_syms[0]["symbol"], position=(2.0, 3.0))
    assert ins["entity_id"]

    # Execute 1 representative tool from EVERY single one of the 15 categories!
    seen_cats: set[str] = set()
    for spec in MODULAR_TOOL_CATALOG.values():
        if spec.category not in seen_cats:
            seen_cats.add(spec.category)
            desc = describe_catalog_tool(spec.name)
            assert desc["name"] == spec.name
            res = invoke_catalog_tool(spec.name, {"width": 5.0, "depth": 4.0, "count": 4}, backend=cad)
            assert isinstance(res, dict)
    assert len(seen_cats) == 15

    hits = search_catalog_tools("ict", limit=10)
    assert len(hits) >= 3

    # Presets & Rulepacks
    presets = list_presets()
    assert len(presets) >= 5
    vp = validate_preset_file("presets/industrial_portal_nave.yaml")
    assert vp["valid"] is True

    rpacks = list_rulepacks()
    assert len(rpacks) >= 4
    for rp in rpacks:
        ev = evaluate_rulepack(cad, rp["id"])
        assert "score_pct" in ev
