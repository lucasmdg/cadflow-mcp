"""28 Profession Modes Engine with Stackable Activation, Context Auto-Detection, YAML Custom Modes, and Token Budgets."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from cadflow_mcp.optimizer.engine import estimate_tokens
from cadflow_mcp.tools.catalog import MODULAR_TOOL_CATALOG


@dataclass(frozen=True)
class ProfessionMode:
    """Complete specification for one of the 28 CADFlow professional operating modes."""

    id: str
    number: int
    title_es: str
    title_en: str
    group: str  # formacion | delineacion_estudio | proyectos_especialidades | obra_gestion | custom
    tone: str  # didactic | concise_executive | normative_auditor
    max_catalog_tokens: int
    rulepacks: tuple[str, ...]
    tools: tuple[str, ...]
    workflows: tuple[str, ...]
    prompts: tuple[str, ...]
    example_preset: str = "apartment_80m2"
    verification_tier: str = "verified"


def _pick_tools(cat: str, limit: int = 10, extra: list[str] | None = None) -> tuple[str, ...]:
    picked = [name for name, spec in MODULAR_TOOL_CATALOG.items() if spec.category == cat][:limit]
    for e in extra or []:
        if e in MODULAR_TOOL_CATALOG and e not in picked:
            picked.append(e)
    return tuple(picked)


BUILTIN_28_MODES: tuple[ProfessionMode, ...] = (
    # --- Formación (1–3) ---
    ProfessionMode(
        id="alumno",
        number=1,
        title_es="Alumno (Tutor Guiado FP / Universidad)",
        title_en="Student (Guided CAD Tutor)",
        group="formacion",
        tone="didactic",
        max_catalog_tokens=2800,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("core_2d", 8, ["cad_lay_sheet_a3_iso", "qa_preflight_iso128", "qa_closed_rooms_chk"]),
        workflows=("wf_06_student_precheck", "wf_13_student_guided_sheet", "wf_14_student_self_practice"),
        prompts=(
            "Revisa mi plano antes de entregar sin hacerme el ejercicio (nivel de pista 1).",
            "Crea una plantilla académica A3 normalizada ISO 13567 para prácticas de delineación.",
            "Explícame paso a paso cómo está construido este plano y qué significa cada capa.",
            "Genera un ejercicio práctico intermedio de estructuras con solución oculta.",
            "¿Por qué no debo dejar entidades dibujadas en la capa '0'?",
        ),
    ),
    ProfessionMode(
        id="profesor",
        number=2,
        title_es="Profesor (Rúbricas, Corrección Masiva y Anti-Plagio)",
        title_en="Professor (Batch Grading & Forensic Similarity)",
        group="formacion",
        tone="didactic",
        max_catalog_tokens=2800,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("collaboration_quality", 8, ["cad_lay_sheet_a3_iso", "bud_export_xlsx_formulas", "doc_acta_recepcion"]),
        workflows=("wf_06_classroom_batch_grade", "wf_15_exam_variants_antipiracy", "wf_16_forensic_similarity_audit"),
        prompts=(
            "Corrige las 30 entregas de la carpeta 'entregas/' aplicando la rúbrica oficial y genera acta XLSX anonimizada RGPD.",
            "Ejecuta el análisis forense de similitud geométrica y genera el mapa de calor de indicios.",
            "Genera 15 variantes parametrizadas de examen de engranajes ISO 53 con capa X-SOLU bloqueada.",
            "Construye una rúbrica ponderada sobre 10 puntos a partir de este enunciado PDF.",
            "Exporta los planos corregidos con la capa AUDIT_ERRORS resaltando las faltas de acotación.",
        ),
    ),
    ProfessionMode(
        id="opositor_examen",
        number=3,
        title_es="Opositor / Examen Técnico Cronometrado",
        title_en="Civil-Service & Timed CAD Exam Candidate",
        group="formacion",
        tone="didactic",
        max_catalog_tokens=2800,
        rulepacks=("iso_19650_128_7200", "es_cte_sua_si"),
        tools=_pick_tools("core_2d", 6, ["cad_lay_sheet_a3_iso", "mec_gear_spur_iso53", "str_truss_pratt_roof", "qa_health_score_100"]),
        workflows=("wf_17_timed_exam_simulation", "wf_06_student_precheck", "wf_15_exam_variants_antipiracy"),
        prompts=(
            "Genera un supuesto práctico oficial de oposición de delineación de 90 minutos con autoevaluación.",
            "Simula un examen de instalaciones MEP y puntúa mi entrega sobre 10.",
            "Verifica tiempos, precisión de cotas y limpieza ISO 128 de mi supuesto.",
            "Crea un ejercicio avanzado de vistas ortogonales europeas y chavetero DIN 6885.",
            "Muestra dónde perdí puntos respecto a la capa oculta X-SOLU.",
        ),
    ),
    # --- Delineación y Estudio (4–6) ---
    ProfessionMode(
        id="delineante_cad",
        number=4,
        title_es="Delineante / Técnico CAD de Producción",
        title_en="Senior CAD Drafter & Standards Specialist",
        group="delineacion_estudio",
        tone="concise_executive",
        max_catalog_tokens=3000,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("layers_layouts", 10, ["qa_overkill_dups", "qa_purge_unused_est"]),
        workflows=("wf_02_client_dwg_clean_pdf", "wf_18_batch_layout_plotting", "wf_19_template_layer_migration"),
        prompts=(
            "Limpia este DWG/DXF de cliente, normaliza capas a ISO 13567 y publica PDF multipágina A3.",
            "Estampa revisión Rev_B con nube de revisión y genera comparativa frente a Rev_A.",
            "Audita alturas mínimas de texto ISO 3098 y duplicados OVERKILL antes de plotear.",
            "Inserta cajetines ISO 7200 A1..A4 con marcas de plegado DIN 824.",
            "Convierte en lote todos los planos de la carpeta a SVG, PDF y PNG 300 DPI.",
        ),
    ),
    ProfessionMode(
        id="bim_manager",
        number=5,
        title_es="BIM Manager (ISO 19650, IDS, Clash y BCF)",
        title_en="BIM Manager (ISO 19650, IDS, Clash & COBie)",
        group="delineacion_estudio",
        tone="normative_auditor",
        max_catalog_tokens=3000,
        rulepacks=("iso_19650_128_7200", "es_cte_sua_si"),
        tools=_pick_tools("architecture_bim", 8, ["prj_iso19650_cde_scaffold", "prj_bep_execution_plan", "qa_export_bcf21_zip", "doc_cobie_asset_sheet"]),
        workflows=("wf_03_ifc_ids_clash_bcf", "wf_01_client_intake_iso19650", "wf_11_weekly_team_model_qa"),
        prompts=(
            "Crea la estructura CDE ISO 19650 del proyecto y redacta el BEP inicial.",
            "Exporta el modelo a IFC4, valida requisitos IDS y detecta colisiones exportando BCF 2.1.",
            "Valida la nomenclatura ISO 19650-2 de todos los contenedores entregados.",
            "Audita completitud LOD 350 / LOI y extrae inventario COBie para Facility Management.",
            "Genera el cuadro semanal de salud de modelos BIM para enviar a Slack/Teams.",
        ),
    ),
    ProfessionMode(
        id="jefe_estudio",
        number=6,
        title_es="Jefe de Estudio / Director de Operaciones",
        title_en="Studio Principal & Practice Operations Manager",
        group="delineacion_estudio",
        tone="concise_executive",
        max_catalog_tokens=3000,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("project_iso19650", 10, ["bud_gantt_cashflow_5d", "bud_feasibility_roi"]),
        workflows=("wf_01_client_intake_iso19650", "wf_05_month_end_cert_invoice", "wf_12_versioned_project_backup"),
        prompts=(
            "Da de alta un nuevo encargo, crea carpetas ISO 19650, calcula honorarios y genera oferta.",
            "Emite la factura electrónica Facturae v3.2.2 del hito Proyecto de Ejecución.",
            "Calcula el consumo de horas del equipo frente al presupuesto de honorarios.",
            "Prepara el cierre de mes: certificación, flujo de caja curva S y factura.",
            "Sella criptográficamente con SHA-256 los entregables aprobados para visado.",
        ),
    ),
    # --- Proyectos y Especialidades (7–22) ---
    ProfessionMode(
        id="arquitecto",
        number=7,
        title_es="Arquitecto Proyectista (CTE, Soleamiento y Memorias)",
        title_en="Lead Architect (Floorplans, Building Codes & Solar)",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=3000,
        rulepacks=("es_cte_sua_si", "iso_19650_128_7200"),
        tools=_pick_tools("architecture_bim", 9, ["viz_sunpath_40n", "doc_cte_memoria_desc", "bud_export_fiebdc_bc3"]),
        workflows=("wf_04_plans_to_bc3_budget", "wf_20_architectural_cte_audit", "wf_21_solar_bioclimatic_study"),
        prompts=(
            "Diseña planta de vivienda de 95 m², verifica giros Ø1,50m CTE DB-SUA y recorrido DB-SI.",
            "Traza la carta solar estereográfica a 42.8°N y evalúa orientación óptima de huecos.",
            "Genera cuadro de superficies útiles/construidas, presupuesto BC3 y Memoria CTE.",
            "Calcula escalera en U verificando la Ley de Blondel y dibújala acotada.",
            "Ejecuta el Plan Checker comparando superficies del plano frente a la memoria.",
        ),
    ),
    ProfessionMode(
        id="interiorista",
        number=8,
        title_es="Interiorista y Diseñador de Espacios",
        title_en="Interior Architect & FF&E Specialist",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2800,
        rulepacks=("es_cte_sua_si",),
        tools=("cad_2d_symbol_arch", "bim_wall_int_gypsum", "bim_ceiling_grid_60x60", "bim_room_space_tag", "elec_lumen_une12464", "viz_pbr_material_tag", "viz_html_3d_viewer", "viz_slatted_bench", "bud_export_xlsx_formulas", "bud_purchase_order"),
        workflows=("wf_22_interior_ffe_schedule", "wf_04_plans_to_bc3_budget", "wf_23_shareable_3d_client_viewer"),
        prompts=(
            "Distribuye mobiliario minimalista, luminarias LED para 450 lux y falso techo 60x60.",
            "Extrae medición de pavimentos, revestimientos y orden de compra FF&E en Excel.",
            "Genera un banco paramétrico de costillas de madera para recepción corporativa.",
            "Exporta un visor web 3D autónomo HTML para compartir con el cliente.",
            "Verifica pasos libres accesibles de 0,80 m y círculos Ø1,50 m entre mobiliario.",
        ),
    ),
    ProfessionMode(
        id="ingeniero_telecom_ict",
        number=9,
        title_es="Ingeniero de Telecomunicaciones / ICT / FTTH",
        title_en="Telecommunications, ICT & FTTH Network Engineer",
        group="proyectos_especialidades",
        tone="normative_auditor",
        max_catalog_tokens=2900,
        rulepacks=("es_ict_rd346_2011",),
        tools=_pick_tools("telecom_ict", 11, ["doc_ict_memoria_tec"]),
        workflows=("wf_09_ict_project_visado_pack", "wf_24_ftth_gpon_link_audit", "wf_25_wifi7_indoor_planning"),
        example_preset="telecom_ict_building",
        prompts=(
            "Genera el esquema vertical ICT de un edificio de 20 viviendas con RITI, RITS, PAU y BAT.",
            "Calcula el balance óptico GPON 1:32 y verifica ocupación <=50% en canalización secundaria.",
            "Dibuja el alzado de un rack 19 pulgadas de 42U con ODF, switches PoE y SAI.",
            "Simula cobertura WiFi 7 interior y coloca puntos de acceso óptimos en techo.",
            "Empaqueta planos, memoria técnica ICT y checklist de visado COIT.",
        ),
    ),
    ProfessionMode(
        id="ingeniero_electrico",
        number=10,
        title_es="Ingeniero Eléctrico (BT/MT, REBT, Fotovoltaica y VE)",
        title_en="Electrical Power, REBT, Solar PV & EV Engineer",
        group="proyectos_especialidades",
        tone="normative_auditor",
        max_catalog_tokens=2900,
        rulepacks=("es_rebt_rd842_2002",),
        tools=_pick_tools("electrical_rebt", 11, ["doc_rebt_mtd_memoria"]),
        workflows=("wf_26_rebt_unifilar_and_mtd", "wf_27_rooftop_pv_and_ev_study", "wf_04_plans_to_bc3_budget"),
        example_preset="electrical_unifilar_12c",
        prompts=(
            "Traza esquema unifilar REBT de 12 circuitos con IGA, sobretensiones, diferenciales y PIAs.",
            "Dimensiona sección Cu, caída de tensión <=3% y corriente de cortocircuito Icc.",
            "Calcula instalación fotovoltaica en cubierta de 95 m² y circuito ITC-BT-52 de vehículo eléctrico.",
            "Verifica resistencia de puesta a tierra con picas de cobre <=37 Ohm.",
            "Redacta la Memoria Técnica de Diseño (MTD) eléctrica lista para tramitación.",
        ),
    ),
    ProfessionMode(
        id="ingeniero_mep",
        number=11,
        title_es="Ingeniero de Instalaciones MEP (HVAC, HS4/HS5, PCI)",
        title_en="MEP Building Services Engineer (HVAC, Plumbing, Fire)",
        group="proyectos_especialidades",
        tone="normative_auditor",
        max_catalog_tokens=2900,
        rulepacks=("es_cte_sua_si",),
        tools=_pick_tools("mep_installations", 12),
        workflows=("wf_28_mep_coordinated_routing", "wf_29_ripci_fire_protection_audit", "wf_04_plans_to_bc3_budget"),
        prompts=(
            "Calcula carga térmica HVAC, traza red ortogonal de conductos y equilibra caudales.",
            "Dimensiona red de agua fría/ACS según CTE DB-HS4 aplicando coeficiente de simultaneidad.",
            "Coloca BIEs de 25mm y rociadores verificando cobertura radial RIPCI en toda la planta.",
            "Evalúa transmitancia U de la envolvente térmica y calificación energética orientativa.",
            "Enruta bandejas y tuberías evitando obstáculos con el algoritmo óptimo A*.",
        ),
    ),
    ProfessionMode(
        id="ingeniero_estructural",
        number=12,
        title_es="Ingeniero Estructural (FEM, Acero EN 10365 y Hormigón)",
        title_en="Structural Engineer (FEM, Steel & Reinforced Concrete)",
        group="proyectos_especialidades",
        tone="normative_auditor",
        max_catalog_tokens=2900,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("structures", 11, ["doc_anexo_estructuras"]),
        workflows=("wf_30_structural_fem_and_footings", "wf_31_steel_portal_industrial", "wf_04_plans_to_bc3_budget"),
        prompts=(
            "Ejecuta simulación FEM Euler-Bernoulli de viga de 10 m con cargas puntuales y dibuja V(x), M(x) y flecha.",
            "Predimensiona pilares HA-25 y genera plano de planta + sección A-A de zapata aislada B500S.",
            "Compara cerchas Pratt, Warren y Howe de 18 m de luz con tabla de barras.",
            "Dibuja secciones laminadas IPE 300 y HEB 260 con inercias y módulos resistentes.",
            "Genera el Anexo Justificativo de Predimensionado Estructural con aviso técnico.",
        ),
    ),
    ProfessionMode(
        id="ingeniero_civil",
        number=13,
        title_es="Ingeniero Civil / Caminos (Trazado, Tierras e Hidrología)",
        title_en="Civil & Infrastructure Engineer",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2900,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("civil_gis", 12),
        workflows=("wf_07_survey_csv_to_earthwork", "wf_32_stormwater_drainage_net", "wf_04_plans_to_bc3_budget"),
        prompts=(
            "Genera topografía con curvas de nivel cada 0,5 m, explanación de plataforma y taludes.",
            "Calcula cubicación de desmonte y terraplén por método prismoidal con esponjamiento.",
            "Estima caudal punta pluvial por Método Racional y traza colector con pozos.",
            "Traza eje en planta, perfil longitudinal y sección transversal tipo Norma 3.1-IC.",
            "Diseña aparcamiento en superficie con plazas numeradas y reserva accesible PMR.",
        ),
    ),
    ProfessionMode(
        id="topografo_gis",
        number=14,
        title_es="Topógrafo / Especialista GIS y Catastro",
        title_en="Land Surveyor, GIS & Cadastral Specialist",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2800,
        rulepacks=("iso_19650_128_7200",),
        tools=("civ_topo_contour_map", "civ_crs_utm30_to_wgs84", "civ_cogo_stakeout_pts", "civ_geojson_export", "civ_parcel_subdivision", "civ_slope_gradient_chk", "civ_earthwork_prismoid", "prj_metadata_cadastral", "doc_acta_replanteo", "cad_2d_scale_bar"),
        workflows=("wf_07_survey_csv_to_earthwork", "wf_33_cadastral_gis_parcel_report", "wf_34_scan_to_bim_floorplan"),
        prompts=(
            "Transforma coordenadas de replanteo ETRS89 UTM Huso 30N (EPSG:25830) a WGS84 y GeoJSON.",
            "Procesa nube de puntos / levantamiento para generar curvas de nivel y tabla COGO.",
            "Ejecuta Scan-to-BIM RANSAC sobre nube de puntos interior y mide desviación.",
            "Subdivide parcela urbana verificando frente mínimo y genera Acta de Replanteo.",
            "Consulta parcela INSPIRE de Catastro y superpón linderos sobre el plano DXF.",
        ),
    ),
    ProfessionMode(
        id="ingeniero_mecanico",
        number=15,
        title_es="Ingeniero Mecánico / Diseñador Industrial",
        title_en="Mechanical & Industrial Design Engineer",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2900,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("mechanical_3d", 12),
        workflows=("wf_10_part_3d_dfm_cam_quote", "wf_35_gearbox_transmission_sheet", "wf_36_step_stl_release_pack"),
        prompts=(
            "Diseña transmisión de engranajes rectos ISO 53 (m=4.5, Z=28 y Z=16) con chavetero DIN 6885.",
            "Genera vistas ortogonales europeas, tolerancias GD&T ISO 1101 y cálculo de masa en acero.",
            "Ejecuta auditoría DFM de espesores mínimos y exporta sólido a STEP AP214 y STL.",
            "Calcula desarrollo de chapa metálica (flat pattern) y lista de tornillería ISO.",
            "Verifica ausencia de interferencias 3D entre subconjuntos del ensamblaje.",
        ),
    ),
    ProfessionMode(
        id="fabricacion_cnc",
        number=16,
        title_es="Fabricación / CNC / Corte Láser y Taller",
        title_en="CNC Machining, Sheet Nesting & Laser Fabrication",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2800,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("cam_fabrication", 12),
        workflows=("wf_10_part_3d_dfm_cam_quote", "wf_37_sheet_nesting_and_laser_gcode", "wf_38_workshop_cutlist_qr"),
        prompts=(
            "Anida 24 piezas sobre chapa de 2440x1220 mm maximizando el % de aprovechamiento.",
            "Genera G-code RS-274 de fresado 2.5D / corte láser con altura de seguridad y tiempos.",
            "Diseña carátula frontal CNC en aluminio AL-6061-T6 con ventana OLED y ranuras térmicas.",
            "Optimiza corte longitudinal de barras comerciales de 6 m y genera etiquetas QR.",
            "Calcula RPM de husillo, avance por diente y presupuesto completo de mecanizado.",
        ),
    ),
    ProfessionMode(
        id="maker_impresion3d",
        number=17,
        title_es="Maker / Impresión 3D y Prototipado Rápido",
        title_en="Maker & Additive Manufacturing (FDM/SLA)",
        group="proyectos_especialidades",
        tone="didactic",
        max_catalog_tokens=2700,
        rulepacks=("iso_19650_128_7200",),
        tools=("mec_solid_extrude_boss", "mec_export_stl_mesh", "mec_dfm_wall_audit", "cam_export_3mf_pack", "cam_mesh_watertight", "cam_3dprint_cost_est", "cam_3dprint_overhang", "cam_slicer_profile", "cam_cnc_front_panel", "viz_html_3d_viewer"),
        workflows=("wf_39_maker_stl_3mf_slicer_quote", "wf_10_part_3d_dfm_cam_quote", "wf_23_shareable_3d_client_viewer"),
        prompts=(
            "Extruye carcasa parametrizada, valida que la malla STL sea 100% estanca y empaqueta en 3MF.",
            "Estima gramos de filamento PETG, horas de impresión, soportes a 45° y coste en euros.",
            "Recomienda altura de capa, boquilla y % de relleno para una pieza funcional.",
            "Audita espesores mínimos de pared >=1,2 mm antes de enviar a OrcaSlicer/PrusaSlicer.",
            "Genera visor 3D HTML interactivo de la pieza antes de imprimirla.",
        ),
    ),
    ProfessionMode(
        id="electronica_pcb",
        number=18,
        title_es="Electrónica / PCB y Envolventes Mecatrónicas (KiCad)",
        title_en="Electronics, KiCad PCB & Mechatronic Enclosures",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2700,
        rulepacks=("es_rebt_rd842_2002",),
        tools=("cam_cnc_front_panel", "mec_export_step_ap214", "mec_motor_nema_mount", "mec_fastener_iso4014", "elec_spd_type2_surge", "elec_knx_domotic_bus", "ict_net_l2_l3_diagram", "bud_export_xlsx_formulas", "bud_purchase_order", "cam_qr_part_label"),
        workflows=("wf_40_pcb_enclosure_and_ebom", "wf_10_part_3d_dfm_cam_quote", "wf_36_step_stl_release_pack"),
        prompts=(
            "Genera placa frontal mecanizada CNC para PCB con conectores USB-C, RJ45, encoder y OLED.",
            "Exporta envolvente 3D en STEP AP214 compatible con KiCad 3D Viewer.",
            "Prepara BOM electrónica consolidada en Excel y etiqueta QR de trazabilidad de lote.",
            "Dibuja plantilla de taladros M3/M4 con separación de aislamiento eléctrico.",
            "Integra montaje de motor paso a paso NEMA 17 y ventilación térmica en chasis.",
        ),
    ),
    ProfessionMode(
        id="industrial_plantas_pid",
        number=19,
        title_es="Ingeniería Industrial y Plantas de Proceso (P&ID)",
        title_en="Process Plant, Piping & P&ID Engineer",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2800,
        rulepacks=("iso_19650_128_7200",),
        tools=("cad_2d_symbol_pid", "mep_hs4_cold_water_dn", "mep_plantroom_header", "mep_booster_pump_set", "mec_flange_bolt_circle", "mec_weld_iso2553_sym", "str_truss_pratt_roof", "str_steel_heb260_sec", "bud_takeoff_by_layer", "bud_purchase_order"),
        workflows=("wf_41_pid_diagram_and_mto", "wf_31_steel_portal_industrial", "wf_04_plans_to_bc3_budget"),
        prompts=(
            "Construye diagrama P&ID ISO 10628 con bombas centrífugas, intercambiador, válvulas PSV y transmisores.",
            "Extrae listado de equipos y Material Take-Off (MTO) de líneas de tubería.",
            "Dimensiona colector hidráulico principal y bridas circulares normalizadas.",
            "Diseña nave industrial soporte de planta con cerchas Pratt y perfiles HEB 260.",
            "Genera orden de compra técnica de válvulas e instrumentación en XLSX.",
        ),
    ),
    ProfessionMode(
        id="naval_maritimo",
        number=20,
        title_es="Ingeniería Naval y Marítima (Básico / Líneas de Casco)",
        title_en="Basic Naval Architecture & Hull Lines Inspection",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2700,
        rulepacks=("iso_19650_128_7200",),
        tools=("cad_2d_ellipse_poly", "cad_2d_spline" if "cad_2d_spline" in MODULAR_TOOL_CATALOG else "cad_2d_polygon_reg", "mec_solid_extrude_boss", "mec_part_mass_steel", "mec_export_step_ap214", "mec_export_stl_mesh", "cam_mesh_watertight", "cam_nesting_2d_sheet", "viz_export_glb_pbr", "viz_html_3d_viewer"),
        workflows=("wf_42_naval_hull_lines_and_hydro", "wf_37_sheet_nesting_and_laser_gcode", "wf_23_shareable_3d_client_viewer"),
        prompts=(
            "Traza secciones transversales de cuadernas y líneas de agua de disposición general.",
            "Valida estanqueidad hidrostática de la malla 3D del casco y calcula volumen desplazado.",
            "Anida planchas navales de acero en formato comercial para corte plasma CNC.",
            "Exporta geometría de casco a STEP AP214, STL y visor 3D HTML compartible.",
            "Calcula masa estructural y centro geométrico preliminar de sección maestra.",
        ),
    ),
    ProfessionMode(
        id="paisajismo_urbanismo",
        number=21,
        title_es="Paisajismo, Espacio Público y Planeamiento Urbano",
        title_en="Landscape Architecture & Urban Design",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2800,
        rulepacks=("es_cte_sua_si",),
        tools=("civ_topo_contour_map", "civ_green_zone_irri", "civ_streetlight_grid", "civ_parking_lot_pmr", "civ_parcel_subdivision", "civ_urban_setback_chk", "viz_sunpath_40n", "viz_solar_shadow_ray", "viz_slatted_bench", "doc_ficha_urbanistica"),
        workflows=("wf_43_urban_masterplan_and_solar", "wf_21_solar_bioclimatic_study", "wf_04_plans_to_bc3_budget"),
        prompts=(
            "Diseña parque urbano sobre topografía real con red de riego, alumbrado LED y bancos paramétricos.",
            "Verifica retranqueos, ocupación y edificabilidad generando la Ficha Urbanística.",
            "Estudia sombras de solsticio de invierno mediante carta solar estereográfica.",
            "Integra aparcamiento perimetral accesible PMR e itinerarios peatonales <=6%.",
            "Exporta cartografía del ámbito urbano a GeoJSON WGS84 y presupuesto BC3.",
        ),
    ),
    ProfessionMode(
        id="agricola_forestal",
        number=22,
        title_es="Ingeniería Agrícola, Regadío y Forestal",
        title_en="Agricultural, Irrigation & Forestry Engineering",
        group="proyectos_especialidades",
        tone="concise_executive",
        max_catalog_tokens=2700,
        rulepacks=("iso_19650_128_7200",),
        tools=("civ_agricultural_plot", "civ_topo_contour_map", "civ_slope_gradient_chk", "civ_crs_utm30_to_wgs84", "civ_hydro_rational_q", "civ_earthwork_prismoid", "civ_geojson_export", "mep_hs4_cold_water_dn", "str_truss_howe_timber", "elec_pv_rooftop_array"),
        workflows=("wf_44_agricultural_irrigation_gis", "wf_07_survey_csv_to_earthwork", "wf_27_rooftop_pv_and_ev_study"),
        prompts=(
            "Delimita parcela agrícola georreferenciada UTM ETRS89, calcula superficie y pendiente media.",
            "Dimensiona tubería principal de bombeo solar fotovoltaico para riego localizado.",
            "Diseña estructura modular de invernadero / nave agrícola y exporta parcelario GeoJSON.",
            "Estima escorrentía superficial de cuenca forestal mediante Método Racional.",
            "Calcula movimiento de tierras para balsa de riego y caminos rurales.",
        ),
    ),
    # --- Obra y Gestión (23–28) ---
    ProfessionMode(
        id="jefe_obra_presupuestos",
        number=23,
        title_es="Jefe de Obra / Mediciones, BC3 y Planificación 4D/5D",
        title_en="Construction Manager, Quantity Surveyor & 5D Planner",
        group="obra_gestion",
        tone="concise_executive",
        max_catalog_tokens=3000,
        rulepacks=("iso_19650_128_7200",),
        tools=_pick_tools("budgets_planning_5d", 9, ["doc_ess_seguridad_salud", "doc_rcd_residuos_obra", "doc_acta_replanteo"]),
        workflows=("wf_04_plans_to_bc3_budget", "wf_05_month_end_cert_invoice", "wf_45_site_progress_and_rcd"),
        prompts=(
            "Extrae mediciones completas del modelo y exporta presupuesto FIEBDC-3 (.bc3) y Excel con fórmulas.",
            "Genera certificación mensual de obra, desviación curva S y retención de garantía del 5%.",
            "Redacta Estudio de Seguridad y Salud (ESS), Gestión de Residuos (RCD) y Acta de Replanteo.",
            "Compara 3 ofertas económicas de contratistas y detecta partidas temerarias.",
            "Vincula capítulos de presupuesto a fases de obra 4D/5D.",
        ),
    ),
    ProfessionMode(
        id="licitaciones_ofertas",
        number=24,
        title_es="Licitaciones Públicas y Oferta Técnica",
        title_en="Public Tenders, RFP Analysis & Technical Bidding",
        group="obra_gestion",
        tone="concise_executive",
        max_catalog_tokens=2800,
        rulepacks=("iso_19650_128_7200",),
        tools=("doc_licitacion_matriz", "doc_oferta_tecnica", "doc_pcc_control_calidad", "doc_ess_seguridad_salud", "doc_rcd_residuos_obra", "bud_gantt_cashflow_5d", "bud_pem_to_pec_iva", "bud_bid_comparison", "prj_bep_execution_plan", "prj_risk_register"),
        workflows=("wf_08_tender_pdf_to_bid_matrix", "wf_04_plans_to_bc3_budget", "wf_46_public_tender_package"),
        prompts=(
            "Analiza el pliego técnico PDF, extrae requisitos puntuables y crea la Matriz de Cumplimiento.",
            "Estructura el borrador de Memoria Técnica de licitación con planificación Gantt y curva S.",
            "Prepara el Plan de Control de Calidad, Gestión Ambiental RCD y matriz de riesgos.",
            "Calcula oferta económica PEC + IVA verificando coherencia con el cuadro de precios.",
            "Genera checklist administrativo previo a presentación en Plataforma de Contratación.",
        ),
    ),
    ProfessionMode(
        id="perito_tasador",
        number=25,
        title_es="Perito Judicial / Tasador / Inspector ITE-IEE",
        title_en="Building Inspector (ITE/IEE), Forensics & Valuation",
        group="obra_gestion",
        tone="normative_auditor",
        max_catalog_tokens=2800,
        rulepacks=("es_cte_sua_si",),
        tools=("doc_ite_iee_inspeccion", "doc_tasacion_pericial", "qa_markup_pin_cad", "cad_2d_revcloud_box", "cad_2d_mleader_note", "bim_sua_turning_audit", "mep_envelope_u_value", "bud_ratio_eur_m2", "bud_takeoff_by_layer", "prj_metadata_cadastral"),
        workflows=("wf_47_ite_iee_pathology_report", "wf_48_real_estate_valuation_pack", "wf_20_architectural_cte_audit"),
        prompts=(
            "Marca grietas, humedades y patologías sobre el plano con nubes de revisión y pines X-DIAG.",
            "Genera el Informe de Inspección Técnica del Edificio (ITE/IEE) con presupuesto de subsanación.",
            "Calcula superficies verificadas y redacta informe de tasación pericial inmobiliaria.",
            "Evalúa deficiencias de accesibilidad CTE DB-SUA y envolvente energética en edificio existente.",
            "Vincula referencia catastral, fotografías geolocalizadas de obra y dictamen técnico.",
        ),
    ),
    ProfessionMode(
        id="facility_management",
        number=26,
        title_es="Facility Management / As-Built y Gemelo Digital",
        title_en="Facility Management, As-Built & COBie Digital Twin",
        group="obra_gestion",
        tone="concise_executive",
        max_catalog_tokens=2800,
        rulepacks=("iso_19650_128_7200",),
        tools=("doc_cobie_asset_sheet", "doc_libro_edificio", "qa_cobie_completeness", "bim_ifc4_export_model", "bim_room_space_tag", "viz_html_3d_viewer", "viz_export_glb_pbr", "bud_lifecycle_lcc_20y", "prj_archive_closeout", "elec_pv_rooftop_array"),
        workflows=("wf_49_asbuilt_cobie_handover", "wf_23_shareable_3d_client_viewer", "wf_12_versioned_project_backup"),
        prompts=(
            "Valida el modelo As-Built, extrae inventario de activos COBie y genera el Libro del Edificio.",
            "Publica visor web 3D ligero glTF/HTML para navegación de mantenimiento por planta.",
            "Estima el coste de ciclo de vida (LCC) a 20 años de instalaciones y envolvente.",
            "Audita completitud de etiquetas de equipos HVAC y cuadros eléctricos para entrega FM.",
            "Empaqueta cierre As-Built firmado con manifiesto de integridad SHA-256.",
        ),
    ),
    ProfessionMode(
        id="administracion_tramitacion",
        number=27,
        title_es="Administración / Licencias y Paquete de Visado",
        title_en="Permitting, Regulatory Filings & Professional Visado",
        group="obra_gestion",
        tone="normative_auditor",
        max_catalog_tokens=2800,
        rulepacks=("es_cte_sua_si", "es_rebt_rd842_2002", "es_ict_rd346_2011"),
        tools=("prj_visado_checklist", "prj_metadata_cadastral", "prj_deliverable_seal", "prj_drawing_register", "doc_ficha_urbanistica", "doc_cte_memoria_desc", "doc_cert_final_obra", "doc_rebt_mtd_memoria", "qa_rulepack_cte_sua", "qa_signoff_gate_chk"),
        workflows=("wf_50_municipal_license_expediente", "wf_09_ict_project_visado_pack", "wf_51_visado_colegial_bundle"),
        prompts=(
            "Prepara expediente completo de licencia municipal: ficha urbanística, memoria CTE e índice de planos.",
            "Verifica el checklist de visado colegial, sella documentos aprobados y genera ZIP de entrega.",
            "Comprueba cumplimiento simultáneo de rulepacks CTE DB-SUA, REBT e ICT antes de emitir.",
            "Genera borrador de Certificado Final de Obra y acta de recepción.",
            "Bloquea edición del expediente pasando su estado formal a 'Emitido'.",
        ),
    ),
    ProfessionMode(
        id="comercial_preventa",
        number=28,
        title_es="Comercial / Preventa (De Reunión a Propuesta + Plano)",
        title_en="Pre-Sales & Client Feasibility Proposal Generator",
        group="obra_gestion",
        tone="concise_executive",
        max_catalog_tokens=2800,
        rulepacks=("es_cte_sua_si",),
        tools=("prj_client_intake", "prj_fee_quote_calc", "bim_room_space_tag", "cad_lay_sheet_a3_iso", "bud_pem_to_pec_iva", "bud_ratio_eur_m2", "bud_feasibility_roi", "elec_pv_rooftop_array", "viz_html_3d_viewer", "doc_oferta_tecnica"),
        workflows=("wf_52_presales_brief_to_proposal", "wf_01_client_intake_iso19650", "wf_23_shareable_3d_client_viewer"),
        prompts=(
            "A partir de las notas del cliente, genera croquis acotado A3, presupuesto orientativo y propuesta de honorarios.",
            "Calcula viabilidad inmobiliaria, coste €/m² y ahorro solar anual para el dossier comercial.",
            "Exporta vista previa PNG, visor 3D HTML y PDF ejecutivo en 30 segundos durante la reunión.",
            "Prepara tres alternativas de distribución espacial puntuadas para presentar al promotor.",
            "Convierte propuesta aprobada directamente en expediente activo ISO 19650.",
        ),
    ),
)

MODES_BY_ID: dict[str, ProfessionMode] = {m.id: m for m in BUILTIN_28_MODES}


@dataclass
class ActiveModeSession:
    """Manages active stackable profession modes, custom YAML modes, and merged tool/rulepack profiles."""

    active_ids: list[str] = field(default_factory=lambda: ["arquitecto"])
    custom_modes: dict[str, ProfessionMode] = field(default_factory=dict)

    def load_custom_yaml_modes(self, modes_dir: Path | None = None) -> list[str]:
        root = modes_dir or (Path(__file__).resolve().parents[3] / "modes")
        loaded: list[str] = []
        if not root.exists():
            return loaded
        for yf in sorted(root.glob("*.yaml")):
            raw = yaml.safe_load(yf.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or "id" not in raw:
                continue
            mid = str(raw["id"])
            pm = ProfessionMode(
                id=mid,
                number=99,
                title_es=str(raw.get("title", mid)),
                title_en=str(raw.get("title", mid)),
                group="custom",
                tone=str(raw.get("tone", "concise_executive")),
                max_catalog_tokens=int(raw.get("max_catalog_tokens", 3000)),
                rulepacks=tuple(raw.get("rulepacks", ())),
                tools=tuple(t for t in raw.get("tools", ()) if t in MODULAR_TOOL_CATALOG),
                workflows=tuple(raw.get("workflows", ())),
                prompts=tuple(raw.get("prompts", ())),
            )
            self.custom_modes[mid] = pm
            loaded.append(mid)
        return loaded

    def all_modes(self) -> dict[str, ProfessionMode]:
        self.load_custom_yaml_modes()
        return {**MODES_BY_ID, **self.custom_modes}

    def set_modes(self, mode_or_modes: str | list[str]) -> dict[str, Any]:
        catalog = self.all_modes()
        requested = [mode_or_modes] if isinstance(mode_or_modes, str) else list(mode_or_modes)
        cleaned = [m.lower().strip() for m in requested if m.strip()]
        if not cleaned:
            raise ValueError("At least one mode ID must be provided.")
        for mid in cleaned:
            if mid not in catalog:
                raise KeyError(f"Unknown profession mode '{mid}'. Available: {sorted(catalog)}")
        self.active_ids = cleaned
        return self.get_active_profile()

    def get_active_profile(self) -> dict[str, Any]:
        catalog = self.all_modes()
        modes = [catalog[mid] for mid in self.active_ids if mid in catalog]
        merged_tools: list[str] = []
        merged_rules: list[str] = []
        merged_wfs: list[str] = []
        for m in modes:
            for t in m.tools:
                if t not in merged_tools:
                    merged_tools.append(t)
            for r in m.rulepacks:
                if r not in merged_rules:
                    merged_rules.append(r)
            for w in m.workflows:
                if w not in merged_wfs:
                    merged_wfs.append(w)

        tool_summaries = [
            {"name": t, "desc": MODULAR_TOOL_CATALOG[t].description}
            for t in merged_tools
            if t in MODULAR_TOOL_CATALOG
        ]
        cat_tokens = estimate_tokens(tool_summaries)
        return {
            "active_modes": [m.id for m in modes],
            "titles": [m.title_es for m in modes],
            "tone": modes[0].tone if modes else "concise_executive",
            "rulepacks": merged_rules,
            "active_tools": merged_tools,
            "tool_count": len(merged_tools),
            "suggested_workflows": merged_wfs,
            "catalog_tokens": cat_tokens,
            "budget_tokens": sum(m.max_catalog_tokens for m in modes),
        }


def compute_mode_catalog_tokens(mode: ProfessionMode) -> int:
    payload = [
        {"name": t, "description": MODULAR_TOOL_CATALOG[t].description, "schema": {"x": "num", "y": "num", "width": "num", "unit": "str"}}
        for t in mode.tools
        if t in MODULAR_TOOL_CATALOG
    ]
    return estimate_tokens(payload)


def autodetect_mode_from_context(
    prompt_text: str = "",
    layer_names: list[str] | None = None,
    filenames: list[str] | None = None,
) -> dict[str, Any]:
    """Suggest optimal profession mode(s) from user prompt, CAD layer prefixes, or workspace files."""
    blob = " ".join([prompt_text.lower(), " ".join(layer_names or []).lower(), " ".join(filenames or []).lower()])
    suggestions: list[str] = []
    keyword_map = [
        (("riti", "rits", "ict", "ftth", "gpon", "cat6"), "ingeniero_telecom_ict"),
        (("unifilar", "rebt", "iga", "picas", "fotovolta"), "ingeniero_electrico"),
        (("alumno", "pista", "tutor", "aprender"), "alumno"),
        (("rúbrica", "rubrica", "corregir", "plagio", "entregas"), "profesor"),
        (("ifc", "ids", "bcf", "iso 19650", "bep", "clash"), "bim_manager"),
        (("bc3", "presto", "certificación", "gantt", "rcd"), "jefe_obra_presupuestos"),
        (("cercha", "fem", "zapata", "ipe", "heb", "viga"), "ingeniero_estructural"),
        (("curvas de nivel", "topograf", "desmonte", "cogo"), "ingeniero_civil"),
        (("catastro", "utm", "epsg", "geojson"), "topografo_gis"),
        (("engranaje", "step", "gd&t", "chavetero"), "ingeniero_mecanico"),
        (("gcode", "g-code", "nesting", "cnc", "láser"), "fabricacion_cnc"),
        (("stl", "3mf", "filamento", "slicer"), "maker_impresion3d"),
        (("pliego", "licitaci", "oferta técnica"), "licitaciones_ofertas"),
        (("ite", "iee", "patolog", "tasaci"), "perito_tasador"),
        (("cobie", "as-built", "mantenimiento"), "facility_management"),
    ]
    for keys, mode_id in keyword_map:
        if any(k in blob for k in keys) and mode_id not in suggestions:
            suggestions.append(mode_id)
    if not suggestions:
        suggestions.append("arquitecto")
    return {
        "suggested_modes": suggestions[:3],
        "requires_user_confirmation": True,
        "confidence": 0.91 if len(suggestions) >= 1 else 0.65,
    }


GLOBAL_MODES = ActiveModeSession()
