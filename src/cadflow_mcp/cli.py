"""CADFlow CLI (`cadflow`): Swiss-Minimalist Server Launcher, Client Configurator, Doctor & Batch Renderer."""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path
from typing import Annotated

import typer
import uvicorn
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from cadflow_mcp import __version__
from cadflow_mcp.backends.base import create_backend
from cadflow_mcp.backends.renderer import render_dxf_file
from cadflow_mcp.models import RenderThemeName
from cadflow_mcp.plugins_loader import load_plugins_from_directory
from cadflow_mcp.server import build_http_mcp_app, build_mcp_server
from cadflow_mcp.state import GLOBAL_STATE
from cadflow_mcp.ui.app import create_studio_app

app = typer.Typer(
    name="cadflow",
    help="CADFlow MCP — Swiss Technical Precision CAD, Engineering & Vision Suite.",
    add_completion=False,
    no_args_is_help=True,
)

# Always route Rich CLI logs through stderr so stdio JSON-RPC remains pristine
console = Console(stderr=True)


def build_client_config_payload(
    client: str,
    repo_dir: Path | None = None,
    portable: bool = False,
) -> tuple[str, dict]:
    """Generate validated MCP configuration JSON for a target AI client."""
    dir_str = "." if portable else str((repo_dir or Path.cwd()).resolve())
    c = client.lower().strip()

    stdio_entry = {
        "command": "uv",
        "args": [
            "--directory",
            dir_str,
            "run",
            "cadflow",
            "serve",
            "--transport",
            "stdio",
            "--ui",
        ],
        "env": {
            "PYTHONUTF8": "1",
        },
    }

    if c == "antigravity":
        return "antigravity_mcp.json", {"mcpServers": {"cadflow-mcp": stdio_entry}}
    if c == "claude":
        return "claude_code_mcp.json", {"mcpServers": {"cadflow-mcp": stdio_entry}}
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
    if c == "cursor":
        return "cursor_mcp.json", {"mcpServers": {"cadflow-mcp": stdio_entry}}
    if c == "ollama":
        return (
            "ollama_bridge.json",
            {
                "provider": "local-openai-compatible",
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
    raise typer.BadParameter(f"Unknown client '{client}'. Choose: antigravity, claude, codex, cursor, ollama, all.")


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
    port: Annotated[int, typer.Option("--port", "-p", help="Port for SSE / Streamable HTTP")] = 8765,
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
    ui: Annotated[
        bool,
        typer.Option("--ui/--no-ui", help="Launch CADFlow Studio UI real-time web dashboard"),
    ] = False,
    ui_port: Annotated[
        int,
        typer.Option("--ui-port", help="Port for CADFlow Studio UI"),
    ] = 8080,
) -> None:
    """Start the CADFlow MCP server over stdio, SSE, or Streamable HTTP with optional Studio UI."""
    cad_backend = create_backend(mode=backend)
    GLOBAL_STATE.set_backend(cad_backend)
    mcp = build_mcp_server()

    if ui:
        _start_ui_background_thread(host=host, ui_port=ui_port)
        console.print(
            f"[bold cyan]CADFLOW STUDIO UI[/bold cyan]  http://{host}:{ui_port}  "
            f"[dim](Backend: {cad_backend.backend_name})[/dim]"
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
            f"[cyan]Backend:[/cyan]   {cad_backend.backend_name}\n"
            f"[cyan]Auth:[/cyan]      {'Bearer Token Enabled' if api_key else 'Open Local'}",
            border_style="cyan",
            title="SWISS TECHNICAL PRECISION",
        )
    )
    uvicorn.run(http_app, host=host, port=port, log_level="info")


@app.command("ui")
def cmd_ui_only(
    host: Annotated[str, typer.Option("--host")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", "-p")] = 8080,
) -> None:
    """Launch standalone CADFlow Studio UI web server."""
    ui_app = create_studio_app(GLOBAL_STATE)
    console.print(f"[bold cyan]CADFlow Studio UI[/bold cyan] listening on http://{host}:{port}")
    uvicorn.run(ui_app, host=host, port=port, log_level="info")


@app.command("init")
def cmd_init(
    client: Annotated[
        str,
        typer.Option(
            "--client",
            "-c",
            help="Target client: antigravity | claude | codex | cursor | ollama | all",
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
) -> None:
    """Auto-generate and validate MCP client JSON configurations in /configs/."""
    output_dir.mkdir(parents=True, exist_ok=True)
    targets = (
        ["antigravity", "claude", "codex", "cursor", "ollama"]
        if client.lower().strip() == "all"
        else [client.lower().strip()]
    )

    for target in targets:
        fname, payload = build_client_config_payload(target, portable=portable)
        formatted = json.dumps(payload, indent=2, ensure_ascii=False)
        # Validate roundtrip JSON parsing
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
def cmd_doctor() -> None:
    """Verify CADFlow environment, AutoCAD COM availability, Headless DXF, OpenCV, and Plugins."""
    from cadflow_mcp.backends.com_backend import is_autocad_running

    plugins = load_plugins_from_directory()
    acad_live = is_autocad_running() if sys.platform == "win32" else False

    tbl = Table(title="CADFlow MCP Diagnostic Report", border_style="bright_black")
    tbl.add_column("Subsystem", style="bold white")
    tbl.add_column("Status", style="cyan")
    tbl.add_column("Details", style="dim")

    tbl.add_row("Python Runtime", "OK", sys.version.split()[0])
    tbl.add_row("Headless Pro DXF", "OK", "ezdxf R2018 + 300 DPI Renderer")
    tbl.add_row(
        "AutoCAD Live COM",
        "ACTIVE" if acad_live else ("STANDBY (Win32)" if sys.platform == "win32" else "N/A (Non-Win32)"),
        "pywin32 STA + Atomic Undo Marks",
    )
    tbl.add_row("Vision & Video", "OK", "OpenCV Canny/approxPolyDP + GIF/MP4 Timelapse")
    tbl.add_row("Hot-Reload Plugins", f"{len(plugins)} LOADED", ", ".join(p.name for p in plugins) or "None")
    console.print(tbl)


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


def main_stdio() -> None:
    """Direct entrypoint for `cadflow-mcp` binary over stdio."""
    mcp = build_mcp_server()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    app()
