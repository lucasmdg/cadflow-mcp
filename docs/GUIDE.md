# Guía Profesional de Usuario e Ingeniería — CADFlow MCP

Bienvenido a la documentación técnica completa de **CADFlow MCP**. Esta guía está diseñada para arquitectos, ingenieros estructurales/mecánicos/MEP, docentes universitarios y especialistas en automatización con IA.

---

## Índice

1. [Puesta en Marcha en Windows con AutoCAD Live (COM/ActiveX)](#1-puesta-en-marcha-en-windows-con-autocad-live-comactivex)
2. [Modo Headless Pro DXF (Multiplataforma y Lotes)](#2-modo-headless-pro-dxf-multiplataforma-y-lotes)
3. [Conexión con Clientes Cloud e IA Soberana en Local](#3-conexión-con-clientes-cloud-e-ia-soberana-en-local)
4. [10 Prompts Profesionales Listos para Copiar](#4-10-prompts-profesionales-listos-para-copiar)
5. [Pipeline Multimodal: Vídeo, Croquis y Bucle de Autocorrección](#5-pipeline-multimodal-vídeo-croquis-y-bucle-de-autocorrección)
6. [Creación de Plugins Personalizados (`@cadflow_plugin`)](#6-creación-de-plugins-personalizados-cadflow_plugin)

---

## 1. Puesta en Marcha en Windows con AutoCAD Live (COM/ActiveX)

Cuando trabajas en Windows con **AutoCAD 2021–2026** instalado, `ComAutoCADBackend` (`src/cadflow_mcp/backends/com_backend.py`) ofrece integración directa sobre la sesión activa:

### Características de Seguridad Industrial
- **Hilos STA (`pythoncom.CoInitialize()`):** Evita bloqueos de apartamento COM al invocar métodos desde servidores asíncronos.
- **Conversión Segura `VARIANT` (`VT_ARRAY | VT_R8`):** Todas las coordenadas 2D/3D y matrices de polilíneas se empaquetan de forma nativa para ActiveX.
- **Backoff Exponencial ante `RPC_E_CALL_REJECTED`:** Si AutoCAD está ocupado regenerando o con un comando modal activo, el motor reintenta automáticamente con espera progresiva sin perder la operación.
- **Transacciones Undo Atómicas (`StartUndoMark` / `EndUndoMark`):** Aunque `generate_floorplan_module` dibuje más de 80 entidades entre muros, sombreados, pilares, puertas y cotas, en AutoCAD basta pulsar **`Ctrl + Z` una sola vez** para deshacer la herramienta completa.

### Activación
1. Abre AutoCAD con un dibujo vacío (o permite que CADFlow lo lance).
2. Ejecuta:
   ```bash
   uv run cadflow doctor
   uv run cadflow serve --backend com --ui --ui-port 8080
   ```
3. También puedes alternar en caliente desde el chat con la IA pidiendo:
   > *"Cambia el motor activo a AutoCAD en vivo usando `switch_cad_backend(mode='com', launch_autocad=True)`."*

---

## 2. Modo Headless Pro DXF (Multiplataforma y Lotes)

En Linux, macOS, contenedores CI/CD o flujos donde se requiere velocidad instantánea sin abrir AutoCAD, `DxfBackend` genera archivos **DXF R2018** 100% compatibles con AutoCAD, BricsCAD, Rhino, ArchiCAD y Revit.

### Renderizado Directo desde Terminal
Puedes exportar cualquier archivo `.dxf` a **PNG de 300 DPI**, **SVG vectorial** o **PDF técnico** aplicando los tres temas minimalistas integrados:

```bash
# Estilo Dark Blueprint (#09090B obsidiana + cian técnico #22D3EE)
uv run cadflow render plano.dxf salida_dark.png --theme dark_blueprint --dpi 300

# Estilo Swiss Paper (#FAFAFA papel técnico + tinta #09090B)
uv run cadflow render plano.dxf salida_swiss.svg --theme swiss_paper

# Estilo Monochrome Ink (Blanco y negro puro para plóter de imprenta)
uv run cadflow render plano.dxf salida_plot.pdf --theme monochrome_ink
```

---

## 3. Conexión con Clientes Cloud e IA Soberana en Local

Genera automáticamente todos los archivos de configuración ejecutando:

```bash
uv run cadflow init --client all
```

- **Google Antigravity:** Copia el contenido de `configs/antigravity_mcp.json` en tu configuración de servidores MCP.
- **Claude Code:** Ejecuta `claude mcp add-json cadflow-mcp "$(cat configs/claude_code_mcp.json)"` o fusiona `configs/claude_code_mcp.json`.
- **OpenAI Codex CLI / Cursor / Windsurf:** Usa `configs/codex_mcp.json` o `configs/cursor_mcp.json`.
- **Ollama / LM Studio / OpenWebUI / vLLM:** Consulta [`configs/local_ai_guide.md`](../configs/local_ai_guide.md) para levantar `Streamable HTTP` (`/mcp`) o `SSE` (`/sse`) con `--api-key`.

---

## 4. 10 Prompts Profesionales Listos para Copiar

Copia cualquiera de estos prompts directamente en tu agente conectado a **CADFlow MCP**:

### Prompt 1 — Vivienda Minimalista Suiza Completa + Mediciones BOM
```text
Configura el proyecto con estándar SWISS_MINIMAL en metros. Genera un cajetín A2 (escala 1:50, proyecto "VILLA ZURICH"), una rejilla estructural con ejes X=[0, 6.8, 12.6] e Y=[0, 4.2, 8.8], y un módulo de planta arquitectónica de 12.6 x 8.8 m con mobiliario. Añade una escalera en U para salvar 3.06 m de altura en (15.2, 1.5), inserta el cuadro de superficies en el plano, calcula el presupuesto BOM y muéstrame la vista previa con capture_visual_feedback.
```

### Prompt 2 — Auditoría Estructural de Cubierta Industrial (Cercha + Flecha ELS)
```text
Inicializa capas ISO_13567 en metros. Diseña una cercha tipo Pratt de 18.0 m de luz, 2.4 m de canto y 10 paneles en el origen. Después verifica mediante calc_structural_beam una viga biapoyada de 18.0 m sometida a 14.5 kN/m con módulo E=210 GPa e inercia I=52000 cm4, dibujando la tabla de comprobación L/300 directamente en el plano.
```

### Prompt 3 — Tren de Engranajes Mecánicos ISO 53 en Lámina Técnica
```text
Reinicia el plano en milímetros. Crea un cajetín A3 para ingeniería mecánica (escala 1:1) y traza una pareja de engranajes rectos engranados de módulo m=4.5 mm y ángulo de presión 20°: piñón conductor de Z=16 dientes (eje 18 mm) y rueda conducida de Z=28 dientes (eje 28 mm) separados exactamente su distancia entre centros teóricos. Exporta el resultado a PDF en tema swiss_paper.
```

### Prompt 4 — Proyecto Eléctrico REBT + Matriz Luminotécnica Automática
```text
Sobre un local diáfano de 14.0 x 9.0 m, calcula mediante el método de los lúmenes las luminarias LED necesarias (3800 lm por equipo, factor de mantenimiento 0.8) para alcanzar 500 lux y colócalas automáticamente en el plano (auto_place_in_cad=True). Traza la bandeja eléctrica principal en E-POWR y dimensiona la sección de cobre monofásica 230V para 6800W y 38 m de longitud con tabla CAD incluida.
```

### Prompt 5 — Climatización HVAC e Hidráulica de Sala Técnica
```text
Calcula la carga térmica HVAC para una sala técnica de 240 m3 en zona climática mediterránea con aislamiento alto y 8 ocupantes. Traza el conducto ortogonal M-HVAC de 0.40 m de ancho pasando por [(0,0), (8,0), (8,6), (14,6)] y dimensiona también la tubería hidráulica de agua fría para un caudal punta de 3.2 L/s limitando la velocidad a 1.5 m/s.
```

### Prompt 6 — Fachada Paramétrica Voronoi con Timelapse Animado
```text
Inicia una grabación de timelapse en tema dark_blueprint. Configura capas DARK_BLUEPRINT, dibuja el marco estructural y ejecuta improvise_parametric_design con patrón voronoi_facade de 20 x 11 m, densidad 56 y punto atractor en (13.5, 6.8). Al finalizar, exporta un GIF animado a 8 fps y devuélveme también la rutina AutoLISP generada.
```

### Prompt 7 — Generación de Examen Universitario con Capa Solución Oculta
```text
Genera una lámina oficial de examen CAD de la disciplina 'estructuras' con dificultad 'examen' manteniendo include_solution_layer=True para que la solución quede bloqueada y oculta en la capa X-SOLU. Guarda el archivo maestro DXF y genera el PDF imprimible para los alumnos en tema monochrome_ink.
```

### Prompt 8 — Corrección Automática de Entregas de Alumnos
```text
Evalúa geométricamente el archivo del alumno 'entregas/alumno_01.dxf' frente a la solución oficial 'examen/solucion_oficial.dxf' con una tolerancia del 5% usando grade_cad_exercise. Detállame la nota sobre 10, el desglose por rúbrica (capas, geometría lineal, áreas cerradas y cotas) y la lista exacta de correcciones para el estudiante.
```

### Prompt 9 — Vectorización de Vídeo de Obra / Pizarra a Boceto CAD
```text
Procesa el vídeo 'visita_obra.mp4' mediante video_to_cad_sketch extrayendo 1 fotograma por segundo con corrección de perspectiva activada (perspective_correct=True) sobre la capa V-TRACE. A continuación ejecuta audit_drawing_intelligence y renderiza el resultado en PNG a 300 DPI.
```

### Prompt 10 — Autocorrección Visual e Higiene Normativa de un Plano Existente
```text
Carga el plano actual, ejecuta audit_drawing_intelligence(mark_issues_in_cad=True) para localizar polilíneas de muro abiertas, entidades en capa '0' o colisiones de texto, inspecciona visualmente el plano con capture_visual_feedback y corrige cualquier anomalía hasta lograr un CAD Health Score de 100/100.
```

---

## 5. Pipeline Multimodal: Vídeo, Croquis y Bucle de Autocorrección

1. **`video_to_cad_sketch`:** Muestrea *keyframes* con OpenCV, detecta opcionalmente el contorno cuadrangular dominante para rectificar la perspectiva por homografía, aplica filtrado Gaussiano + bordes **Canny** + simplificación poligonal Douglas-Peucker (`approxPolyDP`) e invierte el eje Y para insertar polilíneas limpias en `V-TRACE`.
2. **`image_to_cad_vector`:** Convierte fotografías o escaneos de planos antiguos en papel en polilíneas vectoriales escaladas sobre `I-TRACE`.
3. **`capture_visual_feedback`:** Devuelve un bloque nativo MCP `Image` (PNG) para que modelos con visión (Gemini, Claude, GPT-4o, Qwen-VL) **vean realmente el plano que acaban de trazar** y corrijan cotas o textos solapados antes de entregar el trabajo.
4. **`timelapse_start` / `timelapse_export`:** Registra cada operación atómica de construcción del plano y compila un `.gif` cuantizado de alta nitidez o un `.mp4` listo para presentaciones a cliente.

---

## 6. Creación de Plugins Personalizados (`@cadflow_plugin`)

Cualquier script `.py` añadido a la carpeta `plugins/` que utilice el decorador `@cadflow_plugin` se registra automáticamente como una herramienta MCP nativa al arrancar `cadflow serve`:

```python
from cadflow_mcp.plugins_loader import cadflow_plugin
from cadflow_mcp.state import GLOBAL_STATE, TrackedOperation


@cadflow_plugin(
    name="plugin_brise_soleil_facade",
    description="Genera una serie paramétrica de lamas solares orientables en planta.",
)
def plugin_brise_soleil_facade(count: int = 12, spacing: float = 0.6, angle_deg: float = 35.0) -> dict:
    import math

    with TrackedOperation("plugin_brise_soleil_facade", {"count": count, "angle": angle_deg}):
        b = GLOBAL_STATE.backend
        blade_len = 0.45
        rad = math.radians(angle_deg)
        for i in range(count):
            cx = i * spacing
            dx = 0.5 * blade_len * math.cos(rad)
            dy = 0.5 * blade_len * math.sin(rad)
            b.draw_line((cx - dx, -dy), (cx + dx, dy), layer="P-IMPROV")
        return {"blades_drawn": count, "angle_deg": angle_deg}
```

Revisa también el plugin incluido de serie en [`plugins/example_spiral_stair.py`](../plugins/example_spiral_stair.py).
