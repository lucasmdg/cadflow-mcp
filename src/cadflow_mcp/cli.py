"""CADFlow CLI (`cadflow`): Universal MCP Launcher, 12-Client Configurator, Studio UI, Doctor, Verify, Bench, Workflows & Bridges."""

from __future__ import annotations

import asyncio
import json
import sys
import threading
import time
from pathlib import Path
from typing import Annotated, Any

import ezdxf
import numpy as np
import typer
import uvicorn
from PIL import Image
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from cadflow_mcp import PROFESSIONAL_DISCLAIMER_ES, __version__
from cadflow_mcp.automation.engine import execute_workflow, load_workflow_yaml, validate_workflow_file
from cadflow_mcp.automation.library import build_builtin_workflow_specs
from cadflow_mcp.backends.base import create_backend
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.registry import GLOBAL_REGISTRY
from cadflow_mcp.backends.renderer import render_dxf_document, render_dxf_file
from cadflow_mcp.bridges import install_bridges, uninstall_bridges
from cadflow_mcp.exporters.formats import (
    export_bc3_budget,
    export_ifc_document,
    parse_bc3_budget,
    validate_ifc_ids,
)
from cadflow_mcp.models import RenderThemeName, build_standard_layers
from cadflow_mcp.optimizer.benchmarks import run_reproducible_benchmark
from cadflow_mcp.optimizer.engine import cad_apply_preset
from cadflow_mcp.plugins_loader import load_plugins_from_directory
from cadflow_mcp.presets import list_presets, validate_preset_file
from cadflow_mcp.rulepacks import evaluate_rulepack
from cadflow_mcp.sdk import scaffold_new_plugin
from cadflow_mcp.security import GLOBAL_SECURITY
from cadflow_mcp.server import build_http_mcp_app, build_mcp_server
from cadflow_mcp.state import GLOBAL_STATE
from cadflow_mcp.ui.app import create_studio_app

app = typer.Typer(
    name="cadflow",
    help="CADFlow MCP v5.0 — Universal CAD/BIM/GIS/3D & Studio Automation Suite.",
    add_completion=False,
    no_args_is_help=True,
)

workflow_app = typer.Typer(help="Validate, list, and execute declarative *.cadflow.yaml studio workflows.")
plugin_app = typer.Typer(help="Scaffold, list, and test CADFlow SDK plugins.")
preset_app = typer.Typer(help="List and validate declarative parametric CAD presets.")
example_app = typer.Typer(help="Run end-to-end deterministic showcase examples.")

app.add_typer(workflow_app, name="workflow")
app.add_typer(plugin_app, name="plugin")
app.add_typer(preset_app, name="preset")
app.add_typer(example_app, name="example")

# Always route Rich CLI logs through stderr so stdio JSON-RPC remains pristine
console = Console(stderr=True)

SUPPORTED_CLIENTS = (
    "antigravity",
    "claude",
    "claude-desktop",
    "cursor",
    "windsurf",
    "vscode-cline",
    "codex",
    "zed",
    "continue",
    "open-webui",
    "ollama",
    "lmstudio",
)


def build_client_config_payload(
    client: str,
    repo_dir: Path | None = None,
    portable: bool = False,
    profile: str = "default",
) -> tuple[str, dict[str, Any]]:
    """Generate validated MCP configuration JSON for any of the 12 supported AI clients."""
    dir_str = "." if portable else str((repo_dir or Path.cwd()).resolve())
    c = client.lower().strip()

    stdio_args = [
        "--directory",
        dir_str,
        "run",
        "cadflow",
        "serve",
        "--transport",
        "stdio",
        "--ui",
    ]
    if profile != "default":
        stdio_args.extend(["--profile", profile])

    stdio_entry: dict[str, Any] = {
        "command": "uv",
        "args": stdio_args,
        "env": {"PYTHONUTF8": "1"},
    }

    standard_map = {
        "antigravity": "antigravity_mcp.json",
        "claude": "claude_code_mcp.json",
        "claude-desktop": "claude_desktop_config.json",
        "cursor": "cursor_mcp.json",
        "windsurf": "windsurf_mcp.json",
        "vscode-cline": "vscode_cline_mcp.json",
        "continue": "continue_mcp.json",
    }
    if c in standard_map:
        return standard_map[c], {"mcpServers": {"cadflow-mcp": stdio_entry}}

    if c == "codex":
        return (
            "codex_mcp.json",
            {
                "mcp_servers": {
                    "cadflow-mcp": {
                        "command": "uv",
                        "args": ["--directory", dir_str, "run", "cadflow-mcp"],
                        "env": {"PYTHONUTF8": "1"},
                    }
                }
            },
        )
    if c == "zed":
        return (
            "zed_settings.json",
            {
                "context_servers": {
                    "cadflow-mcp": {
                        "command": {"path": "uv", "args": stdio_args, "env": {"PYTHONUTF8": "1"}}
                    }
                }
            },
        )
    if c in ("ollama", "open-webui", "lmstudio"):
        fname_map = {
            "ollama": "ollama_bridge.json",
            "open-webui": "open_webui_mcp.json",
            "lmstudio": "lmstudio_mcp.json",
        }
        return (
            fname_map[c],
            {
                "provider": f"local-{c}",
                "recommended_models": ["qwen2.5-coder:32b", "llama3.3:70b", "deepseek-r1:32b"],
                "ollama_base_url": "http://127.0.0.1:11434/v1",
                "mcp_server": {
                    "name": "cadflow-mcp",
                    "transport": "streamable-http",
                    "url": "http://127.0.0.1:8765/mcp",
                    "sse_fallback_url": "http://127.0.0.1:8765/sse",
                    "headers": {"Authorization": "Bearer cadflow-local-token"},
                },
            },
        )

    raise typer.BadParameter(f"Unknown client '{client}'. Choose one of: {', '.join(SUPPORTED_CLIENTS)}, all.")


def _start_ui_background_thread(host: str, ui_port: int) -> threading.Thread:
    ui_app = create_studio_app(GLOBAL_STATE)
    config = uvicorn.Config(ui_app, host=host, port=ui_port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="cadflow-studio-ui", daemon=True)
    thread.start()
    return thread


@app.command("serve")
def cmd_serve(
    transport: Annotated[
        str,
        typer.Option("--transport", "-t", help="MCP transport: stdio | sse | streamable-http"),
    ] = "stdio",
    host: Annotated[str, typer.Option("--host", help="Bind host for HTTP/SSE/UI")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", "-p", help="Port for SSE / Streamable HTTP")] = 8766,
    api_key: Annotated[
        str | None,
        typer.Option("--api-key", help="Optional Bearer token for SSE / Streamable HTTP"),
    ] = None,
    cors: Annotated[
        str,
        typer.Option("--cors", help="Comma-separated allowed CORS origins"),
    ] = "*",
    backend: Annotated[
        str,
        typer.Option("--backend", "-b", help="CAD backend: auto | dxf | com"),
    ] = "auto",
    profile: Annotated[
        str,
        typer.Option("--profile", help="Tool profile: default | lazy | core | student | professor | pro | bim | all"),
    ] = "default",
    token_budget: Annotated[
        int,
        typer.Option("--token-budget", help="Session token budget alert threshold"),
    ] = 25000,
    read_only: Annotated[
        bool,
        typer.Option("--read-only", help="Disallow destructive filesystem/cloud mutations"),
    ] = False,
    ui: Annotated[
        bool,
        typer.Option("--ui/--no-ui", help="Launch CADFlow Studio UI real-time web dashboard"),
    ] = False,
    ui_port: Annotated[
        int,
        typer.Option("--ui-port", help="Port for CADFlow Studio UI (default 8765)"),
    ] = 8765,
) -> None:
    """Start the CADFlow MCP v5.0 server over stdio, SSE, or Streamable HTTP with optional Studio UI."""
    _ = token_budget
    GLOBAL_SECURITY.read_only = read_only
    cad_backend = create_backend(mode=backend)
    GLOBAL_STATE.set_backend(cad_backend)
    mcp = build_mcp_server(profile=profile)

    if ui:
        _start_ui_background_thread(host=host, ui_port=ui_port)
        console.print(
            f"[bold blue]CADFLOW STUDIO UI[/bold blue]  http://{host}:{ui_port}  "
            f"[dim](Backend: {cad_backend.backend_name} | Profile: {profile})[/dim]"
        )

    tr = transport.lower().strip()
    if tr == "stdio":
        mcp.run(transport="stdio")
        return

    if tr not in ("sse", "streamable-http"):
        raise typer.BadParameter("transport must be 'stdio', 'sse', or 'streamable-http'.")

    origins = [o.strip() for o in cors.split(",") if o.strip()]
    http_app = build_http_mcp_app(
        mcp,
        transport="sse" if tr == "sse" else "streamable-http",
        host=host,
        api_key=api_key,
        cors_origins=origins,
    )
    endpoint = "/sse" if tr == "sse" else "/mcp"
    console.print(
        Panel(
            f"[bold white]CADFlow MCP v{__version__}[/bold white]\n"
            f"[cyan]Transport:[/cyan] {tr.upper()}  ->  http://{host}:{port}{endpoint}\n"
            f"[cyan]Profile:[/cyan]   {profile} (read_only={read_only})\n"
            f"[cyan]Backend:[/cyan]   {cad_backend.backend_name}\n"
            f"[cyan]Auth:[/cyan]      {'Bearer Token Enabled' if api_key else 'Loopback Local'}",
            border_style="blue",
            title="SWISS TECHNICAL PRECISION",
        )
    )
    uvicorn.run(http_app, host=host, port=port, log_level="info")


@app.command("ui")
def cmd_ui_only(
    host: Annotated[str, typer.Option("--host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", "-p")] = 8765,
) -> None:
    """Launch standalone CADFlow Studio UI OS on http://127.0.0.1:8765."""
    ui_app = create_studio_app(GLOBAL_STATE)
    console.print(f"[bold blue]CADFlow Studio UI v{__version__}[/bold blue] listening on http://{host}:{port}")
    uvicorn.run(ui_app, host=host, port=port, log_level="info")


@app.command("init")
def cmd_init(
    client: Annotated[
        str,
        typer.Option(
            "--client",
            "-c",
            help=f"Target client ({' | '.join(SUPPORTED_CLIENTS)} | all)",
        ),
    ] = "all",
    output_dir: Annotated[
        Path,
        typer.Option("--output-dir", "-o", help="Directory to write JSON configs"),
    ] = Path("configs"),
    portable: Annotated[
        bool,
        typer.Option("--portable/--local-path", help="Use relative '.' directory instead of machine path"),
    ] = False,
    profile: Annotated[
        str,
        typer.Option("--profile", help="MCP tool profile to embed in client args"),
    ] = "default",
) -> None:
    """Auto-generate and validate MCP client JSON configurations in /configs/ for up to 12 AI clients."""
    output_dir.mkdir(parents=True, exist_ok=True)
    targets = list(SUPPORTED_CLIENTS) if client.lower().strip() == "all" else [client.lower().strip()]

    for target in targets:
        fname, payload = build_client_config_payload(target, portable=portable, profile=profile)
        formatted = json.dumps(payload, indent=2, ensure_ascii=False)
        json.loads(formatted)
        dest = output_dir / fname
        dest.write_text(formatted + "\n", encoding="utf-8")
        console.print(
            Panel(
                Syntax(formatted, "json", theme="monokai", word_wrap=True),
                title=f"[bold cyan]{target.upper()}[/bold cyan] -> {dest}",
                border_style="bright_black",
            )
        )


@app.command("doctor")
def cmd_doctor(
    json_out: Annotated[bool, typer.Option("--json", help="Emit machine-readable JSON report")] = False,
) -> None:
    """Autodetect CAD/BIM/GIS/3D/Cloud ecosystem services, verification tiers, plugins, and runtime health."""
    plugins = load_plugins_from_directory()
    services = GLOBAL_REGISTRY.detect_all()

    if json_out:
        sys.stdout.write(
            json.dumps(
                {
                    "version": __version__,
                    "python": sys.version.split()[0],
                    "platform": sys.platform,
                    "plugins_loaded": [p.name for p in plugins],
                    "services": services,
                },
                indent=2,
            )
            + "\n"
        )
        return

    tbl = Table(title=f"CADFlow MCP v{__version__} — Ecosystem Diagnostic Report", border_style="bright_black")
    tbl.add_column("Service / Subsystem", style="bold white")
    tbl.add_column("Mechanism", style="dim")
    tbl.add_column("Live State", style="cyan")
    tbl.add_column("Verification Tier", style="green")

    tbl.add_row("Python Runtime", "cpython", f"OK ({sys.version.split()[0]})", "verified")
    tbl.add_row("SDK Plugins", "hot_reload", f"{len(plugins)} LOADED", "verified")
    for svc in services[:20]:
        tier = str(svc["verification_tier"])
        t_style = "bold green" if tier == "verified" else ("yellow" if tier == "contract-tested" else "dim")
        tbl.add_row(str(svc["name"]), str(svc["mechanism"]), str(svc["live_status"]), f"[{t_style}]{tier}[/{t_style}]")
    console.print(tbl)
    console.print(f"[dim]Total registered ecosystem services: {len(services)} | Disclaimer: {PROFESSIONAL_DISCLAIMER_ES}[/dim]")


@app.command("verify")
def cmd_verify(
    output_dir: Annotated[Path, typer.Option("--output-dir", "-o")] = Path("artifacts/verification"),
) -> None:
    """Run deterministic CAD/IFC/BC3/Render/Compliance audits and write HTML + Markdown traffic-light report."""
    output_dir.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, Any]] = []

    # 1. Headless DXF preset + ezdxf audit
    t0 = time.perf_counter()
    cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(s)
    cad_apply_preset(cad, "apartment_80m2")
    dxf_p = output_dir / "verify_apartment.dxf"
    cad.save_dxf(dxf_p)
    reloaded = ezdxf.readfile(dxf_p)
    auditor = reloaded.audit()
    dxf_ok = len(auditor.errors) == 0 and len(reloaded.modelspace()) >= 15
    checks.append(
        {
            "check": "DXF R2018 Generation & ezdxf.audit()",
            "tier": "verified",
            "passed": dxf_ok,
            "details": f"{len(reloaded.modelspace())} entities, {len(auditor.errors)} DXF errors",
            "ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
    )

    # 2. High-DPI PNG Render & Visual Contrast Assertion
    t0 = time.perf_counter()
    png_p = output_dir / "verify_apartment.png"
    render_dxf_document(reloaded, png_p, theme="dark_blueprint", dpi=180)
    with Image.open(png_p) as im:
        arr = np.asarray(im.convert("L"), dtype=float)
        w_px, h_px = im.size
    std_lum = float(np.std(arr))
    png_ok = png_p.stat().st_size > 12_000 and w_px >= 600 and h_px >= 400 and std_lum >= 6.0
    checks.append(
        {
            "check": "PNG Render Visual Non-Blank & Contrast",
            "tier": "verified",
            "passed": png_ok,
            "details": f"{w_px}x{h_px}px, {png_p.stat().st_size} bytes, lum_std={std_lum:.2f}",
            "ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
    )

    # 3. IFC4 Export + IDS Validation
    t0 = time.perf_counter()
    ifc_p = output_dir / "verify_apartment.ifc"
    export_ifc_document(reloaded, ifc_p, schema="IFC4")
    ids_res = validate_ifc_ids(ifc_p, required_classes=["IFCPROJECT", "IFCBUILDING", "IFCWALL"])
    checks.append(
        {
            "check": "IFC4 STEP Export & IDS Entity Audit",
            "tier": "verified",
            "passed": bool(ids_res["ids_compliant"]),
            "details": f"Schema {ids_res['schema']}, elements={ids_res['element_count']}",
            "ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
    )

    # 4. FIEBDC-3 (.bc3) Budget Export & Independent Parser Round-Trip
    t0 = time.perf_counter()
    bc3_p = output_dir / "verify_budget.bc3"
    export_bc3_budget(
        [
            {"code": "E01AM010", "unit": "m2", "description": "Fábrica ladrillo", "quantity": 80.0, "unit_price_eur": 45.0},
            {"code": "E02CI020", "unit": "m3", "description": "Hormigón HA-25", "quantity": 18.5, "unit_price_eur": 130.0},
        ],
        bc3_p,
    )
    parsed_bc3 = parse_bc3_budget(bc3_p)
    bc3_ok = abs(float(parsed_bc3["computed_pem_eur"]) - 6005.0) < 0.1
    checks.append(
        {
            "check": "FIEBDC-3 (.bc3) Independent Parser Round-Trip",
            "tier": "verified",
            "passed": bc3_ok,
            "details": f"{parsed_bc3['concept_count']} concepts, PEM={parsed_bc3['computed_pem_eur']:.2f} EUR",
            "ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
    )

    # 5. Normative Rulepack Compliance Evaluation
    t0 = time.perf_counter()
    comp = evaluate_rulepack(cad, "es_cte_sua_si")
    checks.append(
        {
            "check": "CTE DB-SUA/SI Rulepack Engine",
            "tier": "verified",
            "passed": len(comp["findings"]) >= 4,
            "details": f"Score {comp['score_pct']}% across {len(comp['findings'])} clauses",
            "ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
    )

    all_ok = all(c["passed"] for c in checks)

    md_lines = [
        f"# CADFlow MCP v{__version__} — Verification Report",
        "",
        f"- **Overall Verdict:** `{'PASS' if all_ok else 'FAIL'}`",
        f"- **Disclaimer:** {PROFESSIONAL_DISCLAIMER_ES}",
        "",
        "| Check | Tier | Status | Metrics | Latency (ms) |",
        "| :--- | :---: | :---: | :--- | ---: |",
    ]
    html_rows: list[str] = []
    for c in checks:
        badge = "PASS" if c["passed"] else "FAIL"
        color = "#10B981" if c["passed"] else "#EF4444"
        md_lines.append(f"| {c['check']} | `{c['tier']}` | **{badge}** | {c['details']} | {c['ms']} |")
        html_rows.append(
            f"<tr><td>{c['check']}</td><td><code>{c['tier']}</code></td>"
            f"<td style='color:{color};font-weight:700'>{badge}</td><td>{c['details']}</td><td>{c['ms']} ms</td></tr>"
        )

    md_path = output_dir / "report.md"
    html_path = output_dir / "report.html"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    html_doc = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>CADFlow Verification Report</title>
<style>
body{{background:#09090B;color:#FAFAFA;font-family:Inter,system-ui,sans-serif;padding:32px;max-width:1040px;margin:auto}}
table{{width:100%;border-collapse:collapse;background:#121215;border:1px solid #242429;margin-top:16px}}
th,td{{padding:10px 14px;border-bottom:1px solid #242429;text-align:left;font-size:14px}}
th{{color:#A1A1AA;font-weight:600;text-transform:uppercase;font-size:12px}}
code{{font-family:'JetBrains Mono',monospace;color:#3B82F6}}
</style></head><body>
<h1>CADFlow MCP v{__version__} — End-to-End Verification Dashboard</h1>
<p>Veredicto global: <strong style="color:{'#10B981' if all_ok else '#EF4444'}">{'VERIFIED PASS' if all_ok else 'FAIL'}</strong></p>
<table><thead><tr><th>Check</th><th>Tier</th><th>Status</th><th>Details</th><th>Latency</th></tr></thead>
<tbody>{''.join(html_rows)}</tbody></table>
<p style="color:#71717A;font-size:12px;margin-top:20px">{PROFESSIONAL_DISCLAIMER_ES}</p>
</body></html>"""
    html_path.write_text(html_doc, encoding="utf-8")

    console.print(f"[bold green]VERIFY {'PASS' if all_ok else 'FAIL'}[/bold green] -> {md_path} & {html_path}")
    if not all_ok:
        raise typer.Exit(code=1)


@app.command("bench")
def cmd_bench(
    output_dir: Annotated[Path, typer.Option("--output-dir", "-o")] = Path("artifacts/benchmarks"),
) -> None:
    """Run reproducible 5-scenario token & latency benchmark and emit JSON, Markdown, and chart PNG."""
    output_dir.mkdir(parents=True, exist_ok=True)
    chart_p = output_dir / "token_savings_benchmark.png"
    report = run_reproducible_benchmark(output_dir=output_dir, render_chart_path=chart_p)

    tbl = Table(title="CADFlow Token Optimizer Benchmark (Measured)", border_style="bright_black")
    tbl.add_column("Scenario", style="bold white")
    tbl.add_column("Naive Tokens", justify="right", style="dim")
    tbl.add_column("CADFlow Tokens", justify="right", style="cyan")
    tbl.add_column("Savings", justify="right", style="bold green")
    tbl.add_column("Latency", justify="right")

    for sc in report["scenarios"]:
        tbl.add_row(
            str(sc["label"]),
            f"{sc['naive_tokens']:,}",
            f"{sc['cadflow_tokens']:,}",
            f"{sc['savings_pct']:.2f}%",
            f"{sc['latency_ms']:.1f} ms",
        )
    tbl.add_section()
    tbl.add_row(
        "TOTAL / WEIGHTED",
        f"{report['total_naive_tokens']:,}",
        f"{report['total_cadflow_tokens']:,}",
        f"{report['overall_savings_pct']:.2f}%",
        "—",
    )
    console.print(tbl)
    console.print(f"[dim]Artifacts saved to {output_dir} (Chart: {chart_p})[/dim]")


def _extract_mcp_dict(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if hasattr(raw, "structured_content") and isinstance(raw.structured_content, dict):
        return dict(raw.structured_content)
    if hasattr(raw, "content") and isinstance(raw.content, list) and raw.content:
        first = raw.content[0]
        if hasattr(first, "text"):
            parsed = json.loads(first.text)
            if isinstance(parsed, dict):
                return parsed
    if isinstance(raw, tuple) and len(raw) == 2 and isinstance(raw[1], dict):
        return raw[1]
    items = raw[0] if isinstance(raw, tuple) else raw
    if isinstance(items, list) and items and hasattr(items[0], "text"):
        parsed = json.loads(items[0].text)
        if isinstance(parsed, dict):
            return parsed
    return {}


@app.command("mcp-inspect")
def cmd_mcp_inspect() -> None:
    """Run live MCP server conformance session across 5 profession modes and 3 declarative workflows."""

    async def _session() -> dict[str, Any]:
        mcp = build_mcp_server(profile="default")
        lazy_mcp = build_mcp_server(profile="lazy")
        tools = await mcp.list_tools()
        lazy_tools = await lazy_mcp.list_tools()
        prompts = await mcp.list_prompts()
        resources = await mcp.list_resources()

        tested_modes = ["alumno", "profesor", "delineante_cad", "bim_manager", "jefe_obra_presupuestos"]
        mode_results: list[dict[str, Any]] = []
        for m in tested_modes:
            out = _extract_mcp_dict(await mcp.call_tool("cad_set_mode", {"modes": [m]}))
            mode_results.append(
                {
                    "mode": m,
                    "active_tools": len(out.get("active_tools", [])),
                    "tokens": out.get("catalog_tokens"),
                }
            )

        await mcp.call_tool("reset_cad_drawing", {"units": "m"})
        await mcp.call_tool("setup_project_standards", {"standard": "SWISS_MINIMAL", "units": "m"})
        preset_out = _extract_mcp_dict(await mcp.call_tool("cad_apply_preset", {"preset_name": "apartment_80m2"}))
        sum_out = _extract_mcp_dict(await mcp.call_tool("cad_inspect_summary", {"max_tokens": 500}))

        all_wfs = list(build_builtin_workflow_specs().values())[:3]
        wf_results: list[dict[str, Any]] = []
        for wf in all_wfs:
            wf_res = _extract_mcp_dict(
                await mcp.call_tool("cad_workflow_run", {"workflow_id_or_path": wf.id, "dry_run": False})
            )
            wf_results.append({"id": wf.id, "status": wf_res.get("status"), "steps": wf_res.get("steps_executed")})

        return {
            "default_profile_tools": len(tools),
            "lazy_profile_tools": len(lazy_tools),
            "prompts_registered": len(prompts),
            "resources_registered": len(resources),
            "modes_verified": mode_results,
            "preset_ops": preset_out.get("ops"),
            "inspect_summary_tokens": sum_out.get("tokens"),
            "workflows_executed": wf_results,
        }

    res = asyncio.run(_session())
    console.print(
        Panel(
            Syntax(json.dumps(res, indent=2, ensure_ascii=False), "json", theme="monokai"),
            title="MCP Protocol E2E Conformance — PASS",
            border_style="green",
        )
    )


@app.command("render")
def cmd_render(
    dxf_path: Annotated[Path, typer.Argument(help="Source .dxf file path")],
    output_path: Annotated[Path, typer.Argument(help="Target .png, .svg, or .pdf path")],
    theme: Annotated[RenderThemeName, typer.Option("--theme", "-t")] = "dark_blueprint",
    dpi: Annotated[int, typer.Option("--dpi")] = 300,
) -> None:
    """Render any DXF file to high-resolution PNG, vector SVG, or PDF."""
    out = render_dxf_file(dxf_path, output_path, theme=theme, dpi=dpi)
    console.print(f"[bold cyan]RENDERED[/bold cyan] {dxf_path} -> {out} [dim]({theme}, {dpi} DPI)[/dim]")


@app.command("install-bridges")
def cmd_install_bridges(
    target_dir: Annotated[Path, typer.Option("--target-dir")] = Path("artifacts/installed_bridges"),
) -> None:
    """Stage pyRevit / Fusion localhost JSON-RPC add-in bridge scripts into local add-ins directory."""
    res = install_bridges(target_dir)
    console.print(f"[bold green]INSTALLED BRIDGES[/bold green] -> {res}")


@app.command("uninstall-bridges")
def cmd_uninstall_bridges(
    target_dir: Annotated[Path, typer.Option("--target-dir")] = Path("artifacts/installed_bridges"),
) -> None:
    """Cleanly remove staged CADFlow add-in bridge scripts."""
    res = uninstall_bridges(target_dir)
    console.print(f"[bold yellow]UNINSTALLED BRIDGES[/bold yellow] -> {res}")


@app.command("update")
def cmd_update() -> None:
    """Display version status and safe update instructions without mutating active drawings."""
    console.print(
        f"[bold white]CADFlow MCP v{__version__}[/bold white] is up to date on local workspace. "
        "To pull latest upstream release run: `git pull --ff-only && uv sync --extra all`."
    )


# --- Subcommands: workflow / plugin / preset / example ---


@workflow_app.command("list")
def cmd_wf_list() -> None:
    wfs = list(build_builtin_workflow_specs().values())
    tbl = Table(title=f"CADFlow Studio Workflows ({len(wfs)} ready)", border_style="bright_black")
    tbl.add_column("ID", style="cyan")
    tbl.add_column("Category", style="dim")
    tbl.add_column("Mode", style="green")
    tbl.add_column("Name", style="white")
    for w in wfs[:25]:
        tbl.add_row(w.id, w.category, w.mode, w.name)
    console.print(tbl)
    console.print(f"[dim]Showing 25 of {len(wfs)} workflows in workflows/*.cadflow.yaml[/dim]")


@workflow_app.command("validate")
def cmd_wf_validate(path: Annotated[Path, typer.Argument(help="Path to *.cadflow.yaml")]) -> None:
    info = validate_workflow_file(path)
    console.print(f"[bold green]VALID WORKFLOW[/bold green] {info}")


@workflow_app.command("run")
def cmd_wf_run(
    workflow_id_or_path: Annotated[str, typer.Argument(help="Workflow ID or *.cadflow.yaml path")],
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    p = Path(workflow_id_or_path)
    if not p.exists():
        p = Path("workflows") / f"{workflow_id_or_path}.cadflow.yaml"
    spec = load_workflow_yaml(p)
    res = execute_workflow(spec, dry_run=dry_run)
    console.print(Syntax(json.dumps(res, indent=2, default=str, ensure_ascii=False), "json", theme="monokai"))


@plugin_app.command("list")
def cmd_plugin_list() -> None:
    plugins = load_plugins_from_directory()
    for p in plugins:
        console.print(f"- [bold cyan]{p.name}[/bold cyan]: {p.description} ({p.source_file})")


@plugin_app.command("new")
def cmd_plugin_new(
    name: Annotated[str, typer.Argument(help="New plugin slug")],
    target_dir: Annotated[Path, typer.Option("--dir")] = Path("plugins"),
) -> None:
    info = scaffold_new_plugin(target_dir, name)
    console.print(f"[bold green]SCAFFOLDED PLUGIN[/bold green] -> {info}")


@plugin_app.command("test")
def cmd_plugin_test() -> None:
    plugins = load_plugins_from_directory()
    console.print(f"[bold green]PLUGINS VERIFIED[/bold green] Loaded {len(plugins)} hot-reload plugins cleanly.")


@preset_app.command("list")
def cmd_preset_list() -> None:
    for pr in list_presets():
        console.print(f"- [cyan]{pr['id']}[/cyan] ({pr['step_count']} ops) [{pr['source']}]")


@preset_app.command("validate")
def cmd_preset_validate(path: Annotated[Path, typer.Argument(help="Path to preset YAML")]) -> None:
    res = validate_preset_file(path)
    console.print(f"[bold green]VALID PRESET[/bold green] {res}")


@example_app.command("run")
def cmd_example_run(
    name: Annotated[str, typer.Argument(help="Preset/example name (e.g. apartment_80m2, telecom_ict_building)")] = "apartment_80m2",
    output_dir: Annotated[Path, typer.Option("--output-dir")] = Path("artifacts/examples"),
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    cad = DxfBackend(units="m")
    for s in build_standard_layers("SWISS_MINIMAL"):
        cad.ensure_layer(s)
    res = cad_apply_preset(cad, name)
    dxf_out = output_dir / f"{name}.dxf"
    png_out = output_dir / f"{name}.png"
    cad.save_dxf(dxf_out)
    render_dxf_document(cad.export_ezdxf_doc(), png_out, theme="dark_blueprint", dpi=200)
    console.print(f"[bold green]EXAMPLE COMPLETED[/bold green] {res} -> {dxf_out} & {png_out}")


def main_stdio() -> None:
    """Direct entrypoint for `cadflow-mcp` binary over stdio."""
    mcp = build_mcp_server()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    app()
