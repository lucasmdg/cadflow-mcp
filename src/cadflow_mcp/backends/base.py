"""Unified BaseCADBackend Contract, Neutral CadOp DSL, AutoLISP Validator, and Backend Factory."""

from __future__ import annotations

import hashlib
import io
import json
import sys
from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, Field

from cadflow_mcp.models import (
    ColorThemeName,
    LayerSpec,
    Point2D,
    Point3D,
    UnitsName,
    ViewportMode,
)

VerificationTier = Literal["verified", "contract-tested", "experimental"]


class CadOp(BaseModel):
    """Vendor-neutral Pydantic v2 CAD/BIM/GIS/CAM operation DSL."""

    op: str = Field(..., description="Canonical operation name, e.g. 'line.create', 'wall.create', 'stair.create'")
    params: dict[str, Any] = Field(default_factory=dict, description="Operation parameters")
    layer: str | None = Field(default=None, description="Optional target layer override")
    id: str | None = Field(default=None, description="Optional step alias for variable chaining")
    when: str | bool | None = Field(default=None, description="Optional declarative conditional expression")
    foreach: dict[str, Any] | None = Field(
        default=None,
        description="Optional loop spec: {'var': 'x', 'items': [0, 5, 10]}",
    )


def validate_autolisp_syntax(code: str) -> tuple[bool, str]:
    """Validate AutoLISP string literals, comments, and balanced parentheses before execution."""
    if not code or not code.strip():
        return False, "AutoLISP expression is empty."

    depth = 0
    in_string = False
    escape = False
    in_line_comment = False
    in_block_comment = False
    n = len(code)
    i = 0
    has_expr = False

    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""

        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue

        if in_block_comment:
            if ch == "|" and nxt == ";":
                in_block_comment = False
                i += 2
                continue
            i += 1
            continue

        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            i += 1
            continue

        if ch == ";" and nxt == "|":
            in_block_comment = True
            i += 2
            continue
        if ch == ";":
            in_line_comment = True
            i += 1
            continue
        if ch == '"':
            in_string = True
            i += 1
            continue
        if ch == "(":
            depth += 1
            has_expr = True
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return False, f"Unexpected closing parenthesis ')' at character {i}."
        i += 1

    if in_string:
        return False, "Unterminated string literal in AutoLISP code."
    if in_block_comment:
        return False, "Unterminated block comment ';| ... |;' in AutoLISP code."
    if depth != 0:
        return False, f"Unbalanced parentheses: {depth} unclosed '(' remaining."
    if not has_expr:
        return False, "AutoLISP code must contain at least one parenthesized s-expression."

    return True, "Valid AutoLISP syntax."


class BaseCADBackend(ABC):
    """Universal contract for Headless, Desktop COM, Localhost Bridges, and Cloud CAD/BIM engines."""

    backend_name: str = "abstract"
    verification_tier: VerificationTier = "experimental"
    _named_snapshots: dict[str, dict[str, Any]]

    def _ensure_snapshot_store(self) -> dict[str, dict[str, Any]]:
        if not hasattr(self, "_named_snapshots") or self._named_snapshots is None:
            self._named_snapshots = {}
        return self._named_snapshots

    # --- Universal v5.0 Lifecycle & Introspection Contract ---

    def capabilities(self) -> set[str]:
        """Return supported capability tags for CapabilityMatrix routing."""
        return {
            "draw2d",
            "solid3d",
            "bim",
            "civil",
            "gis",
            "cam",
            "render",
            "export:dxf",
            "export:ifc",
            "export:step",
            "export:stl",
            "export:obj",
            "export:gltf",
            "export:3mf",
            "export:usd",
            "export:geojson",
            "export:gcode",
            "export:svg",
            "export:png",
            "export:pdf",
        }

    def connect(self) -> dict[str, Any]:
        return {"connected": True, "backend": self.backend_name, "tier": self.verification_tier}

    def disconnect(self) -> dict[str, Any]:
        return {"connected": False, "backend": self.backend_name}

    def health(self) -> dict[str, Any]:
        stats = self.get_drawing_stats()
        return {
            "status": "healthy",
            "backend": self.backend_name,
            "verification_tier": self.verification_tier,
            "entity_count": stats.get("entity_count", 0),
            "state_hash": self.compute_state_hash(),
        }

    def compute_state_hash(self) -> str:
        """Compute deterministic SHA-256 fingerprint of active entities and layers."""
        doc = self.export_ezdxf_doc()
        records: list[str] = []
        for ent in doc.modelspace():
            dtype = ent.dxftype()
            lname = ent.dxf.get("layer", "0")
            hid = ent.dxf.get("handle", "")
            if dtype == "LINE":
                s, e = ent.dxf.start, ent.dxf.end
                records.append(f"{hid}:L:{lname}:{s.x:.3f},{s.y:.3f}-{e.x:.3f},{e.y:.3f}")
            elif dtype == "LWPOLYLINE":
                pts = [(round(float(p[0]), 3), round(float(p[1]), 3)) for p in ent.get_points("xy")]
                records.append(f"{hid}:P:{lname}:{ent.closed}:{pts}")
            elif dtype in ("CIRCLE", "ARC"):
                c = ent.dxf.center
                records.append(f"{hid}:{dtype}:{lname}:{c.x:.3f},{c.y:.3f}:{float(ent.dxf.radius):.3f}")
            elif dtype in ("TEXT", "MTEXT"):
                txt = ent.dxf.get("text", "")
                records.append(f"{hid}:T:{lname}:{txt}")
            else:
                records.append(f"{hid}:{dtype}:{lname}")
        digest = hashlib.sha256("\n".join(records).encode("utf-8")).hexdigest()
        return digest[:16]

    def entity_map(self) -> dict[str, dict[str, Any]]:
        """Return compact handle -> entity descriptor dictionary for delta-diff computation."""
        doc = self.export_ezdxf_doc()
        out: dict[str, dict[str, Any]] = {}
        for ent in doc.modelspace():
            hid = str(ent.dxf.get("handle", ""))
            dtype = ent.dxftype()
            lname = str(ent.dxf.get("layer", "0"))
            sig = f"{dtype}:{lname}"
            bbox = None
            if dtype == "LINE":
                s, e = ent.dxf.start, ent.dxf.end
                sig += f":{s.x:.3f},{s.y:.3f}-{e.x:.3f},{e.y:.3f}"
                bbox = [min(s.x, e.x), min(s.y, e.y), max(s.x, e.x), max(s.y, e.y)]
            elif dtype == "LWPOLYLINE":
                pts = [(round(float(p[0]), 3), round(float(p[1]), 3)) for p in ent.get_points("xy")]
                sig += f":{ent.closed}:{len(pts)}:{pts[:3]}"
                if pts:
                    xs = [p[0] for p in pts]
                    ys = [p[1] for p in pts]
                    bbox = [min(xs), min(ys), max(xs), max(ys)]
            elif dtype in ("CIRCLE", "ARC"):
                c, r = ent.dxf.center, float(ent.dxf.radius)
                sig += f":{c.x:.3f},{c.y:.3f}:{r:.3f}"
                bbox = [c.x - r, c.y - r, c.x + r, c.y + r]
            out[hid] = {"id": hid, "type": dtype, "layer": lname, "sig": sig, "bbox": bbox}
        return out

    def snapshot(self, label: str = "snapshot") -> dict[str, Any]:
        """Capture an in-memory Git-style versioned CAD snapshot."""
        store = self._ensure_snapshot_store()
        doc = self.export_ezdxf_doc()
        buf = io.StringIO()
        doc.write(buf)
        shash = self.compute_state_hash()
        snap_id = f"snap_{len(store) + 1:03d}_{shash[:6]}"
        meta = {
            "snapshot_id": snap_id,
            "label": label,
            "timestamp": datetime.now(UTC).isoformat(),
            "state_hash": shash,
            "entity_count": len(doc.modelspace()),
            "dxf_payload": buf.getvalue(),
            "entity_map": self.entity_map(),
        }
        store[snap_id] = meta
        store[shash] = meta
        return {
            "snapshot_id": snap_id,
            "label": label,
            "state_hash": shash,
            "entity_count": meta["entity_count"],
            "timestamp": meta["timestamp"],
        }

    def restore(self, snapshot_id: str) -> dict[str, Any]:
        """Restore drawing state from a previously captured snapshot ID or state_hash."""
        import ezdxf

        store = self._ensure_snapshot_store()
        if snapshot_id not in store:
            raise KeyError(f"Snapshot '{snapshot_id}' not found.")
        snap = store[snapshot_id]
        restored_doc = ezdxf.read(io.StringIO(snap["dxf_payload"]))
        dyn_self = cast(Any, self)
        if hasattr(self, "doc") and not isinstance(getattr(type(self), "doc", None), property):
            dyn_self.doc = restored_doc
            dyn_self.msp = restored_doc.modelspace()
        elif hasattr(self, "_mirror"):
            dyn_self._mirror.doc = restored_doc
            dyn_self._mirror.msp = restored_doc.modelspace()
        return {
            "restored": snapshot_id,
            "state_hash": self.compute_state_hash(),
            "entity_count": len(restored_doc.modelspace()),
        }

    def export(self, fmt: str, opts: dict[str, Any] | None = None) -> dict[str, Any]:
        """Export current CAD/BIM state to any supported 2D, 3D, BIM, GIS, or CAM format."""
        from cadflow_mcp.backends.renderer import render_dxf_document
        from cadflow_mcp.exporters.formats import (
            export_gcode_25d,
            export_geojson,
            export_ifc_document,
            export_mesh_3d,
            export_step_ap214,
            export_usda_scene,
        )

        options = opts or {}
        clean_fmt = fmt.lower().strip().lstrip(".")
        out_path = Path(options.get("path", f"workspace_out/export.{clean_fmt}"))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        doc = self.export_ezdxf_doc()

        if clean_fmt == "dxf":
            self.save_dxf(out_path)
            return {"format": "dxf", "path": str(out_path)}
        if clean_fmt == "ifc":
            return export_ifc_document(doc, out_path, schema=options.get("schema", "IFC4"))
        if clean_fmt in ("stl", "obj", "glb", "gltf", "3mf"):
            return export_mesh_3d(doc, out_path)
        if clean_fmt in ("step", "stp"):
            return export_step_ap214(doc, out_path)
        if clean_fmt in ("usd", "usda"):
            return export_usda_scene(doc, out_path)
        if clean_fmt == "geojson":
            return export_geojson(doc, out_path, source_epsg=options.get("source_epsg"))
        if clean_fmt in ("gcode", "nc"):
            return export_gcode_25d(doc, out_path)
        if clean_fmt in ("png", "svg", "pdf"):
            theme = options.get("theme", "dark_blueprint")
            dpi = int(options.get("dpi", 300))
            render_dxf_document(doc, out_path, theme=theme, dpi=dpi)
            return {"format": clean_fmt, "path": str(out_path), "theme": theme}
        raise ValueError(f"Unsupported export format: '{fmt}'")

    def import_(self, path: str | Path, opts: dict[str, Any] | None = None) -> dict[str, Any]:
        """Import DXF, GeoJSON, or raster/sketch files into the active CAD modelspace."""
        src = Path(path)
        ext = src.suffix.lower()
        options = opts or {}
        if ext == ".dxf":
            return self.load_dxf(src)
        if ext == ".geojson":
            data = json.loads(src.read_text(encoding="utf-8"))
            imported = 0
            for feat in data.get("features", []):
                geom = feat.get("geometry", {})
                lyr = feat.get("properties", {}).get("layer", "S-GRID")
                gtype = geom.get("type")
                coords = geom.get("coordinates", [])
                if gtype == "LineString" and len(coords) >= 2:
                    self.draw_lwpolyline([(float(c[0]), float(c[1])) for c in coords], closed=False, layer=lyr)
                    imported += 1
                elif gtype == "Polygon" and coords:
                    ring = coords[0]
                    self.draw_lwpolyline([(float(c[0]), float(c[1])) for c in ring[:-1]], closed=True, layer=lyr)
                    imported += 1
            return {"imported": str(src), "features_imported": imported}
        if ext in (".png", ".jpg", ".jpeg", ".bmp"):
            from cadflow_mcp.vision.vectorizer import image_to_cad_vector

            return image_to_cad_vector(
                self,
                src,
                scale_factor=float(options.get("scale_factor", 0.02)),
                target_layer=str(options.get("layer", "I-TRACE")),
            )
        raise ValueError(f"Unsupported import extension '{ext}'.")

    def inspect(self, query: dict[str, Any] | None = None) -> dict[str, Any]:
        """Filtered, paginated entity & layer query supporting bbox, layer, entity_type, limit, and offset."""
        q = query or {}
        layer_f = q.get("layer")
        type_f = q.get("entity_type")
        bbox_f = q.get("bbox")  # [xmin, ymin, xmax, ymax]
        limit = max(1, min(500, int(q.get("limit", 50))))
        offset = max(0, int(q.get("offset", 0)))

        emap = list(self.entity_map().values())
        filtered: list[dict[str, Any]] = []
        for item in emap:
            if layer_f and item["layer"] != layer_f:
                continue
            if type_f and item["type"] != str(type_f).upper():
                continue
            if bbox_f and item["bbox"] is not None:
                bx0, by0, bx1, by1 = item["bbox"]
                qx0, qy0, qx1, qy1 = bbox_f
                if bx1 < qx0 or bx0 > qx1 or by1 < qy0 or by0 > qy1:
                    continue
            filtered.append(item)

        page = filtered[offset : offset + limit]
        next_cursor = (offset + limit) if (offset + limit) < len(filtered) else None
        return {
            "state_hash": self.compute_state_hash(),
            "total_matching": len(filtered),
            "offset": offset,
            "limit": limit,
            "next_cursor": next_cursor,
            "items": page,
        }

    def execute(self, op: CadOp | dict[str, Any]) -> dict[str, Any]:
        """Translate and execute a single neutral CadOp against this backend."""
        from cadflow_mcp.generators import (
            architecture as gen_arch,
        )
        from cadflow_mcp.generators import (
            engineering as gen_eng,
        )
        from cadflow_mcp.generators import (
            improvisation as gen_improv,
        )
        from cadflow_mcp.generators import (
            site_civil as gen_site,
        )

        cad_op = op if isinstance(op, CadOp) else CadOp.model_validate(op)
        name = cad_op.op.lower().strip()
        p = dict(cad_op.params)
        lyr = cad_op.layer or str(p.get("layer", "A-WALL"))

        if name in ("line", "line.create", "draw_line"):
            eid = self.draw_line(tuple(p["start"]), tuple(p["end"]), layer=lyr, linetype=p.get("linetype"))
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("polyline", "polyline.create", "draw_lwpolyline"):
            pts = [tuple(pt) for pt in p["points"]]
            eid = self.draw_lwpolyline(
                pts,
                closed=bool(p.get("closed", False)),
                layer=lyr,
                elevation=float(p.get("elevation", 0.0)),
                constant_width=float(p.get("width", 0.0)),
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("wall.create", "bim.wall"):
            path = [tuple(pt) for pt in p.get("path", [(0.0, 0.0), (5.0, 0.0)])]
            thick = float(p.get("thickness", 0.25))
            x1, y1 = float(path[0][0]), float(path[0][1])
            x2, y2 = float(path[-1][0]), float(path[-1][1])
            import math

            dx, dy = x2 - x1, y2 - y1
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = (-dy / ln) * (thick * 0.5), (dx / ln) * (thick * 0.5)
            corners = [(x1 - nx, y1 - ny), (x2 - nx, y2 - ny), (x2 + nx, y2 + ny), (x1 + nx, y1 + ny)]
            eid = self.draw_lwpolyline(corners, closed=True, layer=cad_op.layer or "A-WALL")
            if p.get("hatch", True):
                self.draw_hatch(corners, pattern=str(p.get("pattern", "ANSI31")), scale=0.25, layer="A-WALL-PATT")
            return {"ok": True, "op": name, "entity_id": eid, "length_m": round(ln, 3)}

        if name in ("circle", "circle.create", "draw_circle"):
            eid = self.draw_circle(tuple(p["center"]), float(p["radius"]), layer=lyr)
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("arc", "arc.create", "draw_arc"):
            eid = self.draw_arc(
                tuple(p["center"]),
                float(p["radius"]),
                float(p.get("start_angle", 0.0)),
                float(p.get("end_angle", 90.0)),
                layer=lyr,
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("rect", "rect.create", "rectangle.create", "draw_rectangle"):
            eid = self.draw_rectangle(
                tuple(p["corner1"]),
                tuple(p["corner2"]),
                layer=lyr,
                fillet_radius=float(p.get("fillet_radius", 0.0)),
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("hatch", "hatch.create", "draw_hatch"):
            pts = [tuple(pt) for pt in p["boundary_points"]]
            eid = self.draw_hatch(
                pts,
                pattern=str(p.get("pattern", "ANSI31")),
                scale=float(p.get("scale", 1.0)),
                angle=float(p.get("angle", 0.0)),
                layer=cad_op.layer or str(p.get("layer", "A-WALL-PATT")),
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("text", "text.create", "add_text"):
            eid = self.add_text(
                str(p["text"]),
                tuple(p["position"]),
                height=float(p.get("height", 0.25)),
                rotation=float(p.get("rotation", 0.0)),
                layer=cad_op.layer or str(p.get("layer", "T-NOTE")),
                align=str(p.get("align", "LEFT")),
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("dim.linear", "add_linear_dimension"):
            eid = self.add_linear_dimension(
                tuple(p["p1"]),
                tuple(p["p2"]),
                base_offset=float(p.get("base_offset", 0.8)),
                angle=float(p.get("angle", 0.0)),
                layer=cad_op.layer or "A-DIMS",
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("dim.aligned", "add_aligned_dimension"):
            eid = self.add_aligned_dimension(
                tuple(p["p1"]),
                tuple(p["p2"]),
                distance=float(p.get("distance", 0.6)),
                layer=cad_op.layer or "A-DIMS",
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("offset", "entity.offset"):
            eid = self.offset_entity(
                str(p["entity_id"]),
                float(p["distance"]),
                side=str(p.get("side", "outward")),
                layer=cad_op.layer,
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("block.insert", "insert_block"):
            eid = self.insert_block(
                str(p["block_name"]),
                tuple(p["position"]),
                scale=float(p.get("scale", 1.0)),
                rotation=float(p.get("rotation", 0.0)),
                layer=cad_op.layer or str(p.get("layer", "A-FURN")),
            )
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("solid.extrude", "extrude_3d"):
            pts = [tuple(pt) for pt in p["profile_points"]]
            eid = self.extrude_3d(pts, float(p["height"]), elevation=float(p.get("elevation", 0.0)), layer=lyr)
            return {"ok": True, "op": name, "entity_id": eid}

        if name in ("door.create", "bim.door"):
            gen_arch.draw_door_90(
                self,
                hinge=tuple(p.get("hinge", (0.0, 0.0))),
                width=float(p.get("width", 0.90)),
                orientation_deg=float(p.get("orientation_deg", 0.0)),
                swing_ccw=bool(p.get("swing_ccw", True)),
            )
            return {"ok": True, "op": name}

        if name in ("window.create", "bim.window"):
            gen_arch.draw_glazed_window(
                self,
                p1=tuple(p.get("p1", (0.0, 0.0))),
                p2=tuple(p.get("p2", (1.5, 0.0))),
                wall_thickness=float(p.get("wall_thickness", 0.28)),
            )
            return {"ok": True, "op": name}

        if name in ("floorplan.generate", "arch.floorplan"):
            res = gen_arch.generate_floorplan_module(
                self,
                width=float(p.get("width", 12.0)),
                depth=float(p.get("depth", 8.5)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
                include_furniture=bool(p.get("include_furniture", True)),
            )
            return {"ok": True, "op": name, **res}

        if name in ("stair.create", "arch.stair"):
            res = gen_arch.generate_staircase(
                self,
                stair_type=str(p.get("type", "straight")),
                floor_height=float(p.get("floor_height", 3.06)),
                width=float(p.get("width", 1.20)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("grid.create", "arch.grid"):
            res = gen_arch.generate_structural_grid(
                self,
                x_axes=[float(v) for v in p.get("x_axes", [0.0, 5.0, 10.0])],
                y_axes=[float(v) for v in p.get("y_axes", [0.0, 4.0, 8.0])],
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("titleblock.create", "iso.titleblock"):
            res = gen_arch.generate_title_block(
                self,
                project=str(p.get("project", "CADFLOW PROJECT")),
                client=str(p.get("client", "CLIENT")),
                author=str(p.get("author", "CADFLOW MCP")),
                discipline=str(p.get("discipline", "ENGINEERING")),
                scale=str(p.get("scale", "1:50")),
                sheet_number=str(p.get("sheet_number", "A-101")),
                paper_size=str(p.get("paper_size", "A3")),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("truss.create", "struct.truss"):
            res = gen_eng.generate_truss(
                self,
                truss_type=str(p.get("type", "pratt")),
                span=float(p.get("span", 14.0)),
                height=float(p.get("height", 2.2)),
                panels=int(p.get("panels", 8)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("gear.create", "mech.gear"):
            res = gen_eng.generate_spur_gear(
                self,
                module=float(p.get("module", 4.0)),
                teeth=int(p.get("teeth", 24)),
                bore_diameter=float(p.get("bore_diameter", 22.0)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("mep.route", "mep.create"):
            res = gen_eng.generate_mep_routing(
                self,
                waypoints=[tuple(pt) for pt in p["waypoints"]],
                system=str(p.get("system", "hvac")),
                pipe_or_tray_width=float(p.get("width", 0.30)),
            )
            return {"ok": True, "op": name, **res}

        if name in ("topo.contour", "civil.topography"):
            res = gen_site.generate_topographic_contours(
                self,
                width=float(p.get("width", 40.0)),
                depth=float(p.get("depth", 28.0)),
                contour_interval=float(p.get("interval", 0.5)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("sunpath.create", "solar.sunpath"):
            res = gen_site.generate_solar_sunpath_diagram(
                self,
                latitude_deg=float(p.get("latitude_deg", 40.4)),
                radius=float(p.get("radius", 6.5)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("parking.create", "civil.parking"):
            res = gen_site.generate_parking_and_site_layout(
                self,
                stalls_per_row=int(p.get("stalls_per_row", 8)),
                rows=int(p.get("rows", 2)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("steel.section", "struct.steel"):
            res = gen_site.generate_steel_profile_section(
                self,
                profile=str(p.get("profile", "IPE_300")),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("footing.create", "struct.footing"):
            res = gen_site.generate_foundation_footing(
                self,
                width_m=float(p.get("width_m", 2.2)),
                depth_m=float(p.get("depth_m", 2.2)),
                height_m=float(p.get("height_m", 0.65)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("cnc.plate", "cam.plate"):
            res = gen_site.generate_cnc_enclosure_plate(
                self,
                width_mm=float(p.get("width_mm", 220.0)),
                height_mm=float(p.get("height_mm", 140.0)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("improv.design", "improv.voronoi"):
            res = gen_improv.improvise_parametric_design(
                self,
                pattern=str(p.get("pattern", "voronoi_facade")),
                width=float(p.get("width", 16.0)),
                height=float(p.get("height", 9.0)),
                density=int(p.get("density", 36)),
                origin=tuple(p.get("origin", (0.0, 0.0))),
            )
            return {"ok": True, "op": name, **res}

        if name in ("layer.ensure", "layer.manage"):
            res = self.manage_layer(
                action=str(p.get("action", "create")),
                name=str(p.get("name", lyr)),
                color_index=int(p.get("color_index", 7)),
                linetype=str(p.get("linetype", "CONTINUOUS")),
            )
            return {"ok": True, "op": name, **res}

        if name in ("axon.wireframe", "axonometric.create"):
            from cadflow_mcp.generators import minimalist_sheets as gen_min

            res = gen_min.generate_axonometric_wireframe(
                self,
                width_m=float(p.get("width_m", 12.0)),
                depth_m=float(p.get("depth_m", 9.0)),
                wall_height_m=float(p.get("wall_height_m", 2.9)),
            )
            return {"ok": True, "op": name, **res}

        if name in ("axon.exploded", "bim.exploded"):
            from cadflow_mcp.generators import minimalist_sheets as gen_min

            res = gen_min.generate_exploded_bim_axonometric(
                self,
                width_m=float(p.get("width_m", 10.0)),
                depth_m=float(p.get("depth_m", 7.5)),
            )
            return {"ok": True, "op": name, **res}

        if name in ("sheet.competition", "board.swiss"):
            from cadflow_mcp.generators import minimalist_sheets as gen_min

            res = gen_min.generate_swiss_competition_board(
                self,
                project_name=str(p.get("project_name", "PAVILION ZURICH // 04")),
            )
            return {"ok": True, "op": name, **res}

        if name in ("style.polish", "minimal.polish"):
            from cadflow_mcp.generators import minimalist_sheets as gen_min

            res = gen_min.apply_minimalist_style_polish(self)
            return {"ok": True, "op": name, **res}

        raise ValueError(f"Unknown CadOp '{cad_op.op}'.")

    # --- Low-Level Primitive Abstract Interface (implemented by DxfBackend & ComAutoCADBackend) ---

    @abstractmethod
    def reset_drawing(self, units: UnitsName = "m") -> dict[str, Any]: ...

    @abstractmethod
    def begin_undo_group(self, label: str = "CADFlow") -> None: ...

    @abstractmethod
    def end_undo_group(self) -> None: ...

    @abstractmethod
    def undo_last(self) -> bool: ...

    @abstractmethod
    def set_units(self, units: UnitsName) -> None: ...

    @abstractmethod
    def ensure_layer(self, spec: LayerSpec) -> dict[str, Any]: ...

    @abstractmethod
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
    ) -> dict[str, Any]: ...

    @abstractmethod
    def list_layers(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    def apply_color_theme(self, theme: ColorThemeName) -> dict[str, Any]: ...

    @abstractmethod
    def set_viewport(
        self,
        mode: ViewportMode = "extents",
        bounds: tuple[float, float, float, float] | None = None,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def draw_line(
        self,
        start: Point2D | Point3D,
        end: Point2D | Point3D,
        layer: str = "0",
        linetype: str | None = None,
        color_rgb: tuple[int, int, int] | None = None,
    ) -> str: ...

    @abstractmethod
    def draw_lwpolyline(
        self,
        points: Sequence[Point2D | tuple[float, ...]],
        closed: bool = False,
        layer: str = "0",
        elevation: float = 0.0,
        constant_width: float = 0.0,
    ) -> str: ...

    @abstractmethod
    def draw_circle(self, center: Point2D | Point3D, radius: float, layer: str = "0") -> str: ...

    @abstractmethod
    def draw_arc(
        self,
        center: Point2D | Point3D,
        radius: float,
        start_angle: float,
        end_angle: float,
        layer: str = "0",
    ) -> str: ...

    @abstractmethod
    def draw_rectangle(
        self,
        corner1: Point2D,
        corner2: Point2D,
        layer: str = "0",
        fillet_radius: float = 0.0,
    ) -> str: ...

    @abstractmethod
    def draw_spline(
        self,
        fit_points: Sequence[Point2D | Point3D],
        layer: str = "0",
        closed: bool = False,
    ) -> str: ...

    @abstractmethod
    def draw_hatch(
        self,
        boundary_points: Sequence[Point2D],
        pattern: str = "ANSI31",
        scale: float = 1.0,
        angle: float = 0.0,
        layer: str = "A-WALL-PATT",
    ) -> str: ...

    @abstractmethod
    def add_text(
        self,
        text: str,
        position: Point2D | Point3D,
        height: float = 0.25,
        rotation: float = 0.0,
        layer: str = "T-NOTE",
        align: str = "LEFT",
    ) -> str: ...

    @abstractmethod
    def add_mtext(
        self,
        text: str,
        position: Point2D | Point3D,
        width: float = 10.0,
        char_height: float = 0.22,
        layer: str = "T-NOTE",
    ) -> str: ...

    @abstractmethod
    def add_aligned_dimension(
        self,
        p1: Point2D,
        p2: Point2D,
        distance: float = 0.6,
        layer: str = "A-DIMS",
        text_override: str | None = None,
    ) -> str: ...

    @abstractmethod
    def add_linear_dimension(
        self,
        p1: Point2D,
        p2: Point2D,
        base_offset: float = 0.8,
        angle: float = 0.0,
        layer: str = "A-DIMS",
    ) -> str: ...

    @abstractmethod
    def offset_entity(
        self,
        entity_id: str,
        distance: float,
        side: str = "outward",
        layer: str | None = None,
    ) -> str: ...

    @abstractmethod
    def fillet_entities(
        self,
        entity_id_1: str,
        entity_id_2: str,
        radius: float,
        layer: str | None = None,
    ) -> dict[str, Any]: ...

    @abstractmethod
    def array_rectangular(
        self,
        entity_id: str,
        rows: int,
        cols: int,
        row_spacing: float,
        col_spacing: float,
    ) -> list[str]: ...

    @abstractmethod
    def array_polar(
        self,
        entity_id: str,
        center: Point2D,
        count: int,
        fill_angle: float = 360.0,
        rotate_items: bool = True,
    ) -> list[str]: ...

    @abstractmethod
    def extrude_3d(
        self,
        profile_points: Sequence[Point2D],
        height: float,
        elevation: float = 0.0,
        layer: str = "A-WALL",
    ) -> str: ...

    @abstractmethod
    def boolean_3d(
        self,
        operation: str,
        entity_id_a: str,
        entity_id_b: str,
        layer: str = "A-WALL",
    ) -> dict[str, Any]: ...

    @abstractmethod
    def insert_block(
        self,
        block_name: str,
        position: Point2D | Point3D,
        scale: float = 1.0,
        rotation: float = 0.0,
        layer: str = "A-FURN",
    ) -> str: ...

    @abstractmethod
    def execute_autolisp(self, code: str) -> dict[str, Any]: ...

    @abstractmethod
    def save_dxf(self, path: str | Path) -> Path: ...

    @abstractmethod
    def load_dxf(self, path: str | Path) -> dict[str, Any]: ...

    @abstractmethod
    def export_ezdxf_doc(self) -> Any: ...

    @abstractmethod
    def get_drawing_stats(self) -> dict[str, Any]: ...


# Backward-compatible alias used across v1 modules
BackendInterface = BaseCADBackend


def create_backend(mode: str = "auto", launch_autocad: bool = False) -> BaseCADBackend:
    """Instantiate COM Live AutoCAD/DWG backend or Headless Universal DXF backend."""
    normalized = mode.lower().strip()
    if normalized in ("com", "autocad", "bricscad", "zwcad", "gstarcad", "nanocad"):
        from cadflow_mcp.backends.com_backend import ComAutoCADBackend

        prog_map = {
            "bricscad": "BricscadApp.AcadApplication",
            "zwcad": "ZWCAD.Application",
            "gstarcad": "GstarCAD.Application",
            "nanocad": "nanoCAD.Application",
        }
        return ComAutoCADBackend(
            launch_if_closed=launch_autocad,
            prog_id=prog_map.get(normalized, "AutoCAD.Application"),
        )

    if normalized == "auto" and sys.platform == "win32":
        from cadflow_mcp.backends.com_backend import ComAutoCADBackend, is_autocad_running

        if is_autocad_running():
            try:
                return ComAutoCADBackend(launch_if_closed=False)
            except Exception:
                pass

    from cadflow_mcp.backends.dxf_backend import DxfBackend

    backend = DxfBackend()
    backend.verification_tier = "verified"
    return backend
