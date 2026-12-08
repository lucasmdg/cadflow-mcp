# Guía Completa de Instalación y Activación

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
