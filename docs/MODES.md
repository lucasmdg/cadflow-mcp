# Los 28 Modos por Profesión y Rol (`MODES.md`)

![Mosaico de modos profesionales](assets/hero/modes_collage.png)

CADFlow MCP v5.0.0 organiza sus **300+ herramientas modulares**, **rulepacks normativos** y **62 workflows** en **28 modos apilables** más soporte para modos personalizados en YAML (`modes/mi_estudio.yaml`).

- Cambiar o apilar modos en caliente: `cad_set_mode(modes=["arquitecto", "ingeniero_telecom_ict"], stack=True)`
- Autodetección contextual: `cad_autodetect_mode(prompt_hint="esquema RITI y canalización fibra")`

## Catálogo Completo de 28 Modos

| # | ID Modo | Profesión / Rol | Grupo | Tokens (Medido / Límite) | Rulepacks |
| :---: | :--- | :--- | :--- | :---: | :--- |
| 01 | [`alumno`](modes/alumno.md) | **Alumno (Tutor Guiado FP / Universidad)** | `formacion` | `491 / 2800` | `iso_19650_128_7200` |
| 02 | [`profesor`](modes/profesor.md) | **Profesor (Rúbricas, Corrección Masiva y Anti-Plagio)** | `formacion` | `476 / 2800` | `iso_19650_128_7200` |
| 03 | [`opositor_examen`](modes/opositor_examen.md) | **Opositor / Examen Técnico Cronometrado** | `formacion` | `448 / 2800` | `iso_19650_128_7200`, `es_cte_sua_si` |
| 04 | [`delineante_cad`](modes/delineante_cad.md) | **Delineante / Técnico CAD de Producción** | `delineacion_estudio` | `514 / 3000` | `iso_19650_128_7200` |
| 05 | [`bim_manager`](modes/bim_manager.md) | **BIM Manager (ISO 19650, IDS, Clash y BCF)** | `delineacion_estudio` | `514 / 3000` | `iso_19650_128_7200`, `es_cte_sua_si` |
| 06 | [`jefe_estudio`](modes/jefe_estudio.md) | **Jefe de Estudio / Director de Operaciones** | `delineacion_estudio` | `522 / 3000` | `iso_19650_128_7200` |
| 07 | [`arquitecto`](modes/arquitecto.md) | **Arquitecto Proyectista (CTE, Soleamiento y Memorias)** | `proyectos_especialidades` | `517 / 3000` | `es_cte_sua_si`, `iso_19650_128_7200` |
| 08 | [`interiorista`](modes/interiorista.md) | **Interiorista y Diseñador de Espacios** | `proyectos_especialidades` | `435 / 2800` | `es_cte_sua_si` |
| 09 | [`ingeniero_telecom_ict`](modes/ingeniero_telecom_ict.md) | **Ingeniero de Telecomunicaciones / ICT / FTTH** | `proyectos_especialidades` | `519 / 2900` | `es_ict_rd346_2011` |
| 10 | [`ingeniero_electrico`](modes/ingeniero_electrico.md) | **Ingeniero Eléctrico (BT/MT, REBT, Fotovoltaica y VE)** | `proyectos_especialidades` | `516 / 2900` | `es_rebt_rd842_2002` |
| 11 | [`ingeniero_mep`](modes/ingeniero_mep.md) | **Ingeniero de Instalaciones MEP (HVAC, HS4/HS5, PCI)** | `proyectos_especialidades` | `521 / 2900` | `es_cte_sua_si` |
| 12 | [`ingeniero_estructural`](modes/ingeniero_estructural.md) | **Ingeniero Estructural (FEM, Acero EN 10365 y Hormigón)** | `proyectos_especialidades` | `521 / 2900` | `iso_19650_128_7200` |
| 13 | [`ingeniero_civil`](modes/ingeniero_civil.md) | **Ingeniero Civil / Caminos (Trazado, Tierras e Hidrología)** | `proyectos_especialidades` | `523 / 2900` | `iso_19650_128_7200` |
| 14 | [`topografo_gis`](modes/topografo_gis.md) | **Topógrafo / Especialista GIS y Catastro** | `proyectos_especialidades` | `435 / 2800` | `iso_19650_128_7200` |
| 15 | [`ingeniero_mecanico`](modes/ingeniero_mecanico.md) | **Ingeniero Mecánico / Diseñador Industrial** | `proyectos_especialidades` | `511 / 2900` | `iso_19650_128_7200` |
| 16 | [`fabricacion_cnc`](modes/fabricacion_cnc.md) | **Fabricación / CNC / Corte Láser y Taller** | `proyectos_especialidades` | `521 / 2800` | `iso_19650_128_7200` |
| 17 | [`maker_impresion3d`](modes/maker_impresion3d.md) | **Maker / Impresión 3D y Prototipado Rápido** | `proyectos_especialidades` | `436 / 2700` | `iso_19650_128_7200` |
| 18 | [`electronica_pcb`](modes/electronica_pcb.md) | **Electrónica / PCB y Envolventes Mecatrónicas (KiCad)** | `proyectos_especialidades` | `428 / 2700` | `es_rebt_rd842_2002` |
| 19 | [`industrial_plantas_pid`](modes/industrial_plantas_pid.md) | **Ingeniería Industrial y Plantas de Proceso (P&ID)** | `proyectos_especialidades` | `427 / 2800` | `iso_19650_128_7200` |
| 20 | [`naval_maritimo`](modes/naval_maritimo.md) | **Ingeniería Naval y Marítima (Básico / Líneas de Casco)** | `proyectos_especialidades` | `437 / 2700` | `iso_19650_128_7200` |
| 21 | [`paisajismo_urbanismo`](modes/paisajismo_urbanismo.md) | **Paisajismo, Espacio Público y Planeamiento Urbano** | `proyectos_especialidades` | `430 / 2800` | `es_cte_sua_si` |
| 22 | [`agricola_forestal`](modes/agricola_forestal.md) | **Ingeniería Agrícola, Regadío y Forestal** | `proyectos_especialidades` | `436 / 2700` | `iso_19650_128_7200` |
| 23 | [`jefe_obra_presupuestos`](modes/jefe_obra_presupuestos.md) | **Jefe de Obra / Mediciones, BC3 y Planificación 4D/5D** | `obra_gestion` | `529 / 3000` | `iso_19650_128_7200` |
| 24 | [`licitaciones_ofertas`](modes/licitaciones_ofertas.md) | **Licitaciones Públicas y Oferta Técnica** | `obra_gestion` | `431 / 2800` | `iso_19650_128_7200` |
| 25 | [`perito_tasador`](modes/perito_tasador.md) | **Perito Judicial / Tasador / Inspector ITE-IEE** | `obra_gestion` | `445 / 2800` | `es_cte_sua_si` |
| 26 | [`facility_management`](modes/facility_management.md) | **Facility Management / As-Built y Gemelo Digital** | `obra_gestion` | `430 / 2800` | `iso_19650_128_7200` |
| 27 | [`administracion_tramitacion`](modes/administracion_tramitacion.md) | **Administración / Licencias y Paquete de Visado** | `obra_gestion` | `435 / 2800` | `es_cte_sua_si`, `es_rebt_rd842_2002`, `es_ict_rd346_2011` |
| 28 | [`comercial_preventa`](modes/comercial_preventa.md) | **Comercial / Preventa (De Reunión a Propuesta + Plano)** | `obra_gestion` | `434 / 2800` | `es_cte_sua_si` |
