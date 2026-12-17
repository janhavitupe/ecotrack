# EcoTrack

Meteorology-informed, multi-source satellite estimation of urban fossil-fuel CO₂ emissions
along the Shivajinagar → Talegaon Dabhade corridor (Old Mumbai–Pune Highway), Pune.
Study period: October 2019 – May 2024, October–May seasons.

- Proposal: [docs/EcoTrack_Project_Proposal.md](docs/EcoTrack_Project_Proposal.md)
- **Findings to date: [docs/findings.md](docs/findings.md)**
- Design decisions (changes from the proposal, with reasons): [docs/decisions.md](docs/decisions.md)
- **New here? Learning guide (everything from zero, chapters 1–14): [docs/guide/00_START_HERE.md](docs/guide/00_START_HERE.md)**
- **Phase 1 report: [docs/phase1_report.md](docs/phase1_report.md)**
- **Live demo (≈20 s): `python -m ecotrack.demo`** runs the core pipeline on the real data, satellite NO₂ → NOx emission → annual fossil CO₂, printing each step (writes only to `outputs/demo/`)
- **Project-stage-1 review pack ([docs/project_stage_1/](docs/project_stage_1/)):**
  - viva Q&A: [EcoTrack_Viva_QA.md](docs/project_stage_1/EcoTrack_Viva_QA.md);
  - every method with its literature source and proof that it works: [EcoTrack_Methodology_and_Validation.md](docs/project_stage_1/EcoTrack_Methodology_and_Validation.md);
  - step-by-step process log to the finished dataset, plus key findings: [EcoTrack_Process_Log_and_Key_Findings.md](docs/project_stage_1/EcoTrack_Process_Log_and_Key_Findings.md);
  - commands for the examiner demo: [EcoTrack_Examiner_Demo_Commands.md](docs/project_stage_1/EcoTrack_Examiner_Demo_Commands.md);
  - module-by-module code walkthrough (M1 acquisition to M8 ML), with code excerpts and real numbers: [EcoTrack_Code_Explained.md](docs/project_stage_1/EcoTrack_Code_Explained.md).

  `python -m ecotrack.show_results` prints every stage's headline result from the saved outputs in about 2 s. `python -m ecotrack.show_images` draws the raw satellite images, the rotated plume, the 1 km feature layers and the label into `outputs/examiner/` (about 20 s).
- **Phase 2 report: [docs/phase2_report.md](docs/phase2_report.md)**
- **Phase 3 report (labels): [docs/phase3_report.md](docs/phase3_report.md)**
- **Phase 4 report (regional training grid, model table, CV blocks): [docs/phase4_report.md](docs/phase4_report.md)** · **Analysis plan for the ML experiments: [docs/phase5_analysis_plan.md](docs/phase5_analysis_plan.md)** · **Phase 5 report (ML experiments, hypothesis tests, ablation): [docs/phase5_report.md](docs/phase5_report.md)**
- **Illustrated progress report (PDF, 25 pages, for faculty/panel): [docs/EcoTrack_Progress_Report.pdf](docs/EcoTrack_Progress_Report.pdf)**. Rebuild with `python -m ecotrack.progress_report`
- Current stage: **Phase 1 complete** (D8, D11, D12 await the guide's sign-off). **Phase 2 complete:** feature table **v2** frozen (268 cells × 40 months, 17 features, 0 missing; OpenStreetMap roads + industrial land from a Geofabrik extract, GRIP4 cross-check, correlation QA, SHA-256 in the meta file). Done: (NO₂ inversion, NOx → CO₂, inventory comparison, OCO check, TROPOMI CO sector constraint). Headline (Pune + PCMC, ≤ 25 km; after D19): **2.79 Mt fossil CO₂/yr annual mean [95%: 1.79–4.36]** (midday Oct–May rate 3.39 [2.26–5.08]). **Phase 3 built:** labels v1 (1,340 cell-seasons; L-fd from NO₂, noise ceiling 0.97; L-co from CO, spatial-only, 0.75; D16/D21 await the guide). **Phase 4 done:** regional training grid (2,894 cells, D22), model table, 15 km CV blocks from the label-error variogram (D23, ~13 independent areas). **Phase 5 complete:** frozen ML experiments run (`outputs/phase5/results.json`, 151 min); NO₂ locates emissions beyond geography on `L-co` (H4, *p* = 0.02), all features predict beyond radial distance (H3, *p* = 0.04), while CO (H2a/b) and activity layers (H1, *p* = 0.63) add no detectable skill at ~5 km label resolution (reasons in [phase5_report.md §1.1](docs/phase5_report.md)); no feature predicts an unseen season (block-CV temporal R² is season identification, corrected 2026-12-12). **Exploratory (done):** wind-aware CO (multi-year flux divergence) adds +0.011 spatial R² (X1, *p* = 0.01), where raw CO added nothing; the gain vanishes when the wind is shuffled between days (so it is real transport signal), but the EDGAR/ODIAC inventories don't back it; roads smoothed to 5 km add only +0.002 ([findings §4f](docs/findings.md)). **Phase 6 complete** ([phase6_report.md](docs/phase6_report.md)): nested-CV tuning of D picks the most flexible Random Forest in every fold. It gains +0.005 to +0.014 spatial R² on nearby cells but loses 0.128 on the PCMC hotspot, so the frozen setting stays the main model ([findings §4g](docs/findings.md)). Secondary comparisons ([findings §4h](docs/findings.md)): D's weaker transfer comes mainly from the road layers (removing them recovers +0.19 PCMC spatial R²); post-hoc wind-aware CO improves D on every split (blocks 0.908 → 0.944, PCMC 0.443 → 0.742); plain C still transfers best (corridor 0.970, PCMC 0.821), so no single model is best everywhere. Interpretation ([findings §4i](docs/findings.md)): NO₂ carries the model; D's PCMC error rises with road length (ρ = +0.90); C's out-of-fold 1 km map gives 2.63 Mt CO₂/yr within 25 km (label 2.61) but flattens the central-Pune peak. **Phase 7 complete** ([phase7_report.md](docs/phase7_report.md)): C's 1 km map gives **2.63 Mt CO₂/yr [95%: 1.71–4.05]** within 25 km and 0.56 [0.37–0.86] for the corridor. The uncertainty is mostly the Phase 1 city-scale budget; C's transfer advantage holds for Ridge, RF and XGBoost; C places hotspots less well than D + wind-aware CO (Jaccard 0.53 vs 0.66). The traffic-vs-industrial negative control fails (an NO₂-based label sees traffic NOx too). SAFAR/MPCB check deferred (no station data). Next: Phase 8 write-up (viva guide chapter, report PDFs); guide review of D8/D11/D12/D16/D19/D21–D24. See [docs/findings.md §8](docs/findings.md)
- **Overall architecture, Phase 1 + Phase 2 (compact, Figma-importable): [docs/figures/architecture_p1p2.svg](docs/figures/architecture_p1p2.svg) · [PNG](docs/figures/architecture_p1p2.png)**. Rebuild with `python docs/figures/make_architecture_p1p2.py`
- **Real-time dashboard flow: the user picks a present-day date and clicks a cell, and the machine fetches live data and processes it (headings only; Figma-importable): [docs/figures/cell_click_flow.svg](docs/figures/cell_click_flow.svg) · [PNG](docs/figures/cell_click_flow.png)**. Rebuild with `python docs/figures/make_cell_click_flow.py`
- **System architecture: what the user does (select a grid cell) and what the machine does, every step from preprocessing to the output (Figma-importable): [docs/figures/system_architecture.svg](docs/figures/system_architecture.svg) · [PNG](docs/figures/system_architecture.png)**. Rebuild with `python docs/figures/make_system_architecture.py`
- **Methodology tree diagram (datasets → image / numerical → processing → estimation → ML → outputs; Figma-importable): [docs/figures/methodology_tree.svg](docs/figures/methodology_tree.svg) · [PNG](docs/figures/methodology_tree.png)**. Rebuild with `python docs/figures/make_methodology_tree.py`
- Datasets + methodology architecture diagram (for the guide; Figma-importable SVG, OCO excluded): [docs/figures/architecture_diagram.svg](docs/figures/architecture_diagram.svg) · PNG: [architecture_diagram.png](docs/figures/architecture_diagram.png). Rebuild with `python docs/figures/make_architecture_diagram.py`. One-page compact version: [methodology_compact.svg](docs/figures/methodology_compact.svg) / [.png](docs/figures/methodology_compact.png) (`python docs/figures/make_methodology_compact.py`)
- Feasibility memo for the guide: [docs/feasibility_memo.md](docs/feasibility_memo.md) · Weeks 0–2 checklist: [docs/week1_checklist.md](docs/week1_checklist.md)
- Research log: [docs/research_log.md](docs/research_log.md)
- Data dictionary (feature table columns): [docs/data_dictionary.md](docs/data_dictionary.md)
- Phase 3 design note (labels; for guide review): [docs/phase3_design.md](docs/phase3_design.md)

## Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
earthengine authenticate
```

## Layout
```
configs/study.yaml     every threshold and region definition (single source of truth)
src/ecotrack/          package: config, geometry, grid (Phase 2), features (Phase 2 table), acquire/ (TROPOMI, ERA5, OCO, EDGAR, ODIAC), feasibility/ (G1–G4),
                       inversion/ (EMG, flux divergence, CO2 conversion, OCO check, CO ratio); later: grid, labels, models, validate
tests/                 synthetic-plume recovery tests for the inversion methods (python -m pytest)
data/raw, data/interim not in git (recreated by the acquire scripts); data/processed (frozen feature table) is committed
outputs/               figures, tables, feasibility results
docs/                  proposal, decisions, research log, checklists
archive/               superseded first-draft scripts, kept for reference
```
