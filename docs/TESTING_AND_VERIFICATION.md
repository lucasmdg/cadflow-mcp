# Suite de Pruebas, Cobertura, Property-Based Testing y Auditoría Golden

## Puertas de Calidad Ejecutables

```bash
# 1. Estilo y tipado estricto
uv run ruff check .
uv run mypy src

# 2. Suite pytest + Hypothesis + cobertura
uv run pytest -v --cov=cadflow_mcp --cov-report=term-missing

# 3. Verificación end-to-end de artefactos DXF, IFC4/IDS, BC3 y PNG
uv run cadflow verify

# 4. Conformidad real del protocolo MCP en 5 modos y 3 workflows
uv run cadflow mcp-inspect

# 5. Regeneración determinista de activos visuales y chequeo golden
uv run python scripts/generate_readme_assets.py --full
```

Los tests que requieren software propietario instalado llevan marcadores explícitos (`@pytest.mark.requires_autocad`, `@pytest.mark.requires_revit`) y hacen `skip` limpio con motivo claro cuando el binario no está en la máquina.
