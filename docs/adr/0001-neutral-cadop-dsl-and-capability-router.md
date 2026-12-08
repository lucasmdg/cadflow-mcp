# ADR 0001: Neutral `CadOp` DSL and Capability-Driven Backend Router

- **Status:** Accepted
- **Date:** 2026-12-07

## Context
Supporting dozens of heterogeneous CAD, BIM, GIS, 3D, and CAM targets (AutoCAD COM, Revit/IFC, Civil 3D, Inventor, FreeCAD, OpenSCAD, QGIS, APS Cloud, and Headless Python) would explode prompt complexity if the LLM had to emit vendor-specific API calls.

## Decision
Introduce a single Pydantic v2 domain-specific operation model (`CadOp`, e.g. `wall.create`, `line.draw`, `bim.door`, `topo.contour`, `cam.gcode`) routed through `BackendRegistry` and `CapabilityMatrix`. Each `BaseCADBackend` declares supported capabilities (`draw2d`, `solid3d`, `bim`, `civil`, `gis`, `cam`, `render`) and verification tier (`verified`, `contract-tested`, `experimental`). Unsupported operations degrade transparently to `HeadlessUniversalBackend`.

## Consequences
- Uniform LLM tool surface regardless of installed desktop CAD software.
- Deterministic offline execution on Linux, macOS, Windows, Docker, and ARM64/Raspberry Pi.
