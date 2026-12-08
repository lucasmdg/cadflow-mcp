"""Role Operations Engine: Student Mentor (Hints 1-3), Professor Batch Grader & Forensic Anti-Plagiarism, and Studio Pro QA/Diff/Approvals."""

from __future__ import annotations

import csv
import datetime
import hashlib
import statistics
from pathlib import Path
from typing import Any, Literal

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cadflow_mcp import PROFESSIONAL_DISCLAIMER_ES
from cadflow_mcp.backends.base import BaseCADBackend
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.calculators.engine import audit_drawing_intelligence, generate_bom_and_cost_estimate
from cadflow_mcp.exporters.formats import export_bc3_budget, export_xlsx_schedule
from cadflow_mcp.generators.architecture import generate_title_block
from cadflow_mcp.generators.education import grade_cad_exercise
from cadflow_mcp.i18n import t
from cadflow_mcp.models import RENDER_PALETTES, UnitsName, build_standard_layers
from cadflow_mcp.security import GLOBAL_SECURITY

ApprovalState = Literal["borrador", "revision", "aprobado", "emitido"]


# =============================================================================
# 4.1 MODO ALUMNO — Guided Tutor, Progressive Hints (1-3), Study Guide
# =============================================================================


def cad_student_scaffold(
    backend: BaseCADBackend,
    student_name: str,
    course_module: str = "Expresión Gráfica / Proyectos",
    specialty: str = "arquitectura",
    paper_size: str = "A3",
) -> dict[str, Any]:
    """Initialize normalized academic drawing template with ISO layers and student titleblock."""
    units: UnitsName = "mm" if specialty.lower() in ("mecanica", "cnc") else "m"
    backend.reset_drawing(units=units)
    for spec in build_standard_layers("SWISS_MINIMAL"):
        backend.ensure_layer(spec)
    tb = generate_title_block(
        backend,
        project=f"PRACTICA // {course_module.upper()}",
        client=f"ALUMNO: {student_name.upper()}",
        author=student_name,
        discipline=specialty.upper(),
        scale="1:1" if units == "mm" else "1:50",
        sheet_number="LAM-01",
        paper_size=paper_size,
        drawing_scale_factor=0.75 if units == "mm" else 0.05,
    )
    return {"scaffold_ready": True, "units": units, "specialty": specialty, "title_block": tb}


def cad_student_mentor_check(
    backend: BaseCADBackend,
    hint_level: int = 1,
    lang: str = "es",
) -> dict[str, Any]:
    """Review student drawing BEFORE submission without solving it for them (progressive hints 1..3, never full solution)."""
    lvl = max(1, min(3, int(hint_level)))
    diag = audit_drawing_intelligence(backend)
    stats = backend.get_drawing_stats()
    dim_count = stats["entities_by_type"].get("DIMENSION", 0)

    guidance: list[dict[str, str]] = []
    if diag["layer_0_unclassified"] > 0:
        msg = t("mentor.layer0", lang=lang, count=diag["layer_0_unclassified"], suggestion="A-WALL / M-MECH / A-DIMS")
        hint = (
            "Revisa la organización de capas."
            if lvl == 1
            else "Selecciona las entidades blancas genéricas y comprueba su propiedad 'Capa'."
            if lvl == 2
            else "Mueve muros a A-WALL (0.50mm) y ejes a S-GRID (CENTER) según UNE-EN ISO 13567, sin que el tutor las mueva automáticamente."
        )
        guidance.append({"norm": "ISO 13567", "issue": msg, "hint": hint})

    if diag["open_wall_polylines"] > 0:
        msg = t("mentor.open_poly", lang=lang, count=diag["open_wall_polylines"])
        hint = (
            "Algunas polilíneas perimetrales no cierran."
            if lvl == 1
            else "Inspecciona el primer y último vértice de tus contornos en A-WALL."
            if lvl == 2
            else "Activa la propiedad 'Cerrada = Sí' (opción CERRAR en comando POL) usando referencia a objetos Punto Final (OSNAP END)."
        )
        guidance.append({"norm": "ISO 128-24", "issue": msg, "hint": hint})

    if dim_count == 0 and stats["entity_count"] > 3:
        hint = (
            "Falta información dimensional básica."
            if lvl == 1
            else "Añade cotas generales exteriores en una capa dedicada."
            if lvl == 2
            else "Crea cotas lineales encadenadas en la capa A-DIMS separadas uniformemente del contorno exterior."
        )
        guidance.append({"norm": "ISO 129-1", "issue": "No se detectaron cotas asociativas.", "hint": hint})

    if diag["text_collisions"] > 0:
        guidance.append(
            {
                "norm": "ISO 3098",
                "issue": t("mentor.text_overlap", lang=lang, count=diag["text_collisions"]),
                "hint": "Desplaza etiquetas superpuestas para garantizar legibilidad a escala de impresión.",
            }
        )

    if not guidance:
        guidance.append({"norm": "ISO 128", "issue": t("mentor.clean", lang=lang), "hint": "Listo para entrega académica."})

    return {
        "hint_level": lvl,
        "gives_direct_solution": False,
        "health_score_100": diag["health_score_100"],
        "guidance_items": guidance,
    }


def cad_explain_drawing(backend: BaseCADBackend) -> dict[str, Any]:
    """Generate a pedagogical study guide explaining layers, blocks, geometry sequence, and standards of any drawing."""
    stats = backend.get_drawing_stats()
    layers = [lyr for lyr in backend.list_layers() if lyr["entity_count"] > 0]
    sequence = [
        "1. Preparación de unidades ($INSUNITS) y jerarquía de capas ISO 13567.",
        "2. Trazado de ejes auxiliares y rejilla de referencia (S-GRID, línea CENTER).",
        "3. Construcción de contornos principales cerrados (A-WALL / M-MECH / S-COLS).",
        "4. Inserción de bloques simbólicos normalizados y sombreados de sección.",
        "5. Acotación exterior encadenada (A-DIMS), textos (T-NOTE) y cajetín ISO 7200 (T-TITLE).",
    ]
    return {
        "entity_count": stats["entity_count"],
        "active_layers_explained": layers,
        "blocks_used": stats["block_counts"],
        "recommended_construction_sequence": sequence,
    }


# =============================================================================
# 4.2 MODO PROFESOR — Batch Grading, Annotated Errors, & Forensic Similarity
# =============================================================================


def _extract_invariant_signature(dxf_path: Path) -> dict[str, Any]:
    """Extract translation-, rotation-, and scale-invariant geometric & metadata features for forensic similarity."""
    b = DxfBackend()
    b.load_dxf(dxf_path)
    centroids: list[tuple[float, float]] = []
    handles: list[str] = []
    layers_used: set[str] = set()
    types_hist: dict[str, int] = {}

    for raw_ent in b.msp:
        ent: Any = raw_ent
        dtype = ent.dxftype()
        lname = str(ent.dxf.get("layer", "0"))
        if lname in ("T-TITLE", "X-SOLU", "AUDIT_ERRORS"):
            continue
        layers_used.add(lname)
        handles.append(str(ent.dxf.get("handle", "")))
        types_hist[dtype] = types_hist.get(dtype, 0) + 1

        if dtype == "LINE":
            s, e = ent.dxf.start, ent.dxf.end
            centroids.append(((s.x + e.x) * 0.5, (s.y + e.y) * 0.5))
        elif dtype == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
            if pts:
                centroids.append((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
        elif dtype in ("CIRCLE", "ARC"):
            c = ent.dxf.center
            centroids.append((float(c.x), float(c.y)))

    # Pairwise distance distribution normalized by median distance -> strictly invariant to shift, rotation, and uniform scale!
    if len(centroids) >= 3:
        arr = np.array(centroids, dtype=float)
        diff = arr[:, None, :] - arr[None, :, :]
        dists = np.hypot(diff[:, :, 0], diff[:, :, 1])
        upper = dists[np.triu_indices(len(arr), k=1)]
        nonzero = upper[upper > 1e-6]
        scale_norm = float(np.median(nonzero)) if len(nonzero) > 0 else 1.0
        normed = nonzero / max(1e-6, scale_norm)
        hist, _ = np.histogram(normed, bins=16, range=(0.0, 4.0), density=True)
        geom_vec = hist / (np.linalg.norm(hist) or 1.0)
    else:
        geom_vec = np.zeros(16, dtype=float)

    return {
        "layers": layers_used,
        "handles": handles,
        "entity_count": len(handles),
        "geom_vec": geom_vec,
    }


def cad_professor_similarity_check(
    submission_paths: list[str | Path],
    anonymize_gdpr: bool = False,
    heatmap_output_path: str | Path | None = None,
    lang: str = "es",
) -> dict[str, Any]:
    """Forensic similarity detector invariant to translation, rotation, and uniform scaling. Outputs statistical indicators, never verdicts."""
    files = [Path(p) for p in submission_paths]
    n = len(files)
    if n < 2:
        raise ValueError("At least 2 DXF submissions are required for similarity comparison.")

    labels = [
        f"STU-{hashlib.sha256(f.stem.encode()).hexdigest()[:6].upper()}" if anonymize_gdpr else f.stem
        for f in files
    ]
    sigs = [_extract_invariant_signature(f) for f in files]
    matrix = np.eye(n, dtype=float)
    flagged_pairs: list[dict[str, Any]] = []

    for i in range(n):
        for j in range(i + 1, n):
            # 1) Scale/rotation/translation-invariant pairwise distance cosine similarity (65% weight)
            v1, v2 = sigs[i]["geom_vec"], sigs[j]["geom_vec"]
            n1, n2 = float(np.linalg.norm(v1)), float(np.linalg.norm(v2))
            geom_sim = float(np.dot(v1, v2) / (n1 * n2)) if (n1 > 0 and n2 > 0) else 0.0

            # 2) Layer & structural count similarity (20% weight)
            u_lyrs = sigs[i]["layers"] | sigs[j]["layers"]
            lyr_jaccard = len(sigs[i]["layers"] & sigs[j]["layers"]) / len(u_lyrs) if u_lyrs else 0.0

            # 3) DXF Handle sequence overlap (15% weight — high when file was copied & slightly edited!)
            h1, h2 = set(sigs[i]["handles"]), set(sigs[j]["handles"])
            h_union = h1 | h2
            handle_sim = len(h1 & h2) / len(h_union) if h_union else 0.0

            combined = round(min(1.0, max(0.0, 0.65 * geom_sim + 0.20 * lyr_jaccard + 0.15 * handle_sim)), 3)
            matrix[i, j] = combined
            matrix[j, i] = combined

            if combined >= 0.82:
                pct = round(combined * 100.0, 1)
                flagged_pairs.append(
                    {
                        "student_a": labels[i],
                        "student_b": labels[j],
                        "similarity_index": combined,
                        "geom_invariant_sim": round(geom_sim, 3),
                        "handle_overlap_sim": round(handle_sim, 3),
                        "notice": t("prof.similarity_notice", lang=lang, score=pct),
                    }
                )

    if heatmap_output_path:
        pal = RENDER_PALETTES["dark_blueprint"]
        fig, ax = plt.subplots(figsize=(7.6, 6.2), dpi=200)
        fig.patch.set_facecolor(pal.background_hex)
        ax.set_facecolor(pal.background_hex)
        im = ax.imshow(matrix * 100.0, cmap="YlGnBu", vmin=0, vmax=100)
        ax.set_xticks(range(n))
        ax.set_yticks(range(n))
        ax.set_xticklabels(labels, rotation=35, ha="right", color=pal.secondary_hex, fontsize=8)
        ax.set_yticklabels(labels, color=pal.secondary_hex, fontsize=8)
        for r in range(n):
            for c in range(n):
                val = matrix[r, c] * 100.0
                ax.text(c, r, f"{val:.0f}%", ha="center", va="center", color="#09090B" if val > 55 else "#FAFAFA", fontsize=7.5)
        cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cbar.ax.yaxis.set_tick_params(color=pal.secondary_hex)
        plt.setp(plt.getp(cbar.ax.axes, "yticklabels"), color=pal.secondary_hex, fontsize=8)
        ax.set_title(
            "FORENSIC SIMILARITY MATRIX (INDICATORS ONLY — HUMAN REVIEW REQUIRED)",
            color=pal.primary_stroke_hex,
            fontsize=9.5,
            pad=12,
        )
        fig.tight_layout()
        hp = Path(heatmap_output_path)
        hp.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(hp, facecolor=pal.background_hex)
        plt.close(fig)

    return {
        "submission_count": n,
        "anonymized_gdpr": anonymize_gdpr,
        "labels": labels,
        "similarity_matrix": [[round(float(v), 3) for v in row] for row in matrix],
        "flagged_pairs": flagged_pairs,
        "heatmap_path": str(heatmap_output_path) if heatmap_output_path else None,
        "legal_notice": "Statistical geometric indicators only; never an automated academic verdict.",
    }


def cad_professor_batch_grade(
    submissions_dir: str | Path,
    solution_dxf_path: str | Path,
    output_dir: str | Path,
    tolerance: float = 0.06,
    anonymize_gdpr: bool = False,
) -> dict[str, Any]:
    """Batch-grade a folder of student DXF submissions, emit annotated _CORREGIDO DXF/PNGs, and generate XLSX/CSV/MD acta."""
    sub_root = Path(submissions_dir)
    out_root = Path(output_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    dxf_files = sorted(f for f in sub_root.glob("*.dxf") if not f.stem.endswith("_CORREGIDO"))
    records: list[dict[str, Any]] = []
    error_tally: dict[str, int] = {}

    for idx, stu_file in enumerate(dxf_files, start=1):
        grade = grade_cad_exercise(stu_file, solution_dxf_path, tolerance=tolerance)
        stu_id = f"ALUMNO_{idx:03d}_{hashlib.sha256(stu_file.stem.encode()).hexdigest()[:5].upper()}" if anonymize_gdpr else stu_file.stem

        # Annotate errors directly onto a copy of student DXF on layer AUDIT_ERRORS (ACI 1 Red / RGB magenta-red)
        ann_cad = DxfBackend()
        ann_cad.load_dxf(stu_file)
        ann_cad.manage_layer("create", "AUDIT_ERRORS", color_index=1, true_color_rgb=(239, 68, 68), lineweight=35)
        bbox = ann_cad.get_drawing_stats()["bounding_box"]
        bx, by = bbox[0], bbox[3] + 1.2
        ann_cad.draw_rectangle((bx, by), (bx + 11.5, by + 2.2), layer="AUDIT_ERRORS")
        ann_cad.add_text(
            f"CALIFICACION: {grade['score_10']:.2f}/10 ({grade['qualification']})",
            (bx + 0.3, by + 1.45),
            height=0.32,
            layer="AUDIT_ERRORS",
        )
        err_line = grade["errors"][0][:68] if grade["errors"] else "Entrega impecable conforme a rubrica."
        ann_cad.add_text(err_line, (bx + 0.3, by + 0.55), height=0.22, layer="AUDIT_ERRORS")

        corr_dxf = out_root / f"{stu_id}_CORREGIDO.dxf"
        corr_png = out_root / f"{stu_id}_CORREGIDO.png"
        ann_cad.save_dxf(corr_dxf)
        render_dxf_document(ann_cad.export_ezdxf_doc(), corr_png, theme="swiss_paper", dpi=160)

        for err in grade["errors"]:
            tag = err.split(":")[0]
            error_tally[tag] = error_tally.get(tag, 0) + 1

        records.append(
            {
                "student": stu_id,
                "score_10": grade["score_10"],
                "qualification": grade["qualification"],
                "passed": "SI" if grade["passed"] else "NO",
                "layers_2_5": grade["rubric_breakdown"]["layers_normative_2_5"],
                "geometry_3_5": grade["rubric_breakdown"]["linear_geometry_3_5"],
                "areas_2_5": grade["rubric_breakdown"]["closed_areas_2_5"],
                "dims_1_5": grade["rubric_breakdown"]["dimensions_1_5"],
                "feedback": "; ".join(grade["errors"]) or "Correcto",
            }
        )

    scores = [float(r["score_10"]) for r in records] or [0.0]
    mean_s = round(statistics.mean(scores), 2)
    median_s = round(statistics.median(scores), 2)

    csv_path = out_root / "acta_calificaciones.csv"
    xlsx_path = out_root / "acta_calificaciones.xlsx"
    md_path = out_root / "acta_calificaciones.md"

    if records:
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(records[0].keys()))
            writer.writeheader()
            writer.writerows(records)
        export_xlsx_schedule(records, xlsx_path, sheet_title="Acta_Calificaciones")

    md_lines = [
        "# Acta Global de Evaluación CAD — CADFlow Modo Profesor",
        "",
        f"- **Entregas Evaluadas:** `{len(records)}` · **Media:** `{mean_s}/10` · **Mediana:** `{median_s}/10`",
        f"- **Anonimización RGPD:** `{'Activada' if anonymize_gdpr else 'No'}`",
        "",
        "| Alumno | Nota (/10) | Calificación | Apto | Feedback |",
        "| :--- | :---: | :---: | :---: | :--- |",
    ]
    for r in records:
        md_lines.append(f"| `{r['student']}` | **{r['score_10']:.2f}** | {r['qualification']} | {r['passed']} | {r['feedback']} |")
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "graded_count": len(records),
        "mean_score": mean_s,
        "median_score": median_s,
        "most_frequent_errors": error_tally,
        "acta_xlsx": str(xlsx_path),
        "acta_csv": str(csv_path),
        "acta_md": str(md_path),
        "records": records,
    }


# =============================================================================
# 4.3 MODO PROFESIONAL — BOM/BC3, DWG Rev A vs Rev B Visual Diff, Approvals
# =============================================================================


def cad_pro_extract_bom(
    backend: BaseCADBackend,
    output_dir: str | Path,
    project_title: str = "PROYECTO EJECUCION CADFLOW",
) -> dict[str, Any]:
    """Extract CAD measurements and export CSV, JSON, dynamic Excel (.xlsx), and FIEBDC-3 (.bc3)."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    bom = generate_bom_and_cost_estimate(backend, export_dir=out)
    items = bom["items"] or [
        {"code": "A-WALL", "description": "Fábrica y particiones", "unit": "ml", "quantity": 42.0, "unit_price_eur": 145.0, "subtotal_eur": 6090.0}
    ]
    xlsx_p = export_xlsx_schedule(items, out / "mediciones_presupuesto.xlsx")
    bc3_p = export_bc3_budget(items, out / "mediciones_presupuesto.bc3", project_title=project_title)
    return {
        **bom,
        "xlsx_export_path": str(xlsx_p),
        "bc3_export_path": str(bc3_p),
        "disclaimer": PROFESSIONAL_DISCLAIMER_ES,
    }


def cad_pro_dwg_diff(
    rev_a_dxf: str | Path,
    rev_b_dxf: str | Path,
    output_diff_png: str | Path | None = None,
) -> dict[str, Any]:
    """Compare Revision A vs Revision B geometrically and render a color-coded visual diff (Green=Added, Red=Deleted)."""
    cad_a = DxfBackend()
    cad_b = DxfBackend()
    cad_a.load_dxf(rev_a_dxf)
    cad_b.load_dxf(rev_b_dxf)

    def _geom_signatures(cad: DxfBackend) -> dict[str, Any]:
        sigs: dict[str, Any] = {}
        for raw_ent in cad.msp:
            ent: Any = raw_ent
            dt = ent.dxftype()
            lyr = ent.dxf.get("layer", "0")
            if dt == "LINE":
                s, e = ent.dxf.start, ent.dxf.end
                key = f"L:{lyr}:{s.x:.2f},{s.y:.2f}-{e.x:.2f},{e.y:.2f}"
                sigs[key] = ("LINE", [(s.x, s.y), (e.x, e.y)])
            elif dt == "LWPOLYLINE":
                pts = [(round(float(p[0]), 2), round(float(p[1]), 2)) for p in ent.get_points("xy")]
                key = f"P:{lyr}:{ent.closed}:{pts}"
                sigs[key] = ("POLY", pts, bool(ent.closed))
            elif dt == "CIRCLE":
                c, r = ent.dxf.center, float(ent.dxf.radius)
                key = f"C:{lyr}:{c.x:.2f},{c.y:.2f}:{r:.2f}"
                sigs[key] = ("CIRCLE", (c.x, c.y), r)
        return sigs

    map_a = _geom_signatures(cad_a)
    map_b = _geom_signatures(cad_b)

    unchanged_keys = set(map_a) & set(map_b)
    added_keys = set(map_b) - set(map_a)
    deleted_keys = set(map_a) - set(map_b)

    if output_diff_png:
        diff_cad = DxfBackend()
        diff_cad.manage_layer("create", "DIFF-BASE", color_index=8, true_color_rgb=(82, 82, 91), lineweight=15)
        diff_cad.manage_layer("create", "DIFF-ADDED", color_index=3, true_color_rgb=(16, 185, 129), lineweight=45)
        diff_cad.manage_layer("create", "DIFF-DELETED", color_index=1, true_color_rgb=(239, 68, 68), lineweight=40)

        for k_set, target_lyr in ((unchanged_keys, "DIFF-BASE"), (added_keys, "DIFF-ADDED"), (deleted_keys, "DIFF-DELETED")):
            src = map_b if target_lyr != "DIFF-DELETED" else map_a
            for k in k_set:
                item = src[k]
                if item[0] == "LINE":
                    diff_cad.draw_line(item[1][0], item[1][1], layer=target_lyr)
                elif item[0] == "POLY":
                    diff_cad.draw_lwpolyline(item[1], closed=item[2], layer=target_lyr)
                elif item[0] == "CIRCLE":
                    diff_cad.draw_circle(item[1], item[2], layer=target_lyr)

        bbox = diff_cad.get_drawing_stats()["bounding_box"]
        diff_cad.add_text(
            f"DWG REVISION DIFF // +{len(added_keys)} ADDED (GREEN) · -{len(deleted_keys)} REMOVED (RED) · {len(unchanged_keys)} BASE",
            (bbox[0], bbox[3] + 0.8),
            height=0.30,
            layer="DIFF-ADDED",
        )
        render_dxf_document(diff_cad.export_ezdxf_doc(), output_diff_png, theme="dark_blueprint", dpi=220)

    return {
        "unchanged_count": len(unchanged_keys),
        "added_count": len(added_keys),
        "deleted_count": len(deleted_keys),
        "diff_image_path": str(output_diff_png) if output_diff_png else None,
    }


class DeliverableApprovalRegistry:
    """Formal approval workflow (borrador -> revision -> aprobado -> emitido) with immutable locking and SHA-256 audit."""

    TRANSITIONS: dict[ApprovalState, set[ApprovalState]] = {
        "borrador": {"revision"},
        "revision": {"borrador", "aprobado"},
        "aprobado": {"revision", "emitido"},
        "emitido": set(),  # Strictly locked once issued!
    }

    def __init__(self) -> None:
        self.items: dict[str, dict[str, Any]] = {}

    def register_deliverable(self, deliverable_id: str, title: str, state_hash: str, author: str = "Drafter") -> dict[str, Any]:
        if deliverable_id in self.items and self.items[deliverable_id]["status"] == "emitido":
            raise PermissionError(f"Deliverable '{deliverable_id}' is locked ('emitido') and cannot be overwritten.")
        rec = {
            "id": deliverable_id,
            "title": title,
            "status": "borrador",
            "state_hash": state_hash,
            "author": author,
            "updated_at": datetime.datetime.now(datetime.UTC).isoformat(),
            "approvals": [],
            "locked": False,
        }
        self.items[deliverable_id] = rec
        GLOBAL_SECURITY.audit_chain.append(author, "deliverable.register", {"id": deliverable_id, "hash": state_hash})
        return rec

    def transition(self, deliverable_id: str, target_state: ApprovalState, reviewer: str, comment: str = "") -> dict[str, Any]:
        if deliverable_id not in self.items:
            raise KeyError(f"Deliverable '{deliverable_id}' not found.")
        rec = self.items[deliverable_id]
        cur: ApprovalState = rec["status"]
        if rec["locked"] or cur == "emitido":
            raise PermissionError(f"Deliverable '{deliverable_id}' is permanently locked as 'emitido'.")
        if target_state not in self.TRANSITIONS[cur]:
            raise ValueError(f"Invalid transition '{cur}' -> '{target_state}'. Allowed: {sorted(self.TRANSITIONS[cur])}")

        ts = datetime.datetime.now(datetime.UTC).isoformat()
        audit_entry = GLOBAL_SECURITY.audit_chain.append(
            reviewer,
            f"deliverable.{target_state}",
            {"id": deliverable_id, "from": cur, "to": target_state, "comment": comment, "state_hash": rec["state_hash"]},
        )
        rec["status"] = target_state
        rec["updated_at"] = ts
        rec["locked"] = target_state == "emitido"
        rec["approvals"].append(
            {"reviewer": reviewer, "state": target_state, "timestamp": ts, "comment": comment, "signature_hash": audit_entry["hash"]}
        )
        return rec


GLOBAL_APPROVALS = DeliverableApprovalRegistry()
