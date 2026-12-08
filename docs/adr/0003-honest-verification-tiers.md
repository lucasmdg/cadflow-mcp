# ADR 0003: Strict Verification Honesty Tiers (`verified`, `contract-tested`, `experimental`)

- **Status:** Accepted
- **Date:** 2026-12-07

## Context
Commercial CAD/BIM suites (AutoCAD, Revit, Civil 3D, SolidWorks, Tekla, Archicad) cannot legally or practically run inside open-source Linux CI runners. Claiming "verified" integration when only tested against mocks misleads users.

## Decision
Every backend, bridge, cloud connector, profession mode, and workflow carries an explicit `VerificationTier` enum (`verified`, `contract-tested`, `experimental`) exposed identically in `docs/BACKEND_STATUS.md`, `CADFlow Studio UI`, `README.md`, and `cadflow verify`. Only integrations executed end-to-end against real libraries/binaries in CI (`ezdxf`, `shapely`, `trimesh`, `pyproj`, STEP/IFC4 engine, G-code CAM, FastAPI UI, SQLite automation engine) may be marked `verified`.

## Consequences
- High engineering trust and clear verification instructions in `docs/integrations/<name>.md` for commercial desktop software.
