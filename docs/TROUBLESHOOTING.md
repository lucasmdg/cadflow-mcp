# Resolución de Problemas (`TROUBLESHOOTING.md`)

| Síntoma | Causa Probable | Solución |
| :--- | :--- | :--- |
| `RPC_E_CALL_REJECTED` en Windows COM | AutoCAD tiene un diálogo modal o comando activo en línea de comandos. | Pulsa `ESC` dos veces en AutoCAD; `com_backend` reintenta automáticamente con *exponential backoff*. |
| El cliente MCP tarda o consume muchos tokens al iniciar | Perfil completo cargado en un modelo local con contexto pequeño. | Usa `--profile lazy` en los argumentos de `cadflow serve`. |
| Puerto `8765` ocupado al abrir Studio UI | Otra instancia previa de `cadflow ui` sigue activa. | Pasa `--port 8770` a `cadflow ui` o cierra el proceso anterior. |
| Subida a APS Cloud rechazada con `PermissionError` | Falta consentimiento explícito de subida a la nube. | Pasa `consent=True` únicamente tras confirmar con el usuario que el archivo puede salir de la máquina local. |
