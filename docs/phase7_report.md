# EcoTrack — Phase 7 Report
## Validation, uncertainty and spatial analysis

**Project:** Meteorology-informed multi-source satellite estimation of urban fossil-fuel CO₂, Shivajinagar → Talegaon Dabhade corridor, Pune
**Author:** Janhavi Tupe · **Phase:** 7 of 8 (proposal weeks 13–16) · **Date:** 2026-12-13
**Status:** complete except the SAFAR/MPCB cross-check, which is deferred because there is no station data.
- **Plan:** every rule below was fixed in [phase7_plan.md](phase7_plan.md) before any Phase 7 computation. The plan was committed as `aa0878f`; its §7 amendment was added before the run.
- **Run:** input `model_table_v1_region.csv` (SHA-256 `347dbb72…`). Code: `python -m ecotrack.phase7` → `outputs/phase7/`.

**Proposal deliverables:**
- validation report (§1);
- uncertainty budget (§2);
- hotspot and residual maps (§3–4);
- the U-Net decision point (§5).

---

## Summary

1. **C's transfer advantage is not a Random Forest quirk.** C beats D on corridor transfer and PCMC with all three model types (Ridge, Random Forest, XGBoost), as expected. My other expectation, that Ridge would score lower on 15 km blocks, was wrong: Ridge on C gets 0.909 vs Random Forest 0.895.
2. **The map's uncertainty is dominated by the Phase 1 scale, as expected.**
   - **Within 25 km of the source:** C gives **2.63 Mt CO₂/yr, 95% range 1.71–4.05.** This is consistent with Phase 1's headline of 2.79 [1.79–4.36].
   - **The corridor:** **0.560 Mt/yr [0.365–0.860].**
   - **Largest term:** the common-scale term (23%) is the biggest in every zone.
   - **Wrong expectation:** I expected the ML terms to matter most at PCMC (C2). They matter most at **Dehu Road–Talegaon (C3)**: the model misses the label total there by 17.8%.
3. **Hotspots: C does not meet the pre-set bar.** C's top-290 cells overlap the label's with Jaccard **0.53**, below the 0.6 rule. D (0.61) and D + wind-aware CO (0.66) pass. C flattens the central-Pune peak and moves hotspot cells to the west. So the map model chosen for transfer is weaker at placing hotspots.
4. **The negative control fails.** In the 4 resolvable traffic–industrial pairs, traffic waypoints are **not** lower after the distance trend is removed:
   - the label has traffic lower in 1 of 4 pairs;
   - C has it in 0 of 4;
   - group means are the other way round (label 1,548 vs 1,348 t/km²/yr).

   One pair (Nigdi–Akurdi, 1.8 km) could not be tested at all at ~5 km resolution, and Dehu Road–Akurdi (4.7 km) also fell just under the 5 km line.

---

## 1. Validation across models

Spatial R² (cell means); label L-fd; Phase 5 settings:

| Set · split | Ridge | Random Forest | XGBoost |
|---|---|---|---|
| C · 15 km blocks | 0.9088 | 0.8954 | 0.9088 |
| D · 15 km blocks | 0.9118 | 0.9082 | 0.9129 |
| C · corridor transfer | 0.9587 | 0.9700 | **0.9719** |
| D · corridor transfer | 0.9366 | 0.9405 | 0.9434 |
| C · PCMC hold-out | 0.7777 | 0.8212 | **0.8401** |
| D · PCMC hold-out | 0.3954 | 0.4430 | 0.2820 |

**Checks against the plan:**
- **"C ≥ D on transfer for all model types": holds.** All 6 comparisons are in C's favour; the PCMC gap is 0.38–0.56.
- **"Ridge scores lower on blocks": wrong.** Ridge equals XGBoost on C (0.909) and beats Random Forest. With ~5 km smooth labels and NO₂ as the dominant input, a linear model is enough on the blocks.

Figure: `outputs/phase7/figures/validation_models.png`.

## 2. Uncertainty budget of the 1 km map (model C)

**Method:**
- **Combination:** relative 1σ terms are combined by root-sum-square (RSS). The 95% range is lognormal: total × exp(±1.96·ln(1 + RSS)).
- **Units:** annual Mt CO₂/yr.
- **The five terms (plan §2):**
  - **U1:** Phase 1 Monte Carlo common scale. It covers TROPOMI inversion, wind, NOx:NO₂, CO₂:NOx, EMG bias and the annual factor.
  - **U2:** label sampling noise. The upper bound treats cells as correlated; the lower bound, in brackets, treats them as independent.
  - **U3:** ML reconstruction error.
  - **U4:** model choice (C, D, D + fd).
  - **U5:** Random Forest seed.

| Zone (cells) | Label | **C [95%]** | U1 | U2 (lower) | U3 | U4 | U5 | **RSS** |
|---|---|---|---|---|---|---|---|---|
| C1 Shivajinagar–Kasarwadi (91) | 0.257 | **0.238 [0.154–0.370]** | 0.230 | 0.071 (0.008) | 0.072 | 0.013 | 0.0006 | **0.251** |
| C2 PCMC (63) | 0.159 | **0.172 [0.110–0.268]** | 0.230 | 0.072 (0.009) | 0.080 | 0.023 | 0.0003 | **0.255** |
| C3 Dehu Road–Talegaon (114) | 0.127 | **0.150 [0.089–0.253]** | 0.230 | 0.086 (0.008) | **0.178** | 0.020 | 0.0011 | **0.304** |
| Corridor (268) | 0.543 | **0.560 [0.365–0.860]** | 0.230 | 0.075 (0.005) | 0.031 | 0.018 | 0.0003 | **0.244** |
| ≤ 25 km of source (1,965) | 2.610 | **2.632 [1.710–4.051]** | 0.230 | 0.087 (0.002) | 0.008 | 0.007 | 0.0005 | **0.246** |
| Whole 30 km grid (2,894) | 3.063 | **3.150 [2.032–4.882]** | 0.230 | 0.095 (0.002) | 0.028 | 0.009 | 0.0003 | **0.251** |

**Reading:**
- **"U1 dominates the large zones": holds,** and it also dominates every cluster. The map's uncertainty is mainly the Phase 1 city-scale uncertainty; the ML step adds little on top (RSS 0.244–0.251 vs U1 0.230, except C3).
- **"ML terms matter only in C2": wrong.** They matter most in **C3**, where C over-predicts the label total by 17.8% (0.150 vs 0.127 Mt/yr). C3 is the far, low-emission end of the corridor, 25–33 km out, where the label is smallest and relative errors are largest. In C2 the ML term is 8.0%.
- **U2's two bounds differ by about 10×** (≈ 0.08 vs ≈ 0.008). The upper bound (cells fully correlated) is the honest one for a ~5 km smoothed label, and that is what enters the RSS.
- **Training randomness (U5) is negligible** (≤ 0.1%).
- **Limitation:** U2 and U3 both relate to the label and are not fully independent, so the RSS slightly understates or overstates their joint effect.

**Per-cell uncertainty** (right panel of `hotspots_uncertainty.png`; RSS of U1, the cell's sampling SD ÷ label, and the cell's |out-of-fold error| ÷ label):

| Cells | Median relative 1σ |
|---|---|
| Hotspot cells | 0.27 |
| Corridor cells | 0.26 |
| All cells | 0.34 |

364 cells exceed 100%. All have a label ≤ 593 t/km²/yr: they are rural cells where dividing by a small label inflates the ratio. The colour scale is capped at 100%.

Figure: `uncertainty_budget.png`.

## 3. Hotspots: does the map put them in the right place?

Top 290 cells (10%) by multi-season annual density. Rule: the map reproduces the label's hotspots only if **Jaccard ≥ 0.6**.

| Model | Shared cells | Jaccard | Passes? | Hotspot cells: C1 / C2 / corridor (label: 66 / 36 / 102) |
|---|---|---|---|---|
| C | 202 | **0.534** | **no** | 55 / 48 / 103 |
| D | 220 | 0.611 | yes | 64 / 46 / 110 |
| D + fd *(post-hoc)* | 230 | **0.657** | yes | 56 / 42 / 98 |

**Reading:**
- C's hotspot set is shifted:
  - it misses label hotspots on the east and south side of central Pune (orange in the map);
  - it adds cells to the west and toward PCMC (blue);
  - it counts 48 hotspot cells in C2 against the label's 36.
- This is the peak-flattening of Phase 6 §4.3: under 15 km blocks, C cannot reach the peak, so the top-10% set spreads outward.
- **No zone-C3 cell is a hotspot** in any version.

**So the choice of map model trades two things:**
- **C** is better at transferring to an unseen area (§1);
- **D + fd** is better at placing hotspots inside the training area.

Both are reported. C remains the main model (D24), and the hotspot map from D + fd is shown as a post-hoc comparison.

Figure: `hotspots_uncertainty.png`. Panels: C density with the corridor and waypoints (red = traffic, cyan = industrial); hotspot overlap; per-cell uncertainty.

## 4. Negative control at the waypoints

**Method:** at each waypoint (OpenStreetMap position; nearest cell 0.06–0.56 km), take the mean over 3 × 3 cells of the **distance-detrended residual**: density minus a decreasing isotonic fit of density against distance to source, fitted on all cells. Values are t CO₂/km²/yr (midday).

| Waypoint | Category | Distance to source (km) | Label residual | C residual | L-co ÷ L-fd |
|---|---|---|---|---|---|
| Shivajinagar | traffic / urban core | 5.3 | 164 | 303 | 0.94 |
| Khadki | traffic / defence-industrial | 9.3 | 409 | 572 | 0.57 |
| **Dapodi** | **industrial** | 10.6 | 690 | 778 | 0.77 |
| **Kasarwadi** | **industrial** | 13.8 | 1,483 | 1,308 | 0.83 |
| Pimpri | industrial + traffic | 16.3 | 2,025 | 2,023 | 0.84 |
| Chinchwad | industrial + traffic | 18.5 | 2,151 | 2,191 | 0.86 |
| **Akurdi** | **industrial** | 20.6 | 1,871 | 2,156 | 0.86 |
| **Nigdi** | **traffic** | 20.7 | 1,943 | 2,134 | 0.96 |
| **Dehu Road** | **traffic / cantonment** | 24.7 | 1,154 | 1,621 | 0.83 |
| Talegaon Dabhade | industrial + traffic | 33.0 | 707 | 651 | 0.12 |

**Pairs:** traffic is lower in only 1 of 4 resolvable pairs for the label and 0 of 4 for C, so the prediction fails.

| Traffic vs industrial | Separation (km) | Resolvable (≥ 5 km)? | Traffic lower: label | Traffic lower: C |
|---|---|---|---|---|
| Nigdi vs Dapodi | 10.4 | yes | no | no |
| Nigdi vs Kasarwadi | 7.3 | yes | no | no |
| Nigdi vs Akurdi | 1.8 | **no** | (no) | (yes) |
| Dehu Road vs Dapodi | 15.0 | yes | no | no |
| Dehu Road vs Kasarwadi | 12.1 | yes | yes | no |
| Dehu Road vs Akurdi | 4.7 | **no** | (yes) | (yes) |

**Verdict by the pre-set rule: fails.**

**Why it fails** *(post-hoc reasoning, labelled as such):*
1. **The label measures NOx, and traffic emits NOx.** The proposal's premise, "traffic-heavy, lower industrial NOx", assumes industrial NOx dominates. The proposal itself notes (§4.1) that NO₂ cannot separate traffic from industry, because both co-emit NOx. The negative control therefore tests the label's ability to separate source types, which it was never built to do.
2. **The detrended residual mostly marks the PCMC ridge.** The distance fit is made over the whole 30 km disk, most of which is rural. So every waypoint 15–25 km out on the north-west axis (Pimpri, Chinchwad, Akurdi, Nigdi) has a large positive residual, whatever its category. The industrial sites Dapodi and Kasarwadi are closer in (11–14 km), where the fitted trend is higher, so their residuals are smaller.
3. **Two of the six pairs are inside one resolution element.** Nigdi–Akurdi (1.8 km) and Dehu Road–Akurdi (4.7 km) are both under 5 km; the 5 km line was set before the run.

**Descriptive CO:NOx sign (no claim):** L-co ÷ L-fd is highest at the two traffic-type core sites, Nigdi (0.96) and Shivajinagar (0.94). Petrol vehicles emit more CO per NOx than industry, which fits the direction. But L-co is noisy (median uncertainty 63% on the region) and the group difference is small (traffic 0.89 vs industrial 0.82).

Figure: `waypoint_residuals.png`.

## 5. Decisions recorded (D24)

- **Map model C** (plan §9.1 item 5), with the hotspot trade-off of §3 stated.
- **U-Net stretch model: not pursued.** Labels have only 5 seasons and ~5 km resolution. Decided in the plan before computation.
- **SAFAR/MPCB cross-check: deferred** until station data are provided; it will be added as a dated amendment.

## 6. What this means for the write-up

- **Headline map figure:** 2.63 Mt CO₂/yr [1.71–4.05] within 25 km, and 0.56 [0.37–0.86] Mt/yr for the corridor. The uncertainty is mostly the Phase 1 city-scale budget.
- **The ML step adds a map, not accuracy.** It redistributes the inversion's total over 1 km cells with ~25–34% per-cell uncertainty. It cannot separate traffic from industrial sources, as the negative control shows.
- **Two of my Phase 7 expectations were wrong,** and the report says so: Ridge on blocks, and where the ML terms matter.

## Appendix — Reproducibility

```
$env:ECOTRACK_GRID="region"
python -m ecotrack.phase7     # < 1 min with cached Ridge/XGBoost predictions → outputs/phase7/phase7.json, figures/, preds/
```

Needs the Phase 6 predictions (`python -m ecotrack.secondary`). Full numbers: [findings.md §4j](findings.md).
