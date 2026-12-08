# Modo 12: Ingeniero Estructural (FEM, Acero EN 10365 y Hormigón) (`ingeniero_estructural`)

![Resultado real del modo ingeniero_estructural](../assets/modes/ingeniero_estructural.png)

- **Título (EN):** Structural Engineer (FEM, Steel & Reinforced Concrete)
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `normative_auditor`
- **Presupuesto de catálogo:** `521` tokens medidos (límite estricto: `2900` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["ingeniero_estructural"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`str_fem_beam_euler`, `str_beam_sls_l300`, `str_beam_cantilever`, `str_column_rc_axial`, `str_footing_isolated`, `str_footing_strip`, `str_truss_pratt_roof`, `str_truss_warren_span`, `str_truss_howe_timber`, `str_steel_ipe300_sec`, `str_steel_heb260_sec`, `doc_anexo_estructuras`

## Workflows Declarativos Recomendados

`wf_30_structural_fem_and_footings`, `wf_31_steel_portal_industrial`, `wf_04_plans_to_bc3_budget`

## 5 Prompts Profesionales Listos para Copiar

1. `Ejecuta simulación FEM Euler-Bernoulli de viga de 10 m con cargas puntuales y dibuja V(x), M(x) y flecha.`
2. `Predimensiona pilares HA-25 y genera plano de planta + sección A-A de zapata aislada B500S.`
3. `Compara cerchas Pratt, Warren y Howe de 18 m de luz con tabla de barras.`
4. `Dibuja secciones laminadas IPE 300 y HEB 260 con inercias y módulos resistentes.`
5. `Genera el Anexo Justificativo de Predimensionado Estructural con aviso técnico.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
