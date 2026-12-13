# EcoTrack — Phase 5 Report
## Model evaluation, hypothesis tests, and feature ablation

**Project:** Meteorology-informed multi-source satellite estimation of urban fossil-fuel CO₂, Shivajinagar → Talegaon Dabhade corridor, Pune
**Author:** Janhavi Tupe · **Phase:** 5 of 8 (proposal weeks 7–8) · **Date:** 2026-12-10
**Status:** complete. Ran exactly as frozen in [phase5_analysis_plan.md](phase5_analysis_plan.md) (`model_table_v1_region.csv` SHA-256 `347dbb72…`, runtime 151.1 min, Random Forest primary).

---

## Summary

Phase 5 executes the pre-registered ML experiments on the regional training grid (2,894 cells × 5 seasons = 14,470 rows) and evaluates them across all four split schemes and both labels (**L-fd** primary NO₂-derived target; **L-co** NO₂-independent CO-derived spatial-only target).

1. **NO₂ genuinely locates emissions beyond geography (H4, p = 0.02).** On the CO-derived label in the corridor—which never used NO₂—adding `no2` to geography improves spatial R² from 0.7985 (rotated null) to 0.8290 (+0.0305), holding its positive sign across Ridge, XGBoost, and 10/20 km blocks.
2. **All features combined predict spatial structure beyond a radial distance curve (H3, p = 0.04).** Experiment D predicts the distance-detrended `L-fd` residual at R² = 0.7757 vs 0.6618 for rotated nulls (+0.1139), consistent in sign across all 5 robustness variants.
3. **Human-activity layers add no detectable spatial skill beyond `NO₂ + weather/HCHO + geography` (H1, p = 0.63).** At the ~5 km effective resolution of `L-fd`, adding night lights, NDVI/NDBI, OSM roads, and industrial land adds −0.0004 spatial R² (0.9569 vs 0.9572 rotated null) and actually degrades out-of-area spatial transfer to PCMC (0.8212 in C → 0.4430 in D).
4. **TROPOMI CO adds no detectable 1 km ML skill in space (H2a, p = 0.83) or time (H2b, p = 0.80).** Consistent with Phase 2 (spatial variance share ~0.02–0.04), CO's contribution in EcoTrack stays at the city-scale sector-ratio constraint (D12).
5. **No feature predicts an unseen season. *(Corrected 2026-12-12; see §1.1.)*** On `L-fd` 15 km blocks, temporal R² rises from −0.3643 (A) to +0.7621 (C) and +0.8439 (D). That rise comes from **recognising which season a row belongs to**, not from real information about the season: every season is in training under block CV, and `blh_m` and `ws850` have the same value in every cell of a season. A bare one-hot season ID added to geography + NO₂ gives temporal R² **0.915**, the same as geography + all of C (**0.920**). On leave-one-season-out, where the season really is unseen, every set is negative (C −0.991, D −0.686). The block-CV temporal R² should be read as "learns the 5 training-season levels", not as forecasting skill.

---

## 1. Primary hypotheses (group permutation tests)

Each primary hypothesis asks whether feature group *G* adds skill to a base model that already includes geography (`dist_to_source_km`, `x_utm`, `y_utm`), tested against 99 spatial rotation ("spin") nulls for H1/H2a/H3/H4 and all 119 non-identity season permutations for H2b (Random Forest, 500 trees).

| # | Tested group *G* | Base / Label / Split | Observed | Null mean ± SD | Effect | *p* | Verdict | Robustness (5 variants; 4 for H4, 2 for H2b) |
|---|---|---|---|---|---|---|---|---|
| **H1** | Activity layers (8) | geo + NO₂ + CO + weather/HCHO / L-fd / 15 km | 0.9569 | 0.9572 ± 0.0014 | −0.0004 | 0.63 | **No detectable effect** | Sign flips (+ridge +0.0064, +10 km +0.00002, +20 km +0.0034; −xgb −0.0013, −no fold 3 −0.00014) |
| **H2a** | CO (`co_norm`) | geo + NO₂ / L-fd / 15 km | 0.9572 | 0.9585 ± 0.0014 | −0.0013 | 0.83 | **No detectable effect** | Sign flips (+ridge +0.0024, +no fold 3 +0.0010; −xgb −0.0018, −10 km −0.0007, −20 km −0.0002) |
| **H2b** | CO (`co_norm`) | geo + NO₂ / L-fd / LOSO (temporal R²) | −0.3416 | −0.1341 ± 0.2426 | −0.2075 | 0.80 | **No detectable effect** | Sign flips (+ridge +0.0601; −xgb −0.2801) |
| **H3** | All of D (17 features) | none (distance-detrended residual) / L-fd / 15 km | 0.7757 | 0.6618 ± 0.0683 | **+0.1139** | **0.04** | **Significant** | **Same positive sign in all 5** (+0.0303 ridge, +0.0985 xgb, +0.0450 10 km, +0.0277 20 km, +0.0883 no fold 3) |
| **H4** | NO₂ (`no2`) | geo / L-co (corridor) / 15 km | 0.8290 | 0.7985 ± 0.0169 | **+0.0305** | **0.02** | **Significant** | **Same positive sign in all 4** (+0.0854 ridge, +0.0059 xgb, +0.0026 10 km, +0.0260 20 km) |

*Note (analysis plan §7):* with ~13 independent spatial areas, rotated maps are not fully independent, so *p*-values of 0.02–0.04 are interpreted alongside their effect sizes and robustness rather than as sharp cutoffs.

### 1.1 Why H1, H2a and H2b are null (post-hoc diagnostics, added 2026-12-12)

These are descriptive checks run after the frozen analysis. They change no test, *p*-value or verdict. Code: `src/ecotrack/phase5_diagnostics.py` → `outputs/phase5/null_diagnostics.json`.

**The key fact: how L-fd is built.** Phase 3 built L-fd as *one fixed spatial pattern × one city-wide NOx multiplier per season*. In the model table this holds exactly. For every cell, L-fd ÷ its own 5-season mean gives the same 5 numbers: **0.700, 0.972, 1.183, 1.075, 1.070** (2019-20 → 2023-24; SD across cells 3 × 10⁻¹⁶). As a result:
- **in space**, the label is the 5 km-smoothed NO₂ flux-divergence map (94.2% of L-fd variance is between cells);
- **in time**, the label has just **5 independent numbers**.

**H1 (activity layers), p = 0.63: not enough room left, and too little 1 km detail in the label.**
1. **Almost nothing is left to explain.** Geography + NO₂ alone already reach out-of-fold spatial R² = **0.958** on 15 km blocks. The H1 base (adding CO + weather) is at 0.957, and the noise ceiling is 0.99, so at most ~0.03 remains.
2. **What remains barely follows the activity layers.** The leftover cell-mean error (label − geography + NO₂ prediction) correlates with the activity layers at Spearman ρ **−0.21 to +0.19** (NDBI −0.208, VIIRS +0.190, major roads +0.183, industrial +0.093, NDVI +0.022). Even the strongest, used perfectly, explains about ρ² × leftover = 0.208² × 0.042 ≈ **0.0018** of spatial R². That is about one null SD (**0.0014**), and a clear win needs ~2 SD (~0.003).
3. **The layers repeat what NO₂ already shows, and rotating them keeps that.** VIIRS correlates with NO₂ at ρ = 0.88. Roads and industry hold their 1 km detail, but L-fd is smoothed to ~5 km, so that detail cannot score. The rotated (spin) layers keep the same rings around the city, so they carry the same distance information as the real ones. This is why the null mean (0.9572) ≈ observed (0.9569).

**H2a (CO in space), p = 0.83: CO has almost no spatial pattern of its own.**
1. Only **14.7%** of `co_norm`'s variance is between cells (NO₂: 85.8%). CO is mostly a season-to-season signal.
2. Its multi-year map is **ρ = 0.86 with NO₂**, so it repeats what the base model already has.
3. CO's correlation with the geography + NO₂ leftover is **ρ = +0.06**, giving a ceiling of about 0.06² × 0.042 ≈ **0.0002**. That is far below the null SD of 0.0014.

This matches Phase 2 (CO's spatial share ≤ 2–4% at 1 km) and D12 (CO's job is the city-scale sector ratio).

**H2b (CO in time, LOSO), p = 0.80: 5 data points, and CO moves the wrong way.**
1. **Very little information.** The temporal target is just the 5 season multipliers. LOSO asks the model to predict each one from the other four.
2. **CO's season means run against the label.** `co_norm` season means are 0.0419, 0.0448, 0.0403, 0.0402, 0.0430. These correlate with the L-fd multipliers at **r = −0.29**, and within cells the anomalies correlate at −0.20. NO₂ goes the right way: +0.77 and +0.68. Phase 3 found CO's season-to-season changes are below its noise (between/within = 0.49; D21).
3. **What the model actually predicted.** The table shows the multipliers per held-out season.

   | Held-out season | 2019-20 | 2020-21 | 2021-22 | 2022-23 | 2023-24 | Temporal R² |
   |---|---:|---:|---:|---:|---:|---:|
   | True | 0.700 | 0.972 | 1.183 | 1.075 | 1.070 | — |
   | geo + NO₂ (base) | 0.827 | 1.111 | 0.917 | 1.096 | 1.118 | **+0.081** |
   | + CO (observed) | 0.754 | 0.980 | 0.891 | **1.397** | 1.095 | **−0.342** |

   Adding CO cuts temporal R² by 0.42. The biggest single error: CO pushes 2022-23 to 1.397 (true 1.075).
4. **Two separate costs.** The season-permuted CO columns score −0.134 on average, so *any* extra CO-like column already costs ~0.22. The tree uses it to tell seasons apart, then has to extrapolate to the unseen one. The real CO is worse than 95 of 119 permuted orders, because its seasonal order points the wrong way.
5. **No power by design.** With 5 seasons and a target fixed by one city-wide EMG total per season, no single 1 km feature can be tested for temporal skill with useful power. Phase 1 already reached the same conclusion for seasonal CO.

**Correction to the block-CV temporal scores (§2.1).** Under 15 km blocks every season is in training, so any feature that differs between seasons lets the model learn the 5 multipliers.

| Features (RF, `blocks15`, L-fd, all cells) | Spatial R² | Temporal R² |
|---|---:|---:|
| geography + NO₂ | 0.958 | 0.457 |
| geography + NO₂ + **one-hot season ID** | 0.960 | **0.915** |
| geography + NO₂ + `blh_m` only *(same value in every cell of a season)* | 0.959 | 0.782 |
| geography + all of C | 0.959 | **0.920** |

C's temporal R² equals what a plain season label gives. So it shows **season identification**, not information that would carry over to a new season (C on LOSO: −0.991).

**Follow-up (exploratory, post-freeze):** processed versions of CO (background-removed, wind-aware flux divergence, CO:NO₂ ratio) and activity layers smoothed to 5 km were screened and tested in [findings.md §4f](findings.md). Wind-aware multi-year CO adds +0.011 spatial R² (*p* = 0.01); 5 km major roads add +0.0017. Those results do not change the verdicts above.

---

## 2. Descriptive experiments (Random Forest, point estimates)

### 2.1 L-fd (primary label, ceiling R² = 0.99 region / 0.97 corridor)

#### 15 km spatial-block 5-fold CV (`blocks15`)

| Set | Features | All R² | All RMSE | All MAE | All spatial R² | All temporal R² | All / ceiling | Corridor R² | Corridor spatial R² | Corridor temporal R² | Corridor / ceiling |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **N0** | geography only | 0.8378 | 469.4 | 333.7 | 0.8895 | 0.0000 | 0.8463 | 0.5611 | 0.6602 | 0.0000 | 0.5785 |
| **N1** | D shuffled (control) | −0.1705 | 1261.0 | 1015.4 | −0.1637 | −0.2808 | −0.1723 | −1.3223 | −1.5240 | −0.1797 | −1.3632 |
| **A** | NO₂ *(construction baseline)* | 0.8252 | 487.3 | 363.5 | 0.8986 | −0.3643 | 0.8335 | 0.7527 | 0.8959 | −0.0588 | 0.7759 |
| **B** | A + CO | 0.8330 | 476.2 | 343.9 | 0.8906 | −0.0989 | 0.8415 | 0.7610 | 0.8434 | 0.2945 | 0.7846 |
| **C** | B + weather + HCHO | 0.8877 | 390.6 | 275.2 | 0.8954 | 0.7621 | 0.8966 | 0.8849 | 0.8815 | 0.9045 | 0.9123 |
| **D** | C + human activity | **0.9045** | **360.2** | **258.4** | **0.9082** | **0.8439** | **0.9136** | **0.8854** | 0.8783 | **0.9252** | **0.9127** |

Per-fold R² (all cells; fold 3 holds the central-Pune peak where 139 test rows exceed training max):

| Set | fold 0 | fold 1 | fold 2 | fold 3 *(peak)* | fold 4 |
|---|---:|---:|---:|---:|---:|
| **N0** | 0.813 | 0.492 | 0.825 | 0.869 | 0.841 |
| **A** | 0.784 | 0.600 | 0.710 | 0.864 | 0.684 |
| **B** | 0.800 | 0.598 | 0.750 | 0.864 | 0.718 |
| **C** | 0.927 | 0.655 | 0.851 | 0.916 | 0.807 |
| **D** | 0.931 | 0.751 | 0.810 | 0.930 | 0.818 |

*Note:* fold 3 still scores high (0.86–0.93) because only 139 of its 2,890 rows exceed training max, and `without_fold3` robustness confirms H1/H2a/H3 signs.

![L-fd 15 km block CV](../outputs/phase5/figures/skill_label_fd.png)

#### Transfer & temporal splits (`L-fd`)

| Set | Corridor transfer R² (spatial / temporal) | PCMC hold-out R² *(descriptive)* (spatial / temporal) | LOSO temporal R² *(all / corridor)* | Residual target R² (`blocks15`) |
|---|---|---|---|---|
| **N0** | 0.788 (0.927 / 0.000) | −2.828 (−6.730 / 0.000) | −0.558 / −0.552 | 0.709 |
| **N1** | −1.185 (−1.388 / −0.034) | −7.468 (−17.545 / −0.163) | −0.962 / −0.670 | — |
| **A** | 0.798 (0.949 / −0.058) | 0.071 (0.757 / −0.425) | −1.044 / −0.494 | 0.489 |
| **B** | 0.858 (0.951 / 0.330) | 0.252 (0.763 / −0.119) | −2.758 / −1.678 | 0.537 |
| **C** | **0.956** (**0.970** / 0.880) | **0.780** (**0.821** / 0.750) | −0.991 / −0.825 | 0.764 |
| **D** | 0.939 (0.941 / **0.927**) | 0.665 (0.443 / **0.825**) | −0.686 / −0.625 | **0.776** |

- **Corridor transfer & PCMC:** Geography alone (`N0`) fails completely on the PCMC second hotspot (spatial R² = −6.730), whereas `A` (NO₂, 0.757) and `C` (+weather/HCHO, 0.821) locate it cleanly. Adding activity layers in `D` drops spatial R² on both corridor transfer (0.970 → 0.941) and PCMC (0.821 → 0.443).
- **LOSO:** Temporal anomalies in held-out seasons score negatively across all sets (−0.55 to −2.76). The L-fd temporal signal is only 5 city-wide multipliers (0.700–1.183). The extreme seasons (2019-20, which includes the COVID lockdown, and 2021-22) lie outside the range of the other four, and a tree model cannot extrapolate to them (§1.1).
- **Block-CV temporal R² ≠ forecasting skill.** The block-CV temporal R² for C/D (0.76/0.84) comes from recognising the season, as shown in §1.1: a one-hot season ID scores the same.

---

### 2.2 L-co (independent CO-based label, spatial-only; ceiling R² = 0.78 region / 0.75 corridor)

`co_norm` is dropped from all feature sets (B is undefined). Because `L-co` is constant across seasons (D21), only `r2` and `spatial_r2` are meaningful.

| Set | `blocks15` All R² (spatial / ceiling) | `blocks15` Corridor R² (spatial / ceiling) | Corridor transfer R² (spatial / ceiling) | PCMC hold-out R² *(descriptive)* |
|---|---|---|---|---|
| **N0** | **0.7253** (0.7253 / 0.9299) | **0.7562** (0.7562 / 1.0082) | **0.8098** (0.8098 / 1.0798) | −6.5661 |
| **N1** | −0.0924 (−0.0788 / −0.1185) | −0.3403 (−0.3252 / −0.4537) | −0.1713 (−0.1581 / −0.2285) | −8.4777 |
| **A** | 0.2842 (0.4278 / 0.3643) | 0.2819 (0.5645 / 0.3759) | 0.2686 (0.5803 / 0.3581) | −4.6232 |
| **C** | 0.4639 (0.5143 / 0.5948) | **0.6752** (**0.7233** / **0.9003**) | 0.4760 (0.5398 / 0.6347) | −1.4911 |
| **D** | 0.5240 (0.5564 / 0.6718) | 0.5644 (0.6107 / 0.7525) | 0.4479 (0.4953 / 0.5972) | −6.5380 |

- In the corridor on `blocks15`, `C` reaches 90% of `L-co`'s noise ceiling (R² = 0.6752, spatial 0.7233), while `D` drops to 0.5644.
- Without geography features, `A`/`C`/`D` score below `N0` on `L-co`, whereas combining geography + NO₂ (**H4**) achieves spatial R² = 0.8290 (beating `N0` and 97/99 rotated NO₂ maps, *p* = 0.02).

![L-co 15 km block CV](../outputs/phase5/figures/skill_label_co.png)

---

## 3. Feature-group ablation of D (`blocks15`, Random Forest)

Drop in pooled R² when removing one feature group from full `D` (positive = removing the group hurts):

| Removed group | L-fd R² | L-fd ΔR² (drop) | L-co R² | L-co ΔR² (drop) |
|---|---:|---:|---:|---:|
| *(none — full D)* | 0.9045 | 0.0000 | 0.5240 | 0.0000 |
| **NO₂** | 0.8203 | **+0.0842** | 0.4516 | **+0.0724** |
| **weather + HCHO** | 0.8688 | **+0.0357** | 0.3393 | **+0.1847** |
| **night lights** | 0.8975 | +0.0070 | 0.5046 | +0.0194 |
| **roads** | 0.9022 | +0.0023 | 0.5074 | +0.0166 |
| **land cover (NDVI, NDBI)** | 0.9027 | +0.0017 | 0.5262 | **−0.0022** |
| **industrial land** | 0.9038 | +0.0006 | 0.5250 | **−0.0010** |
| **CO** *(L-fd only)* | 0.9002 | +0.0043 | — | — |

---

## 4. Assessment against pre-registered predictions (P1–P7)

| # | Pre-registered prediction | Outcome |
|---|---|---|
| **P1** | High raw R² for A on L-fd (construction link) | **Confirmed** — A spatial R² = 0.8986 (0.8959 corridor) |
| **P2** | H2a: CO adds no detectable spatial skill | **Confirmed** — effect −0.0013, *p* = 0.83 |
| **P3** | H2b: CO may add small temporal skill on LOSO | **Null** — effect −0.2075, *p* = 0.80. CO's season means run against L-fd's (r = −0.29; §1.1) |
| **P4** | H1 and H3 significant; activity layers place PCMC | **Partially refuted** — H3 is significant (+0.1139, *p* = 0.04), but **H1 is null** (−0.0004, *p* = 0.63). PCMC is placed by `NO₂ + weather/HCHO` (`C`: spatial R² = 0.821), whereas adding activity layers (`D`) drops PCMC spatial R² to 0.443 |
| **P5** | N1 ≈ 0; H4 significant (NO₂ locates emissions in L-co) | **Confirmed** — N1 collapses (−0.17 to −1.32); H4 effect +0.0305, *p* = 0.02 |
| **P6** | NDBI contributes little or negatively in ablation | **Confirmed** — removing land cover costs +0.0017 on L-fd and *improves* L-co by +0.0022 |
| **P7** | L-co lower absolute R² but similar ceiling fraction | **Partially confirmed** — lower absolute R² (D: 0.524 / 0.448 vs 0.904 / 0.885), ceiling fraction also somewhat lower (0.67 / 0.60 vs 0.91) |

---

## 5. Next steps

1. **Phase 6 (per plan §5):** run nested-CV hyperparameter tuning once on **D** (largest ΔR² over N0 on `L-fd` 15 km blocks: 0.9045 vs 0.8378) and build the final comparison & interpretation package (noting **C**'s stronger out-of-area transfer on corridor and PCMC splits). *Done 2026-12-13: tuning in findings §4g. Secondary comparisons are in §4h; most of C's transfer advantage over D comes from D's road layers. Full Phase 6 write-up: [phase6_report.md](phase6_report.md).*
2. **Guide review:** review Phase 5 outcomes alongside open design items D8/D11/D12/D16/D19/D21–D23.

## Appendix — Reproducibility

```powershell
.venv\Scripts\python.exe -m ecotrack.experiments
```

| Output | File |
|---|---|
| Full results (primary, robustness, descriptive, ablation) | `outputs/phase5/results.json` |
| Out-of-fold predictions (15 km blocks) | `outputs/phase5/oof_predictions.csv` |
| Figures | `outputs/phase5/figures/skill_label_fd.png`, `skill_label_co.png` |
| Post-hoc diagnostics for the H1/H2a/H2b nulls and block-CV temporal skill (§1.1) | `outputs/phase5/null_diagnostics.json` (`python -m ecotrack.phase5_diagnostics`) |
