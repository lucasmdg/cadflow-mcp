# Modo 28: Comercial / Preventa (De Reunión a Propuesta + Plano) (`comercial_preventa`)

![Resultado real del modo comercial_preventa](../assets/modes/comercial_preventa.png)

- **Título (EN):** Pre-Sales & Client Feasibility Proposal Generator
- **Grupo:** `obra_gestion`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `434` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `es_cte_sua_si`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["comercial_preventa"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`prj_client_intake`, `prj_fee_quote_calc`, `bim_room_space_tag`, `cad_lay_sheet_a3_iso`, `bud_pem_to_pec_iva`, `bud_ratio_eur_m2`, `bud_feasibility_roi`, `elec_pv_rooftop_array`, `viz_html_3d_viewer`, `doc_oferta_tecnica`

## Workflows Declarativos Recomendados

`wf_52_presales_brief_to_proposal`, `wf_01_client_intake_iso19650`, `wf_23_shareable_3d_client_viewer`

## 5 Prompts Profesionales Listos para Copiar

1. `A partir de las notas del cliente, genera croquis acotado A3, presupuesto orientativo y propuesta de honorarios.`
2. `Calcula viabilidad inmobiliaria, coste €/m² y ahorro solar anual para el dossier comercial.`
3. `Exporta vista previa PNG, visor 3D HTML y PDF ejecutivo en 30 segundos durante la reunión.`
4. `Prepara tres alternativas de distribución espacial puntuadas para presentar al promotor.`
5. `Convierte propuesta aprobada directamente en expediente activo ISO 19650.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
