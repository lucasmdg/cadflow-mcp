"""Windows Live AutoCAD COM/ActiveX Backend with STA safety, VARIANT marshaling, backoff, and Atomic Undo."""

from __future__ import annotations

import functools
import math
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TypeVar

from cadflow_mcp.backends.base import BackendInterface, validate_autolisp_syntax
from cadflow_mcp.backends.dxf_backend import DxfBackend
from cadflow_mcp.models import (
    ColorThemeName,
    LayerSpec,
    Point2D,
    Point3D,
    UnitsName,
    ViewportMode,
)

RPC_E_CALL_REJECTED = -2147418111  # 0x80010001: AutoCAD busy / modal command active

F = TypeVar("F", bound=Callable[..., Any])


def ensure_sta_initialized() -> Any:
    """Initialize COM STA apartment on the current thread if running on Windows."""
    import pythoncom

    pythoncom.CoInitialize()
    return pythoncom


def to_variant_point(pt: Point2D | Point3D | tuple[float, ...]) -> Any:
    """Marshal a 2D or 3D point into a 3-element VT_ARRAY | VT_R8 COM VARIANT."""
    import pythoncom
    import win32com.client

    coords = (
        float(pt[0]),
        float(pt[1]),
        float(pt[2]) if len(pt) >= 3 else 0.0,
    )
    return win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, coords)


def to_variant_double_array(flat_coords: list[float] | tuple[float, ...]) -> Any:
    """Marshal a flat sequence of floats into a VT_ARRAY | VT_R8 COM VARIANT."""
    import pythoncom
    import win32com.client

    return win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8,
        [float(v) for v in flat_coords],
    )


def com_retry_backoff(
    max_retries: int = 6,
    initial_delay: float = 0.08,
    backoff_factor: float = 2.0,
) -> Callable[[F], F]:
    """Exponential backoff decorator handling AutoCAD RPC_E_CALL_REJECTED busy states."""

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            delay = initial_delay
            for attempt in range(max_retries):
                try:
                    ensure_sta_initialized()
                    return func(*args, **kwargs)
                except Exception as exc:
                    hresult = getattr(exc, "hresult", None)
                    is_busy = hresult == RPC_E_CALL_REJECTED or "Call was rejected by callee" in str(exc)
                    if is_busy and attempt < max_retries - 1:
                        time.sleep(delay)
                        delay *= backoff_factor
                        continue
                    raise

        return wrapper  # type: ignore[return-value]

    return decorator


def is_autocad_running() -> bool:
    """Probe whether an active AutoCAD COM server is registered in the Windows ROT."""
    try:
        ensure_sta_initialized()
        import win32com.client

        win32com.client.GetActiveObject("AutoCAD.Application")
        return True
    except Exception:
        return False


class ComAutoCADBackend(BackendInterface):
    """Live AutoCAD / DWG Clone ActiveX/COM driver paired with a synchronized shadow DXF mirror."""

    backend_name: str = "autocad_com"
    verification_tier = "contract-tested"

    def __init__(
        self,
        launch_if_closed: bool = True,
        app_override: Any | None = None,
        units: UnitsName = "m",
        prog_id: str = "AutoCAD.Application",
    ) -> None:
        self._mirror = DxfBackend(units=units)
        self._undo_depth = 0
        self.prog_id = prog_id
        if app_override is not None:
            self.acad = app_override
        else:
            ensure_sta_initialized()
            import win32com.client

            try:
                self.acad = win32com.client.GetActiveObject(prog_id)
            except Exception as exc:
                if not launch_if_closed:
                    raise RuntimeError(f"No active {prog_id} session detected.") from exc
                self.acad = win32com.client.Dispatch(prog_id)
                self.acad.Visible = True

    @contextmanager
    def batch_regen_guard(self) -> Iterator[None]:
        """Suppress AutoCAD viewport regeneration & command echo during high-speed batch runs, restoring in finally."""
        prev_vars: dict[str, Any] = {}
        for var_name, batch_val in (("REGENMODE", 0), ("CMDECHO", 0), ("NOMUTT", 1)):
            try:
                prev_vars[var_name] = self.doc.GetVariable(var_name)
                self.doc.SetVariable(var_name, batch_val)
            except Exception:
                pass
        try:
            yield
        finally:
            for var_name, orig_val in prev_vars.items():
                try:
                    self.doc.SetVariable(var_name, orig_val)
                except Exception:
                    pass

    @property
    def doc(self) -> Any:
        if self.acad.Documents.Count == 0:
            self.acad.Documents.Add()
        return self.acad.ActiveDocument

    @property
    def msp(self) -> Any:
        return self.doc.ModelSpace

    @com_retry_backoff()
    def send_native_command(self, cmd: str) -> None:
        """Send a native AutoCAD command macro terminated by newline."""
        payload = cmd if cmd.endswith("\n") else f"{cmd}\n"
        self.doc.SendCommand(payload)

    @com_retry_backoff()
    def begin_undo_group(self, label: str = "CADFlow") -> None:
        if self._undo_depth == 0:
            self.doc.StartUndoMark()
            self._mirror.begin_undo_group(label)
        self._undo_depth += 1

    @com_retry_backoff()
    def end_undo_group(self) -> None:
        if self._undo_depth > 0:
            self._undo_depth -= 1
            if self._undo_depth == 0:
                self.doc.EndUndoMark()
                self._mirror.end_undo_group()

    @com_retry_backoff()
    def undo_last(self) -> bool:
        self.send_native_command("_U ")
        self._mirror.undo_last()
        return True

    @com_retry_backoff()
    def reset_drawing(self, units: UnitsName = "m") -> dict[str, Any]:
        self._mirror.reset_drawing(units=units)
        self.set_units(units)
        return {"status": "reset", "backend": self.backend_name, "units": units}

    @com_retry_backoff()
    def set_units(self, units: UnitsName) -> None:
        code = {"mm": 4, "cm": 5, "m": 6}.get(units, 6)
        try:
            self.doc.SetVariable("INSUNITS", code)
        except Exception:
            pass
        self._mirror.set_units(units)

    @com_retry_backoff()
    def ensure_layer(self, spec: LayerSpec) -> dict[str, Any]:
        layer_obj = self.doc.Layers.Add(spec.name)
        layer_obj.color = spec.color_index
        try:
            layer_obj.Linetype = spec.linetype
        except Exception:
            try:
                self.doc.Linetypes.Load(spec.linetype, "acadiso.lin")
                layer_obj.Linetype = spec.linetype
            except Exception:
                pass
        layer_obj.LayerOn = spec.visible
        layer_obj.Lock = spec.locked
        layer_obj.Plottable = spec.plottable
        return self._mirror.ensure_layer(spec)

    @com_retry_backoff()
    def manage_layer(
        self,
        action: str,
        name: str,
        color_index: int = 7,
        true_color_rgb: tuple[int, int, int] | None = None,
        linetype: str = "CONTINUOUS",
        lineweight: int = 25,
        locked: bool = False,
        visible: bool = True,
        plottable: bool = True,
    ) -> dict[str, Any]:
        act = action.lower().strip()
        if act in ("create", "update"):
            return self.ensure_layer(
                LayerSpec(
                    name=name,
                    color_index=color_index,
                    true_color_rgb=true_color_rgb,
                    linetype=linetype,
                    lineweight=lineweight,
                    locked=locked,
                    visible=visible,
                    plottable=plottable,
                )
            )
        layer_obj = self.doc.Layers.Add(name)
        if act == "lock":
            layer_obj.Lock = True
        elif act == "unlock":
            layer_obj.Lock = False
        elif act == "hide":
            layer_obj.LayerOn = False
        elif act == "show":
            layer_obj.LayerOn = True
        elif act == "delete" and name != "0":
            try:
                layer_obj.Delete()
            except Exception:
                pass
        return self._mirror.manage_layer(
            action, name, color_index, true_color_rgb, linetype, lineweight, locked, visible, plottable
        )

    def list_layers(self) -> list[dict[str, Any]]:
        return self._mirror.list_layers()

    @com_retry_backoff()
    def apply_color_theme(self, theme: ColorThemeName) -> dict[str, Any]:
        res = self._mirror.apply_color_theme(theme)
        for lname in res["updated_layers"]:
            try:
                lyr = self.doc.Layers.Item(lname)
                lyr.color = 4 if "cyan" in theme else 7
            except Exception:
                pass
        return res

    @com_retry_backoff()
    def set_viewport(
        self,
        mode: ViewportMode = "extents",
        bounds: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]:
        cmd_map = {
            "extents": "._ZOOM _E ",
            "top": "._-VIEW _TOP ._-ZOOM _E ",
            "front": "._-VIEW _FRONT ._-ZOOM _E ",
            "3d_sw_iso": "._-VIEW _SWISO ._-ZOOM _E ",
            "3d_ne_iso": "._-VIEW _NEISO ._-ZOOM _E ",
        }
        if mode == "window" and bounds:
            x1, y1, x2, y2 = bounds
            self.send_native_command(f"._ZOOM _W {x1},{y1} {x2},{y2} ")
        else:
            self.send_native_command(cmd_map.get(mode, "._ZOOM _E "))
        self._mirror.set_viewport(mode, bounds)
        return {"viewport_mode": mode, "bounds": bounds, "backend": self.backend_name}

    @com_retry_backoff()
    def draw_line(
        self,
        start: Point2D | Point3D,
        end: Point2D | Point3D,
        layer: str = "0",
        linetype: str | None = None,
        color_rgb: tuple[int, int, int] | None = None,
    ) -> str:
        ent = self.msp.AddLine(to_variant_point(start), to_variant_point(end))
        ent.Layer = layer
        return self._mirror.draw_line(start, end, layer=layer, linetype=linetype, color_rgb=color_rgb)

    @com_retry_backoff()
    def draw_lwpolyline(
        self,
        points: Sequence[Point2D | tuple[float, ...]],
        closed: bool = False,
        layer: str = "0",
        elevation: float = 0.0,
        constant_width: float = 0.0,
    ) -> str:
        flat_2d: list[float] = []
        for p in points:
            flat_2d.extend([float(p[0]), float(p[1])])
        ent = self.msp.AddLightWeightPolyline(to_variant_double_array(flat_2d))
        ent.Closed = bool(closed)
        ent.Layer = layer
        if elevation != 0.0:
            ent.Elevation = float(elevation)
        if constant_width > 0.0:
            ent.ConstantWidth = float(constant_width)
        return self._mirror.draw_lwpolyline(points, closed=closed, layer=layer, elevation=elevation, constant_width=constant_width)

    @com_retry_backoff()
    def draw_circle(self, center: Point2D | Point3D, radius: float, layer: str = "0") -> str:
        ent = self.msp.AddCircle(to_variant_point(center), float(radius))
        ent.Layer = layer
        return self._mirror.draw_circle(center, radius, layer=layer)

    @com_retry_backoff()
    def draw_arc(
        self,
        center: Point2D | Point3D,
        radius: float,
        start_angle: float,
        end_angle: float,
        layer: str = "0",
    ) -> str:
        ent = self.msp.AddArc(
            to_variant_point(center),
            float(radius),
            math.radians(start_angle),
            math.radians(end_angle),
        )
        ent.Layer = layer
        return self._mirror.draw_arc(center, radius, start_angle, end_angle, layer=layer)

    def draw_rectangle(
        self,
        corner1: Point2D,
        corner2: Point2D,
        layer: str = "0",
        fillet_radius: float = 0.0,
    ) -> str:
        x1, y1 = min(corner1[0], corner2[0]), min(corner1[1], corner2[1])
        x2, y2 = max(corner1[0], corner2[0]), max(corner1[1], corner2[1])
        if fillet_radius <= 1e-6:
            return self.draw_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], closed=True, layer=layer)
        handle = self._mirror.draw_rectangle(corner1, corner2, layer=layer, fillet_radius=fillet_radius)
        poly = self._mirror._find_entity(handle)
        pts = [(p[0], p[1]) for p in poly.get_points("xy")]
        flat = [coord for pt in pts for coord in pt]
        ent = self.msp.AddLightWeightPolyline(to_variant_double_array(flat))
        ent.Closed = True
        ent.Layer = layer
        return handle

    @com_retry_backoff()
    def draw_spline(
        self,
        fit_points: Sequence[Point2D | Point3D],
        layer: str = "0",
        closed: bool = False,
    ) -> str:
        flat_3d: list[float] = []
        pts = list(fit_points)
        if closed and pts[0] != pts[-1]:
            pts.append(pts[0])
        for p in pts:
            flat_3d.extend([float(p[0]), float(p[1]), float(p[2]) if len(p) >= 3 else 0.0])
        tan = to_variant_point((0.0, 0.0, 0.0))
        ent = self.msp.AddSpline(to_variant_double_array(flat_3d), tan, tan)
        ent.Layer = layer
        return self._mirror.draw_spline(fit_points, layer=layer, closed=closed)

    @com_retry_backoff()
    def draw_hatch(
        self,
        boundary_points: Sequence[Point2D],
        pattern: str = "ANSI31",
        scale: float = 1.0,
        angle: float = 0.0,
        layer: str = "A-WALL-PATT",
    ) -> str:
        flat_2d = [coord for p in boundary_points for coord in (float(p[0]), float(p[1]))]
        loop_ent = self.msp.AddLightWeightPolyline(to_variant_double_array(flat_2d))
        loop_ent.Closed = True
        loop_ent.Layer = layer
        try:
            hatch = self.msp.AddHatch(0, pattern.upper(), True)
            hatch.Layer = layer
            if pattern.upper() != "SOLID":
                hatch.PatternScale = float(scale)
                hatch.PatternAngle = math.radians(angle)
            import pythoncom
            import win32com.client

            outer = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [loop_ent])
            hatch.AppendOuterLoop(outer)
            hatch.Evaluate()
        except Exception:
            pass
        return self._mirror.draw_hatch(boundary_points, pattern=pattern, scale=scale, angle=angle, layer=layer)

    @com_retry_backoff()
    def add_text(
        self,
        text: str,
        position: Point2D | Point3D,
        height: float = 0.25,
        rotation: float = 0.0,
        layer: str = "T-NOTE",
        align: str = "LEFT",
    ) -> str:
        ent = self.msp.AddText(str(text), to_variant_point(position), float(height))
        ent.Rotation = math.radians(rotation)
        ent.Layer = layer
        return self._mirror.add_text(text, position, height=height, rotation=rotation, layer=layer, align=align)

    @com_retry_backoff()
    def add_mtext(
        self,
        text: str,
        position: Point2D | Point3D,
        width: float = 10.0,
        char_height: float = 0.22,
        layer: str = "T-NOTE",
    ) -> str:
        ent = self.msp.AddMText(to_variant_point(position), float(width), str(text))
        ent.Height = float(char_height)
        ent.Layer = layer
        return self._mirror.add_mtext(text, position, width=width, char_height=char_height, layer=layer)

    @com_retry_backoff()
    def add_aligned_dimension(
        self,
        p1: Point2D,
        p2: Point2D,
        distance: float = 0.6,
        layer: str = "A-DIMS",
        text_override: str | None = None,
    ) -> str:
        mx, my = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5 + distance
        ent = self.msp.AddDimAligned(to_variant_point(p1), to_variant_point(p2), to_variant_point((mx, my, 0.0)))
        ent.Layer = layer
        if text_override:
            ent.TextOverride = text_override
        return self._mirror.add_aligned_dimension(p1, p2, distance=distance, layer=layer, text_override=text_override)

    @com_retry_backoff()
    def add_linear_dimension(
        self,
        p1: Point2D,
        p2: Point2D,
        base_offset: float = 0.8,
        angle: float = 0.0,
        layer: str = "A-DIMS",
    ) -> str:
        mx, my = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5 + base_offset
        ent = self.msp.AddDimRotated(
            to_variant_point(p1),
            to_variant_point(p2),
            to_variant_point((mx, my, 0.0)),
            math.radians(angle),
        )
        ent.Layer = layer
        return self._mirror.add_linear_dimension(p1, p2, base_offset=base_offset, angle=angle, layer=layer)

    def offset_entity(
        self,
        entity_id: str,
        distance: float,
        side: str = "outward",
        layer: str | None = None,
    ) -> str:
        return self._mirror.offset_entity(entity_id, distance, side=side, layer=layer)

    def fillet_entities(
        self,
        entity_id_1: str,
        entity_id_2: str,
        radius: float,
        layer: str | None = None,
    ) -> dict[str, Any]:
        return self._mirror.fillet_entities(entity_id_1, entity_id_2, radius, layer=layer)

    def array_rectangular(
        self,
        entity_id: str,
        rows: int,
        cols: int,
        row_spacing: float,
        col_spacing: float,
    ) -> list[str]:
        return self._mirror.array_rectangular(entity_id, rows, cols, row_spacing, col_spacing)

    def array_polar(
        self,
        entity_id: str,
        center: Point2D,
        count: int,
        fill_angle: float = 360.0,
        rotate_items: bool = True,
    ) -> list[str]:
        return self._mirror.array_polar(entity_id, center, count, fill_angle=fill_angle, rotate_items=rotate_items)

    @com_retry_backoff()
    def extrude_3d(
        self,
        profile_points: Sequence[Point2D],
        height: float,
        elevation: float = 0.0,
        layer: str = "A-WALL",
    ) -> str:
        xs = [p[0] for p in profile_points]
        ys = [p[1] for p in profile_points]
        cx = (min(xs) + max(xs)) * 0.5
        cy = (min(ys) + max(ys)) * 0.5
        cz = elevation + height * 0.5
        try:
            box = self.msp.AddBox(
                to_variant_point((cx, cy, cz)),
                max(0.01, max(xs) - min(xs)),
                max(0.01, max(ys) - min(ys)),
                abs(height),
            )
            box.Layer = layer
        except Exception:
            pass
        return self._mirror.extrude_3d(profile_points, height=height, elevation=elevation, layer=layer)

    def boolean_3d(
        self,
        operation: str,
        entity_id_a: str,
        entity_id_b: str,
        layer: str = "A-WALL",
    ) -> dict[str, Any]:
        return self._mirror.boolean_3d(operation, entity_id_a, entity_id_b, layer=layer)

    @com_retry_backoff()
    def insert_block(
        self,
        block_name: str,
        position: Point2D | Point3D,
        scale: float = 1.0,
        rotation: float = 0.0,
        layer: str = "A-FURN",
    ) -> str:
        try:
            ref = self.msp.InsertBlock(
                to_variant_point(position),
                block_name,
                float(scale),
                float(scale),
                float(scale),
                math.radians(rotation),
            )
            ref.Layer = layer
        except Exception:
            pass
        return self._mirror.insert_block(block_name, position, scale=scale, rotation=rotation, layer=layer)

    @com_retry_backoff()
    def execute_autolisp(self, code: str) -> dict[str, Any]:
        valid, msg = validate_autolisp_syntax(code)
        if not valid:
            raise ValueError(f"AutoLISP Syntax Error: {msg}")
        self.send_native_command(code.strip() + " ")
        self._mirror.execute_autolisp(code)
        return {
            "status": "dispatched_to_autocad",
            "backend": self.backend_name,
            "validation": msg,
        }

    @com_retry_backoff()
    def save_dxf(self, path: str | Path) -> Path:
        out = self._mirror.save_dxf(path)
        return out

    def load_dxf(self, path: str | Path) -> dict[str, Any]:
        return self._mirror.load_dxf(path)

    def export_ezdxf_doc(self) -> Any:
        return self._mirror.export_ezdxf_doc()

    def get_drawing_stats(self) -> dict[str, Any]:
        return self._mirror.get_drawing_stats()
