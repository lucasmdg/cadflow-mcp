# Modo 04: Delineante / Técnico CAD de Producción (`delineante_cad`)

![Resultado real del modo delineante_cad](../assets/modes/delineante_cad.png)

- **Título (EN):** Senior CAD Drafter & Standards Specialist
- **Grupo:** `delineacion_estudio`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `514` tokens medidos (límite estricto: `3000` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["delineante_cad"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`cad_lyr_iso13567_arch`, `cad_lyr_iso13567_struct`, `cad_lyr_iso13567_mep`, `cad_lyr_iso13567_civil`, `cad_lyr_aia_us_std`, `cad_lyr_lock_xrefs`, `cad_lyr_nonplot_guide`, `cad_lay_sheet_a4_iso`, `cad_lay_sheet_a3_iso`, `cad_lay_sheet_a2_iso`, `qa_overkill_dups`, `qa_purge_unused_est`

## Workflows Declarativos Recomendados

`wf_02_client_dwg_clean_pdf`, `wf_18_batch_layout_plotting`, `wf_19_template_layer_migration`

## 5 Prompts Profesionales Listos para Copiar

1. `Limpia este DWG/DXF de cliente, normaliza capas a ISO 13567 y publica PDF multipágina A3.`
2. `Estampa revisión Rev_B con nube de revisión y genera comparativa frente a Rev_A.`
3. `Audita alturas mínimas de texto ISO 3098 y duplicados OVERKILL antes de plotear.`
4. `Inserta cajetines ISO 7200 A1..A4 con marcas de plegado DIN 824.`
5. `Convierte en lote todos los planos de la carpeta a SVG, PDF y PNG 300 DPI.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
