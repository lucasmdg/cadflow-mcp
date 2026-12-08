# Modo 08: Interiorista y Diseñador de Espacios (`interiorista`)

![Resultado real del modo interiorista](../assets/modes/interiorista.png)

- **Título (EN):** Interior Architect & FF&E Specialist
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `435` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `es_cte_sua_si`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["interiorista"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`cad_2d_symbol_arch`, `bim_wall_int_gypsum`, `bim_ceiling_grid_60x60`, `bim_room_space_tag`, `elec_lumen_une12464`, `viz_pbr_material_tag`, `viz_html_3d_viewer`, `viz_slatted_bench`, `bud_export_xlsx_formulas`, `bud_purchase_order`

## Workflows Declarativos Recomendados

`wf_22_interior_ffe_schedule`, `wf_04_plans_to_bc3_budget`, `wf_23_shareable_3d_client_viewer`

## 5 Prompts Profesionales Listos para Copiar

1. `Distribuye mobiliario minimalista, luminarias LED para 450 lux y falso techo 60x60.`
2. `Extrae medición de pavimentos, revestimientos y orden de compra FF&E en Excel.`
3. `Genera un banco paramétrico de costillas de madera para recepción corporativa.`
4. `Exporta un visor web 3D autónomo HTML para compartir con el cliente.`
5. `Verifica pasos libres accesibles de 0,80 m y círculos Ø1,50 m entre mobiliario.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
