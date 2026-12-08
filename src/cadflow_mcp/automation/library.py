"""62 Production-Ready Declarative Studio Workflows (`workflows/*.cadflow.yaml`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from cadflow_mcp.automation.engine import TriggerType, WorkflowSpec, WorkflowStep, WorkflowTrigger

# 62 real studio, academic, BIM, ICT, electrical, structural, civil, CNC, tender, and FM workflows
WORKFLOW_BLUEPRINTS: tuple[tuple[str, str, str, TriggerType, list[tuple[str, str, dict[str, Any]]]], ...] = (
    ("wf_01_client_intake_iso19650", "Recepción de encargo -> CDE ISO 19650 -> Cajetín", "jefe_estudio", "mcp_command", [("cde", "tool.prj_iso19650_cde_scaffold", {"label": "ENCARGO_01"}), ("sheet", "tool.cad_lay_sheet_a2_iso", {"label": "ENCARGO_01"})]),
    ("wf_02_client_dwg_clean_pdf", "DWG cliente -> Limpieza ISO -> PDF -> Respuesta Email", "delineante_cad", "watched_folder", [("qa", "qa.audit", {}), ("sheet", "tool.cad_lay_sheet_a3_iso", {"label": "CLEAN_DWG"}), ("pdf", "export.pdf", {"filename": "dwg_limpio.pdf"}), ("mail", "notify.email", {"subject": "Plano normalizado"})]),
    ("wf_03_ifc_ids_clash_bcf", "Modelo BIM -> IFC4 -> Validación IDS -> Clash -> BCF", "bim_manager", "git_event", [("base", "cad.preset", {"preset": "apartment_80m2"}), ("ifc", "tool.bim_ifc4_export_model", {}), ("clash", "tool.bim_ifc_clash_detect", {}), ("bcf", "tool.qa_export_bcf21_zip", {"label": "IFC_COORD"})]),
    ("wf_04_plans_to_bc3_budget", "Planos -> Mediciones -> FIEBDC-3 BC3 -> XLSX -> Oferta", "jefe_obra_presupuestos", "ui_button", [("plan", "cad.preset", {"preset": "apartment_80m2"}), ("bc3", "tool.bud_export_fiebdc_bc3", {}), ("xlsx", "tool.bud_export_xlsx_formulas", {})]),
    ("wf_05_month_end_cert_invoice", "Fin de mes -> Certificación -> Curva S 5D -> Facturae XML", "jefe_estudio", "cron", [("cert", "tool.bud_monthly_certif", {}), ("gantt", "tool.bud_gantt_cashflow_5d", {"count": 12}), ("inv", "tool.prj_facturae_v322_xml", {"count": 1, "value": 35.0})]),
    ("wf_06_classroom_batch_grade", "Entregas alumnos -> Auditoría -> Acta XLSX -> Feedback", "profesor", "watched_folder", [("sheet", "tool.cad_lay_sheet_a3_iso", {"label": "EXAM_KEY"}), ("qa", "tool.qa_health_score_100", {}), ("xlsx", "tool.bud_export_xlsx_formulas", {})]),
    ("wf_07_survey_csv_to_earthwork", "Levantamiento Topográfico -> TIN Curvas -> Cubicación Tierras", "ingeniero_civil", "watched_folder", [("topo", "tool.civ_topo_contour_map", {"width": 6.0, "depth": 5.0}), ("vol", "tool.civ_earthwork_prismoid", {"width": 8.0, "depth": 6.0, "value": 25.0}), ("geo", "tool.civ_geojson_export", {})]),
    ("wf_08_tender_pdf_to_bid_matrix", "Pliego Licitación -> Matriz Requisitos -> Memoria -> Checklist", "licitaciones_ofertas", "mcp_command", [("mat", "tool.doc_licitacion_matriz", {"label": "LIC_OBRA_PUBLICA"}), ("mem", "tool.doc_oferta_tecnica", {"label": "LIC_OBRA_PUBLICA"}), ("risk", "tool.prj_risk_register", {})]),
    ("wf_09_ict_project_visado_pack", "Proyecto ICT -> RITI/RITS -> Balance FO -> Visado COIT", "ingeniero_telecom_ict", "ui_button", [("ict", "cad.preset", {"preset": "telecom_ict_building"}), ("fo", "tool.ict_fiber_link_budget", {"width": 85.0, "count": 2}), ("mem", "tool.doc_ict_memoria_tec", {"label": "ICT_20V"}), ("vis", "tool.prj_visado_checklist", {})]),
    ("wf_10_part_3d_dfm_cam_quote", "Pieza 3D -> Auditoría DFM -> G-code + STL -> Presupuesto Taller", "ingeniero_mecanico", "mcp_command", [("cnc", "tool.cam_cnc_front_panel", {}), ("dfm", "tool.mec_dfm_wall_audit", {"width": 2.5}), ("gc", "tool.cam_gcode_25d_mill", {}), ("stl", "tool.mec_export_stl_mesh", {})]),
    ("wf_11_weekly_team_model_qa", "Revisión semanal modelos equipo -> Health Score -> Slack", "bim_manager", "cron", [("qa", "tool.qa_preflight_iso128", {}), ("iso", "rulepack.check", {"rulepack": "iso_19650_128_7200"}), ("slack", "notify.slack", {"to": "#bim-qa"})]),
    ("wf_12_versioned_project_backup", "Backup versionado de proyecto + Sello SHA-256", "jefe_estudio", "cron", [("snap", "tool.prj_snapshot_commit", {"label": "NIGHTLY"}), ("seal", "tool.prj_deliverable_seal", {}), ("bak", "tool.prj_backup_manifest", {})]),
    ("wf_13_student_guided_sheet", "Alumno: Plantilla A3 ISO + Guía de construcción", "alumno", "ui_button", [("lay", "tool.cad_lay_sheet_a3_iso", {"label": "PRACTICA_FP"}), ("chk", "tool.qa_closed_rooms_chk", {})]),
    ("wf_14_student_self_practice", "Alumno: Práctica autónoma con pre-chequeo ISO 128", "alumno", "mcp_command", [("pol", "tool.cad_2d_polygon_reg", {"count": 6}), ("dim", "tool.cad_2d_dim_chain_x", {}), ("qa", "tool.qa_text_legibility", {})]),
    ("wf_15_exam_variants_antipiracy", "Profesor: Generación de variantes anti-copia de examen", "profesor", "mcp_command", [("gear", "tool.mec_gear_spur_iso53", {"count": 4}), ("lay", "tool.cad_lay_sheet_a3_iso", {"label": "EXAM_VAR_A"})]),
    ("wf_16_forensic_similarity_audit", "Profesor: Auditoría forense RGPD de entregas en lote", "profesor", "ui_button", [("qa", "tool.qa_fidelity_roundtrip", {}), ("doc", "tool.doc_acta_recepcion", {"label": "ACTA_FORENSE"})]),
    ("wf_17_timed_exam_simulation", "Opositor: Supuesto cronometrado con autoevaluación", "opositor_examen", "ui_button", [("truss", "tool.str_truss_pratt_roof", {"width": 5.0}), ("qa", "tool.qa_health_score_100", {})]),
    ("wf_18_batch_layout_plotting", "Delineante: Publicación en lote de formatos ISO A1-A4", "delineante_cad", "ui_button", [("a3", "tool.cad_lay_sheet_a3_iso", {"label": "PLOT_SET"}), ("rev", "tool.cad_lay_rev_stamp_a", {"label": "REV_B"}), ("svg", "export.svg", {"filename": "sheet.svg"})]),
    ("wf_19_template_layer_migration", "Delineante: Migración de plantilla a estándar ISO 13567", "delineante_cad", "watched_folder", [("l1", "tool.cad_lyr_iso13567_arch", {}), ("l2", "tool.cad_lyr_iso13567_mep", {}), ("pur", "tool.qa_purge_unused_est", {})]),
    ("wf_20_architectural_cte_audit", "Arquitecto: Planta + Auditoría CTE DB-SUA y DB-SI", "arquitecto", "mcp_command", [("apt", "cad.preset", {"preset": "apartment_80m2"}), ("sua", "tool.bim_sua_turning_audit", {}), ("si", "tool.bim_dbsi_evacuation_chk", {"width": 12.0, "depth": 8.0})]),
    ("wf_21_solar_bioclimatic_study", "Arquitecto: Carta solar estereográfica + Ahorro FV", "arquitecto", "mcp_command", [("sun", "tool.viz_sunpath_40n", {}), ("pv", "tool.elec_pv_rooftop_array", {"width": 10.0, "depth": 8.0})]),
    ("wf_22_interior_ffe_schedule", "Interiorista: Mobiliario + Iluminación Lux + Pedido FF&E", "interiorista", "ui_button", [("sym", "tool.cad_2d_symbol_arch", {"label": "SOFA_3SEAT"}), ("lux", "tool.elec_lumen_une12464", {"width": 7.0, "depth": 5.0}), ("po", "tool.bud_purchase_order", {})]),
    ("wf_23_shareable_3d_client_viewer", "Visualización: Exportar glTF + Visor Web 3D HTML autónomo", "interiorista", "ui_button", [("box", "tool.mec_solid_extrude_boss", {"width": 5.0, "depth": 4.0}), ("glb", "tool.viz_export_glb_pbr", {}), ("htm", "tool.viz_html_3d_viewer", {"label": "CLIENT_3D"})]),
    ("wf_24_ftth_gpon_link_audit", "Telecom: Auditoría óptica FTTH/GPON 1:32 y canalización", "ingeniero_telecom_ict", "mcp_command", [("gpon", "tool.ict_gpon_splitter_loss", {"width": 450.0, "count": 4}), ("fill", "tool.ict_cat6a_conduit_fill", {"count": 6}), ("rule", "rulepack.check", {"rulepack": "es_ict_rd346_2011"})]),
    ("wf_25_wifi7_indoor_planning", "Telecom: Planificación de cobertura WiFi 7 y rack 19\"", "ingeniero_telecom_ict", "mcp_command", [("ap", "tool.ict_wifi7_coverage_map", {"count": 3}), ("rack", "tool.ict_rack_19_elevation", {"count": 4}), ("lbl", "tool.ict_tia568_patch_labels", {})]),
    ("wf_26_rebt_unifilar_and_mtd", "Eléctrico: Unifilar 12C + Cortocircuito + Memoria MTD", "ingeniero_electrico", "ui_button", [("uni", "cad.preset", {"preset": "electrical_unifilar_12c"}), ("icc", "tool.elec_icc_short_circuit", {"width": 18.0, "value": 6.0}), ("ear", "tool.elec_earthing_picas", {"count": 2}), ("mtd", "tool.doc_rebt_mtd_memoria", {"label": "MTD_BT"})]),
    ("wf_27_rooftop_pv_and_ev_study", "Eléctrico: Autoconsumo Fotovoltaico + Recarga VE ITC-BT-52", "ingeniero_electrico", "mcp_command", [("pv", "tool.elec_pv_rooftop_array", {"width": 12.0, "depth": 8.0}), ("ev", "tool.elec_rebt_ev_itc52", {"width": 22.0}), ("ess", "tool.elec_battery_ess_size", {})]),
    ("wf_28_mep_coordinated_routing", "MEP: Climatización HVAC + Agua HS4 + Saneamiento HS5", "ingeniero_mep", "mcp_command", [("load", "tool.mep_hvac_thermal_load", {"width": 10.0, "depth": 8.0}), ("duct", "tool.mep_hvac_supply_duct", {"width": 8.0, "depth": 5.0}), ("wat", "tool.mep_hs4_cold_water_dn", {"count": 6, "value": 5.0})]),
    ("wf_29_ripci_fire_protection_audit", "MEP: Cobertura BIEs 25mm + Rociadores + Extintores RIPCI", "ingeniero_mep", "mcp_command", [("bie", "tool.mep_ripci_bie_25mm", {}), ("spr", "tool.mep_ripci_sprinkler", {"x": 3.0, "y": 3.0}), ("ext", "tool.mep_ripci_extinguisher", {"x": 6.0, "y": 1.0})]),
    ("wf_30_structural_fem_and_footings", "Estructuras: Solver FEM Viga + Pilar HA-25 + Zapata B500S", "ingeniero_estructural", "ui_button", [("fem", "tool.str_fem_beam_euler", {"width": 8.0, "value": 14.0}), ("col", "tool.str_column_rc_axial", {"value": 18.0}), ("ftg", "tool.str_footing_isolated", {"width": 4.4}), ("doc", "tool.doc_anexo_estructuras", {"label": "CALC_EST"})]),
    ("wf_31_steel_portal_industrial", "Estructuras: Nave Industrial Acero IPE 300 / HEB 260 + Cercha", "ingeniero_estructural", "mcp_command", [("tr", "tool.str_truss_pratt_roof", {"width": 6.0}), ("ipe", "tool.str_steel_ipe300_sec", {"x": 25.0}), ("heb", "tool.str_steel_heb260_sec", {"x": 30.0})]),
    ("wf_32_stormwater_drainage_net", "Civil: Hidrología Racional + Colector Pluvial + Cunetas", "ingeniero_civil", "mcp_command", [("hyd", "tool.civ_hydro_rational_q", {"width": 80.0, "depth": 50.0, "value": 12.0}), ("sew", "tool.civ_sewer_manhole_run", {}), ("sec", "tool.civ_cross_section_typ", {})]),
    ("wf_33_cadastral_gis_parcel_report", "Topografía/GIS: Conversión UTM ETRS89 + Parcelario GeoJSON", "topografo_gis", "mcp_command", [("crs", "tool.civ_crs_utm30_to_wgs84", {}), ("sub", "tool.civ_parcel_subdivision", {}), ("geo", "tool.civ_geojson_export", {})]),
    ("wf_34_scan_to_bim_floorplan", "Topografía: Replanteo COGO + Modelo IFC4 de levantamiento", "topografo_gis", "watched_folder", [("cogo", "tool.civ_cogo_stakeout_pts", {}), ("wall", "tool.bim_wall_ext_cavity", {}), ("ifc", "tool.bim_ifc4_export_model", {})]),
    ("wf_35_gearbox_transmission_sheet", "Mecánica: Tren de Engranajes ISO 53 + Chavetero + Masa", "ingeniero_mecanico", "ui_button", [("g1", "tool.mec_gear_spur_iso53", {"count": 5}), ("kw", "tool.mec_keyway_din6885", {}), ("mass", "tool.mec_part_mass_steel", {"width": 8.0, "depth": 8.0, "value": 2.5})]),
    ("wf_36_step_stl_release_pack", "Mecánica: Liberación de pieza 3D en STEP AP214 + STL + GD&T", "ingeniero_mecanico", "git_event", [("ext", "tool.mec_solid_extrude_boss", {}), ("gdt", "tool.mec_gdt_position_fcf", {}), ("stp", "tool.mec_export_step_ap214", {}), ("stl", "tool.mec_export_stl_mesh", {})]),
    ("wf_37_sheet_nesting_and_laser_gcode", "CNC/Taller: Nesting de chapa 2440x1220 + G-code Corte Láser", "fabricacion_cnc", "ui_button", [("nest", "tool.cam_nesting_2d_sheet", {"count": 4}), ("las", "tool.cam_gcode_laser_kerf", {}), ("quo", "tool.cam_waterjet_quote", {})]),
    ("wf_38_workshop_cutlist_qr", "Taller: Optimización barras 6m + Etiquetado QR + Hoja Proceso", "fabricacion_cnc", "mcp_command", [("bars", "tool.cam_cutlist_1d_bars", {}), ("qr", "tool.cam_qr_part_label", {"label": "PART-QR-01"}), ("proc", "tool.cam_process_sheet", {})]),
    ("wf_39_maker_stl_3mf_slicer_quote", "Maker 3D: Verificación malla estanca + 3MF + Coste Filamento", "maker_impresion3d", "ui_button", [("sol", "tool.mec_solid_extrude_boss", {}), ("wt", "tool.cam_mesh_watertight", {}), ("mf", "tool.cam_export_3mf_pack", {}), ("cost", "tool.cam_3dprint_cost_est", {})]),
    ("wf_40_pcb_enclosure_and_ebom", "Electrónica: Carátula CNC PCB + STEP + BOM Excel", "electronica_pcb", "mcp_command", [("pnl", "tool.cam_cnc_front_panel", {}), ("stp", "tool.mec_export_step_ap214", {}), ("bom", "tool.bud_export_xlsx_formulas", {})]),
    ("wf_41_pid_diagram_and_mto", "Plantas P&ID: Simbología ISO 10628 + Colector + MTO", "industrial_plantas_pid", "mcp_command", [("pid", "tool.cad_2d_symbol_pid", {"label": "PID_PUMP_CENTRIF"}), ("hdr", "tool.mep_plantroom_header", {}), ("po", "tool.bud_purchase_order", {})]),
    ("wf_42_naval_hull_lines_and_hydro", "Naval: Cuadernas preliminares + Malla estanca + Masa acero", "naval_maritimo", "mcp_command", [("el", "tool.cad_2d_ellipse_poly", {"width": 14.0, "depth": 4.2}), ("wt", "tool.cam_mesh_watertight", {}), ("ms", "tool.mec_part_mass_steel", {"width": 14.0, "depth": 4.2})]),
    ("wf_43_urban_masterplan_and_solar", "Urbanismo: Parque + Alumbrado + Aparcamiento PMR + Ficha", "paisajismo_urbanismo", "ui_button", [("park", "tool.civ_parking_lot_pmr", {"count": 6}), ("grn", "tool.civ_green_zone_irri", {}), ("fic", "tool.doc_ficha_urbanistica", {"label": "SECTOR_SUR"})]),
    ("wf_44_agricultural_irrigation_gis", "Agrícola: Parcela UTM + Bombeo Solar FV + GeoJSON", "agricola_forestal", "mcp_command", [("agr", "tool.civ_agricultural_plot", {}), ("pv", "tool.elec_pv_rooftop_array", {}), ("geo", "tool.civ_geojson_export", {})]),
    ("wf_45_site_progress_and_rcd", "Obra: Acta Replanteo + Estudio Seguridad ESS + Residuos RCD", "jefe_obra_presupuestos", "mcp_command", [("rep", "tool.doc_acta_replanteo", {"label": "OBRA_01"}), ("ess", "tool.doc_ess_seguridad_salud", {"label": "OBRA_01"}), ("rcd", "tool.doc_rcd_residuos_obra", {"label": "OBRA_01"})]),
    ("wf_46_public_tender_package", "Licitación: Comparativo ofertas + Plan Calidad PCC + Gantt", "licitaciones_ofertas", "ui_button", [("cmp", "tool.bud_bid_comparison", {}), ("pcc", "tool.doc_pcc_control_calidad", {"label": "LIC_2026"}), ("gan", "tool.bud_gantt_cashflow_5d", {"count": 10})]),
    ("wf_47_ite_iee_pathology_report", "Inspección ITE/IEE: Marcado de patologías + Informe + Coste", "perito_tasador", "ui_button", [("pin", "tool.qa_markup_pin_cad", {"label": "FISURA_FACHADA"}), ("cld", "tool.cad_2d_revcloud_box", {}), ("ite", "tool.doc_ite_iee_inspeccion", {"label": "ITE_FINCA_14"})]),
    ("wf_48_real_estate_valuation_pack", "Tasación: Superficies cerradas + Ratio €/m² + Informe Pericial", "perito_tasador", "mcp_command", [("apt", "cad.preset", {"preset": "apartment_80m2"}), ("rat", "tool.bud_ratio_eur_m2", {}), ("tas", "tool.doc_tasacion_pericial", {"label": "TASACION_01"})]),
    ("wf_49_asbuilt_cobie_handover", "FM As-Built: IFC4 + Inventario COBie + Libro del Edificio", "facility_management", "mcp_command", [("ifc", "tool.bim_ifc4_export_model", {}), ("cob", "tool.doc_cobie_asset_sheet", {"label": "FM_HANDOVER"}), ("lib", "tool.doc_libro_edificio", {"label": "FM_HANDOVER"})]),
    ("wf_50_municipal_license_expediente", "Tramitación: Expediente Licencia Municipal + Check Normativo", "administracion_tramitacion", "ui_button", [("fic", "tool.doc_ficha_urbanistica", {"label": "LIC_MUNI"}), ("sua", "rulepack.check", {"rulepack": "es_cte_sua_si"}), ("reg", "tool.prj_drawing_register", {})]),
    ("wf_51_visado_colegial_bundle", "Visado Colegial: Gate QA >=85 + Firma Bandeja + Sello SHA-256", "administracion_tramitacion", "ui_button", [("gate", "tool.qa_signoff_gate_chk", {}), ("sub", "approval.submit", {"deliverable_id": "VIS-001", "title": "Proyecto Ejecución"}), ("seal", "tool.prj_deliverable_seal", {})]),
    ("wf_52_presales_brief_to_proposal", "Preventa: Croquis Planta + Viabilidad ROI + Propuesta Honorarios", "comercial_preventa", "ui_button", [("in", "tool.prj_client_intake", {"label": "LEAD_VIP"}), ("apt", "cad.preset", {"preset": "apartment_80m2"}), ("fee", "tool.prj_fee_quote_calc", {}), ("roi", "tool.bud_feasibility_roi", {})]),
    ("wf_53_voronoi_facade_fabrication", "Diseño Generativo: Fachada Voronoi + Nesting CNC + G-code", "arquitecto", "mcp_command", [("vor", "tool.viz_voronoi_pavilion", {}), ("nest", "tool.cam_nesting_2d_sheet", {}), ("gc", "tool.cam_gcode_laser_kerf", {})]),
    ("wf_54_kinetic_louver_sun_control", "Bioclimática: Lamas Cinéticas + Carta Solar + Transmitancia U", "arquitecto", "mcp_command", [("kin", "tool.viz_kinetic_louvers", {}), ("sun", "tool.viz_sunpath_40n", {}), ("uval", "tool.mep_envelope_u_value", {})]),
    ("wf_55_diagrid_canopy_structural", "Pabellón Diagrid + Simulación FEM + Exportación Omniverse USD", "ingeniero_estructural", "mcp_command", [("dia", "tool.viz_diagrid_canopy", {}), ("fem", "tool.str_fem_beam_euler", {"width": 12.0}), ("usd", "tool.viz_export_omniverse", {})]),
    ("wf_56_acoustic_auditorium_design", "Acústica: Techo Fonoabsorbente + Anexo DB-HR", "arquitecto", "mcp_command", [("ceil", "tool.bim_ceiling_grid_60x60", {}), ("doc", "tool.doc_anexo_acustica_hr", {"label": "AUDITORIO"})]),
    ("wf_57_email_attachment_dwg_triage", "Trigger Correo Entrante -> Auditoría DWG -> Ticket Revisión", "delineante_cad", "incoming_email", [("qa", "tool.qa_preflight_iso128", {}), ("tkt", "ticket.create", {"subject": "Revisión DWG Recibido"})]),
    ("wf_58_webhook_acc_bim360_sync", "Trigger Webhook ACC/Drive -> Validación IDS -> BCF", "bim_manager", "acc_drive", [("ifc", "tool.bim_ifc4_export_model", {}), ("ids", "tool.bim_ifc_ids_validator", {}), ("wh", "notify.webhook", {"subject": "ACC Sync OK"})]),
    ("wf_59_nightly_batch_pdf_archive", "Lote Nocturno: Exportación SVG/PNG/PDF + Manifiesto Backup", "delineante_cad", "cron", [("lay", "tool.cad_lay_sheet_a3_iso", {"label": "NIGHT_BATCH"}), ("png", "export.png", {"filename": "nightly.png"}), ("bak", "tool.prj_backup_manifest", {})]),
    ("wf_60_ev_parking_fleet_electrif", " Flota VE: Parking PMR + Recarga ITC-BT-52 + Fotovoltaica", "ingeniero_electrico", "mcp_command", [("pk", "tool.civ_parking_lot_pmr", {"count": 8}), ("ev", "tool.elec_rebt_ev_itc52", {"width": 30.0}), ("pv", "tool.elec_pv_rooftop_array", {"width": 14.0, "depth": 10.0})]),
    ("wf_61_retaining_wall_and_drainage", "Obra Civil: Muro Contención HA + Drenaje + Movimiento Tierras", "ingeniero_civil", "mcp_command", [("ret", "tool.str_retaining_wall_chk", {}), ("emb", "tool.civ_retaining_embank", {}), ("vol", "tool.civ_earthwork_prismoid", {})]),
    ("wf_62_full_studio_commission_e2e", "Ciclo Completo Estudio: Encargo -> BIM -> BC3 -> QA -> Facturae", "jefe_estudio", "ui_button", [("cde", "tool.prj_iso19650_cde_scaffold", {"label": "STUDIO_E2E"}), ("apt", "cad.preset", {"preset": "apartment_80m2"}), ("bc3", "tool.bud_export_fiebdc_bc3", {}), ("qa", "tool.qa_health_score_100", {}), ("inv", "tool.prj_facturae_v322_xml", {"count": 62, "value": 40.0})]),
)


def build_builtin_workflow_specs() -> dict[str, WorkflowSpec]:
    specs: dict[str, WorkflowSpec] = {}
    for wf_id, wf_name, mode_id, trig, step_tuples in WORKFLOW_BLUEPRINTS:
        steps = [
            WorkflowStep(id=s_id, action=s_act, params=s_params)
            for s_id, s_act, s_params in step_tuples
        ]
        specs[wf_id] = WorkflowSpec(
            id=wf_id,
            name=wf_name,
            category=mode_id,
            mode=mode_id,
            approved_to_activate=True,
            triggers=[WorkflowTrigger(type=trig)],
            steps=steps,
        )
    return specs


def materialize_workflows_to_disk(target_dir: str | Path | None = None) -> list[Path]:
    """Write all 62 declarative *.cadflow.yaml workflows to disk so users can inspect, edit, and run them."""
    root = Path(target_dir) if target_dir else (Path(__file__).resolve().parents[3] / "workflows")
    root.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for wf_id, spec in build_builtin_workflow_specs().items():
        dest = root / f"{wf_id}.cadflow.yaml"
        dest.write_text(yaml.safe_dump(spec.model_dump(), sort_keys=False, allow_unicode=True), encoding="utf-8")
        written.append(dest)
    return written
