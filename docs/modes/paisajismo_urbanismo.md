# Modo 21: Paisajismo, Espacio Público y Planeamiento Urbano (`paisajismo_urbanismo`)

![Resultado real del modo paisajismo_urbanismo](../assets/modes/paisajismo_urbanismo.png)

- **Título (EN):** Landscape Architecture & Urban Design
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `430` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `es_cte_sua_si`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["paisajismo_urbanismo"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`civ_topo_contour_map`, `civ_green_zone_irri`, `civ_streetlight_grid`, `civ_parking_lot_pmr`, `civ_parcel_subdivision`, `civ_urban_setback_chk`, `viz_sunpath_40n`, `viz_solar_shadow_ray`, `viz_slatted_bench`, `doc_ficha_urbanistica`

## Workflows Declarativos Recomendados

`wf_43_urban_masterplan_and_solar`, `wf_21_solar_bioclimatic_study`, `wf_04_plans_to_bc3_budget`

## 5 Prompts Profesionales Listos para Copiar

1. `Diseña parque urbano sobre topografía real con red de riego, alumbrado LED y bancos paramétricos.`
2. `Verifica retranqueos, ocupación y edificabilidad generando la Ficha Urbanística.`
3. `Estudia sombras de solsticio de invierno mediante carta solar estereográfica.`
4. `Integra aparcamiento perimetral accesible PMR e itinerarios peatonales <=6%.`
5. `Exporta cartografía del ámbito urbano a GeoJSON WGS84 y presupuesto BC3.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
