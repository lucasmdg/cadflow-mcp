"""Dynamic Plugin System (@cadflow_plugin) for Automatic MCP Tool Discovery."""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class RegisteredPlugin:
    name: str
    description: str
    func: Callable[..., Any]
    source_file: str


PLUGIN_REGISTRY: dict[str, RegisteredPlugin] = {}


def cadflow_plugin(
    name: str | None = None,
    description: str | None = None,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator marking a function inside `plugins/*.py` for automatic registration as an MCP Tool."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        tool_name = name or func.__name__
        tool_desc = description or (func.__doc__ or f"CADFlow custom plugin: {tool_name}").strip()
        func._cadflow_plugin_meta = (tool_name, tool_desc)  # type: ignore[attr-defined]
        code_obj = getattr(func, "__code__", None)
        PLUGIN_REGISTRY[tool_name] = RegisteredPlugin(
            name=tool_name,
            description=tool_desc,
            func=func,
            source_file=str(code_obj.co_filename) if code_obj is not None else "dynamic",
        )
        return func

    return decorator


def load_plugins_from_directory(plugins_dir: str | Path | None = None) -> list[RegisteredPlugin]:
    """Scan `plugins/*.py`, import modules dynamically, and return all @cadflow_plugin tools."""
    if plugins_dir is None:
        # Resolve repo root plugins/ relative to package or cwd
        candidate_pkg = Path(__file__).resolve().parents[2] / "plugins"
        candidate_cwd = Path.cwd() / "plugins"
        target_dir = candidate_pkg if candidate_pkg.exists() else candidate_cwd
    else:
        target_dir = Path(plugins_dir)

    if not target_dir.exists():
        return list(PLUGIN_REGISTRY.values())

    for py_file in sorted(target_dir.glob("*.py")):
        if py_file.name.startswith("_"):
            continue
        mod_name = f"cadflow_user_plugin_{py_file.stem}"
        spec = importlib.util.spec_from_file_location(mod_name, py_file)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            sys.modules[mod_name] = module
            spec.loader.exec_module(module)
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                meta = getattr(attr, "_cadflow_plugin_meta", None)
                if meta is not None:
                    t_name, t_desc = meta
                    PLUGIN_REGISTRY[t_name] = RegisteredPlugin(
                        name=t_name,
                        description=t_desc,
                        func=attr,
                        source_file=str(py_file),
                    )
    return list(PLUGIN_REGISTRY.values())
