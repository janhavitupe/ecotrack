# Chapter 15 — The Machine Learning: Training, Evaluation and Testing (Phases 5–7)

This chapter is the complete record of the machine-learning part of EcoTrack: what was trained, how it was tested, every result that matters, what went wrong and was corrected, and what is still open. Every number comes from a saved output file (listed in §15.13). It is written so you can explain each step in the viva.

**Detailed sources:**
- [phase5_analysis_plan.md](../phase5_analysis_plan.md) (the frozen rules);
- [phase5_report.md](../phase5_report.md), [phase6_report.md](../phase6_report.md), [phase7_report.md](../phase7_report.md);
- [findings.md §4e–4j](../findings.md).

---

## 15.1 What the ML is for, in one paragraph

Phase 1 measured Pune's total fossil CO₂ from satellites: **2.79 Mt/yr**, 95% range 1.79–4.36. Phase 3 turned that into a **label**: a CO₂ value for every 1 km cell and every season. The ML asks:

> Can multi-source satellite and map data (NO₂, CO, weather, night lights, land cover, roads, industry) predict where the emissions are, including in places the model has never seen?

And, the project's real research question:

> Does adding more data sources improve that prediction beyond what NO₂ and location alone give?

---

## 15.2 The data the models learn from

**Rows:** **2,894 cells × 5 seasons = 14,470 rows.**
- A cell is a 1 km square within 30 km of central Pune: the regional grid, decision D22. It includes the 268 corridor cells.
- A season is October–May of 2019-20, 2020-21, 2021-22, 2022-23 and 2023-24.
- File: `data/processed/model_table_v1_region.csv`, SHA-256 `347dbb72…`. The hash is checked at the start of every run.

**Two labels (targets):**

| Label | Built from | What it is | Noise ceiling (best possible R²) |
|---|---|---|---|
| **L-fd** (primary) | NO₂ flux divergence × city NOx × CO₂:NOx ratio | t CO₂/km²/yr per cell and season | 0.99 region, 0.97 corridor |
| **L-co** (independent check) | CO flux divergence | one value per cell (spatial only, D21) | 0.78 region, 0.75 corridor |

Two facts about L-fd shape everything that follows:
1. **It is smooth.** It comes from a ~5 km satellite map, so neighbouring 1 km cells are nearly copies.
2. **Its time signal is just 5 numbers.** Every cell's 5 seasons are the same pattern × one city-wide multiplier per season: 0.700, 0.972, 1.183, 1.075, 1.070. The SD across cells is 3 × 10⁻¹⁶, i.e. exactly the same.

**Features, grouped into the experiments** (cumulative, as in the proposal):

| Set | Adds | Columns |
|---|---|---|
| **N0** (null) | geography only | distance to source, x, y |
| **A** | NO₂ | `no2` |
| **B** | + CO | `co_norm` |
| **C** | + weather + HCHO | wind speed, wind direction (sin, cos), boundary-layer height, fraction of east-south-east wind days, temperature, solar radiation, HCHO |
| **D** | + human activity | night lights (VIIRS), NDVI, NDBI, 4 road-length layers, industrial land fraction |
| **N1** (control) | D with feature rows shuffled | breaks every feature–label link; should score ≈ 0 |

On L-co, `co_norm` is removed (CO built the label) and B does not exist.

---

## 15.3 Rules first: pre-registration

**Before any model was trained,** the analysis plan was written and committed as `e243d7c`. It fixed:
- the experiments;
- the splits;
- the metrics;
- the decision rule;
- seven written predictions (P1–P7).

**Why:** with ~4 experiments × 2 labels × 4 splits, something always "wins" by chance. Fixing the rules first means a result cannot be chosen after seeing it.

**Changes after the freeze** are dated amendments, each written **before** the run it affects:
- plan §9.1 items 1–5, for Phase 6;
- `phase7_plan.md` and its §7 amendment, for Phase 7.

---

## 15.4 Models and training

| Model | Settings (fixed, no per-experiment tuning) | Role |
|---|---|---|
| **Random Forest** | 500 trees, min_samples_leaf 5, max_features 0.5, seed 42 | **primary**: all decisions use it |
| XGBoost | 400 trees, depth 4, learning rate 0.05, subsample 0.8, colsample 0.8, seed 42 | robustness check |
| Ridge regression | standardised features; α chosen by inner cross-validation on training blocks | linear floor / robustness |

**Training procedure, every time:**
1. **Fit on training rows only.** Every model sits behind a StandardScaler, fitted on the training rows only.
2. **Predict the held-out rows.**
3. **Collect the out-of-fold predictions.** After all folds, every row has exactly one prediction made by a model that never saw it.
4. **Score once,** on the pooled out-of-fold predictions.

**Hyperparameters:**
- Fixed in advance. Tuning happened only once, in Phase 6 (§15.9), by nested CV, and was not allowed to decide between experiments.
- Ridge's α is the one setting chosen inside training, by an inner GroupKFold on 15 km blocks.

---

## 15.5 How the data was split (testing)

**Why not a random split:**
- The label's **errors** stay correlated up to about **15 km**. This was measured from a variogram of 30 bootstrap label maps (D23).
- With a random split, test cells sit next to training cells and share their errors. The scores would look excellent and mean nothing.

**Four splits, each asking a different question** (cell counts from the model table):

| Split | Train | Test | Question |
|---|---|---|---|
| **1. 15 km spatial blocks** (main) | 4 of 5 folds (~2,315 cells) | 5th fold (577–582 cells), rotated so every cell is tested once | Can it predict an area it hasn't seen? |
| **2. Corridor transfer** | 2,626 cells outside the corridor | 268 corridor cells | Does it work on our corridor without training on it? |
| **3. PCMC hold-out** | 2,600 cells more than 5 km from PCMC | 63 PCMC cells (231 buffer cells unused) | Can it find a hotspot it has never seen? |
| **4. Leave-one-season-out (LOSO)** | 4 seasons | the 5th season, rotated 5 times | Can it predict an unseen year? |

**Details:**
- **Blocks:** the map is cut into 23 squares of 15 km and dealt into 5 folds of nearly equal size. All 5 seasons of a cell stay in the same fold.
- **Small test sets:**
  - corridor transfer has 7 uneven blocks, effectively 3–4 areas;
  - PCMC is effectively **one area**, so it is a case study with no significance claims.
- **LOSO** is read on temporal skill only: the held-out season's cells are in training, so spatial skill would be leaked.
- **No permanent "locked" test set.** Block cross-validation makes every cell a test cell once, and the corridor and PCMC splits are external tests on areas never trained on. This is standard practice for spatial data.

**Robustness splits:**
- 10 km and 20 km blocks;
- the 15 km blocks without fold 3.

Fold 3 holds the central-Pune peak: 139 of its 2,890 rows are above every training value.

---

## 15.6 How results were scored (evaluation)

**Metrics:**
- R², RMSE and MAE on held-out rows.
- **Spatial R²:** R² of the 5-season **cell means** across held-out cells. It answers "does it get *where* right?"
- **Temporal R²:** R² of each row's difference from its cell mean. It answers "does it get *when* right?"
- **Skill over N0:** ΔR² = R²(experiment) − R²(geography only).
- **Ceiling-normalised R²:** R² ÷ the label's noise ceiling.

**After Phase 5, models are compared on spatial R²** (plan §9.1 item 2). The block-CV temporal score turned out to be season recognition (§15.8).

**The decision rule:** a group permutation test.
- **Question:** does feature group G add skill to a base model?
- **Steps:**
  1. Fit base + G with the real G and record the score.
  2. Refit 99 times with G replaced by a **rotated map** (rotated or mirrored about the city). A rotated map keeps its smoothness but stops lining up with the label.
  3. Effect = real score − mean of the 99. *p* = (1 + number of rotations scoring ≥ real) ÷ 100.
  4. G adds skill only if *p* ≤ 0.05.
- **For time (H2b),** CO is instead swapped between seasons using all 119 non-identity season orders, so *p* = (1 + k) ÷ 120.

**The decision rule was itself tested before use,** on fake labels where the true answer is "no effect":

| Candidate rule | False alarms on fake labels |
|---|---|
| Bootstrap of the difference between two experiments | **7 of 9** |
| Same, corrected by a shuffled twin | 2 of 9 |
| Row-shuffling nulls | 8 of 13 (smooth maps), 2 of 5 (H2b) |
| **Rotation nulls (adopted)** | **1 of 20 (5%) on smooth random maps; 0 of 5 for H2b** |

This is why the rule can be trusted: it was checked on labels where the right answer is known.

---

## 15.7 Phase 5 results: the pre-registered experiments

**Run:** 151 min, exactly as frozen. Output: `outputs/phase5/results.json`.

### Primary hypotheses (the only significance claims)

| # | Question | Observed | Rotated nulls (mean ± SD) | Effect | *p* | Verdict |
|---|---|---|---|---|---|---|
| **H1** | Activity layers add spatial skill (L-fd) | 0.9569 | 0.9572 ± 0.0014 | −0.0004 | 0.63 | no detectable effect |
| **H2a** | CO adds spatial skill (L-fd) | 0.9572 | 0.9585 ± 0.0014 | −0.0013 | 0.83 | no detectable effect |
| **H2b** | CO adds temporal skill (L-fd, LOSO) | −0.3416 | −0.1341 ± 0.2426 | −0.2075 | 0.80 | no detectable effect |
| **H3** | All D features predict beyond a distance curve | 0.7757 | 0.6618 ± 0.0683 | **+0.1139** | **0.04** | **significant** |
| **H4** | NO₂ locates emissions on L-co (which never used NO₂) | 0.8290 | 0.7985 | **+0.0305** | **0.02** | **significant** |

**Robustness** (Ridge, XGBoost, 10 km and 20 km blocks, no fold 3):
- H3 and H4 keep their positive sign in every variant.
- H1 and H2a flip sign between variants, which fits "no effect".

### Descriptive scores (Random Forest)

L-fd, spatial R². Brackets are 95% block-bootstrap intervals (§15.12).

| Set | 15 km blocks | Corridor transfer | PCMC hold-out | LOSO temporal R² |
|---|---|---|---|---|
| N0 geography | 0.890 [0.795, 0.935] | 0.927 | −6.730 | −0.558 |
| N1 shuffled | −0.164 [−0.734, −0.106] | −1.389 | −17.545 | −0.962 |
| A NO₂ | 0.899 [0.834, 0.927] | 0.949 | 0.757 | −1.044 |
| B + CO | 0.891 [0.829, 0.922] | 0.951 | 0.763 | −2.758 |
| C + weather | 0.895 [0.836, 0.930] | **0.970** [0.918, 0.988] | **0.821** | −0.991 |
| D + activity | **0.908** [0.852, 0.937] | 0.941 [0.854, 0.973] | 0.443 | −0.686 |

**Reading:**
- **Controls behave correctly.** Shuffled features (N1) collapse; geography alone (N0) can't find the PCMC hotspot (−6.7).
- **NO₂ alone (A) finds PCMC** (0.757).
- **Adding activity layers (D) makes PCMC worse** (0.821 → 0.443).
- **Every set is negative on unseen seasons.**
- **On the 15 km blocks, the intervals of A–D all overlap.** The differences between sets are small compared with how much the score varies between areas.

### Ablation (D minus one group; drop in pooled R² on 15 km blocks)

| Group removed | NO₂ | weather + HCHO | night lights | CO | roads | land cover | industrial land |
|---|---|---|---|---|---|---|---|
| Drop | **0.084** | 0.036 | 0.007 | 0.004 | 0.002 | 0.002 | 0.001 |

### The seven written predictions

| # | Prediction | Outcome |
|---|---|---|
| P1 | A scores high on L-fd (built from NO₂) | confirmed (0.899) |
| P2 | CO adds no spatial skill | confirmed (*p* 0.83) |
| P3 | CO may add a little temporal skill | not found (*p* 0.80) |
| P4 | H1 and H3 significant; activity layers place PCMC | **partly wrong:** H3 yes, H1 no; NO₂ + weather place PCMC |
| P5 | N1 ≈ 0; H4 significant | confirmed |
| P6 | NDBI contributes little | confirmed |
| P7 | L-co scores lower but similar as a share of its ceiling | partly (lower share too) |

---

## 15.8 Why H1, H2a and H2b came out null, and a correction

These are post-hoc diagnostics, in `outputs/phase5/null_diagnostics.json`.
- **H1 (activity layers):** geography + NO₂ already reach spatial R² 0.958 against a ceiling of 0.99. What is left correlates with the activity layers at most |ρ| 0.21. The best possible gain is ≈ 0.0018, about one null SD, so it is too small to detect. The label is also ~5 km smooth, so 1 km road detail has nothing to match.
- **H2a (CO in space):**
  - only 14.7% of CO's variation is spatial (NO₂ 85.8%);
  - CO's map correlates 0.86 with NO₂, so it adds little new;
  - its correlation with what is left is 0.06.
- **H2b (CO in time):**
  - LOSO has only 5 multipliers to predict;
  - CO's season means move *against* them (r = −0.29; NO₂ +0.77);
  - adding CO pushed held-out 2022-23 to 1.397 when the truth was 1.075.

**Correction (made 2026-12-12).** On the 15 km blocks, C and D showed temporal R² of 0.76–0.84, which looked like "weather predicts time". The test that settled it:
- a bare **season ID** with geography + NO₂ scores **0.915**;
- geography + all of C scores 0.920.

So the model was **recognising which season a row is from**, not forecasting. The claim was withdrawn; temporal skill is judged only on LOSO, where everything is negative.

---

## 15.9 Phase 6: tuning (training improvements)

**Rule:** tuning is done once, on D (the pre-registered "best": largest pooled ΔR² over N0, +0.0667 vs C +0.0498), with **nested** cross-validation.

**Procedure:**
- For each outer fold, every setting is scored by an inner GroupKFold(5) on 15 km blocks, using training rows only.
- Grid: min_samples_leaf {1, 3, 5, 10, 20} × max_features {0.33, 0.5, 0.75, 1.0}. Inner fits use 200 trees.
- The winner is refitted with 500 trees and scored on the outer test fold.

**Result:** the most flexible setting (leaf 1, all features) won in all 12 outer folds.

| Split | Spatial R², frozen → tuned |
|---|---|
| 15 km blocks | 0.908 → **0.913** |
| Corridor transfer | 0.932 → **0.940** |
| PCMC | 0.450 → **0.322** |
| LOSO temporal | −0.46 → **−1.08** |

**Decision:** tuning helps on nearby cells and hurts in new areas and seasons, so **the frozen settings stay**.

**Found along the way:** five weather columns take one value per season, so they split rows identically. Which one a tree picks depends on rounding, and this alone moves D's LOSO score by about ±0.2. Measured and reported (`scaler_check.json`).

---

## 15.10 Phase 6: comparisons, ablation and interpretation

### Secondary comparisons

Fixed in plan §9.1 item 4 before running.
- **Reproduction:** C and D were re-run and matched Phase 5 to 3 × 10⁻¹⁶.
- **Noise yardstick (refits with 3 extra seeds):** ≤ 0.0005 on blocks and corridor.

| Variant | 15 km blocks | Corridor | PCMC | LOSO temporal |
|---|---|---|---|---|
| C | 0.895 | **0.970** | **0.821** | −0.99 |
| D | 0.908 | 0.941 | 0.443 | −0.69 |
| D + wind-aware CO *(post-hoc)* | **0.944** | 0.951 | 0.742 | **−0.41** |
| D minus 4 season-only weather columns | 0.907 | 0.939 | 0.415 | −1.02 |

**Why D transfers worse:**
- Removing D's **roads** recovers +0.188 of the 0.378 PCMC gap.
- Removing night lights recovers +0.053.
- The season-only weather columns are not the cause (≤ 0.002).

### Interpretation

**Permutation importance** (drop in spatial R² when a group is shuffled):

| Group | C | D | D + wind-aware CO |
|---|---|---|---|
| NO₂ | **0.749** | **0.543** | 0.365 |
| night lights | — | 0.051 | 0.042 |
| wind-aware CO | — | — | 0.085 |
| roads | — | 0.006 | — |
| raw CO | 0.013 | — | — |

NO₂ carries the model. That is expected, because L-fd is built from NO₂, and it is why H4 (NO₂ on the CO label) matters.

**Error maps:**
- On the 63 PCMC cells, D's extra error over C rises with road length: ρ = **+0.90**. The pre-set bar was 0.3, so it passes.
- **Why:** in the training area, dense roads mean central Pune. At PCMC they don't, so D over-predicts dense-road cells by ~300–450 t/km²/yr.

**Predicted vs observed:** `outputs/phase6/interpret/figures/pred_vs_obs.png`. On the 15 km blocks, predictions level off at ~3,500–3,800 t/km²/yr even where the label reaches 4,700.

---

## 15.11 Phase 7: validation, uncertainty and testing the map

Every rule was fixed in `phase7_plan.md` (commit `aa0878f`) before computing.

**1. Is the result just Random Forest?**

| Split | Model type | C | D |
|---|---|---|---|
| Corridor transfer | Ridge | 0.959 | 0.937 |
| Corridor transfer | Random Forest | 0.970 | 0.941 |
| Corridor transfer | XGBoost | 0.972 | 0.943 |
| PCMC | Ridge | 0.778 | 0.395 |
| PCMC | Random Forest | 0.821 | 0.443 |
| PCMC | XGBoost | 0.840 | 0.282 |

C beats D in all 6 transfer comparisons. My guess that Ridge would score lower on the blocks was **wrong**: it scored 0.909, ahead of Random Forest's 0.895.

**2. Uncertainty of the final map** (model C, out-of-fold, annual):

| Zone | Map total | 95% range |
|---|---|---|
| Within 25 km | **2.63 Mt CO₂/yr** | 1.71–4.05 |
| Corridor | **0.56 Mt/yr** | 0.37–0.86 |

- The range comes mostly from the Phase 1 city-scale uncertainty (23%). The ML terms add ≤ 3% for the corridor and larger zones, 7–8% in the C1 and C2 clusters, and 17.8% at Dehu Road–Talegaon (C3).
- **Check against Phase 1:** consistent with the headline of 2.79 [1.79–4.36], but not independent of it.

**3. Hotspots:**
- C's top 290 cells overlap the label's at Jaccard 0.53 (cells in both ÷ cells in either). The bar was 0.6, so C **fails**.
- D gets 0.61 and D + wind-aware CO 0.66.
- **The trade-off:** C is best for new areas but worst at placing hotspots.

**4. Negative control** (traffic vs industrial waypoints):
- **Prediction:** after removing distance, traffic areas should be lower. **Fails:** 1 of 4 testable pairs for the label, 0 of 4 for C.
- **Probable reason:** the label is NO₂-based, and traffic emits NOx too. Nigdi–Akurdi is 1.8 km apart, below the label's ~5 km resolution, so it couldn't be tested.

**5. Decisions (D24):**
- **Map model:** C, because it transfers best.
- **U-Net:** not pursued (only 5 seasons and ~5 km labels).
- **SAFAR/MPCB cross-check:** deferred until there is station data.

---

## 15.12 Is the ML actually finished? The checklist

Checked on 2026-12-13 against the proposal (Phases 5–7) and the frozen plan:

| Item | Status | Where |
|---|---|---|
| Experiments A → D, both labels, all splits | done | Phase 5 |
| Controls N0, N1 | done | Phase 5 |
| Primary tests H1–H4 with a calibrated rule | done | Phase 5 |
| Robustness (Ridge, XGBoost, 10/20 km blocks, no fold 3) | done | Phase 5 |
| Feature-group ablation | done | Phase 5, Phase 6 |
| Hyperparameter tuning on the best configuration (nested) | done | Phase 6 |
| Full comparison, predicted-vs-observed plots | done | Phase 6 |
| Spatial block CV across all models | done | Phase 7 |
| Uncertainty budget, hotspot and residual maps | done | Phase 7 |
| **Plan §4.2: Ridge shown for fold 3** | **was missing; closed 2026-12-13** | `ml_closeout.json` |
| **Plan §4.2 / §9: block-bootstrap intervals on the scores** | **was missing; closed 2026-12-13** | `ml_closeout.json` |
| SAFAR/MPCB directional check | **open:** needs station data | D24 |
| Guide sign-off on decisions D8, D11, D12, D16, D19, D21–D24 | **open** | — |

**The two late items, and a correction they caused:**
- **Fold 3** (central-Pune peak), on the 139 rows above every training value:

  | Model | Prediction ÷ label (C) | Fold-3 spatial R² (C) |
  |---|---|---|
  | Ridge | 0.81 | 0.939 |
  | Random Forest | 0.79 | 0.917 |
  | XGBoost | 0.82 | 0.946 |

  Ridge could extrapolate in principle but stays just as low. So the peak flattening is **not only a "trees can't extrapolate" limit**, as Phase 6 first said. The smooth features rise less steeply than the label at the peak. The Phase 6 report and findings were corrected.
- **Intervals:** 1,000 resamples of the 15 km test blocks. They are wide (A–D all ≈ 0.83–0.94 on blocks), which fits the plan's decision to treat these scores as point estimates and leave significance to the permutation tests.

**Answer: yes, the machine learning is complete.** Every experiment, test, tuning and validation the proposal and the plan call for has been run and reported. The two reporting items found missing on review are now closed. What remains is outside the ML: station data for the SAFAR/MPCB check, and the guide's sign-off.

---

## 15.13 Honest weaknesses: likely viva questions

**"NO₂ wins because the label is made from NO₂, isn't that circular?"**
Partly, yes, and we say so (prediction P1). That is why the independent label L-co exists. On L-co, NO₂ still adds skill beyond geography (H4, *p* = 0.02, robust in all variants).

**"2,894 cells sounds like a lot. Is it?"**
No. The label is ~5 km smooth, so there are only ~13 independent areas. "No detectable effect" means the effect is smaller than this data can see, not that it is zero.

**"Your label is a model output, not ground truth."**
Correct. The ML learns to reproduce an inversion product. Agreement with Phase 1 (2.63 vs 2.61 Mt) shows consistency, not accuracy. Accuracy rests on the Phase 1 checks: synthetic plumes, two inversion methods, and inventories.

**"Your 'best' model D wasn't best on any split."**
True. The rule was fixed before results and kept, so tuning was done on D. The map uses C, for a documented reason (transfer), decided before mapping (D24).

**"Wind-aware CO improved everything. Why isn't it the headline?"**
- It was chosen after seeing Phase 5.
- It uses the same flux-divergence method as the label.
- Its gain without location columns is three times its gain with them, so part of it stands in for location.

Its effect is real (a shuffled-wind control removes it), but it is labelled post-hoc.

**"Why didn't you use a random train/test split?"**
Label errors stay correlated up to ~15 km. A random split lets the model copy its neighbours. We sized the blocks from that error range.

**"How do you know your significance test works?"**
It was run on fake labels with no real effect: 1 false alarm in 20 (5%). The alternatives gave 7 of 9 or 8 of 13.

**"Can the model predict next year?"**
No. Every set is negative on leave-one-season-out. The label's time signal is 5 city-wide numbers, and two seasons (2019-20 with COVID, and 2021-22) are outside the others' range.

---

## 15.14 Files and commands

| Step | Command (`$env:ECOTRACK_GRID="region"` first) | Output |
|---|---|---|
| Phase 5 experiments | `python -m ecotrack.experiments` | `outputs/phase5/results.json`, `oof_predictions.csv`, `figures/` |
| Why the nulls | `python -m ecotrack.phase5_diagnostics` | `outputs/phase5/null_diagnostics.json` |
| Exploratory CO / activity | `python -m ecotrack.explore_features`, `explore_tests`, `explore_construction` | `outputs/exploratory/` |
| Tuning | `python -m ecotrack.tuning` (491 min) | `outputs/phase6/tuning.json` |
| Comparisons | `python -m ecotrack.secondary` | `outputs/phase6/secondary/secondary.json` |
| Interpretation | `python -m ecotrack.interpret` | `outputs/phase6/interpret/` |
| Phase 7 | `python -m ecotrack.phase7` | `outputs/phase7/phase7.json`, `figures/` |
| Late plan items | `python -m ecotrack.ml_closeout` | `outputs/phase7/ml_closeout.json` |
