# CADFlow MCP v5.0.0 (English Overview)

![CADFlow MCP Hero](docs/assets/hero/hero_banner.png)

[**Español (Full Visual README)**](README.md) · [**English**](README.en.md) · [**Galego**](README.gl.md)

**CADFlow MCP v5.0.0** is an open-source (**MIT**) universal CAD / BIM / GIS / 3D / CAM & Studio Automation platform built on the **Model Context Protocol (MCP)**.

## Key Verified Highlights

- **Measured `96.37%` Token Reduction:** Atomic `cad_batch_execute` (1–500 `CadOp` operations with rollback, `$step_N` variables, `foreach`/`when`, `dry_run`), `cad_inspect_summary(max_tokens=600)`, `cad_delta_diff`, and `--profile lazy` (`< 1,400` catalog tokens). Reproduce anytime via `uv run cadflow bench`.
- **Zero-License Multi-Format Headless Engine (`verified`):** Generates and audits DXF R2018, IFC2x3/IFC4/IFC4x3 + IDS + 2.5D Clash Detection, STEP AP214, STL, OBJ, glTF/GLB, 3MF, USDA, GeoJSON + EPSG CRS, FIEBDC-3 (`.bc3`), formula-driven `.xlsx`, BCF 2.1, Facturae v3.2.2 XML, G-code RS-274, SVG, 300 DPI PNG, and multi-page ISO PDF on Windows, Linux, macOS, ARM64, and Docker.
- **Honest Verification Tiers (`docs/BACKEND_STATUS.md`):** `8` `verified`, `32` `contract-tested`, and `7` `experimental` integrations across `47` CAD/BIM/GIS/Cloud services.
- **28 Stackable Profession Modes & 62 Declarative Studio Workflows:** From Student progressive hints (1–3) and Professor GDPR batch grading + scale/rotation/translation-invariant similarity indicators, to full studio deliverable locking (`borrador -> revision -> aprobado -> emitido`) backed by an immutable SHA-256 hash chain.
- **CADFlow Studio UI (`http://127.0.0.1:8765`):** 15 views, `Ctrl/Cmd+K` command palette, dark/light themes, WCAG 2.2 AA landmarks, zero decorative emojis, and live `ES / EN / GL` localization.

## Quickstart

```bash
uv sync --extra all
uv run cadflow verify
uv run cadflow bench
uv run cadflow mcp-inspect
uv run cadflow ui
```

> **Professional Engineering Disclaimer:** All calculations, normative checks, and takeoffs produced by CADFlow MCP are preliminary automated technical aids. Final verification, stamping, and legal liability remain the sole responsibility of the licensed professional engineer or architect.
