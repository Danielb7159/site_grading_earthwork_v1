# Site Grading, Cut/Fill Earthwork & Cost Model (`site_grading_earthwork_v1`)

## Overview
CAD-first civil grading and earthwork analysis for a 180m x 120m site with 6 building/equipment pads (`PAD-CTRL`, `PAD-PROC`, `PAD-STOR`, `PAD-SUB`, `PAD-TANK`, `PAD-WEIGH`), haul road corridor, drainage channel, and utility trench network.

## Pipeline (`CAD -> Earthwork & Cost -> Workbook & Audit`)
1. **Parametric CAD (`src/site_cad_engine.py`):** Builds `output/site_v1_layout.dxf` and `output/site_v1_geometry.json`, checking perimeter setbacks, pairwise pad clearance envelopes, and total utility trench length (`276.0 m`).
2. **Cut/Fill & Cost Engine (`src/earthwork_cost_engine.py`):** Computes cut and compacted fill volumes with swell (`1.25`) and compaction/shrinkage (`1.15`) factors, haulage trips and hours, and civil cost components (in KES), exporting `output/earthwork_v1_summary.json` and `output/site_v1_graded.dxf`.
3. **Sensitivity, Workbook & Audit (`src/build_and_audit_earthwork.py`):** Runs scenario and Monte Carlo cost sensitivity (`output/earthwork_v1_sensitivity.json`), builds `output/Site_Grading_Earthwork_Model_v1.xlsx` with dynamic formulas and an embedded chart (`output/site_v1_cost_dashboard.png`), and verifies deliverables (`FINAL STATUS: ALL CHECKS PASSED`).

## Key Baseline Metrics
* **Pads / Total Area:** 6 pads / `3,864.0 m2` (`14.0 m` min gap, 0 clearance overlaps, 0 setback violations)
* **Cut / Fill / Net Balance:** `2,336.8 m3` cut / `1,340.8 m3` fill / `794.88 m3` net balance
* **Haulage & Civil Cost:** `230` estimated truck trips / `4,864,719.00 KES` base civil cost

## Output Deliverables
* `output/site_v1_layout.dxf` & `output/site_v1_graded.dxf`
* `output/site_v1_geometry.json`, `output/earthwork_v1_summary.json` & `output/earthwork_v1_sensitivity.json`
* `output/Site_Grading_Earthwork_Model_v1.xlsx` & `output/site_v1_cost_dashboard.png`
