# Motor de Automatización de Estudio y 62 Workflows (`*.cadflow.yaml`)

![Constructor visual de workflows en Studio UI](assets/ui/05_workflows_dark.png)

CADFlow incluye un motor declarativo validado por JSON Schema (`workflows/workflow.schema.json`) con cola persistente SQLite, checkpoints de reanudación, reintentos con *exponential backoff*, supervisión multi-agente (`Planner → Drafter → Checker → Estimator → Documenter → Coordinator`) y compilador de lenguaje natural a YAML (`cad_workflow_from_prompt`, que **jamás** activa un flujo sin `approved_to_activate: true` humano).

## Comandos CLI

```bash
uv run cadflow workflow list
uv run cadflow workflow validate workflows/wf_01_client_intake_iso19650.cadflow.yaml
uv run cadflow workflow run wf_62_full_studio_commission_e2e
```

## Catálogo de 62 Workflows Incluidos

| ID | Nombre | Modo | Trigger | Pasos |
| :--- | :--- | :--- | :---: | :---: |
| `wf_01_client_intake_iso19650` | Recepción de encargo -> CDE ISO 19650 -> Cajetín | `jefe_estudio` | `mcp_command` | 2 |
| `wf_02_client_dwg_clean_pdf` | DWG cliente -> Limpieza ISO -> PDF -> Respuesta Email | `delineante_cad` | `watched_folder` | 4 |
| `wf_03_ifc_ids_clash_bcf` | Modelo BIM -> IFC4 -> Validación IDS -> Clash -> BCF | `bim_manager` | `git_event` | 4 |
| `wf_04_plans_to_bc3_budget` | Planos -> Mediciones -> FIEBDC-3 BC3 -> XLSX -> Oferta | `jefe_obra_presupuestos` | `ui_button` | 3 |
| `wf_05_month_end_cert_invoice` | Fin de mes -> Certificación -> Curva S 5D -> Facturae XML | `jefe_estudio` | `cron` | 3 |
| `wf_06_classroom_batch_grade` | Entregas alumnos -> Auditoría -> Acta XLSX -> Feedback | `profesor` | `watched_folder` | 3 |
| `wf_07_survey_csv_to_earthwork` | Levantamiento Topográfico -> TIN Curvas -> Cubicación Tierras | `ingeniero_civil` | `watched_folder` | 3 |
| `wf_08_tender_pdf_to_bid_matrix` | Pliego Licitación -> Matriz Requisitos -> Memoria -> Checklist | `licitaciones_ofertas` | `mcp_command` | 3 |
| `wf_09_ict_project_visado_pack` | Proyecto ICT -> RITI/RITS -> Balance FO -> Visado COIT | `ingeniero_telecom_ict` | `ui_button` | 4 |
| `wf_10_part_3d_dfm_cam_quote` | Pieza 3D -> Auditoría DFM -> G-code + STL -> Presupuesto Taller | `ingeniero_mecanico` | `mcp_command` | 4 |
| `wf_11_weekly_team_model_qa` | Revisión semanal modelos equipo -> Health Score -> Slack | `bim_manager` | `cron` | 3 |
| `wf_12_versioned_project_backup` | Backup versionado de proyecto + Sello SHA-256 | `jefe_estudio` | `cron` | 3 |
| `wf_13_student_guided_sheet` | Alumno: Plantilla A3 ISO + Guía de construcción | `alumno` | `ui_button` | 2 |
| `wf_14_student_self_practice` | Alumno: Práctica autónoma con pre-chequeo ISO 128 | `alumno` | `mcp_command` | 3 |
| `wf_15_exam_variants_antipiracy` | Profesor: Generación de variantes anti-copia de examen | `profesor` | `mcp_command` | 2 |
| `wf_16_forensic_similarity_audit` | Profesor: Auditoría forense RGPD de entregas en lote | `profesor` | `ui_button` | 2 |
| `wf_17_timed_exam_simulation` | Opositor: Supuesto cronometrado con autoevaluación | `opositor_examen` | `ui_button` | 2 |
| `wf_18_batch_layout_plotting` | Delineante: Publicación en lote de formatos ISO A1-A4 | `delineante_cad` | `ui_button` | 3 |
| `wf_19_template_layer_migration` | Delineante: Migración de plantilla a estándar ISO 13567 | `delineante_cad` | `watched_folder` | 3 |
| `wf_20_architectural_cte_audit` | Arquitecto: Planta + Auditoría CTE DB-SUA y DB-SI | `arquitecto` | `mcp_command` | 3 |
| `wf_21_solar_bioclimatic_study` | Arquitecto: Carta solar estereográfica + Ahorro FV | `arquitecto` | `mcp_command` | 2 |
| `wf_22_interior_ffe_schedule` | Interiorista: Mobiliario + Iluminación Lux + Pedido FF&E | `interiorista` | `ui_button` | 3 |
| `wf_23_shareable_3d_client_viewer` | Visualización: Exportar glTF + Visor Web 3D HTML autónomo | `interiorista` | `ui_button` | 3 |
| `wf_24_ftth_gpon_link_audit` | Telecom: Auditoría óptica FTTH/GPON 1:32 y canalización | `ingeniero_telecom_ict` | `mcp_command` | 3 |
| `wf_25_wifi7_indoor_planning` | Telecom: Planificación de cobertura WiFi 7 y rack 19" | `ingeniero_telecom_ict` | `mcp_command` | 3 |
| `wf_26_rebt_unifilar_and_mtd` | Eléctrico: Unifilar 12C + Cortocircuito + Memoria MTD | `ingeniero_electrico` | `ui_button` | 4 |
| `wf_27_rooftop_pv_and_ev_study` | Eléctrico: Autoconsumo Fotovoltaico + Recarga VE ITC-BT-52 | `ingeniero_electrico` | `mcp_command` | 3 |
| `wf_28_mep_coordinated_routing` | MEP: Climatización HVAC + Agua HS4 + Saneamiento HS5 | `ingeniero_mep` | `mcp_command` | 3 |
| `wf_29_ripci_fire_protection_audit` | MEP: Cobertura BIEs 25mm + Rociadores + Extintores RIPCI | `ingeniero_mep` | `mcp_command` | 3 |
| `wf_30_structural_fem_and_footings` | Estructuras: Solver FEM Viga + Pilar HA-25 + Zapata B500S | `ingeniero_estructural` | `ui_button` | 4 |
| `wf_31_steel_portal_industrial` | Estructuras: Nave Industrial Acero IPE 300 / HEB 260 + Cercha | `ingeniero_estructural` | `mcp_command` | 3 |
| `wf_32_stormwater_drainage_net` | Civil: Hidrología Racional + Colector Pluvial + Cunetas | `ingeniero_civil` | `mcp_command` | 3 |
| `wf_33_cadastral_gis_parcel_report` | Topografía/GIS: Conversión UTM ETRS89 + Parcelario GeoJSON | `topografo_gis` | `mcp_command` | 3 |
| `wf_34_scan_to_bim_floorplan` | Topografía: Replanteo COGO + Modelo IFC4 de levantamiento | `topografo_gis` | `watched_folder` | 3 |
| `wf_35_gearbox_transmission_sheet` | Mecánica: Tren de Engranajes ISO 53 + Chavetero + Masa | `ingeniero_mecanico` | `ui_button` | 3 |
| `wf_36_step_stl_release_pack` | Mecánica: Liberación de pieza 3D en STEP AP214 + STL + GD&T | `ingeniero_mecanico` | `git_event` | 4 |
| `wf_37_sheet_nesting_and_laser_gcode` | CNC/Taller: Nesting de chapa 2440x1220 + G-code Corte Láser | `fabricacion_cnc` | `ui_button` | 3 |
| `wf_38_workshop_cutlist_qr` | Taller: Optimización barras 6m + Etiquetado QR + Hoja Proceso | `fabricacion_cnc` | `mcp_command` | 3 |
| `wf_39_maker_stl_3mf_slicer_quote` | Maker 3D: Verificación malla estanca + 3MF + Coste Filamento | `maker_impresion3d` | `ui_button` | 4 |
| `wf_40_pcb_enclosure_and_ebom` | Electrónica: Carátula CNC PCB + STEP + BOM Excel | `electronica_pcb` | `mcp_command` | 3 |
| `wf_41_pid_diagram_and_mto` | Plantas P&ID: Simbología ISO 10628 + Colector + MTO | `industrial_plantas_pid` | `mcp_command` | 3 |
| `wf_42_naval_hull_lines_and_hydro` | Naval: Cuadernas preliminares + Malla estanca + Masa acero | `naval_maritimo` | `mcp_command` | 3 |
| `wf_43_urban_masterplan_and_solar` | Urbanismo: Parque + Alumbrado + Aparcamiento PMR + Ficha | `paisajismo_urbanismo` | `ui_button` | 3 |
| `wf_44_agricultural_irrigation_gis` | Agrícola: Parcela UTM + Bombeo Solar FV + GeoJSON | `agricola_forestal` | `mcp_command` | 3 |
| `wf_45_site_progress_and_rcd` | Obra: Acta Replanteo + Estudio Seguridad ESS + Residuos RCD | `jefe_obra_presupuestos` | `mcp_command` | 3 |
| `wf_46_public_tender_package` | Licitación: Comparativo ofertas + Plan Calidad PCC + Gantt | `licitaciones_ofertas` | `ui_button` | 3 |
| `wf_47_ite_iee_pathology_report` | Inspección ITE/IEE: Marcado de patologías + Informe + Coste | `perito_tasador` | `ui_button` | 3 |
| `wf_48_real_estate_valuation_pack` | Tasación: Superficies cerradas + Ratio €/m² + Informe Pericial | `perito_tasador` | `mcp_command` | 3 |
| `wf_49_asbuilt_cobie_handover` | FM As-Built: IFC4 + Inventario COBie + Libro del Edificio | `facility_management` | `mcp_command` | 3 |
| `wf_50_municipal_license_expediente` | Tramitación: Expediente Licencia Municipal + Check Normativo | `administracion_tramitacion` | `ui_button` | 3 |
| `wf_51_visado_colegial_bundle` | Visado Colegial: Gate QA >=85 + Firma Bandeja + Sello SHA-256 | `administracion_tramitacion` | `ui_button` | 3 |
| `wf_52_presales_brief_to_proposal` | Preventa: Croquis Planta + Viabilidad ROI + Propuesta Honorarios | `comercial_preventa` | `ui_button` | 4 |
| `wf_53_voronoi_facade_fabrication` | Diseño Generativo: Fachada Voronoi + Nesting CNC + G-code | `arquitecto` | `mcp_command` | 3 |
| `wf_54_kinetic_louver_sun_control` | Bioclimática: Lamas Cinéticas + Carta Solar + Transmitancia U | `arquitecto` | `mcp_command` | 3 |
| `wf_55_diagrid_canopy_structural` | Pabellón Diagrid + Simulación FEM + Exportación Omniverse USD | `ingeniero_estructural` | `mcp_command` | 3 |
| `wf_56_acoustic_auditorium_design` | Acústica: Techo Fonoabsorbente + Anexo DB-HR | `arquitecto` | `mcp_command` | 2 |
| `wf_57_email_attachment_dwg_triage` | Trigger Correo Entrante -> Auditoría DWG -> Ticket Revisión | `delineante_cad` | `incoming_email` | 2 |
| `wf_58_webhook_acc_bim360_sync` | Trigger Webhook ACC/Drive -> Validación IDS -> BCF | `bim_manager` | `acc_drive` | 3 |
| `wf_59_nightly_batch_pdf_archive` | Lote Nocturno: Exportación SVG/PNG/PDF + Manifiesto Backup | `delineante_cad` | `cron` | 3 |
| `wf_60_ev_parking_fleet_electrif` |  Flota VE: Parking PMR + Recarga ITC-BT-52 + Fotovoltaica | `ingeniero_electrico` | `mcp_command` | 3 |
| `wf_61_retaining_wall_and_drainage` | Obra Civil: Muro Contención HA + Drenaje + Movimiento Tierras | `ingeniero_civil` | `mcp_command` | 3 |
| `wf_62_full_studio_commission_e2e` | Ciclo Completo Estudio: Encargo -> BIM -> BC3 -> QA -> Facturae | `jefe_estudio` | `ui_button` | 5 |
