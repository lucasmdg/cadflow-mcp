# Modo 25: Perito Judicial / Tasador / Inspector ITE-IEE (`perito_tasador`)

![Resultado real del modo perito_tasador](../assets/modes/perito_tasador.png)

- **Título (EN):** Building Inspector (ITE/IEE), Forensics & Valuation
- **Grupo:** `obra_gestion`
- **Tono del asistente:** `normative_auditor`
- **Presupuesto de catálogo:** `445` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `es_cte_sua_si`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["perito_tasador"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`doc_ite_iee_inspeccion`, `doc_tasacion_pericial`, `qa_markup_pin_cad`, `cad_2d_revcloud_box`, `cad_2d_mleader_note`, `bim_sua_turning_audit`, `mep_envelope_u_value`, `bud_ratio_eur_m2`, `bud_takeoff_by_layer`, `prj_metadata_cadastral`

## Workflows Declarativos Recomendados

`wf_47_ite_iee_pathology_report`, `wf_48_real_estate_valuation_pack`, `wf_20_architectural_cte_audit`

## 5 Prompts Profesionales Listos para Copiar

1. `Marca grietas, humedades y patologías sobre el plano con nubes de revisión y pines X-DIAG.`
2. `Genera el Informe de Inspección Técnica del Edificio (ITE/IEE) con presupuesto de subsanación.`
3. `Calcula superficies verificadas y redacta informe de tasación pericial inmobiliaria.`
4. `Evalúa deficiencias de accesibilidad CTE DB-SUA y envolvente energética en edificio existente.`
5. `Vincula referencia catastral, fotografías geolocalizadas de obra y dictamen técnico.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
