# ADR 0004: Declarative YAML Workflows, Multi-Agent QA, and Hash-Chained Audit Trail

- **Status:** Accepted
- **Date:** 2026-12-07

## Context
Technical professionals need end-to-end daily automation (intake -> drafting -> compliance check -> BOM/BC3 -> approval -> PDF/invoice) without losing human oversight or auditability.

## Decision
Build `src/cadflow_mcp/automation/` around declarative `*.cadflow.yaml` files validated by JSON Schema, backed by a local SQLite persistent job queue, human approval gates (`draft -> review -> approved -> issued`), multi-agent cross-checking (`Planner`, `Drafter`, `Checker`, `Estimator`, `Documenter`, `Coordinator`), and an immutable SHA-256 hash-chained audit ledger. Natural-language generated workflows (`cad_workflow_from_prompt`) always require explicit user approval before activation.

## Consequences
- Safe, reproducible studio automation with cryptographic traceability of every issued deliverable.
