# EcoTrack — Phase 6 Report
## Ablation, comparison, tuning and interpretation

**Project:** Meteorology-informed multi-source satellite estimation of urban fossil-fuel CO₂, Shivajinagar → Talegaon Dabhade corridor, Pune
**Author:** Janhavi Tupe · **Phase:** 6 of 8 (proposal weeks 10–12) · **Date:** 2026-12-13
**Status:** complete. Every step was fixed in a dated amendment to [phase5_analysis_plan.md §9.1](phase5_analysis_plan.md) (items 1–5) **before** it was run. Phase 5's primary verdicts (H1–H4) are unchanged. Input table `model_table_v1_region.csv`, SHA-256 `347dbb72…`. Random Forest primary.

**Proposal deliverables:**
- the ablation results table: §2 and §3;
- predicted-vs-observed scatter plots: §4, `outputs/phase6/interpret/figures/pred_vs_obs.png`.

---

## Summary

Phase 6 takes the frozen Phase 5 experiments and asks three questions:
- Does tuning help?
- Which model is best, and for what?
- What is the model actually using?

All scores below are out-of-fold. Models are compared on **spatial R²**: R² of the 5-season cell means across held-out cells. Phase 5 showed that block-CV temporal R² only recognises the season (§9.1 item 2).

1. **Tuning does not help where it matters.**
   - Nested cross-validation picks the most flexible Random Forest (leaf 1, all features) in all 12 outer folds.
   - It gains a little on nearby cells: 15 km blocks 0.908 → 0.913, corridor transfer 0.932 → 0.940.
   - It loses on the PCMC hotspot (0.450 → 0.322) and on unseen seasons (temporal R² −0.46 → −1.08).
   - The frozen setting stays the main model.
2. **No single feature set is best everywhere.**

   | Split | Best set | Spatial R² |
   |---|---|---|
   | Corridor transfer | **C** (NO₂ + CO + weather) | **0.970** |
   | PCMC hold-out | **C** | **0.821** |
   | 15 km blocks | **D + wind-aware CO** (post-hoc) | **0.944** |

   The pre-registered "best" set, D (C + activity layers), is not best on any split. That is reported as found; the frozen rule is not changed.
3. **D transfers worse than C because of the road layers.**
   - Removing the four road layers recovers +0.19 of D's 0.38 gap to C at PCMC.
   - On the 63 PCMC cells, D's extra error over C correlates with road length at ρ = +0.90. The check and its threshold were written before the run.
   - In the training area, dense roads mean central Pune; at PCMC they don't.
4. **NO₂ carries every model:** shuffling it drops C's spatial R² by 0.75. This is expected, because the label is built from NO₂ (prediction P1).
   - Night lights are the only activity layer the model uses (0.05).
   - Raw TROPOMI CO is almost unused (≤ 0.013).
   - Wind-aware CO, when added, becomes the second-largest input (0.085).
5. **The final 1 km map holds its totals but flattens the peak.**
   - C's out-of-fold map gives **2.63 Mt CO₂/yr** within 25 km of the source, against 2.61 in the label (+0.8%), and 0.560 against 0.543 Mt/yr for the corridor.
   - It under-predicts the central-Pune peak by up to ~0.8 kt/km²/yr, in the block the plan flagged in advance (§4.2). *(corrected 2026-12-13, `ml_closeout.json`)* Ridge under-predicts those rows just as much (0.81 of the label vs RF 0.79), so this is a feature limit, not only a tree limit.

---

## 1. Nested-CV tuning of D (plan §9.1 item 3)

**Setup:**
- RF on D, label L-fd.
- Each outer fold of all four splits is tuned **on its training rows only**. Inner CV is GroupKFold(5) on 15 km blocks, so no outer test cell is seen during tuning.
- Grid: `min_samples_leaf` {1, 3, 5, 10, 20} × `max_features` {0.33, 0.5, 0.75, 1.0}. Inner models use 200 trees; outer refits use 500.
- Inner objective: spatial R².
- Runtime 491 min (one LOSO fold ran while the machine slept).

| Split | Spatial R², all cells (frozen → tuned) | Spatial R², corridor cells | Temporal R² |
|---|---|---|---|
| 15 km blocks | 0.9080 → **0.9130** | 0.8765 → **0.8904** | 0.850 → 0.771 |
| Corridor transfer | 0.9323 → **0.9395** | — | 0.933 → 0.898 |
| PCMC hold-out | 0.4495 → **0.3216** | — | 0.820 → 0.848 |
| Leave-one-season-out | 0.9336 → 0.9292 | — | −0.461 → **−1.078** |

**Chosen setting:** leaf 1, max_features 1.0, in **all 12** outer folds. Its inner gain over the frozen setting is +0.008 to +0.016.

**Reading:**
- The more flexible forest fits nearby, similar cells more closely and extrapolates worse.
- The plan says tuning never decides between experiments (§5), so the frozen setting stays the main model and the tuned one is reported next to it.

**A reproducibility note found along the way** (`scaler_check.json`):
- **What happened:** Phase 5 fitted the forest behind a StandardScaler, and `tuning.py` did not. That alone moved D's LOSO temporal R² from −0.686 to −0.461. Both values were reproduced exactly.
- **Cause:** five weather columns (`ws850`, `wd850_sin/cos`, `blh_m`, `frac_ese`) are constant within each season. They split the rows identically, so which one the tree picks depends on rounding.
- **Consequence:** D's LOSO temporal score carries about ±0.2 of arbitrary noise. Spatial scores move by ≤ 0.008. Tuned and frozen numbers above are like for like (both unscaled).

---

## 2. Secondary comparisons on spatial R² (plan §9.1 item 4)

**Frame:** the same as Phase 5's descriptive runs (L-fd, frozen RF behind the scaler, no geography columns).
- **Reproduction:** C and D match Phase 5's `results.json` to 3 × 10⁻¹⁶.
- **Noise yardstick:** C and D were refitted with seeds 1–3. Spatial R² moves by ≤ 0.0005 on blocks and corridor, and by 0.006–0.015 on PCMC.
- **Rule (fixed in advance):** a variant "differs" from its reference only if both hold:
  - its change exceeds the seed noise on 15 km blocks **and** corridor transfer;
  - the change has the same sign on both.
- **PCMC** is one area, so it is descriptive only.

| Variant | 15 km blocks | Corridor transfer | PCMC hold-out | LOSO temporal R² |
|---|---|---|---|---|
| C | 0.8954 | **0.9700** | **0.8212** | −0.991 |
| D (pre-registered "best") | 0.9082 | 0.9405 | 0.4430 | −0.686 |
| C + fd *(post-hoc)* | 0.9306 | 0.9535 | 0.6402 | −0.728 |
| D + fd *(post-hoc)* | **0.9437** | 0.9510 | 0.7416 | **−0.412** |
| D + fd + roads5 *(post-hoc)* | 0.9433 | 0.9355 | 0.6835 | −0.415 |
| C-slim | 0.8946 | 0.9708 | 0.8175 | −1.424 |
| D-slim | 0.9071 | 0.9388 | 0.4152 | −1.022 |
| D-slim + fd | 0.9409 | 0.9449 | 0.7180 | −0.667 |

**Variant key:**
- *fd* = `co_fd_multi`: wind-aware, multi-year TROPOMI CO flux divergence. It was chosen after Phase 5 (findings §4f), so it is post-hoc.
- *roads5* = major roads smoothed to 5 km.
- *slim* = drop 4 of the 5 season-constant weather columns (keep `blh_m`).

| Comparison | Δ 15 km blocks [block bootstrap 95%] | Δ corridor | Δ PCMC | Differs? |
|---|---|---|---|---|
| D + fd vs D | +0.0355 [+0.015, +0.072] | +0.0105 | +0.299 | **yes, gain** |
| C + fd vs C | +0.0352 [+0.014, +0.065] | −0.0165 | −0.181 | no (sign flips) |
| D + fd + roads5 vs D | +0.0351 | −0.0051 | +0.241 | no (sign flips) |
| D-slim + fd vs D-slim | +0.0338 | +0.0061 | +0.303 | yes, gain |
| C-slim vs C | −0.0008 | +0.0008 | −0.004 | no |
| D-slim vs D | −0.0011 | −0.0017 | −0.028 | yes, but a negligible loss |

The bootstrap interval is shown for completeness. The plan found it overconfident (§7), so it is never used to decide.

**Reading:**
- **The season-constant weather columns don't explain D's weak transfer.** Dropping four of them changes spatial R² by ≤ 0.002. They do carry a little of the season-to-season pattern: dropping them lowers LOSO by 0.34–0.43.
- **Wind-aware CO helps D on every split**, but its status stays post-hoc, for two reasons:
  - its gain without location columns (+0.035) is three times its gain with them (+0.011, exploratory test X1), so part of it stands in for location;
  - it is built with the same flux-divergence method as the label.
- **Adding 5 km roads on top makes transfer worse again**, which is consistent with §3.

---

## 3. Ablation: what costs D its transfer skill

D minus one activity group (change in spatial R² vs D):

| Group removed | Corridor transfer | PCMC hold-out |
|---|---|---|
| roads (4 layers) | +0.0074 | **+0.188** |
| night lights | +0.0074 | +0.053 |
| industrial land | +0.0001 | +0.009 |
| land cover (NDVI, NDBI) | +0.0002 | −0.037 |

The C − D gap is 0.378 at PCMC and 0.0295 on the corridor. Removing roads closes half of the PCMC gap and a quarter of the corridor gap. Night lights account for most of the rest.

For comparison, Phase 5's frozen ablation on the 15 km blocks ([phase5_report.md §3](phase5_report.md)) found every activity group close to zero there: removing it lowered pooled R² by only 0.0006–0.007 (night lights 0.007, roads 0.0023). The harm appears only when the model has to move to a new area.

---

## 4. Interpretation (plan §9.1 item 5)

### 4.1 What the model relies on: permutation importance

**Method:** 15 km blocks. Each fold's model is fitted once. Then one feature group is shuffled across the fold's test rows (5 repeats), and the drop in spatial R² is recorded. The SD across repeats is ≤ 0.01.

| Group shuffled | C (base 0.895) | D (base 0.908) | D + fd (base 0.944) |
|---|---|---|---|
| NO₂ | **0.749** | **0.543** | **0.365** |
| weather + HCHO | 0.045 | 0.023 | 0.008 |
| CO (`co_norm`) | 0.013 | 0.003 | 0.000 |
| night lights | — | 0.051 | 0.042 |
| roads | — | 0.006 | 0.003 |
| land cover | — | 0.002 | 0.003 |
| industrial land | — | 0.000 | 0.000 |
| `co_fd_multi` | — | — | 0.085 |

Figure: `outputs/phase6/interpret/figures/importance_groups.png`.

**Reading:**
- **NO₂ dominates, as expected:** the label is NO₂-derived (Spearman 0.91, P1). Its share falls as other smooth maps can stand in for it: first night lights, then wind-aware CO.
- **Within weather, HCHO counts most for C** (0.020 alone). Each season-constant column is ≤ 0.002.
- **Correlated features share credit**, so the group numbers are the ones to read (plan §9).

### 4.2 Where the model goes wrong: error maps and the road check

Figures: `error_maps_C_vs_D.png`, `pcmc_error_vs_roads.png`. Errors are cell means, prediction − label, in t CO₂/km²/yr (midday).

| Split | Mean error C / D | Mean \|error\| C / D | ρ(roads, C error) | ρ(roads, D error) | ρ(roads, D − C) |
|---|---|---|---|---|---|
| Corridor transfer (268 cells) | +28 / +123 | 143 / 207 | −0.19 | +0.14 | +0.46 |
| PCMC hold-out (63 cells) | +67 / +211 | 147 / 268 | −0.12 | **+0.64** | **+0.90** |

**Pre-set check:** the road explanation counts as supported only if ρ(roads, D − C) ≥ 0.3 **and** D's |ρ| exceeds C's. Both hold (0.90; 0.64 > 0.12), so it is **supported**.
- **Cell by cell:** on PCMC cells with more than 20 km of road, D is ~300–450 t/km²/yr above C. On cells with less than 5 km of road, it is ~200–400 below.
- **Corridor:** the same pattern shows, more weakly, at the PCMC/Nigdi end (northing 2062–2080).

### 4.3 Predicted vs observed

Figure: `pred_vs_obs.png` shows C, D and D + fd on 15 km blocks, corridor transfer and PCMC, as cell means against the 1:1 line.
- **C** sits close to the line on corridor transfer (0.970).
- **D** at PCMC sits mostly above it (over-prediction).
- **All three, on 15 km blocks:** predictions level off at about 3,500–3,800 t/km²/yr for labels between 3,500 and 4,700. These are the central-Pune cells of block fold 3, which hold values above every training label in that fold (plan §4.2). *(corrected 2026-12-13, `ml_closeout.json`)* Ridge, which can extrapolate, also predicts only 0.81 of the label on those 139 rows (RF 0.79, XGBoost 0.82). The features rise less steeply than the label at the peak, so a different model type would not fix it.

### 4.4 Final 1 km CO₂ map

**Choice of model:** C, fixed before mapping (plan §9.1 item 5) because it transfers best. The map uses **out-of-fold** 15 km-block predictions, so no cell is predicted by a model that saw its own block. Figure: `co2_map_C.png`.

**Units:** sums of 1 km² cells, multi-season mean. Annual = midday rate ÷ F (F = 1.214).

| Area | Label L-fd | C | D | D + fd |
|---|---|---|---|---|
| ≤ 25 km of source (1,965 cells), Mt CO₂/yr | **2.61** | 2.63 (+0.8%) | 2.61 | 2.60 |
| Corridor (268 cells) | 0.543 | 0.560 (+3.1%) | 0.568 | 0.548 |
| Whole 30 km grid (2,894 cells) | 3.06 | 3.15 | 3.13 | 3.09 |

Season by season, C's corridor totals are within −0.4% to +6.8% of the label:

| Season | Label (kt, midday) | C (kt, midday) |
|---|---|---|
| 2019-20 | 462 | 493 |
| 2020-21 | 642 | 672 |
| 2021-22 | 781 | 778 |
| 2022-23 | 709 | 741 |
| 2023-24 | 706 | 719 |

**Limits of the map:**
- **Peak flattened:** the central-Pune peak is under-predicted by up to ~0.8 kt/km²/yr (label ~3.7, C ~3.0), and the area to its west is over-predicted. These cancel in the totals.
- **Block edges:** the straight edges in the difference map are the 15 km block boundaries.
- **Not an independent check:**
  - The label's 2.61 Mt/yr within 25 km differs from the Phase 1 headline of 2.79 Mt/yr (−6.5%). That is a construction effect: ~5 km smoothing on 1 km cells moves mass across the 25 km edge.
  - Agreement with Phase 1 confirms consistency, not accuracy, because the label comes from the same inversion.

---

## 5. Assessment

**What Phase 6 adds to Phase 5:**

| Question | Answer |
|---|---|
| Does tuning help? | Only for nearby cells; it hurts extrapolation. Frozen setting kept. |
| Which features matter? | NO₂ (construction link); night lights a little; raw CO and most activity layers barely. |
| Why do activity layers fail (H1 null)? | Inside the training area they add almost nothing. In new areas, roads actively mislead (ρ = +0.90 with D's extra PCMC error). |
| Is there any CO signal? | Raw CO: no (H2a/H2b null, importance ≤ 0.013). Wind-aware CO: yes on every split, but post-hoc and built with the label's own method. |
| Can the model map emissions? | Totals yes (within 1%); the peak is under-predicted where it must extrapolate. |
| Can it predict an unseen season? | No: every variant is negative on LOSO (best −0.41). |

**For the write-up:**
- The model to report is **C** for maps and transfer, with D shown as the pre-registered comparison.
- **D + wind-aware CO** is shown as a labelled post-hoc result.

---

## 6. Next steps

1. **Phase 7 (proposal weeks 13–16):** uncertainty propagation for the map. Combine the label's noise ceiling, the seed spread and the spread across feature sets with the Phase 1 Monte Carlo budget. Also hotspot and residual maps by sub-zone, and the Nigdi/Dehu Road negative-control reasoning.
2. **Viva guide chapter** for Phases 5–6, and regenerated progress/project report PDFs.
3. **Guide sign-off** on D8, D11, D12, D16, D19 and D21–D23.

---

## Appendix — Reproducibility

```
$env:ECOTRACK_GRID="region"
python -m ecotrack.tuning                 # §1, 491 min → outputs/phase6/tuning.json, folds/
python -m ecotrack.tuning --scaler-check  # §1 note → outputs/phase6/scaler_check.json
python -m ecotrack.secondary              # §2–3, 6 min → outputs/phase6/secondary/secondary.json, preds/
python -m ecotrack.interpret              # §4, 11 min → outputs/phase6/interpret/interpret.json, figures/
python -m ecotrack.interpret --scatter    # §4.3 figure only (no refit)
```

| Step | Plan item (written before running) | Code | Output |
|---|---|---|---|
| Post-hoc features labelled; compare on spatial R² | §9.1 items 1–2 | — | — |
| Nested-CV tuning | §9.1 item 3 | `src/ecotrack/tuning.py` | `outputs/phase6/tuning.json` |
| Secondary comparisons, ablation | §9.1 item 4 | `src/ecotrack/secondary.py` | `outputs/phase6/secondary/secondary.json` |
| Importance, error maps, CO₂ map, scatter | §9.1 item 5 | `src/ecotrack/interpret.py` | `outputs/phase6/interpret/` |

Full results with every number: [findings.md §4g–4i](findings.md). Day-by-day record: [research_log.md](research_log.md).
