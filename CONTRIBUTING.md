# Guía de Contribución Open Source — CADFlow MCP

¡Gracias por tu interés en contribuir a **CADFlow MCP**! Este proyecto es **100% Open Source bajo Licencia MIT** y da la bienvenida a arquitectos, ingenieros, docentes y desarrolladores de todo el mundo.

---

## Formas de Contribuir

1. **Nuevos Plugins CAD (`plugins/`):** Añade generadores paramétricos con el decorador `@cadflow_plugin` (mobiliario, detalles constructivos, perfiles metálicos, simbología eléctrica/MEP).
2. **Calculadoras de Ingeniería (`src/cadflow_mcp/calculators/`):** Amplía verificaciones según Eurocódigos, CTE, NEC/IEC, ASHRAE o normativas locales.
3. **Mejoras en Backends y Visión:** Optimizaciones en `com_backend.py` (AutoCAD ActiveX), `dxf_backend.py` (`ezdxf`) o trazado con `OpenCV`.
4. **Ejemplos y Plantillas (`examples/`):** Comparte scripts reproducibles y flujos de trabajo reales.

---

## Flujo de Desarrollo Rápido

1. Haz **Fork** del repositorio y clona tu copia:
   ```bash
   git clone https://github.com/<TU_USUARIO>/cadflow-mcp.git
   cd cadflow-mcp
   uv sync --extra dev
   ```
2. Crea una rama descriptiva para tu mejora:
   ```bash
   git checkout -b feat/mi-generador-cad
   ```
3. Mantén la filosofía visual **Swiss Technical Precision** y verifica que el linter y la suite completa de tests pasen en verde:
   ```bash
   uv run ruff check src tests scripts plugins examples
   uv run pytest -v
   ```
4. Envía tu **Pull Request** hacia `main` describiendo la función añadida e incluyendo, si genera geometría, una captura renderizada con `cadflow render`.

---

## Licencia

Al contribuir a **CADFlow MCP**, aceptas que tus aportaciones se distribuyan bajo la misma [**Licencia MIT**](LICENSE) del proyecto.
