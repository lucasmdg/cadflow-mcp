"""Shared pytest fixtures for CADFlow MCP."""

from __future__ import annotations

from pathlib import Path

import pytest

from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.state import CADFlowSessionState


@pytest.fixture()
def dxf_backend() -> DxfBackend:
    return DxfBackend(units="m")


@pytest.fixture()
def session_state(tmp_path: Path, dxf_backend: DxfBackend) -> CADFlowSessionState:
    st = CADFlowSessionState(output_dir=tmp_path / "out")
    st.set_backend(dxf_backend)
    return st
