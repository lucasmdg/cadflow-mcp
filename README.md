<div align="center">

<img src="docs/assets/hero-banner.png" alt="CADFlow MCP — Swiss Technical Precision Automation Suite" width="100%" />

<br />

# CADFlow MCP

**Suite Profesional de Automatización CAD, Ingeniería Normativa, Diseño Paramétrico y Visión Multimodal sobre Model Context Protocol**

[![Version](https://img.shields.io/badge/version-1.0.0-09090B?style=flat-square&labelColor=111114&color=22D3EE)](#)
[![MCP](https://img.shields.io/badge/MCP-stdio%20%7C%20SSE%20%7C%20Streamable_HTTP-09090B?style=flat-square&labelColor=111114&color=FAFAFA)](#compatibilidad-universal-e-ia-local)
[![CAD Engine](https://img.shields.io/badge/Engine-AutoCAD_COM%20%2B%20Headless_DXF-09090B?style=flat-square&labelColor=111114&color=22D3EE)](#arquitectura-dual-del-motor-cad)
[![Python](https://img.shields.io/badge/Python-3.11%2B-09090B?style=flat-square&labelColor=111114&color=FAFAFA)](#instalación-rápida-con-uv)
[![License](https://img.shields.io/badge/License-All_Rights_Reserved-09090B?style=flat-square&labelColor=111114&color=F59E0B)](#licencia-restrictiva-all-rights-reserved)

[**Guía Completa (`docs/GUIDE.md`)**](docs/GUIDE.md) · [**IA en Local (`configs/local_ai_guide.md`)**](configs/local_ai_guide.md) · [**Contribución con Aviso Previo (`CONTRIBUTING.md`)**](CONTRIBUTING.md) · [**Licencia (`LICENSE`)**](LICENSE)

</div>

---

## Filosofía: *Swiss Technical Precision*

**CADFlow MCP** conecta agentes de IA de última generación (**Google Antigravity**, **Claude Code**, **OpenAI Codex CLI**, **Cursor**, **Ollama**, **LM Studio**, **vLLM**) directamente con **AutoCAD en vivo (COM/ActiveX)** y con un motor **Headless Pro DXF multiplataforma (`ezdxf`)**, bajo una estética silenciosa, geométrica y rigurosa inspirada en el diseño técnico suizo.

- **Motor Dual en Caliente:** Conduce una sesión real de AutoCAD en Windows con transacciones atómicas (`Ctrl+Z` único por herramienta) o genera planos vectoriales y renders a **300 DPI** en milisegundos sin abrir AutoCAD.
- **Ingeniería y Normativa Integrada:** Cuadros de superficies, mediciones y presupuesto **BOM** (CSV, JSON y Tabla CAD), caída de tensión eléctrica **REBT/IEC**, método de los lúmenes, flecha estructural **ELS ($L/300$)**, cargas térmicas **HVAC** y dimensionado hidráulico.
- **Bucle Visual Multimodal y Vídeo a CAD:** La IA renderiza su propio plano (`capture_visual_feedback`) para detectar solapamientos y autocorregirse, vectoriza recorridos de vídeo con **OpenCV** (`video_to_cad_sketch`) y exporta timelapses `.gif` / `.mp4`.
- **CADFlow Studio UI:** Consola web en tiempo real (*Obsidian `#09090B`* / *Swiss Paper `#FAFAFA`*) con visor vectorial interactivo, telemetría MCP al milisegundo y KPIs de ingeniería.

---

## Galería Visual Generada por Código

### Evolución Paso a Paso (`timelapse_export`)

<div align="center">
  <img src="docs/assets/demo_timelapse.gif" alt="CADFlow MCP Timelapse Step-by-Step" width="92%" />
</div>

### Planos Renderizados a 300 DPI (`dxf_backend` + `renderer.py`)

| Planta Arquitectónica + MEP (`dark_blueprint`) | Ingeniería Mecánica ISO 53 (`swiss_paper`) |
| :---: | :---: |
| <img src="docs/assets/plan_apartment_dark.png" alt="Planta Arquitectónica Dark Blueprint" width="100%" /> | <img src="docs/assets/mech_gear_swiss.png" alt="Engranajes Mecánicos Swiss Paper" width="100%" /> |
| Muros de doble hoja con sombreado `ANSI31`, pilares `S-COLS`, carpinterías a 90°, escalera en U verificada por Blondel, conductos `M-HVAC` y cuadro de superficies. | Tren de engranajes rectos con perfil evolvente real, circunferencia primitiva `S-GRID`, aligeramientos, chavetero DIN 6885 y cajetín técnico europeo. |

<div align="center">
  <img src="docs/assets/parametric_improv.png" alt="Improvisación Paramétrica Voronoi + Cercha Pratt + Plugin Helicoidal" width="92%" />
  <p><sub><b>Modo Improvisación Creativa (`improvise_parametric_design` + `@cadflow_plugin`):</b> Celosía Voronoi modulada por atractor focal sobre cercha estructural Pratt de 10 paneles y escultura helicoidal cargada dinámicamente desde <code>plugins/</code>.</sub></p>
</div>

### CADFlow Studio UI — Tiempo Real (`cadflow serve --ui`)

| Modo Oscuro Obsidiana (`#09090B`) | Modo Claro Papel Técnico (`#FAFAFA`) |
| :---: | :---: |
| <img src="docs/assets/ui_dashboard_dark.png" alt="CADFlow Studio UI Obsidian Dark" width="100%" /> | <img src="docs/assets/ui_dashboard_light.png" alt="CADFlow Studio UI Swiss Paper Light" width="100%" /> |

---

## Arquitectura Dual del Motor CAD

<div align="center">
  <img src="docs/assets/architecture.svg" alt="Arquitectura CADFlow MCP" width="100%" />
</div>

```mermaid
flowchart LR
    subgraph Clients["Clientes IA Universales"]
        A1["Google Antigravity / Claude Code"]
        A2["Codex CLI / Cursor / Windsurf"]
        A3["Ollama / LM Studio / OpenWebUI / vLLM"]
    end

    subgraph Server["CADFlow MCP Server"]
        T1["stdio JSON-RPC"]
        T2["SSE & Streamable HTTP + Bearer Auth"]
        CORE["40+ MCP Tools · 4 Resources · 4 Prompts"]
        CALC["Calculadoras REBT / ELS / BOM / Lux"]
        VIS["OpenCV Video-to-CAD & Visual Loop"]
        PLG["Hot-Reload @cadflow_plugin"]
    end

    subgraph Engines["Motores CAD & Studio"]
        COM["AutoCAD Live COM (Win32 STA + Atomic Undo)"]
        DXF["Headless Pro DXF (ezdxf + 300 DPI PNG/SVG/PDF)"]
        UI["CADFlow Studio UI (FastAPI + WebSockets)"]
    end

    A1 & A2 --> T1 --> CORE
    A3 --> T2 --> CORE
    PLG --> CORE
    CORE --> CALC & VIS
    CORE --> COM & DXF
    CORE -.->|"Broadcast en vivo"| UI
```

---

## Compatibilidad Universal e IA Local

| Cliente / Ecosistema | Transporte Recomendado | Autenticación | Configuración Automática |
| :--- | :--- | :--- | :--- |
| **Google Antigravity** | `stdio` | Proceso local aislado | `configs/antigravity_mcp.json` |
| **Claude Code** | `stdio` | Proceso local aislado | `configs/claude_code_mcp.json` |
| **OpenAI Codex CLI** | `stdio` | Proceso local aislado | `configs/codex_mcp.json` |
| **Cursor / Windsurf** | `stdio` | Proceso local aislado | `configs/cursor_mcp.json` |
| **Ollama / OpenWebUI** | `Streamable HTTP` (`/mcp`) | `--api-key <TOKEN>` opcional | `configs/ollama_bridge.json` |
| **LM Studio / vLLM / LocalAI** | `Streamable HTTP` o `SSE` (`/sse`) | Bearer Token + CORS | [`configs/local_ai_guide.md`](configs/local_ai_guide.md) |

---

## Instalación Rápida con `uv`

```bash
# 1. Instalar entorno aislado y dependencias (incluye herramientas de test y renderizado)
uv sync --extra dev

# 2. Verificar subsistemas (Python, Headless DXF, AutoCAD COM, OpenCV y Plugins)
uv run cadflow doctor

# 3. Generar y validar configuraciones JSON para tu cliente IA preferido
uv run cadflow init --client antigravity   # Opciones: antigravity | claude | codex | cursor | ollama | all

# 4. Iniciar el servidor MCP junto con el dashboard web CADFlow Studio UI
uv run cadflow serve --transport stdio --ui --ui-port 8080

# 5. (Alternativa IA Local) Servidor Streamable HTTP con Bearer Auth y CORS
uv run cadflow serve --transport streamable-http --port 8765 --api-key mi-token-secreto --ui
```

---

## Catálogo Resumido de Capacidades MCP

| Bloque | Herramientas Destacadas (`Tools`) | Propósito Técnico |
| :--- | :--- | :--- |
| **A. Estándares y Capas** | `setup_project_standards`, `manage_layer`, `apply_color_theme`, `set_viewport` | Jerarquía ISO 13567 / AIA / Swiss Minimal (`A-WALL`, `A-DOOR`, `S-GRID`, `E-POWR`, `M-HVAC`, `X-SOLU`). |
| **B. Geometría 2D/3D y Paramétricos** | `draw_*`, `offset_entity`, `fillet_entities`, `array_rectangular`, `array_polar`, `extrude_3d`, `boolean_3d`, `generate_floorplan_module`, `generate_staircase`, `generate_structural_grid`, `generate_title_block`, `generate_truss`, `generate_spur_gear`, `generate_mep_routing`, `improvise_parametric_design`, `execute_autolisp` | Diseño arquitectónico completo (Ley de Blondel $2C+H$), cerchas estructurales, engranajes evolventes ISO 53, trazados MEP, celosías Voronoi y puente seguro AutoLISP. |
| **C. Ingeniería y Costes** | `calculate_areas_and_schedule`, `generate_bom_and_cost_estimate`, `calc_electrical_circuit`, `calc_lighting_lux`, `calc_structural_beam`, `calc_hvac_load`, `calc_hydraulic_pipe`, `audit_drawing_intelligence` | Cálculos normativos exactos con exportación a **CSV, JSON y Tabla CAD directa** (`X-CALC`) + auditoría inteligente de salud del plano. |
| **D. Docencia y Evaluación** | `generate_cad_exercise`, `grade_cad_exercise` | Generación de láminas de examen con solución bloqueada/oculta en `X-SOLU` y autocorrector geométrico sobre 10 puntos. |
| **E. Visión y Vídeo** | `video_to_cad_sketch`, `image_to_cad_vector`, `capture_visual_feedback`, `timelapse_start`, `timelapse_capture_frame`, `timelapse_export` | Vectorización Canny + `approxPolyDP` de vídeos/planos, bucle visual de autocorrección y exportación `.mp4`/`.gif`. |
| **F. Resources, Prompts & Plugins** | `cadflow://state/summary`, `cadflow://standards/layers`, `cadflow://lisp/snippets`, `cadflow://calculations/latest` + `@cadflow_plugin` | Contexto estructurado en vivo, plantillas de trabajo profesional y carga automática de plugins desde `plugins/*.py`. |

---

## Licencia Restrictiva (*All Rights Reserved*)

> [!IMPORTANT]
> **TODOS LOS DERECHOS RESERVADOS — PROHIBIDA LA COPIA Y LOS FORKS SIN PERMISO.**
>
> Este proyecto **NO es Open Source**. Se publica bajo una licencia propietaria de código visible ([`LICENSE`](LICENSE)):
> 1. **Prohibido copiar, clonar para uso productivo propio, redistribuir, vender, alojar o crear forks públicos / obras derivadas** sin autorización escrita previa del autor.
> 2. **Visualización exclusiva:** Solo se autoriza la lectura del código fuente con fines de revisión y evaluación.
> 3. **Mejoras únicamente bajo Aviso Previo Obligatorio:** Cualquier persona que desee proponer una mejora o corrección **debe avisar previamente al autor** (mediante Issue de propuesta o contacto directo) y recibir **aprobación explícita antes de enviar un Pull Request** (ver [`CONTRIBUTING.md`](CONTRIBUTING.md)). Toda mejora aceptada pasa a ser propiedad exclusiva del proyecto original.
