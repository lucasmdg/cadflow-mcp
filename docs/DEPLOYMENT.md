# Despliegue Local, Estudio en Red, Docker, systemd, Nginx/Caddy y Kubernetes

## 1. Docker Compose (Recomendado para Estudios)

```bash
docker compose config
docker compose up --build -d
curl -fsS http://127.0.0.1:8765/health
```

- `studio`: Sirve CADFlow Studio UI en `127.0.0.1:8765` bajo usuario sin privilegios (`uid 10001`).
- `mcp-http`: Sirve Streamable HTTP en `127.0.0.1:8766/mcp` con `--profile lazy` y autenticación Bearer.

## 2. Linux `systemd` + Reverse Proxy TLS

- Unidad endurecida con `ProtectSystem=strict` y `NoNewPrivileges=true` en `deploy/cadflow.service`.
- Configuraciones TLS listas para WebSockets y streaming MCP en `deploy/nginx.conf` y `deploy/Caddyfile`.
- Chart de Kubernetes disponible en `deploy/helm/`.
