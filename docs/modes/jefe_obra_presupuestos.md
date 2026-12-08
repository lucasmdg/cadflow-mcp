# Modo 23: Jefe de Obra / Mediciones, BC3 y Planificación 4D/5D (`jefe_obra_presupuestos`)

![Resultado real del modo jefe_obra_presupuestos](../assets/modes/jefe_obra_presupuestos.png)

- **Título (EN):** Construction Manager, Quantity Surveyor & 5D Planner
- **Grupo:** `obra_gestion`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `529` tokens medidos (límite estricto: `3000` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["jefe_obra_presupuestos"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`bud_export_fiebdc_bc3`, `bud_export_xlsx_formulas`, `bud_gantt_cashflow_5d`, `bud_scurve_certified`, `bud_takeoff_by_layer`, `bud_pem_to_pec_iva`, `bud_monthly_certif`, `bud_bid_comparison`, `bud_unit_decomp`, `doc_ess_seguridad_salud`, `doc_rcd_residuos_obra`, `doc_acta_replanteo`

## Workflows Declarativos Recomendados

`wf_04_plans_to_bc3_budget`, `wf_05_month_end_cert_invoice`, `wf_45_site_progress_and_rcd`

## 5 Prompts Profesionales Listos para Copiar

1. `Extrae mediciones completas del modelo y exporta presupuesto FIEBDC-3 (.bc3) y Excel con fórmulas.`
2. `Genera certificación mensual de obra, desviación curva S y retención de garantía del 5%.`
3. `Redacta Estudio de Seguridad y Salud (ESS), Gestión de Residuos (RCD) y Acta de Replanteo.`
4. `Compara 3 ofertas económicas de contratistas y detecta partidas temerarias.`
5. `Vincula capítulos de presupuesto a fases de obra 4D/5D.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
