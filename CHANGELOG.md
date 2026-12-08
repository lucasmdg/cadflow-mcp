# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [SemVer](https://semver.org/lang/es/).

## [5.0.0] — 2026-12-07

### Añadido
- **Núcleo**: `BaseCADBackend`, `BackendRegistry` con autodetección (COM, PATH, puertos, credenciales) y `CapabilityMatrix` de 45+ servicios con niveles `verified` / `contract-tested` / `experimental`.
- **DSL `CadOp`** (Pydantic v2) y `cad_batch_execute` atómico (1–500 ops, rollback, `$step_N`, `foreach`, `when`, `dry_run`).
- **Optimizador de tokens**: `cad_inspect_summary(max_tokens=600)`, `cad_delta_diff`, `cad_apply_preset`, `cad_plan`, caché por `state_hash`, perfiles `--profile lazy|core|student|professor|pro|bim|all`, `cadflow bench` (ahorro medido 96,36 %).
- **Formatos**: IFC2x3/IFC4/IFC4x3 + IDS + clash 2.5D, STEP AP214, STL/OBJ/GLB/3MF, USDA, GeoJSON+CRS, FIEBDC-3 (.bc3) con parser independiente, XLSX con fórmulas, BCF 2.1, Facturae 3.2.2, G-code RS-274.
- **300+ herramientas modulares** en 15 categorías y 300 símbolos normalizados.
- **28 modos por profesión** apilables con presupuesto de tokens y modos YAML personalizados.
- **Roles** Alumno (pistas 1–3), Profesor (corrección en lote, acta XLSX/CSV/MD, similitud invariante RGPD), Profesional (BOM, diff Rev A/B, aprobaciones con cadena SHA-256).
- **Motor de automatización**: 62 workflows `*.cadflow.yaml`, JSON Schema, reintentos, checkpoints, cola SQLite, pipeline multiagente, NL→YAML con `approved_to_activate: false`, grabador de macros.
- **Puentes** JSON-RPC loopback (pyRevit, Fusion) y **conectores cloud** (APS, Forma, Flow, Catastro INSPIRE, PVGIS) con circuit breaker y consentimiento explícito.
- **Inteligencia**: parser documental con citas, RAG normativo local TF-IDF, sketch-to-plan, scan-to-BIM RANSAC, space planning, router A*, diff semántico, plan checker.
- **CADFlow Studio UI** en `127.0.0.1:8765` con 15 vistas, `Ctrl/Cmd+K`, modo claro/oscuro, ES/EN/GL y endpoints REST.
- **CLI**: `serve`, `ui`, `init` (12 clientes), `doctor`, `verify`, `bench`, `mcp-inspect`, `workflow`, `plugin`, `preset`, `example`, `install-bridges`.
- Gobernanza OSS, Docker, systemd, Nginx, Caddy, Helm, MkDocs y galería de imágenes generada por script.

### Cambiado
- Licencia MIT confirmada; puerto por defecto de la UI pasa de 8080 a 8765.
- Imágenes del README: se eliminan las ilustraciones IA y se sustituyen por renders reales del motor.

## [1.0.0] — 2026-12-05
- Primera versión: backends COM/DXF, generadores paramétricos, calculadoras, visión y Studio UI básica.
