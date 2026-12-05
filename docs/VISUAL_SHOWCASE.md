# Enciclopedia Visual y Simulaciones MCP — CADFlow MCP

Este documento detalla cómo funciona internamente cada herramienta de **CADFlow MCP**, el snippet JSON/Python exacto que invoca la IA a través del **Model Context Protocol** y el resultado gráfico real obtenido a **240–300 DPI**.

---

## 1. Flujo de Trabajo Multimodal (Cómo interactúa la IA con AutoCAD / DXF)

1. **Inicialización Normativa:** La IA invoca `setup_project_standards(standard="SWISS_MINIMAL", units="m")` creando las 22 capas técnicas normalizadas (`A-WALL`, `A-DOOR`, `S-COLS`, `M-MECH`, `E-POWR`, `M-HVAC`, `X-CALC`, `X-SOLU`, etc.).
2. **Construcción Atómica:** Cada generador se ejecuta dentro de `TrackedOperation`, abriendo un grupo `StartUndoMark` / `EndUndoMark` en AutoCAD y emitiendo telemetría instantánea por WebSocket hacia **CADFlow Studio UI**.
3. **Simulación y Tablas en Plano:** Las calculadoras (`simulate_beam_fem`, `calculate_areas_and_schedule`, `calc_electrical_circuit`, `calc_solar_pv_yield`) devuelven JSON tipado e insertan opcionalmente cuadros técnicos en la capa `X-CALC`.
4. **Autocorrección Visual:** Con `capture_visual_feedback` y `audit_drawing_intelligence`, el modelo multimodal recibe una imagen PNG del estado real del dibujo para verificar encuadres, cotas y ausencia de colisiones.

---

## 2. Catálogo Visual Comentado

### `generate_staircase` — Escaleras y Verificación de Blondel
```json
{
  "tool": "generate_staircase",
  "arguments": { "type": "U_shape", "floor_height": 3.06, "width": 1.15, "origin": [0, 0] }
}
```
![Escaleras Blondel](assets/functions/01_staircases_blondel.png)

---

### `generate_truss` & `simulate_beam_fem` — Ingeniería Estructural y Elementos Finitos
```json
{
  "tool": "simulate_beam_fem",
  "arguments": {
    "span_m": 10.0,
    "udl_kn_m": 14.0,
    "point_loads": [[3.5, 22.0], [7.0, 15.0]],
    "support_type": "simply_supported",
    "I_cm4": 23130.0
  }
}
```
![Cerchas](assets/functions/02_trusses_comparison.png)
![Simulación FEM Viga](assets/functions/03_fem_beam_simulation.png)

---

### `generate_steel_profile_section` & `generate_foundation_footing` — Acero y Cimentaciones
```json
{
  "tool": "generate_foundation_footing",
  "arguments": { "width_m": 2.4, "depth_m": 2.4, "height_m": 0.70, "col_size_m": 0.45 }
}
```
![Perfiles Acero](assets/functions/04_steel_profiles.png)
![Zapata Hormigón Armado](assets/functions/05_rc_foundation_footing.png)

---

### `generate_spur_gear` & `generate_cnc_enclosure_plate` — Ingeniería Mecánica y CNC
```json
{
  "tool": "generate_cnc_enclosure_plate",
  "arguments": { "width_mm": 240.0, "height_mm": 145.0, "corner_radius_mm": 8.0 }
}
```
![Engranajes ISO 53](assets/mech_gear_swiss.png)
![Placa CNC](assets/functions/06_cnc_enclosure_plate.png)

---

### `generate_topographic_contours`, `generate_solar_sunpath_diagram` & `calc_solar_pv_yield`
```json
{
  "tool": "generate_solar_sunpath_diagram",
  "arguments": { "latitude_deg": 40.4, "radius": 7.5 }
}
```
![Topografía](assets/functions/07_topographic_contours.png)
![Carta Solar](assets/functions/08_solar_sunpath_diagram.png)
![Producción Solar FV](assets/functions/09_solar_pv_yield_chart.png)

---

### `generate_parking_layout`, `improvise_parametric_design` & `generate_cad_exercise`
![Parking y MEP](assets/functions/10_parking_and_mep.png)
![Matriz Generativa 4x](assets/functions/11_generative_4x_matrix.png)
![Examen y Vectorización OpenCV](assets/functions/12_vision_and_exam_sheet.png)
