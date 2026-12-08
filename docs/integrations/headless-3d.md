# Integración: Headless 3D Solid/Mesh (Trimesh STL/OBJ/glTF/3MF/STEP/USD)

- **ID de servicio:** `headless_mesh_3d`
- **Familia:** `headless`
- **Mecanismo de conexión:** `python_native`
- **Nivel de verificación honesto:** **`verified`**
- **Capacidades declaradas:** `solid3d`, `export:stl`, `export:obj`, `export:gltf`, `export:3mf`, `export:step`, `export:usd`
- **Puerto Bridge / Hint de detección:** `nativo`

## Estado y Criterio de Verificación

Watertight 3D triangle mesh, STEP AP214, 3MF archive, and Omniverse USDA scene exporter.

- **`verified`**: Ejecutado y auditado de extremo a extremo en este entorno con archivos reales.
- **`contract-tested`**: Validado contra la especificación oficial, esquema JSON-RPC o transporte HTTP simulado (`httpx.MockTransport` / `LoopbackBridgeContractServer`), sin requerir licencia comercial instalada en CI.
- **`experimental`**: Adaptador implementado con degradación limpia al motor headless; pendiente de validación con binario comercial en host dedicado.

## Cómo Probar y Activar

```bash
uv run cadflow doctor
uv run cadflow verify
```

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
