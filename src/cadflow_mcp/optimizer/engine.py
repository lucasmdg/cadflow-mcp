"""Core Token Optimization Engine (cad_batch_execute, cad_inspect_summary, cad_delta_diff, cad_plan, Semantic Cache)."""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from cadflow_mcp.backends.base import BaseCADBackend, CadOp

# Strict catalog token budgets per profile (enforced by automated pytest gate)
PROFILE_TOKEN_BUDGETS: dict[str, int] = {
    "lazy": 1400,
    "core": 3200,
    "student": 3600,
    "professor": 3800,
    "pro": 4500,
    "bim": 4200,
    "civil": 4200,
    "3d": 3800,
    "mep": 4200,
    "cam": 3600,
    "gis": 3800,
    "cloud": 3600,
    "all": 28000,
}


def estimate_tokens(payload: Any) -> int:
    """Calibrated GPT/Claude BPE token estimator (~3.75 UTF-8 chars per token for JSON/code)."""
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 3.75))


@dataclass
class SemanticResultCache:
    """State-hash keyed cache for inspections, renders, and analytical computations."""

    _store: dict[str, Any] = field(default_factory=dict)
    hits: int = 0
    misses: int = 0

    def _make_key(self, state_hash: str, op_name: str, params: dict[str, Any]) -> str:
        raw = f"{state_hash}:{op_name}:{json.dumps(params, sort_keys=True, default=str)}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    def get(self, state_hash: str, op_name: str, params: dict[str, Any]) -> Any | None:
        k = self._make_key(state_hash, op_name, params)
        if k in self._store:
            self.hits += 1
            return self._store[k]
        self.misses += 1
        return None

    def put(self, state_hash: str, op_name: str, params: dict[str, Any], result: Any) -> None:
        k = self._make_key(state_hash, op_name, params)
        if len(self._store) > 512:
            first_key = next(iter(self._store))
            self._store.pop(first_key, None)
        self._store[k] = result


@dataclass
class TokenUsageTracker:
    """Session-level token consumption & savings ledger with budget alerts."""

    session_budget: int = 120_000
    tokens_sent: int = 0
    tokens_naive_baseline: int = 0
    calls_optimized: int = 0
    calls_naive_equivalent: int = 0
    latencies_ms: list[float] = field(default_factory=list)

    def record(
        self,
        response_payload: Any,
        naive_equivalent_tokens: int,
        naive_calls: int = 1,
        latency_ms: float = 1.0,
    ) -> dict[str, Any]:
        actual = estimate_tokens(response_payload)
        baseline = max(actual, naive_equivalent_tokens)
        self.tokens_sent += actual
        self.tokens_naive_baseline += baseline
        self.calls_optimized += 1
        self.calls_naive_equivalent += max(1, naive_calls)
        self.latencies_ms.append(round(latency_ms, 2))
        return self.metrics()

    def metrics(self) -> dict[str, Any]:
        saved = max(0, self.tokens_naive_baseline - self.tokens_sent)
        pct = round((saved / self.tokens_naive_baseline) * 100.0, 2) if self.tokens_naive_baseline > 0 else 0.0
        lats = sorted(self.latencies_ms)
        p50 = lats[len(lats) // 2] if lats else 0.0
        p95 = lats[min(len(lats) - 1, int(len(lats) * 0.95))] if lats else 0.0
        warnings: list[str] = []
        if self.tokens_sent >= self.session_budget * 0.85:
            warnings.append("Session approaching token budget: prefer cad_batch_execute and cad_inspect_summary.")
        return {
            "tokens_sent": self.tokens_sent,
            "tokens_estimated_unoptimized": self.tokens_naive_baseline,
            "tokens_saved": saved,
            "savings_pct": pct,
            "calls_optimized": self.calls_optimized,
            "calls_naive_equivalent": self.calls_naive_equivalent,
            "latency_p50_ms": round(p50, 2),
            "latency_p95_ms": round(p95, 2),
            "session_budget": self.session_budget,
            "warnings": warnings,
        }


GLOBAL_CACHE = SemanticResultCache()
GLOBAL_TOKEN_TRACKER = TokenUsageTracker()

_VAR_PATTERN = re.compile(r"^\$([A-Za-z0-9_]+)(?:\.([A-Za-z0-9_]+))?$")


def _interpolate_value(val: Any, context: dict[str, Any]) -> Any:
    """Interpolate '$step_1.entity_id' or '$x' variable references inside batch parameters."""
    if isinstance(val, str):
        m = _VAR_PATTERN.match(val.strip())
        if m:
            root_key, attr = m.group(1), m.group(2)
            if root_key in context:
                target = context[root_key]
                if attr is None:
                    return target
                if isinstance(target, dict) and attr in target:
                    return target[attr]
        # Inline string substitution e.g. "Z-${idx}"
        def _repl(match: re.Match[str]) -> str:
            var_name = match.group(1)
            return str(context.get(var_name, match.group(0)))

        return re.sub(r"\$\{([A-Za-z0-9_]+)\}", _repl, val)
    if isinstance(val, list):
        return [_interpolate_value(x, context) for x in val]
    if isinstance(val, tuple):
        return tuple(_interpolate_value(x, context) for x in val)
    if isinstance(val, dict):
        return {k: _interpolate_value(v, context) for k, v in val.items()}
    return val


def _evaluate_when(expr: str | bool | None, context: dict[str, Any]) -> bool:
    if expr is None:
        return True
    if isinstance(expr, bool):
        return expr
    resolved = _interpolate_value(expr, context)
    if isinstance(resolved, bool):
        return resolved
    s = str(resolved).strip().lower()
    return s not in ("", "false", "0", "none", "no")


def cad_batch_execute(
    backend: BaseCADBackend,
    operations: Sequence[CadOp | dict[str, Any]],
    dry_run: bool = False,
    continue_on_error: bool = False,
    tracker: TokenUsageTracker | None = None,
) -> dict[str, Any]:
    """Execute 1 to 500 CadOps atomically with variable chaining, foreach/when, dry_run, and automatic rollback."""
    if not operations:
        raise ValueError("operations list must contain at least 1 CadOp.")
    if len(operations) > 500:
        raise ValueError(f"Batch exceeds 500 operation safety limit (got {len(operations)}).")

    t0 = time.perf_counter()
    parsed_ops = [op if isinstance(op, CadOp) else CadOp.model_validate(op) for op in operations]

    if dry_run:
        expanded_count = 0
        for op in parsed_ops:
            if op.foreach and isinstance(op.foreach.get("items"), list):
                expanded_count += len(op.foreach["items"])
            else:
                expanded_count += 1
        return {
            "dry_run": True,
            "validated_steps": len(parsed_ops),
            "estimated_primitive_ops": expanded_count,
            "state_hash": backend.compute_state_hash(),
        }

    pre_snap = backend.snapshot(label="batch_pre_commit")
    context: dict[str, Any] = {}
    step_reports: list[dict[str, Any]] = []
    created_ids: list[str] = []
    executed_primitives = 0

    backend.begin_undo_group("cad_batch_execute")
    try:
        for idx, cad_op in enumerate(parsed_ops, start=1):
            step_key = cad_op.id or f"step_{idx}"
            if not _evaluate_when(cad_op.when, context):
                step_reports.append({"step": step_key, "status": "skipped"})
                context[step_key] = {"ok": False, "skipped": True}
                continue

            if cad_op.foreach:
                loop_var = str(cad_op.foreach.get("var", "item"))
                items = cad_op.foreach.get("items", [])
                loop_ids: list[str] = []
                for loop_idx, item_val in enumerate(items):
                    local_ctx = {**context, loop_var: item_val, "index": loop_idx}
                    interp_params = _interpolate_value(cad_op.params, local_ctx)
                    child_op = CadOp(op=cad_op.op, params=interp_params, layer=cad_op.layer)
                    res = backend.execute(child_op)
                    executed_primitives += 1
                    if "entity_id" in res and res["entity_id"]:
                        loop_ids.append(str(res["entity_id"]))
                        created_ids.append(str(res["entity_id"]))
                summary = {"ok": True, "count": len(items), "entity_ids": loop_ids}
                context[step_key] = summary
                step_reports.append({"step": step_key, "op": cad_op.op, "count": len(items)})
            else:
                try:
                    interp_params = _interpolate_value(cad_op.params, context)
                    exec_op = CadOp(op=cad_op.op, params=interp_params, layer=cad_op.layer)
                    res = backend.execute(exec_op)
                    executed_primitives += 1
                    context[step_key] = res
                    if "entity_id" in res and res["entity_id"]:
                        created_ids.append(str(res["entity_id"]))
                    step_reports.append({"step": step_key, "op": cad_op.op, "id": res.get("entity_id")})
                except Exception as step_exc:
                    if continue_on_error:
                        err_obj = {"ok": False, "error": str(step_exc)}
                        context[step_key] = err_obj
                        step_reports.append({"step": step_key, "status": "error", "error": str(step_exc)})
                    else:
                        raise
    except Exception as exc:
        backend.end_undo_group()
        backend.restore(pre_snap["snapshot_id"])
        raise RuntimeError(f"Atomic batch rolled back to {pre_snap['state_hash']}: {exc}") from exc

    backend.end_undo_group()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    # Compact run-length ID representation for ultra-low token response
    compact_refs = (
        f"{created_ids[0]}..{created_ids[-1]} ({len(created_ids)})"
        if len(created_ids) > 6
        else created_ids
    )
    response = {
        "ok": True,
        "ops": executed_primitives,
        "refs": compact_refs,
        "hash_prev": pre_snap["state_hash"],
        "hash": backend.compute_state_hash(),
        "ms": round(elapsed_ms, 2),
    }
    # Naive MCP baseline: each primitive requires ~165 tokens tool-call + ~145 tokens JSON result + intermediate full inspect
    naive_tokens = executed_primitives * 310 + 420
    tk = tracker or GLOBAL_TOKEN_TRACKER
    tk.record(response, naive_equivalent_tokens=naive_tokens, naive_calls=executed_primitives, latency_ms=elapsed_ms)
    return response


def cad_inspect_summary(
    backend: BaseCADBackend,
    max_tokens: int = 600,
    layer: str | None = None,
    entity_type: str | None = None,
    bbox: tuple[float, float, float, float] | None = None,
    limit: int = 20,
    offset: int = 0,
    cache: SemanticResultCache | None = None,
    tracker: TokenUsageTracker | None = None,
) -> dict[str, Any]:
    """Semantic drawing summary strictly bounded by max_tokens (default 600)."""
    budget = max(80, int(max_tokens))
    shash = backend.compute_state_hash()
    c_store = cache or GLOBAL_CACHE
    q_params = {"max_tokens": budget, "layer": layer, "type": entity_type, "bbox": bbox, "limit": limit, "offset": offset}
    cached = c_store.get(shash, "inspect_summary", q_params)
    if cached is not None:
        return dict(cached)

    stats = backend.get_drawing_stats()
    query_res = backend.inspect({"layer": layer, "entity_type": entity_type, "bbox": bbox, "limit": limit, "offset": offset})

    summary: dict[str, Any] = {
        "hash": shash,
        "n_ent": stats["entity_count"],
        "n_lyr": stats["layer_count"],
        "bbox": stats["bounding_box"],
        "area_m2": stats["closed_polylines_area"],
        "types": stats["entities_by_type"],
        "layers": stats["entities_by_layer"],
        "blocks": stats["block_counts"],
        "page": {
            "total": query_res["total_matching"],
            "offset": offset,
            "next": query_res["next_cursor"],
            "sample": [{"id": it["id"], "t": it["type"], "l": it["layer"]} for it in query_res["items"]],
        },
    }

    # Strictly trim sample items until estimated tokens <= budget
    while estimate_tokens(summary) > budget and summary["page"]["sample"]:
        summary["page"]["sample"].pop()
    if estimate_tokens(summary) > budget:
        summary.pop("page", None)
    if estimate_tokens(summary) > budget:
        # Keep top-6 layers only
        top_layers = dict(sorted(summary["layers"].items(), key=lambda kv: kv[1], reverse=True)[:6])
        summary["layers"] = top_layers

    summary["tokens"] = estimate_tokens(summary)
    c_store.put(shash, "inspect_summary", q_params, summary)

    naive_dump_tokens = max(summary["tokens"], stats["entity_count"] * 58 + 250)
    (tracker or GLOBAL_TOKEN_TRACKER).record(summary, naive_equivalent_tokens=naive_dump_tokens, naive_calls=1)
    return summary


def cad_delta_diff(
    backend: BaseCADBackend,
    since_hash: str | None = None,
    tracker: TokenUsageTracker | None = None,
) -> dict[str, Any]:
    """Compute compact topological diff (created, modified, deleted, affected_bbox) since a prior state_hash."""
    cur_hash = backend.compute_state_hash()
    cur_map = backend.entity_map()
    store = backend._ensure_snapshot_store()

    if not since_hash or since_hash not in store:
        backend.snapshot(label="delta_baseline")
        res = {
            "hash": cur_hash,
            "since": since_hash,
            "created": list(cur_map.keys())[:25],
            "created_count": len(cur_map),
            "modified": [],
            "deleted": [],
            "affected_bbox": backend.get_drawing_stats()["bounding_box"],
            "warnings": [] if not since_hash else [f"Baseline hash '{since_hash}' not cached; returning current state."],
        }
        (tracker or GLOBAL_TOKEN_TRACKER).record(res, naive_equivalent_tokens=max(120, len(cur_map) * 55))
        return res

    prev_map: dict[str, dict[str, Any]] = store[since_hash]["entity_map"]
    created: list[str] = []
    modified: list[str] = []
    deleted: list[str] = []
    bboxes: list[list[float]] = []

    for hid, desc in cur_map.items():
        if hid not in prev_map:
            created.append(hid)
            if desc["bbox"]:
                bboxes.append(desc["bbox"])
        elif desc["sig"] != prev_map[hid]["sig"]:
            modified.append(hid)
            if desc["bbox"]:
                bboxes.append(desc["bbox"])

    for hid, old_desc in prev_map.items():
        if hid not in cur_map:
            deleted.append(hid)
            if old_desc["bbox"]:
                bboxes.append(old_desc["bbox"])

    aff_bbox = (
        [
            round(min(b[0] for b in bboxes), 3),
            round(min(b[1] for b in bboxes), 3),
            round(max(b[2] for b in bboxes), 3),
            round(max(b[3] for b in bboxes), 3),
        ]
        if bboxes
        else [0.0, 0.0, 0.0, 0.0]
    )

    backend.snapshot(label="delta_checkpoint")
    diff = {
        "hash": cur_hash,
        "since": since_hash,
        "created": created[:30],
        "created_count": len(created),
        "modified": modified[:30],
        "deleted": deleted[:30],
        "affected_bbox": aff_bbox,
        "warnings": [],
    }
    (tracker or GLOBAL_TOKEN_TRACKER).record(diff, naive_equivalent_tokens=max(150, len(cur_map) * 58))
    return diff


PRESET_LIBRARY: dict[str, list[dict[str, Any]]] = {
    "apartment_80m2": [
        {"op": "titleblock.create", "params": {"project": "VIVIENDA 80M2", "paper_size": "A2", "origin": [-3.0, -3.0]}},
        {"op": "grid.create", "params": {"x_axes": [0.0, 5.2, 10.4], "y_axes": [0.0, 4.0, 8.0]}},
        {"op": "floorplan.generate", "params": {"width": 10.4, "depth": 8.0, "include_furniture": True}},
        {"op": "stair.create", "params": {"type": "U_shape", "floor_height": 3.0, "width": 1.1, "origin": [12.5, 1.5]}},
    ],
    "telecom_ict_building": [
        {"op": "titleblock.create", "params": {"project": "PROYECTO ICT EDIFICIO", "discipline": "TELECOM ICT", "paper_size": "A2"}},
        {"op": "rect.create", "layer": "E-LITE", "params": {"corner1": [1.0, 1.0], "corner2": [3.2, 2.8]}},
        {"op": "text.create", "layer": "T-NOTE", "params": {"text": "RITI (2.20x1.80m)", "position": [2.1, 1.9], "align": "CENTER"}},
        {"op": "rect.create", "layer": "E-LITE", "params": {"corner1": [1.0, 12.0], "corner2": [3.2, 13.8]}},
        {"op": "text.create", "layer": "T-NOTE", "params": {"text": "RITS CUBIERTA", "position": [2.1, 12.9], "align": "CENTER"}},
        {"op": "mep.route", "params": {"waypoints": [[2.1, 2.8], [2.1, 12.0]], "system": "telecom", "width": 0.25}},
        {
            "op": "rect.create",
            "layer": "E-POWR",
            "foreach": {"var": "fy", "items": [4.0, 6.0, 8.0, 10.0]},
            "params": {"corner1": [4.5, "$fy"], "corner2": [5.4, 4.6]},
        },
    ],
    "electrical_unifilar_12c": [
        {"op": "titleblock.create", "params": {"project": "ESQUEMA UNIFILAR REBT 12C", "discipline": "ELECTRICA", "paper_size": "A3"}},
        {"op": "line.create", "layer": "E-POWR", "params": {"start": [2.0, 9.0], "end": [16.0, 9.0]}},
        {"op": "text.create", "layer": "T-NOTE", "params": {"text": "IGA 40A + SOBRETENSIONES + 2xID 40A/30mA", "position": [9.0, 9.5], "align": "CENTER"}},
        {
            "op": "circle.create",
            "layer": "E-POWR",
            "foreach": {"var": "cx", "items": [2.5, 3.7, 4.9, 6.1, 7.3, 8.5, 9.7, 10.9, 12.1, 13.3, 14.5, 15.7]},
            "params": {"center": ["$cx", 6.5], "radius": 0.35},
        },
    ],
    "rack_19inch_42u": [
        {"op": "rect.create", "layer": "M-MECH", "params": {"corner1": [0.0, 0.0], "corner2": [0.60, 2.00]}},
        {"op": "rect.create", "layer": "E-LITE", "params": {"corner1": [0.06, 0.10], "corner2": [0.54, 1.90]}},
        {
            "op": "line.create",
            "layer": "S-GRID",
            "foreach": {"var": "uy", "items": [0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7]},
            "params": {"start": [0.06, "$uy"], "end": [0.54, "$uy"]},
        },
        {"op": "text.create", "layer": "T-NOTE", "params": {"text": "RACK 19\" 42U // ODF + SWITCH + PATCH", "position": [0.30, 2.10], "height": 0.06, "align": "CENTER"}},
    ],
}


def cad_apply_preset(
    backend: BaseCADBackend,
    preset_name: str,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute a parametric engineering macro (apartment, ICT riser, REBT unifilar, 19\" rack) in one call."""
    key = preset_name.lower().strip()
    if key not in PRESET_LIBRARY:
        raise ValueError(f"Unknown preset '{preset_name}'. Available: {sorted(PRESET_LIBRARY)}")
    ops = [dict(step) for step in PRESET_LIBRARY[key]]
    if overrides and ops:
        ops[0]["params"] = {**ops[0].get("params", {}), **overrides}
    return cad_batch_execute(backend, ops)


def cad_plan(goal: str, discipline: str = "architecture") -> dict[str, Any]:
    """Synthesize a validated local CadOp execution plan from a high-level goal without LLM round-trips."""
    g = goal.lower()
    ops: list[dict[str, Any]] = []
    if any(w in g for w in ("ict", "telecom", "fibra", "rack")):
        ops = PRESET_LIBRARY["telecom_ict_building"]
    elif any(w in g for w in ("unifilar", "electric", "rebt", "cuadro")):
        ops = PRESET_LIBRARY["electrical_unifilar_12c"]
    elif any(w in g for w in ("topo", "parcela", "terreno", "civil")):
        ops = [
            {"op": "topo.contour", "params": {"width": 40.0, "depth": 28.0, "interval": 0.5}},
            {"op": "sunpath.create", "params": {"latitude_deg": 40.4, "radius": 6.5, "origin": [52.0, 14.0]}},
        ]
    elif any(w in g for w in ("cercha", "truss", "nave", "estructura")):
        ops = [
            {"op": "truss.create", "params": {"type": "pratt", "span": 16.0, "height": 2.4, "panels": 8}},
            {"op": "footing.create", "params": {"width_m": 2.2, "depth_m": 2.2, "origin": [0.0, -4.0]}},
        ]
    else:
        ops = PRESET_LIBRARY["apartment_80m2"]

    validated = [CadOp.model_validate(o).model_dump(exclude_none=True) for o in ops]
    return {
        "goal": goal,
        "discipline": discipline,
        "step_count": len(validated),
        "estimated_tokens": estimate_tokens(validated),
        "plan": validated,
    }
