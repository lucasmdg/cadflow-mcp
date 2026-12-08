# Modo 09: Ingeniero de Telecomunicaciones / ICT / FTTH (`ingeniero_telecom_ict`)

![Resultado real del modo ingeniero_telecom_ict](../assets/modes/ingeniero_telecom_ict.png)

- **Título (EN):** Telecommunications, ICT & FTTH Network Engineer
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `normative_auditor`
- **Presupuesto de catálogo:** `519` tokens medidos (límite estricto: `2900` tokens)
- **Rulepacks normativos activos:** `es_ict_rd346_2011`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["ingeniero_telecom_ict"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`ict_arqueta_entrada`, `ict_registro_enlace`, `ict_riti_room_layout`, `ict_rits_roof_layout`, `ict_canalizacion_ppal`, `ict_registro_secundario`, `ict_rtr_dwelling_box`, `ict_pau_fiber_optic`, `ict_bat_cat6a_outlet`, `ict_fiber_link_budget`, `ict_gpon_splitter_loss`, `doc_ict_memoria_tec`

## Workflows Declarativos Recomendados

`wf_09_ict_project_visado_pack`, `wf_24_ftth_gpon_link_audit`, `wf_25_wifi7_indoor_planning`

## 5 Prompts Profesionales Listos para Copiar

1. `Genera el esquema vertical ICT de un edificio de 20 viviendas con RITI, RITS, PAU y BAT.`
2. `Calcula el balance óptico GPON 1:32 y verifica ocupación <=50% en canalización secundaria.`
3. `Dibuja el alzado de un rack 19 pulgadas de 42U con ODF, switches PoE y SAI.`
4. `Simula cobertura WiFi 7 interior y coloca puntos de acceso óptimos en techo.`
5. `Empaqueta planos, memoria técnica ICT y checklist de visado COIT.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
