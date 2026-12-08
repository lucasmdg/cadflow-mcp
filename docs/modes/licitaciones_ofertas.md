# Modo 24: Licitaciones Públicas y Oferta Técnica (`licitaciones_ofertas`)

![Resultado real del modo licitaciones_ofertas](../assets/modes/licitaciones_ofertas.png)

- **Título (EN):** Public Tenders, RFP Analysis & Technical Bidding
- **Grupo:** `obra_gestion`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `431` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["licitaciones_ofertas"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`doc_licitacion_matriz`, `doc_oferta_tecnica`, `doc_pcc_control_calidad`, `doc_ess_seguridad_salud`, `doc_rcd_residuos_obra`, `bud_gantt_cashflow_5d`, `bud_pem_to_pec_iva`, `bud_bid_comparison`, `prj_bep_execution_plan`, `prj_risk_register`

## Workflows Declarativos Recomendados

`wf_08_tender_pdf_to_bid_matrix`, `wf_04_plans_to_bc3_budget`, `wf_46_public_tender_package`

## 5 Prompts Profesionales Listos para Copiar

1. `Analiza el pliego técnico PDF, extrae requisitos puntuables y crea la Matriz de Cumplimiento.`
2. `Estructura el borrador de Memoria Técnica de licitación con planificación Gantt y curva S.`
3. `Prepara el Plan de Control de Calidad, Gestión Ambiental RCD y matriz de riesgos.`
4. `Calcula oferta económica PEC + IVA verificando coherencia con el cuadro de precios.`
5. `Genera checklist administrativo previo a presentación en Plataforma de Contratación.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
