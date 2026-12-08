# Integración: PTC Onshape (REST FeatureScript & Part Studio API)

- **ID de servicio:** `onshape_cloud`
- **Familia:** `commercial_cad`
- **Mecanismo de conexión:** `cloud_rest`
- **Nivel de verificación honesto:** **`contract-tested`**
- **Capacidades declaradas:** `solid3d`, `export:step`, `export:stl`
- **Puerto Bridge / Hint de detección:** `CADFLOW_ONSHAPE_KEY`

## Estado y Criterio de Verificación

Conector integrado en BackendRegistry con degradación elegante automática al motor headless verificado cuando el binario externo no está presente.

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
uv run pytest tests/test_bridges_cloud_intelligence_security.py -v
```

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
