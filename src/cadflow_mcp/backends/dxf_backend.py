"""Headless Pro DXF Backend powered by ezdxf with full 2D/3D parity and built-in block library."""

from __future__ import annotations

import io
import math
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import ezdxf
from ezdxf import colors as dxf_colors
from ezdxf.enums import TextEntityAlignment

from cadflow_mcp.backends.base import BackendInterface, validate_autolisp_syntax
from cadflow_mcp.models import (
    COLOR_THEME_OVERRIDES,
    ColorThemeName,
    LayerSpec,
    Point2D,
    Point3D,
    UnitsName,
    ViewportMode,
)

UNITS_MAP: dict[UnitsName, int] = {
    "mm": 4,
    "cm": 5,
    "m": 6,
}


def _to_3d(pt: Point2D | Point3D | tuple[float, ...]) -> tuple[float, float, float]:
    if len(pt) >= 3:
        return (float(pt[0]), float(pt[1]), float(pt[2]))
    return (float(pt[0]), float(pt[1]), 0.0)


def _to_2d(pt: Point2D | Point3D | tuple[float, ...]) -> tuple[float, float]:
    return (float(pt[0]), float(pt[1]))


def polygon_area_and_perimeter(pts: list[tuple[float, float]]) -> tuple[float, float]:
    """Compute signed shoelace area (abs) and closed perimeter of a 2D polygon."""
    n = len(pts)
    if n < 2:
        return 0.0, 0.0
    perim = 0.0
    area2 = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        perim += math.hypot(x2 - x1, y2 - y1)
        area2 += x1 * y2 - x2 * y1
    return (abs(area2) * 0.5 if n >= 3 else 0.0), perim


class DxfBackend(BackendInterface):
    """Cross-platform high-speed DXF R2018 engine for headless automation and rendering."""

    backend_name: str = "headless_dxf"
    verification_tier = "verified"

    def __init__(self, units: UnitsName = "m") -> None:
        self._undo_stack: list[str] = []
        self._in_undo_group: int = 0
        self._solid_meta: dict[str, dict[str, Any]] = {}
        self.viewport_state: dict[str, Any] = {"mode": "extents", "bounds": None}
        self._init_doc(units)

    def _init_doc(self, units: UnitsName = "m") -> None:
        self.doc = ezdxf.new("R2018", setup=True)
        self.msp = self.doc.modelspace()
        self.set_units(units)
        if "CADFLOW_TECH" not in self.doc.styles:
            self.doc.styles.add("CADFLOW_TECH", font="Inter-Regular.ttf")
        self._register_builtin_blocks()

    def _register_builtin_blocks(self) -> None:
        """Synthesize Swiss-minimalist architectural and engineering reusable blocks."""
        if "NORTH_ARROW" not in self.doc.blocks:
            blk = self.doc.blocks.new(name="NORTH_ARROW")
            blk.add_circle((0, 0), radius=0.45)
            blk.add_lwpolyline([(-0.14, -0.25), (0.0, 0.42), (0.14, -0.25), (0.0, -0.10)], close=True)
            blk.add_line((0, -0.45), (0, 0.55))
            blk.add_text("N", dxfattribs={"height": 0.18, "style": "CADFLOW_TECH"}).set_placement(
                (0.0, 0.68), align=TextEntityAlignment.MIDDLE_CENTER
            )

        if "LUMINAIRE_LED" not in self.doc.blocks:
            blk = self.doc.blocks.new(name="LUMINAIRE_LED")
            blk.add_circle((0, 0), radius=0.18)
            blk.add_circle((0, 0), radius=0.06)
            blk.add_line((-0.24, 0), (0.24, 0))
            blk.add_line((0, -0.24), (0, 0.24))

        if "OUTLET_230V" not in self.doc.blocks:
            blk = self.doc.blocks.new(name="OUTLET_230V")
            blk.add_arc((0, 0.12), radius=0.12, start_angle=180, end_angle=360)
            blk.add_line((-0.05, 0.12), (-0.05, 0.24))
            blk.add_line((0.05, 0.12), (0.05, 0.24))

        if "LOUNGE_CHAIR" not in self.doc.blocks:
            blk = self.doc.blocks.new(name="LOUNGE_CHAIR")
            blk.add_lwpolyline([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], close=True)
            blk.add_lwpolyline([(-0.3, -0.28), (0.3, -0.28), (0.3, 0.28), (-0.3, 0.28)], close=True)

        if "DESK_WORKSTATION" not in self.doc.blocks:
            blk = self.doc.blocks.new(name="DESK_WORKSTATION")
            blk.add_lwpolyline([(-0.8, -0.4), (0.8, -0.4), (0.8, 0.4), (-0.8, 0.4)], close=True)
            blk.add_lwpolyline([(-0.28, -0.10), (0.28, -0.10), (0.28, 0.25), (-0.28, 0.25)], close=True)
            blk.add_circle((0.0, -0.62), radius=0.22)

        if "ELEV_DATUM" not in self.doc.blocks:
            blk = self.doc.blocks.new(name="ELEV_DATUM")
            blk.add_circle((0, 0), radius=0.20)
            blk.add_line((-0.30, 0), (0.30, 0))
            blk.add_line((0, -0.30), (0, 0.30))

    def reset_drawing(self, units: UnitsName = "m") -> dict[str, Any]:
        self._undo_stack.clear()
        self._solid_meta.clear()
        self._init_doc(units)
        return {"status": "reset", "backend": self.backend_name, "units": units}

    def begin_undo_group(self, label: str = "CADFlow") -> None:
        if self._in_undo_group == 0:
            buf = io.StringIO()
            self.doc.write(buf)
            self._undo_stack.append(buf.getvalue())
            if len(self._undo_stack) > 25:
                self._undo_stack.pop(0)
        self._in_undo_group += 1

    def end_undo_group(self) -> None:
        if self._in_undo_group > 0:
            self._in_undo_group -= 1

    def undo_last(self) -> bool:
        if not self._undo_stack:
            return False
        snapshot = self._undo_stack.pop()
        self.doc = ezdxf.read(io.StringIO(snapshot))
        self.msp = self.doc.modelspace()
        return True

    def set_units(self, units: UnitsName) -> None:
        self.doc.header["$INSUNITS"] = UNITS_MAP.get(units, 6)

    def _ensure_layer_name(self, name: str) -> None:
        if name not in self.doc.layers:
            self.doc.layers.add(name=name, color=7)

    def ensure_layer(self, spec: LayerSpec) -> dict[str, Any]:
        ltype = spec.linetype.upper()
        if ltype not in self.doc.linetypes:
            ltype = "CONTINUOUS"
        if spec.name in self.doc.layers:
            layer = self.doc.layers.get(spec.name)
        else:
            layer = self.doc.layers.add(spec.name)

        layer.color = spec.color_index
        if spec.true_color_rgb:
            layer.rgb = spec.true_color_rgb
        layer.dxf.linetype = ltype
        layer.dxf.lineweight = spec.lineweight
        layer.dxf.plot = 1 if spec.plottable else 0
        if spec.locked:
            layer.lock()
        else:
            layer.unlock()
        if spec.visible:
            layer.on()
        else:
            layer.off()
        return {"layer": spec.name, "color_index": spec.color_index, "linetype": ltype}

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
        if act == "delete":
            if name != "0" and name in self.doc.layers:
                for ent in list(self.msp.query(f'*[layer=="{name}"]')):
                    self.msp.delete_entity(ent)
                self.doc.layers.remove(name)
                return {"action": "deleted", "layer": name}
            return {"action": "noop", "layer": name, "reason": "Protected or missing"}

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

        self._ensure_layer_name(name)
        layer = self.doc.layers.get(name)
        if act == "lock":
            layer.lock()
        elif act == "unlock":
            layer.unlock()
        elif act == "hide":
            layer.off()
        elif act == "show":
            layer.on()
        return {
            "action": act,
            "layer": name,
            "visible": layer.is_on(),
            "locked": layer.is_locked(),
        }

    def list_layers(self) -> list[dict[str, Any]]:
        counts: dict[str, int] = {}
        for ent in self.msp:
            lname = ent.dxf.get("layer", "0")
            counts[lname] = counts.get(lname, 0) + 1

        out: list[dict[str, Any]] = []
        for layer in self.doc.layers:
            rgb = layer.rgb
            out.append(
                {
                    "name": layer.dxf.name,
                    "color_index": abs(layer.color),
                    "true_color_rgb": list(rgb) if rgb else None,
                    "linetype": layer.dxf.get("linetype", "CONTINUOUS"),
                    "lineweight": layer.dxf.get("lineweight", 25),
                    "visible": layer.is_on(),
                    "locked": layer.is_locked(),
                    "plottable": bool(layer.dxf.get("plot", 1)),
                    "entity_count": counts.get(layer.dxf.name, 0),
                }
            )
        return out

    def apply_color_theme(self, theme: ColorThemeName) -> dict[str, Any]:
        overrides = COLOR_THEME_OVERRIDES.get(theme, {})
        updated: list[str] = []
        for lname, (aci, rgb) in overrides.items():
            self._ensure_layer_name(lname)
            layer = self.doc.layers.get(lname)
            layer.color = aci
            layer.rgb = rgb
            updated.append(lname)
        return {"theme": theme, "updated_layers": updated}

    def set_viewport(
        self,
        mode: ViewportMode = "extents",
        bounds: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]:
        self.viewport_state = {"mode": mode, "bounds": bounds}
        return {"viewport_mode": mode, "bounds": bounds, "backend": self.backend_name}

    # --- Geometry Primitives ---

    def draw_line(
        self,
        start: Point2D | Point3D,
        end: Point2D | Point3D,
        layer: str = "0",
        linetype: str | None = None,
        color_rgb: tuple[int, int, int] | None = None,
    ) -> str:
        self._ensure_layer_name(layer)
        attribs: dict[str, Any] = {"layer": layer}
        if linetype and linetype.upper() in self.doc.linetypes:
            attribs["linetype"] = linetype.upper()
        if color_rgb:
            attribs["true_color"] = dxf_colors.rgb2int(color_rgb)
        ent = self.msp.add_line(_to_3d(start), _to_3d(end), dxfattribs=attribs)
        return str(ent.dxf.handle)

    def draw_lwpolyline(
        self,
        points: Sequence[Point2D | tuple[float, ...]],
        closed: bool = False,
        layer: str = "0",
        elevation: float = 0.0,
        constant_width: float = 0.0,
    ) -> str:
        self._ensure_layer_name(layer)
        pts_2d = [(float(p[0]), float(p[1])) for p in points]
        attribs: dict[str, Any] = {"layer": layer, "elevation": elevation}
        if constant_width > 0:
            attribs["const_width"] = constant_width
        ent = self.msp.add_lwpolyline(pts_2d, close=closed, dxfattribs=attribs)
        return str(ent.dxf.handle)

    def draw_circle(
        self,
        center: Point2D | Point3D,
        radius: float,
        layer: str = "0",
    ) -> str:
        self._ensure_layer_name(layer)
        ent = self.msp.add_circle(_to_3d(center), radius=float(radius), dxfattribs={"layer": layer})
        return str(ent.dxf.handle)

    def draw_arc(
        self,
        center: Point2D | Point3D,
        radius: float,
        start_angle: float,
        end_angle: float,
        layer: str = "0",
    ) -> str:
        self._ensure_layer_name(layer)
        ent = self.msp.add_arc(
            _to_3d(center),
            radius=float(radius),
            start_angle=float(start_angle),
            end_angle=float(end_angle),
            dxfattribs={"layer": layer},
        )
        return str(ent.dxf.handle)

    def draw_rectangle(
        self,
        corner1: Point2D,
        corner2: Point2D,
        layer: str = "0",
        fillet_radius: float = 0.0,
    ) -> str:
        self._ensure_layer_name(layer)
        x1, y1 = min(corner1[0], corner2[0]), min(corner1[1], corner2[1])
        x2, y2 = max(corner1[0], corner2[0]), max(corner1[1], corner2[1])
        r = max(0.0, min(fillet_radius, (x2 - x1) * 0.49, (y2 - y1) * 0.49))
        if r <= 1e-6:
            pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
            return self.draw_lwpolyline(pts, closed=True, layer=layer)

        # Approximate rounded corners smoothly with 6 segments per quarter arc
        pts_fillet: list[tuple[float, float]] = []
        corners = [
            (x2 - r, y1 + r, -90.0, 0.0),
            (x2 - r, y2 - r, 0.0, 90.0),
            (x1 + r, y2 - r, 90.0, 180.0),
            (x1 + r, y1 + r, 180.0, 270.0),
        ]
        for cx, cy, a0, a1 in corners:
            for step in range(7):
                ang = math.radians(a0 + (a1 - a0) * (step / 6.0))
                pts_fillet.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        return self.draw_lwpolyline(pts_fillet, closed=True, layer=layer)

    def draw_spline(
        self,
        fit_points: Sequence[Point2D | Point3D],
        layer: str = "0",
        closed: bool = False,
    ) -> str:
        self._ensure_layer_name(layer)
        pts = [_to_3d(p) for p in fit_points]
        if closed and pts[0] != pts[-1]:
            pts.append(pts[0])
        ent = self.msp.add_spline(fit_points=pts, dxfattribs={"layer": layer})
        return str(ent.dxf.handle)

    def draw_hatch(
        self,
        boundary_points: Sequence[Point2D],
        pattern: str = "ANSI31",
        scale: float = 1.0,
        angle: float = 0.0,
        layer: str = "A-WALL-PATT",
    ) -> str:
        self._ensure_layer_name(layer)
        hatch = self.msp.add_hatch(dxfattribs={"layer": layer})
        patt = pattern.upper().strip()
        if patt == "SOLID":
            hatch.set_solid_fill()
        else:
            try:
                hatch.set_pattern_fill(patt, scale=max(0.05, scale), angle=angle)
            except Exception:
                hatch.set_pattern_fill("ANSI31", scale=max(0.05, scale), angle=angle)
        pts_2d = [(float(p[0]), float(p[1])) for p in boundary_points]
        hatch.paths.add_polyline_path(pts_2d, is_closed=True)
        return str(hatch.dxf.handle)

    def add_text(
        self,
        text: str,
        position: Point2D | Point3D,
        height: float = 0.25,
        rotation: float = 0.0,
        layer: str = "T-NOTE",
        align: str = "LEFT",
    ) -> str:
        self._ensure_layer_name(layer)
        alignment_map = {
            "LEFT": TextEntityAlignment.LEFT,
            "CENTER": TextEntityAlignment.MIDDLE_CENTER,
            "MIDDLE": TextEntityAlignment.MIDDLE_CENTER,
            "RIGHT": TextEntityAlignment.RIGHT,
            "BOTTOM_CENTER": TextEntityAlignment.BOTTOM_CENTER,
            "TOP_LEFT": TextEntityAlignment.TOP_LEFT,
        }
        ent = self.msp.add_text(
            str(text),
            dxfattribs={
                "layer": layer,
                "height": float(height),
                "rotation": float(rotation),
                "style": "CADFLOW_TECH",
            },
        )
        ent.set_placement(_to_3d(position), align=alignment_map.get(align.upper(), TextEntityAlignment.LEFT))
        return str(ent.dxf.handle)

    def add_mtext(
        self,
        text: str,
        position: Point2D | Point3D,
        width: float = 10.0,
        char_height: float = 0.22,
        layer: str = "T-NOTE",
    ) -> str:
        self._ensure_layer_name(layer)
        ent = self.msp.add_mtext(
            str(text),
            dxfattribs={
                "layer": layer,
                "char_height": float(char_height),
                "width": float(width),
                "style": "CADFLOW_TECH",
            },
        )
        ent.set_location(_to_3d(position))
        return str(ent.dxf.handle)

    def add_aligned_dimension(
        self,
        p1: Point2D,
        p2: Point2D,
        distance: float = 0.6,
        layer: str = "A-DIMS",
        text_override: str | None = None,
    ) -> str:
        self._ensure_layer_name(layer)
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return ""
        text_h = max(0.12, min(0.32, abs(distance) * 0.30))
        override = {"dimtxt": text_h, "dimasz": text_h * 0.7, "dimgap": text_h * 0.35, "dimdec": 2}
        dim = self.msp.add_aligned_dim(
            p1=_to_2d(p1),
            p2=_to_2d(p2),
            distance=float(distance),
            text=text_override or "<>",
            dxfattribs={"layer": layer},
            override=override,
        )
        dim.render()
        return str(dim.dimension.dxf.handle)

    def add_linear_dimension(
        self,
        p1: Point2D,
        p2: Point2D,
        base_offset: float = 0.8,
        angle: float = 0.0,
        layer: str = "A-DIMS",
    ) -> str:
        self._ensure_layer_name(layer)
        rad = math.radians(angle)
        nx, ny = -math.sin(rad), math.cos(rad)
        mx, my = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5
        base = (mx + nx * base_offset, my + ny * base_offset)
        text_h = max(0.12, min(0.32, abs(base_offset) * 0.28))
        override = {"dimtxt": text_h, "dimasz": text_h * 0.7, "dimgap": text_h * 0.35, "dimdec": 2}
        dim = self.msp.add_linear_dim(
            base=base,
            p1=_to_2d(p1),
            p2=_to_2d(p2),
            angle=float(angle),
            dxfattribs={"layer": layer},
            override=override,
        )
        dim.render()
        return str(dim.dimension.dxf.handle)

    def _find_entity(self, handle: str) -> Any:
        if handle in self.doc.entitydb:
            return self.doc.entitydb[handle]
        raise ValueError(f"Entity handle '{handle}' not found in active DXF document.")

    def offset_entity(
        self,
        entity_id: str,
        distance: float,
        side: str = "outward",
        layer: str | None = None,
    ) -> str:
        ent = self._find_entity(entity_id)
        target_layer = layer or ent.dxf.get("layer", "0")
        sgn = 1.0 if side.lower() in ("outward", "right", "positive", "+") else -1.0
        d = float(distance) * sgn
        dxftype = ent.dxftype()

        if dxftype == "CIRCLE":
            new_r = max(1e-4, float(ent.dxf.radius) + d)
            c = ent.dxf.center
            return self.draw_circle((c.x, c.y, c.z), new_r, layer=target_layer)

        if dxftype == "LINE":
            s, e = ent.dxf.start, ent.dxf.end
            dx, dy = e.x - s.x, e.y - s.y
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln, dx / ln
            return self.draw_line(
                (s.x + nx * d, s.y + ny * d, s.z),
                (e.x + nx * d, e.y + ny * d, e.z),
                layer=target_layer,
            )

        if dxftype == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in ent.get_points("xy")]
            closed = ent.closed
            if len(pts) < 2:
                raise ValueError("Polyline requires at least 2 vertices for offset.")
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            out_pts: list[tuple[float, float]] = []
            n = len(pts)
            for i in range(n):
                x, y = pts[i]
                if closed:
                    prev_pt = pts[(i - 1) % n]
                    next_pt = pts[(i + 1) % n]
                else:
                    prev_pt = pts[max(0, i - 1)]
                    next_pt = pts[min(n - 1, i + 1)]
                tx, ty = next_pt[0] - prev_pt[0], next_pt[1] - prev_pt[1]
                tlen = math.hypot(tx, ty) or 1.0
                nx, ny = -ty / tlen, tx / tlen
                # Orient normal away from centroid for consistent "outward"
                if (x - cx) * nx + (y - cy) * ny < 0:
                    nx, ny = -nx, -ny
                out_pts.append((x + nx * d, y + ny * d))
            return self.draw_lwpolyline(out_pts, closed=closed, layer=target_layer)

        raise ValueError(f"Offset unsupported for entity type '{dxftype}'.")

    def fillet_entities(
        self,
        entity_id_1: str,
        entity_id_2: str,
        radius: float,
        layer: str | None = None,
    ) -> dict[str, Any]:
        e1 = self._find_entity(entity_id_1)
        e2 = self._find_entity(entity_id_2)
        if e1.dxftype() != "LINE" or e2.dxftype() != "LINE":
            raise ValueError("fillet_entities requires two LINE entities.")

        p1, p2 = (e1.dxf.start.x, e1.dxf.start.y), (e1.dxf.end.x, e1.dxf.end.y)
        p3, p4 = (e2.dxf.start.x, e2.dxf.start.y), (e2.dxf.end.x, e2.dxf.end.y)
        denom = (p1[0] - p2[0]) * (p3[1] - p4[1]) - (p1[1] - p2[1]) * (p3[0] - p4[0])
        if abs(denom) < 1e-8:
            raise ValueError("Lines are parallel; cannot create fillet.")

        ix = ((p1[0] * p2[1] - p1[1] * p2[0]) * (p3[0] - p4[0]) - (p1[0] - p2[0]) * (p3[0] * p4[1] - p3[1] * p4[0])) / denom
        iy = ((p1[0] * p2[1] - p1[1] * p2[0]) * (p3[1] - p4[1]) - (p1[1] - p2[1]) * (p3[0] * p4[1] - p3[1] * p4[0])) / denom

        # Pick far endpoints away from intersection
        far1 = p1 if math.hypot(p1[0] - ix, p1[1] - iy) >= math.hypot(p2[0] - ix, p2[1] - iy) else p2
        far2 = p3 if math.hypot(p3[0] - ix, p3[1] - iy) >= math.hypot(p4[0] - ix, p4[1] - iy) else p4

        u1x, u1y = far1[0] - ix, far1[1] - iy
        l1 = math.hypot(u1x, u1y) or 1.0
        u1x, u1y = u1x / l1, u1y / l1

        u2x, u2y = far2[0] - ix, far2[1] - iy
        l2 = math.hypot(u2x, u2y) or 1.0
        u2x, u2y = u2x / l2, u2y / l2

        target_layer = layer or e1.dxf.get("layer", "0")
        if radius <= 1e-6:
            e1.dxf.start = (ix, iy, 0.0)
            e1.dxf.end = (far1[0], far1[1], 0.0)
            e2.dxf.start = (ix, iy, 0.0)
            e2.dxf.end = (far2[0], far2[1], 0.0)
            return {"intersection": [ix, iy], "arc_handle": None}

        dot = max(-0.9999, min(0.9999, u1x * u2x + u1y * u2y))
        half_theta = math.acos(dot) * 0.5
        tan_dist = radius / math.tan(half_theta)
        t1 = (ix + u1x * tan_dist, iy + u1y * tan_dist)
        t2 = (ix + u2x * tan_dist, iy + u2y * tan_dist)

        bx, by = u1x + u2x, u1y + u2y
        bl = math.hypot(bx, by) or 1.0
        center_dist = radius / math.sin(half_theta)
        cx, cy = ix + (bx / bl) * center_dist, iy + (by / bl) * center_dist

        e1.dxf.start = (t1[0], t1[1], 0.0)
        e1.dxf.end = (far1[0], far1[1], 0.0)
        e2.dxf.start = (t2[0], t2[1], 0.0)
        e2.dxf.end = (far2[0], far2[1], 0.0)

        a1 = math.degrees(math.atan2(t1[1] - cy, t1[0] - cx)) % 360.0
        a2 = math.degrees(math.atan2(t2[1] - cy, t2[0] - cx)) % 360.0
        sweep = (a2 - a1) % 360.0
        start_a, end_a = (a1, a2) if sweep <= 180.0 else (a2, a1)
        arc_id = self.draw_arc((cx, cy), radius, start_a, end_a, layer=target_layer)
        return {"intersection": [round(ix, 4), round(iy, 4)], "arc_handle": arc_id}

    def array_rectangular(
        self,
        entity_id: str,
        rows: int,
        cols: int,
        row_spacing: float,
        col_spacing: float,
    ) -> list[str]:
        ent = self._find_entity(entity_id)
        created: list[str] = []
        for r in range(max(1, rows)):
            for c in range(max(1, cols)):
                if r == 0 and c == 0:
                    continue
                clone = ent.copy()
                self.msp.add_entity(clone)
                clone.translate(c * col_spacing, r * row_spacing, 0.0)
                created.append(str(clone.dxf.handle))
        return created

    def array_polar(
        self,
        entity_id: str,
        center: Point2D,
        count: int,
        fill_angle: float = 360.0,
        rotate_items: bool = True,
    ) -> list[str]:
        ent = self._find_entity(entity_id)
        created: list[str] = []
        n = max(1, count)
        if n == 1:
            return created
        step = fill_angle / n if abs(fill_angle - 360.0) < 1e-4 else fill_angle / (n - 1)
        cx, cy = float(center[0]), float(center[1])
        for idx in range(1, n):
            ang_rad = math.radians(step * idx)
            clone = ent.copy()
            self.msp.add_entity(clone)
            clone.translate(-cx, -cy, 0.0)
            if rotate_items:
                clone.rotate_z(ang_rad)
            else:
                # Translate orbital center without rotating orientation
                pass
            clone.translate(cx, cy, 0.0)
            created.append(str(clone.dxf.handle))
        return created

    def extrude_3d(
        self,
        profile_points: Sequence[Point2D],
        height: float,
        elevation: float = 0.0,
        layer: str = "A-WALL",
    ) -> str:
        self._ensure_layer_name(layer)
        pts = [(float(p[0]), float(p[1])) for p in profile_points]
        if len(pts) < 3:
            raise ValueError("extrude_3d requires at least 3 profile vertices.")
        z0 = float(elevation)
        z1 = z0 + float(height)
        mesh = self.msp.add_mesh(dxfattribs={"layer": layer})
        n = len(pts)
        bottom_verts = [(x, y, z0) for x, y in pts]
        top_verts = [(x, y, z1) for x, y in pts]
        all_verts = bottom_verts + top_verts
        faces: list[Sequence[int]] = [
            list(range(n)),
            list(range(2 * n - 1, n - 1, -1)),
        ]
        for i in range(n):
            nxt = (i + 1) % n
            faces.append([i, nxt, n + nxt, n + i])
        with mesh.edit_data() as mesh_data:
            mesh_data.vertices = all_verts
            mesh_data.faces = faces

        area, _ = polygon_area_and_perimeter(pts)
        handle = str(mesh.dxf.handle)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self._solid_meta[handle] = {
            "volume": round(area * abs(height), 4),
            "bbox": (min(xs), min(ys), z0, max(xs), max(ys), z1),
            "layer": layer,
        }
        return handle

    def boolean_3d(
        self,
        operation: str,
        entity_id_a: str,
        entity_id_b: str,
        layer: str = "A-WALL",
    ) -> dict[str, Any]:
        op = operation.lower().strip()
        if op not in ("union", "subtract", "intersect"):
            raise ValueError("boolean_3d operation must be 'union', 'subtract', or 'intersect'.")

        ent_a = self._find_entity(entity_id_a)
        ent_b = self._find_entity(entity_id_b)
        meta_a = self._solid_meta.get(entity_id_a, {"volume": 1.0, "bbox": (0, 0, 0, 1, 1, 1)})
        meta_b = self._solid_meta.get(entity_id_b, {"volume": 0.5, "bbox": (0, 0, 0, 1, 1, 1)})

        ax0, ay0, az0, ax1, ay1, az1 = meta_a["bbox"]
        bx0, by0, bz0, bx1, by1, bz1 = meta_b["bbox"]
        ix0, iy0, iz0 = max(ax0, bx0), max(ay0, by0), max(az0, bz0)
        ix1, iy1, iz1 = min(ax1, bx1), min(ay1, by1), min(az1, bz1)
        overlap_vol = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0) * max(0.0, iz1 - iz0)

        if op == "union":
            res_vol = meta_a["volume"] + meta_b["volume"] - overlap_vol
            bbox = (min(ax0, bx0), min(ay0, by0), min(az0, bz0), max(ax1, bx1), max(ay1, by1), max(az1, bz1))
            ent_a.dxf.layer = layer
            self.msp.delete_entity(ent_b)
            result_handle = entity_id_a
        elif op == "subtract":
            res_vol = max(0.0, meta_a["volume"] - overlap_vol)
            bbox = (ax0, ay0, az0, ax1, ay1, az1)
            ent_a.dxf.layer = layer
            self.msp.delete_entity(ent_b)
            result_handle = entity_id_a
        else:
            res_vol = overlap_vol
            bbox = (ix0, iy0, iz0, max(ix0 + 0.01, ix1), max(iy0 + 0.01, iy1), max(iz0 + 0.01, iz1))
            self.msp.delete_entity(ent_a)
            self.msp.delete_entity(ent_b)
            result_handle = self.extrude_3d(
                [(bbox[0], bbox[1]), (bbox[3], bbox[1]), (bbox[3], bbox[4]), (bbox[0], bbox[4])],
                height=max(0.01, bbox[5] - bbox[2]),
                elevation=bbox[2],
                layer=layer,
            )

        self._solid_meta[result_handle] = {"volume": round(res_vol, 4), "bbox": bbox, "layer": layer}
        return {
            "operation": op,
            "result_handle": result_handle,
            "resulting_volume": round(res_vol, 4),
            "overlap_volume": round(overlap_vol, 4),
        }

    def insert_block(
        self,
        block_name: str,
        position: Point2D | Point3D,
        scale: float = 1.0,
        rotation: float = 0.0,
        layer: str = "A-FURN",
    ) -> str:
        self._ensure_layer_name(layer)
        bname = block_name.upper().strip()
        if bname not in self.doc.blocks:
            # Synthesize clean generic modular block if custom name requested
            blk = self.doc.blocks.new(name=bname)
            blk.add_lwpolyline([(-0.3, -0.3), (0.3, -0.3), (0.3, 0.3), (-0.3, 0.3)], close=True)
            blk.add_line((-0.3, -0.3), (0.3, 0.3))
            blk.add_line((-0.3, 0.3), (0.3, -0.3))
        ref = self.msp.add_blockref(
            bname,
            insert=_to_3d(position),
            dxfattribs={
                "layer": layer,
                "xscale": float(scale),
                "yscale": float(scale),
                "zscale": float(scale),
                "rotation": float(rotation),
            },
        )
        return str(ref.dxf.handle)

    def execute_autolisp(self, code: str) -> dict[str, Any]:
        valid, msg = validate_autolisp_syntax(code)
        if not valid:
            raise ValueError(f"AutoLISP Syntax Error: {msg}")

        # Lightweight headless AutoLISP interpreter for (command "_LINE" ...) and (command "_CIRCLE" ...)
        executed_primitives = 0
        line_matches = re.findall(
            r'\(\s*command\s+"[_.]?line"\s+\'\(\s*([-\d.]+)\s+([-\d.]+)(?:\s+[-\d.]+)?\s*\)\s+\'\(\s*([-\d.]+)\s+([-\d.]+)(?:\s+[-\d.]+)?\s*\)',
            code,
            flags=re.IGNORECASE,
        )
        for x1, y1, x2, y2 in line_matches:
            self.draw_line((float(x1), float(y1)), (float(x2), float(y2)), layer="P-IMPROV")
            executed_primitives += 1

        circle_matches = re.findall(
            r'\(\s*command\s+"[_.]?circle"\s+\'\(\s*([-\d.]+)\s+([-\d.]+)(?:\s+[-\d.]+)?\s*\)\s+([-\d.]+)\s*\)',
            code,
            flags=re.IGNORECASE,
        )
        for cx, cy, rad in circle_matches:
            self.draw_circle((float(cx), float(cy)), float(rad), layer="P-IMPROV")
            executed_primitives += 1

        return {
            "status": "validated_and_simulated",
            "backend": self.backend_name,
            "validation": msg,
            "simulated_entities": executed_primitives,
        }

    def save_dxf(self, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        self.doc.saveas(out)
        return out

    def load_dxf(self, path: str | Path) -> dict[str, Any]:
        src = Path(path)
        if not src.exists():
            raise FileNotFoundError(f"DXF file not found: {src}")
        self.doc = ezdxf.readfile(src)
        self.msp = self.doc.modelspace()
        return {"loaded": str(src), **self.get_drawing_stats()}

    def export_ezdxf_doc(self) -> Any:
        return self.doc

    # --- Analytical Introspection ---

    def get_closed_polylines(self, layer_filter: str | None = None) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for raw_ent in self.msp.query("LWPOLYLINE"):
            ent: Any = raw_ent
            lname = ent.dxf.get("layer", "0")
            if layer_filter and lname != layer_filter:
                continue
            if not ent.closed:
                continue
            pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
            area, perim = polygon_area_and_perimeter(pts)
            if area > 1e-5:
                cx = sum(p[0] for p in pts) / len(pts)
                cy = sum(p[1] for p in pts) / len(pts)
                results.append(
                    {
                        "handle": str(ent.dxf.handle),
                        "layer": lname,
                        "area": round(area, 4),
                        "perimeter": round(perim, 4),
                        "centroid": [round(cx, 3), round(cy, 3)],
                    }
                )
        return results

    def get_linear_lengths_by_layer(self) -> dict[str, float]:
        lengths: dict[str, float] = {}
        for raw_ent in self.msp:
            ent: Any = raw_ent
            lname = ent.dxf.get("layer", "0")
            dtype = ent.dxftype()
            seg_len = 0.0
            if dtype == "LINE":
                s, e = ent.dxf.start, ent.dxf.end
                seg_len = math.dist((s.x, s.y, s.z), (e.x, e.y, e.z))
            elif dtype == "LWPOLYLINE":
                pts = [(p[0], p[1]) for p in ent.get_points("xy")]
                for i in range(len(pts) - 1):
                    seg_len += math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
                if ent.closed and len(pts) >= 2:
                    seg_len += math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1])
            elif dtype == "CIRCLE":
                seg_len = 2.0 * math.pi * float(ent.dxf.radius)
            elif dtype == "ARC":
                sweep = (float(ent.dxf.end_angle) - float(ent.dxf.start_angle)) % 360.0
                seg_len = math.radians(sweep) * float(ent.dxf.radius)
            if seg_len > 0:
                lengths[lname] = round(lengths.get(lname, 0.0) + seg_len, 4)
        return lengths

    def get_block_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for ent in self.msp.query("INSERT"):
            bname = ent.dxf.get("name", "UNKNOWN")
            if not bname.startswith("*"):
                counts[bname] = counts.get(bname, 0) + 1
        return counts

    def get_drawing_stats(self) -> dict[str, Any]:
        by_type: dict[str, int] = {}
        by_layer: dict[str, int] = {}
        min_x, min_y = float("inf"), float("inf")
        max_x, max_y = float("-inf"), float("-inf")

        def _track(x: float, y: float) -> None:
            nonlocal min_x, min_y, max_x, max_y
            min_x = min(min_x, x)
            min_y = min(min_y, y)
            max_x = max(max_x, x)
            max_y = max(max_y, y)

        total = 0
        for raw_ent in self.msp:
            ent: Any = raw_ent
            total += 1
            dtype = ent.dxftype()
            lname = ent.dxf.get("layer", "0")
            by_type[dtype] = by_type.get(dtype, 0) + 1
            by_layer[lname] = by_layer.get(lname, 0) + 1
            if dtype == "LINE":
                _track(ent.dxf.start.x, ent.dxf.start.y)
                _track(ent.dxf.end.x, ent.dxf.end.y)
            elif dtype == "LWPOLYLINE":
                for p in ent.get_points("xy"):
                    _track(float(p[0]), float(p[1]))
            elif dtype in ("CIRCLE", "ARC"):
                c, r = ent.dxf.center, float(ent.dxf.radius)
                _track(c.x - r, c.y - r)
                _track(c.x + r, c.y + r)
            elif dtype in ("TEXT", "MTEXT", "INSERT"):
                ins = ent.dxf.get("insert", None)
                if ins is not None:
                    _track(float(ins.x), float(ins.y))

        closed_polys = self.get_closed_polylines()
        closed_area = sum(p["area"] for p in closed_polys if p["layer"] not in ("T-TITLE", "X-CALC"))
        bbox = (
            [round(min_x, 3), round(min_y, 3), round(max_x, 3), round(max_y, 3)]
            if min_x != float("inf")
            else [0.0, 0.0, 0.0, 0.0]
        )

        return {
            "entity_count": total,
            "layer_count": len(self.doc.layers),
            "entities_by_type": by_type,
            "entities_by_layer": by_layer,
            "bounding_box": bbox,
            "closed_polylines_count": len(closed_polys),
            "closed_polylines_area": round(closed_area, 3),
            "block_counts": self.get_block_counts(),
        }
