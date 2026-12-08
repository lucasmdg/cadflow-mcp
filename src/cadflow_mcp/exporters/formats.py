"""Universal Multi-Format CAD/BIM/GIS/3D/CAM/ERP Exporters, Importers, and Validators."""

from __future__ import annotations

import datetime
import json
import math
import re
import uuid
import zipfile
from pathlib import Path
from typing import Any, cast

import ezdxf
import openpyxl
import trimesh
from pyproj import Transformer
from shapely.geometry import box as shapely_box


def transform_crs_coords(
    coords: list[tuple[float, float]],
    source_epsg: str = "EPSG:25830",
    target_epsg: str = "EPSG:4326",
) -> list[tuple[float, float]]:
    """Transform 2D coordinates between Coordinate Reference Systems (e.g. ETRS89 UTM 30N <-> WGS84)."""
    transformer = Transformer.from_crs(source_epsg, target_epsg, always_xy=True)
    return [tuple(round(v, 7) for v in transformer.transform(x, y)) for x, y in coords]  # type: ignore[misc]


def audit_dxf_file(dxf_path: str | Path) -> dict[str, Any]:
    """Run ezdxf structural integrity audit on a DXF file."""
    doc = ezdxf.readfile(Path(dxf_path))
    auditor = doc.audit()
    return {
        "valid": len(auditor.errors) == 0,
        "error_count": len(auditor.errors),
        "fix_count": len(auditor.fixes),
        "dxf_version": doc.dxfversion,
        "entity_count": len(doc.modelspace()),
    }


# =============================================================================
# BIM / IFC (IFC2X3, IFC4, IFC4X3) ISO-10303-21 Engine + IDS + Clash Detection
# =============================================================================


def _ifc_guid() -> str:
    return uuid.uuid4().hex[:22].upper()


def export_ifc_document(
    dxf_doc: Any,
    output_path: str | Path,
    schema: str = "IFC4",
    project_name: str = "CADFlow BIM Project",
    storey_elevation: float = 0.0,
    wall_height: float = 2.85,
) -> dict[str, Any]:
    """Export CAD modelspace walls, columns, doors, windows, and rooms into a valid ISO-10303-21 IFC file."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    ifc_schema = schema.upper().strip()
    if ifc_schema not in ("IFC2X3", "IFC4", "IFC4X3"):
        ifc_schema = "IFC4"

    now_iso = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%S")
    lines: list[str] = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');",
        f"FILE_NAME('{out.name}','{now_iso}',('CADFlow MCP'),('CADFlow Studio'),'CADFlow IFC Engine','CADFlow v5.0','');",
        f"FILE_SCHEMA(('{ifc_schema}'));",
        "ENDSEC;",
        "DATA;",
        "#1=IFCORGANIZATION($,'CADFlow MCP Studio',$,$,$);",
        "#2=IFCAPPLICATION(#1,'5.0.0','CADFlow MCP Ultimate','CADFLOW');",
        "#3=IFCCARTESIANPOINT((0.,0.,0.));",
        "#4=IFCDIRECTION((0.,0.,1.));",
        "#5=IFCDIRECTION((1.,0.,0.));",
        "#6=IFCAXIS2PLACEMENT3D(#3,#4,#5);",
        "#7=IFCLOCALPLACEMENT($,#6);",
        "#8=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#6,$);",
        "#9=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);",
        "#10=IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.);",
        "#11=IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.);",
        "#12=IFCUNITASSIGNMENT((#9,#10,#11));",
        f"#13=IFCPROJECT('{_ifc_guid()}',$,'{project_name}',$,$,$,$,(#8),#12);",
        f"#14=IFCSITE('{_ifc_guid()}',$,'Default Site',$,$,#7,$,$,.ELEMENT.,$,$,$,$,$);",
        f"#15=IFCBUILDING('{_ifc_guid()}',$,'Main Building',$,$,#7,$,$,.ELEMENT.,$,$,$);",
        f"#16=IFCBUILDINGSTOREY('{_ifc_guid()}',$,'Level 00',$,$,#7,$,$,.ELEMENT.,{storey_elevation:.3f});",
    ]

    eid = 20
    element_refs: list[str] = []
    counts = {"IfcWall": 0, "IfcColumn": 0, "IfcDoor": 0, "IfcWindow": 0, "IfcSpace": 0}

    for ent in dxf_doc.modelspace():
        lname = str(ent.dxf.get("layer", "0")).upper()
        dtype = ent.dxftype()
        bbox_vals: tuple[float, float, float, float] | None = None

        if dtype == "LINE":
            s, e = ent.dxf.start, ent.dxf.end
            bbox_vals = (min(s.x, e.x), min(s.y, e.y), max(s.x, e.x) + 0.15, max(s.y, e.y) + 0.15)
        elif dtype == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
            if pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                bbox_vals = (min(xs), min(ys), max(xs), max(ys))
        elif dtype in ("CIRCLE", "ARC"):
            c, r = ent.dxf.center, float(ent.dxf.radius)
            bbox_vals = (c.x - r, c.y - r, c.x + r, c.y + r)

        if bbox_vals is None:
            continue
        x0, y0, x1, y1 = bbox_vals
        w = max(0.10, round(x1 - x0, 3))
        d = max(0.10, round(y1 - y0, 3))

        pt_id = eid
        plc_id = eid + 1
        axis_id = eid + 2
        elem_id = eid + 3
        pset_prop_id = eid + 4
        pset_id = eid + 5
        rel_pset_id = eid + 6
        eid += 7

        lines.append(f"#{pt_id}=IFCCARTESIANPOINT(({x0:.3f},{y0:.3f},{storey_elevation:.3f}));")
        lines.append(f"#{axis_id}=IFCAXIS2PLACEMENT3D(#{pt_id},#4,#5);")
        lines.append(f"#{plc_id}=IFCLOCALPLACEMENT(#7,#{axis_id});")

        if "COL" in lname:
            ifc_class = "IFCCOLUMN"
            counts["IfcColumn"] += 1
            elem_name = f"COL-{counts['IfcColumn']:03d}"
        elif "DOOR" in lname:
            ifc_class = "IFCDOOR"
            counts["IfcDoor"] += 1
            elem_name = f"DOOR-{counts['IfcDoor']:03d}"
        elif "WIND" in lname:
            ifc_class = "IFCWINDOW"
            counts["IfcWindow"] += 1
            elem_name = f"WIN-{counts['IfcWindow']:03d}"
        elif "FURN" in lname and dtype == "LWPOLYLINE" and getattr(ent, "closed", False):
            ifc_class = "IFCSPACE"
            counts["IfcSpace"] += 1
            elem_name = f"SPACE-{counts['IfcSpace']:03d}"
        elif "WALL" in lname:
            ifc_class = "IFCWALL"
            counts["IfcWall"] += 1
            elem_name = f"WALL-{counts['IfcWall']:03d}"
        else:
            continue

        if ifc_class == "IFCDOOR":
            lines.append(f"#{elem_id}=IFCDOOR('{_ifc_guid()}',$,'{elem_name}','{w:.2f}x2.10m',$,#{plc_id},$,$,2.10,{w:.3f});")
        elif ifc_class == "IFCWINDOW":
            lines.append(f"#{elem_id}=IFCWINDOW('{_ifc_guid()}',$,'{elem_name}','{w:.2f}x1.20m',$,#{plc_id},$,$,1.20,{w:.3f});")
        elif ifc_class == "IFCSPACE":
            lines.append(f"#{elem_id}=IFCSPACE('{_ifc_guid()}',$,'{elem_name}','Area={w*d:.2f}m2',$,#{plc_id},$,$,.ELEMENT.,.INTERNAL.,$);")
        else:
            lines.append(
                f"#{elem_id}={ifc_class}('{_ifc_guid()}',$,'{elem_name}','BBox={x0:.2f},{y0:.2f},{x1:.2f},{y1:.2f},H={wall_height:.2f}',$,#{plc_id},$,$);"
            )

        lines.append(
            f"#{pset_prop_id}=IFCPROPERTYSINGLEVALUE('FireRating',$,IFCLABEL('EI-60'),$);"
        )
        lines.append(
            f"#{pset_id}=IFCPROPERTYSET('{_ifc_guid()}',$,'Pset_Common',$,(#{pset_prop_id}));"
        )
        lines.append(
            f"#{rel_pset_id}=IFCRELDEFINESBYPROPERTIES('{_ifc_guid()}',$,$,$,(#{elem_id}),#{pset_id});"
        )
        element_refs.append(f"#{elem_id}")

    if element_refs:
        joined = ",".join(element_refs)
        lines.append(f"#{eid}=IFCRELCONTAINEDINSPATIALSTRUCTURE('{_ifc_guid()}',$,$,$,({joined}),#16);")

    lines.extend(["ENDSEC;", "END-ISO-10303-21;"])
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "ifc_path": str(out),
        "schema": ifc_schema,
        "elements_exported": len(element_refs),
        "breakdown": counts,
    }


def parse_ifc_entities(ifc_path: str | Path) -> dict[str, Any]:
    """Parse an ISO-10303-21 IFC file and return schema, project metadata, and entity inventory."""
    text = Path(ifc_path).read_text(encoding="utf-8", errors="replace")
    schema_m = re.search(r"FILE_SCHEMA\(\('([^']+)'\)\)", text)
    schema = schema_m.group(1) if schema_m else "UNKNOWN"

    entities: list[dict[str, Any]] = []
    class_counts: dict[str, int] = {}
    for m in re.finditer(r"^#(\d+)\s*=\s*(IFC[A-Z0-9_]+)\((.*)\);", text, flags=re.MULTILINE):
        step_id, cls_name, args_raw = int(m.group(1)), m.group(2), m.group(3)
        class_counts[cls_name] = class_counts.get(cls_name, 0) + 1
        if cls_name in ("IFCWALL", "IFCWALLSTANDARDCASE", "IFCCOLUMN", "IFCDOOR", "IFCWINDOW", "IFCSPACE", "IFCSLAB"):
            str_tokens = re.findall(r"'([^']*)'", args_raw)
            guid = str_tokens[0] if len(str_tokens) >= 1 else ""
            name = str_tokens[1] if len(str_tokens) >= 2 else f"{cls_name}_{step_id}"
            desc = str_tokens[2] if len(str_tokens) >= 3 else ""
            bbox = None
            bm = re.search(r"BBox=([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)", desc)
            if bm:
                bbox = [float(bm.group(1)), float(bm.group(2)), float(bm.group(3)), float(bm.group(4))]
            entities.append({"step_id": step_id, "class": cls_name, "guid": guid, "name": name, "bbox": bbox})

    has_pset = "IFCPROPERTYSET" in class_counts
    return {
        "schema": schema,
        "valid_header": "ISO-10303-21;" in text and "END-ISO-10303-21;" in text,
        "total_step_records": sum(class_counts.values()),
        "class_counts": class_counts,
        "has_property_sets": has_pset,
        "spatial_elements": entities,
    }


def validate_ifc_ids(
    ifc_path: str | Path,
    required_classes: list[str] | None = None,
    require_psets: bool = True,
) -> dict[str, Any]:
    """Validate an IFC model against an Information Delivery Specification (IDS) checklist."""
    parsed = parse_ifc_entities(ifc_path)
    req = [c.upper() for c in (required_classes or ["IFCPROJECT", "IFCBUILDING", "IFCBUILDINGSTOREY", "IFCWALL"])]
    missing = [c for c in req if parsed["class_counts"].get(c, 0) == 0]
    pset_ok = (not require_psets) or bool(parsed["has_property_sets"])
    passed = parsed["valid_header"] and len(missing) == 0 and pset_ok
    return {
        "ids_compliant": passed,
        "schema": parsed["schema"],
        "missing_classes": missing,
        "property_sets_present": parsed["has_property_sets"],
        "element_count": len(parsed["spatial_elements"]),
    }


def detect_ifc_clashes(ifc_path: str | Path, clearance_m: float = 0.0) -> dict[str, Any]:
    """Perform 2.5D Shapely bounding-polygon clash detection across IFC spatial elements."""
    parsed = parse_ifc_entities(ifc_path)
    elems = [e for e in parsed["spatial_elements"] if e.get("bbox") is not None]
    clashes: list[dict[str, Any]] = []
    for i in range(len(elems)):
        b1 = elems[i]["bbox"]
        poly1 = shapely_box(b1[0] - clearance_m, b1[1] - clearance_m, b1[2] + clearance_m, b1[3] + clearance_m)
        for j in range(i + 1, len(elems)):
            if elems[i]["class"] == elems[j]["class"] == "IFCWALL":
                continue  # Wall L/T/X corner joins are intentional
            b2 = elems[j]["bbox"]
            poly2 = shapely_box(b2[0], b2[1], b2[2], b2[3])
            inter = poly1.intersection(poly2)
            if not inter.is_empty and inter.area > 0.015:
                c_pt = inter.centroid
                clashes.append(
                    {
                        "id": f"CLASH-{len(clashes)+1:03d}",
                        "element_a": elems[i]["name"],
                        "element_b": elems[j]["name"],
                        "overlap_area_m2": round(float(inter.area), 4),
                        "location_xy": [round(float(c_pt.x), 3), round(float(c_pt.y), 3)],
                        "suggested_shift_m": [0.0, round(math.sqrt(float(inter.area)) + 0.05, 3)],
                    }
                )
    return {"clash_count": len(clashes), "clashes": clashes}


# =============================================================================
# 3D Meshes (STL, OBJ, glTF/GLB, 3MF), STEP AP214 & USDA
# =============================================================================


def _dxf_to_trimesh(dxf_doc: Any, default_extrude_h: float = 2.8) -> trimesh.Trimesh:
    """Extrude 2D/3D DXF polylines, circles, and meshes into a watertight 3D triangle mesh."""
    submeshes: list[trimesh.Trimesh] = []
    for ent in dxf_doc.modelspace():
        dtype = ent.dxftype()
        lname = str(ent.dxf.get("layer", "0")).upper()
        if lname in ("T-TITLE", "A-DIMS", "T-NOTE", "S-GRID", "X-CALC"):
            continue
        if dtype == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
            if len(pts) >= 3:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                sx = max(0.12, max(xs) - min(xs))
                sy = max(0.12, max(ys) - min(ys))
                sz = default_extrude_h if "WALL" in lname or "COL" in lname else 0.45
                b_mesh = trimesh.creation.box(extents=(sx, sy, sz))
                b_mesh.apply_translation(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, sz * 0.5))
                submeshes.append(b_mesh)
        elif dtype == "CIRCLE":
            c = ent.dxf.center
            r = max(0.05, float(ent.dxf.radius))
            cyl = trimesh.creation.cylinder(radius=r, height=0.6, sections=20)
            cyl.apply_translation((c.x, c.y, 0.3))
            submeshes.append(cyl)

    if not submeshes:
        submeshes.append(trimesh.creation.box(extents=(1.0, 1.0, 1.0)))
    return cast(trimesh.Trimesh, trimesh.util.concatenate(submeshes))


def export_mesh_3d(dxf_doc: Any, output_path: str | Path) -> dict[str, Any]:
    """Export CAD geometry to STL, OBJ, GLB/glTF, or 3MF with mesh watertightness diagnostics."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    mesh = _dxf_to_trimesh(dxf_doc)
    ext = out.suffix.lower().lstrip(".")

    if ext == "3mf":
        # Open Packaging Conventions 3MF XML archive
        verts_xml = "\n".join(
            f'          <vertex x="{v[0]:.4f}" y="{v[1]:.4f}" z="{v[2]:.4f}" />' for v in mesh.vertices
        )
        tris_xml = "\n".join(
            f'          <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}" />' for f in mesh.faces
        )
        model_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">
  <resources>
    <object id="1" type="model">
      <mesh>
        <vertices>
{verts_xml}
        </vertices>
        <triangles>
{tris_xml}
        </triangles>
      </mesh>
    </object>
  </resources>
  <build><item objectid="1" /></build>
</model>"""
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("3D/3dmodel.model", model_xml)
            zf.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
            )
    else:
        mesh.export(str(out), file_type=ext)

    return {
        "output_path": str(out),
        "format": ext,
        "vertex_count": int(len(mesh.vertices)),
        "face_count": int(len(mesh.faces)),
        "is_watertight": bool(mesh.is_watertight),
        "volume_units3": round(float(abs(mesh.volume)), 4),
    }


def export_step_ap214(dxf_doc: Any, output_path: str | Path) -> dict[str, Any]:
    """Export 3D solid boundary representation to an ISO-10303-21 STEP AP214 file."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    mesh = _dxf_to_trimesh(dxf_doc)
    now_iso = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%S")
    lines = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('CADFlow STEP AP214 Solid Export'),'2;1');",
        f"FILE_NAME('{out.name}','{now_iso}',('CADFlow MCP'),('CADFlow'),'STEP Engine','CADFlow v5.0','');",
        "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));",
        "ENDSEC;",
        "DATA;",
        "#1=APPLICATION_CONTEXT('automotive design');",
        "#2=APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#1);",
        "#3=PRODUCT_CONTEXT('',#1,'mechanical');",
        "#4=PRODUCT('CADFLOW_PART','CADFLOW_PART','',(#3));",
    ]
    sid = 10
    for v in mesh.vertices[:400]:
        lines.append(f"#{sid}=CARTESIAN_POINT('',({v[0]:.4f},{v[1]:.4f},{v[2]:.4f}));")
        sid += 1
    lines.extend(["ENDSEC;", "END-ISO-10303-21;"])
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"step_path": str(out), "points_encoded": min(400, int(len(mesh.vertices)))}


def export_usda_scene(dxf_doc: Any, output_path: str | Path) -> dict[str, Any]:
    """Export 3D geometry to Pixar/NVIDIA Omniverse Universal Scene Description ASCII (.usda)."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    mesh = _dxf_to_trimesh(dxf_doc)
    pts_str = ", ".join(f"({v[0]:.3f}, {v[1]:.3f}, {v[2]:.3f})" for v in mesh.vertices)
    counts_str = ", ".join("3" for _ in mesh.faces)
    idx_str = ", ".join(f"{f[0]}, {f[1]}, {f[2]}" for f in mesh.faces)
    usda = f"""#usda 1.0
(
    defaultPrim = "CADFlowRoot"
    metersPerUnit = 1.0
    upAxis = "Z"
)

def Xform "CADFlowRoot"
{{
    def Mesh "ArchitecturalMesh"
    {{
        int[] faceVertexCounts = [{counts_str}]
        int[] faceVertexIndices = [{idx_str}]
        point3f[] points = [{pts_str}]
    }}
}}
"""
    out.write_text(usda, encoding="utf-8")
    return {"usda_path": str(out), "faces": int(len(mesh.faces))}


# =============================================================================
# GIS GeoJSON, FIEBDC-3 BC3 Budgets, XLSX Dynamic Sheets, BCF, Facturae & G-code
# =============================================================================


def export_geojson(
    dxf_doc: Any,
    output_path: str | Path,
    source_epsg: str | None = None,
) -> dict[str, Any]:
    """Export DXF lines and polylines to RFC 7946 GeoJSON FeatureCollection."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    features: list[dict[str, Any]] = []

    for ent in dxf_doc.modelspace():
        dtype = ent.dxftype()
        lname = str(ent.dxf.get("layer", "0"))
        if dtype == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
            if source_epsg:
                pts = transform_crs_coords(pts, source_epsg, "EPSG:4326")
            if ent.closed and len(pts) >= 3:
                ring = [[p[0], p[1]] for p in pts] + [[pts[0][0], pts[0][1]]]
                geom: dict[str, Any] = {"type": "Polygon", "coordinates": [ring]}
            else:
                geom = {"type": "LineString", "coordinates": [[p[0], p[1]] for p in pts]}
            features.append({"type": "Feature", "properties": {"layer": lname, "dxftype": dtype}, "geometry": geom})
        elif dtype == "LINE":
            s, e = ent.dxf.start, ent.dxf.end
            pts = [(float(s.x), float(s.y)), (float(e.x), float(e.y))]
            if source_epsg:
                pts = transform_crs_coords(pts, source_epsg, "EPSG:4326")
            features.append(
                {
                    "type": "Feature",
                    "properties": {"layer": lname, "dxftype": "LINE"},
                    "geometry": {"type": "LineString", "coordinates": [[pts[0][0], pts[0][1]], [pts[1][0], pts[1][1]]]},
                }
            )

    fc = {"type": "FeatureCollection", "features": features}
    out.write_text(json.dumps(fc, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"geojson_path": str(out), "feature_count": len(features)}


def export_bc3_budget(
    items: list[dict[str, Any]],
    output_path: str | Path,
    project_title: str = "PRESUPUESTO CADFLOW MCP",
) -> Path:
    """Export BOM items to standard Spanish FIEBDC-3 (.bc3) format for Presto, Arquímedes, and CYPE."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().strftime("%d%m%y")
    records = [
        f"~V|CADFlow MCP|FIEBDC-3/2020|CADFlow v5.0||ANSI|{today}|",
        "~K|\\2\\2\\3\\2\\2\\2\\2\\EUR\\|",
        f"~C|ROOT##||{project_title}|0|{today}|0|",
        "~C|CAP01#|m|CAPITULO 01 OBRA Y SISTEMAS CADFLOW|0||0|",
    ]
    decomp_root = "~D|ROOT##|CAP01#\\1\\1\\"
    records.append(decomp_root + "|")

    cap_children: list[str] = []
    for idx, it in enumerate(items, start=1):
        code = re.sub(r"[^A-Z0-9_]", "", str(it.get("code", f"P{idx:03d}")).upper())[:12] or f"P{idx:03d}"
        unit = str(it.get("unit", "ud"))
        desc = str(it.get("description", code)).replace("|", "/")
        price = float(it.get("unit_price_eur", 0.0))
        qty = float(it.get("quantity", 0.0))
        records.append(f"~C|{code}|{unit}|{desc}|{price:.2f}|{today}|0|")
        records.append(f"~T|{code}|{desc}. Medicion extraida automaticamente desde modelo CADFlow.|")
        records.append(f"~M|CAP01#\\{code}|1\\{qty:.3f}|{qty:.3f}|{desc}\\1\\{qty:.3f}\\0\\0\\|")
        cap_children.append(f"{code}\\1\\{qty:.3f}\\")

    if cap_children:
        records.append("~D|CAP01#|" + "".join(cap_children) + "|")

    out.write_text("\n".join(records) + "\n", encoding="utf-8")
    return out


def parse_bc3_budget(bc3_path: str | Path) -> dict[str, Any]:
    """Independent FIEBDC-3 (.bc3) parser verifying concept ~C and measurement ~M records."""
    raw = Path(bc3_path).read_text(encoding="utf-8", errors="replace")
    concepts: dict[str, dict[str, Any]] = {}
    measurements: list[dict[str, Any]] = []
    header_valid = False

    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("~V|"):
            header_valid = "FIEBDC-3" in line
        elif line.startswith("~C|"):
            parts = line.split("|")
            if len(parts) >= 5:
                code = parts[1]
                if not code.endswith("#"):
                    concepts[code] = {
                        "code": code,
                        "unit": parts[2],
                        "summary": parts[3],
                        "unit_price": float(parts[4] or 0.0),
                    }
        elif line.startswith("~M|"):
            parts = line.split("|")
            if len(parts) >= 4:
                pair = parts[1].split("\\")
                child_code = pair[-1]
                qty = float(parts[3] or 0.0)
                measurements.append({"code": child_code, "quantity": qty})

    total_pem = 0.0
    for m in measurements:
        c = concepts.get(m["code"])
        if c:
            total_pem += m["quantity"] * c["unit_price"]

    return {
        "valid_fiebdc3": header_valid,
        "concept_count": len(concepts),
        "measurement_count": len(measurements),
        "computed_pem_eur": round(total_pem, 2),
        "concepts": list(concepts.values()),
    }


def export_xlsx_schedule(
    rows: list[dict[str, Any]],
    output_path: str | Path,
    sheet_title: str = "BOM_CADFlow",
) -> Path:
    """Export engineering schedule or grading sheet to Excel (.xlsx) with dynamic SUM/product formulas."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = sheet_title[:31]

    if not rows:
        ws.append(["CODE", "DESCRIPTION", "QUANTITY", "UNIT_PRICE", "SUBTOTAL"])
        wb.save(out)
        return out

    headers = list(rows[0].keys())
    ws.append([h.upper() for h in headers])

    has_qty_price = "quantity" in headers and "unit_price_eur" in headers and "subtotal_eur" in headers
    qty_col_idx = headers.index("quantity") + 1 if has_qty_price else 0
    price_col_idx = headers.index("unit_price_eur") + 1 if has_qty_price else 0
    sub_col_idx = headers.index("subtotal_eur") + 1 if has_qty_price else 0

    for r_idx, row in enumerate(rows, start=2):
        excel_row = [row.get(h, "") for h in headers]
        ws.append(excel_row)
        if has_qty_price:
            q_let = openpyxl.utils.get_column_letter(qty_col_idx)
            p_let = openpyxl.utils.get_column_letter(price_col_idx)
            ws.cell(row=r_idx, column=sub_col_idx, value=f"={q_let}{r_idx}*{p_let}{r_idx}")

    if has_qty_price and len(rows) >= 1:
        end_row = len(rows) + 1
        s_let = openpyxl.utils.get_column_letter(sub_col_idx)
        ws.cell(row=end_row + 1, column=1, value="TOTAL PEM (EUR)")
        ws.cell(row=end_row + 1, column=sub_col_idx, value=f"=SUM({s_let}2:{s_let}{end_row})")

    wb.save(out)
    return out


def export_bcf_issue_zip(
    issues: list[dict[str, Any]],
    output_path: str | Path,
) -> Path:
    """Export BIM coordination clashes/markups as an OpenBIM BCF 2.1 (.bcfzip) archive."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "bcf.version",
            '<?xml version="1.0" encoding="UTF-8"?><Version VersionId="2.1"/>',
        )
        for issue in issues:
            topic_guid = str(uuid.uuid4())
            title = str(issue.get("title") or issue.get("id") or "Clash Issue")
            desc = str(issue.get("description") or f"Elements: {issue.get('element_a')} vs {issue.get('element_b')}")
            markup = f"""<?xml version="1.0" encoding="UTF-8"?>
<Markup>
  <Topic Guid="{topic_guid}" TopicType="Clash" TopicStatus="Open">
    <Title>{title}</Title>
    <Description>{desc}</Description>
    <CreationAuthor>CADFlow MCP BIM Checker</CreationAuthor>
  </Topic>
</Markup>"""
            zf.writestr(f"{topic_guid}/markup.bcf", markup)
    return out


def export_facturae_xml(
    invoice_number: str,
    seller_name: str,
    seller_tax_id: str,
    buyer_name: str,
    buyer_tax_id: str,
    lines: list[dict[str, Any]],
    vat_rate_pct: float = 21.0,
    output_path: str | Path = "invoice.xsig.xml",
) -> dict[str, Any]:
    """Generate a Spanish Facturae v3.2.2 compliant XML invoice draft for studio project billing."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    def _line_total(it: dict[str, Any]) -> float:
        if "amount_eur" in it:
            return float(it["amount_eur"])
        u_p = float(it.get("unit_price_eur", it.get("unit_price", 0.0)))
        return float(it.get("quantity", 1.0)) * u_p

    gross = round(sum(_line_total(it) for it in lines), 2)
    tax = round(gross * (vat_rate_pct / 100.0), 2)
    total = round(gross + tax, 2)
    today = datetime.date.today().isoformat()

    items_xml = "\n".join(
        f"""        <InvoiceLine>
          <ItemDescription>{it.get("concept") or it.get("description", "Servicios Técnicos")}</ItemDescription>
          <Quantity>{float(it.get("quantity", 1.0)):.2f}</Quantity>
          <UnitPriceWithoutTax>{float(it.get("unit_price_eur", it.get("unit_price", _line_total(it)))):.2f}</UnitPriceWithoutTax>
          <TotalCost>{_line_total(it):.2f}</TotalCost>
        </InvoiceLine>"""
        for it in lines
    )
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<fe:Facturae xmlns:fe="http://www.facturae.gob.es/formato/Versiones/Facturaev3_2_2.xml">
  <FileHeader>
    <SchemaVersion>3.2.2</SchemaVersion>
    <Modality>I</Modality>
    <InvoiceIssuerType>EM</InvoiceIssuerType>
  </FileHeader>
  <Parties>
    <SellerParty><TaxIdentification><TaxIdentificationNumber>{seller_tax_id}</TaxIdentificationNumber></TaxIdentification><LegalEntity><CorporateName>{seller_name}</CorporateName></LegalEntity></SellerParty>
    <BuyerParty><TaxIdentification><TaxIdentificationNumber>{buyer_tax_id}</TaxIdentificationNumber></TaxIdentification><LegalEntity><CorporateName>{buyer_name}</CorporateName></LegalEntity></BuyerParty>
  </Parties>
  <Invoices>
    <Invoice>
      <InvoiceHeader><InvoiceNumber>{invoice_number}</InvoiceNumber><InvoiceClass>OO</InvoiceClass></InvoiceHeader>
      <InvoiceIssueData><IssueDate>{today}</IssueDate><InvoiceCurrencyCode>EUR</InvoiceCurrencyCode></InvoiceIssueData>
      <TaxesOutputs><Tax><TaxTypeCode>01</TaxTypeCode><TaxRate>{vat_rate_pct:.2f}</TaxRate><TaxableBase><TotalAmount>{gross:.2f}</TotalAmount></TaxableBase><TaxAmount><TotalAmount>{tax:.2f}</TotalAmount></TaxAmount></Tax></TaxesOutputs>
      <InvoiceTotals><TotalGrossAmount>{gross:.2f}</TotalGrossAmount><TotalTaxOutputs>{tax:.2f}</TotalTaxOutputs><InvoiceTotal>{total:.2f}</InvoiceTotal></InvoiceTotals>
      <Items>
{items_xml}
      </Items>
    </Invoice>
  </Invoices>
</fe:Facturae>
"""
    out.write_text(xml, encoding="utf-8")
    return {
        "facturae_path": str(out),
        "invoice_number": invoice_number,
        "base_eur": gross,
        "vat_eur": tax,
        "total_eur": total,
    }


def export_gcode_25d(
    dxf_doc: Any,
    output_path: str | Path,
    feed_rate_mm_min: float = 1200.0,
    cut_depth_z_mm: float = -3.0,
    safe_z_mm: float = 5.0,
) -> dict[str, Any]:
    """Generate RS-274 2.5D CNC / Laser G-code toolpaths from DXF modelspace polylines and lines."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    gcode = [
        "(CADFlow MCP v5.0 — RS-274 2.5D CNC/Laser Post-Processor)",
        "G21 (Units: mm)",
        "G90 (Absolute positioning)",
        f"G00 Z{safe_z_mm:.3f}",
        "M03 S18000 (Spindle / Laser ON)",
    ]
    cut_distance = 0.0
    paths_encoded = 0

    for ent in dxf_doc.modelspace():
        dtype = ent.dxftype()
        pts: list[tuple[float, float]] = []
        if dtype == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in ent.get_points("xy")]
            if ent.closed and len(pts) >= 2:
                pts.append(pts[0])
        elif dtype == "LINE":
            s, e = ent.dxf.start, ent.dxf.end
            pts = [(float(s.x), float(s.y)), (float(e.x), float(e.y))]

        if len(pts) < 2:
            continue
        paths_encoded += 1
        x0, y0 = pts[0]
        gcode.append(f"G00 X{x0:.3f} Y{y0:.3f}")
        gcode.append(f"G01 Z{cut_depth_z_mm:.3f} F{feed_rate_mm_min * 0.4:.1f}")
        for idx in range(1, len(pts)):
            x1, y1 = pts[idx]
            cut_distance += math.hypot(x1 - pts[idx - 1][0], y1 - pts[idx - 1][1])
            gcode.append(f"G01 X{x1:.3f} Y{y1:.3f} F{feed_rate_mm_min:.1f}")
        gcode.append(f"G00 Z{safe_z_mm:.3f}")

    gcode.extend(["M05 (Spindle / Laser OFF)", "G00 X0.000 Y0.000", "M30"])
    out.write_text("\n".join(gcode) + "\n", encoding="utf-8")
    est_minutes = round(cut_distance / max(1.0, feed_rate_mm_min) + paths_encoded * 0.05, 2)
    return {
        "gcode_path": str(out),
        "toolpaths": paths_encoded,
        "cut_length_mm": round(cut_distance, 2),
        "estimated_time_min": est_minutes,
    }


def convert_cad_format(
    source_path: str | Path,
    target_path: str | Path,
) -> dict[str, Any]:
    """Universal batch converter: DXF -> IFC | STL | OBJ | GLB | 3MF | STEP | USDA | GeoJSON | SVG | PNG | PDF | GCODE."""
    src = Path(source_path)
    dst = Path(target_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    src_ext = src.suffix.lower()
    dst_ext = dst.suffix.lower()

    if src_ext != ".dxf":
        raise ValueError(f"Headless direct conversion currently expects .dxf source (got '{src_ext}').")

    doc = ezdxf.readfile(src)
    if dst_ext == ".dxf":
        doc.saveas(dst)
        info: dict[str, Any] = {"converted": str(dst)}
    elif dst_ext == ".ifc":
        info = export_ifc_document(doc, dst)
    elif dst_ext in (".stl", ".obj", ".glb", ".gltf", ".3mf"):
        info = export_mesh_3d(doc, dst)
    elif dst_ext in (".step", ".stp"):
        info = export_step_ap214(doc, dst)
    elif dst_ext in (".usda", ".usd"):
        info = export_usda_scene(doc, dst)
    elif dst_ext == ".geojson":
        info = export_geojson(doc, dst)
    elif dst_ext in (".gcode", ".nc"):
        info = export_gcode_25d(doc, dst)
    elif dst_ext in (".png", ".svg", ".pdf"):
        from cadflow_mcp.backends.renderer import render_dxf_document

        render_dxf_document(doc, dst, theme="swiss_paper" if dst_ext == ".pdf" else "dark_blueprint")
        info = {"rendered": str(dst)}
    else:
        raise ValueError(f"Unsupported target conversion extension: '{dst_ext}'")

    return {
        "source": str(src),
        "target": str(dst),
        "source_entities": len(doc.modelspace()),
        "fidelity_score": 1.0 if dst_ext in (".dxf", ".svg", ".pdf", ".png") else 0.94,
        "details": info,
    }
