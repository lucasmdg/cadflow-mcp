# Modo 22: Ingeniería Agrícola, Regadío y Forestal (`agricola_forestal`)

![Resultado real del modo agricola_forestal](../assets/modes/agricola_forestal.png)

- **Título (EN):** Agricultural, Irrigation & Forestry Engineering
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `436` tokens medidos (límite estricto: `2700` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["agricola_forestal"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`civ_agricultural_plot`, `civ_topo_contour_map`, `civ_slope_gradient_chk`, `civ_crs_utm30_to_wgs84`, `civ_hydro_rational_q`, `civ_earthwork_prismoid`, `civ_geojson_export`, `mep_hs4_cold_water_dn`, `str_truss_howe_timber`, `elec_pv_rooftop_array`

## Workflows Declarativos Recomendados

`wf_44_agricultural_irrigation_gis`, `wf_07_survey_csv_to_earthwork`, `wf_27_rooftop_pv_and_ev_study`

## 5 Prompts Profesionales Listos para Copiar

1. `Delimita parcela agrícola georreferenciada UTM ETRS89, calcula superficie y pendiente media.`
2. `Dimensiona tubería principal de bombeo solar fotovoltaico para riego localizado.`
3. `Diseña estructura modular de invernadero / nave agrícola y exporta parcelario GeoJSON.`
4. `Estima escorrentía superficial de cuenca forestal mediante Método Racional.`
5. `Calcula movimiento de tierras para balsa de riego y caminos rurales.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
