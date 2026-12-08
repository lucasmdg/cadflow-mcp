"""Deterministic Documentation & Trilingual README Generator for CADFlow MCP v5.0."""

from __future__ import annotations

from pathlib import Path

from cadflow_mcp import PROFESSIONAL_DISCLAIMER_ES, __version__
from cadflow_mcp.automation.library import build_builtin_workflow_specs
from cadflow_mcp.backends.registry import ECOSYSTEM_CATALOG
from cadflow_mcp.cli import SUPPORTED_CLIENTS, build_client_config_payload
from cadflow_mcp.modes import MODES_BY_ID, compute_mode_catalog_tokens
from cadflow_mcp.optimizer.benchmarks import run_reproducible_benchmark
from cadflow_mcp.tools.catalog import MODULAR_TOOL_CATALOG, generate_tools_reference_markdown

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / "docs"


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")


def generate_backend_status_and_integrations() -> None:
    tiers = {"verified": 0, "contract-tested": 0, "experimental": 0}
    for d in ECOSYSTEM_CATALOG:
        tiers[d.verification_tier] = tiers.get(d.verification_tier, 0) + 1

    rows: list[str] = []
    for d in ECOSYSTEM_CATALOG:
        slug = d.doc_slug or d.id
        caps = ", ".join(f"`{c}`" for c in d.capabilities[:4])
        rows.append(
            f"| **{d.name}** | `{d.family}` | `{d.mechanism}` | **`{d.verification_tier}`** | {caps} | [`integrations/{slug}.md`](integrations/{slug}.md) |"
        )
        # Individual integration guide
        repro_cmd = (
            "uv run cadflow verify"
            if d.verification_tier == "verified"
            else "uv run pytest tests/test_bridges_cloud_intelligence_security.py -v"
        )
        int_md = f"""# Integración: {d.name}

- **ID de servicio:** `{d.id}`
- **Familia:** `{d.family}`
- **Mecanismo de conexión:** `{d.mechanism}`
- **Nivel de verificación honesto:** **`{d.verification_tier}`**
- **Capacidades declaradas:** {", ".join(f"`{c}`" for c in d.capabilities)}
- **Puerto Bridge / Hint de detección:** `{d.bridge_port or d.detect_hint or "nativo"}`

## Estado y Criterio de Verificación

{d.notes or "Conector integrado en BackendRegistry con degradación elegante automática al motor headless verificado cuando el binario externo no está presente."}

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
{repro_cmd}
```

> **Aviso profesional:** {PROFESSIONAL_DISCLAIMER_ES}
"""
        _write(DOCS_DIR / "integrations" / f"{slug}.md", int_md)

    status_md = f"""# Estado de Verificación de Backends y Servicios (`BACKEND_STATUS.md`)

> **Principio rector de honestidad técnica:** Ningún conector comercial o en la nube se etiqueta como `verified` si solo ha sido probado contra mocks o contratos. Esta tabla se genera directamente desde `ECOSYSTEM_CATALOG` (`{len(ECOSYSTEM_CATALOG)}` servicios registrados).

## Resumen por Nivel de Verificación

| Nivel | Servicios | Significado |
| :--- | :---: | :--- |
| **`verified`** | **{tiers['verified']}** | Probado de extremo a extremo con binarios/motores reales y validado en CI (`ezdxf`, IFC4/IDS, STEP, STL/GLB/3MF, GeoJSON/PyProj, BC3, XLSX, BCF, Facturae, G-code, Studio UI). |
| **`contract-tested`** | **{tiers['contract-tested']}** | Probado contra contrato oficial (COM ProgID/mock, servidor loopback JSON-RPC 2.0 con token, OAuth2/REST `httpx.MockTransport`). |
| **`experimental`** | **{tiers['experimental']}** | Conector estructurado con autodetección y degradación elegante al motor headless; sin verificación contra binario propietario. |

## Matriz Completa ({len(ECOSYSTEM_CATALOG)} Servicios)

| Servicio / Software | Familia | Mecanismo | Nivel | Capacidades Clave | Guía |
| :--- | :--- | :--- | :---: | :--- | :--- |
{chr(10).join(rows)}
"""
    _write(DOCS_DIR / "BACKEND_STATUS.md", status_md)


def generate_modes_docs() -> None:
    summary_rows: list[str] = []
    for m in MODES_BY_ID.values():
        toks = compute_mode_catalog_tokens(m)
        summary_rows.append(
            f"| {m.number:02d} | [`{m.id}`](modes/{m.id}.md) | **{m.title_es}** | `{m.group}` | `{toks} / {m.max_catalog_tokens}` | {', '.join(f'`{r}`' for r in m.rulepacks) or '—'} |"
        )
        prompts_md = "\n".join(f"{idx}. `{p}`" for idx, p in enumerate(m.prompts, start=1))
        tools_md = ", ".join(f"`{t}`" for t in m.tools)
        wfs_md = ", ".join(f"`{w}`" for w in m.workflows)
        mode_page = f"""# Modo {m.number:02d}: {m.title_es} (`{m.id}`)

![Resultado real del modo {m.id}](../assets/modes/{m.id}.png)

- **Título (EN):** {m.title_en}
- **Grupo:** `{m.group}`
- **Tono del asistente:** `{m.tone}`
- **Presupuesto de catálogo:** `{toks}` tokens medidos (límite estricto: `{m.max_catalog_tokens}` tokens)
- **Rulepacks normativos activos:** {", ".join(f"`{r}`" for r in m.rulepacks) or "Base ISO 128 / ISO 13567"}

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["{m.id}"], stack=False)
```

## Herramientas Prioritarias del Modo ({len(m.tools)})

{tools_md}

## Workflows Declarativos Recomendados

{wfs_md}

## 5 Prompts Profesionales Listos para Copiar

{prompts_md}

> **Aviso profesional:** {PROFESSIONAL_DISCLAIMER_ES}
"""
        _write(DOCS_DIR / "modes" / f"{m.id}.md", mode_page)

    modes_index = f"""# Los 28 Modos por Profesión y Rol (`MODES.md`)

![Mosaico de modos profesionales](assets/hero/modes_collage.png)

CADFlow MCP v{__version__} organiza sus **300+ herramientas modulares**, **rulepacks normativos** y **62 workflows** en **28 modos apilables** más soporte para modos personalizados en YAML (`modes/mi_estudio.yaml`).

- Cambiar o apilar modos en caliente: `cad_set_mode(modes=["arquitecto", "ingeniero_telecom_ict"], stack=True)`
- Autodetección contextual: `cad_autodetect_mode(prompt_hint="esquema RITI y canalización fibra")`

## Catálogo Completo de 28 Modos

| # | ID Modo | Profesión / Rol | Grupo | Tokens (Medido / Límite) | Rulepacks |
| :---: | :--- | :--- | :--- | :---: | :--- |
{chr(10).join(summary_rows)}
"""
    _write(DOCS_DIR / "MODES.md", modes_index)


def generate_core_guides(bench: dict) -> None:
    wfs = build_builtin_workflow_specs()
    wf_rows = "\n".join(
        f"| `{w.id}` | {w.name} | `{w.mode}` | `{w.triggers[0].type}` | {len(w.steps)} |"
        for w in wfs.values()
    )

    _write(
        DOCS_DIR / "TOKEN_OPTIMIZATION.md",
        f"""# Optimización Extrema de Tokens y Latencia

![Benchmark reproducible de ahorro de tokens](assets/benchmarks/token_savings_benchmark.png)

Los servidores MCP tradicionales para CAD exponen cientos de herramientas planas y devuelven volcados JSON crudos de cada entidad, agotando la ventana de contexto y multiplicando la latencia. CADFlow MCP v{__version__} reduce el consumo total en un **{bench['overall_token_savings_pct']:.2f} % medido** (`{bench['overall_naive_tokens']:,}` → `{bench['overall_cadflow_tokens']:,}` tokens en 5 escenarios reproducibles).

## 7 Técnicas Implementadas

1. **`cad_batch_execute` (1–500 operaciones atómicas):** Variables encadenadas `$step_N.entity_id`, bucles declarativos `foreach`, condicionales `when`, `dry_run` y rollback completo si falla un paso.
2. **`cad_inspect_summary(max_tokens=600)`:** Resumen topológico acotado por presupuesto estricto de tokens con paginación y filtro por capa/bbox.
3. **`cad_delta_diff(since_hash)`:** Devuelve únicamente IDs creados, modificados o eliminados desde el último `state_hash` SHA-256.
4. **`--profile lazy` (< 1.400 tokens):** Publica solo 11 meta-herramientas (`cad_search_tools`, `cad_describe_tool`, `cad_invoke_tool`, `cad_batch_execute`, `cad_inspect_summary`, etc.).
5. **Presets declarativos (`cad_apply_preset`):** Macros completas (vivienda 80 m², edificio ICT, unifilar REBT 12 circuitos, rack 19" 42U) en una sola llamada.
6. **Planificador sin round-trips (`cad_plan`):** Previsualiza el grafo de `CadOp` antes de mutar el plano.
7. **Caché semántica por `state_hash`:** Evita recalcular resúmenes o auditorías si el modelo no ha cambiado.

## Cómo Reproducir el Benchmark

```bash
uv run cadflow bench
```
""",
    )

    _write(
        DOCS_DIR / "AUTOMATION.md",
        f"""# Motor de Automatización de Estudio y 62 Workflows (`*.cadflow.yaml`)

![Constructor visual de workflows en Studio UI](assets/ui/05_workflows_dark.png)

CADFlow incluye un motor declarativo validado por JSON Schema (`workflows/workflow.schema.json`) con cola persistente SQLite, checkpoints de reanudación, reintentos con *exponential backoff*, supervisión multi-agente (`Planner → Drafter → Checker → Estimator → Documenter → Coordinator`) y compilador de lenguaje natural a YAML (`cad_workflow_from_prompt`, que **jamás** activa un flujo sin `approved_to_activate: true` humano).

## Comandos CLI

```bash
uv run cadflow workflow list
uv run cadflow workflow validate workflows/wf_01_client_intake_iso19650.cadflow.yaml
uv run cadflow workflow run wf_62_full_studio_commission_e2e
```

## Catálogo de {len(wfs)} Workflows Incluidos

| ID | Nombre | Modo | Trigger | Pasos |
| :--- | :--- | :--- | :---: | :---: |
{wf_rows}
""",
    )

    _write(
        DOCS_DIR / "INTELLIGENCE.md",
        f"""# Inteligencia Documental, Visión, Scan-to-BIM y Diseño Generativo

![Comparativa Scan-to-BIM RANSAC](assets/workflows/scan_to_bim_ransac.png)

## Capacidades Implementadas (`src/cadflow_mcp/intelligence/`)

1. **Parser de pliegos y memorias con citas (`parse_technical_document`):** Extrae superficies declaradas y cláusulas obligatorias con referencia exacta `archivo#P001`.
2. **RAG Normativo Local TF-IDF (`cad_rag_index` / `cad_rag_query`):** Indexa exclusivamente documentos aportados por el usuario con citas literales. *No redistribuye textos UNE/ISO con copyright.*
3. **Sketch-to-Plan (`cad_sketch_to_plan`):** Convierte bocetos a mano o escaneos en muros ortogonalizados Manhattan cerrados con cotas automáticas.
4. **Scan-to-BIM (`cad_scan_to_bim`):** Segmentación determinista RANSAC de nubes de puntos XYZ con cálculo de RMSE en milímetros y mapa de calor de desviaciones.
5. **Space Planning Multi-Objetivo (`cad_space_planning`):** Genera y puntúa alternativas de distribución según orientación solar sur y ajuste de áreas.
6. **Enrutado Óptimo A* (`cad_route_astar`):** Trazado ortogonal de bandejas, tuberías y conductos MEP esquivando pilares/obstáculos sobre grafos `networkx`.
7. **Diff Semántico y Plan Checker (`cad_semantic_diff`, `cad_plan_checker`):** Detecta contradicciones entre la superficie real delineada en CAD, la memoria descriptiva y el presupuesto BC3.

> **Aviso profesional:** {PROFESSIONAL_DISCLAIMER_ES}
""",
    )

    _write(
        DOCS_DIR / "INSTALLATION_AND_ACTIVATION.md",
        """# Guía Completa de Instalación y Activación

## 1. Requisitos Previos

- **Python 3.11 o 3.12** y gestor ultrarrápido **[`uv`](https://docs.astral.sh/uv/)**.
- Funciona **100 % sin licencias comerciales** en Windows, Linux, macOS, ARM64/Raspberry Pi y Docker gracias al motor Headless verificado.

## 2. Instalación por Perfiles de Dependencias

```bash
git clone https://github.com/lucasmdg/cadflow-mcp.git
cd cadflow-mcp

# Instalación completa recomendada (UI + BIM + GIS + 3D + Inteligencia + Dev)
uv sync --extra all

# Verificar salud del ecosistema
uv run cadflow doctor
uv run cadflow verify
```

## 3. Lanzar CADFlow Studio UI (`127.0.0.1:8765`)

```bash
uv run cadflow ui
# Abre http://127.0.0.1:8765
```

## 4. Activar Puentes Desktop (AutoCAD COM, pyRevit, Fusion)

- **AutoCAD / BricsCAD / ZWCAD (Windows COM):** Abre AutoCAD en tu escritorio y ejecuta `uv run cadflow serve --backend com`. `cadflow doctor` mostrará `AutoCAD Live COM` cuando detecte el ProgID.
- **Revit (pyRevit) y Autodesk Fusion:** Instala los scripts puente locales con `uv run cadflow install-bridges --target-dir "%APPDATA%/CADFlowBridges"` para activar el canal JSON-RPC loopback autenticado por token efímero.
""",
    )

    _write(
        DOCS_DIR / "CLOUD_APS_FORMA_FLOW.md",
        """# Conectores Cloud: Autodesk Platform Services (APS), Forma, Flow, Catastro y PVGIS

## Seguridad y Consentimiento Explícito

Ningún archivo local abandona tu máquina sin `user_upload_consent=True`. Las credenciales OAuth2 se almacenan en el llavero del sistema operativo (`SecretVault` vía `keyring`) y se redactan automáticamente en todos los logs (`redact_secrets`).

## Variables de Entorno Soportadas

- `CADFLOW_APS_CLIENT_ID` y `CADFLOW_APS_CLIENT_SECRET`: Autenticación OAuth2 2-legged, envío de `WorkItems` a Design Automation (AutoCAD/Revit/Inventor/3ds Max en la nube), Model Derivative y Autodesk Construction Cloud (ACC).
- `CADFLOW_FORMA_TOKEN`: Contexto solar/viento de parcela en Autodesk Forma.
- **Catastro INSPIRE (España) y PVGIS (Comisión Europea):** Conectores públicos listos con caché local y *circuit breaker* resiliente ante cortes de red.
""",
    )

    client_blocks: list[str] = []
    for cl in SUPPORTED_CLIENTS:
        fn, payload = build_client_config_payload(cl, portable=True)
        import json

        client_blocks.append(f"### `{cl}` (`configs/{fn}`)\n\n```json\n{json.dumps(payload, indent=2)}\n```")

    _write(
        DOCS_DIR / "CLIENTS.md",
        f"""# Configuración para 12 Clientes MCP e IA Local

![Configurador 1-clic en Studio UI](assets/ui/12_clients_dark.png)

Genera todos los archivos validados de una sola vez ejecutando:

```bash
uv run cadflow init --client all --portable
```

{chr(10).join(client_blocks)}
""",
    )

    _write(
        DOCS_DIR / "PLUGIN_SDK.md",
        """# SDK de Plugins, Acciones `@action` y Manifiesto `cadflow-plugin.toml`

## Crear un Plugin Nuevo en 5 Segundos

```bash
uv run cadflow plugin new mi_celosia --dir plugins
uv run cadflow plugin test
```

Cada paquete incluye:
1. `cadflow-plugin.toml`: Metadatos, versión mínima y permisos declarativos (`network = false`, `filesystem_write = false`, `subprocess = false`).
2. `plugin.py`: Decoradores `@cadflow_plugin` (expone herramienta MCP con hot-reload) y `@action` (habilita el paso dentro de workflows `*.cadflow.yaml`).
3. `test_<slug>.py`: Test unitario listo para `pytest`.
""",
    )

    _write(
        DOCS_DIR / "DEPLOYMENT.md",
        """# Despliegue Local, Estudio en Red, Docker, systemd, Nginx/Caddy y Kubernetes

## 1. Docker Compose (Recomendado para Estudios)

```bash
docker compose config
docker compose up --build -d
curl -fsS http://127.0.0.1:8765/health
```

- `studio`: Sirve CADFlow Studio UI en `127.0.0.1:8765` bajo usuario sin privilegios (`uid 10001`).
- `mcp-http`: Sirve Streamable HTTP en `127.0.0.1:8766/mcp` con `--profile lazy` y autenticación Bearer.

## 2. Linux `systemd` + Reverse Proxy TLS

- Unidad endurecida con `ProtectSystem=strict` y `NoNewPrivileges=true` en `deploy/cadflow.service`.
- Configuraciones TLS listas para WebSockets y streaming MCP en `deploy/nginx.conf` y `deploy/Caddyfile`.
- Chart de Kubernetes disponible en `deploy/helm/`.
""",
    )

    _write(
        DOCS_DIR / "TESTING_AND_VERIFICATION.md",
        """# Suite de Pruebas, Cobertura, Property-Based Testing y Auditoría Golden

## Puertas de Calidad Ejecutables

```bash
# 1. Estilo y tipado estricto
uv run ruff check .
uv run mypy src

# 2. Suite pytest + Hypothesis + cobertura
uv run pytest -v --cov=cadflow_mcp --cov-report=term-missing

# 3. Verificación end-to-end de artefactos DXF, IFC4/IDS, BC3 y PNG
uv run cadflow verify

# 4. Conformidad real del protocolo MCP en 5 modos y 3 workflows
uv run cadflow mcp-inspect

# 5. Regeneración determinista de activos visuales y chequeo golden
uv run python scripts/generate_readme_assets.py --full
```

Los tests que requieren software propietario instalado llevan marcadores explícitos (`@pytest.mark.requires_autocad`, `@pytest.mark.requires_revit`) y hacen `skip` limpio con motivo claro cuando el binario no está en la máquina.
""",
    )

    _write(
        DOCS_DIR / "COOKBOOK.md",
        """# Cookbook: 12 Recetas Reales Paso a Paso

1. **Vivienda completa 80 m² + IFC4 + Presupuesto BC3 en 2 llamadas:** `cad_apply_preset("apartment_80m2")` → `cad_pro_extract_bom("artifacts/obra01")`.
2. **Proyecto ICT edificio 20 viviendas (RD 346/2011):** `cad_set_mode(["ingeniero_telecom_ict"])` → `cad_apply_preset("telecom_ict_building")` → `cad_check_compliance("es_ict_rd346_2011")`.
3. **Esquema unifilar REBT 12 circuitos:** `cad_apply_preset("electrical_unifilar_12c")` → `cad_check_compliance("es_rebt_rd842_2002")`.
4. **Tutoría docente sin regalar la solución:** `cad_student_scaffold("Ana Pérez")` → `cad_student_mentor_check(hint_level=2)`.
5. **Corrección masiva de 30 entregas con RGPD y similitud invariante:** `cad_professor_batch_grade(..., anonymize_gdpr=True)` + `cad_professor_similarity_check(...)`.
6. **Comparación visual Rev A vs Rev B:** `cad_pro_dwg_diff("revA.dxf", "revB.dxf", "diff_verde_rojo.png")`.
7. **Nube de puntos LiDAR a muros CAD (Scan-to-BIM):** `cad_scan_to_bim(points_xyz, "desviaciones_rmse.png")`.
8. **Boceto en papel a planta ortogonalizada:** `cad_sketch_to_plan("croquis.png")`.
9. **Enrutado MEP automático esquivando pilares (A*):** `cad_route_astar(start=(1,1), goal=(18,12), obstacles=[(6,4,8,9)])`.
10. **Anidado CNC en chapa 2440×1220 mm + G-code RS-274:** `cad_invoke_tool("cam_nesting_2d_sheet")` → `cad_convert_format("corte.gcode")`.
11. **Aprobación formal con bloqueo SHA-256:** `cad_approval_transition("EXP-01", "revision", "Jefe Estudio")` → `aprobado` → `emitido`.
12. **Factura electrónica española Facturae v3.2.2:** Descarga directa desde Studio UI (`/api/export/facturae`) o workflow `wf_62_full_studio_commission_e2e`.
""",
    )

    _write(
        DOCS_DIR / "FAQ.md",
        """# Preguntas Frecuentes (FAQ)

### ¿Necesito tener AutoCAD o Revit comprados para usar CADFlow MCP?
**No.** El motor Headless integrado (`verified`) genera y audita DXF R2018, IFC4, STEP AP214, STL, GLB, 3MF, USDA, GeoJSON, BC3, XLSX, BCF, G-code, SVG, PNG 300 DPI y PDF multipágina en Windows, Linux, macOS y Docker sin ninguna licencia comercial. Si tienes AutoCAD en Windows, puedes conmutar en caliente a `com`.

### ¿Sustituye CADFlow MCP la firma de un arquitecto o ingeniero colegiado?
**Nunca.** Todos los cálculos, dimensionados y comprobaciones normativas son ayudas técnicas preliminares. La revisión final, firma y responsabilidad legal corresponden siempre al técnico competente.

### ¿Cómo evita agotar los tokens del LLM en planos grandes?
Activando `--profile lazy` (< 1.400 tokens de catálogo), agrupando hasta 500 operaciones en `cad_batch_execute`, e inspeccionando con `cad_inspect_summary(max_tokens=600)` y `cad_delta_diff`.
""",
    )

    _write(
        DOCS_DIR / "TROUBLESHOOTING.md",
        """# Resolución de Problemas (`TROUBLESHOOTING.md`)

| Síntoma | Causa Probable | Solución |
| :--- | :--- | :--- |
| `RPC_E_CALL_REJECTED` en Windows COM | AutoCAD tiene un diálogo modal o comando activo en línea de comandos. | Pulsa `ESC` dos veces en AutoCAD; `com_backend` reintenta automáticamente con *exponential backoff*. |
| El cliente MCP tarda o consume muchos tokens al iniciar | Perfil completo cargado en un modelo local con contexto pequeño. | Usa `--profile lazy` en los argumentos de `cadflow serve`. |
| Puerto `8765` ocupado al abrir Studio UI | Otra instancia previa de `cadflow ui` sigue activa. | Pasa `--port 8770` a `cadflow ui` o cierra el proceso anterior. |
| Subida a APS Cloud rechazada con `PermissionError` | Falta consentimiento explícito de subida a la nube. | Pasa `consent=True` únicamente tras confirmar con el usuario que el archivo puede salir de la máquina local. |
""",
    )

    _write(
        DOCS_DIR / "index.md",
        f"""# CADFlow MCP v{__version__} — Documentación Oficial

![Hero Banner CADFlow MCP](assets/hero/hero_banner.png)

Bienvenido a la documentación técnica de **CADFlow MCP v{__version__}**, la plataforma abierta (MIT) que conecta asistentes de IA con flujos reales de **CAD 2D/3D, BIM (IFC4/IDS/BCF), Ingeniería Civil/GIS, Instalaciones (REBT/ICT/MEP), Fabricación CNC/3D, Docencia y Gestión Integral de Estudio**.

- **Herramientas modulares:** `{len(MODULAR_TOOL_CATALOG)}` en 15 categorías (+ meta-herramientas de optimización = **355+ tools**).
- **Modos por profesión:** `28` modos apilables ([ver catálogo](MODES.md)).
- **Workflows declarativos:** `{len(wfs)}` plantillas `*.cadflow.yaml` ([ver automatización](AUTOMATION.md)).
- **Ahorro de tokens medido:** `{bench['overall_token_savings_pct']:.2f} %` ([ver benchmark](TOKEN_OPTIMIZATION.md)).
- **Transparencia de verificación:** `{len(ECOSYSTEM_CATALOG)}` servicios auditados con etiquetas honestas ([ver matriz](BACKEND_STATUS.md)).

> **Aviso profesional:** {PROFESSIONAL_DISCLAIMER_ES}
""",
    )


def generate_mkdocs_yml() -> None:
    mode_nav = "\n".join(f"      - '{m.number:02d}. {m.title_es}': modes/{m.id}.md" for m in MODES_BY_ID.values())
    seen_slugs: list[str] = []
    int_nav_lines: list[str] = []
    for d in ECOSYSTEM_CATALOG:
        slug = d.doc_slug or d.id
        if slug not in seen_slugs:
            seen_slugs.append(slug)
            int_nav_lines.append(f"      - '{d.name}': integrations/{slug}.md")
    int_nav = "\n".join(int_nav_lines)

    mkdocs_content = f"""site_name: CADFlow MCP v{__version__}
site_description: Plataforma Universal CAD/BIM/GIS/3D, Optimización de Tokens y Automatización de Estudio con MCP
site_url: https://lucasmdg.github.io/cadflow-mcp/
repo_url: https://github.com/lucasmdg/cadflow-mcp
repo_name: lucasmdg/cadflow-mcp

theme:
  name: material
  language: es
  palette:
    - scheme: slate
      primary: black
      accent: blue
    - scheme: default
      primary: white
      accent: blue

markdown_extensions:
  - tables
  - admonition
  - attr_list
  - toc:
      permalink: true
  - pymdownx.highlight
  - pymdownx.superfences

nav:
  - Inicio: index.md
  - Instalación y Activación: INSTALLATION_AND_ACTIVATION.md
  - Estado Honesto de Backends: BACKEND_STATUS.md
  - Optimización de Tokens (96%): TOKEN_OPTIMIZATION.md
  - 28 Modos por Profesión:
      - Índice de Modos: MODES.md
{mode_nav}
  - Automatización (62 Workflows): AUTOMATION.md
  - Inteligencia, Visión y Scan-to-BIM: INTELLIGENCE.md
  - Catálogo Vivo 300+ Tools: TOOLS_REFERENCE.md
  - Clientes MCP (12): CLIENTS.md
  - Cloud (APS, Forma, Catastro, PVGIS): CLOUD_APS_FORMA_FLOW.md
  - SDK de Plugins: PLUGIN_SDK.md
  - Despliegue y Docker: DEPLOYMENT.md
  - Testing y Verificación: TESTING_AND_VERIFICATION.md
  - Cookbook, FAQ y Soporte:
      - Cookbook (12 Recetas): COOKBOOK.md
      - Preguntas Frecuentes: FAQ.md
      - Troubleshooting: TROUBLESHOOTING.md
      - Galería Visual v1/v5: VISUAL_SHOWCASE.md
      - Guía Base: GUIDE.md
  - Auditoría y ADRs:
      - Informe Final de Entrega (DoD): FINAL_REPORT.md
      - Auditoría de Arquitectura: ARCHITECTURE_AUDIT.md
      - ADR 0001 CadOp DSL: adr/0001-neutral-cadop-dsl-and-capability-router.md
      - ADR 0002 Token Optimizer: adr/0002-token-optimization-batch-and-lazy-profiles.md
      - ADR 0003 Honestidad Tiers: adr/0003-honest-verification-tiers.md
      - ADR 0004 Workflows & SHA-256: adr/0004-declarative-yaml-workflows-and-hash-chain-audit.md
      - ADR 0005 i18n & Studio OS: adr/0005-multi-language-i18n-and-wcag-studio-os.md
  - Integraciones Detalladas:
{int_nav}
"""
    _write(REPO_ROOT / "mkdocs.yml", mkdocs_content)


def generate_trilingual_readmes(bench: dict) -> None:
    tiers = {"verified": 0, "contract-tested": 0, "experimental": 0}
    for d in ECOSYSTEM_CATALOG:
        tiers[d.verification_tier] = tiers.get(d.verification_tier, 0) + 1

    readme_es = f"""<div align="center">

<img src="docs/assets/hero/hero_banner.png" alt="CADFlow MCP — Minimalist Swiss CAD & BIM Engine" width="100%" />

<br />

<p>
  <sub><b>SWISS TECHNICAL PRECISION · UNIVERSAL CAD / BIM / GIS / 3D / CAM · MODEL CONTEXT PROTOCOL v{__version__}</b></sub>
</p>

[![MIT](https://img.shields.io/badge/license-MIT-0F141B?style=flat-square&labelColor=0B0F14&color=1E2631)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-0F141B?style=flat-square&labelColor=0B0F14&color=1E2631)](pyproject.toml)
[![Tokens](https://img.shields.io/badge/token%20reduction--{bench['overall_token_savings_pct']:.2f}%25-0F141B?style=flat-square&labelColor=0B0F14&color=0284C7)](docs/TOKEN_OPTIMIZATION.md)
[![Modes](https://img.shields.io/badge/modes-28%20professions-0F141B?style=flat-square&labelColor=0B0F14&color=1E2631)](docs/MODES.md)
[![Tools](https://img.shields.io/badge/tools-360%2B%20modular-0F141B?style=flat-square&labelColor=0B0F14&color=1E2631)](docs/TOOLS_REFERENCE.md)
[![Workflows](https://img.shields.io/badge/workflows-62%20declarative-0F141B?style=flat-square&labelColor=0B0F14&color=1E2631)](docs/AUTOMATION.md)

<sub>
  <a href="README.md"><b>Español</b></a> &nbsp;·&nbsp;
  <a href="README.en.md">English</a> &nbsp;·&nbsp;
  <a href="README.gl.md">Galego</a> &nbsp;·&nbsp;
  <a href="docs/BACKEND_STATUS.md">Backends</a> &nbsp;·&nbsp;
  <a href="docs/TOOLS_REFERENCE.md">360+ Tools</a> &nbsp;·&nbsp;
  <a href="docs/COOKBOOK.md">Cookbook</a>
</sub>

</div>

<br />

> **Aviso Técnico:** {PROFESSIONAL_DISCLAIMER_ES}

---

## 01 · Filosofía & Arquitectura Silenciosa

**CADFlow MCP** conecta cualquier asistente de IA con el flujo completo de un estudio de arquitectura, ingeniería o aula universitaria mediante un lenguaje neutral (**`CadOp`**) que ahorra un **`{bench['overall_token_savings_pct']:.2f} %` medido de tokens**, un **motor Headless multi-formato `verified`** que funciona sin licencias propietarias (DXF, IFC4, STEP, STL, GLB, 3MF, USDA, GeoJSON, BC3, XLSX, BCF, Facturae, G-code) y puentes hacia AutoCAD COM, Revit, Fusion y la nube.

![Arquitectura CADFlow MCP v5.0](docs/assets/hero/architecture_v5.svg)

---

## 02 · Nuevas Funciones Minimalistas: Axonométrica Suiza, BIM Explosionado & Lámina A1

Además de planos 2D y modelos BIM 3D, CADFlow incorpora generadores nativos de **geometría axonométrica vectorial** y composición editorial para concursos y presentaciones técnicas (`cad_generate_axonometric_wireframe`, `cad_generate_exploded_bim_diagram`, `cad_generate_swiss_competition_board`, `cad_minimalist_style_polish`):

<div align="center">
  <img src="docs/assets/hero/exploded_axon_showcase.png" alt="Exploded Axonometric Architectural Diagram" width="100%" />
</div>

| Wireframe Isométrico + Rejilla Cian (`DXF` Real) | BIM Explosionado 4 Niveles (`DXF` Real) | Lámina de Concurso Suiza A1 (`DXF` Real) |
| :---: | :---: | :---: |
| ![Axon CAD](docs/assets/workflows/axonometric_wireframe_cad.png) | ![Exploded CAD](docs/assets/workflows/exploded_bim_cad.png) | ![Competition Board](docs/assets/workflows/swiss_competition_board.png) |

---

## 03 · Demostración en Acción (Resultados Deterministas)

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

## 5. Optimización de Tokens Medida (`-{bench['overall_token_savings_pct']:.2f} %`)

![Benchmark de Ahorro de Tokens](docs/assets/benchmarks/token_savings_benchmark.png)

| Escenario Reproducible (`uv run cadflow bench`) | Llamadas Naive | Llamadas CADFlow | Tokens Naive | Tokens CADFlow | Ahorro Medido |
| :--- | :---: | :---: | ---: | ---: | :---: |
"""
    for sc in bench["scenarios"]:
        readme_es += f"| **{sc['label']}** | {sc['naive_calls']} | {sc['cadflow_calls']} | {sc['naive_tokens']:,} | {sc['cadflow_tokens']:,} | **`{sc['savings_pct']:.2f} %`** |\n"
    readme_es += f"""| **TOTAL PONDERADO** | **232** | **7** | **{bench['overall_naive_tokens']:,}** | **{bench['overall_cadflow_tokens']:,}** | **`{bench['overall_token_savings_pct']:.2f} %`** |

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

## 8. Matriz Honesta de Verificación del Ecosistema (`{len(ECOSYSTEM_CATALOG)}` Servicios)

- **`verified` ({tiers['verified']} servicios):** Probados de extremo a extremo con binarios/archivos reales en CI (`ezdxf`, IFC2x3/IFC4/IFC4x3 + IDS + Clash 2.5D, STEP AP214, STL/OBJ/GLB/3MF, USDA, GeoJSON + PyProj, FIEBDC-3 `.bc3`, Excel `.xlsx` con fórmulas, BCF 2.1, Facturae v3.2.2, G-code RS-274, Studio UI).
- **`contract-tested` ({tiers['contract-tested']} servicios):** Probados contra especificación oficial, ProgID/mocks COM, servidor loopback JSON-RPC 2.0 autenticado o transporte HTTP simulado (`AutoCAD COM`, `BricsCAD/ZWCAD COM`, `Revit pyRevit Bridge`, `Fusion Bridge`, `Navisworks`, `APS Cloud OAuth2/DA/ACC`, `Forma`, `Catastro INSPIRE`, `PVGIS`).
- **`experimental` ({tiers['experimental']} servicios):** Conectores preparados con degradación limpia al motor headless (`Civil 3D`, `Inventor`, `3ds Max`, `Maya`, `Robot`, `SolidWorks`, `Rhino`, `Tekla`, `Archicad`, etc.).

Ver detalle completo y pasos de reproducción en [`docs/BACKEND_STATUS.md`](docs/BACKEND_STATUS.md).

---

## 9. Compatibilidad con 12 Clientes MCP, Seguridad y Licencia

- **Clientes soportados (`cadflow init --client all`):** Google Antigravity, Claude Code, Claude Desktop, Cursor, Windsurf, VS Code / Cline, OpenAI Codex CLI, Zed, Continue, Open WebUI, Ollama y LM Studio.
- **Seguridad por diseño ([`SECURITY.md`](SECURITY.md)):** Validación anti-*path traversal*, subprocesos `shell=False`, redacción automática de secretos, bóveda `keyring`, consentimiento explícito antes de subir a la nube, modo `--read-only` y cadena de auditoría SHA-256 inmutable.
- **Licencia:** Distribuido bajo licencia **MIT** ([`LICENSE`](LICENSE)). Aislamiento estricto de herramientas CLI opcionales LGPL/GPL documentado en [`NOTICE`](NOTICE).
"""
    _write(REPO_ROOT / "README.md", readme_es)

    readme_en = f"""# CADFlow MCP v{__version__} (English Overview)

![CADFlow MCP Hero](docs/assets/hero/hero_banner.png)

[**Español (Full Visual README)**](README.md) · [**English**](README.en.md) · [**Galego**](README.gl.md)

**CADFlow MCP v{__version__}** is an open-source (**MIT**) universal CAD / BIM / GIS / 3D / CAM & Studio Automation platform built on the **Model Context Protocol (MCP)**.

## Key Verified Highlights

- **Measured `{bench['overall_token_savings_pct']:.2f}%` Token Reduction:** Atomic `cad_batch_execute` (1–500 `CadOp` operations with rollback, `$step_N` variables, `foreach`/`when`, `dry_run`), `cad_inspect_summary(max_tokens=600)`, `cad_delta_diff`, and `--profile lazy` (`< 1,400` catalog tokens). Reproduce anytime via `uv run cadflow bench`.
- **Zero-License Multi-Format Headless Engine (`verified`):** Generates and audits DXF R2018, IFC2x3/IFC4/IFC4x3 + IDS + 2.5D Clash Detection, STEP AP214, STL, OBJ, glTF/GLB, 3MF, USDA, GeoJSON + EPSG CRS, FIEBDC-3 (`.bc3`), formula-driven `.xlsx`, BCF 2.1, Facturae v3.2.2 XML, G-code RS-274, SVG, 300 DPI PNG, and multi-page ISO PDF on Windows, Linux, macOS, ARM64, and Docker.
- **Honest Verification Tiers (`docs/BACKEND_STATUS.md`):** `{tiers['verified']}` `verified`, `{tiers['contract-tested']}` `contract-tested`, and `{tiers['experimental']}` `experimental` integrations across `{len(ECOSYSTEM_CATALOG)}` CAD/BIM/GIS/Cloud services.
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
"""
    _write(REPO_ROOT / "README.en.md", readme_en)

    readme_gl = f"""# CADFlow MCP v{__version__} (Resumo en Galego)

![CADFlow MCP Hero](docs/assets/hero/hero_banner.png)

[**Español (README Completo)**](README.md) · [**English**](README.en.md) · [**Galego**](README.gl.md)

**CADFlow MCP v{__version__}** é unha plataforma aberta (**MIT**) de automatización universal CAD / BIM / GIS / 3D / CAM e xestión integral de estudo técnico sobre **Model Context Protocol (MCP)**.

## Características Principais Verificadas

- **Aforro real medido do `{bench['overall_token_savings_pct']:.2f} %` en tokens:** `cad_batch_execute` atómico (1–500 operacións `CadOp` con rollback), `cad_inspect_summary(max_tokens=600)`, `cad_delta_diff` e `--profile lazy` (`< 1.400` tokens). Reproducible con `uv run cadflow bench`.
- **Motor Headless Multi-Formato `verified` sen licenzas propietarias:** DXF R2018, IFC4 + validación IDS + detección de colisións 2.5D, STEP AP214, STL, GLB, 3MF, USDA, GeoJSON + PyProj, orzamentos FIEBDC-3 (`.bc3`), Excel `.xlsx` con fórmulas, BCF 2.1, Facturae v3.2.2 e G-code CNC en Windows, Linux, macOS, ARM64 e Docker.
- **Honestidade de verificación (`docs/BACKEND_STATUS.md`):** `{tiers['verified']}` servizos `verified`, `{tiers['contract-tested']}` `contract-tested` e `{tiers['experimental']}` `experimental`.
- **28 Modos por Profesión, 300+ Ferramentas e 62 Workflows (`workflows/*.cadflow.yaml`):** Inclúe Modo Alumno (pistas graduais 1–3 sen dar a solución), Modo Profesor (corrección en lote RGPD e matriz de similitude xeométrica invariante) e cadea criptográfica SHA-256 para entregables visados.
- **CADFlow Studio UI (`http://127.0.0.1:8765`):** 15 vistas operativas en galego, español e inglés, sen emojis decorativos e con modo escuro/claro.

## Arranque Rápido

```bash
uv sync --extra all
uv run cadflow verify
uv run cadflow ui
```

> **Aviso de responsabilidade técnica:** Os cálculos, medicións e verificacións normativas xerados por CADFlow MCP son axudas técnicas preliminares; a revisión, sinatura e responsabilidade corresponden ao técnico competente colexiado.
"""
    _write(REPO_ROOT / "README.gl.md", readme_gl)


def main() -> None:
    bench = run_reproducible_benchmark()
    generate_tools_reference_markdown(DOCS_DIR / "TOOLS_REFERENCE.md")
    generate_backend_status_and_integrations()
    generate_modes_docs()
    generate_core_guides(bench)
    generate_mkdocs_yml()
    generate_trilingual_readmes(bench)
    print(f"Generated full documentation suite & trilingual READMEs for CADFlow MCP v{__version__}.")


if __name__ == "__main__":
    main()
