# Configuración para 12 Clientes MCP e IA Local

![Configurador 1-clic en Studio UI](assets/ui/12_clients_dark.png)

Genera todos los archivos validados de una sola vez ejecutando:

```bash
uv run cadflow init --client all --portable
```

### `antigravity` (`configs/antigravity_mcp.json`)

```json
{
  "mcpServers": {
    "cadflow-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        ".",
        "run",
        "cadflow",
        "serve",
        "--transport",
        "stdio",
        "--ui"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```
### `claude` (`configs/claude_code_mcp.json`)

```json
{
  "mcpServers": {
    "cadflow-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        ".",
        "run",
        "cadflow",
        "serve",
        "--transport",
        "stdio",
        "--ui"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```
### `claude-desktop` (`configs/claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "cadflow-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        ".",
        "run",
        "cadflow",
        "serve",
        "--transport",
        "stdio",
        "--ui"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```
### `cursor` (`configs/cursor_mcp.json`)

```json
{
  "mcpServers": {
    "cadflow-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        ".",
        "run",
        "cadflow",
        "serve",
        "--transport",
        "stdio",
        "--ui"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```
### `windsurf` (`configs/windsurf_mcp.json`)

```json
{
  "mcpServers": {
    "cadflow-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        ".",
        "run",
        "cadflow",
        "serve",
        "--transport",
        "stdio",
        "--ui"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```
### `vscode-cline` (`configs/vscode_cline_mcp.json`)

```json
{
  "mcpServers": {
    "cadflow-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        ".",
        "run",
        "cadflow",
        "serve",
        "--transport",
        "stdio",
        "--ui"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```
### `codex` (`configs/codex_mcp.json`)

```json
{
  "mcp_servers": {
    "cadflow-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        ".",
        "run",
        "cadflow-mcp"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```
### `zed` (`configs/zed_settings.json`)

```json
{
  "context_servers": {
    "cadflow-mcp": {
      "command": {
        "path": "uv",
        "args": [
          "--directory",
          ".",
          "run",
          "cadflow",
          "serve",
          "--transport",
          "stdio",
          "--ui"
        ],
        "env": {
          "PYTHONUTF8": "1"
        }
      }
    }
  }
}
```
### `continue` (`configs/continue_mcp.json`)

```json
{
  "mcpServers": {
    "cadflow-mcp": {
      "command": "uv",
      "args": [
        "--directory",
        ".",
        "run",
        "cadflow",
        "serve",
        "--transport",
        "stdio",
        "--ui"
      ],
      "env": {
        "PYTHONUTF8": "1"
      }
    }
  }
}
```
### `open-webui` (`configs/open_webui_mcp.json`)

```json
{
  "provider": "local-open-webui",
  "recommended_models": [
    "qwen2.5-coder:32b",
    "llama3.3:70b",
    "deepseek-r1:32b"
  ],
  "ollama_base_url": "http://127.0.0.1:11434/v1",
  "mcp_server": {
    "name": "cadflow-mcp",
    "transport": "streamable-http",
    "url": "http://127.0.0.1:8765/mcp",
    "sse_fallback_url": "http://127.0.0.1:8765/sse",
    "headers": {
      "Authorization": "Bearer cadflow-local-token"
    }
  }
}
```
### `ollama` (`configs/ollama_bridge.json`)

```json
{
  "provider": "local-ollama",
  "recommended_models": [
    "qwen2.5-coder:32b",
    "llama3.3:70b",
    "deepseek-r1:32b"
  ],
  "ollama_base_url": "http://127.0.0.1:11434/v1",
  "mcp_server": {
    "name": "cadflow-mcp",
    "transport": "streamable-http",
    "url": "http://127.0.0.1:8765/mcp",
    "sse_fallback_url": "http://127.0.0.1:8765/sse",
    "headers": {
      "Authorization": "Bearer cadflow-local-token"
    }
  }
}
```
### `lmstudio` (`configs/lmstudio_mcp.json`)

```json
{
  "provider": "local-lmstudio",
  "recommended_models": [
    "qwen2.5-coder:32b",
    "llama3.3:70b",
    "deepseek-r1:32b"
  ],
  "ollama_base_url": "http://127.0.0.1:11434/v1",
  "mcp_server": {
    "name": "cadflow-mcp",
    "transport": "streamable-http",
    "url": "http://127.0.0.1:8765/mcp",
    "sse_fallback_url": "http://127.0.0.1:8765/sse",
    "headers": {
      "Authorization": "Bearer cadflow-local-token"
    }
  }
}
```
