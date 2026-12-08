# Modo 01: Alumno (Tutor Guiado FP / Universidad) (`alumno`)

![Resultado real del modo alumno](../assets/modes/alumno.png)

- **Título (EN):** Student (Guided CAD Tutor)
- **Grupo:** `formacion`
- **Tono del asistente:** `didactic`
- **Presupuesto de catálogo:** `491` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["alumno"], stack=False)
```

## Herramientas Prioritarias del Modo (11)

`cad_2d_polygon_reg`, `cad_2d_ellipse_poly`, `cad_2d_chamfer_box`, `cad_2d_fillet_box`, `cad_2d_revcloud_box`, `cad_2d_wipeout_frame`, `cad_2d_mleader_note`, `cad_2d_dim_chain_x`, `cad_lay_sheet_a3_iso`, `qa_preflight_iso128`, `qa_closed_rooms_chk`

## Workflows Declarativos Recomendados

`wf_06_student_precheck`, `wf_13_student_guided_sheet`, `wf_14_student_self_practice`

## 5 Prompts Profesionales Listos para Copiar

1. `Revisa mi plano antes de entregar sin hacerme el ejercicio (nivel de pista 1).`
2. `Crea una plantilla académica A3 normalizada ISO 13567 para prácticas de delineación.`
3. `Explícame paso a paso cómo está construido este plano y qué significa cada capa.`
4. `Genera un ejercicio práctico intermedio de estructuras con solución oculta.`
5. `¿Por qué no debo dejar entidades dibujadas en la capa '0'?`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
