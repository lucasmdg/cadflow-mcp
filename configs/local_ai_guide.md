# Guía de Integración con IA en Local (Ollama, LM Studio, OpenWebUI, vLLM y LocalAI)

**CADFlow MCP** soporta de forma nativa los protocolos **`Streamable HTTP`** (`/mcp`) y **`SSE`** (`/sse`) con autenticación opcional por **Bearer Token** y control de **CORS**, permitiendo conectar modelos LLM locales sin enviar planos ni datos confidenciales de ingeniería a la nube.

---

## 1. Levantar CADFlow MCP en modo HTTP / SSE + Studio UI

Ejecuta en tu terminal:

```bash
# Modo Streamable HTTP (recomendado para OpenWebUI, LM Studio 0.3.17+, agentes MCP modernos)
uv run cadflow serve --transport streamable-http --host 127.0.0.1 --port 8765 --api-key cadflow-local-token --ui --ui-port 8080

# Alternativa Modo SSE clásico
uv run cadflow serve --transport sse --host 127.0.0.1 --port 8765 --api-key cadflow-local-token --ui --ui-port 8080
```

- **Endpoint Streamable HTTP:** `http://127.0.0.1:8765/mcp`
- **Endpoint SSE:** `http://127.0.0.1:8765/sse`
- **CADFlow Studio UI (Tiempo Real):** `http://127.0.0.1:8080`

---

## 2. Modelos Locales Recomendados (Tool-Calling Preciso)

Para cálculos estructurales, generación paramétrica y encadenamiento limpio de herramientas CAD recomendamos modelos con soporte sólido de *function calling*:

| Motor Local | Modelo Recomendado | VRAM Aprox. | Fortaleza en CADFlow |
| :--- | :--- | :--- | :--- |
| **Ollama** | `qwen2.5-coder:32b` o `qwen2.5:14b` | 10–20 GB | Excelente precisión en coordenadas, JSON y AutoLISP |
| **LM Studio** | `Mistral-Small-24B-Instruct` | 16 GB | Muy rápido encadenando capas, muros y cotas |
| **vLLM / LocalAI** | `Llama-3.3-70B-Instruct` | 40+ GB | Razonamiento arquitectónico y normativo completo |

---

## 3. Conexión por Cliente Local

### A. OpenWebUI
1. Abre **Admin Panel -> Settings -> Tools / External MCP Servers**.
2. Añade un nuevo servidor MCP (`Streamable HTTP`):
   - **URL:** `http://127.0.0.1:8765/mcp`
   - **Auth / Bearer Token:** `cadflow-local-token`
3. Activa las tools en cualquier chat con tu modelo de **Ollama**.

### B. LM Studio (Soporte Nativo MCP `mcp.json`)
Edita el archivo `mcp.json` de LM Studio y añade:

```json
{
  "mcpServers": {
    "cadflow-mcp": {
      "url": "http://127.0.0.1:8765/mcp",
      "headers": {
        "Authorization": "Bearer cadflow-local-token"
      }
    }
  }
}
```

### C. Ollama + Puente MCP CLI (`mcphost` / `ollmcp`)
```bash
ollama pull qwen2.5-coder:14b
uv run cadflow init --client ollama
```
Usa el archivo generado `configs/ollama_bridge.json` o conecta directamente por `stdio` con `ollmcp`:
```bash
ollmcp --model qwen2.5-coder:14b --servers-json configs/claude_code_mcp.json
```

### D. vLLM / LocalAI
Arranca `vLLM` con `--enable-auto-tool-choice --tool-call-parser hermes` y conéctalo al endpoint `http://127.0.0.1:8765/mcp` desde tu orquestador OpenAI-compatible.
