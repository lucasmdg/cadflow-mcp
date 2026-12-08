# ADR 0002: Token Optimization via Transactional Batching, Delta Diffs, and Lazy Profiles

- **Status:** Accepted
- **Date:** 2026-12-07

## Context
Naive CAD MCP servers execute one JSON-RPC round-trip per line or arc and dump raw entity lists back into the LLM context window, wasting 85%–95% of tokens and causing high latency.

## Decision
Implement `src/cadflow_mcp/optimizer/` with:
1. `cad_batch_execute`: 1–500 atomic `CadOp` steps in a single call, supporting `$step_N.id` variable interpolation, declarative `foreach` and `if`, `dry_run`, and automatic snapshot rollback on failure.
2. `cad_inspect_summary(max_tokens=600)` and `cad_delta_diff(since_hash)`: strict token-capped topological summaries and compact incremental diffs keyed by SHA-256 `state_hash`.
3. Profile-scoped catalogs (`--profile`) and lazy discovery (`cad_search_tools`, `cad_describe_tool`) enforced by automated token-budget unit tests.
4. Reproducible `cadflow bench` measuring real naive vs. optimized token counts.

## Consequences
- Published token-saving figures in `README.md` are 100% derived from `cadflow bench` measurements.
