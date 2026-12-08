# Modo 06: Jefe de Estudio / Director de Operaciones (`jefe_estudio`)

![Resultado real del modo jefe_estudio](../assets/modes/jefe_estudio.png)

- **Título (EN):** Studio Principal & Practice Operations Manager
- **Grupo:** `delineacion_estudio`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `522` tokens medidos (límite estricto: `3000` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["jefe_estudio"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`prj_iso19650_cde_scaffold`, `prj_iso19650_naming`, `prj_facturae_v322_xml`, `prj_snapshot_commit`, `prj_bep_execution_plan`, `prj_eir_requirements`, `prj_lod_loi_matrix`, `prj_metadata_cadastral`, `prj_drawing_register`, `prj_transmittal_pack`, `bud_gantt_cashflow_5d`, `bud_feasibility_roi`

## Workflows Declarativos Recomendados

`wf_01_client_intake_iso19650`, `wf_05_month_end_cert_invoice`, `wf_12_versioned_project_backup`

## 5 Prompts Profesionales Listos para Copiar

1. `Da de alta un nuevo encargo, crea carpetas ISO 19650, calcula honorarios y genera oferta.`
2. `Emite la factura electrónica Facturae v3.2.2 del hito Proyecto de Ejecución.`
3. `Calcula el consumo de horas del equipo frente al presupuesto de honorarios.`
4. `Prepara el cierre de mes: certificación, flujo de caja curva S y factura.`
5. `Sella criptográficamente con SHA-256 los entregables aprobados para visado.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
