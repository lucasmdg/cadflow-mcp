# Modo 15: Ingeniero Mecánico / Diseñador Industrial (`ingeniero_mecanico`)

![Resultado real del modo ingeniero_mecanico](../assets/modes/ingeniero_mecanico.png)

- **Título (EN):** Mechanical & Industrial Design Engineer
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `511` tokens medidos (límite estricto: `2900` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["ingeniero_mecanico"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`mec_gear_spur_iso53`, `mec_solid_extrude_boss`, `mec_part_mass_steel`, `mec_dfm_wall_audit`, `mec_export_step_ap214`, `mec_export_stl_mesh`, `mec_fastener_iso4014`, `mec_bearing_seat_h7`, `mec_tapped_hole_iso`, `mec_keyway_din6885`, `mec_sheetmetal_bend`, `mec_weld_iso2553_sym`

## Workflows Declarativos Recomendados

`wf_10_part_3d_dfm_cam_quote`, `wf_35_gearbox_transmission_sheet`, `wf_36_step_stl_release_pack`

## 5 Prompts Profesionales Listos para Copiar

1. `Diseña transmisión de engranajes rectos ISO 53 (m=4.5, Z=28 y Z=16) con chavetero DIN 6885.`
2. `Genera vistas ortogonales europeas, tolerancias GD&T ISO 1101 y cálculo de masa en acero.`
3. `Ejecuta auditoría DFM de espesores mínimos y exporta sólido a STEP AP214 y STL.`
4. `Calcula desarrollo de chapa metálica (flat pattern) y lista de tornillería ISO.`
5. `Verifica ausencia de interferencias 3D entre subconjuntos del ensamblaje.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
