# Modo 03: Opositor / Examen Técnico Cronometrado (`opositor_examen`)

![Resultado real del modo opositor_examen](../assets/modes/opositor_examen.png)

- **Título (EN):** Civil-Service & Timed CAD Exam Candidate
- **Grupo:** `formacion`
- **Tono del asistente:** `didactic`
- **Presupuesto de catálogo:** `448` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`, `es_cte_sua_si`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["opositor_examen"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`cad_2d_polygon_reg`, `cad_2d_ellipse_poly`, `cad_2d_chamfer_box`, `cad_2d_fillet_box`, `cad_2d_revcloud_box`, `cad_2d_wipeout_frame`, `cad_lay_sheet_a3_iso`, `mec_gear_spur_iso53`, `str_truss_pratt_roof`, `qa_health_score_100`

## Workflows Declarativos Recomendados

`wf_17_timed_exam_simulation`, `wf_06_student_precheck`, `wf_15_exam_variants_antipiracy`

## 5 Prompts Profesionales Listos para Copiar

1. `Genera un supuesto práctico oficial de oposición de delineación de 90 minutos con autoevaluación.`
2. `Simula un examen de instalaciones MEP y puntúa mi entrega sobre 10.`
3. `Verifica tiempos, precisión de cotas y limpieza ISO 128 de mi supuesto.`
4. `Crea un ejercicio avanzado de vistas ortogonales europeas y chavetero DIN 6885.`
5. `Muestra dónde perdí puntos respecto a la capa oculta X-SOLU.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
