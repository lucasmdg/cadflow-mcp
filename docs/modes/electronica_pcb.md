# Modo 18: Electrónica / PCB y Envolventes Mecatrónicas (KiCad) (`electronica_pcb`)

![Resultado real del modo electronica_pcb](../assets/modes/electronica_pcb.png)

- **Título (EN):** Electronics, KiCad PCB & Mechatronic Enclosures
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `428` tokens medidos (límite estricto: `2700` tokens)
- **Rulepacks normativos activos:** `es_rebt_rd842_2002`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["electronica_pcb"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`cam_cnc_front_panel`, `mec_export_step_ap214`, `mec_motor_nema_mount`, `mec_fastener_iso4014`, `elec_spd_type2_surge`, `elec_knx_domotic_bus`, `ict_net_l2_l3_diagram`, `bud_export_xlsx_formulas`, `bud_purchase_order`, `cam_qr_part_label`

## Workflows Declarativos Recomendados

`wf_40_pcb_enclosure_and_ebom`, `wf_10_part_3d_dfm_cam_quote`, `wf_36_step_stl_release_pack`

## 5 Prompts Profesionales Listos para Copiar

1. `Genera placa frontal mecanizada CNC para PCB con conectores USB-C, RJ45, encoder y OLED.`
2. `Exporta envolvente 3D en STEP AP214 compatible con KiCad 3D Viewer.`
3. `Prepara BOM electrónica consolidada en Excel y etiqueta QR de trazabilidad de lote.`
4. `Dibuja plantilla de taladros M3/M4 con separación de aislamiento eléctrico.`
5. `Integra montaje de motor paso a paso NEMA 17 y ventilación térmica en chasis.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
