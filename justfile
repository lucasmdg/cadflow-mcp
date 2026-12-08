set windows-shell := ["powershell.exe", "-NoLogo", "-Command"]

default:
    @just --list

install:
    uv sync --extra all

lint:
    uv run ruff check .
    uv run mypy src

test:
    uv run pytest -v --cov=cadflow_mcp --cov-report=term-missing

assets:
    uv run python scripts/generate_readme_assets.py --full

assets-quick:
    uv run python scripts/generate_readme_assets.py --quick

verify:
    uv run cadflow doctor
    uv run cadflow verify
    uv run cadflow bench
    uv run cadflow mcp-inspect

docs:
    uv run python scripts/generate_docs.py
    uv run mkdocs build --strict

ui:
    uv run cadflow ui

dod: lint test assets verify docs
