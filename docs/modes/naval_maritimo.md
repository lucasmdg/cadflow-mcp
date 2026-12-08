# Modo 20: Ingeniería Naval y Marítima (Básico / Líneas de Casco) (`naval_maritimo`)

![Resultado real del modo naval_maritimo](../assets/modes/naval_maritimo.png)

- **Título (EN):** Basic Naval Architecture & Hull Lines Inspection
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `437` tokens medidos (límite estricto: `2700` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["naval_maritimo"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`cad_2d_ellipse_poly`, `cad_2d_polygon_reg`, `mec_solid_extrude_boss`, `mec_part_mass_steel`, `mec_export_step_ap214`, `mec_export_stl_mesh`, `cam_mesh_watertight`, `cam_nesting_2d_sheet`, `viz_export_glb_pbr`, `viz_html_3d_viewer`

## Workflows Declarativos Recomendados

`wf_42_naval_hull_lines_and_hydro`, `wf_37_sheet_nesting_and_laser_gcode`, `wf_23_shareable_3d_client_viewer`

## 5 Prompts Profesionales Listos para Copiar

1. `Traza secciones transversales de cuadernas y líneas de agua de disposición general.`
2. `Valida estanqueidad hidrostática de la malla 3D del casco y calcula volumen desplazado.`
3. `Anida planchas navales de acero en formato comercial para corte plasma CNC.`
4. `Exporta geometría de casco a STEP AP214, STL y visor 3D HTML compartible.`
5. `Calcula masa estructural y centro geométrico preliminar de sección maestra.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
