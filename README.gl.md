# CADFlow MCP v5.0.0 (Resumo en Galego)

![CADFlow MCP Hero](docs/assets/hero/hero_banner.png)

[**Español (README Completo)**](README.md) · [**English**](README.en.md) · [**Galego**](README.gl.md)

**CADFlow MCP v5.0.0** é unha plataforma aberta (**MIT**) de automatización universal CAD / BIM / GIS / 3D / CAM e xestión integral de estudo técnico sobre **Model Context Protocol (MCP)**.

## Características Principais Verificadas

- **Aforro real medido do `96.37 %` en tokens:** `cad_batch_execute` atómico (1–500 operacións `CadOp` con rollback), `cad_inspect_summary(max_tokens=600)`, `cad_delta_diff` e `--profile lazy` (`< 1.400` tokens). Reproducible con `uv run cadflow bench`.
- **Motor Headless Multi-Formato `verified` sen licenzas propietarias:** DXF R2018, IFC4 + validación IDS + detección de colisións 2.5D, STEP AP214, STL, GLB, 3MF, USDA, GeoJSON + PyProj, orzamentos FIEBDC-3 (`.bc3`), Excel `.xlsx` con fórmulas, BCF 2.1, Facturae v3.2.2 e G-code CNC en Windows, Linux, macOS, ARM64 e Docker.
- **Honestidade de verificación (`docs/BACKEND_STATUS.md`):** `8` servizos `verified`, `32` `contract-tested` e `7` `experimental`.
- **28 Modos por Profesión, 300+ Ferramentas e 62 Workflows (`workflows/*.cadflow.yaml`):** Inclúe Modo Alumno (pistas graduais 1–3 sen dar a solución), Modo Profesor (corrección en lote RGPD e matriz de similitude xeométrica invariante) e cadea criptográfica SHA-256 para entregables visados.
- **CADFlow Studio UI (`http://127.0.0.1:8765`):** 15 vistas operativas en galego, español e inglés, sen emojis decorativos e con modo escuro/claro.

## Arranque Rápido

```bash
uv sync --extra all
uv run cadflow verify
uv run cadflow ui
```

> **Aviso de responsabilidade técnica:** Os cálculos, medicións e verificacións normativas xerados por CADFlow MCP son axudas técnicas preliminares; a revisión, sinatura e responsabilidade corresponden ao técnico competente colexiado.
