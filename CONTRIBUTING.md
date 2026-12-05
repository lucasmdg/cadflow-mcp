# Protocolo de Contribución — CADFlow MCP

> **AVISO LEGAL IMPORTANTE:** `cadflow-mcp` se distribuye bajo una **Licencia Propietaria de Código Visible (*All Rights Reserved*)**. **No está permitido hacer forks libres, copiar el código para uso propio ni enviar Pull Requests sin autorización previa del autor.**

---

## Flujo Obligatorio de Aviso Previo (3 Pasos)

Si deseas proponer una mejora técnica, un nuevo generador paramétrico, un plugin o la corrección de un bug, **debes seguir estrictamente este orden**:

### Paso 1 — Aviso Previo Obligatorio (Issue de Propuesta)
Antes de clonar o crear cualquier rama/fork temporal:
1. Abre un **Issue** en este repositorio con el prefijo `[PROPUESTA]` en el título (o contacta directamente al autor titular del repositorio).
2. Describe de forma concisa:
   - Qué problema resuelve o qué herramienta mejora.
   - Qué módulos de `src/cadflow_mcp/` o `plugins/` se verían afectados.

### Paso 2 — Espera la Aprobación Explícita del Autor
- **No envíes código ni abras un Pull Request** hasta que el autor responda aprobando expresamente la propuesta en el Issue correspondiente.
- Los Pull Requests abiertos sin Issue previo aprobado serán cerrados automáticamente sin revisión.

### Paso 3 — Envío del Pull Request y Estándares de Calidad
Una vez recibida la aprobación escrita:
1. Asegúrate de mantener la estética y arquitectura **Swiss Technical Precision** del proyecto.
2. Verifica que el linter y el 100% de los tests pasen en local:
   ```bash
   uv run ruff check .
   uv run pytest -q
   ```
3. Completa íntegramente la plantilla `.github/PULL_REQUEST_TEMPLATE.md`, marcando la **casilla obligatoria de confirmación de aviso previo y cesión bajo `LICENSE`**.

---

## Titularidad de las Mejoras Aceptadas

Conforme a la cláusula 3.b de [`LICENSE`](../LICENSE), toda contribución aceptada e integrada pasa a formar parte exclusiva del proyecto original bajo la titularidad del autor y los mismos términos restrictivos de la licencia del repositorio.
