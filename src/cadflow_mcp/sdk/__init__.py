"""CADFlow Official Plugin SDK: Manifest Validation, Permissions, @action, and Plugin Scaffolding."""

from __future__ import annotations

import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from cadflow_mcp import __version__
from cadflow_mcp.plugins_loader import PLUGIN_REGISTRY, RegisteredPlugin, cadflow_plugin


class PluginPermissions(BaseModel):
    """Explicit capability permissions declared in cadflow-plugin.toml."""

    network: bool = False
    filesystem_write: bool = False
    subprocess: bool = False
    connected_accounts: list[str] = Field(default_factory=list)


class PluginManifest(BaseModel):
    """Schema for cadflow-plugin.toml third-party extensions."""

    name: str
    version: str = "0.1.0"
    author: str = "Community Contributor"
    license: str = "MIT"
    min_cadflow_version: str = "5.0.0"
    description: str = ""
    entrypoint: str = "plugin.py"
    permissions: PluginPermissions = Field(default_factory=PluginPermissions)


ACTION_REGISTRY: dict[str, Callable[..., Any]] = {}


def action(name: str | None = None, description: str | None = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """SDK decorator registering a custom step action for declarative *.cadflow.yaml workflows."""

    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        act_name = name or fn.__name__
        fn._cadflow_action_meta = (act_name, description or (fn.__doc__ or act_name).strip())  # type: ignore[attr-defined]
        ACTION_REGISTRY[act_name] = fn
        return fn

    return decorator


def load_plugin_manifest(manifest_path: str | Path) -> PluginManifest:
    p = Path(manifest_path)
    raw = tomllib.loads(p.read_text(encoding="utf-8"))
    plugin_section = raw.get("plugin", raw)
    return PluginManifest.model_validate(plugin_section)


def scaffold_new_plugin(
    target_dir: str | Path,
    plugin_name: str,
    author: str = "CADFlow Developer",
) -> dict[str, str]:
    """Create a complete ready-to-test plugin package with cadflow-plugin.toml, plugin.py, and test."""
    slug = plugin_name.lower().strip().replace(" ", "_").replace("-", "_")
    root = Path(target_dir) / slug
    root.mkdir(parents=True, exist_ok=True)

    toml_content = f"""[plugin]
name = "{slug}"
version = "0.1.0"
author = "{author}"
license = "MIT"
min_cadflow_version = "{__version__}"
description = "Custom CADFlow MCP plugin: {slug}"
entrypoint = "plugin.py"

[plugin.permissions]
network = false
filesystem_write = false
subprocess = false
connected_accounts = []
"""
    py_content = f'''"""Custom CADFlow Plugin: {slug}."""

from typing import Any
from cadflow_mcp.plugins_loader import cadflow_plugin
from cadflow_mcp.sdk import action
from cadflow_mcp.state import GLOBAL_STATE, TrackedOperation


@cadflow_plugin(name="plugin_{slug}", description="Draw parametric {slug} geometry.")
@action(name="plugin.{slug}")
def plugin_{slug}(size: float = 2.0, origin_x: float = 0.0, origin_y: float = 0.0) -> dict[str, Any]:
    with TrackedOperation("plugin_{slug}", {{"size": size}}):
        b = GLOBAL_STATE.backend
        b.draw_rectangle((origin_x, origin_y), (origin_x + size, origin_y + size), layer="P-IMPROV")
        return {{"plugin": "{slug}", "size": size}}
'''
    test_content = f'''"""Unit test for plugin {slug}."""

from plugin import plugin_{slug}


def test_plugin_{slug}() -> None:
    res = plugin_{slug}(size=3.5)
    assert res["size"] == 3.5
'''
    (root / "cadflow-plugin.toml").write_text(toml_content, encoding="utf-8")
    (root / "plugin.py").write_text(py_content, encoding="utf-8")
    (root / f"test_{slug}.py").write_text(test_content, encoding="utf-8")
    return {
        "plugin_dir": str(root),
        "manifest": str(root / "cadflow-plugin.toml"),
        "entrypoint": str(root / "plugin.py"),
    }


def register_builtin_sdk_plugins() -> list[RegisteredPlugin]:
    return list(PLUGIN_REGISTRY.values())


__all__ = [
    "ACTION_REGISTRY",
    "PluginManifest",
    "PluginPermissions",
    "action",
    "cadflow_plugin",
    "load_plugin_manifest",
    "register_builtin_sdk_plugins",
    "scaffold_new_plugin",
]
