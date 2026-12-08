# Modo 05: BIM Manager (ISO 19650, IDS, Clash y BCF) (`bim_manager`)

![Resultado real del modo bim_manager](../assets/modes/bim_manager.png)

- **Título (EN):** BIM Manager (ISO 19650, IDS, Clash & COBie)
- **Grupo:** `delineacion_estudio`
- **Tono del asistente:** `normative_auditor`
- **Presupuesto de catálogo:** `514` tokens medidos (límite estricto: `3000` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`, `es_cte_sua_si`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["bim_manager"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`bim_wall_ext_cavity`, `bim_wall_int_gypsum`, `bim_wall_shear_rc`, `bim_wall_curtain_glz`, `bim_door_accessible`, `bim_door_fire_ei60`, `bim_window_double_glz`, `bim_stair_u_blondel`, `prj_iso19650_cde_scaffold`, `prj_bep_execution_plan`, `qa_export_bcf21_zip`, `doc_cobie_asset_sheet`

## Workflows Declarativos Recomendados

`wf_03_ifc_ids_clash_bcf`, `wf_01_client_intake_iso19650`, `wf_11_weekly_team_model_qa`

## 5 Prompts Profesionales Listos para Copiar

1. `Crea la estructura CDE ISO 19650 del proyecto y redacta el BEP inicial.`
2. `Exporta el modelo a IFC4, valida requisitos IDS y detecta colisiones exportando BCF 2.1.`
3. `Valida la nomenclatura ISO 19650-2 de todos los contenedores entregados.`
4. `Audita completitud LOD 350 / LOI y extrae inventario COBie para Facility Management.`
5. `Genera el cuadro semanal de salud de modelos BIM para enviar a Slack/Teams.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
