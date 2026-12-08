# Modo 16: Fabricación / CNC / Corte Láser y Taller (`fabricacion_cnc`)

![Resultado real del modo fabricacion_cnc](../assets/modes/fabricacion_cnc.png)

- **Título (EN):** CNC Machining, Sheet Nesting & Laser Fabrication
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `521` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["fabricacion_cnc"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`cam_gcode_25d_mill`, `cam_gcode_laser_kerf`, `cam_nesting_2d_sheet`, `cam_cnc_front_panel`, `cam_3dprint_cost_est`, `cam_3dprint_overhang`, `cam_mesh_watertight`, `cam_cutlist_1d_bars`, `cam_qr_part_label`, `cam_process_sheet`, `cam_drill_cycle_g81`, `cam_pocket_rect_path`

## Workflows Declarativos Recomendados

`wf_10_part_3d_dfm_cam_quote`, `wf_37_sheet_nesting_and_laser_gcode`, `wf_38_workshop_cutlist_qr`

## 5 Prompts Profesionales Listos para Copiar

1. `Anida 24 piezas sobre chapa de 2440x1220 mm maximizando el % de aprovechamiento.`
2. `Genera G-code RS-274 de fresado 2.5D / corte láser con altura de seguridad y tiempos.`
3. `Diseña carátula frontal CNC en aluminio AL-6061-T6 con ventana OLED y ranuras térmicas.`
4. `Optimiza corte longitudinal de barras comerciales de 6 m y genera etiquetas QR.`
5. `Calcula RPM de husillo, avance por diente y presupuesto completo de mecanizado.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
