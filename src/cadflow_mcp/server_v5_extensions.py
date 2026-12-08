"""CADFlow v5.0 MCP Server Extensions: Token Optimizer, 28 Modes, Roles, Workflows, Intelligence, Compliance & Profiles."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from cadflow_mcp import PROFESSIONAL_DISCLAIMER_ES
from cadflow_mcp.automation.engine import (
    cad_macro_record,
    cad_workflow_from_prompt,
    execute_workflow,
    load_workflow_yaml,
    run_multiagent_studio_pipeline,
)
from cadflow_mcp.automation.library import build_builtin_workflow_specs
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.exporters.formats import (
    convert_cad_format,
    export_gcode_25d,
    export_geojson,
    export_ifc_document,
    export_mesh_3d,
    export_step_ap214,
    export_usda_scene,
)
from cadflow_mcp.generators.minimalist_sheets import (
    AxonProjectionMode,
    apply_minimalist_style_polish,
    generate_axonometric_wireframe,
    generate_exploded_bim_axonometric,
    generate_swiss_competition_board,
)
from cadflow_mcp.intelligence import (
    RAG_COPYRIGHT_NOTICE,
    LocalNormativeRAG,
    automated_plan_checker,
    cad_scan_to_bim,
    cad_sketch_to_plan,
    generative_space_planning,
    route_optimal_astar,
    semantic_version_diff,
)
from cadflow_mcp.modes import (
    GLOBAL_MODES,
    autodetect_mode_from_context,
    compute_mode_catalog_tokens,
)
from cadflow_mcp.optimizer.engine import (
    GLOBAL_TOKEN_TRACKER,
    cad_apply_preset,
    cad_batch_execute,
    cad_delta_diff,
    cad_inspect_summary,
    cad_plan,
)
from cadflow_mcp.roles import (
    GLOBAL_APPROVALS,
    ApprovalState,
    cad_explain_drawing,
    cad_pro_dwg_diff,
    cad_pro_extract_bom,
    cad_professor_batch_grade,
    cad_professor_similarity_check,
    cad_student_mentor_check,
    cad_student_scaffold,
)
from cadflow_mcp.rulepacks import evaluate_rulepack, load_rulepack
from cadflow_mcp.state import GLOBAL_STATE, TrackedOperation
from cadflow_mcp.tools.catalog import (
    MODULAR_TOOL_CATALOG,
    describe_catalog_tool,
    invoke_catalog_tool,
    search_catalog_tools,
)
from cadflow_mcp.tools.symbols import list_all_symbols

RO_ANNOT = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
MUT_ANNOT = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False)
IDEMP_MUT_ANNOT = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

_GLOBAL_RAG = LocalNormativeRAG()


def register_lazy_meta_tools(mcp: MCPServer) -> None:
    """Register the compact <=1,400-token lazy-discovery & atomic-batch toolset."""

    def _batch_exec(
        ops: list[dict[str, Any]],
        dry_run: bool = False,
        continue_on_error: bool = False,
    ) -> dict[str, Any]:
        with TrackedOperation("cad_batch_execute", {"ops_count": len(ops), "dry_run": dry_run}, mutate_cad=not dry_run):
            return cad_batch_execute(
                GLOBAL_STATE.backend,
                operations=ops,
                dry_run=dry_run,
                continue_on_error=continue_on_error,
                tracker=GLOBAL_TOKEN_TRACKER,
            )

    mcp.add_tool(
        _batch_exec,
        name="cad_batch_execute",
        description="Execute 1-500 atomic CadOps with rollback, $step_N refs, foreach/when & dry_run.",
        annotations=MUT_ANNOT,
    )

    def _inspect_summary(max_tokens: int = 600, layer: str | None = None) -> dict[str, Any]:
        return cad_inspect_summary(
            GLOBAL_STATE.backend,
            max_tokens=max_tokens,
            layer=layer,
            tracker=GLOBAL_TOKEN_TRACKER,
        )

    mcp.add_tool(
        _inspect_summary,
        name="cad_inspect_summary",
        description="Compact drawing summary bounded to max_tokens<=600 (95% cheaper than entity dump).",
        annotations=RO_ANNOT,
    )

    def _delta_diff(since_hash: str | None = None) -> dict[str, Any]:
        return cad_delta_diff(GLOBAL_STATE.backend, since_hash=since_hash, tracker=GLOBAL_TOKEN_TRACKER)

    mcp.add_tool(
        _delta_diff,
        name="cad_delta_diff",
        description="Return only created/modified/deleted CAD entities since state_hash.",
        annotations=RO_ANNOT,
    )

    def _apply_preset(preset_name: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        with TrackedOperation("cad_apply_preset", {"preset_name": preset_name}):
            return cad_apply_preset(GLOBAL_STATE.backend, preset_name=preset_name, overrides=overrides)

    mcp.add_tool(
        _apply_preset,
        name="cad_apply_preset",
        description="Expand and execute a parametric engineering CAD preset in 1 atomic call.",
        annotations=MUT_ANNOT,
    )

    def _plan(goal: str, discipline: str = "architecture") -> dict[str, Any]:
        return cad_plan(goal=goal, discipline=discipline)

    mcp.add_tool(
        _plan,
        name="cad_plan",
        description="Preview deterministic CadOp execution plan & estimated tokens without mutating CAD.",
        annotations=RO_ANNOT,
    )

    def _search_tools(query: str = "", category: str | None = None, limit: int = 12) -> list[dict[str, Any]]:
        return search_catalog_tools(query=query, category=category, limit=limit)

    mcp.add_tool(
        _search_tools,
        name="cad_search_tools",
        description="Lazy-search 300+ CAD/BIM/GIS/MEP/CAM modular tools by keyword or category.",
        annotations=RO_ANNOT,
    )

    def _describe_tool(tool_name: str) -> dict[str, Any]:
        return describe_catalog_tool(tool_name)

    mcp.add_tool(
        _describe_tool,
        name="cad_describe_tool",
        description="Fetch full Pydantic JSON schema, units & preview path for one catalog tool.",
        annotations=RO_ANNOT,
    )

    def _invoke_tool(tool_name: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        with TrackedOperation("cad_invoke_tool", {"tool": tool_name}):
            return invoke_catalog_tool(tool_name=tool_name, arguments=params or {}, backend=GLOBAL_STATE.backend)

    mcp.add_tool(
        _invoke_tool,
        name="cad_invoke_tool",
        description="Execute any of the 300+ modular catalog tools with Pydantic v2 unit validation.",
        annotations=MUT_ANNOT,
    )

    def _set_mode(modes: list[str], stack: bool = False) -> dict[str, Any]:
        if stack:
            combined = list(dict.fromkeys([*GLOBAL_MODES.active_ids, *modes]))
            return GLOBAL_MODES.set_modes(combined)
        return GLOBAL_MODES.set_modes(modes)

    mcp.add_tool(
        _set_mode,
        name="cad_set_mode",
        description="Activate or stack 1+ of the 28 profession modes (filters tools, rulepacks & layers).",
        annotations=IDEMP_MUT_ANNOT,
    )

    def _get_mode() -> dict[str, Any]:
        return GLOBAL_MODES.get_active_profile()

    mcp.add_tool(
        _get_mode,
        name="cad_get_mode",
        description="Inspect active profession modes, rulepacks, suggested workflows & token budget.",
        annotations=RO_ANNOT,
    )

    def _list_modes() -> list[dict[str, Any]]:
        all_m = GLOBAL_MODES.all_modes()
        return [
            {
                "id": m.id,
                "number": m.number,
                "title_es": m.title_es,
                "group": m.group,
                "max_catalog_tokens": m.max_catalog_tokens,
                "measured_tokens": compute_mode_catalog_tokens(m),
                "rulepacks": list(m.rulepacks),
            }
            for m in all_m.values()
        ]

    mcp.add_tool(
        _list_modes,
        name="cad_list_modes",
        description="List all 28 profession modes with token budgets and normative rulepacks.",
        annotations=RO_ANNOT,
    )


def register_v5_domain_tools_resources_prompts(mcp: MCPServer, profile: str = "default") -> None:
    """Register v5.0 roles, compliance, workflows, intelligence, format converters, resources & prompts."""
    p = profile.lower().strip()

    # --- Compliance & Autodetect ---
    def _check_compliance(rulepack_id: str = "es_cte_sua_si", metrics: dict[str, Any] | None = None) -> dict[str, Any]:
        res = evaluate_rulepack(GLOBAL_STATE.backend, pack_id=rulepack_id, measured_metrics=metrics)
        res["disclaimer"] = PROFESSIONAL_DISCLAIMER_ES
        return res

    mcp.add_tool(
        _check_compliance,
        name="cad_check_compliance",
        description="Audit active CAD model & metrics against YAML rulepacks (CTE-SUA, REBT, ICT, ISO 19650).",
        annotations=RO_ANNOT,
    )

    def _autodetect_mode(prompt_hint: str = "", filenames: list[str] | None = None) -> dict[str, Any]:
        layers = [str(ly.get("name", "")) for ly in GLOBAL_STATE.backend.list_layers()]
        return autodetect_mode_from_context(
            prompt_text=prompt_hint,
            layer_names=layers,
            filenames=filenames or [],
        )

    mcp.add_tool(
        _autodetect_mode,
        name="cad_autodetect_mode",
        description="Recommend best profession mode(s) from project files, CAD layers, and prompt context.",
        annotations=RO_ANNOT,
    )

    # --- Academic & Professional Roles ---
    if p in ("default", "all", "student", "professor", "core"):

        def _student_scaffold(
            student_name: str = "Estudiante",
            course_module: str = "Expresión Gráfica",
            specialty: str = "arquitectura",
            paper_size: str = "A3",
        ) -> dict[str, Any]:
            with TrackedOperation("cad_student_scaffold", {"student": student_name, "paper_size": paper_size}):
                return cad_student_scaffold(
                    GLOBAL_STATE.backend,
                    student_name=student_name,
                    course_module=course_module,
                    specialty=specialty,
                    paper_size=paper_size,
                )

        mcp.add_tool(
            _student_scaffold,
            name="cad_student_scaffold",
            description="Prepare normalized sheet, title block & layers for a student without drawing the solution.",
            annotations=MUT_ANNOT,
        )

        def _student_mentor(hint_level: int = 1, lang: str = "es") -> dict[str, Any]:
            return cad_student_mentor_check(GLOBAL_STATE.backend, hint_level=hint_level, lang=lang)

        mcp.add_tool(
            _student_mentor,
            name="cad_student_mentor_check",
            description="Pedagogical CAD review with progressive hints (1-3) without revealing the solution.",
            annotations=RO_ANNOT,
        )

        def _explain_dwg(dxf_path: str | None = None) -> dict[str, Any]:
            if dxf_path:
                tmp = DxfBackend()
                tmp.load_dxf(dxf_path)
                return cad_explain_drawing(tmp)
            return cad_explain_drawing(GLOBAL_STATE.backend)

        mcp.add_tool(
            _explain_dwg,
            name="cad_explain_drawing",
            description="Explain layers, blocks, projections, and construction steps of an existing DXF drawing.",
            annotations=RO_ANNOT,
        )

    if p in ("default", "all", "professor"):

        def _prof_batch_grade(
            submissions_dir: str,
            solution_dxf_path: str,
            output_dir: str,
            tolerance: float = 0.06,
            anonymize_gdpr: bool = True,
        ) -> dict[str, Any]:
            return cad_professor_batch_grade(
                submissions_dir=submissions_dir,
                solution_dxf_path=solution_dxf_path,
                output_dir=output_dir,
                tolerance=tolerance,
                anonymize_gdpr=anonymize_gdpr,
            )

        mcp.add_tool(
            _prof_batch_grade,
            name="cad_professor_batch_grade",
            description="Batch-grade a folder of student DXFs, writing _CORREGIDO sheets, PNGs & XLSX/MD acta.",
            annotations=MUT_ANNOT,
        )

        def _prof_similarity(
            submissions_dir: str,
            anonymize_gdpr: bool = True,
            output_heatmap_png: str | None = None,
        ) -> dict[str, Any]:
            files: list[str | Path] = [
                f for f in sorted(Path(submissions_dir).glob("*.dxf")) if not f.stem.endswith("_CORREGIDO")
            ]
            return cad_professor_similarity_check(
                submission_paths=files,
                anonymize_gdpr=anonymize_gdpr,
                heatmap_output_path=output_heatmap_png,
            )

        mcp.add_tool(
            _prof_similarity,
            name="cad_professor_similarity_check",
            description="Compute scale/rotation/translation-invariant geometric similarity indicators & heatmap.",
            annotations=RO_ANNOT,
        )

    if p in ("default", "all", "pro", "bim", "core"):

        def _pro_bom(output_dir: str, project_title: str = "PROYECTO CADFLOW") -> dict[str, Any]:
            return cad_pro_extract_bom(GLOBAL_STATE.backend, output_dir=output_dir, project_title=project_title)

        mcp.add_tool(
            _pro_bom,
            name="cad_pro_extract_bom",
            description="Extract CAD takeoffs directly to FIEBDC-3 (.bc3) and formula-driven Excel (.xlsx).",
            annotations=MUT_ANNOT,
        )

        def _pro_diff(rev_a_dxf: str, rev_b_dxf: str, output_png: str | None = None) -> dict[str, Any]:
            return cad_pro_dwg_diff(rev_a_dxf=rev_a_dxf, rev_b_dxf=rev_b_dxf, output_diff_png=output_png)

        mcp.add_tool(
            _pro_diff,
            name="cad_pro_dwg_diff",
            description="Compare Rev A vs Rev B DXF geometries and render green/red visual delta sheet.",
            annotations=RO_ANNOT,
        )

        def _approval_transition(
            deliverable_id: str,
            target_state: ApprovalState,
            reviewer: str,
            comment: str = "",
            title: str = "Entregable Técnico",
        ) -> dict[str, Any]:
            if deliverable_id not in GLOBAL_APPROVALS.items:
                GLOBAL_APPROVALS.register_deliverable(
                    deliverable_id=deliverable_id,
                    title=title,
                    state_hash=GLOBAL_STATE.backend.compute_state_hash(),
                    author=reviewer,
                )
            return GLOBAL_APPROVALS.transition(
                deliverable_id=deliverable_id,
                target_state=target_state,
                reviewer=reviewer,
                comment=comment,
            )

        mcp.add_tool(
            _approval_transition,
            name="cad_approval_transition",
            description="Advance deliverable state (borrador->revision->aprobado->emitido) with SHA-256 audit lock.",
            annotations=MUT_ANNOT,
        )

    # --- Studio Automation Workflows & Multi-Agent ---
    def _workflow_run(
        workflow_id_or_path: str,
        inputs: dict[str, Any] | None = None,
        dry_run: bool = False,
        human_approved: bool = False,
    ) -> dict[str, Any]:
        p_wf = Path(workflow_id_or_path)
        if not p_wf.exists():
            p_wf = Path("workflows") / f"{workflow_id_or_path}.cadflow.yaml"
        if p_wf.exists():
            spec = load_workflow_yaml(p_wf)
        else:
            all_wfs = build_builtin_workflow_specs()
            if workflow_id_or_path not in all_wfs:
                raise ValueError(f"Unknown workflow '{workflow_id_or_path}'")
            spec = all_wfs[workflow_id_or_path]
        return execute_workflow(
            spec,
            runtime_inputs=inputs,
            backend=GLOBAL_STATE.backend,
            dry_run=dry_run,
            human_approved=human_approved,
        )

    mcp.add_tool(
        _workflow_run,
        name="cad_workflow_run",
        description="Execute one of 62 declarative .cadflow.yaml studio workflows with retries & checkpoints.",
        annotations=MUT_ANNOT,
    )

    def _wf_from_prompt(prompt: str) -> dict[str, Any]:
        return cad_workflow_from_prompt(prompt)

    mcp.add_tool(
        _wf_from_prompt,
        name="cad_workflow_from_prompt",
        description="Draft a declarative .cadflow.yaml workflow from natural language (requires human approval).",
        annotations=RO_ANNOT,
    )

    def _macro_rec(macro_name: str = "recorded_macro") -> dict[str, Any]:
        return cad_macro_record(macro_name=macro_name)

    mcp.add_tool(
        _macro_rec,
        name="cad_macro_record",
        description="Convert recent interactive CAD operations into a parameterized .cadflow.yaml workflow.",
        annotations=IDEMP_MUT_ANNOT,
    )

    def _multiagent_run(goal: str, max_token_budget: int = 8000) -> dict[str, Any]:
        return run_multiagent_studio_pipeline(goal=goal, backend=GLOBAL_STATE.backend, max_token_budget=max_token_budget)

    mcp.add_tool(
        _multiagent_run,
        name="cad_multiagent_run",
        description="Run supervised Planner->Drafter->Checker->Estimator->Documenter multi-agent QA pipeline.",
        annotations=MUT_ANNOT,
    )

    # --- Multi-Format Exporters & Intelligence (F1 + F6) ---
    def _convert_format(
        output_path: str,
        source_dxf_path: str | None = None,
        source_epsg: str | None = None,
    ) -> dict[str, Any]:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        if source_dxf_path:
            return convert_cad_format(source_dxf_path, out)
        doc = GLOBAL_STATE.backend.export_ezdxf_doc()
        ext = out.suffix.lower()
        if ext == ".ifc":
            return export_ifc_document(doc, out)
        if ext in (".stl", ".obj", ".glb", ".gltf", ".3mf"):
            return export_mesh_3d(doc, out)
        if ext in (".step", ".stp"):
            return export_step_ap214(doc, out)
        if ext in (".usda", ".usd"):
            return export_usda_scene(doc, out)
        if ext == ".geojson":
            return export_geojson(doc, out, source_epsg=source_epsg)
        if ext in (".gcode", ".nc"):
            return export_gcode_25d(doc, out)
        tmp_dxf = out.with_suffix(".tmp.dxf")
        doc.saveas(tmp_dxf)
        try:
            return convert_cad_format(tmp_dxf, out)
        finally:
            tmp_dxf.unlink(missing_ok=True)

    mcp.add_tool(
        _convert_format,
        name="cad_convert_format",
        description="Export active CAD model or DXF to IFC4, STEP, STL, GLB, 3MF, USDA, GeoJSON or G-code.",
        annotations=MUT_ANNOT,
    )

    def _scan_to_bim(
        points_xyz: list[tuple[float, float, float]],
        output_heatmap_png: str | None = None,
    ) -> dict[str, Any]:
        with TrackedOperation("cad_scan_to_bim", {"points": len(points_xyz)}):
            return cad_scan_to_bim(
                GLOBAL_STATE.backend,
                points_xyz=points_xyz,
                heatmap_output_path=output_heatmap_png,
            )

    mcp.add_tool(
        _scan_to_bim,
        name="cad_scan_to_bim",
        description="RANSAC point-cloud wall/plane extraction with RMSE deviation metrics and heatmap.",
        annotations=MUT_ANNOT,
    )

    def _sketch_to_plan(image_path: str, scale_m_per_px: float = 0.025) -> dict[str, Any]:
        with TrackedOperation("cad_sketch_to_plan", {"image_path": image_path}):
            return cad_sketch_to_plan(GLOBAL_STATE.backend, image_path=image_path, scale_m_per_px=scale_m_per_px)

    mcp.add_tool(
        _sketch_to_plan,
        name="cad_sketch_to_plan",
        description="Convert hand-drawn floorplan raster image into Manhattan-orthogonalized CAD walls.",
        annotations=MUT_ANNOT,
    )

    def _space_planning(width_m: float = 12.0, depth_m: float = 8.0, draw_best: bool = True) -> dict[str, Any]:
        with TrackedOperation("cad_space_planning", {"width_m": width_m, "depth_m": depth_m}, mutate_cad=draw_best):
            return generative_space_planning(
                GLOBAL_STATE.backend,
                width_m=width_m,
                depth_m=depth_m,
                draw_best=draw_best,
            )

    mcp.add_tool(
        _space_planning,
        name="cad_space_planning",
        description="Generate multi-objective architectural room layouts optimizing solar orientation & area.",
        annotations=MUT_ANNOT,
    )

    def _route_astar(
        start: tuple[int, int] = (1, 1),
        goal: tuple[int, int] = (18, 12),
        grid_cols: int = 20,
        grid_rows: int = 14,
        obstacles: list[tuple[int, int, int, int]] | None = None,
        layer: str = "E-POWR",
    ) -> dict[str, Any]:
        with TrackedOperation("cad_route_astar", {"start": start, "goal": goal}):
            return route_optimal_astar(
                GLOBAL_STATE.backend,
                start=start,
                goal=goal,
                grid_cols=grid_cols,
                grid_rows=grid_rows,
                obstacles=obstacles,
                layer=layer,
            )

    mcp.add_tool(
        _route_astar,
        name="cad_route_astar",
        description="Route obstacle-avoiding MEP/piping/cable-tray orthogonal path via A* graph search.",
        annotations=MUT_ANNOT,
    )

    def _semantic_diff(rev_a_dxf: str, rev_b_dxf: str) -> dict[str, Any]:
        return semantic_version_diff(rev_a_dxf, rev_b_dxf)

    mcp.add_tool(
        _semantic_diff,
        name="cad_semantic_diff",
        description="Produce natural-language engineering change summary between two DXF revisions.",
        annotations=RO_ANNOT,
    )

    def _plan_checker(
        stated_memory_area_m2: float | None = None,
        stated_budget_area_m2: float | None = None,
    ) -> dict[str, Any]:
        return automated_plan_checker(
            GLOBAL_STATE.backend,
            stated_memory_area_m2=stated_memory_area_m2,
            stated_budget_area_m2=stated_budget_area_m2,
        )

    mcp.add_tool(
        _plan_checker,
        name="cad_plan_checker",
        description="Cross-check coherence across active CAD drawing, technical memory area & budget BOM.",
        annotations=RO_ANNOT,
    )

    def _rag_index(doc_id: str, content: str) -> dict[str, Any]:
        count = _GLOBAL_RAG.index_text(doc_id=doc_id, content=content)
        return {"indexed_paragraphs": count, "copyright_notice": RAG_COPYRIGHT_NOTICE}

    mcp.add_tool(
        _rag_index,
        name="cad_rag_index",
        description="Index user-supplied local normative/technical excerpts into local TF-IDF RAG store.",
        annotations=IDEMP_MUT_ANNOT,
    )

    def _rag_query(question: str, top_k: int = 3) -> dict[str, Any]:
        return _GLOBAL_RAG.query(question, top_k=top_k)

    mcp.add_tool(
        _rag_query,
        name="cad_rag_query",
        description="Query indexed local normative documents returning exact section citations.",
        annotations=RO_ANNOT,
    )

    # --- Swiss Minimalist Axonometric & Competition Presentation Generators ---
    def _axon_wireframe(
        width_m: float = 12.0,
        depth_m: float = 9.0,
        wall_height_m: float = 2.9,
        projection: AxonProjectionMode = "isometric_30",
        grid_extension_cells: int = 7,
    ) -> dict[str, Any]:
        with TrackedOperation("cad_generate_axonometric_wireframe", {"width_m": width_m, "projection": projection}):
            return generate_axonometric_wireframe(
                GLOBAL_STATE.backend,
                width_m=width_m,
                depth_m=depth_m,
                wall_height_m=wall_height_m,
                projection=projection,
                grid_extension_cells=grid_extension_cells,
            )

    mcp.add_tool(
        _axon_wireframe,
        name="cad_generate_axonometric_wireframe",
        description="Generate Swiss-minimalist isometric/military CAD wireframe with cyan construction grid.",
        annotations=MUT_ANNOT,
    )

    def _exploded_bim(width_m: float = 10.0, depth_m: float = 7.5, tier_gap_m: float = 4.6) -> dict[str, Any]:
        with TrackedOperation("cad_generate_exploded_bim_diagram", {"width_m": width_m, "tier_gap_m": tier_gap_m}):
            return generate_exploded_bim_axonometric(
                GLOBAL_STATE.backend,
                width_m=width_m,
                depth_m=depth_m,
                tier_gap_m=tier_gap_m,
            )

    mcp.add_tool(
        _exploded_bim,
        name="cad_generate_exploded_bim_diagram",
        description="Generate 4-tier exploded axonometric BIM diagram (Grid, Walls, MEP/ICT, Space-Frame Roof).",
        annotations=MUT_ANNOT,
    )

    def _competition_board(
        project_name: str = "PAVILION ZURICH // 04",
        width_m: float = 10.8,
        depth_m: float = 7.6,
    ) -> dict[str, Any]:
        with TrackedOperation("cad_generate_swiss_competition_board", {"project": project_name}):
            return generate_swiss_competition_board(
                GLOBAL_STATE.backend,
                project_name=project_name,
                width_m=width_m,
                depth_m=depth_m,
            )

    mcp.add_tool(
        _competition_board,
        name="cad_generate_swiss_competition_board",
        description="Compose A1 Golden-Ratio Swiss architectural competition board (Plan + Elevation + Axonometric).",
        annotations=MUT_ANNOT,
    )

    def _style_polish() -> dict[str, Any]:
        with TrackedOperation("cad_minimalist_style_polish", {}):
            return apply_minimalist_style_polish(GLOBAL_STATE.backend)

    mcp.add_tool(
        _style_polish,
        name="cad_minimalist_style_polish",
        description="Normalize CAD layers to ultra-fine Swiss hairline lineweights & obsidian-cyan palette.",
        annotations=IDEMP_MUT_ANNOT,
    )

    # Optionally expose every modular catalog tool directly when profile == 'all'
    if p == "all":
        for spec in MODULAR_TOOL_CATALOG.values():

            def _make_direct_runner(t_name: str) -> Any:
                def _runner(
                    x: float = 0.0,
                    y: float = 0.0,
                    width: float = 4.0,
                    depth: float = 3.0,
                    value: float = 10.0,
                    count: int = 4,
                    unit: str = "m",
                    label: str = "ITEM-01",
                ) -> dict[str, Any]:
                    return invoke_catalog_tool(
                        t_name,
                        {
                            "x": x,
                            "y": y,
                            "width": width,
                            "depth": depth,
                            "value": value,
                            "count": count,
                            "unit": unit,
                            "label": label,
                        },
                        backend=GLOBAL_STATE.backend,
                    )

                return _runner

            mcp.add_tool(
                _make_direct_runner(spec.name),
                name=spec.name,
                description=spec.description,
                annotations=RO_ANNOT if spec.read_only else MUT_ANNOT,
            )

    # =========================================================================
    # MCP RESOURCES (v5.0 URI Templates)
    # =========================================================================

    @mcp.resource(
        "cad://project/{project_id}/summary",
        name="CAD Project Compact Summary",
        description="Token-bounded project state summary, bounding box, active modes, and state_hash.",
        mime_type="application/json",
    )
    def res_project_summary(project_id: str) -> str:
        payload = cad_inspect_summary(GLOBAL_STATE.backend, max_tokens=600)
        payload["project_id"] = project_id
        payload["modes"] = GLOBAL_MODES.active_ids
        return json.dumps(payload, indent=2, ensure_ascii=False)

    @mcp.resource(
        "cad://project/{project_id}/layers",
        name="CAD Project Layers",
        description="Active project layer hierarchy and properties.",
        mime_type="application/json",
    )
    def res_project_layers(project_id: str) -> str:
        return json.dumps(
            {"project_id": project_id, "layers": GLOBAL_STATE.backend.list_layers()},
            indent=2,
            ensure_ascii=False,
        )

    @mcp.resource(
        "cad://rulepacks/{country}/{norm}",
        name="Normative YAML Rulepack",
        description="Declarative normative verification rules (es/cte-sua, es/rebt, es/ict, iso/iso_19650).",
        mime_type="application/json",
    )
    def res_rulepack(country: str, norm: str) -> str:
        rp = load_rulepack(f"{country}/{norm}" if Path(f"rulepacks/{country}/{norm}.yaml").exists() else norm)
        return json.dumps(rp, indent=2, ensure_ascii=False)

    @mcp.resource(
        "cad://symbols/{category}",
        name="Normalized CAD Symbol Catalog",
        description="Normalized symbols by discipline category.",
        mime_type="application/json",
    )
    def res_symbols(category: str) -> str:
        syms = list_all_symbols(category=None if category == "all" else category)
        return json.dumps({"category": category, "count": len(syms), "symbols": syms}, indent=2, ensure_ascii=False)

    # =========================================================================
    # MCP PROMPTS (v5.0 Profession & Role Prompts)
    # =========================================================================

    @mcp.prompt(name="alumno_revisar_plano", description="Revisión pedagógica progresiva de una práctica CAD sin revelar la solución.")
    def prompt_alumno_revisar(nivel_pista: int = 1) -> str:
        return (
            "Actúa como tutor docente en Modo Alumno:\n"
            "1. Llama a `cad_set_mode(modes=['alumno'])`.\n"
            f"2. Ejecuta `cad_student_mentor_check(hint_level={nivel_pista})`.\n"
            "3. Explica con claridad qué capas, grosores o bloques deben revisarse sin dibujar ni regalar la solución."
        )

    @mcp.prompt(name="profesor_corregir_carpeta", description="Corrección automática en lote de entregas DXF con rúbrica, acta XLSX y mapa de similitud.")
    def prompt_profesor_corregir(carpeta_entregas: str = "entregas/", solucion_dxf: str = "solucion.dxf") -> str:
        return (
            "Actúa en Modo Profesor respetando RGPD:\n"
            "1. Llama a `cad_set_mode(modes=['profesor'])`.\n"
            f"2. Ejecuta `cad_professor_batch_grade(submissions_dir='{carpeta_entregas}', solution_dxf_path='{solucion_dxf}', output_dir='correccion/', anonymize_gdpr=True)`.\n"
            f"3. Ejecuta `cad_professor_similarity_check(submissions_dir='{carpeta_entregas}')` recordando que el informe muestra indicadores geométricos y nunca un veredicto automático."
        )

    @mcp.prompt(name="pro_preparar_visado", description="Auditoría pre-entrega ISO 19650 / CTE, extracción BC3+XLSX y bloqueo con huella SHA-256.")
    def prompt_pro_visado(codigo_expediente: str = "EXP-2026-001") -> str:
        return (
            f"Prepara el expediente `{codigo_expediente}` para revisión colegial:\n"
            "1. Activa `cad_set_mode(modes=['arquitecto', 'bim_manager'], stack=True)`.\n"
            "2. Verifica cumplimiento mediante `cad_check_compliance(rulepack_id='es_cte_sua_si')` y `cad_check_compliance(rulepack_id='iso_19650_128_7200')`.\n"
            f"3. Genera mediciones BC3 y Excel con `cad_pro_extract_bom(output_dir='entregables/{codigo_expediente}', project_title='{codigo_expediente}')`.\n"
            "4. Registra transición a `revision` con `cad_approval_transition` e incluye siempre el aviso de responsabilidad técnica."
        )

    @mcp.prompt(name="crear_vivienda_completa", description="Diseño completo de vivienda en una sola operación batch + validación CTE-SUA + IFC4 + BC3.")
    def prompt_vivienda_completa(ancho_m: float = 12.0, fondo_m: float = 9.0) -> str:
        return (
            f"Diseña y documenta una vivienda de {ancho_m}x{fondo_m} m minimizando tokens:\n"
            "1. Previsualiza plan con `cad_plan(goal='vivienda completa con cotas, superficies, IFC4 y presupuesto BC3')`.\n"
            f"2. Genera distribución candidata con `cad_space_planning(width_m={ancho_m}, depth_m={fondo_m})`.\n"
            "3. Ejecuta geometría en una sola llamada `cad_batch_execute` y valida con `cad_check_compliance(rulepack_id='es_cte_sua_si')`.\n"
            "4. Exporta modelo `cad_convert_format(output_path='artifacts/vivienda.ifc')`."
        )

    @mcp.prompt(name="ict_proyecto_edificio", description="Proyecto de Infraestructura Común de Telecomunicaciones (RD 346/2011) con validación ICT.")
    def prompt_ict_edificio(plantas: int = 5, viviendas_por_planta: int = 4) -> str:
        return (
            f"Desarrolla esquema y canalizaciones ICT para edificio de {plantas} plantas ({viviendas_por_planta} viv/planta):\n"
            "1. Activa `cad_set_mode(modes=['ingeniero_telecom_ict'])`.\n"
            "2. Aplica preset `cad_apply_preset(preset_name='telecom_ict_building')` y busca herramientas ICT con `cad_search_tools(query='ict')`.\n"
            "3. Verifica RITI/RITS, PAU y tomas por estancia con `cad_check_compliance(rulepack_id='es_ict_rd346_2011')`."
        )

    @mcp.prompt(name="unifilar_vivienda", description="Esquema unifilar BT conforme a REBT ITC-BT-25 con caída de tensión y cuadro de cargas.")
    def prompt_unifilar_vivienda(grado_electrificacion: str = "elevada") -> str:
        return (
            f"Genera esquema unifilar para vivienda con electrificación `{grado_electrificacion}`:\n"
            "1. Activa `cad_set_mode(modes=['ingeniero_electrico'])`.\n"
            "2. Aplica preset `cad_apply_preset(preset_name='electrical_unifilar_12c')` y calcula caída de tensión con `calc_electrical_circuit`.\n"
            "3. Valida cumplimiento con `cad_check_compliance(rulepack_id='es_rebt_rd842_2002')`."
        )

    @mcp.prompt(name="topografia_desde_puntos", description="Levantamiento topográfico, curvas de nivel, transformación ETRS89 EPSG:25830 y exportación GeoJSON.")
    def prompt_topografia_puntos() -> str:
        return (
            "Procesa nube de puntos topográficos:\n"
            "1. Activa `cad_set_mode(modes=['topografo_gis'])`.\n"
            "2. Genera MDT y curvas maestras/ordinarias con `generate_topographic_contour_map`.\n"
            "3. Exporta cartografía georreferenciada con `cad_convert_format(output_path='artifacts/topo_25830.geojson', source_epsg='EPSG:25830')`."
        )
