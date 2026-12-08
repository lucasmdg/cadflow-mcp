# Cookbook: 12 Recetas Reales Paso a Paso

1. **Vivienda completa 80 m² + IFC4 + Presupuesto BC3 en 2 llamadas:** `cad_apply_preset("apartment_80m2")` → `cad_pro_extract_bom("artifacts/obra01")`.
2. **Proyecto ICT edificio 20 viviendas (RD 346/2011):** `cad_set_mode(["ingeniero_telecom_ict"])` → `cad_apply_preset("telecom_ict_building")` → `cad_check_compliance("es_ict_rd346_2011")`.
3. **Esquema unifilar REBT 12 circuitos:** `cad_apply_preset("electrical_unifilar_12c")` → `cad_check_compliance("es_rebt_rd842_2002")`.
4. **Tutoría docente sin regalar la solución:** `cad_student_scaffold("Ana Pérez")` → `cad_student_mentor_check(hint_level=2)`.
5. **Corrección masiva de 30 entregas con RGPD y similitud invariante:** `cad_professor_batch_grade(..., anonymize_gdpr=True)` + `cad_professor_similarity_check(...)`.
6. **Comparación visual Rev A vs Rev B:** `cad_pro_dwg_diff("revA.dxf", "revB.dxf", "diff_verde_rojo.png")`.
7. **Nube de puntos LiDAR a muros CAD (Scan-to-BIM):** `cad_scan_to_bim(points_xyz, "desviaciones_rmse.png")`.
8. **Boceto en papel a planta ortogonalizada:** `cad_sketch_to_plan("croquis.png")`.
9. **Enrutado MEP automático esquivando pilares (A*):** `cad_route_astar(start=(1,1), goal=(18,12), obstacles=[(6,4,8,9)])`.
10. **Anidado CNC en chapa 2440×1220 mm + G-code RS-274:** `cad_invoke_tool("cam_nesting_2d_sheet")` → `cad_convert_format("corte.gcode")`.
11. **Aprobación formal con bloqueo SHA-256:** `cad_approval_transition("EXP-01", "revision", "Jefe Estudio")` → `aprobado` → `emitido`.
12. **Factura electrónica española Facturae v3.2.2:** Descarga directa desde Studio UI (`/api/export/facturae`) o workflow `wf_62_full_studio_commission_e2e`.
