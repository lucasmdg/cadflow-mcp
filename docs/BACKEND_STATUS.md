# Estado de Verificación de Backends y Servicios (`BACKEND_STATUS.md`)

> **Principio rector de honestidad técnica:** Ningún conector comercial o en la nube se etiqueta como `verified` si solo ha sido probado contra mocks o contratos. Esta tabla se genera directamente desde `ECOSYSTEM_CATALOG` (`47` servicios registrados).

## Resumen por Nivel de Verificación

| Nivel | Servicios | Significado |
| :--- | :---: | :--- |
| **`verified`** | **8** | Probado de extremo a extremo con binarios/motores reales y validado en CI (`ezdxf`, IFC4/IDS, STEP, STL/GLB/3MF, GeoJSON/PyProj, BC3, XLSX, BCF, Facturae, G-code, Studio UI). |
| **`contract-tested`** | **32** | Probado contra contrato oficial (COM ProgID/mock, servidor loopback JSON-RPC 2.0 con token, OAuth2/REST `httpx.MockTransport`). |
| **`experimental`** | **7** | Conector estructurado con autodetección y degradación elegante al motor headless; sin verificación contra binario propietario. |

## Matriz Completa (47 Servicios)

| Servicio / Software | Familia | Mecanismo | Nivel | Capacidades Clave | Guía |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Headless Universal DXF / Shapely Engine** | `headless` | `python_native` | **`verified`** | `draw2d`, `solid3d`, `bim`, `civil` | [`integrations/headless-dxf.md`](integrations/headless-dxf.md) |
| **Headless OpenBIM IFC (2x3 / 4 / 4x3) + IDS + Clash** | `headless` | `python_native` | **`verified`** | `bim`, `export:ifc`, `validate:ids`, `clash:2.5d` | [`integrations/ifc-openbim.md`](integrations/ifc-openbim.md) |
| **Headless 3D Solid/Mesh (Trimesh STL/OBJ/glTF/3MF/STEP/USD)** | `headless` | `python_native` | **`verified`** | `solid3d`, `export:stl`, `export:obj`, `export:gltf` | [`integrations/headless-3d.md`](integrations/headless-3d.md) |
| **Headless GIS & CRS Engine (PyProj ETRS89 / GeoJSON)** | `headless` | `python_native` | **`verified`** | `gis`, `civil`, `crs:transform`, `export:geojson` | [`integrations/headless-gis.md`](integrations/headless-gis.md) |
| **Headless 2.5D CAM & Sheet Nesting (RS-274 G-code)** | `headless` | `python_native` | **`verified`** | `cam`, `nesting:2d`, `export:gcode` | [`integrations/headless-cam.md`](integrations/headless-cam.md) |
| **FIEBDC-3 (.bc3) + Excel Formulas + Facturae v3.2.2** | `office_pm` | `python_native` | **`verified`** | `bom:bc3`, `bom:xlsx`, `billing:facturae` | [`integrations/bc3-presto-cype.md`](integrations/bc3-presto-cype.md) |
| **Autodesk AutoCAD (+ Arch/Electrical/MEP/Mech/Map 3D/Plant 3D)** | `autodesk` | `win32_com` | **`contract-tested`** | `draw2d`, `solid3d`, `autolisp`, `export:dxf` | [`integrations/autocad.md`](integrations/autocad.md) |
| **Autodesk Civil 3D (TIN, Alignments, Profiles, Corridors)** | `autodesk` | `win32_com` | **`contract-tested`** | `civil`, `draw2d`, `tin`, `alignments` | [`integrations/civil3d.md`](integrations/civil3d.md) |
| **Autodesk Revit (pyRevit JSON-RPC Bridge + Dynamo + IFC)** | `autodesk` | `localhost_bridge` | **`contract-tested`** | `bim`, `export:ifc`, `clash`, `schedules` | [`integrations/revit.md`](integrations/revit.md) |
| **Autodesk Inventor (+ iLogic, Frame Generator, Sheet Metal)** | `autodesk` | `win32_com` | **`contract-tested`** | `solid3d`, `bom`, `export:step`, `export:stl` | [`integrations/inventor.md`](integrations/inventor.md) |
| **Autodesk Fusion (+ CAM Setups & Post-Process)** | `autodesk` | `localhost_bridge` | **`contract-tested`** | `solid3d`, `cam`, `export:step`, `export:3mf` | [`integrations/fusion.md`](integrations/fusion.md) |
| **Autodesk 3ds Max (pymxs Scene & PBR Bridge)** | `autodesk` | `localhost_bridge` | **`experimental`** | `viz3d`, `export:gltf`, `export:usd` | [`integrations/3dsmax.md`](integrations/3dsmax.md) |
| **Autodesk Maya (mayapy Command Bridge)** | `autodesk` | `localhost_bridge` | **`experimental`** | `viz3d`, `export:usd` | [`integrations/maya.md`](integrations/maya.md) |
| **Autodesk Robot Structural Analysis (COM Analytical)** | `autodesk` | `win32_com` | **`experimental`** | `fem`, `structural` | [`integrations/robot-structural.md`](integrations/robot-structural.md) |
| **Autodesk Navisworks (Federation & BCF Clash)** | `autodesk` | `win32_com` | **`contract-tested`** | `clash`, `export:bcf` | [`integrations/navisworks.md`](integrations/navisworks.md) |
| **Autodesk ReCap / LAS-XYZ Point Cloud Pipeline** | `autodesk` | `file_exchange` | **`contract-tested`** | `pointcloud`, `scan2bim` | [`integrations/recap.md`](integrations/recap.md) |
| **Autodesk Platform Services (APS OAuth2, Design Automation, Derivative, ACC)** | `autodesk` | `cloud_rest` | **`contract-tested`** | `cloud:da`, `cloud:derivative`, `cloud:acc` | [`integrations/aps-cloud.md`](integrations/aps-cloud.md) |
| **Autodesk Forma (Site Context, Solar, Wind, Daylight)** | `autodesk` | `cloud_rest` | **`contract-tested`** | `solar`, `wind`, `urban` | [`integrations/autodesk-forma.md`](integrations/autodesk-forma.md) |
| **Autodesk Flow Production Tracking (ShotGrid Assets/Versions)** | `autodesk` | `cloud_rest` | **`contract-tested`** | `pm:assets`, `pm:versions` | [`integrations/autodesk-flow.md`](integrations/autodesk-flow.md) |
| **BricsCAD (Pro / BIM / Mechanical COM & LISP)** | `commercial_cad` | `win32_com` | **`contract-tested`** | `draw2d`, `solid3d`, `bim`, `autolisp` | [`integrations/bricscad.md`](integrations/bricscad.md) |
| **ZWCAD / GstarCAD / NanoCAD / DraftSight DWG Clones** | `commercial_cad` | `win32_com` | **`contract-tested`** | `draw2d`, `export:dxf` | [`integrations/dwg-clones.md`](integrations/dwg-clones.md) |
| **Dassault SolidWorks (SldWorks.Application COM)** | `commercial_cad` | `win32_com` | **`contract-tested`** | `solid3d`, `export:step`, `export:stl` | [`integrations/solidworks.md`](integrations/solidworks.md) |
| **Rhino 3D + Grasshopper Compute Bridge** | `commercial_cad` | `localhost_bridge` | **`contract-tested`** | `nurbs`, `parametric`, `export:obj` | [`integrations/rhino-grasshopper.md`](integrations/rhino-grasshopper.md) |
| **Graphisoft Archicad (JSON Tapir/Official API + IFC)** | `commercial_cad` | `localhost_bridge` | **`contract-tested`** | `bim`, `export:ifc` | [`integrations/archicad.md`](integrations/archicad.md) |
| **Tekla Structures (Steel & Precast Open API / IFC4)** | `commercial_cad` | `file_exchange` | **`experimental`** | `bim`, `structural`, `export:ifc` | [`integrations/tekla.md`](integrations/tekla.md) |
| **Trimble SketchUp (Ruby Localhost Bridge / OBJ-glTF)** | `commercial_cad` | `localhost_bridge` | **`experimental`** | `solid3d`, `export:obj`, `export:gltf` | [`integrations/sketchup.md`](integrations/sketchup.md) |
| **PTC Onshape (REST FeatureScript & Part Studio API)** | `commercial_cad` | `cloud_rest` | **`contract-tested`** | `solid3d`, `export:step`, `export:stl` | [`integrations/onshape.md`](integrations/onshape.md) |
| **CSI SAP2000 / ETABS (Analytical CSV & COM)** | `commercial_cad` | `file_exchange` | **`experimental`** | `structural`, `fem` | [`integrations/sap2000-etabs.md`](integrations/sap2000-etabs.md) |
| **Bentley MicroStation / OpenRoads / STAAD (DXF/LandXML/IFC)** | `commercial_cad` | `file_exchange` | **`experimental`** | `civil`, `draw2d`, `export:dxf` | [`integrations/bentley.md`](integrations/bentley.md) |
| **EPA EPANET / SWMM / HEC-RAS Hydraulic Exchange** | `commercial_cad` | `file_exchange` | **`contract-tested`** | `hydraulic`, `civil` | [`integrations/epanet-swmm.md`](integrations/epanet-swmm.md) |
| **EnergyPlus / OpenStudio / DIALux Photometric & Thermal Exchange** | `commercial_cad` | `file_exchange` | **`contract-tested`** | `thermal`, `lighting` | [`integrations/energyplus-dialux.md`](integrations/energyplus-dialux.md) |
| **FreeCAD (External Process CLI — LGPL Isolated)** | `open_cad_bim` | `cli_process` | **`contract-tested`** | `solid3d`, `bim`, `export:step` | [`integrations/freecad.md`](integrations/freecad.md) |
| **OpenSCAD / CadQuery / build123d Script Generator** | `open_cad_bim` | `cli_process` | **`contract-tested`** | `solid3d`, `parametric`, `export:stl` | [`integrations/openscad.md`](integrations/openscad.md) |
| **Blender Cycles / Eevee Headless Renderer** | `viz_3d` | `cli_process` | **`contract-tested`** | `viz3d`, `render`, `export:gltf`, `export:usd` | [`integrations/blender.md`](integrations/blender.md) |
| **KiCad EDA (kicad-cli Schematics, PCB, DRC, Gerbers, STEP)** | `open_cad_bim` | `cli_process` | **`contract-tested`** | `pcb`, `gerber`, `bom` | [`integrations/kicad.md`](integrations/kicad.md) |
| **QGIS / GDAL / OGR Geospatial Processing** | `open_cad_bim` | `cli_process` | **`contract-tested`** | `gis`, `crs:transform`, `export:geojson` | [`integrations/qgis.md`](integrations/qgis.md) |
| **Speckle Open Data Hub (GraphQL Streams & Commits)** | `open_cad_bim` | `cloud_rest` | **`contract-tested`** | `bim`, `collaboration` | [`integrations/speckle.md`](integrations/speckle.md) |
| **PrusaSlicer / OrcaSlicer / Cura CLI 3D Print Estimator** | `open_cad_bim` | `cli_process` | **`contract-tested`** | `3dprint`, `export:gcode` | [`integrations/slicers-3dprint.md`](integrations/slicers-3dprint.md) |
| **NVIDIA Omniverse / Twinmotion / Unreal (USDA & glTF 2.0)** | `viz_3d` | `file_exchange` | **`verified`** | `viz3d`, `export:usd`, `export:gltf` | [`integrations/omniverse-gltf.md`](integrations/omniverse-gltf.md) |
| **Built-in WebGL / Canvas Standalone 3D Shareable Viewer** | `viz_3d` | `python_native` | **`verified`** | `viz3d`, `viewer:html` | [`integrations/web-viewer.md`](integrations/web-viewer.md) |
| **Webhooks / Slack / Teams / n8n / Zapier Event Dispatcher** | `office_pm` | `cloud_rest` | **`contract-tested`** | `notify`, `webhook` | [`integrations/webhooks-messaging.md`](integrations/webhooks-messaging.md) |
| **Email Intake & Delivery (IMAP / SMTP Client)** | `office_pm` | `cloud_rest` | **`contract-tested`** | `email:intake`, `email:send` | [`integrations/email-automation.md`](integrations/email-automation.md) |
| **GitHub / GitLab / Jira / Notion Issue & Deliverable Sync** | `office_pm` | `cloud_rest` | **`contract-tested`** | `pm:issues`, `pm:releases` | [`integrations/issue-trackers.md`](integrations/issue-trackers.md) |
| **Catastro España (INSPIRE WFS Parcelario & Referencia Catastral)** | `open_data` | `cloud_rest` | **`contract-tested`** | `gis`, `cadastre:es` | [`integrations/catastro-es.md`](integrations/catastro-es.md) |
| **IGN España (MDT / PNOA LiDAR) & Copernicus DEM** | `open_data` | `cloud_rest` | **`contract-tested`** | `gis`, `dem`, `pointcloud` | [`integrations/ign-copernicus.md`](integrations/ign-copernicus.md) |
| **EU PVGIS & Open-Meteo / AEMET Solar & Climate Connector** | `open_data` | `cloud_rest` | **`contract-tested`** | `solar`, `climate` | [`integrations/pvgis-openmeteo.md`](integrations/pvgis-openmeteo.md) |
| **OpenStreetMap Overpass Urban Context Importer** | `open_data` | `cloud_rest` | **`contract-tested`** | `gis`, `urban` | [`integrations/osm-overpass.md`](integrations/osm-overpass.md) |
