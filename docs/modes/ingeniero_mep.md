# Modo 11: Ingeniero de Instalaciones MEP (HVAC, HS4/HS5, PCI) (`ingeniero_mep`)

![Resultado real del modo ingeniero_mep](../assets/modes/ingeniero_mep.png)

- **Título (EN):** MEP Building Services Engineer (HVAC, Plumbing, Fire)
- **Grupo:** `proyectos_especialidades`
- **Tono del asistente:** `normative_auditor`
- **Presupuesto de catálogo:** `521` tokens medidos (límite estricto: `2900` tokens)
- **Rulepacks normativos activos:** `es_cte_sua_si`

## Activación Rápida

```python
# Desde cualquier cliente MCP (apilable con otros modos):
cad_set_mode(modes=["ingeniero_mep"], stack=False)
```

## Herramientas Prioritarias del Modo (12)

`mep_hs4_cold_water_dn`, `mep_hs4_acs_hot_water`, `mep_hs5_sanitary_drain`, `mep_hs5_rainwater_down`, `mep_hvac_thermal_load`, `mep_hvac_supply_duct`, `mep_hvac_return_duct`, `mep_hs3_indoor_air_q`, `mep_aerothermal_hp`, `mep_ripci_bie_25mm`, `mep_ripci_sprinkler`, `mep_ripci_extinguisher`

## Workflows Declarativos Recomendados

`wf_28_mep_coordinated_routing`, `wf_29_ripci_fire_protection_audit`, `wf_04_plans_to_bc3_budget`

## 5 Prompts Profesionales Listos para Copiar

1. `Calcula carga térmica HVAC, traza red ortogonal de conductos y equilibra caudales.`
2. `Dimensiona red de agua fría/ACS según CTE DB-HS4 aplicando coeficiente de simultaneidad.`
3. `Coloca BIEs de 25mm y rociadores verificando cobertura radial RIPCI en toda la planta.`
4. `Evalúa transmitancia U de la envolvente térmica y calificación energética orientativa.`
5. `Enruta bandejas y tuberías evitando obstáculos con el algoritmo óptimo A*.`

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
