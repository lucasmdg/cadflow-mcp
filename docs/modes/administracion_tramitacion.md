# Modo 27: Administración / Licencias y Paquete de Visado (`administracion_tramitacion`)

![Resultado real del modo administracion_tramitacion](../assets/modes/administracion_tramitacion.png)

- **Título (EN):** Permitting, Regulatory Filings & Professional Visado
- **Grupo:** `obra_gestion`
- **Tono del asistente:** `normative_auditor`
- **Presupuesto de catálogo:** `435` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `es_cte_sua_si`, `es_rebt_rd842_2002`, `es_ict_rd346_2011`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["administracion_tramitacion"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`prj_visado_checklist`, `prj_metadata_cadastral`, `prj_deliverable_seal`, `prj_drawing_register`, `doc_ficha_urbanistica`, `doc_cte_memoria_desc`, `doc_cert_final_obra`, `doc_rebt_mtd_memoria`, `qa_rulepack_cte_sua`, `qa_signoff_gate_chk`

## Workflows Declarativos Recomendados

`wf_50_municipal_license_expediente`, `wf_09_ict_project_visado_pack`, `wf_51_visado_colegial_bundle`

## 5 Prompts Profesionales Listos para Copiar

1. `Prepara expediente completo de licencia municipal: ficha urbanística, memoria CTE e índice de planos.`
2. `Verifica el checklist de visado colegial, sella documentos aprobados y genera ZIP de entrega.`
3. `Comprueba cumplimiento simultáneo de rulepacks CTE DB-SUA, REBT e ICT antes de emitir.`
4. `Genera borrador de Certificado Final de Obra y acta de recepción.`
5. `Bloquea edición del expediente pasando su estado formal a 'Emitido'.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
