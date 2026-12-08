# Integración: Headless Universal DXF / Shapely Engine

- **ID de servicio:** `headless_dxf`
- **Familia:** `headless`
- **Mecanismo de conexión:** `python_native`
- **Nivel de verificación honesto:** **`verified`**
- **Capacidades declaradas:** `draw2d`, `solid3d`, `bim`, `civil`, `gis`, `cam`, `render`, `export:dxf`, `export:svg`, `export:png`, `export:pdf`
- **Puerto Bridge / Hint de detección:** `nativo`

## Estado y Criterio de Verificación

ezdxf R2018 + Shapely 2.x + Matplotlib 300 DPI vector engine.

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
uv run cadflow verify
```

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
