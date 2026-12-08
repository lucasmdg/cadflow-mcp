"""Token & Credit Optimization Engine: Atomic Batching, Strict Token-Capped Summaries, Delta Diffs, Presets, and Benchmark."""

from cadflow_mcp.optimizer.benchmarks import run_reproducible_benchmark
from cadflow_mcp.optimizer.engine import (
    PROFILE_TOKEN_BUDGETS,
    SemanticResultCache,
    TokenUsageTracker,
    cad_apply_preset,
    cad_batch_execute,
    cad_delta_diff,
    cad_inspect_summary,
    cad_plan,
    estimate_tokens,
)

__all__ = [
    "PROFILE_TOKEN_BUDGETS",
    "SemanticResultCache",
    "TokenUsageTracker",
    "cad_apply_preset",
    "cad_batch_execute",
    "cad_delta_diff",
    "cad_inspect_summary",
    "cad_plan",
    "estimate_tokens",
    "run_reproducible_benchmark",
]
