# Integración: Autodesk AutoCAD (+ Arch/Electrical/MEP/Mech/Map 3D/Plant 3D)

- **ID de servicio:** `autocad_com`
- **Familia:** `autodesk`
- **Mecanismo de conexión:** `win32_com`
- **Nivel de verificación honesto:** **`contract-tested`**
- **Capacidades declaradas:** `draw2d`, `solid3d`, `autolisp`, `export:dxf`, `export:dwg`
- **Puerto Bridge / Hint de detección:** `AutoCAD.Application`

## Estado y Criterio de Verificación

Win32 STA COM + VT_ARRAY|VT_R8 + RPC_E_CALL_REJECTED backoff + batch REGENMODE guard. Tested against COM contract mocks.

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
uv run pytest tests/test_bridges_cloud_intelligence_security.py -v
```

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
