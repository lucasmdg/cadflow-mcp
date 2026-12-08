# syntax=docker/dockerfile:1.7
FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 curl \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv

WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE NOTICE ./
COPY src ./src
COPY rulepacks ./rulepacks
COPY presets ./presets
COPY workflows ./workflows
COPY modes ./modes
COPY plugins ./plugins
COPY bridges_src ./bridges_src

RUN uv sync --frozen --no-dev --extra ui --extra bim --extra gis --extra 3d --extra intelligence --extra automation

RUN useradd --create-home --uid 10001 cadflow && chown -R cadflow:cadflow /app
USER cadflow

EXPOSE 8765 8766
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8765/health || exit 1

CMD ["uv", "run", "--no-sync", "cadflow", "ui", "--host", "0.0.0.0", "--port", "8765"]
