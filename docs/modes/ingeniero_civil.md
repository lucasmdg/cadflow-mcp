# Modo 13: Ingeniero Civil / Caminos (Trazado, Tierras e Hidrología) (`ingeniero_civil`)

![Resultado real del modo ingeniero_civil](../assets/modes/ingeniero_civil.png)

- **Título (EN):** Civil & Infrastructure Engineer
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `523` tokens medidos (límite estricto: `2900` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["ingeniero_civil"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`civ_topo_contour_map`, `civ_crs_utm30_to_wgs84`, `civ_earthwork_prismoid`, `civ_hydro_rational_q`, `civ_parking_lot_pmr`, `civ_geojson_export`, `civ_road_alignment_hz`, `civ_profile_longit`, `civ_cross_section_typ`, `civ_cogo_stakeout_pts`, `civ_slope_gradient_chk`, `civ_sewer_manhole_run`

## Workflows Declarativos Recomendados

`wf_07_survey_csv_to_earthwork`, `wf_32_stormwater_drainage_net`, `wf_04_plans_to_bc3_budget`

## 5 Prompts Profesionales Listos para Copiar

1. `Genera topografía con curvas de nivel cada 0,5 m, explanación de plataforma y taludes.`
2. `Calcula cubicación de desmonte y terraplén por método prismoidal con esponjamiento.`
3. `Estima caudal punta pluvial por Método Racional y traza colector con pozos.`
4. `Traza eje en planta, perfil longitudinal y sección transversal tipo Norma 3.1-IC.`
5. `Diseña aparcamiento en superficie con plazas numeradas y reserva accesible PMR.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
