# Integración: Headless 2.5D CAM & Sheet Nesting (RS-274 G-code)

- **ID de servicio:** `headless_cam_gcode`
- **Familia:** `headless`
- **Mecanismo de conexión:** `python_native`
- **Nivel de verificación honesto:** **`verified`**
- **Capacidades declaradas:** `cam`, `nesting:2d`, `export:gcode`
- **Puerto Bridge / Hint de detección:** `nativo`

## Estado y Criterio de Verificación

RS-274 G-code post-processor for CNC milling/laser and 2D bin-packing sheet nesting.

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
uv run cadflow verify
```

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
