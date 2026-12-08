# Modo 10: Ingeniero Eléctrico (BT/MT, REBT, Fotovoltaica y VE) (`ingeniero_electrico`)

![Resultado real del modo ingeniero_electrico](../assets/modes/ingeniero_electrico.png)

- **Título (EN):** Electrical Power, REBT, Solar PV & EV Engineer
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `normative_auditor`
- **Presupuesto de catálogo:** `516` tokens medidos (límite estricto: `2900` tokens)
- **Rulepacks normativos activos:** `es_rebt_rd842_2002`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["ingeniero_electrico"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`elec_rebt_c1_lighting`, `elec_rebt_c2_outlets`, `elec_rebt_c3_cooking`, `elec_rebt_c4_wet_app`, `elec_rebt_c5_bath_kit`, `elec_rebt_feeder_di`, `elec_rebt_ev_itc52`, `elec_icc_short_circuit`, `elec_earthing_picas`, `elec_lumen_une12464`, `elec_emergency_1h_lux`, `doc_rebt_mtd_memoria`

## Workflows Declarativos Recomendados

`wf_26_rebt_unifilar_and_mtd`, `wf_27_rooftop_pv_and_ev_study`, `wf_04_plans_to_bc3_budget`

## 5 Prompts Profesionales Listos para Copiar

1. `Traza esquema unifilar REBT de 12 circuitos con IGA, sobretensiones, diferenciales y PIAs.`
2. `Dimensiona sección Cu, caída de tensión <=3% y corriente de cortocircuito Icc.`
3. `Calcula instalación fotovoltaica en cubierta de 95 m² y circuito ITC-BT-52 de vehículo eléctrico.`
4. `Verifica resistencia de puesta a tierra con picas de cobre <=37 Ohm.`
5. `Redacta la Memoria Técnica de Diseño (MTD) eléctrica lista para tramitación.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
