<div align="center">

<img src="docs/assets/hero-banner.png" alt="CADFlow MCP — Open Source Swiss Technical Precision CAD & Engineering Suite" width="100%" />

<br />

# CADFlow MCP

**Servidor MCP Open Source de Nivel Industrial para AutoCAD COM/ActiveX, Headless DXF, Simulación Estructural FEM, Bioclimática, Diseño Paramétrico y Visión por Computador**

[![License: MIT](https://img.shields.io/badge/License-MIT_Open_Source-09090B?style=flat-square&labelColor=111114&color=10B981)](LICENSE)
[![MCP Tools](https://img.shields.io/badge/MCP_Tools-50%2B_Functions-09090B?style=flat-square&labelColor=111114&color=22D3EE)](#galería-simulada-función-a-función-50-mcp-tools)
[![CAD Engine](https://img.shields.io/badge/Engine-AutoCAD_COM_%2B_Headless_DXF-09090B?style=flat-square&labelColor=111114&color=FAFAFA)](#arquitectura-dual-del-motor-cad)
[![Transports](https://img.shields.io/badge/Transports-stdio_%7C_SSE_%7C_Streamable_HTTP-09090B?style=flat-square&labelColor=111114&color=22D3EE)](#compatibilidad-universal-e-ia-local)
[![Python](https://img.shields.io/badge/Python-3.11%2B-09090B?style=flat-square&labelColor=111114&color=FAFAFA)](#instalación-rápida-con-uv)

[**Enciclopedia Visual (`docs/VISUAL_SHOWCASE.md`)**](docs/VISUAL_SHOWCASE.md) · [**Guía Técnica (`docs/GUIDE.md`)**](docs/GUIDE.md) · [**IA en Local (`configs/local_ai_guide.md`)**](configs/local_ai_guide.md) · [**Ejemplos (`examples/`)**](examples/) · [**Contribuir (`CONTRIBUTING.md`)**](CONTRIBUTING.md)

</div>

---

## Del Concepto IA al Plano Ejecutivo Real (*Swiss Technical Precision*)

**CADFlow MCP** es una suite **100% Open Source (MIT)** que permite a cualquier agente de IA (**Google Antigravity**, **Claude Code**, **OpenAI Codex CLI**, **Cursor**, **Windsurf**, **Ollama**, **LM Studio**, **vLLM**) diseñar, simular, acotar, presupuestar y verificar planos profesionales en **AutoCAD en vivo (Windows ActiveX/COM)** o en **modo Headless ultrarrápido (`ezdxf` a 300 DPI PNG, SVG y PDF)**.

| Del Wireframe Paramétrico a la Arquitectura Real | Estación Autónoma de Ingeniería CAD + IA |
| :---: | :---: |
| <img src="docs/assets/ai_voronoi_pavilion.jpg" alt="Pabellón Paramétrico Voronoi y Cercha Pratt" width="100%" /> | <img src="docs/assets/ai_engineering_studio.jpg" alt="Estudio Minimalista de Ingeniería CADFlow MCP" width="100%" /> |
| <sub>Transición directa entre la celosía Voronoi / cercha Pratt trazada por <code>improvise_parametric_design</code> y el pabellón construido.</sub> | <sub>Flujo de trabajo silencioso estilo Dieter Rams: control simultáneo de AutoCAD, mecánica ISO 53, estructuras y telemetría MCP.</sub> |

---

## CADFlow Studio UI — Consola Minimalista en Tiempo Real

Inicia el servidor con `uv run cadflow serve --ui --ui-port 8080` para abrir una consola web inspirada en **Linear, Vercel y Dieter Rams** con mirillas fiduciales tipo Leica, píldoras dinámicas de capas activas con su color real, barras proporcionales de latencia en milisegundos, visor vectorial interactivo con *pan/zoom* y descarga directa en `.DXF`, `.SVG`, `.PNG` y `.PDF`.

<div align="center">
  <img src="docs/assets/ui_dashboard_dark.png" alt="CADFlow Studio UI — Obsidian Dark Mode" width="100%" />
  <p><sub><b>Modo Obsidiana (<code>#09090B</code>):</b> Planta arquitectónica + cuadro de superficies en vivo, píldoras de capas activas, KPIs de presupuesto BOM, simulación FEM y reproductor de timelapse integrado.</sub></p>
</div>

| Modo Papel Técnico Suizo (`#FAFAFA`) | Preset en Vivo: Topografía + Carta Solar + Fotovoltaica |
| :---: | :---: |
| <img src="docs/assets/ui_dashboard_light.png" alt="CADFlow Studio UI Light Mode" width="100%" /> | <img src="docs/assets/ui_dashboard_topo.png" alt="CADFlow Studio UI Topography & Solar Live" width="100%" /> |

---

## Evolución Paso a Paso (`timelapse_export`) y Láminas Maestras 300 DPI

<div align="center">
  <img src="docs/assets/demo_timelapse.gif" alt="Timelapse paso a paso de construcción CAD" width="94%" />
</div>

| Lámina Arquitectónica A1 + MEP (`dark_blueprint`) | Transmisión Mecánica ISO 53 (`swiss_paper`) |
| :---: | :---: |
| <img src="docs/assets/plan_apartment_dark.png" alt="Planta Arquitectónica A1 Dark Blueprint" width="100%" /> | <img src="docs/assets/mech_gear_swiss.png" alt="Engranajes Mecánicos ISO 53 Swiss Paper" width="100%" /> |

<div align="center">
  <img src="docs/assets/parametric_improv.png" alt="Fachada Voronoi + Cercha Pratt + Plugins Helicoidal y Domo Geodésico" width="94%" />
  <p><sub><b>Modo Improvisación Generativa + Sistema de Plugins Hot-Reload:</b> Fachada Voronoi modulada por atractor, cercha Pratt acotada, escalera helicoidal y domo geodésico radial.</sub></p>
</div>

---

## Galería Simulada Función a Función (50+ MCP Tools)

Cada bloque funcional de **CADFlow MCP** ha sido ejecutado y renderizado automáticamente mediante [`scripts/generate_showcase.py`](scripts/generate_showcase.py):

### 1. Escaleras Normativas (Ley de Blondel) y Cerchas Estructurales
| `generate_staircase` (`straight`, `L_shape`, `U_shape`, `spiral`) | `generate_truss` (`pratt`, `warren`, `howe`) |
| :---: | :---: |
| <img src="docs/assets/functions/01_staircases_blondel.png" alt="Tipologías de escaleras Blondel" width="100%" /> | <img src="docs/assets/functions/02_trusses_comparison.png" alt="Comparativa de Cerchas Pratt Warren Howe" width="100%" /> |
| <sub>Cálculo automático de huella $H$ y contrahuella $C$ verificando $60 \le 2C+H \le 65\text{ cm}$, línea de huella y acotación.</sub> | <sub>Nudos numerados, apoyos articulado/móvil y cuadro automático de medición lineal de perfiles en `X-CALC`.</sub> |

### 2. Simulación FEM Euler-Bernoulli y Detalles Estructurales (Acero + Hormigón Armado)
| `simulate_beam_fem` — Cortante $V(x)$, Flector $M(x)$ y Flecha $\delta(x)$ | `generate_steel_profile_section` (`IPE 300`, `HEB 260`, `IPE 400`) |
| :---: | :---: |
| <img src="docs/assets/functions/03_fem_beam_simulation.png" alt="Simulación FEM de Viga Euler-Bernoulli" width="100%" /> | <img src="docs/assets/functions/04_steel_profiles.png" alt="Perfiles Laminados EN 10365" width="100%" /> |
| <sub>Solver matricial de elementos finitos 1D con cargas distribuidas y puntuales, verificando flecha admisible ELS ($L/300$).</sub> | <sub>Secciones laminadas según EN 10365 con acuerdos de raíz reales, sombreado `ANSI31`, ejes centroidales y módulo $W_{el}$.</sub> |

### 3. Cimentaciones de Hormigón Armado y Mecatrónica / Placas CNC
| `generate_foundation_footing` — Planta y Sección A-A HA-25 | `generate_cnc_enclosure_plate` — Panel Aluminio AL-6061-T6 |
| :---: | :---: |
| <img src="docs/assets/functions/05_rc_foundation_footing.png" alt="Zapata Aislada de Hormigón Armado" width="100%" /> | <img src="docs/assets/functions/06_cnc_enclosure_plate.png" alt="Placa Frontal Mecanizada CNC" width="100%" /> |
| <sub>Hormigón de limpieza, parrilla inferior con patillas a 90°, esperas de pilar y cercos transversales B500S.</sub> | <sub>Taladros avellanados M4 con ejes de centro, ventana OLED, puertos USB-C / RJ45 y rejilla de ventilación térmica.</sub> |

### 4. Topografía Civil, Carta Solar Estereográfica y Simulación Fotovoltaica
| `generate_topographic_contours` — Curvas de Nivel y Plataforma | `generate_solar_sunpath_diagram` — Carta Solar Bioclimática |
| :---: | :---: |
| <img src="docs/assets/functions/07_topographic_contours.png" alt="Plano Topográfico con Curvas de Nivel" width="100%" /> | <img src="docs/assets/functions/08_solar_sunpath_diagram.png" alt="Carta Solar Estereográfica" width="100%" /> |
| <sub>Curvas maestras y secundarias, cotas altimétricas, plataforma explanada y taludes de desmonte/terraplén.</sub> | <sub>Proyección estereográfica exacta para cualquier latitud: solsticios de verano/invierno, equinoccio y curvas horarias solares.</sub> |

| `calc_solar_pv_yield` — Producción Fotovoltaica Mensual (kWh) | `generate_parking_layout` + `generate_mep_routing` + `calc_electrical_circuit` |
| :---: | :---: |
| <img src="docs/assets/functions/09_solar_pv_yield_chart.png" alt="Simulación Anual Fotovoltaica" width="100%" /> | <img src="docs/assets/functions/10_parking_and_mep.png" alt="Aparcamiento PMR y Trazado Eléctrico MEP" width="100%" /> |
| <sub>Dimensionado de paneles en cubierta, inclinación óptima, rendimiento mensual y toneladas de $\text{CO}_2$ evitadas.</sub> | <sub>Plazas numeradas con topes de rueda, plaza accesible PMR/ADA sombreada, bandeja eléctrica y cuadro REBT.</sub> |

### 5. Matriz Generativa 4x y Docencia / Visión por Computador (`OpenCV`)
| `improvise_parametric_design` — 4 Algoritmos Generativos | `generate_cad_exercise` + `image_to_cad_vector` / `video_to_cad_sketch` |
| :---: | :---: |
| <img src="docs/assets/functions/11_generative_4x_matrix.png" alt="Matriz 4x de Diseño Generativo" width="100%" /> | <img src="docs/assets/functions/12_vision_and_exam_sheet.png" alt="Lámina de Examen y Vectorización OpenCV" width="100%" /> |
| <sub>Comparativa simultánea: `voronoi_facade`, `kinetic_wave_louvers`, `diagrid_pavilion` y `parametric_furniture`.</sub> | <sub>Generador académico con capa oculta/bloqueada `X-SOLU`, autocorrector sobre 10 y trazado vectorial Canny + `approxPolyDP`.</sub> |

---

## Arquitectura del Sistema

<div align="center">
  <img src="docs/assets/architecture.svg" alt="Arquitectura de CADFlow MCP" width="100%" />
</div>

---

## Compatibilidad Universal e IA Soberana en Local

| Cliente / Plataforma IA | Transporte | Seguridad / Auth | Archivo Generado (`cadflow init`) |
| :--- | :--- | :--- | :--- |
| **Google Antigravity** | `stdio` | Aislamiento local | [`configs/antigravity_mcp.json`](configs/antigravity_mcp.json) |
| **Claude Code** | `stdio` | Aislamiento local | [`configs/claude_code_mcp.json`](configs/claude_code_mcp.json) |
| **OpenAI Codex CLI** | `stdio` | Aislamiento local | [`configs/codex_mcp.json`](configs/codex_mcp.json) |
| **Cursor / Windsurf** | `stdio` | Aislamiento local | [`configs/cursor_mcp.json`](configs/cursor_mcp.json) |
| **Ollama / OpenWebUI** | `Streamable HTTP` (`/mcp`) | `--api-key` Bearer opcional | [`configs/ollama_bridge.json`](configs/ollama_bridge.json) |
| **LM Studio / vLLM / LocalAI** | `Streamable HTTP` / `SSE` (`/sse`) | Bearer Token + CORS | [`configs/local_ai_guide.md`](configs/local_ai_guide.md) |

---

## Instalación Rápida con `uv`

```bash
# 1. Clonar e instalar dependencias en entorno virtual ultrarrápido
git clone https://github.com/lucasmdg/cadflow-mcp.git
cd cadflow-mcp
uv sync --extra dev

# 2. Comprobar estado de Python, ezdxf, AutoCAD COM, OpenCV y Plugins
uv run cadflow doctor

# 3. Generar configuración lista para tu cliente IA
uv run cadflow init --client antigravity   # antigravity | claude | codex | cursor | ollama | all

# 4. Iniciar servidor MCP + Consola Web CADFlow Studio UI en http://127.0.0.1:8080
uv run cadflow serve --transport stdio --ui --ui-port 8080

# 5. Ejecutar suite completa de tests y regenerar toda la galería visual
uv run pytest -v
uv run python scripts/generate_showcase.py
```

---

## Catálogo Completo de las 50+ Herramientas MCP

| Categoría | Tools MCP Incluidas |
| :--- | :--- |
| **Sistema y Sesión** | `switch_cad_backend`, `reset_cad_drawing`, `undo_last_operation`, `export_drawing` |
| **Estándares y Capas** | `setup_project_standards`, `manage_layer`, `apply_color_theme`, `set_viewport` |
| **Primitivas y Edición 2D/3D** | `draw_line`, `draw_lwpolyline`, `draw_circle`, `draw_arc`, `draw_rectangle`, `draw_spline`, `draw_hatch`, `add_text`, `add_mtext`, `add_aligned_dimension`, `add_linear_dimension`, `offset_entity`, `fillet_entities`, `array_rectangular`, `array_polar`, `extrude_3d`, `boolean_3d`, `insert_block`, `execute_autolisp` |
| **Arquitectura y Urbanismo** | `generate_floorplan_module`, `generate_staircase`, `generate_structural_grid`, `generate_title_block`, `generate_topographic_contours`, `generate_solar_sunpath_diagram`, `generate_parking_layout` |
| **Estructuras, Mecánica y CNC** | `generate_truss`, `generate_steel_profile_section`, `generate_foundation_footing`, `generate_spur_gear`, `generate_cnc_enclosure_plate`, `generate_mep_routing`, `improvise_parametric_design` |
| **Simulación y Cálculos** | `simulate_beam_fem`, `calc_structural_beam`, `calc_room_acoustics`, `calc_solar_pv_yield`, `calculate_areas_and_schedule`, `generate_bom_and_cost_estimate`, `calc_electrical_circuit`, `calc_lighting_lux`, `calc_hvac_load`, `calc_hydraulic_pipe`, `audit_drawing_intelligence` |
| **Docencia, Visión y Timelapse** | `generate_cad_exercise`, `grade_cad_exercise`, `video_to_cad_sketch`, `image_to_cad_vector`, `capture_visual_feedback`, `timelapse_start`, `timelapse_capture_frame`, `timelapse_export` |
| **Plugins Hot-Reload (`plugins/`)** | `plugin_helical_stair_sculpture`, `plugin_geodesic_dome_plan`, `plugin_acoustic_baffle_array` |

---

## Licencia Open Source (MIT)

Distribuido libremente bajo la [**Licencia MIT**](LICENSE) — `Copyright (c) 2026 Lucas Méndez Díez (@lucasmdg)`. Las contribuciones, nuevos generadores paramétricos y plugins de la comunidad son bienvenidos siguiendo [`CONTRIBUTING.md`](CONTRIBUTING.md).
