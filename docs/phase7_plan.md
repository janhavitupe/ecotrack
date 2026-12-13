# EcoTrack — Phase 7 Plan
## Validation, uncertainty, spatial analysis (proposal weeks 13–16)

**Written:** 2026-12-13, **before any Phase 7 computation.** Any change after a run is added as a dated amendment in §7, with its reason. Code: `src/ecotrack/phase7.py` → `outputs/phase7/`.

**Inputs (all frozen):**
- `model_table_v1_region.csv` (SHA-256 `347dbb72…`);
- labels v1 region meta (F = 1.214; common-scale terms);
- Phase 1 Monte Carlo budget (`outputs/phase1/mc_budget.json`: total relative 1σ 0.230; headline 2.79 Mt/yr, 95% 1.79–4.36);
- Phase 6 out-of-fold predictions (`outputs/phase6/secondary/preds/`);
- waypoints from G4 (`outputs/feasibility/g4_waypoints.json`, OpenStreetMap positions).

**Map model:** C (plan §9.1 item 5), with D and D + fd for the model-choice spread. All maps are **out-of-fold** on 15 km blocks.

---

## 1. Validation across models (proposal item 7.1)

**What runs:** spatial block cross-validation for Ridge, Random Forest and XGBoost, on sets C and D. Label L-fd; splits: 15 km blocks, corridor transfer, PCMC. Phase 5 settings: XGBoost 400 trees, depth 4; Ridge α by inner group CV. Score: spatial R².

**Status:** descriptive. Phase 5 used Ridge and XGBoost only for the sign of the hypothesis effects, so this table is new.

**Expectation, written now:**
- C ≥ D on corridor and PCMC for all three model types. If so, the transfer advantage is not a Random Forest quirk.
- Ridge scores lower on blocks but extrapolates the fold-3 peak.

## 2. Uncertainty budget for the 1 km map (proposal item 7.2)

**Zones:** C1 Shivajinagar–Kasarwadi, C2 PCMC, C3 Dehu Road–Talegaon (the `cluster` column), the corridor, ≤ 25 km of the source, and the whole 30 km grid.

**What is estimated:** the zone total of C's map (multi-season mean, annual = midday ÷ F). Its uncertainty combines five relative 1σ terms by root-sum-square (RSS), treated as independent:

| # | Term | How it is estimated | What it covers |
|---|---|---|---|
| U1 | Common scale | 0.230, from the Phase 1 Monte Carlo (D18) | TROPOMI inversion (EMG fit, lifetime), wind, NOx:NO₂, CO₂:NOx ratio, EMG bias, annual factor |
| U2 | Label sampling | Σ cell `label_fd_sd` ÷ Σ label within the zone, averaged over seasons. Fully correlated, so this is an **upper** bound; the independent-cells lower bound is also reported | Satellite-day sampling noise in the label |
| U3 | ML reconstruction | \|Σ C out-of-fold − Σ label\| ÷ Σ label | How well the model reproduces the label in the zone (one realisation, used as a 1σ estimate) |
| U4 | Model choice | SD of zone totals across C, D and D + fd, ÷ the mean | Feature-set choice |
| U5 | Training randomness | SD of zone totals across C seeds 42, 1, 2, 3 (blocks15), ÷ the mean | RF seed |

**Rules:**
- **95% range:** lognormal, total × exp(±1.96·σ_ln) with σ_ln = ln(1 + RSS). This keeps the skew of the Phase 1 Monte Carlo.
- **Expectation, written now:** U1 dominates every zone larger than a cluster. The ML terms (U3–U5) matter only in C2 PCMC.
- **Scope:** RSS treats the terms as independent. U2 and U3 are not fully independent (both relate to the label), which is stated as a limitation.

## 3. Hotspot and residual maps (proposal item 7.3, first part)

**Hotspot definition:** the top 10% of cells (290 of 2,894) by multi-season annual emission density.

**Comparison:** C's hotspot cells vs the label's, by Jaccard overlap (cells in both ÷ cells in either). Also reported for D and D + fd, together with the number of hotspot cells in each zone.

**Rule written now:** "the map reproduces the label's hotspots" only if **Jaccard ≥ 0.6**.

**Maps:**
- C annual density with the corridor and waypoints marked;
- C's per-cell relative uncertainty (RSS of U1, the cell's U2, and the cell's |out-of-fold error| ÷ label);
- the residual map (C − label), already made in Phase 6, with waypoints added.

## 4. Negative-control reasoning at the waypoints (proposal item 7.3, second part)

**The proposal's idea:** traffic-dominated places (Nigdi, Dehu Road) have lower industrial NOx. So, at similar distance from the city, they should show **lower** emission density than the industrial waypoints (Dapodi, Kasarwadi, Akurdi).

**Measure:**
- at each of the 10 waypoints (OpenStreetMap position; nearest cell ≤ 1 km), take the mean over the 3 × 3 cells around it;
- use the **distance-detrended residual**: value minus a decreasing isotonic fit of density against distance to source, fitted on all cells;
- compute it for the label and for C;
- also the L-co ÷ L-fd ratio, descriptively.

**Resolvability check, applied first and fixed now:**
- The label has ~5 km effective resolution (Phase 3), so two places less than 5 km apart are not separate measurements.
- Every traffic–industrial pair is listed with its separation.
- A pair is **resolvable** only if it is ≥ 5 km apart.

**Prediction written now:**
- Mean residual (traffic: Nigdi, Dehu Road) < mean residual (industrial: Dapodi, Kasarwadi, Akurdi), in both the label and C.
- Judged only on resolvable pairs. If no pair is resolvable, the result is reported as **"not testable at this resolution"**, not as a pass or a fail.
- n = 2 vs 3, so there is no significance claim.

## 5. Not done in this phase (recorded now)

- **SAFAR/MPCB directional cross-check (proposal item 7.4):** needs station data that is not in the repository. It is deferred until the data are provided and will then be added under §7 as a dated amendment.
- **U-Net stretch model (proposal item 7.5):** not pursued. L-fd has 5 seasons and ~5 km effective resolution, so there is neither the temporal depth nor the fine spatial detail that a convolutional temporal model would need (Phase 5 §1.1). This is the proposal's decision point, decided now.

## 6. Outputs

- `outputs/phase7/phase7.json`;
- `outputs/phase7/figures/`: model comparison, uncertainty by zone, hotspot map, uncertainty map, waypoint residuals;
- the write-up in `docs/phase7_report.md` and findings §4j.

## 7. Amendments

**2026-12-13: written after the plan was committed (`aa0878f`), before any computation.** It makes §4 precise; no results had been seen.
- **Separation of a pair:** great-circle-equivalent distance between the two OpenStreetMap positions, not between grid cells. Nearest-cell rounding (≤ 0.56 km) could move a pair across the 5 km line.
- **How the prediction is judged:** for every resolvable traffic–industrial pair, it holds if the traffic residual is below the industrial residual.
  - **Holds:** in every resolvable pair, for both the label and C.
  - **Fails:** in any resolvable pair for either one.
  - **Not testable:** no resolvable pair exists.
  - The group means of §4 are reported alongside.
- **Hotspot count:** "290" in §3 is 10% of 2,894 rounded up, i.e. the 290 highest cells.
- **SD across models (U4) and seeds (U5):** sample SD (ddof = 1).
