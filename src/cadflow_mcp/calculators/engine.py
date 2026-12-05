"""Engineering Calculations Engine with Normative Verification and Direct CAD Schedule Table Drawing."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

from cadflow_mcp.backends.base import BackendInterface
from cadflow_mcp.models import CalculationRecord, Point2D
from cadflow_mcp.state import GLOBAL_STATE, CADFlowSessionState


def draw_cad_schedule_table(
    backend: BackendInterface,
    title: str,
    headers: list[str],
    rows: list[list[str]],
    origin: Point2D | None = None,
    layer: str = "X-CALC",
    scale_override: float | None = None,
) -> dict[str, Any]:
    """Draw a clean Swiss-minimalist technical table directly into the CAD modelspace."""
    stats = backend.get_drawing_stats()
    bbox = stats.get("bounding_box", [0.0, 0.0, 10.0, 10.0])
    span_w = max(6.0, bbox[2] - bbox[0])
    scale_u = scale_override if scale_override is not None else max(0.22, min(2.5, span_w * 0.025))

    ox = origin[0] if origin else (bbox[2] + scale_u * 2.5)
    oy = origin[1] if origin else bbox[3]

    col_count = max(1, len(headers))
    col_w = scale_u * 6.8
    row_h = scale_u * 1.35
    total_w = col_w * col_count
    total_rows = len(rows) + 2  # Title + Header + Data rows
    total_h = row_h * total_rows

    # Outer table crisp border
    backend.draw_rectangle((ox, oy - total_h), (ox + total_w, oy), layer=layer)
    # Title banner row
    backend.draw_line((ox, oy - row_h), (ox + total_w, oy - row_h), layer=layer)
    backend.add_text(
        title.upper(),
        (ox + total_w * 0.5, oy - row_h * 0.52),
        height=row_h * 0.38,
        layer=layer,
        align="CENTER",
    )

    # Column headers
    header_y = oy - row_h * 2.0
    backend.draw_line((ox, header_y), (ox + total_w, header_y), layer=layer)
    for c_idx, h_text in enumerate(headers):
        cx = ox + c_idx * col_w
        if c_idx > 0:
            backend.draw_line((cx, oy - total_h), (cx, oy - row_h), layer=layer)
        backend.add_text(
            h_text.upper(),
            (cx + row_h * 0.3, oy - row_h * 1.65),
            height=row_h * 0.30,
            layer="A-DIMS",
        )

    # Data rows
    for r_idx, row_vals in enumerate(rows):
        ry_bottom = header_y - row_h * (r_idx + 1)
        if r_idx < len(rows) - 1:
            backend.draw_line((ox, ry_bottom), (ox + total_w, ry_bottom), layer=layer)
        for c_idx, cell_val in enumerate(row_vals[:col_count]):
            cx = ox + c_idx * col_w
            backend.add_text(
                str(cell_val)[:26],
                (cx + row_h * 0.3, ry_bottom + row_h * 0.32),
                height=row_h * 0.29,
                layer="T-NOTE",
            )

    return {
        "table_origin": [round(ox, 2), round(oy, 2)],
        "rows_drawn": len(rows),
        "layer": layer,
    }


def calculate_areas_and_schedule(
    backend: BackendInterface,
    layer_filter: str | None = None,
    draw_table_in_cad: bool = False,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Compute net/gross areas, perimeters, and room schedule from closed CAD polylines."""
    st = state or GLOBAL_STATE
    dxf_mirror = backend.export_ezdxf_doc()
    from cadflow_mcp.backends.dxf_backend import polygon_area_and_perimeter

    polys: list[dict[str, Any]] = []
    for ent in dxf_mirror.modelspace().query("LWPOLYLINE"):
        lname = ent.dxf.get("layer", "0")
        if lname in ("T-TITLE", "X-CALC", "X-SOLU", "A-WALL-PATT", "S-COLS"):
            continue
        if layer_filter and lname != layer_filter:
            continue
        if not ent.closed:
            continue
        pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
        area, perim = polygon_area_and_perimeter(pts)
        if area >= 0.5:
            polys.append(
                {
                    "id": f"Z-{len(polys)+1:02d}",
                    "layer": lname,
                    "area_m2": round(area, 2),
                    "perimeter_m": round(perim, 2),
                }
            )

    polys.sort(key=lambda x: x["area_m2"], reverse=True)
    # Largest A-WALL polygon is typically gross footprint if multiple zones exist
    wall_polys = [p for p in polys if p["layer"] == "A-WALL"]
    room_polys = [p for p in polys if p["layer"] != "A-WALL"] or polys

    gross_area = round(wall_polys[0]["area_m2"], 2) if wall_polys else round(sum(p["area_m2"] for p in room_polys) * 1.14, 2)
    net_area = round(sum(p["area_m2"] for p in room_polys), 2)
    total_perim = round(sum(p["perimeter_m"] for p in room_polys), 2)

    table_info = None
    if draw_table_in_cad:
        rows = [[p["id"], p["layer"], f"{p['area_m2']:.2f} m2", f"{p['perimeter_m']:.2f} m"] for p in room_polys[:12]]
        rows.append(["TOTAL", "NET / GROSS", f"{net_area:.2f} m2", f"{gross_area:.2f} m2"])
        table_info = draw_cad_schedule_table(
            backend,
            title="CUADRO DE SUPERFICIES",
            headers=["ID", "CAPA", "SUP. UTIL", "PERIMETRO"],
            rows=rows,
        )

    result = {
        "zone_count": len(room_polys),
        "total_net_area_m2": net_area,
        "estimated_gross_area_m2": gross_area,
        "total_perimeter_m": total_perim,
        "zones": room_polys,
        "cad_table": table_info,
    }
    st.record_calculation(
        CalculationRecord(
            category="areas",
            title="Cuadro de Superficies",
            kpi_label="Superficie Útil Total",
            kpi_value=f"{net_area:.2f} m²",
            compliant=True,
            data=result,
        )
    )
    return result


DEFAULT_UNIT_PRICES_EUR: dict[str, tuple[str, str, float]] = {
    "A-WALL": ("Fabrica / Muro arquitectonico", "ml", 145.0),
    "A-DOOR": ("Carpinteria interior / puerta", "ud", 380.0),
    "A-WIND": ("Carpinteria exterior acristalada", "ml", 420.0),
    "S-COLS": ("Estructura portante / pilares", "ml", 210.0),
    "E-POWR": ("Canalizacion electrica fuerza", "ml", 28.5),
    "E-LITE": ("Circuito iluminacion / datos", "ml", 24.0),
    "M-HVAC": ("Conducto climatizacion aislado", "ml", 68.0),
    "P-PLUM": ("Tuberia hidraulica presion", "ml", 34.0),
    "A-STAIR": ("Peldañeado y estructura escalera", "ml", 195.0),
}


def generate_bom_and_cost_estimate(
    backend: BackendInterface,
    unit_prices: dict[str, float] | None = None,
    export_dir: str | Path | None = None,
    draw_table_in_cad: bool = False,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Compute Bill of Materials (BOM), block counts, linear takeoffs, and export CSV, JSON, and optional CAD table."""
    st = state or GLOBAL_STATE
    out_dir = Path(export_dir) if export_dir else st.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Extract lengths & blocks from active backend DXF snapshot
    from cadflow_mcp.backends.dxf_backend import DxfBackend

    if isinstance(backend, DxfBackend):
        lengths = backend.get_linear_lengths_by_layer()
        blocks = backend.get_block_counts()
    else:
        tmp = DxfBackend()
        tmp.doc = backend.export_ezdxf_doc()
        tmp.msp = tmp.doc.modelspace()
        lengths = tmp.get_linear_lengths_by_layer()
        blocks = tmp.get_block_counts()

    # Count doors via 90-degree arcs on A-DOOR if not block-based
    doc = backend.export_ezdxf_doc()
    door_arcs = len(list(doc.modelspace().query('ARC[layer=="A-DOOR"]')))

    overrides = unit_prices or {}
    items: list[dict[str, Any]] = []

    for lname, lin_m in sorted(lengths.items()):
        if lname in ("T-TITLE", "T-NOTE", "A-DIMS", "S-GRID", "X-CALC", "X-SOLU", "X-DIAG"):
            continue
        desc, unit, default_price = DEFAULT_UNIT_PRICES_EUR.get(lname, (f"Partida capa {lname}", "ml", 45.0))
        u_price = float(overrides.get(lname, default_price))
        qty = float(door_arcs) if (lname == "A-DOOR" and door_arcs > 0 and unit == "ud") else round(lin_m, 2)
        subtotal = round(qty * u_price, 2)
        items.append(
            {
                "code": lname,
                "description": desc,
                "unit": unit,
                "quantity": qty,
                "unit_price_eur": u_price,
                "subtotal_eur": subtotal,
            }
        )

    for bname, count in sorted(blocks.items()):
        if bname == "NORTH_ARROW" or bname == "ELEV_DATUM":
            continue
        b_price = float(overrides.get(bname, 165.0))
        items.append(
            {
                "code": f"BLK-{bname[:10]}",
                "description": f"Unidad bloque {bname}",
                "unit": "ud",
                "quantity": count,
                "unit_price_eur": b_price,
                "subtotal_eur": round(count * b_price, 2),
            }
        )

    pem_total = round(sum(it["subtotal_eur"] for it in items), 2)
    gg_bi = round(pem_total * 0.19, 2)  # 13% Gastos Generales + 6% Beneficio Industrial
    total_pec = round(pem_total + gg_bi, 2)

    csv_path = out_dir / "bom_cost_estimate.csv"
    json_path = out_dir / "bom_cost_estimate.json"

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["code", "description", "unit", "quantity", "unit_price_eur", "subtotal_eur"],
        )
        writer.writeheader()
        writer.writerows(items)

    payload = {
        "items": items,
        "pem_subtotal_eur": pem_total,
        "overhead_and_profit_19pct_eur": gg_bi,
        "estimated_total_eur": total_pec,
        "csv_export_path": str(csv_path),
        "json_export_path": str(json_path),
    }
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if draw_table_in_cad:
        cad_rows = [
            [it["code"], f"{it['quantity']} {it['unit']}", f"{it['unit_price_eur']:.1f} EUR", f"{it['subtotal_eur']:.2f} EUR"]
            for it in items[:12]
        ]
        cad_rows.append(["PEM + 19%", "TOTAL PEC", "---", f"{total_pec:.2f} EUR"])
        payload["cad_table"] = draw_cad_schedule_table(
            backend,
            title="MEDICIONES Y PRESUPUESTO (BOM)",
            headers=["PARTIDA", "MEDICION", "PRECIO UD", "IMPORTE"],
            rows=cad_rows,
        )

    st.record_calculation(
        CalculationRecord(
            category="bom",
            title="Presupuesto BOM",
            kpi_label="Presupuesto Ejecución",
            kpi_value=f"{total_pec:,.2f} €",
            compliant=True,
            data=payload,
        )
    )
    return payload


# IEC 60228 / REBT normalized sections (mm²) and conservative XLPE/PVC Cu ampacity (A)
IEC_SECTIONS_CU_AMPACITY: list[tuple[float, float]] = [
    (1.5, 15.0),
    (2.5, 21.0),
    (4.0, 28.0),
    (6.0, 36.0),
    (10.0, 50.0),
    (16.0, 68.0),
    (25.0, 89.0),
    (35.0, 110.0),
    (50.0, 134.0),
    (70.0, 171.0),
    (95.0, 207.0),
    (120.0, 239.0),
    (150.0, 275.0),
    (185.0, 314.0),
    (240.0, 370.0),
]


def calc_electrical_circuit(
    backend: BackendInterface,
    layer_or_length: str | float,
    voltage: float = 230.0,
    power_watts: float = 4600.0,
    power_factor: float = 0.90,
    phases: int = 1,
    material: str = "Cu",
    max_vdrop_pct: float = 3.0,
    draw_table_in_cad: bool = False,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Calculate electrical circuit design current, +15% reserve length, voltage drop ΔV%, and IEC normalized cable section."""
    st = state or GLOBAL_STATE
    if isinstance(layer_or_length, (int, float)):
        raw_len = float(layer_or_length)
    else:
        val_str = str(layer_or_length).strip()
        try:
            raw_len = float(val_str)
        except ValueError:
            from cadflow_mcp.backends.dxf_backend import DxfBackend

            tmp = backend if isinstance(backend, DxfBackend) else DxfBackend()
            if not isinstance(backend, DxfBackend):
                tmp.doc = backend.export_ezdxf_doc()
                tmp.msp = tmp.doc.modelspace()
            raw_len = tmp.get_linear_lengths_by_layer().get(val_str, 25.0)

    design_len = round(max(1.0, raw_len) * 1.15, 2)
    pf = max(0.5, min(1.0, float(power_factor)))
    v_nom = max(12.0, float(voltage))
    ph = 3 if int(phases) == 3 else 1
    mat = "Al" if str(material).strip().lower() == "al" else "Cu"
    conductivity = 48.0 if mat == "Cu" else 30.0  # m/(Ohm·mm²) at 70°C service temperature

    if ph == 3:
        current_a = power_watts / (math.sqrt(3.0) * v_nom * pf)
    else:
        current_a = power_watts / (v_nom * pf)

    # Select smallest IEC section satisfying both Iz >= Ib and vdrop% <= max_vdrop_pct
    chosen_sec = 240.0
    chosen_iz = 370.0
    chosen_vdrop_pct = 0.0
    for sec, cu_iz in IEC_SECTIONS_CU_AMPACITY:
        iz = cu_iz if mat == "Cu" else cu_iz * 0.78
        if ph == 3:
            dv_volts = (math.sqrt(3.0) * design_len * current_a * pf) / (conductivity * sec)
        else:
            dv_volts = (2.0 * design_len * current_a * pf) / (conductivity * sec)
        dv_pct = (dv_volts / v_nom) * 100.0
        if iz >= current_a and dv_pct <= max_vdrop_pct:
            chosen_sec = sec
            chosen_iz = round(iz, 1)
            chosen_vdrop_pct = round(dv_pct, 3)
            break
    else:
        # Compute ΔV% at max 240 mm² if overloaded
        if ph == 3:
            dv_volts = (math.sqrt(3.0) * design_len * current_a * pf) / (conductivity * 240.0)
        else:
            dv_volts = (2.0 * design_len * current_a * pf) / (conductivity * 240.0)
        chosen_vdrop_pct = round((dv_volts / v_nom) * 100.0, 3)

    compliant = chosen_vdrop_pct <= max_vdrop_pct and chosen_iz >= current_a
    alerts = []
    if not compliant:
        alerts.append(
            f"Circuito eléctrico supera límites admisibles (ΔV={chosen_vdrop_pct:.2f}% > {max_vdrop_pct:.1f}% o Ib={current_a:.1f}A)."
        )

    res: dict[str, Any] = {
        "raw_length_m": round(raw_len, 2),
        "design_length_with_15pct_reserve_m": design_len,
        "phases": ph,
        "voltage_v": v_nom,
        "power_watts": power_watts,
        "power_factor": pf,
        "material": mat,
        "design_current_a": round(current_a, 2),
        "recommended_section_mm2": chosen_sec,
        "cable_ampacity_iz_a": chosen_iz,
        "voltage_drop_pct": chosen_vdrop_pct,
        "normative_compliant": compliant,
    }

    if draw_table_in_cad:
        res["cad_table"] = draw_cad_schedule_table(
            backend,
            title="CALCULO ELECTRICO REBT / IEC",
            headers=["PARAMETRO", "VALOR"],
            rows=[
                ["LONGITUD (+15%)", f"{design_len:.2f} m"],
                ["INTENSIDAD Ib", f"{current_a:.2f} A ({ph}F {v_nom:.0f}V)"],
                [f"SECCION {mat.upper()}", f"{chosen_sec:.1f} mm2 (Iz={chosen_iz:.0f}A)"],
                ["CAIDA TENSION", f"{chosen_vdrop_pct:.2f} %"],
                ["ESTADO", "CUMPLE" if compliant else "REVISAR"],
            ],
        )

    st.record_calculation(
        CalculationRecord(
            category="electrical",
            title="Cálculo Circuito Eléctrico",
            kpi_label=f"Sección {mat} / ΔV",
            kpi_value=f"{chosen_sec} mm² ({chosen_vdrop_pct:.2f}%)",
            compliant=compliant,
            alerts=alerts,
            data=res,
        )
    )
    return res


def calc_lighting_lux(
    backend: BackendInterface,
    room_area: float,
    target_lux: float = 500.0,
    lumen_per_fixture: float = 3600.0,
    maintenance_factor: float = 0.80,
    utilization_factor: float = 0.65,
    auto_place_in_cad: bool = False,
    room_bounds: tuple[float, float, float, float] | None = None,
    draw_table_in_cad: bool = False,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Compute required luminaires via the Lumen Method and optionally place the optimal matrix in CAD."""
    st = state or GLOBAL_STATE
    area = max(1.0, float(room_area))
    e_target = max(50.0, float(target_lux))
    flux = max(200.0, float(lumen_per_fixture))
    mf = max(0.4, min(1.0, float(maintenance_factor)))
    cu = max(0.3, min(0.95, float(utilization_factor)))

    raw_n = (e_target * area) / (flux * cu * mf)
    n_min = max(1, math.ceil(raw_n))

    # Determine balanced Nx x Ny grid
    if room_bounds:
        rx0, ry0, rx1, ry1 = room_bounds
        rw, rh = max(1.0, rx1 - rx0), max(1.0, ry1 - ry0)
    else:
        rw = math.sqrt(area * 1.35)
        rh = area / rw
        rx0, ry0, rx1, ry1 = 0.0, 0.0, rw, rh

    aspect = rw / rh
    cols = max(1, round(math.sqrt(n_min * aspect)))
    rows = max(1, math.ceil(n_min / cols))
    n_installed = cols * rows
    achieved_lux = round((n_installed * flux * cu * mf) / area, 1)

    placed_coords: list[list[float]] = []
    if auto_place_in_cad:
        dx = rw / cols
        dy = rh / rows
        for r in range(rows):
            for c in range(cols):
                px = rx0 + (c + 0.5) * dx
                py = ry0 + (r + 0.5) * dy
                backend.insert_block("LUMINAIRE_LED", (px, py), scale=1.0, layer="E-LITE")
                placed_coords.append([round(px, 3), round(py, 3)])

    res: dict[str, Any] = {
        "room_area_m2": round(area, 2),
        "target_lux": e_target,
        "achieved_average_lux": achieved_lux,
        "minimum_fixtures": n_min,
        "installed_grid": [cols, rows],
        "installed_fixtures": n_installed,
        "placed_coordinates": placed_coords,
    }
    if draw_table_in_cad:
        res["cad_table"] = draw_cad_schedule_table(
            backend,
            title="CALCULO LUMINOTECNICO",
            headers=["PARAMETRO", "RESULTADO"],
            rows=[
                ["SUPERFICIE", f"{area:.2f} m2"],
                ["ILUMINANCIA", f"{achieved_lux:.0f} lx (Obj {e_target:.0f})"],
                ["MATRIZ OPTIMA", f"{cols} x {rows} ({n_installed} uds)"],
            ],
        )

    st.record_calculation(
        CalculationRecord(
            category="lighting",
            title="Cálculo Luminotécnico",
            kpi_label="Luminarias / Lux Medio",
            kpi_value=f"{n_installed} uds · {achieved_lux:.0f} lx",
            compliant=achieved_lux >= e_target,
            data=res,
        )
    )
    return res


def calc_structural_beam(
    backend: BackendInterface,
    span_m: float,
    load_kn_m: float,
    support_type: str = "simply_supported",
    E_gpa: float = 210.0,
    I_cm4: float = 8356.0,
    draw_table_in_cad: bool = False,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Calculate maximum bending moment, shear force, and deflection check against L/300."""
    st = state or GLOBAL_STATE
    L = max(0.5, float(span_m))
    q = max(0.1, float(load_kn_m))
    sup = support_type.lower().strip()

    # Unit conversions: L_mm, q_N_mm (1 kN/m == 1 N/mm), E_MPa (1 GPa == 1000 N/mm²), I_mm4 (1 cm⁴ == 10,000 mm⁴)
    L_mm = L * 1000.0
    q_n_mm = q
    E_mpa = float(E_gpa) * 1000.0
    I_mm4 = float(I_cm4) * 10000.0

    if sup == "cantilever":
        m_max_knm = (q * L**2) / 2.0
        v_max_kn = q * L
        delta_max_mm = (q_n_mm * (L_mm**4)) / (8.0 * E_mpa * I_mm4)
    else:
        sup = "simply_supported"
        m_max_knm = (q * L**2) / 8.0
        v_max_kn = (q * L) / 2.0
        delta_max_mm = (5.0 * q_n_mm * (L_mm**4)) / (384.0 * E_mpa * I_mm4)

    delta_adm_mm = L_mm / 300.0
    utilization_pct = round((delta_max_mm / delta_adm_mm) * 100.0, 1)
    compliant = delta_max_mm <= delta_adm_mm

    alerts: list[str] = []
    if not compliant:
        alerts.append(
            f"Flecha excesiva en viga ({delta_max_mm:.2f} mm > admisible L/300 = {delta_adm_mm:.2f} mm). Incrementar inercia I."
        )

    res: dict[str, Any] = {
        "support_type": sup,
        "span_m": L,
        "load_kn_m": q,
        "E_gpa": E_gpa,
        "I_cm4": I_cm4,
        "max_bending_moment_knm": round(m_max_knm, 3),
        "max_shear_force_kn": round(v_max_kn, 3),
        "max_deflection_mm": round(delta_max_mm, 3),
        "admissible_deflection_L300_mm": round(delta_adm_mm, 3),
        "deflection_utilization_pct": utilization_pct,
        "sls_compliant": compliant,
    }
    if draw_table_in_cad:
        res["cad_table"] = draw_cad_schedule_table(
            backend,
            title="VERIFICACION VIGA ESTRUCTURAL",
            headers=["MAGNITUD", "VALOR"],
            rows=[
                ["APOYO / LUZ", f"{sup.upper()} ({L:.2f}m)"],
                ["MOMENTO Mmax", f"{m_max_knm:.2f} kN.m"],
                ["CORTANTE Vmax", f"{v_max_kn:.2f} kN"],
                ["FLECHA dmax", f"{delta_max_mm:.2f} / {delta_adm_mm:.2f} mm"],
                ["VERIFICACION L/300", "OK (CUMPLE)" if compliant else "FALLO ELS"],
            ],
        )

    st.record_calculation(
        CalculationRecord(
            category="structural",
            title="Verificación Viga ELS/ELU",
            kpi_label="Flecha Máx (L/300)",
            kpi_value=f"{delta_max_mm:.2f} mm ({utilization_pct}%)",
            compliant=compliant,
            alerts=alerts,
            data=res,
        )
    )
    return res


def calc_hvac_load(
    backend: BackendInterface,
    volume_m3: float,
    climate_zone: str = "mediterranean",
    insulation_level: str = "high",
    occupants: int = 4,
    draw_table_in_cad: bool = False,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Estimate thermal HVAC load in Watts, kW, BTU/h, and refrigeration tons."""
    st = state or GLOBAL_STATE
    vol = max(5.0, float(volume_m3))
    climate_factors = {
        "nordic": 28.0,
        "continental": 36.0,
        "mediterranean": 40.0,
        "tropical": 48.0,
        "arid": 52.0,
    }
    insulation_multipliers = {
        "passivhaus": 0.55,
        "high": 0.78,
        "standard": 1.0,
        "low": 1.35,
    }
    base_w_m3 = climate_factors.get(climate_zone.lower().strip(), 38.0)
    ins_mult = insulation_multipliers.get(insulation_level.lower().strip(), 1.0)

    envelope_w = vol * base_w_m3 * ins_mult
    occupant_w = max(0, int(occupants)) * 120.0
    safety_factor = 1.10
    total_w = round((envelope_w + occupant_w) * safety_factor, 1)
    total_kw = round(total_w / 1000.0, 2)
    btu_h = round(total_w * 3.41214, 0)
    tons = round(btu_h / 12000.0, 2)

    res: dict[str, Any] = {
        "volume_m3": vol,
        "climate_zone": climate_zone,
        "insulation_level": insulation_level,
        "occupants": occupants,
        "total_load_watts": total_w,
        "total_load_kw": total_kw,
        "total_load_btu_h": btu_h,
        "refrigeration_tons": tons,
    }
    if draw_table_in_cad:
        res["cad_table"] = draw_cad_schedule_table(
            backend,
            title="CARGA TERMICA CLIMATIZACION",
            headers=["CONCEPTO", "VALOR"],
            rows=[
                ["VOLUMEN / OCUP.", f"{vol:.1f} m3 / {occupants} pax"],
                ["POTENCIA TERMICA", f"{total_kw:.2f} kW ({total_w:.0f} W)"],
                ["CAPACIDAD BTU/h", f"{btu_h:,.0f} BTU/h ({tons} TR)"],
            ],
        )

    st.record_calculation(
        CalculationRecord(
            category="hvac",
            title="Carga Térmica HVAC",
            kpi_label="Potencia Climatización",
            kpi_value=f"{total_kw:.2f} kW ({btu_h:,.0f} BTU/h)",
            compliant=True,
            data=res,
        )
    )
    return res


COMMERCIAL_PIPE_DN_MM: list[int] = [15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300]


def calc_hydraulic_pipe(
    backend: BackendInterface,
    flow_l_s: float,
    max_velocity_m_s: float = 1.5,
    draw_table_in_cad: bool = False,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Compute minimum internal diameter and select commercial nominal pipe DN for a hydraulic flow rate."""
    st = state or GLOBAL_STATE
    q_ls = max(0.05, float(flow_l_s))
    v_max = max(0.3, float(max_velocity_m_s))
    q_m3s = q_ls / 1000.0

    d_min_m = math.sqrt((4.0 * q_m3s) / (math.pi * v_max))
    d_min_mm = round(d_min_m * 1000.0, 2)

    chosen_dn = COMMERCIAL_PIPE_DN_MM[-1]
    for dn in COMMERCIAL_PIPE_DN_MM:
        if dn >= d_min_mm:
            chosen_dn = dn
            break

    area_real = math.pi * ((chosen_dn / 1000.0) * 0.5) ** 2
    v_real = round(q_m3s / area_real, 3)
    compliant = v_real <= v_max

    res: dict[str, Any] = {
        "flow_l_s": q_ls,
        "max_velocity_m_s": v_max,
        "minimum_internal_diameter_mm": d_min_mm,
        "recommended_commercial_dn_mm": f"DN{chosen_dn}",
        "commercial_inner_mm": chosen_dn,
        "actual_velocity_m_s": v_real,
        "velocity_compliant": compliant,
    }
    if draw_table_in_cad:
        res["cad_table"] = draw_cad_schedule_table(
            backend,
            title="DIMENSIONADO HIDRAULICO",
            headers=["PARAMETRO", "VALOR"],
            rows=[
                ["CAUDAL PUNTA", f"{q_ls:.2f} L/s"],
                ["DIAMETRO MINIMO", f"{d_min_mm:.2f} mm"],
                ["DIAMETRO COMERCIAL", f"DN{chosen_dn} (v={v_real:.2f} m/s)"],
            ],
        )

    st.record_calculation(
        CalculationRecord(
            category="hydraulic",
            title="Tubería Hidráulica",
            kpi_label="Diámetro Comercial",
            kpi_value=f"DN{chosen_dn} ({v_real:.2f} m/s)",
            compliant=compliant,
            data=res,
        )
    )
    return res


def audit_drawing_intelligence(
    backend: BackendInterface,
    mark_issues_in_cad: bool = False,
    state: CADFlowSessionState | None = None,
) -> dict[str, Any]:
    """Intelligent CAD diagnostic inspector: checks zero-length segments, open wall polylines, Layer 0 leaks, and text collisions."""
    st = state or GLOBAL_STATE
    doc = backend.export_ezdxf_doc()
    msp = doc.modelspace()

    zero_length_count = 0
    open_wall_polys: list[tuple[float, float]] = []
    layer0_entities = 0
    text_positions: list[tuple[float, float, str]] = []

    for ent in msp:
        lname = ent.dxf.get("layer", "0")
        dtype = ent.dxftype()
        if lname == "0":
            layer0_entities += 1

        if dtype == "LINE":
            s, e = ent.dxf.start, ent.dxf.end
            if math.hypot(e.x - s.x, e.y - s.y) < 1e-4:
                zero_length_count += 1
        elif dtype == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
            if lname == "A-WALL" and not ent.closed and len(pts) >= 3:
                if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 0.02:
                    open_wall_polys.append(pts[0])
        elif dtype == "TEXT":
            ins = ent.dxf.get("insert", None)
            if ins is not None:
                text_positions.append((float(ins.x), float(ins.y), str(ent.dxf.get("text", ""))))

    text_collisions = 0
    for i in range(len(text_positions)):
        for j in range(i + 1, len(text_positions)):
            d_txt = math.hypot(text_positions[i][0] - text_positions[j][0], text_positions[i][1] - text_positions[j][1])
            if d_txt < 0.08:
                text_collisions += 1

    if mark_issues_in_cad:
        for px, py in open_wall_polys[:10]:
            backend.draw_circle((px, py), 0.35, layer="X-DIAG")
            backend.add_text("OPEN WALL", (px + 0.4, py), height=0.14, layer="X-DIAG")

    deductions = (zero_length_count * 5) + (len(open_wall_polys) * 10) + min(20, layer0_entities * 2) + (text_collisions * 8)
    health_score = max(0, 100 - deductions)
    alerts: list[str] = []
    if open_wall_polys:
        alerts.append(f"{len(open_wall_polys)} polilíneas en A-WALL están abiertas.")
    if layer0_entities > 0:
        alerts.append(f"{layer0_entities} entidades alojadas en capa genérica '0'.")
    if text_collisions > 0:
        alerts.append(f"{text_collisions} posibles solapamientos de texto detectados.")

    res = {
        "health_score_100": health_score,
        "zero_length_lines": zero_length_count,
        "open_wall_polylines": len(open_wall_polys),
        "layer_0_unclassified": layer0_entities,
        "text_collisions": text_collisions,
        "recommendations": alerts or ["Plano limpio bajo estándares Swiss Technical Precision."],
    }
    st.record_calculation(
        CalculationRecord(
            category="diagnostics",
            title="Auditoría Inteligente CAD",
            kpi_label="CAD Health Score",
            kpi_value=f"{health_score}/100",
            compliant=health_score >= 80,
            alerts=alerts,
            data=res,
        )
    )
    return res
