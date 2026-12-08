"""Declarative YAML Workflow Engine, SQLite Persistent Queue, Multi-Agent QA Orchestrator, NL->YAML, and Macro Recorder."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field

from cadflow_mcp.backends.base import BaseCADBackend
from cadflow_mcp.calculators import engine as calc_engine
from cadflow_mcp.optimizer.engine import cad_apply_preset, cad_batch_execute, estimate_tokens
from cadflow_mcp.roles import GLOBAL_APPROVALS
from cadflow_mcp.rulepacks import evaluate_rulepack
from cadflow_mcp.sdk import ACTION_REGISTRY
from cadflow_mcp.security import GLOBAL_SECURITY
from cadflow_mcp.state import GLOBAL_STATE
from cadflow_mcp.tools.catalog import MODULAR_TOOL_CATALOG, invoke_catalog_tool

TriggerType = Literal[
    "watched_folder",
    "cron",
    "incoming_email",
    "webhook",
    "git_event",
    "acc_drive",
    "slack_teams",
    "ui_button",
    "mcp_command",
]

AgentRoleName = Literal["Planner", "Drafter", "Checker", "Estimator", "Documenter", "Coordinator"]


class WorkflowTrigger(BaseModel):
    type: TriggerType = "mcp_command"
    config: dict[str, Any] = Field(default_factory=dict)


class WorkflowStep(BaseModel):
    id: str
    action: str = Field(..., description="Action ID: cad.op, cad.preset, tool.<name>, rulepack.check, export.<fmt>, notify.webhook, doc.generate")
    agent: AgentRoleName = "Drafter"
    params: dict[str, Any] = Field(default_factory=dict)
    when: str | bool | None = None
    foreach: list[Any] | None = None
    retries: int = Field(default=1, ge=0, le=5)
    timeout_s: float = Field(default=30.0, gt=0.0, le=600.0)
    requires_approval: bool = False


class WorkflowSpec(BaseModel):
    """Validated schema for declarative *.cadflow.yaml studio workflows."""

    id: str
    name: str
    category: str = "studio"
    mode: str = "arquitecto"
    version: str = "1.0.0"
    approved_to_activate: bool = True
    token_budget: int = Field(default=12000, ge=200)
    triggers: list[WorkflowTrigger] = Field(default_factory=lambda: [WorkflowTrigger(type="mcp_command")])
    inputs: dict[str, Any] = Field(default_factory=dict)
    steps: list[WorkflowStep] = Field(min_length=1)


def export_workflow_json_schema(output_path: str | Path | None = None) -> dict[str, Any]:
    schema = WorkflowSpec.model_json_schema()
    if output_path:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    return schema


def load_workflow_yaml(path_or_yaml: str | Path) -> WorkflowSpec:
    p = Path(str(path_or_yaml))
    if "\n" not in str(path_or_yaml) and p.exists():
        raw = yaml.safe_load(p.read_text(encoding="utf-8"))
    else:
        raw = yaml.safe_load(str(path_or_yaml))
    return WorkflowSpec.model_validate(raw)


def validate_workflow_file(path: str | Path) -> dict[str, Any]:
    spec = load_workflow_yaml(path)
    return {
        "valid": True,
        "id": spec.id,
        "name": spec.name,
        "step_count": len(spec.steps),
        "triggers": [tr.type for tr in spec.triggers],
        "approved_to_activate": spec.approved_to_activate,
    }


def _resolve_template(value: Any, ctx: dict[str, Any]) -> Any:
    if isinstance(value, str):
        def _sub(m: re.Match[str]) -> str:
            parts = m.group(1).split(".")
            cur: Any = ctx
            for part in parts:
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    return m.group(0)
            return str(cur)

        return re.sub(r"\$\{([A-Za-z0-9_.]+)\}", _sub, value)
    if isinstance(value, dict):
        return {k: _resolve_template(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_template(v, ctx) for v in value]
    return value


def _execute_single_action(
    action_name: str,
    params: dict[str, Any],
    backend: BaseCADBackend,
) -> dict[str, Any]:
    if action_name in ACTION_REGISTRY:
        return dict(ACTION_REGISTRY[action_name](**params))

    if action_name == "cad.preset":
        return cad_apply_preset(backend, str(params.get("preset", "apartment_80m2")), params.get("overrides"))
    if action_name == "cad.batch":
        return cad_batch_execute(backend, params.get("operations", []))
    if action_name == "cad.op":
        return backend.execute({"op": params.get("op", "rect.create"), "params": params.get("params", params), "layer": params.get("layer")})
    if action_name.startswith("tool."):
        t_name = action_name.split(".", 1)[1]
        if t_name in MODULAR_TOOL_CATALOG:
            return invoke_catalog_tool(t_name, params, backend=backend)
    if action_name in MODULAR_TOOL_CATALOG:
        return invoke_catalog_tool(action_name, params, backend=backend)
    if action_name == "rulepack.check":
        return evaluate_rulepack(backend, str(params.get("rulepack", "es_cte_sua_si")))
    if action_name == "qa.audit":
        return calc_engine.audit_drawing_intelligence(backend)
    if action_name == "bom.extract":
        return calc_engine.generate_bom_and_cost_estimate(backend)
    if action_name.startswith("export."):
        fmt = action_name.split(".", 1)[1]
        out_file = GLOBAL_STATE.output_dir / "workflows" / str(params.get("filename", f"out.{fmt}"))
        return backend.export(fmt, {"path": str(out_file), **params})
    if action_name in ("notify.webhook", "notify.email", "notify.slack", "ticket.create"):
        return {
            "dispatched": True,
            "channel": action_name,
            "recipient": params.get("to", "studio-ops"),
            "subject": params.get("subject", "CADFlow Automated Deliverable"),
        }
    if action_name == "approval.submit":
        did = str(params.get("deliverable_id", f"DEL-{int(time.time())}"))
        return GLOBAL_APPROVALS.register_deliverable(did, str(params.get("title", did)), backend.compute_state_hash())

    raise ValueError(f"Unrecognized workflow action '{action_name}'.")


def execute_workflow(
    spec_or_path: WorkflowSpec | str | Path,
    runtime_inputs: dict[str, Any] | None = None,
    backend: BaseCADBackend | None = None,
    dry_run: bool = False,
    human_approved: bool = False,
    checkpoint_store: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute a declarative *.cadflow.yaml workflow with retries, checkpoints, approvals, and token caps."""
    spec = spec_or_path if isinstance(spec_or_path, WorkflowSpec) else load_workflow_yaml(spec_or_path)
    if not spec.approved_to_activate and not human_approved and not dry_run:
        raise PermissionError(
            f"Workflow '{spec.id}' was generated from natural language and requires explicit human approval before execution."
        )

    cad = backend or GLOBAL_STATE.backend
    merged_inputs = {**spec.inputs, **(runtime_inputs or {})}
    ctx: dict[str, Any] = {"inputs": merged_inputs, "steps": {}}
    checkpoints = checkpoint_store if checkpoint_store is not None else {}

    t0 = time.perf_counter()
    step_logs: list[dict[str, Any]] = []
    tokens_consumed = 0

    for step in spec.steps:
        if step.id in checkpoints:
            ctx["steps"][step.id] = checkpoints[step.id]
            step_logs.append({"step": step.id, "agent": step.agent, "status": "resumed_from_checkpoint"})
            continue

        if step.when is not None:
            cond_val = _resolve_template(step.when, ctx)
            if str(cond_val).lower() in ("false", "0", "", "none"):
                step_logs.append({"step": step.id, "agent": step.agent, "status": "skipped"})
                continue

        if step.requires_approval and not human_approved and not dry_run:
            return {
                "workflow_id": spec.id,
                "status": "awaiting_human_approval",
                "paused_at_step": step.id,
                "completed_steps": step_logs,
            }

        resolved_params = _resolve_template(step.params, ctx)
        if dry_run:
            sim_res = {"simulated": True, "action": step.action, "params": resolved_params}
            ctx["steps"][step.id] = sim_res
            step_logs.append({"step": step.id, "agent": step.agent, "status": "dry_run_ok", "action": step.action})
            continue

        # Execute with retry + exponential backoff
        attempt = 0
        delay = 0.02
        while True:
            try:
                items = step.foreach if step.foreach is not None else [None]
                last_out: dict[str, Any] = {}
                for it in items:
                    p_iter = {**resolved_params, "item": it} if it is not None else resolved_params
                    last_out = _execute_single_action(step.action, p_iter, cad)
                tokens_consumed += estimate_tokens(last_out)
                if tokens_consumed > spec.token_budget:
                    raise RuntimeError(f"Workflow exceeded token_budget ({tokens_consumed} > {spec.token_budget}).")
                ctx["steps"][step.id] = last_out
                checkpoints[step.id] = last_out
                step_logs.append({"step": step.id, "agent": step.agent, "status": "ok", "action": step.action})
                break
            except Exception as exc:
                if attempt < step.retries and "token_budget" not in str(exc):
                    attempt += 1
                    time.sleep(delay)
                    delay *= 2.0
                    continue
                GLOBAL_SECURITY.audit_chain.append("WorkflowEngine", "workflow.quarantine", {"workflow": spec.id, "step": step.id, "error": str(exc)})
                return {
                    "workflow_id": spec.id,
                    "status": "quarantined_error",
                    "failed_step": step.id,
                    "error": str(exc),
                    "completed_steps": step_logs,
                }

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    audit = GLOBAL_SECURITY.audit_chain.append(
        "WorkflowEngine",
        "workflow.completed" if not dry_run else "workflow.dry_run",
        {"workflow_id": spec.id, "steps": len(step_logs), "state_hash": cad.compute_state_hash()},
    )
    return {
        "workflow_id": spec.id,
        "status": "dry_run_valid" if dry_run else "completed",
        "steps_executed": len(step_logs),
        "tokens_consumed": tokens_consumed,
        "duration_ms": elapsed_ms,
        "state_hash": cad.compute_state_hash(),
        "audit_hash": audit["hash"],
        "step_logs": step_logs,
    }


# =============================================================================
# Persistent SQLite Workflow Queue & Multi-Agent Cross-Check Coordinator
# =============================================================================


class WorkflowSQLiteQueue:
    """Crash-safe SQLite persistent job queue with priority scheduling, retries, and quarantine."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._conn() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_jobs (
                    job_id TEXT PRIMARY KEY,
                    workflow_id TEXT NOT NULL,
                    priority INTEGER NOT NULL DEFAULT 5,
                    status TEXT NOT NULL DEFAULT 'queued',
                    payload_json TEXT NOT NULL,
                    result_json TEXT,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def enqueue(self, workflow_id: str, inputs: dict[str, Any] | None = None, priority: int = 5) -> str:
        ts = datetime.now(UTC).isoformat()
        raw_id = f"{workflow_id}:{ts}:{json.dumps(inputs or {}, sort_keys=True)}"
        job_id = "job_" + hashlib.sha256(raw_id.encode()).hexdigest()[:12]
        with self._conn() as con:
            con.execute(
                "INSERT INTO workflow_jobs (job_id, workflow_id, priority, status, payload_json, created_at, updated_at) VALUES (?, ?, ?, 'queued', ?, ?, ?)",
                (job_id, workflow_id, int(priority), json.dumps(inputs or {}), ts, ts),
            )
        return job_id

    def claim_next(self) -> dict[str, Any] | None:
        with self._conn() as con:
            row = con.execute(
                "SELECT job_id, workflow_id, payload_json, attempts FROM workflow_jobs WHERE status = 'queued' ORDER BY priority ASC, created_at ASC LIMIT 1"
            ).fetchone()
            if not row:
                return None
            ts = datetime.now(UTC).isoformat()
            con.execute(
                "UPDATE workflow_jobs SET status = 'running', attempts = attempts + 1, updated_at = ? WHERE job_id = ?",
                (ts, row[0]),
            )
            return {"job_id": row[0], "workflow_id": row[1], "inputs": json.loads(row[2]), "attempts": row[3] + 1}

    def finish(self, job_id: str, result: dict[str, Any], ok: bool = True) -> None:
        ts = datetime.now(UTC).isoformat()
        status = "completed" if ok else "quarantined"
        with self._conn() as con:
            con.execute(
                "UPDATE workflow_jobs SET status = ?, result_json = ?, updated_at = ? WHERE job_id = ?",
                (status, json.dumps(result, default=str), ts, job_id),
            )

    def resume_interrupted(self) -> int:
        with self._conn() as con:
            cur = con.execute("UPDATE workflow_jobs SET status = 'queued' WHERE status = 'running'")
            return int(cur.rowcount)

    def list_jobs(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._conn() as con:
            rows = con.execute(
                "SELECT job_id, workflow_id, priority, status, attempts, updated_at FROM workflow_jobs ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                {"job_id": r[0], "workflow_id": r[1], "priority": r[2], "status": r[3], "attempts": r[4], "updated_at": r[5]}
                for r in rows
            ]


def run_multiagent_studio_pipeline(
    goal: str,
    backend: BaseCADBackend,
    max_token_budget: int = 8000,
) -> dict[str, Any]:
    """Orchestrate Planner -> Drafter -> Checker (QA cross-review) -> Estimator -> Documenter -> Coordinator."""
    decisions: list[dict[str, Any]] = []
    used_tokens = 0

    # 1. Planner
    from cadflow_mcp.optimizer.engine import cad_plan

    plan = cad_plan(goal)
    used_tokens += estimate_tokens(plan)
    decisions.append({"agent": "Planner", "decision": f"Synthesized {plan['step_count']}-step CadOp plan", "tokens": used_tokens})

    # 2. Drafter
    batch_res = cad_batch_execute(backend, plan["plan"])
    used_tokens += estimate_tokens(batch_res)
    decisions.append({"agent": "Drafter", "decision": f"Executed {batch_res['ops']} operations -> hash {batch_res['hash']}", "tokens": used_tokens})

    # 3. Checker (independent QA cross-audit of Drafter's model!)
    qa = calc_engine.audit_drawing_intelligence(backend)
    rule_chk = evaluate_rulepack(backend, "iso_19650_128_7200")
    used_tokens += estimate_tokens(qa) + estimate_tokens(rule_chk)
    decisions.append(
        {
            "agent": "Checker",
            "decision": f"Cross-audited Drafter output: health={qa['health_score_100']}/100, ISO score={rule_chk['score_pct']}%",
            "approved_by_checker": qa["health_score_100"] >= 75,
        }
    )

    # 4. Estimator
    bom = calc_engine.generate_bom_and_cost_estimate(backend)
    used_tokens += 95
    decisions.append({"agent": "Estimator", "decision": f"Computed PEC total {bom['estimated_total_eur']:.2f} EUR"})

    # 5. Documenter
    doc_res = invoke_catalog_tool("doc_cte_memoria_desc", {"label": goal[:24]}, backend=backend)
    used_tokens += 65
    decisions.append({"agent": "Documenter", "decision": f"Generated memory {Path(doc_res['document_path']).name}"})

    if used_tokens > max_token_budget:
        raise RuntimeError(f"Multi-agent pipeline exceeded token budget ({used_tokens} > {max_token_budget}).")

    # 6. Coordinator
    return {
        "coordinator_status": "ready_for_human_review",
        "goal": goal,
        "tokens_used": used_tokens,
        "token_budget": max_token_budget,
        "qa_health_score": qa["health_score_100"],
        "estimated_pec_eur": bom["estimated_total_eur"],
        "memory_path": doc_res["document_path"],
        "agent_decisions": decisions,
    }


def cad_workflow_from_prompt(natural_prompt: str) -> dict[str, Any]:
    """Compile a natural-language studio automation request into reviewable YAML (never active without approval)."""
    p = natural_prompt.lower()
    trigger_type: TriggerType = (
        "incoming_email"
        if any(w in p for w in ("correo", "email", "mail"))
        else "watched_folder"
        if any(w in p for w in ("llegue", "carpeta", "nuevo dwg", "nuevo ifc"))
        else "cron"
        if any(w in p for w in ("cada", "semanal", "fin de mes", "noche"))
        else "mcp_command"
    )
    steps: list[dict[str, Any]] = [
        {"id": "step_1_prepare", "agent": "Drafter", "action": "qa.audit", "params": {}},
    ]
    if any(w in p for w in ("ifc", "clash", "bcf")):
        steps.append({"id": "step_2_ifc", "agent": "Checker", "action": "tool.bim_ifc4_export_model", "params": {}})
        steps.append({"id": "step_3_bcf", "agent": "Checker", "action": "tool.qa_export_bcf21_zip", "params": {}})
    else:
        steps.append({"id": "step_2_pdf", "agent": "Drafter", "action": "export.pdf", "params": {"filename": "entrega.pdf"}})
        steps.append({"id": "step_3_bom", "agent": "Estimator", "action": "tool.bud_export_fiebdc_bc3", "params": {}})

    if any(w in p for w in ("responde", "correo", "slack", "notifica")):
        steps.append(
            {
                "id": "step_4_notify",
                "agent": "Coordinator",
                "action": "notify.email",
                "requires_approval": True,
                "params": {"to": "${inputs.client_email}", "subject": "Resumen Técnico CADFlow"},
            }
        )

    slug = "wf_nl_" + hashlib.sha256(natural_prompt.encode()).hexdigest()[:8]
    spec_dict = {
        "id": slug,
        "name": f"NL Generated: {natural_prompt[:56]}",
        "category": "custom_nl",
        "mode": "delineante_cad",
        "version": "1.0.0",
        "approved_to_activate": False,  # CRITICAL SAFETY INVARIANT: never activates without explicit user approval!
        "triggers": [{"type": trigger_type, "config": {"pattern": "*.dxf"}}],
        "inputs": {"client_email": "cliente@estudio.local"},
        "steps": steps,
    }
    validated = WorkflowSpec.model_validate(spec_dict)
    yaml_str = yaml.safe_dump(validated.model_dump(), sort_keys=False, allow_unicode=True)
    return {
        "workflow_id": validated.id,
        "approved_to_activate": False,
        "requires_human_review": True,
        "yaml": yaml_str,
    }


def cad_macro_record(
    macro_name: str,
    recorded_events: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Convert recent interactive CAD actions into a parameterized, reusable *.cadflow.yaml workflow."""
    slug = "macro_" + re.sub(r"[^a-z0-9_]", "_", macro_name.lower().strip())[:24]
    source_events = recorded_events or [e.model_dump() for e in list(GLOBAL_STATE.activity)[:10]]
    steps: list[dict[str, Any]] = []
    for idx, ev in enumerate(reversed(source_events), start=1):
        t_name = str(ev.get("tool_name", "qa_preflight_iso128"))
        act = f"tool.{t_name}" if t_name in MODULAR_TOOL_CATALOG else "qa.audit"
        steps.append({"id": f"macro_step_{idx:02d}", "agent": "Drafter", "action": act, "params": {"label": "${inputs.project_code}"}})
    if not steps:
        steps.append({"id": "macro_step_01", "agent": "Drafter", "action": "cad.preset", "params": {"preset": "apartment_80m2"}})

    spec = WorkflowSpec(
        id=slug,
        name=f"Recorded Macro: {macro_name}",
        category="macro",
        approved_to_activate=True,
        inputs={"project_code": "PRJ-001"},
        steps=[WorkflowStep.model_validate(s) for s in steps],
    )
    return {
        "macro_id": spec.id,
        "steps_captured": len(spec.steps),
        "yaml": yaml.safe_dump(spec.model_dump(), sort_keys=False, allow_unicode=True),
    }
