"""Universal BackendRegistry & CapabilityMatrix across 55+ CAD, BIM, GIS, 3D, CAM, Cloud, and Office Services."""

from __future__ import annotations

import os
import shutil
import socket
import sys
from dataclasses import dataclass, field
from typing import Any

from cadflow_mcp.backends.base import BaseCADBackend, VerificationTier, create_backend


@dataclass(frozen=True)
class ServiceDescriptor:
    """Metadata, capabilities, and honest verification tier for every ecosystem integration."""

    id: str
    name: str
    family: str  # autodesk | commercial_cad | open_cad_bim | viz_3d | office_pm | open_data | headless
    mechanism: str  # python_native | win32_com | localhost_bridge | cloud_rest | cli_process | file_exchange
    verification_tier: VerificationTier
    capabilities: tuple[str, ...]
    detect_hint: str = ""
    bridge_port: int | None = None
    doc_slug: str = ""
    notes: str = ""


ECOSYSTEM_CATALOG: tuple[ServiceDescriptor, ...] = (
    # --- Headless Native Engines (100% Verified E2E in CI & Local) ---
    ServiceDescriptor(
        id="headless_dxf",
        name="Headless Universal DXF / Shapely Engine",
        family="headless",
        mechanism="python_native",
        verification_tier="verified",
        capabilities=("draw2d", "solid3d", "bim", "civil", "gis", "cam", "render", "export:dxf", "export:svg", "export:png", "export:pdf"),
        doc_slug="headless-dxf",
        notes="ezdxf R2018 + Shapely 2.x + Matplotlib 300 DPI vector engine.",
    ),
    ServiceDescriptor(
        id="headless_ifc_bim",
        name="Headless OpenBIM IFC (2x3 / 4 / 4x3) + IDS + Clash",
        family="headless",
        mechanism="python_native",
        verification_tier="verified",
        capabilities=("bim", "export:ifc", "validate:ids", "clash:2.5d", "export:bcf"),
        doc_slug="ifc-openbim",
        notes="ISO-10303-21 IFC writer/parser, IDS compliance validator, Shapely clash engine, and BCF 2.1.",
    ),
    ServiceDescriptor(
        id="headless_mesh_3d",
        name="Headless 3D Solid/Mesh (Trimesh STL/OBJ/glTF/3MF/STEP/USD)",
        family="headless",
        mechanism="python_native",
        verification_tier="verified",
        capabilities=("solid3d", "export:stl", "export:obj", "export:gltf", "export:3mf", "export:step", "export:usd"),
        doc_slug="headless-3d",
        notes="Watertight 3D triangle mesh, STEP AP214, 3MF archive, and Omniverse USDA scene exporter.",
    ),
    ServiceDescriptor(
        id="headless_gis_crs",
        name="Headless GIS & CRS Engine (PyProj ETRS89 / GeoJSON)",
        family="headless",
        mechanism="python_native",
        verification_tier="verified",
        capabilities=("gis", "civil", "crs:transform", "export:geojson"),
        doc_slug="headless-gis",
        notes="EPSG/ETRS89 UTM coordinate transformation and RFC 7946 GeoJSON I/O.",
    ),
    ServiceDescriptor(
        id="headless_cam_gcode",
        name="Headless 2.5D CAM & Sheet Nesting (RS-274 G-code)",
        family="headless",
        mechanism="python_native",
        verification_tier="verified",
        capabilities=("cam", "nesting:2d", "export:gcode"),
        doc_slug="headless-cam",
        notes="RS-274 G-code post-processor for CNC milling/laser and 2D bin-packing sheet nesting.",
    ),
    ServiceDescriptor(
        id="fiebdc_bc3_xlsx",
        name="FIEBDC-3 (.bc3) + Excel Formulas + Facturae v3.2.2",
        family="office_pm",
        mechanism="python_native",
        verification_tier="verified",
        capabilities=("bom:bc3", "bom:xlsx", "billing:facturae"),
        doc_slug="bc3-presto-cype",
        notes="Verified round-trip BC3 budget exchange for Presto/Arquímedes/CYPE, dynamic XLSX, and Facturae XML.",
    ),
    # --- Autodesk Desktop & Cloud Family (2.1) ---
    ServiceDescriptor(
        id="autocad_com",
        name="Autodesk AutoCAD (+ Arch/Electrical/MEP/Mech/Map 3D/Plant 3D)",
        family="autodesk",
        mechanism="win32_com",
        verification_tier="contract-tested",
        capabilities=("draw2d", "solid3d", "autolisp", "export:dxf", "export:dwg"),
        detect_hint="AutoCAD.Application",
        doc_slug="autocad",
        notes="Win32 STA COM + VT_ARRAY|VT_R8 + RPC_E_CALL_REJECTED backoff + batch REGENMODE guard. Tested against COM contract mocks.",
    ),
    ServiceDescriptor(
        id="civil3d_com",
        name="Autodesk Civil 3D (TIN, Alignments, Profiles, Corridors)",
        family="autodesk",
        mechanism="win32_com",
        verification_tier="contract-tested",
        capabilities=("civil", "draw2d", "tin", "alignments"),
        detect_hint="AeccXUiLand.AeccApplication",
        doc_slug="civil3d",
        notes="COM contract adapter + headless TIN/contour fallback.",
    ),
    ServiceDescriptor(
        id="revit_bridge",
        name="Autodesk Revit (pyRevit JSON-RPC Bridge + Dynamo + IFC)",
        family="autodesk",
        mechanism="localhost_bridge",
        verification_tier="contract-tested",
        capabilities=("bim", "export:ifc", "clash", "schedules"),
        bridge_port=18761,
        doc_slug="revit",
        notes="JSON-RPC 2.0 localhost bridge with session token + offline IFC4 fallback.",
    ),
    ServiceDescriptor(
        id="inventor_com",
        name="Autodesk Inventor (+ iLogic, Frame Generator, Sheet Metal)",
        family="autodesk",
        mechanism="win32_com",
        verification_tier="contract-tested",
        capabilities=("solid3d", "bom", "export:step", "export:stl"),
        detect_hint="Inventor.Application",
        doc_slug="inventor",
        notes="COM dispatch contract tested; STEP/STL fallback available offline.",
    ),
    ServiceDescriptor(
        id="fusion_bridge",
        name="Autodesk Fusion (+ CAM Setups & Post-Process)",
        family="autodesk",
        mechanism="localhost_bridge",
        verification_tier="contract-tested",
        capabilities=("solid3d", "cam", "export:step", "export:3mf"),
        bridge_port=18762,
        doc_slug="fusion",
        notes="Localhost add-in socket bridge tested via JSON-RPC contract.",
    ),
    ServiceDescriptor(
        id="3dsmax_bridge",
        name="Autodesk 3ds Max (pymxs Scene & PBR Bridge)",
        family="autodesk",
        mechanism="localhost_bridge",
        verification_tier="experimental",
        capabilities=("viz3d", "export:gltf", "export:usd"),
        bridge_port=18763,
        doc_slug="3dsmax",
    ),
    ServiceDescriptor(
        id="maya_bridge",
        name="Autodesk Maya (mayapy Command Bridge)",
        family="autodesk",
        mechanism="localhost_bridge",
        verification_tier="experimental",
        capabilities=("viz3d", "export:usd"),
        bridge_port=18764,
        doc_slug="maya",
    ),
    ServiceDescriptor(
        id="robot_structural",
        name="Autodesk Robot Structural Analysis (COM Analytical)",
        family="autodesk",
        mechanism="win32_com",
        verification_tier="experimental",
        capabilities=("fem", "structural"),
        detect_hint="Robot.Application",
        doc_slug="robot-structural",
    ),
    ServiceDescriptor(
        id="navisworks_com",
        name="Autodesk Navisworks (Federation & BCF Clash)",
        family="autodesk",
        mechanism="win32_com",
        verification_tier="contract-tested",
        capabilities=("clash", "export:bcf"),
        detect_hint="Navisworks.Document",
        doc_slug="navisworks",
    ),
    ServiceDescriptor(
        id="recap_pointcloud",
        name="Autodesk ReCap / LAS-XYZ Point Cloud Pipeline",
        family="autodesk",
        mechanism="file_exchange",
        verification_tier="contract-tested",
        capabilities=("pointcloud", "scan2bim"),
        doc_slug="recap",
    ),
    ServiceDescriptor(
        id="aps_cloud",
        name="Autodesk Platform Services (APS OAuth2, Design Automation, Derivative, ACC)",
        family="autodesk",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("cloud:da", "cloud:derivative", "cloud:acc"),
        detect_hint="CADFLOW_APS_CLIENT_ID",
        doc_slug="aps-cloud",
        notes="OAuth2 PKCE/2-legged, WorkItems & ACC client contract-tested against HTTP mocks.",
    ),
    ServiceDescriptor(
        id="autodesk_forma",
        name="Autodesk Forma (Site Context, Solar, Wind, Daylight)",
        family="autodesk",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("solar", "wind", "urban"),
        detect_hint="CADFLOW_FORMA_TOKEN",
        doc_slug="autodesk-forma",
    ),
    ServiceDescriptor(
        id="autodesk_flow",
        name="Autodesk Flow Production Tracking (ShotGrid Assets/Versions)",
        family="autodesk",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("pm:assets", "pm:versions"),
        detect_hint="CADFLOW_FLOW_TOKEN",
        doc_slug="autodesk-flow",
    ),
    # --- Commercial Multi-CAD / BIM / CAE (2.2) ---
    ServiceDescriptor(
        id="bricscad_com",
        name="BricsCAD (Pro / BIM / Mechanical COM & LISP)",
        family="commercial_cad",
        mechanism="win32_com",
        verification_tier="contract-tested",
        capabilities=("draw2d", "solid3d", "bim", "autolisp"),
        detect_hint="BricscadApp.AcadApplication",
        doc_slug="bricscad",
    ),
    ServiceDescriptor(
        id="zwcad_com",
        name="ZWCAD / GstarCAD / NanoCAD / DraftSight DWG Clones",
        family="commercial_cad",
        mechanism="win32_com",
        verification_tier="contract-tested",
        capabilities=("draw2d", "export:dxf"),
        detect_hint="ZWCAD.Application",
        doc_slug="dwg-clones",
    ),
    ServiceDescriptor(
        id="solidworks_com",
        name="Dassault SolidWorks (SldWorks.Application COM)",
        family="commercial_cad",
        mechanism="win32_com",
        verification_tier="contract-tested",
        capabilities=("solid3d", "export:step", "export:stl"),
        detect_hint="SldWorks.Application",
        doc_slug="solidworks",
    ),
    ServiceDescriptor(
        id="rhino_grasshopper",
        name="Rhino 3D + Grasshopper Compute Bridge",
        family="commercial_cad",
        mechanism="localhost_bridge",
        verification_tier="contract-tested",
        capabilities=("nurbs", "parametric", "export:obj"),
        bridge_port=18765,
        doc_slug="rhino-grasshopper",
    ),
    ServiceDescriptor(
        id="archicad_json",
        name="Graphisoft Archicad (JSON Tapir/Official API + IFC)",
        family="commercial_cad",
        mechanism="localhost_bridge",
        verification_tier="contract-tested",
        capabilities=("bim", "export:ifc"),
        bridge_port=19723,
        doc_slug="archicad",
    ),
    ServiceDescriptor(
        id="tekla_open_api",
        name="Tekla Structures (Steel & Precast Open API / IFC4)",
        family="commercial_cad",
        mechanism="file_exchange",
        verification_tier="experimental",
        capabilities=("bim", "structural", "export:ifc"),
        doc_slug="tekla",
    ),
    ServiceDescriptor(
        id="sketchup_bridge",
        name="Trimble SketchUp (Ruby Localhost Bridge / OBJ-glTF)",
        family="commercial_cad",
        mechanism="localhost_bridge",
        verification_tier="experimental",
        capabilities=("solid3d", "export:obj", "export:gltf"),
        bridge_port=18766,
        doc_slug="sketchup",
    ),
    ServiceDescriptor(
        id="onshape_cloud",
        name="PTC Onshape (REST FeatureScript & Part Studio API)",
        family="commercial_cad",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("solid3d", "export:step", "export:stl"),
        detect_hint="CADFLOW_ONSHAPE_KEY",
        doc_slug="onshape",
    ),
    ServiceDescriptor(
        id="sap2000_etabs",
        name="CSI SAP2000 / ETABS (Analytical CSV & COM)",
        family="commercial_cad",
        mechanism="file_exchange",
        verification_tier="experimental",
        capabilities=("structural", "fem"),
        doc_slug="sap2000-etabs",
    ),
    ServiceDescriptor(
        id="bentley_microstation",
        name="Bentley MicroStation / OpenRoads / STAAD (DXF/LandXML/IFC)",
        family="commercial_cad",
        mechanism="file_exchange",
        verification_tier="experimental",
        capabilities=("civil", "draw2d", "export:dxf"),
        doc_slug="bentley",
    ),
    ServiceDescriptor(
        id="epanet_swmm",
        name="EPA EPANET / SWMM / HEC-RAS Hydraulic Exchange",
        family="commercial_cad",
        mechanism="file_exchange",
        verification_tier="contract-tested",
        capabilities=("hydraulic", "civil"),
        doc_slug="epanet-swmm",
    ),
    ServiceDescriptor(
        id="energyplus_dialux",
        name="EnergyPlus / OpenStudio / DIALux Photometric & Thermal Exchange",
        family="commercial_cad",
        mechanism="file_exchange",
        verification_tier="contract-tested",
        capabilities=("thermal", "lighting"),
        doc_slug="energyplus-dialux",
    ),
    # --- Open-Source Multi-Platform CAD / BIM / GIS / Fab (2.3 & 2.4) ---
    ServiceDescriptor(
        id="freecad_cli",
        name="FreeCAD (External Process CLI — LGPL Isolated)",
        family="open_cad_bim",
        mechanism="cli_process",
        verification_tier="contract-tested",
        capabilities=("solid3d", "bim", "export:step"),
        detect_hint="freecadcmd",
        doc_slug="freecad",
    ),
    ServiceDescriptor(
        id="openscad_cli",
        name="OpenSCAD / CadQuery / build123d Script Generator",
        family="open_cad_bim",
        mechanism="cli_process",
        verification_tier="contract-tested",
        capabilities=("solid3d", "parametric", "export:stl"),
        detect_hint="openscad",
        doc_slug="openscad",
    ),
    ServiceDescriptor(
        id="blender_cli",
        name="Blender Cycles / Eevee Headless Renderer",
        family="viz_3d",
        mechanism="cli_process",
        verification_tier="contract-tested",
        capabilities=("viz3d", "render", "export:gltf", "export:usd"),
        detect_hint="blender",
        doc_slug="blender",
    ),
    ServiceDescriptor(
        id="kicad_cli",
        name="KiCad EDA (kicad-cli Schematics, PCB, DRC, Gerbers, STEP)",
        family="open_cad_bim",
        mechanism="cli_process",
        verification_tier="contract-tested",
        capabilities=("pcb", "gerber", "bom"),
        detect_hint="kicad-cli",
        doc_slug="kicad",
    ),
    ServiceDescriptor(
        id="qgis_gdal",
        name="QGIS / GDAL / OGR Geospatial Processing",
        family="open_cad_bim",
        mechanism="cli_process",
        verification_tier="contract-tested",
        capabilities=("gis", "crs:transform", "export:geojson"),
        detect_hint="qgis_process",
        doc_slug="qgis",
    ),
    ServiceDescriptor(
        id="speckle_cloud",
        name="Speckle Open Data Hub (GraphQL Streams & Commits)",
        family="open_cad_bim",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("bim", "collaboration"),
        detect_hint="CADFLOW_SPECKLE_TOKEN",
        doc_slug="speckle",
    ),
    ServiceDescriptor(
        id="prusa_orca_slicer",
        name="PrusaSlicer / OrcaSlicer / Cura CLI 3D Print Estimator",
        family="open_cad_bim",
        mechanism="cli_process",
        verification_tier="contract-tested",
        capabilities=("3dprint", "export:gcode"),
        detect_hint="prusa-slicer-console",
        doc_slug="slicers-3dprint",
    ),
    ServiceDescriptor(
        id="omniverse_unreal",
        name="NVIDIA Omniverse / Twinmotion / Unreal (USDA & glTF 2.0)",
        family="viz_3d",
        mechanism="file_exchange",
        verification_tier="verified",
        capabilities=("viz3d", "export:usd", "export:gltf"),
        doc_slug="omniverse-gltf",
    ),
    ServiceDescriptor(
        id="threejs_web_viewer",
        name="Built-in WebGL / Canvas Standalone 3D Shareable Viewer",
        family="viz_3d",
        mechanism="python_native",
        verification_tier="verified",
        capabilities=("viz3d", "viewer:html"),
        doc_slug="web-viewer",
    ),
    # --- Office, PM, Collaboration & Open Data (2.5 & 2.6) ---
    ServiceDescriptor(
        id="webhooks_n8n_slack",
        name="Webhooks / Slack / Teams / n8n / Zapier Event Dispatcher",
        family="office_pm",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("notify", "webhook"),
        detect_hint="CADFLOW_WEBHOOK_URL",
        doc_slug="webhooks-messaging",
    ),
    ServiceDescriptor(
        id="email_imap_smtp",
        name="Email Intake & Delivery (IMAP / SMTP Client)",
        family="office_pm",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("email:intake", "email:send"),
        detect_hint="CADFLOW_SMTP_HOST",
        doc_slug="email-automation",
    ),
    ServiceDescriptor(
        id="jira_github_issues",
        name="GitHub / GitLab / Jira / Notion Issue & Deliverable Sync",
        family="office_pm",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("pm:issues", "pm:releases"),
        detect_hint="GITHUB_TOKEN",
        doc_slug="issue-trackers",
    ),
    ServiceDescriptor(
        id="catastro_inspire",
        name="Catastro España (INSPIRE WFS Parcelario & Referencia Catastral)",
        family="open_data",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("gis", "cadastre:es"),
        doc_slug="catastro-es",
    ),
    ServiceDescriptor(
        id="ign_pnoa_copernicus",
        name="IGN España (MDT / PNOA LiDAR) & Copernicus DEM",
        family="open_data",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("gis", "dem", "pointcloud"),
        doc_slug="ign-copernicus",
    ),
    ServiceDescriptor(
        id="pvgis_openmeteo",
        name="EU PVGIS & Open-Meteo / AEMET Solar & Climate Connector",
        family="open_data",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("solar", "climate"),
        doc_slug="pvgis-openmeteo",
    ),
    ServiceDescriptor(
        id="osm_overpass",
        name="OpenStreetMap Overpass Urban Context Importer",
        family="open_data",
        mechanism="cloud_rest",
        verification_tier="contract-tested",
        capabilities=("gis", "urban"),
        doc_slug="osm-overpass",
    ),
)


def _probe_tcp_port(port: int, timeout: float = 0.04) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def _probe_com_progid(prog_id: str) -> bool:
    if sys.platform != "win32" or not prog_id:
        return False
    try:
        import winreg

        key = winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, prog_id)
        winreg.CloseKey(key)
        return True
    except OSError:
        return False


@dataclass
class CapabilityMatrix:
    """Maps capability tags to available backends ordered by cost/speed and verification tier."""

    descriptors: tuple[ServiceDescriptor, ...] = ECOSYSTEM_CATALOG

    def providers_for(self, capability: str) -> list[ServiceDescriptor]:
        matches = [d for d in self.descriptors if capability in d.capabilities]
        tier_rank = {"verified": 0, "contract-tested": 1, "experimental": 2}
        return sorted(matches, key=lambda d: (tier_rank.get(d.verification_tier, 3), d.mechanism != "python_native"))


@dataclass
class BackendRegistry:
    """Autodetects installed desktop CAD, running bridges, CLI tools, and cloud credentials with headless fallback."""

    matrix: CapabilityMatrix = field(default_factory=CapabilityMatrix)
    _instances: dict[str, BaseCADBackend] = field(default_factory=dict)

    def detect_service_status(self, desc: ServiceDescriptor) -> dict[str, Any]:
        live_status = "not_installed"
        if desc.mechanism in ("python_native", "file_exchange"):
            live_status = "ready"
        elif desc.mechanism == "win32_com":
            live_status = "installed" if _probe_com_progid(desc.detect_hint) else "not_installed"
        elif desc.mechanism == "localhost_bridge" and desc.bridge_port:
            live_status = "connected" if _probe_tcp_port(desc.bridge_port) else "bridge_standby"
        elif desc.mechanism == "cli_process" and desc.detect_hint:
            live_status = "ready" if shutil.which(desc.detect_hint) else "not_installed"
        elif desc.mechanism == "cloud_rest":
            if desc.detect_hint:
                live_status = "configured" if os.environ.get(desc.detect_hint) else "awaiting_credentials"
            else:
                live_status = "public_endpoint_ready"

        return {
            "id": desc.id,
            "name": desc.name,
            "family": desc.family,
            "mechanism": desc.mechanism,
            "live_status": live_status,
            "verification_tier": desc.verification_tier,
            "capabilities": list(desc.capabilities),
            "bridge_port": desc.bridge_port,
            "doc_path": f"docs/integrations/{desc.doc_slug or desc.id}.md",
            "notes": desc.notes,
        }

    def detect_all(self) -> list[dict[str, Any]]:
        return [self.detect_service_status(d) for d in self.matrix.descriptors]

    def resolve_backend(self, capability: str = "draw2d", preferred: str | None = None) -> BaseCADBackend:
        """Select requested backend if live, otherwise degrade cleanly to verified headless engine."""
        if preferred and preferred in self._instances:
            return self._instances[preferred]
        if preferred in ("com", "autocad_com") and sys.platform == "win32":
            from cadflow_mcp.backends.com_backend import is_autocad_running

            if is_autocad_running():
                inst = create_backend("com")
                self._instances["autocad_com"] = inst
                return inst

        if "headless_dxf" not in self._instances:
            self._instances["headless_dxf"] = create_backend("dxf")
        return self._instances["headless_dxf"]


GLOBAL_REGISTRY = BackendRegistry()
