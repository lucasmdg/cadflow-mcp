# Modo 07: Arquitecto Proyectista (CTE, Soleamiento y Memorias) (`arquitecto`)

![Resultado real del modo arquitecto](../assets/modes/arquitecto.png)

- **Título (EN):** Lead Architect (Floorplans, Building Codes & Solar)
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `517` tokens medidos (límite estricto: `3000` tokens)
- **Rulepacks normativos activos:** `es_cte_sua_si`, `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["arquitecto"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`bim_wall_ext_cavity`, `bim_wall_int_gypsum`, `bim_wall_shear_rc`, `bim_wall_curtain_glz`, `bim_door_accessible`, `bim_door_fire_ei60`, `bim_window_double_glz`, `bim_stair_u_blondel`, `bim_ramp_accessible_sua`, `viz_sunpath_40n`, `doc_cte_memoria_desc`, `bud_export_fiebdc_bc3`

## Workflows Declarativos Recomendados

`wf_04_plans_to_bc3_budget`, `wf_20_architectural_cte_audit`, `wf_21_solar_bioclimatic_study`

## 5 Prompts Profesionales Listos para Copiar

1. `Diseña planta de vivienda de 95 m², verifica giros Ø1,50m CTE DB-SUA y recorrido DB-SI.`
2. `Traza la carta solar estereográfica a 42.8°N y evalúa orientación óptima de huecos.`
3. `Genera cuadro de superficies útiles/construidas, presupuesto BC3 y Memoria CTE.`
4. `Calcula escalera en U verificando la Ley de Blondel y dibújala acotada.`
5. `Ejecuta el Plan Checker comparando superficies del plano frente a la memoria.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
