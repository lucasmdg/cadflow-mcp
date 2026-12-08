"""Validated Parametric Preset Library (`presets/*.yaml` + `validate_preset`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from cadflow_mcp.backends.base import CadOp
from cadflow_mcp.optimizer.engine import PRESET_LIBRARY


class PresetManifest(BaseModel):
    id: str
    name: str
    author: str = "CADFlow Community"
    license: str = "MIT"
    country: str = "INTL"
    discipline: str = "architecture"
    version: str = "1.0.0"
    operations: list[CadOp] = Field(min_length=1)


def list_presets() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for pid, ops in PRESET_LIBRARY.items():
        out.append({"id": pid, "step_count": len(ops), "source": "builtin"})
    repo_presets = Path(__file__).resolve().parents[3] / "presets"
    if repo_presets.exists():
        for yf in sorted(repo_presets.glob("*.yaml")):
            data = yaml.safe_load(yf.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "id" in data:
                out.append({"id": data["id"], "step_count": len(data.get("operations", [])), "source": str(yf)})
    return out


def validate_preset_file(path: str | Path) -> dict[str, Any]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    manifest = PresetManifest.model_validate(raw)
    return {"valid": True, "id": manifest.id, "operations": len(manifest.operations)}
