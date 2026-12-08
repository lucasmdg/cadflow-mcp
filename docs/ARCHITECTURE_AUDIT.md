# Auditoría de Arquitectura — Evolución de CADFlow MCP v1.0 a v5.0 Ultimate

**Fecha:** 2026-12-07  
**Repositorio:** `https://github.com/lucasmdg/cadflow-mcp`  
**Propósito:** Cumplir la Regla 0.1 del Prompt Maestro v5.0 realizando una auditoría exhaustiva del estado previo del código antes de ejecutar las fases `F0 → F8`.

---

## 1. Inventario del Estado Previo (v1.0)

| Módulo / Ruta | Estado en v1.0 | Decisión en v5.0 | Justificación Técnica |
| :--- | :--- | :--- | :--- |
| `src/cadflow_mcp/backends/base.py` | `BackendInterface` (24 métodos primitivos + `validate_autolisp_syntax`) | **Evolucionar y Ampliar** | Se conserva `BackendInterface` por compatibilidad hacia atrás y se introduce `BaseCADBackend` (`capabilities`, `connect`, `disconnect`, `health`, `execute`, `snapshot`, `restore`, `export`, `import_`, `inspect`), `BackendRegistry` y `CapabilityMatrix`. |
| `src/cadflow_mcp/backends/dxf_backend.py` | Motor `ezdxf` R2018 completo con bloques y pilas Undo | **Conservar e Integrar** | Sólido y probado. Se conecta al traductor `CadOp` y al motor `HeadlessUniversalBackend` junto con soporte Shapely, IFC4/STEP/STL/glTF/OBJ/GeoJSON y CRS `pyproj`. |
| `src/cadflow_mcp/backends/com_backend.py` | Motor Windows `pywin32` STA + `VARIANT` + backoff `RPC_E_CALL_REJECTED` | **Evolucionar** | Se añade bloqueo seguro de regeneración en lotes (`REGENMODE=0`, `CMDECHO=0`, `NOMUTT`) con restauración garantizada en bloque `finally`, `CoUninitialize()` limpio y soporte para clones DWG / verticales (`Civil3D`, `Inventor`, `SolidWorks`, `BricsCAD`, `ZWCAD`, `GstarCAD`, `NanoCAD`). Etiquetado honesto `contract-tested` cuando el binario comercial no está presente en CI. |
| `src/cadflow_mcp/backends/renderer.py` | Render PNG 300 DPI, SVG y PDF (`ezdxf` + `matplotlib`) | **Conservar y Reexportar en `render/`** | Excelente nitidez vectorial. Se integra con el paquete `src/cadflow_mcp/render/` añadiendo PDF multipágina con cajetines ISO 7200, comparador visual `Before/After` y exportación de visores 3D HTML/glTF autónomos. |
| `src/cadflow_mcp/generators/*` | 5 módulos (`architecture`, `engineering`, `improvisation`, `education`, `site_civil`) | **Conservar y Envolver en Catálogo `tools/`** | Cero código muerto; las funciones geométricas están verificadas matemáticamente. Se exponen dentro del registro modular de 300+ herramientas con esquemas Pydantic v2 y validación de unidades. |
| `src/cadflow_mcp/calculators/*` | `engine.py` y `simulators.py` (FEM Euler-Bernoulli, REBT, ELS, Sabine RT60, FV) | **Conservar y Ampliar** | Verificado contra soluciones analíticas exactas. Se incorporan avisos explícitos de responsabilidad técnica profesional y exportación a memorias/anexos. |
| `src/cadflow_mcp/vision/*` | `vectorizer.py` (OpenCV) y `timelapse.py` (GIF/MP4) | **Conservar y Conectar con `intelligence/`** | Se complementa en `src/cadflow_mcp/intelligence/` con OCR/lectura documental con citas, RAG normativo local, `cad_sketch_to_plan`, `cad_scan_to_bim` (RANSAC), Space Planning, enrutado A*, nesting 2D y `Plan Checker`. |
| `src/cadflow_mcp/ui/*` | Consola FastAPI + WebSocket de 4 paneles (`8080`) | **Reescribir / Expandir a Studio OS (`8765`)** | Pasa de visor de 4 tarjetas a **Sistema Operativo del Estudio** en `127.0.0.1:8765` con 15 vistas navegables, visor 2D/3D (SVG + WebGL), constructor visual de workflows por nodos, bandeja de aprobaciones firmadas, selector de 28 modos profesionales, i18n `es/en/gl`, paleta `Ctrl+K` y WCAG 2.2 AA. |
| `docs/assets/ai_*.jpg` | 2 imágenes conceptuales estáticas generadas externamente | **Reemplazar en Flujo Principal** | Regla 0.5: todas las imágenes oficiales del repositorio deben ser resultados reales, deterministas y reproducibles generados por `scripts/generate_readme_assets.py` desde el propio motor y Playwright. Se eliminan dependencias de imágenes no reproducibles. |
| `src/cadflow_mcp/optimizer/`, `modes/`, `roles/`, `automation/`, `bridges/`, `cloud/`, `rulepacks/`, `presets/`, `exporters/`, `sdk/`, `i18n/` | No existían en v1.0 | **Crear desde Cero (F1–F8)** | Núcleo diferencial de v5.0 Ultimate: ahorro medido de tokens (batch + delta + perfiles perezosos), 28 modos por profesión, 3 roles académicos/profesionales, motor declarativo de automatización con 60+ workflows YAML, conectores cloud/oficina con contrato y SDK de plugins. |

---

## 2. Garantías de Calidad y Honestidad de Verificación

1. **Cero inflación de estado:** Todo backend, bridge o conector cloud que requiera software propietario no instalado en el entorno de ejecución (`AutoCAD`, `Revit`, `Civil 3D`, `Inventor`, `SolidWorks`, `APS Cloud` sin credenciales reales) se clasifica estrictamente como `contract-tested` (cuando cuenta con adaptador completo + suite de pruebas contra fixtures/contratos) o `experimental`, y jamás como `verified`.
2. **Puertas de calidad por fase:** `ruff check .`, `mypy src` y `pytest --cov` actúan como barrera bloqueante en cada fase.
3. **Aviso profesional obligatorio:** Todos los informes, memorias, cálculos, la interfaz `CADFlow Studio UI` y los `README` (`es`, `en`, `gl`) incluyen la cláusula expresa de que los resultados constituyen ayudas técnicas de predimensionado/automatización y que la responsabilidad legal corresponde al técnico competente firmante.
