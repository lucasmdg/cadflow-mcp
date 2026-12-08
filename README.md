<div align="center">

![CADFlow MCP v5.0.0 Hero Banner](docs/assets/hero/hero_banner.png)

# CADFlow MCP v5.0.0

**Plataforma Abierta (MIT) de Automatización Universal CAD / BIM / GIS / 3D / CAM, Optimización de Tokens y Sistema Operativo de Estudio Técnico sobre Model Context Protocol**

[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3B82F6.svg)](pyproject.toml)
[![MCP 2.3](https://img.shields.io/badge/MCP-stdio%20%7C%20SSE%20%7C%20Streamable_HTTP-FAFAFA.svg)](docs/CLIENTS.md)
[![Token Savings](https://img.shields.io/badge/Token_Savings-96.37%25_Measured-10B981.svg)](docs/TOKEN_OPTIMIZATION.md)
[![Modes](https://img.shields.io/badge/Profession_Modes-28_Stackable-3B82F6.svg)](docs/MODES.md)
[![Workflows](https://img.shields.io/badge/Studio_Workflows-62_Declarative_YAML-10B981.svg)](docs/AUTOMATION.md)

[**Español**](README.md) · [**English**](README.en.md) · [**Galego**](README.gl.md) · [**Estado de Backends**](docs/BACKEND_STATUS.md) · [**Catálogo 300+ Tools**](docs/TOOLS_REFERENCE.md) · [**Cookbook**](docs/COOKBOOK.md)

</div>

---

> **Aviso de Responsabilidad Profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.

## 1. ¿Qué problema resuelve CADFlow MCP?

Los profesionales técnicos (arquitectos, ingenieros civiles/industriales/eléctricos/ICT, BIM managers, delineantes, docentes y estudiantes) pierden miles de horas encadenando tareas manuales desconectadas: delinear planos, comprobar normativas (CTE, REBT, ICT, ISO 19650), exportar IFC/STEP/G-code, extraer mediciones a Presto/Arquímedes (`.bc3`) y Excel, auditar entregas de alumnos o emitir facturas electrónicas (`Facturae`).

Además, los servidores MCP ingenuos para CAD sufren dos fallos críticos:
1. **Explosión de tokens:** enviar 1 llamada por línea y volcar miles de entidades crudas consume >130.000 tokens en un solo plano.
2. **Dependencia ciega de licencias:** fallan si el usuario no tiene AutoCAD abierto en Windows.

**CADFlow MCP v5.0.0** resuelve ambos problemas mediante un **DSL neutral (`CadOp`)**, un **Optimizador Atómico que ahorra un `96.37 %` real de tokens**, un **Motor Headless Multi-Formato `verified`** (DXF, IFC4, STEP, STL, GLB, 3MF, USDA, GeoJSON, BC3, XLSX, BCF, Facturae, G-code) que corre en cualquier sistema operativo sin licencias, puentes hacia escritorio/nube, **28 modos por profesión**, **62 workflows automatizados** y **CADFlow Studio UI** (`127.0.0.1:8765`).

![Arquitectura CADFlow MCP v5.0](docs/assets/hero/architecture_v5.svg)

---

## 2. Demostración en Acción (Resultados Deterministas Reales)

> Todas las imágenes y GIFs de este repositorio son generados de forma 100 % determinista por `scripts/generate_readme_assets.py` desde el propio motor CADFlow y capturas Playwright reales de Studio UI. Cero renders falsos o retocados.

| Construcción Paso a Paso (Timelapse) | Comparador Antes / Después (Rev A vs Rev B) |
| :---: | :---: |
| ![Timelapse](docs/assets/demos/01_apartment_build.gif) | ![Before After Diff](docs/assets/workflows/before_after_rev_diff.png) |
| **Scan-to-BIM RANSAC (Nube LiDAR → Muros CAD)** | **Corrección Docente + Mapa Forense RGPD** |
| ![Scan to BIM](docs/assets/workflows/scan_to_bim_ransac.png) | ![Classroom Grading](docs/assets/workflows/before_after_student_grade.png) |

### Galería de 12 Demos Animadas (`docs/assets/demos/`)

| Demo 1: Vivienda 80 m² | Demo 2: Cercha Pratt + FEM | Demo 3: ICT Telecom Edificio | Demo 4: Unifilar REBT 12C |
| :---: | :---: | :---: | :---: |
| ![d1](docs/assets/demos/01_apartment_build.gif) | ![d2](docs/assets/demos/02_truss_fem_steps.gif) | ![d3](docs/assets/demos/03_telecom_ict_riser.gif) | ![d4](docs/assets/demos/04_electrical_unifilar.gif) |
| **Demo 5: Topografía + Carta Solar** | **Demo 6: Engranaje ISO + CNC** | **Demo 7: Router MEP A*** | **Demo 8: Scan-to-BIM RANSAC** |
| ![d5](docs/assets/demos/05_topography_sunpath.gif) | ![d6](docs/assets/demos/06_mechanical_gear_cnc.gif) | ![d7](docs/assets/demos/07_astar_mep_routing.gif) | ![d8](docs/assets/demos/08_scan_to_bim_ransac.gif) |
| **Demo 9: Space Planning Generativo** | **Demo 10: Diff Rev A vs Rev B** | **Demo 11: Corrección Docente** | **Demo 12: Recorrido Studio UI** |
| ![d9](docs/assets/demos/09_generative_space_plan.gif) | ![d10](docs/assets/demos/10_dwg_revision_diff.gif) | ![d11](docs/assets/demos/11_professor_batch_grade.gif) | ![d12](docs/assets/demos/12_studio_ui_tour.gif) |

---

## 3. Inicio Rápido en 60 Segundos

```bash
git clone https://github.com/lucasmdg/cadflow-mcp.git
cd cadflow-mcp
uv sync --extra all

# 1. Diagnóstico honesto del ecosistema y verificación E2E (DXF + IFC4/IDS + BC3 + PNG)
uv run cadflow doctor
uv run cadflow verify

# 2. Abrir CADFlow Studio UI en http://127.0.0.1:8765
uv run cadflow ui

# 3. Generar configuraciones JSON validadas para los 12 clientes MCP
uv run cadflow init --client all --portable
```

---

## 4. CADFlow Studio UI — 15 Vistas Operativas (`127.0.0.1:8765`)

Estética de precisión técnica (**Obsidian `#09090B`**, tarjetas `#121215`, bordes 1px `#242429`, acentos `#3B82F6` y `#10B981`, modo claro/oscuro, paleta `Ctrl/Cmd+K`, accesibilidad WCAG 2.2 AA, **cero emojis decorativos** y selector en vivo **Español / English / Galego**):

| Visor 2D/3D & Capas (Oscuro) | Visor 2D/3D & Capas (Claro) | Matriz 45+ Servicios Conectados |
| :---: | :---: | :---: |
| ![UI Viewer Dark](docs/assets/ui/01_viewer_dark.png) | ![UI Viewer Light](docs/assets/ui/01_viewer_light.png) | ![UI Services](docs/assets/ui/03_services_dark.png) |
| **Selector de 28 Modos Apilables** | **Constructor Visual de Workflows** | **Bandeja de Aprobaciones SHA-256** |
| ![UI Modes](docs/assets/ui/04_modes_dark.png) | ![UI Workflows](docs/assets/ui/05_workflows_dark.png) | ![UI Approvals](docs/assets/ui/06_approvals_dark.png) |
| **Proyectos, BC3 y Facturae 3.2.2** | **Auditoría Normativa CTE/REBT/ICT** | **Aula Docente y Monitor de Tokens** |
| ![UI Projects](docs/assets/ui/07_projects_dark.png) | ![UI Compliance](docs/assets/ui/08_compliance_dark.png) | ![UI Tokens](docs/assets/ui/11_tokens_dark.png) |

---

## 5. Optimización de Tokens Medida (`-96.37 %`)

![Benchmark de Ahorro de Tokens](docs/assets/benchmarks/token_savings_benchmark.png)

| Escenario Reproducible (`uv run cadflow bench`) | Llamadas Naive | Llamadas CADFlow | Tokens Naive | Tokens CADFlow | Ahorro Medido |
| :--- | :---: | :---: | ---: | ---: | :---: |
| **80 m² Apartment + Grid + Stair** | 86 | 2 | 48,648 | 1,275 | **`97.38 %`** |
| **REBT 12-Circuit Unifilar** | 38 | 2 | 21,684 | 984 | **`95.46 %`** |
| **ICT Building (20 Dwellings)** | 44 | 1 | 21,444 | 910 | **`95.76 %`** |
| **Batch Grade 30 Deliveries** | 60 | 1 | 25,920 | 938 | **`96.38 %`** |
| **Publish 15 ISO Layouts** | 30 | 1 | 19,800 | 890 | **`95.51 %`** |
| **TOTAL PONDERADO** | **232** | **7** | **137,496** | **4,997** | **`96.37 %`** |

---

## 6. Los 28 Modos por Profesión y Rol

![Collage 28 Modos](docs/assets/hero/modes_collage.png)

Cada modo ajusta el catálogo activo a `< 2.500` tokens, carga sus rulepacks normativos y sugiere workflows específicos. Documentación individual con imágenes reales en [`docs/MODES.md`](docs/MODES.md):

1. **Roles transversales:** `alumno` (pistas graduales 1–3 sin regalar la solución), `profesor` (corrección en lote + mapa de similitud invariante RGPD), `investigador_bim`, `cliente_promotor`.
2. **Edificación y urbanismo:** `arquitecto`, `arquitecto_tecnico`, `delineante_cad`, `bim_manager`, `interiorista`, `paisajista`, `urbanista`.
3. **Ingenierías:** `ingeniero_estructural`, `ingeniero_civil`, `topografo_gis`, `ingeniero_mecanico`, `fabricacion_cnc`, `maker_impresion3d`, `electronica_pcb`, `industrial_plantas_pid`, `naval_maritimo`, `ingeniero_electrico`, `ingeniero_telecom_ict`, `ingeniero_mep_hvac`, `acustica_energia`.
4. **Obra, peritaje y estudio:** `jefe_obra_presupuestos`, `licitaciones_ofertas`, `perito_tasador`, `facility_management` (+ `jefe_estudio` en `modes/mi_estudio.yaml`).

---

## 7. Explorador Visual de las 15 Categorías de Herramientas (`300+ Tools`)

| Geometría 2D & Layouts | Arquitectura & BIM | ISO 19650 & CDE | Electricidad REBT & PV | Telecomunicaciones ICT |
| :---: | :---: | :---: | :---: | :---: |
| ![c1](docs/assets/tools/core_2d/preview.png) | ![c2](docs/assets/tools/architecture_bim/preview.png) | ![c3](docs/assets/tools/project_iso19650/preview.png) | ![c4](docs/assets/tools/electrical_rebt/preview.png) | ![c5](docs/assets/tools/telecom_ict/preview.png) |
| **Instalaciones MEP/HVAC** | **Estructuras & FEM** | **Obra Civil & GIS** | **Mecánica 3D & STEP** | **Fabricación CNC & 3MF** |
| ![c6](docs/assets/tools/mep_installations/preview.png) | ![c7](docs/assets/tools/structures/preview.png) | ![c8](docs/assets/tools/civil_gis/preview.png) | ![c9](docs/assets/tools/mechanical_3d/preview.png) | ![c10](docs/assets/tools/cam_fabrication/preview.png) |

Consulta la referencia completa autogenerada en [`docs/TOOLS_REFERENCE.md`](docs/TOOLS_REFERENCE.md).

---

## 8. Matriz Honesta de Verificación del Ecosistema (`47` Servicios)

- **`verified` (8 servicios):** Probados de extremo a extremo con binarios/archivos reales en CI (`ezdxf`, IFC2x3/IFC4/IFC4x3 + IDS + Clash 2.5D, STEP AP214, STL/OBJ/GLB/3MF, USDA, GeoJSON + PyProj, FIEBDC-3 `.bc3`, Excel `.xlsx` con fórmulas, BCF 2.1, Facturae v3.2.2, G-code RS-274, Studio UI).
- **`contract-tested` (32 servicios):** Probados contra especificación oficial, ProgID/mocks COM, servidor loopback JSON-RPC 2.0 autenticado o transporte HTTP simulado (`AutoCAD COM`, `BricsCAD/ZWCAD COM`, `Revit pyRevit Bridge`, `Fusion Bridge`, `Navisworks`, `APS Cloud OAuth2/DA/ACC`, `Forma`, `Catastro INSPIRE`, `PVGIS`).
- **`experimental` (7 servicios):** Conectores preparados con degradación limpia al motor headless (`Civil 3D`, `Inventor`, `3ds Max`, `Maya`, `Robot`, `SolidWorks`, `Rhino`, `Tekla`, `Archicad`, etc.).

Ver detalle completo y pasos de reproducción en [`docs/BACKEND_STATUS.md`](docs/BACKEND_STATUS.md).

---

## 9. Compatibilidad con 12 Clientes MCP, Seguridad y Licencia

- **Clientes soportados (`cadflow init --client all`):** Google Antigravity, Claude Code, Claude Desktop, Cursor, Windsurf, VS Code / Cline, OpenAI Codex CLI, Zed, Continue, Open WebUI, Ollama y LM Studio.
- **Seguridad por diseño ([`SECURITY.md`](SECURITY.md)):** Validación anti-*path traversal*, subprocesos `shell=False`, redacción automática de secretos, bóveda `keyring`, consentimiento explícito antes de subir a la nube, modo `--read-only` y cadena de auditoría SHA-256 inmutable.
- **Licencia:** Distribuido bajo licencia **MIT** ([`LICENSE`](LICENSE)). Aislamiento estricto de herramientas CLI opcionales LGPL/GPL documentado en [`NOTICE`](NOTICE).
