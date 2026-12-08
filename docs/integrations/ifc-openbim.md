# Integración: Headless OpenBIM IFC (2x3 / 4 / 4x3) + IDS + Clash

- **ID de servicio:** `headless_ifc_bim`
- **Familia:** `headless`
- **Mecanismo de conexión:** `python_native`
- **Nivel de verificación honesto:** **`verified`**
- **Capacidades declaradas:** `bim`, `export:ifc`, `validate:ids`, `clash:2.5d`, `export:bcf`
- **Puerto Bridge / Hint de detección:** `nativo`

## Estado y Criterio de Verificación

ISO-10303-21 IFC writer/parser, IDS compliance validator, Shapely clash engine, and BCF 2.1.

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
uv run cadflow verify
```

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
