# Modo 26: Facility Management / As-Built y Gemelo Digital (`facility_management`)

![Resultado real del modo facility_management](../assets/modes/facility_management.png)

- **Título (EN):** Facility Management, As-Built & COBie Digital Twin
- **Grupo:** `obra_gestion`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `430` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["facility_management"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`doc_cobie_asset_sheet`, `doc_libro_edificio`, `qa_cobie_completeness`, `bim_ifc4_export_model`, `bim_room_space_tag`, `viz_html_3d_viewer`, `viz_export_glb_pbr`, `bud_lifecycle_lcc_20y`, `prj_archive_closeout`, `elec_pv_rooftop_array`

## Workflows Declarativos Recomendados

`wf_49_asbuilt_cobie_handover`, `wf_23_shareable_3d_client_viewer`, `wf_12_versioned_project_backup`

## 5 Prompts Profesionales Listos para Copiar

1. `Valida el modelo As-Built, extrae inventario de activos COBie y genera el Libro del Edificio.`
2. `Publica visor web 3D ligero glTF/HTML para navegación de mantenimiento por planta.`
3. `Estima el coste de ciclo de vida (LCC) a 20 años de instalaciones y envolvente.`
4. `Audita completitud de etiquetas de equipos HVAC y cuadros eléctricos para entrega FM.`
5. `Empaqueta cierre As-Built firmado con manifiesto de integridad SHA-256.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
