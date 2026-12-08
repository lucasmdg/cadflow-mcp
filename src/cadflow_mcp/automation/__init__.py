"""CADFlow Studio Automation Package."""

from cadflow_mcp.automation.engine import (
    WorkflowSpec,
    WorkflowSQLiteQueue,
    WorkflowStep,
    WorkflowTrigger,
    cad_macro_record,
    cad_workflow_from_prompt,
    execute_workflow,
    export_workflow_json_schema,
    load_workflow_yaml,
    run_multiagent_studio_pipeline,
    validate_workflow_file,
)
from cadflow_mcp.automation.library import (
    WORKFLOW_BLUEPRINTS,
    build_builtin_workflow_specs,
    materialize_workflows_to_disk,
)

__all__ = [
    "WORKFLOW_BLUEPRINTS",
    "WorkflowSQLiteQueue",
    "WorkflowSpec",
    "WorkflowStep",
    "WorkflowTrigger",
    "build_builtin_workflow_specs",
    "cad_macro_record",
    "cad_workflow_from_prompt",
    "execute_workflow",
    "export_workflow_json_schema",
    "load_workflow_yaml",
    "materialize_workflows_to_disk",
    "run_multiagent_studio_pipeline",
    "validate_workflow_file",
]
