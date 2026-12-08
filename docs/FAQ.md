# Preguntas Frecuentes (FAQ)

### ¿Necesito tener AutoCAD o Revit comprados para usar CADFlow MCP?
**No.** El motor Headless integrado (`verified`) genera y audita DXF R2018, IFC4, STEP AP214, STL, GLB, 3MF, USDA, GeoJSON, BC3, XLSX, BCF, G-code, SVG, PNG 300 DPI y PDF multipágina en Windows, Linux, macOS y Docker sin ninguna licencia comercial. Si tienes AutoCAD en Windows, puedes conmutar en caliente a `com`.

### ¿Sustituye CADFlow MCP la firma de un arquitecto o ingeniero colegiado?
**Nunca.** Todos los cálculos, dimensionados y comprobaciones normativas son ayudas técnicas preliminares. La revisión final, firma y responsabilidad legal corresponden siempre al técnico competente.

### ¿Cómo evita agotar los tokens del LLM en planos grandes?
Activando `--profile lazy` (< 1.400 tokens de catálogo), agrupando hasta 500 operaciones en `cad_batch_execute`, e inspeccionando con `cad_inspect_summary(max_tokens=600)` y `cad_delta_diff`.
