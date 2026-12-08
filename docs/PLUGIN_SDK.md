# SDK de Plugins, Acciones `@action` y Manifiesto `cadflow-plugin.toml`

## Crear un Plugin Nuevo en 5 Segundos

```bash
uv run cadflow plugin new mi_celosia --dir plugins
uv run cadflow plugin test
```

Cada paquete incluye:
1. `cadflow-plugin.toml`: Metadatos, versión mínima y permisos declarativos (`network = false`, `filesystem_write = false`, `subprocess = false`).
2. `plugin.py`: Decoradores `@cadflow_plugin` (expone herramienta MCP con hot-reload) y `@action` (habilita el paso dentro de workflows `*.cadflow.yaml`).
3. `test_<slug>.py`: Test unitario listo para `pytest`.
