# Inteligencia Documental, Visión, Scan-to-BIM y Diseño Generativo

![Comparativa Scan-to-BIM RANSAC](assets/workflows/scan_to_bim_ransac.png)

## Capacidades Implementadas (`src/cadflow_mcp/intelligence/`)

1. **Parser de pliegos y memorias con citas (`parse_technical_document`):** Extrae superficies declaradas y cláusulas obligatorias con referencia exacta `archivo#P001`.
2. **RAG Normativo Local TF-IDF (`cad_rag_index` / `cad_rag_query`):** Indexa exclusivamente documentos aportados por el usuario con citas literales. *No redistribuye textos UNE/ISO con copyright.*
3. **Sketch-to-Plan (`cad_sketch_to_plan`):** Convierte bocetos a mano o escaneos en muros ortogonalizados Manhattan cerrados con cotas automáticas.
4. **Scan-to-BIM (`cad_scan_to_bim`):** Segmentación determinista RANSAC de nubes de puntos XYZ con cálculo de RMSE en milímetros y mapa de calor de desviaciones.
5. **Space Planning Multi-Objetivo (`cad_space_planning`):** Genera y puntúa alternativas de distribución según orientación solar sur y ajuste de áreas.
6. **Enrutado Óptimo A* (`cad_route_astar`):** Trazado ortogonal de bandejas, tuberías y conductos MEP esquivando pilares/obstáculos sobre grafos `networkx`.
7. **Diff Semántico y Plan Checker (`cad_semantic_diff`, `cad_plan_checker`):** Detecta contradicciones entre la superficie real delineada en CAD, la memoria descriptiva y el presupuesto BC3.

> **Aviso profesional:** AVISO TÉCNICO: Los cálculos, verificaciones normativas, mediciones y documentos generados por CADFlow MCP constituyen ayudas técnicas de predimensionado y automatización. La revisión final, firma y responsabilidad legal corresponden exclusivamente al técnico competente habilitado.
