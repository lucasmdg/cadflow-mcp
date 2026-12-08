# Modo 02: Profesor (Rúbricas, Corrección Masiva y Anti-Plagio) (`profesor`)

![Resultado real del modo profesor](../assets/modes/profesor.png)

- **Título (EN):** Professor (Batch Grading & Forensic Similarity)
- **Grupo:** `formacion`
- **Tono del asistente:** `didactic`
- **Presupuesto de catálogo:** `476` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["profesor"], stack=False)
```

## Herramientas Prioritarias del Modo (11)

`qa_export_bcf21_zip`, `qa_rulepack_cte_sua`, `qa_markup_pin_cad`, `qa_preflight_iso128`, `qa_health_score_100`, `qa_xref_bind_check`, `qa_text_legibility`, `qa_dim_associativity`, `cad_lay_sheet_a3_iso`, `bud_export_xlsx_formulas`, `doc_acta_recepcion`

## Workflows Declarativos Recomendados

`wf_06_classroom_batch_grade`, `wf_15_exam_variants_antipiracy`, `wf_16_forensic_similarity_audit`

## 5 Prompts Profesionales Listos para Copiar

1. `Corrige las 30 entregas de la carpeta 'entregas/' aplicando la rúbrica oficial y genera acta XLSX anonimizada RGPD.`
2. `Ejecuta el análisis forense de similitud geométrica y genera el mapa de calor de indicios.`
3. `Genera 15 variantes parametrizadas de examen de engranajes ISO 53 con capa X-SOLU bloqueada.`
4. `Construye una rúbrica ponderada sobre 10 puntos a partir de este enunciado PDF.`
5. `Exporta los planos corregidos con la capa AUDIT_ERRORS resaltando las faltas de acotación.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
