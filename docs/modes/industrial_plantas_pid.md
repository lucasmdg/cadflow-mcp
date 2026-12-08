# Modo 19: Ingeniería Industrial y Plantas de Proceso (P&ID) (`industrial_plantas_pid`)

![Resultado real del modo industrial_plantas_pid](../assets/modes/industrial_plantas_pid.png)

- **Título (EN):** Process Plant, Piping & P&ID Engineer
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `concise_executive`
- **Presupuesto de catálogo:** `427` tokens medidos (límite estricto: `2800` tokens)
- **Rulepacks normativos activos:** `iso_19650_128_7200`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["industrial_plantas_pid"], stack=False)
```

## Herramientas Prioritarias del Modo (10)

`cad_2d_symbol_pid`, `mep_hs4_cold_water_dn`, `mep_plantroom_header`, `mep_booster_pump_set`, `mec_flange_bolt_circle`, `mec_weld_iso2553_sym`, `str_truss_pratt_roof`, `str_steel_heb260_sec`, `bud_takeoff_by_layer`, `bud_purchase_order`

## Workflows Declarativos Recomendados

`wf_41_pid_diagram_and_mto`, `wf_31_steel_portal_industrial`, `wf_04_plans_to_bc3_budget`

## 5 Prompts Profesionales Listos para Copiar

1. `Construye diagrama P&ID ISO 10628 con bombas centrífugas, intercambiador, válvulas PSV y transmisores.`
2. `Extrae listado de equipos y Material Take-Off (MTO) de líneas de tubería.`
3. `Dimensiona colector hidráulico principal y bridas circulares normalizadas.`
4. `Diseña nave industrial soporte de planta con cerchas Pratt y perfiles HEB 260.`
5. `Genera orden de compra técnica de válvulas e instrumentación en XLSX.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
