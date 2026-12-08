# Integración: Autodesk Civil 3D (TIN, Alignments, Profiles, Corridors)

- **ID de servicio:** `civil3d_com`
- **Familia:** `autodesk`
- **Mecanismo de conexión:** `win32_com`
- **Nivel de verificación honesto:** **`contract-tested`**
- **Capacidades declaradas:** `civil`, `draw2d`, `tin`, `alignments`
- **Puerto Bridge / Hint de detección:** `AeccXUiLand.AeccApplication`

## Estado y Criterio de Verificación

COM contract adapter + headless TIN/contour fallback.

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
uv run pytest tests/test_bridges_cloud_intelligence_security.py -v
```

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
