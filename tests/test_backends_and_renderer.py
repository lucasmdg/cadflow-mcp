"""Tests for Headless DXF Backend, Windows COM Backend (mocked STA/Retry/Undo), AutoLISP validator, and Renderer."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from cadflow_mcp.backends.base import validate_autolisp_syntax
from cadflow_mcp.backends.com_backend import (
    RPC_E_CALL_REJECTED,
    ComAutoCADBackend,
    com_retry_backoff,
)
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.backends.renderer import render_dxf_document
from cadflow_mcp.models import build_standard_layers


def test_autolisp_validator() -> None:
    ok, _ = validate_autolisp_syntax('(defun c:hello () (command "_LINE" \'(0 0) \'(10 10) ""))')
    assert ok is True

    ok_comment, _ = validate_autolisp_syntax(';| block (( comment |; (setq a ";not comment)")')
    assert ok_comment is True

    bad_unclosed, msg = validate_autolisp_syntax('(setq x (+ 1 2)')
    assert bad_unclosed is False
    assert "Unbalanced" in msg

    bad_extra, _ = validate_autolisp_syntax('(setq x 1))')
    assert bad_extra is False

    bad_str, _ = validate_autolisp_syntax('(command "_LINE" "unterminated)')
    assert bad_str is False


def test_dxf_primitives_modifiers_3d_and_undo(dxf_backend: DxfBackend, tmp_path: Path) -> None:
    for spec in build_standard_layers("SWISS_MINIMAL"):
        dxf_backend.ensure_layer(spec)

    dxf_backend.begin_undo_group("draw_primitives")
    l1 = dxf_backend.draw_line((0, 0), (10, 0), layer="A-WALL")
    l2 = dxf_backend.draw_line((10, 0), (10, 8), layer="A-WALL")
    fillet_res = dxf_backend.fillet_entities(l1, l2, radius=1.2, layer="A-WALL")
    assert fillet_res["arc_handle"] is not None

    c1 = dxf_backend.draw_circle((5, 4), 1.5, layer="M-MECH")
    c_off = dxf_backend.offset_entity(c1, 0.5, side="outward")
    assert c_off != c1

    rect = dxf_backend.draw_rectangle((0, 0), (4, 3), layer="A-FURN", fillet_radius=0.3)
    arr_rect = dxf_backend.array_rectangular(rect, rows=2, cols=2, row_spacing=5.0, col_spacing=6.0)
    assert len(arr_rect) == 3

    arr_pol = dxf_backend.array_polar(c1, center=(0, 0), count=4)
    assert len(arr_pol) == 3

    dxf_backend.draw_spline([(0, 0), (2, 3), (5, 1), (8, 4)], layer="P-IMPROV")
    dxf_backend.draw_hatch([(0, 0), (2, 0), (2, 2), (0, 2)], pattern="ANSI31")
    dxf_backend.add_text("SWISS PRECISION", (1, 1), height=0.3, align="CENTER")
    dxf_backend.add_mtext("NOTE LINE 1\\PNOTE LINE 2", (1, 5), width=6.0)
    dxf_backend.add_aligned_dimension((0, 0), (4, 3), distance=0.5)
    dxf_backend.add_linear_dimension((0, 0), (10, 0), base_offset=-0.8)
    dxf_backend.insert_block("NORTH_ARROW", (12, 8))

    s_a = dxf_backend.extrude_3d([(0, 0), (2, 0), (2, 2), (0, 2)], height=3.0)
    s_b = dxf_backend.extrude_3d([(1, 1), (3, 1), (3, 3), (1, 3)], height=3.0)
    bool_res = dxf_backend.boolean_3d("union", s_a, s_b)
    assert bool_res["resulting_volume"] == pytest.approx(21.0, rel=1e-3)
    dxf_backend.end_undo_group()

    stats_before = dxf_backend.get_drawing_stats()
    assert stats_before["entity_count"] > 15

    dxf_file = dxf_backend.save_dxf(tmp_path / "test_out.dxf")
    assert dxf_file.exists()

    # Atomic undo restores clean pre-group drawing
    assert dxf_backend.undo_last() is True
    assert dxf_backend.get_drawing_stats()["entity_count"] == 0

    reloaded = dxf_backend.load_dxf(dxf_file)
    assert reloaded["entity_count"] == stats_before["entity_count"]


@pytest.mark.parametrize("theme", ["dark_blueprint", "swiss_paper", "monochrome_ink"])
def test_renderer_exports_png_svg_pdf(dxf_backend: DxfBackend, tmp_path: Path, theme: Any) -> None:
    dxf_backend.draw_rectangle((0, 0), (12, 8), layer="A-WALL")
    dxf_backend.draw_circle((6, 4), 2.5, layer="A-DOOR")
    dxf_backend.add_text("RENDER TEST", (6, 4), height=0.4, align="CENTER")

    doc = dxf_backend.export_ezdxf_doc()
    png = render_dxf_document(doc, tmp_path / f"out_{theme}.png", theme=theme, dpi=150)
    svg = render_dxf_document(doc, tmp_path / f"out_{theme}.svg", theme=theme)
    pdf = render_dxf_document(doc, tmp_path / f"out_{theme}.pdf", theme=theme)

    assert png.exists() and png.stat().st_size > 2000
    assert svg.exists() and "<svg" in svg.read_text(encoding="utf-8")
    assert pdf.exists() and pdf.stat().st_size > 1000


def test_com_retry_backoff_and_atomic_undo_marks() -> None:
    attempts = {"count": 0}

    class BusyComError(Exception):
        hresult = RPC_E_CALL_REJECTED

    @com_retry_backoff(max_retries=4, initial_delay=0.005, backoff_factor=1.5)
    def flaky_call() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise BusyComError("Call was rejected by callee.")
        return "recovered"

    assert flaky_call() == "recovered"
    assert attempts["count"] == 3

    if sys.platform == "win32":
        class FakeEntity:
            Layer = "0"
            Closed = False
            Elevation = 0.0
            ConstantWidth = 0.0
            Rotation = 0.0
            Height = 0.2

        class FakeModelSpace:
            def AddLine(self, p1: Any, p2: Any) -> FakeEntity:
                return FakeEntity()

            def AddCircle(self, c: Any, r: float) -> FakeEntity:
                return FakeEntity()

        class FakeLayers:
            def Add(self, name: str) -> Any:
                class FakeLayer:
                    color = 7
                    Linetype = "CONTINUOUS"
                    LayerOn = True
                    Lock = False
                    Plottable = True

                return FakeLayer()

        class FakeDoc:
            def __init__(self) -> None:
                self.ModelSpace = FakeModelSpace()
                self.Layers = FakeLayers()
                self.undo_starts = 0
                self.undo_ends = 0
                self.commands: list[str] = []

            def StartUndoMark(self) -> None:
                self.undo_starts += 1

            def EndUndoMark(self) -> None:
                self.undo_ends += 1

            def SendCommand(self, cmd: str) -> None:
                self.commands.append(cmd)

            def SetVariable(self, k: str, v: Any) -> None:
                pass

        class FakeAcad:
            def __init__(self) -> None:
                self.ActiveDocument = FakeDoc()
                self.Documents = type("Docs", (), {"Count": 1})()

        fake_app = FakeAcad()
        com = ComAutoCADBackend(launch_if_closed=False, app_override=fake_app)
        com.begin_undo_group("atomic_op")
        com.draw_line((0, 0), (5, 5), layer="A-WALL")
        com.draw_circle((2, 2), 1.0, layer="A-DOOR")
        com.execute_autolisp('(command "_REGEN")')
        com.end_undo_group()

        assert fake_app.ActiveDocument.undo_starts == 1
        assert fake_app.ActiveDocument.undo_ends == 1
        assert any("_REGEN" in c for c in fake_app.ActiveDocument.commands)
