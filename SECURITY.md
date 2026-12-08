# Política de Seguridad

## Versiones soportadas

| Versión | Soporte de seguridad |
| :--- | :---: |
| 5.0.x | Sí |
| 4.x | Parches críticos hasta 2027-06 |
| < 4.0 | No |

## Cómo informar de una vulnerabilidad

**No abras un issue público.** Usa el formulario privado de GitHub
*Security → Report a vulnerability* en `lucasmdg/cadflow-mcp`.

Incluye: versión, sistema operativo, transporte MCP (`stdio`, `sse`,
`streamable-http`), pasos de reproducción y alcance estimado.

| Fase | Plazo objetivo |
| :--- | :--- |
| Acuse de recibo | 72 h |
| Evaluación y CVSS | 7 días |
| Parche o mitigación | 30 días (críticas: 7 días) |
| Divulgación coordinada | Tras publicar el parche |

## Modelo de amenazas y defensas implementadas

| Amenaza | Defensa en el código |
| :--- | :--- |
| Path traversal en exportaciones | `security.validate_safe_path()` contra la raíz del workspace |
| Inyección de comandos | `safe_run_subprocess()` con `shell=False` y lista blanca de binarios |
| Fuga de credenciales en logs | `redact_secrets()` (tokens APS, Bearer, claves API, emails) |
| Ejecución arbitraria de AutoLISP/scripts | `ScriptExecutionPolicy` con confirmación explícita |
| Subida de datos a la nube sin permiso | `CloudConnectorHub` exige `consent=True` por operación |
| Manipulación de entregables emitidos | Estado `emitido` bloqueado + `ImmutableAuditChain` SHA-256 |
| Exposición del servidor HTTP | Bind por defecto a `127.0.0.1`, Bearer opcional (`--api-key`) |
| Modo solo lectura | `cadflow serve --read-only` bloquea mutaciones de disco/nube |
| Plugins maliciosos | Manifiesto `cadflow-plugin.toml` con permisos declarativos |

## Secretos

Las credenciales se guardan en el llavero del sistema (`keyring`) mediante
`SecretVault`. Nunca se escriben en `configs/` ni en los logs.
