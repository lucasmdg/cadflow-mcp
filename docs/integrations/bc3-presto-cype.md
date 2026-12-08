# Integración: FIEBDC-3 (.bc3) + Excel Formulas + Facturae v3.2.2

- **ID de servicio:** `fiebdc_bc3_xlsx`
- **Familia:** `office_pm`
- **Mecanismo de conexión:** `python_native`
- **Nivel de verificación honesto:** **`verified`**
- **Capacidades declaradas:** `bom:bc3`, `bom:xlsx`, `billing:facturae`
- **Puerto Bridge / Hint de detección:** `nativo`

## Estado y Criterio de Verificación

Verified round-trip BC3 budget exchange for Presto/Arquímedes/CYPE, dynamic XLSX, and Facturae XML.

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
uv run cadflow verify
```

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
