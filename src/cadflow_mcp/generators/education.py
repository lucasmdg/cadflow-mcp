"""Technical CAD Exercise Sheet Generator & Geometric Auto-Grader (/10 rubric)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cadflow_mcp.backends.base import BackendInterface
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.generators.architecture import (
    generate_floorplan_module,
    generate_title_block,
)
from cadflow_mcp.generators.engineering import (
    generate_mep_routing,
    generate_spur_gear,
    generate_truss,
)
from cadflow_mcp.models import LayerSpec, build_standard_layers


def generate_cad_exercise(
    backend: BackendInterface,
    discipline: str = "arquitectura",
    difficulty: str = "intermedio",
    include_solution_layer: bool = True,
) -> dict[str, Any]:
    """Generate a complete CAD exam/exercise sheet with title block, MText instructions, base geometry, and hidden locked X-SOLU layer."""
    disc = discipline.lower().strip()
    diff = difficulty.lower().strip()

    for spec in build_standard_layers("SWISS_MINIMAL"):
        backend.ensure_layer(spec)

    # Create A3 scaled technical sheet
    scale_factor = 0.065 if disc != "mecanica" else 0.42
    tb = generate_title_block(
        backend,
        project=f"LAMINA PRACTICA // {disc.upper()}",
        client="DEPARTAMENTO DE EXPRESION GRAFICA",
        author="CADFLOW ACADEMIC ENGINE",
        discipline=f"NIVEL {diff.upper()}",
        scale="1:50" if disc != "mecanica" else "1:1",
        sheet_number=f"EX-{disc[:3].upper()}-01",
        paper_size="A3",
        origin=(0.0, 0.0),
        drawing_scale_factor=scale_factor,
    )
    cx0, cy0, cx1, cy1 = tb["usable_canvas"]
    cw, ch = cx1 - cx0, cy1 - cy0

    # Technical problem statement box (top-left of sheet)
    statement_map = {
        "arquitectura": (
            "ENUNCIADO TECNICO [ARQUITECTURA]:\\P"
            "1. Completar la distribucion interior de vivienda minimalista de 10.00 x 7.20 m.\\P"
            "2. Respetar espesor de fachada de 0.28 m (capa A-WALL) y carpinterias 90deg (A-DOOR).\\P"
            "3. Acotar perimetro exterior encadenado en capa A-DIMS."
        ),
        "mecanica": (
            "ENUNCIADO TECNICO [INGENIERIA MECANICA]:\\P"
            "1. Trazar rueda dentada recta ISO 53 de modulo m=3.5 mm, Z=20 dientes, alpha=20deg.\\P"
            "2. Incluir diametro primitivo en S-GRID y chavetero DIN 6885 sobre eje de d=20 mm.\\P"
            "3. Acotar diametro exterior en capa A-DIMS."
        ),
        "estructuras": (
            "ENUNCIADO TECNICO [ESTRUCTURAS]:\\P"
            "1. Modelar cercha tipo PRATT de luz L=12.00 m, canto H=2.00 m y 6 paneles.\\P"
            "2. Numerar nudos y representar apoyos fijo/movil.\\P"
            "3. Verificar esbeltez y longitud total de barras en S-COLS."
        ),
        "instalaciones": (
            "ENUNCIADO TECNICO [INSTALACIONES MEP]:\\P"
            "1. Trazar conducto principal de climatizacion M-HVAC (ancho 0.35 m) entre los puntos base.\\P"
            "2. Mantener ortogonalidad estricta e indicar sentido de flujo.\\P"
            "3. Completar cuadro resumen de longitud real."
        ),
    }
    statement_text = statement_map.get(disc, statement_map["arquitectura"])
    backend.add_mtext(
        statement_text,
        position=(cx0 + cw * 0.03, cy1 - ch * 0.04),
        width=cw * 0.88,
        char_height=max(0.18, ch * 0.018),
        layer="T-NOTE",
    )

    # Starter reference crosshairs & datum origin
    gx, gy = cx0 + cw * 0.14, cy0 + ch * 0.12
    backend.insert_block("ELEV_DATUM", (gx, gy), scale=max(0.8, cw * 0.025), layer="S-GRID")
    backend.add_text("DATUM (0,0)", (gx, gy - ch * 0.04), height=max(0.15, ch * 0.015), layer="A-DIMS", align="CENTER")

    # Generate solution on temporary DxfBackend and copy all solution entities onto locked hidden X-SOLU
    sol_summary: dict[str, Any] = {}
    if include_solution_layer:
        sol_backend = DxfBackend()
        if disc == "mecanica":
            sol_summary = generate_spur_gear(
                sol_backend,
                module=3.5,
                teeth=20,
                pressure_angle=20.0,
                bore_diameter=20.0,
                origin=(gx + cw * 0.35, gy + ch * 0.34),
            )
        elif disc == "estructuras":
            sol_summary = generate_truss(
                sol_backend,
                truss_type="pratt",
                span=12.0,
                height=2.0,
                panels=6,
                origin=(gx, gy + ch * 0.16),
            )
        elif disc == "instalaciones":
            sol_summary = generate_mep_routing(
                sol_backend,
                waypoints=[(gx, gy + 1.0), (gx + 6.0, gy + 1.0), (gx + 6.0, gy + 5.5), (gx + 12.5, gy + 5.5)],
                system="hvac",
                pipe_or_tray_width=0.35,
            )
        else:
            sol_summary = generate_floorplan_module(
                sol_backend,
                width=10.0,
                depth=7.2,
                origin=(gx, gy),
                include_furniture=False,
            )

        # Transfer solution polylines/lines/circles/arcs onto X-SOLU
        sol_count = 0
        for raw_ent in sol_backend.msp:
            ent: Any = raw_ent
            dtype = ent.dxftype()
            if dtype == "LINE":
                s, e = ent.dxf.start, ent.dxf.end
                backend.draw_line((s.x, s.y), (e.x, e.y), layer="X-SOLU")
                sol_count += 1
            elif dtype == "LWPOLYLINE":
                pts = [(p[0], p[1]) for p in ent.get_points("xy")]
                backend.draw_lwpolyline(pts, closed=ent.closed, layer="X-SOLU")
                sol_count += 1
            elif dtype == "CIRCLE":
                c = ent.dxf.center
                backend.draw_circle((c.x, c.y), float(ent.dxf.radius), layer="X-SOLU")
                sol_count += 1
            elif dtype == "ARC":
                c = ent.dxf.center
                backend.draw_arc(
                    (c.x, c.y),
                    float(ent.dxf.radius),
                    float(ent.dxf.start_angle),
                    float(ent.dxf.end_angle),
                    layer="X-SOLU",
                )
                sol_count += 1

        # Re-enforce locked & hidden state on X-SOLU
        backend.ensure_layer(
            LayerSpec(
                name="X-SOLU",
                color_index=3,
                true_color_rgb=(16, 185, 129),
                locked=True,
                visible=False,
                plottable=False,
                description="Locked hidden solution layer",
            )
        )
        sol_summary["solution_entities_embedded"] = sol_count

    return {
        "discipline": disc,
        "difficulty": diff,
        "sheet": tb["sheet_number"],
        "solution_layer": "X-SOLU" if include_solution_layer else None,
        "solution_locked_and_hidden": include_solution_layer,
        "solution_metrics": sol_summary,
    }


def grade_cad_exercise(
    student_dxf_path: str | Path,
    solution_dxf_path: str | Path,
    tolerance: float = 0.05,
) -> dict[str, Any]:
    """Geometrically evaluate a student's DXF against a reference solution DXF on a 0–10 rubric."""
    stu = DxfBackend()
    sol = DxfBackend()
    stu.load_dxf(student_dxf_path)
    sol.load_dxf(solution_dxf_path)

    stu_stats = stu.get_drawing_stats()
    sol_stats = sol.get_drawing_stats()

    stu_lengths = stu.get_linear_lengths_by_layer()
    sol_lengths = sol.get_linear_lengths_by_layer()

    # Exclude sheet frame / hidden solution helper if comparing full exercise
    ignore_layers = {"T-TITLE", "X-CALC", "X-DIAG"}
    sol_Active = {k: v for k, v in sol_lengths.items() if k not in ignore_layers}
    stu_Active = {k: v for k, v in stu_lengths.items() if k not in ignore_layers}

    sol_total_len = sum(sol_Active.values()) or 1.0
    stu_total_len = sum(stu_Active.values())

    errors: list[str] = []

    # 1. Layer compliance (2.5 pts)
    expected_layers = {k for k, v in sol_stats["entities_by_layer"].items() if v > 0 and k not in ignore_layers and k != "X-SOLU"}
    present_layers = {k for k, v in stu_stats["entities_by_layer"].items() if v > 0}
    if expected_layers:
        missing_layers = sorted(expected_layers - present_layers)
        layer_ratio = max(0.0, 1.0 - len(missing_layers) / len(expected_layers))
        if missing_layers:
            errors.append(f"Capas requeridas ausentes o vacias: {', '.join(missing_layers)}.")
    else:
        layer_ratio = 1.0 if stu_stats["entity_count"] > 0 else 0.0

    # Check Layer 0 misuse
    layer0_count = stu_stats["entities_by_layer"].get("0", 0)
    if layer0_count > 3:
        layer_ratio = max(0.0, layer_ratio - 0.15)
        errors.append(f"Se detectaron {layer0_count} entidades sin clasificar en la capa '0'.")
    pts_layers = round(2.5 * layer_ratio, 2)

    # 2. Linear geometry accuracy (3.5 pts)
    rel_len_err = abs(stu_total_len - sol_total_len) / sol_total_len
    if rel_len_err <= tolerance:
        geom_ratio = 1.0
    else:
        geom_ratio = max(0.0, 1.0 - (rel_len_err - tolerance) * 1.4)
        errors.append(
            f"Desviacion geometrica lineal del {rel_len_err*100:.1f}% (alumno: {stu_total_len:.2f}u vs solucion: {sol_total_len:.2f}u)."
        )
    pts_geom = round(3.5 * geom_ratio, 2)

    # 3. Closed areas & spatial accuracy (2.5 pts)
    sol_area = float(sol_stats["closed_polylines_area"])
    stu_area = float(stu_stats["closed_polylines_area"])
    if sol_area > 0.01:
        area_err = abs(stu_area - sol_area) / sol_area
        if area_err <= tolerance:
            area_ratio = 1.0
        else:
            area_ratio = max(0.0, 1.0 - (area_err - tolerance) * 1.5)
            errors.append(
                f"Superficie cerrada difiere en {area_err*100:.1f}% ({stu_area:.2f} m2 vs {sol_area:.2f} m2 esperados)."
            )
    else:
        area_ratio = geom_ratio
    pts_area = round(2.5 * area_ratio, 2)

    # 4. Dimensioning & technical annotations (1.5 pts)
    sol_dims = sol_stats["entities_by_type"].get("DIMENSION", 0)
    stu_dims = stu_stats["entities_by_type"].get("DIMENSION", 0)
    if sol_dims > 0:
        dim_ratio = min(1.0, stu_dims / sol_dims)
        if stu_dims < sol_dims:
            errors.append(f"Acotacion incompleta: {stu_dims} cotas frente a {sol_dims} requeridas.")
    else:
        dim_ratio = 1.0 if stu_stats["entity_count"] > 0 else 0.0
    pts_dims = round(1.5 * dim_ratio, 2)

    total_score = round(min(10.0, pts_layers + pts_geom + pts_area + pts_dims), 2)
    grade_label = (
        "SOBRESALIENTE"
        if total_score >= 9.0
        else "NOTABLE"
        if total_score >= 7.0
        else "APROBADO"
        if total_score >= 5.0
        else "SUSPENSO"
    )

    return {
        "score_10": total_score,
        "qualification": grade_label,
        "passed": total_score >= 5.0,
        "tolerance_used": tolerance,
        "rubric_breakdown": {
            "layers_normative_2_5": pts_layers,
            "linear_geometry_3_5": pts_geom,
            "closed_areas_2_5": pts_area,
            "dimensions_1_5": pts_dims,
        },
        "errors": errors,
    }
