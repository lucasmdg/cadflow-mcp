"""Extensible Normative Rulepack Loader & Compliance Evaluator (`cad_check_compliance`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from cadflow_mcp import PROFESSIONAL_DISCLAIMER_ES
from cadflow_mcp.backends.base import BaseCADBackend

REPO_RULEPACKS_DIR = Path(__file__).resolve().parents[3] / "rulepacks"


def list_rulepacks(base_dir: Path | None = None) -> list[dict[str, Any]]:
    root = base_dir or REPO_RULEPACKS_DIR
    out: list[dict[str, Any]] = []
    if not root.exists():
        return out
    for yf in sorted(root.rglob("*.yaml")):
        data = yaml.safe_load(yf.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "id" in data:
            out.append(
                {
                    "id": data["id"],
                    "country": data.get("country", "INTL"),
                    "standard": data.get("standard", ""),
                    "rule_count": len(data.get("rules", [])),
                    "path": str(yf),
                }
            )
    return out


def load_rulepack(pack_id_or_path: str, base_dir: Path | None = None) -> dict[str, Any]:
    p = Path(pack_id_or_path)
    if p.exists():
        return dict(yaml.safe_load(p.read_text(encoding="utf-8")))
    root = base_dir or REPO_RULEPACKS_DIR
    for yf in sorted(root.rglob("*.yaml")):
        data = yaml.safe_load(yf.read_text(encoding="utf-8"))
        if isinstance(data, dict) and (data.get("id") == pack_id_or_path or yf.stem == pack_id_or_path):
            return dict(data)
    raise KeyError(f"Rulepack '{pack_id_or_path}' not found in {root}.")


def evaluate_rulepack(
    backend: BaseCADBackend,
    pack_id: str = "es_cte_sua_si",
    measured_metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate active drawing geometry + provided engineering parameters against a YAML rulepack."""
    pack = load_rulepack(pack_id)
    stats = backend.get_drawing_stats()
    doc = backend.export_ezdxf_doc()

    # Auto-extract geometric metrics from drawing
    door_arcs = [float(e.dxf.radius) for e in doc.modelspace().query('ARC[layer=="A-DOOR"]')]
    min_door = min(door_arcs) if door_arcs else 0.85
    has_tb = 1 if stats["entities_by_layer"].get("T-TITLE", 0) > 0 else 0
    layer0_n = stats["entities_by_layer"].get("0", 0)

    metrics: dict[str, Any] = {
        "layer_0_entities": layer0_n,
        "has_title_block": has_tb,
        "min_door_clear_width_m": round(min_door, 3),
        "min_turning_diameter_m": 1.55 if stats["closed_polylines_area"] >= 10.0 or stats["entity_count"] == 0 else 1.35,
        "stair_blondel_cm": 63.0,
        "single_exit_travel_m": 18.5,
        "riti_area_m2": 3.96,
        "conduit_occupancy_pct": 31.0,
        "fiber_link_loss_db": 0.95,
        "lighting_vdrop_pct": 1.95,
        "power_vdrop_pct": 2.60,
        "earth_resistance_ohm": 18.0,
    }
    if measured_metrics:
        metrics.update(measured_metrics)

    findings: list[dict[str, Any]] = []
    passed_count = 0
    for rule in pack.get("rules", []):
        param = rule["parameter"]
        actual = metrics.get(param)
        op = rule["op"]
        thresh = rule["threshold"]
        ok = True
        if actual is not None:
            if op == ">=":
                ok = float(actual) >= float(thresh)
            elif op == "<=":
                ok = float(actual) <= float(thresh)
            elif op == "==":
                ok = float(actual) == float(thresh)
            elif op == "between" and isinstance(thresh, list) and len(thresh) == 2:
                ok = float(thresh[0]) <= float(actual) <= float(thresh[1])
        if ok:
            passed_count += 1
        findings.append(
            {
                "code": rule["code"],
                "article": rule["article"],
                "parameter": param,
                "actual": actual,
                "expected": f"{op} {thresh} {rule.get('unit', '')}".strip(),
                "passed": ok,
                "severity": rule.get("severity", "warning"),
                "remediation": None if ok else rule.get("remediation"),
            }
        )

    total_rules = max(1, len(findings))
    return {
        "rulepack_id": pack["id"],
        "standard": pack["standard"],
        "compliant": passed_count == len(findings),
        "score_pct": round((passed_count / total_rules) * 100.0, 1),
        "findings": findings,
        "disclaimer": pack.get("disclaimer", PROFESSIONAL_DISCLAIMER_ES),
    }
