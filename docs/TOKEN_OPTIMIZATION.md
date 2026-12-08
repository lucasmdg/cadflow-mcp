# Optimización Extrema de Tokens y Latencia

![Benchmark reproducible de ahorro de tokens](assets/benchmarks/token_savings_benchmark.png)

Los servidores MCP tradicionales para CAD exponen cientos de herramientas planas y devuelven volcados JSON crudos de cada entidad, agotando la ventana de contexto y multiplicando la latencia. CADFlow MCP v5.0.0 reduce el consumo total en un **96.37 % medido** (`137,496` → `4,997` tokens en 5 escenarios reproducibles).

## 7 Técnicas Implementadas

1. **`cad_batch_execute` (1–500 operaciones atómicas):** Variables encadenadas `$step_N.entity_id`, bucles declarativos `foreach`, condicionales `when`, `dry_run` y rollback completo si falla un paso.
2. **`cad_inspect_summary(max_tokens=600)`:** Resumen topológico acotado por presupuesto estricto de tokens con paginación y filtro por capa/bbox.
3. **`cad_delta_diff(since_hash)`:** Devuelve únicamente IDs creados, modificados o eliminados desde el último `state_hash` SHA-256.
4. **`--profile lazy` (< 1.400 tokens):** Publica solo 11 meta-herramientas (`cad_search_tools`, `cad_describe_tool`, `cad_invoke_tool`, `cad_batch_execute`, `cad_inspect_summary`, etc.).
5. **Presets declarativos (`cad_apply_preset`):** Macros completas (vivienda 80 m², edificio ICT, unifilar REBT 12 circuitos, rack 19" 42U) en una sola llamada.
6. **Planificador sin round-trips (`cad_plan`):** Previsualiza el grafo de `CadOp` antes de mutar el plano.
7. **Caché semántica por `state_hash`:** Evita recalcular resúmenes o auditorías si el modelo no ha cambiado.

## Cómo Reproducir el Benchmark

```bash
uv run cadflow bench
```
