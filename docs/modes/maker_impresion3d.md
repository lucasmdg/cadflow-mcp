# Modo 17: Maker / Impresión 3D y Prototipado Rápido (`maker_impresion3d`)

![Resultado real del modo maker_impresion3d](../assets/modes/maker_impresion3d.png)

- **Título (EN):** Maker & Additive Manufacturing (FDM/SLA)
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `didactic`
- **Presupuesto de catálogo:** `436` tokens medidos (límite estricto: `2700` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["maker_impresion3d"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`mec_solid_extrude_boss`, `mec_export_stl_mesh`, `mec_dfm_wall_audit`, `cam_export_3mf_pack`, `cam_mesh_watertight`, `cam_3dprint_cost_est`, `cam_3dprint_overhang`, `cam_slicer_profile`, `cam_cnc_front_panel`, `viz_html_3d_viewer`

## Workflows Declarativos Recomendados

`wf_39_maker_stl_3mf_slicer_quote`, `wf_10_part_3d_dfm_cam_quote`, `wf_23_shareable_3d_client_viewer`

## 5 Prompts Profesionales Listos para Copiar

1. `Extruye carcasa parametrizada, valida que la malla STL sea 100% estanca y empaqueta en 3MF.`
2. `Estima gramos de filamento PETG, horas de impresión, soportes a 45° y coste en euros.`
3. `Recomienda altura de capa, boquilla y % de relleno para una pieza funcional.`
4. `Audita espesores mínimos de pared >=1,2 mm antes de enviar a OrcaSlicer/PrusaSlicer.`
5. `Genera visor 3D HTML interactivo de la pieza antes de imprimirla.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
