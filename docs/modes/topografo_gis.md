# Modo 14: Topógrafo / Especialista GIS y Catastro (`topografo_gis`)

![Resultado real del modo topografo_gis](../assets/modes/topografo_gis.png)

- **Título (EN):** Land Surveyor, GIS & Cadastral Specialist
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `435` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["topografo_gis"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`civ_topo_contour_map`, `civ_crs_utm30_to_wgs84`, `civ_cogo_stakeout_pts`, `civ_geojson_export`, `civ_parcel_subdivision`, `civ_slope_gradient_chk`, `civ_earthwork_prismoid`, `prj_metadata_cadastral`, `doc_acta_replanteo`, `cad_2d_scale_bar`

## Workflows Declarativos Recomendados

`wf_07_survey_csv_to_earthwork`, `wf_33_cadastral_gis_parcel_report`, `wf_34_scan_to_bim_floorplan`

## 5 Prompts Profesionales Listos para Copiar

1. `Transforma coordenadas de replanteo ETRS89 UTM Huso 30N (EPSG:25830) a WGS84 y GeoJSON.`
2. `Procesa nube de puntos / levantamiento para generar curvas de nivel y tabla COGO.`
3. `Ejecuta Scan-to-BIM RANSAC sobre nube de puntos interior y mide desviación.`
4. `Subdivide parcela urbana verificando frente mínimo y genera Acta de Replanteo.`
5. `Consulta parcela INSPIRE de Catastro y superpón linderos sobre el plano DXF.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
