# EcoTrack — Research Log

One dated entry per working day: what was run, what came out, what broke, what was decided.
This log is the raw material for the Methods chapter.

---

## 2026-09-23
- Study period fixed: October 2019 – May 2024, October–May seasons only (D7).
- Reviewed the proposal and recorded design changes D1–D6 in `docs/decisions.md` (cluster-scale inversion, no overlap between label and feature layers, OCO-3 as independent target, TROPOMI CO, tree models instead of the U-Net, ERA5 hourly).
- Set up the repo: `configs/study.yaml`, the `src/ecotrack` package, feasibility scripts G1–G4.
- Next: run G4, then G2 and G1 (see `docs/week1_checklist.md`).
- Environment: `.venv` (Python 3.11). The C: drive was full, so pip was run with TMP and PIP_CACHE_DIR on D:.
- G4 first pass (Nominatim): 4 of 10 waypoints within 500 m; 6 flagged. Dehu Road is off by 4.4 km: the config point (18.7167, 73.7500) is probably Dehu town, while OSM's Dehu Road cantonment is at about 18.680, 73.734. Also flagged: Talegaon (2.1 km), Nigdi, Chinchwad, Pimpri, Kasarwadi (1.3–1.5 km). Check each on the map before editing `configs/study.yaml`. Corridor area at a 3.5 km buffer: 260 km².
- G2 test, January 2020: 25 of 31 days usable (≥50% of the 221 corridor pixels pass QC). GEE's L3 footprints are loose (439 images returned for one month), so G2 now counts distinct usable days, not images. Fixed an off-by-one where the exclusive end month was also processed. Full-period G2 run started.
- G1 first attempt: the Earthdata login is valid, but GES DISC returns 403 / `error=access_denied`, so the account isn't authorized for the GES DISC archive yet. The search found 195 in-season OCO-3 Lite v11r days for 2019-10 to 2020-05, with a gap from 2019-10-20 to 2019-11-26 (early-mission outage?). G1 now stops after 3 consecutive access errors.
- **G2 result (full period, 40 months): PASS.** Median 26 usable days per month, minimum 13 (October 2019 and October 2020; October is the weakest month, likely late-monsoon cloud). No month below 5. Decision: monthly composites are viable (to be recorded as D8 once G1/G3 are in).
- The GEE `COPERNICUS/S5P/OFFL/L3_NO2` product has **no `qa_value` band**; GEE pre-filters on qa during its HARP L3 conversion. Methods must say our QC is cloud_fraction ≤ 0.3 plus SZA ≤ 70° on top of GEE's built-in qa filter, not qa ≥ 0.7 applied by us. If Phase 1 needs pixel-level qa control, use the L2 swaths from Copernicus Data Space.

## 2026-09-24
- GES DISC access fixed: the account had approved "GESDISC Test Data Archive" (the test server) instead of "NASA GESDISC DATA ARCHIVE".
- **G1, OCO-3 season 2019–20 (195 distinct days scanned):** 72 good-quality soundings inside the corridor, on only **2 days**, both above the 20-sounding "usable" threshold:
  - 2019-10: 25 soundings in **mode 4 = Snapshot Area Map (SAM)**. OCO-3 did a dedicated SAM over the Pune area. Check whether Pune is a regular SAM target; if so, later seasons may add more.
  - 2020-04: 47 soundings in mode 0 = nadir.
  - Quality filtering removes most soundings (1237 near the corridor at any quality vs. 122 good in the bbox).
  - The per-cluster counts add up to more than the corridor total because the 5 km cluster circles overlap and extend past the corridor.
- The OCO-3 progress file had 41 duplicate lines from a restarted run; the summary now counts distinct days.
- Started in background: the full OCO-3 period, the full OCO-2 period, and G3.
- **G3 result (5 seasons): PASS.** NO₂ enhancement over regional background (10th percentile of the regional box):
  - C1 Shivajinagar–Kasarwadi: 2.23–2.38×
  - C2 PCMC: 2.09–2.25×
  - C3 Dehu–Talegaon: 1.67–1.76×
  - All seasons are ≥1.5×, and the ranking is the same every season. Background: 2.5–3.3e-5 mol/m².
  - Caveat: C1 > C2 is consistent with central-Pune spillover. C3's enhancement may partly be PCMC outflow carried downwind. The ratios show there is a signal, not that the clusters can be separated; Phase 1's wind-rotated line densities test whether they can. The 2021–22 composite map was exported to Drive/ecotrack_feasibility for visual inspection.
- OCO-2 G1 run restarted: it had picked only version 11.3r, which covers 2024 only. It now picks the newest version per day (11.2r for 2019–2023, 11.3r for 2024), giving 1,177 in-season days.
- **G1 OCO-3 result (full period, 893 distinct days, 0 failed downloads):**
  - Corridor-only: 236 good soundings over 10 days, of which 6 are usable (≥20). Nothing usable after November 2022.
  - City scale (bbox): **7 strong days with ≥50 good soundings**: 2019-10-14, 2020-12-20, 2020-12-24, 2021-01-01, 2022-01-27, 2022-11-21 (all SAM) and 2020-04-21 (nadir). The 2020-12-20/24 SAMs have more than 1,100 good soundings each in the padded box.
  - **Pune is an OCO-3 SAM target**: SAMs on at least 9 dates between 2019 and 2023. Several were lost to quality filtering (e.g. 2021-05: 427 soundings, 0 good; pre-monsoon cloud).
  - OCO-3 gap confirmed: only 15 in-season days of data after Oct 2023; nothing from Dec 2023 to May 2024.
  - Most good soundings fall outside the 7 km-wide corridor, so corridor-cell counting undersells OCO-3. It is a city-scale instrument here.
- Proposed D8 (see decisions.md), to discuss with the guide.
- Drafted `docs/feasibility_memo.md` (OCO-2 and G4 still pending).
- **ERA5 matched to all 1,028 usable TROPOMI overpasses** (`src/ecotrack/acquire/era5_overpass.py` → `data/interim/era5/overpass_met.csv`). Overpasses are at 06–08 UTC (11:30–13:30 IST); 50 days have two usable orbits.
  - C2 and C3 share one ERA5 0.25° cell, so in practice there is one wind per overpass for the corridor.
  - Median wind speed: 2.5 m/s at 10 m, 3.2 at 100 m, 3.5 at 850 hPa. Median boundary-layer height 1.66 km (10th–90th percentile 1.06–2.94 km).
  - 850 hPa speed classes: 192 calm (<2 m/s), 429 at 2–4, 334 at 4–7, 73 above 7. Enough calm cases for source location and 2–7 m/s cases for the rotation fit.
  - **Wind regimes:** Oct–Mar from E–SE (central Pune upwind of PCMC and C3; pollution carried along the corridor). Apr–May from W–NW (reversed). This supports the G3 caveat that C1 > C2 and C3's enhancement are partly inherited from upwind. It also means each cluster is seen from both sides, which helps separate them in Phase 1. Consider running the inversion separately for the two regimes.
- **G1 OCO-2 result (1,177 days: first pass, plus a retry of the 159 days lost to a network outage; 0 failures after the retry):** only **1 strong day**, 2024-01-23: a glint-mode track crossing C1 and C2, with 62 good soundings in the corridor and 93 in the bbox. It usefully falls in the 2023–24 season, when OCO-3 has no data. As expected, OCO-2's narrow track rarely crosses the corridor. D8's direct-CO₂ set becomes 7 OCO-3 dates + 1 OCO-2 transect = 8.
- G4 map tool: `python -m ecotrack.feasibility.g4_map` → `outputs/feasibility/g4_map.html`. It shows draggable waypoints, OSM positions, the corridor, the clusters and 259 OSM industrial-land polygons.
- **MIDC Bhosari is 100% inside the current 3.5 km corridor**, so no buffer change is needed for it. The Chakan industrial area is outside (off-corridor, to the NE); it is a possible upwind source on NE-wind days, to note in Limitations.
- **G4 done → D9.** The user accepted OSM place centres for all 10 waypoints via the map tool. Built the corridor from the highway-snapped centreline plus Talegaon MIDC (269 km², one polygon). Extended the bbox to 73.62–73.89 E, 18.50–18.82 N. Rerunning G1 summaries, G2, G3 and ERA5 on the new corridor.
- **Rerun on the D9 corridor (269 km², 230 TROPOMI pixels):**
  - G2: unchanged (median 26 usable days/month, min 13).
  - G3: C1 2.22–2.37×, C2 2.10–2.25×, C3 1.71–1.81× (C3 slightly up: it now includes Talegaon MIDC).
  - OCO-3: unchanged (6 corridor days, 7 bbox days).
  - OCO-2: 60 corridor soundings on 2024-01-23 (was 62).
  - ERA5: 1,031 overpasses.
  The map step first failed with an Overpass 504; regenerated on retry, now with the centreline drawn. Memo updated to final draft.

## 2026-09-24 (Phase 1 start)
- TROPOMI cube: 1,004 usable overpasses (Oct 2019 – May 2024), 0.01° grid, 90 × 95 px over 73.35–74.30 E, 18.15–19.05 N (`src/ecotrack/acquire/tropomi_cube.py`). All matched to ERA5 within 30 min.
- **Synthetic recovery test** (`tests/test_emg.py`, 2 seeds, 200 simulated overpasses): E recovered **+11–12%**, τ **−16–17%**, R² 0.99. Separated the bias: across-wind window truncation ~2%, averaging days with different wind speeds ~6%, remainder (2 km binning near the source) ~4%. This is a measured method bias; it goes into the uncertainty budget.
- **City-scale EMG inversion** (`src/ecotrack/inversion/run_city.py`, 850 hPa wind, 2–8 m/s, DE with NP 300):
  - Source (calm composite max, n = 187): **18.485 N, 73.855 E**, central Pune (Swargate/Camp), ~2 km south of the corridor tip. PCMC shows as a secondary NO₂ ridge along the corridor.
  - **Main: E(NOx) = 0.52 kg/s [95% CI 0.49–0.56] (≈16.5 kt/yr at midday rate), τ = 1.7 h [1.55–1.82], x₀ = 25 km, w = 4.1 m/s, R² 0.99, n = 781.**
  - Sensitivity: easterly regime 0.56 kg/s (τ 1.4 h), westerly 0.45 (τ 2.1 h); wind 2–4 m/s 0.48, 4–8 m/s 0.51; wind level 100 m 0.46, 10 m 0.35. **The wind level is the largest single sensitivity** (10 m surface wind is too slow for a ~1 km-deep plume, so 850 hPa is the physically preferred level).
  - The line density rises again 50–60 km downwind: a secondary source (PCMC/Talegaon up the corridor in E-SE wind). A single EMG can't separate it, so cluster attribution needs flux divergence (D1).
- **Flux-divergence emission map** (`src/ecotrack/inversion/divergence.py`, `run_divergence.py`; 968 overpasses, 850 hPa wind, τ = 1.68 h from EMG, background = 10th percentile of the mean column, NOx/NO₂ 1.32):
  - Synthetic test (`tests/test_divergence.py`): source total recovered at **−4%** (0.48 vs 0.50 mol/s), stable across 15/25/35 km radii; no spurious source at the box corners (|total| < 10% of E).
  - **Two distinct hotspots resolved:** central Pune (18.485 N, 73.855 E; matches the EMG calm-max source exactly) and **PCMC (18.625 N, 73.795 E, Pimpri–Chinchwad core, inside the corridor)**, 16.7 km apart. PCMC's peak intensity is 73% of Pune's. Within 8 km of each peak: Pune 0.147 kg/s, PCMC 0.111 kg/s.
  - Zone totals (kg/s NOx, 95% bootstrap CI): Pune core outside the corridor 0.168 [0.163–0.177]; C1 0.057 [0.056–0.060]; C2 0.037 [0.035–0.039]; C3 0.025 [0.023–0.028]; **corridor 0.119 [0.115–0.124] (~3.8 kt/yr midday rate)**. The corridor zones are only 1–2 TROPOMI pixels wide, so emissions smear across zone edges; circle totals around the hotspots are the fairer comparison.
  - **Consistency with EMG:** total within 25 km of the source = 0.57 kg/s vs EMG 0.52 (+9%). The cumulative total does **not** plateau (0.47 at 20 km → 0.70 at 35 km). Decomposition: the flux term plateaus at ~0.16 kg/s, but the lifetime (sink) term keeps growing (~70% of the 25 km total): NO₂ 30–35 km out is still ~24% above the p10 background. **Absolute FD totals depend on τ and the background choice.**
  - Sensitivity (corridor): τ ×0.7 → 0.155; τ ×1.3 → 0.100; τ/0.84 (synthetic-bias corrected) → 0.106; background p5/p25 → 0.123/0.113; wind level 100 m → 0.119.
  - Shares are robust: corridor share of the 25 km total 0.206–0.216 across all sensitivity runs (absolute 0.100–0.155 kg/s). Recorded in D10.
- **Inventories downloaded** (both clipped to the cube box; global files deleted):
  - EDGAR v8.1 AP NOx + v8.0 GHG fossil CO₂ (same FT2022 activity data): totals 2019–2022 plus all sectors for 2021 (`src/ecotrack/acquire/edgar.py`).
  - ODIAC v2024 via the US GHG Center raster API: 35 Oct–May months, Oct 2019 – Dec 2023 (`src/ecotrack/acquire/odiac.py`). Units confirmed from the GHG Center user notebook: **tonnes C per 1 km cell per month** (×44/12 for CO₂).
  - Whole-box totals: EDGAR ≈ 7 Mt CO₂/yr vs ODIAC ≈ 18 Mt CO₂/yr (2.6×).
- **NOx → CO₂ and inventory comparison** (`src/ecotrack/inversion/run_co2.py`; comparison area = within 25 km of the source):
  - Satellite NOx 16.5 kt/yr (midday rate) [95% CI 15.5–17.6] vs **EDGAR NOx 21.1 kt/yr → satellite/EDGAR = 0.78**. A midday rate would normally exceed the daily mean, so this points to EDGAR NOx being high for Pune, or to the EMG background absorbing diffuse emissions. Unresolved.
  - EDGAR CO₂/NOx ratio **172** (2019 176, 2020 166, 2021 171, 2022 176); combustion-only 175. By sector (2021): industry 115, road transport 174, residential/commercial 393, power 284. **The city ratio depends strongly on the sector mix.**
  - **Satellite fossil CO₂ = 2.84 Mt/yr (midday rate) ± 32% (1σ) → 1.95–3.74 Mt/yr.** EDGAR 3.63 Mt/yr; **ODIAC 11.8 Mt/yr (3.2× EDGAR in the same area)**. The satellite CO₂ is not independent of EDGAR (it uses EDGAR's ratio); it differs from EDGAR only through the NOx difference.
  - Zone CO₂ via flux-divergence shares (Mt/yr): Pune core 0.84, C1 0.29, C2 0.18, C3 0.13, **corridor 0.60** (share 20.9%). Inventory corridor totals: EDGAR 1.15, ODIAC 4.04 Mt/yr.
  - **Uncertainty budget (1σ):** ratio representativeness 25% (the base paper's value) · EMG synthetic bias 12% (systematic, kept uncorrected) · wind regime 10% · NOx/NO₂ 7.6% · wind level 6.3% · bootstrap 3.3% · EDGAR ratio year/choice 3.1% → **31.5% total**. The 25% term may be optimistic given sector ratios of 115–393; the D8 OCO-3 comparison tests exactly this term.
- **D8 check, exploratory** (`src/ecotrack/inversion/run_oco_check.py`): plume-model scaling of OCO-3/OCO-2 XCO₂ on the 8 dates. The emission prior is the flux-divergence map scaled to 2.84 Mt/yr, with a Gaussian column plume carried by ERA5 850 hPa wind at the OCO overpass hour; weighted regression with a linear background gradient.
  - Overpass times vary widely (08:52–16:04 IST; ISS orbit). 167–917 good soundings within 45 km per date; single-sounding scatter 0.5–1.1 ppm.
  - **The predicted Pune plume is tiny:** max 0.02–0.07 ppm on most dates (prior spread over 25 km), 0.04–0.15 ppm if confined to 10 km. The one exception is 0.2–0.4 ppm on the near-calm OCO-2 date (0.6 m/s wind, where the steady-state plume model isn't valid).
  - **Combined scale factor β:** 2.00 ± 1.80 (25 km prior) / **1.01 ± 0.93 (10 km prior)**; β = 1 means agreement with the NO₂-based estimate. Between-date reduced χ² 11–14: the dates disagree far more than their error bars allow.
  - **Not a detection.** SNR ≈ 1. The maps show swath-to-swath stripes of 0.5–1 ppm on the SAM dates (retrieval artefacts), 10–20× the predicted plume. The 2020-12-24 SAM shows a positive patch along the predicted plume (β 4.95 ± 0.84) but it can't be separated from the swath pattern.
  - **Upper limits (95%, one-sided):** E < 7.3 Mt/yr (10 km prior) to 14.1 Mt/yr (25 km prior); without the near-calm OCO-2 date, 10.8–28 Mt/yr. The near-calm date carries most of the weight: dropping it doubles the uncertainty.
  - **Detection threshold (3σ) with these 8 dates: ~8–15 Mt CO₂/yr.** Pune's ~3–4 Mt/yr (satellite or EDGAR) is below it.
  - vs inventories: EDGAR (β 1.28) is consistent in every variant. ODIAC (β 4.14) is 3.3σ off with the 10 km prior and all dates, but only 1.2σ with the 25 km prior. **A tentative hint that ODIAC is too high, not robust.**
  - A possible improvement: per-swath offset terms in the regression, to absorb the stripe artefacts.
- Docs synced after the OCO result: `findings.md` §4.7 + key finding 12 + limitations + next steps; D11 added; D8 annotated with its outcome; an update box added to the feasibility memo (it had promised OCO would test the NOx:CO₂ ratio); README stage and layout updated.

## 2026-09-24 (D4 — TROPOMI CO)
- User instruction: **always update the docs** in the same turn as each result (saved as a standing rule).
- `tropomi_cube.py` generalised to `--product co` (GEE `COPERNICUS/S5P/OFFL/L3_CO`, band `CO_column_number_density`; pre-filtered qa > 0.5, **no cloud_fraction band**; our extra QC: solar zenith ≤ 70°). Settings in `configs/study.yaml → tropomi_co`. Test month January 2020: 24 overpasses, 95% valid, median 0.037 mol/m².
- **Terrain problem found:** the January CO maximum sits in the NW corner (Konkan, near sea level), not over Pune. A total column scales with the air mass above the ground; the Pune plateau (~560 m) vs Konkan (~0 m) gives a ~6% pattern, larger than Pune's expected ~2% CO signal. Fix: SRTM elevation on the cube grid (`src/ecotrack/acquire/dem.py`: 14–1180 m, median 642 m), smoothed to the ~5 km CO footprint; column / exp(−z/H), H = 8.4 km (sensitivity 7.5 / 9.5 km).
- **CO step estimator** (`src/ecotrack/inversion/run_co_ratio.py`): terrain-normalise → remove each day's box median → remove each pixel's long-term mean (drops every static pattern, including the city's direction-averaged dome) → rotate by wind → step = L(20–40 km downwind) − L(20–40 km upwind) → E_CO = step / ⟨1/w⟩.
  - Synthetic test (`tests/test_co_step.py`): inert source 100 mol/s recovered as **98.6 (−1.4%)**, with a static terrain pattern larger than the plume; **terrain only → −0.8 mol/s (≈0)**.
- EDGAR v8.1 CO downloaded (totals 2019–22: 342–359 kt in the box; 2021 sectors). **Assumption corrected:** I had grouped road transport as "high-CO". EDGAR gives Pune road transport a *low* CO:NOx (box: 8.9 kt CO vs 7.8 kt NOx); the high-CO sectors are residential (125 kt CO / 2.7 kt NOx) and industry. The mixing model now groups sectors by EDGAR's own ratios (above the city average = high-CO), not by assumption. Whether EDGAR's low Indian road-transport CO is realistic is itself an inventory assumption to note.
- **TROPOMI CO cube:** 40 months, 907 overpasses (0 errors); 608 windy (2–8 m/s) used.
- **D4 result: the CO plume is detected.** Step 65.0 mol/m → **E(CO) = 6.73 kg/s; CO:NOx = 21.1 mol/mol [95% CI 18.6–23.7]** (NOx from EMG). Clean step across the city (−10 to +20 km), flat downwind plateau; slight decline beyond 40 km, probably across-wind window truncation (makes the step conservative, i.e. low).
  - Robust: H 7.5 / 9.5 km → 21.3 / 20.9; no terrain correction → 19.5; Oct–Jan 21.9 vs Feb–May (fire season) 20.4. No sign of fire inflation.
  - **EDGAR (same 25 km area) CO:NOx = 16.0 → observed is 32% higher.** EDGAR sector CO:NOx (mol/mol) / CO₂:NOx (t/t): industry 9.9 / 115, road transport 1.95 / 174, residential 77.9 / 393, power 0.38 / 284.
  - Scenario check (one sector pair re-split, others at EDGAR shares): **industry vs transport is INFEASIBLE** (would need 153% industry). Feasible: high-CO group vs rest → CO₂:NOx 188 [179–196]; residential vs industry → 180 [170–191] (residential 24% vs EDGAR 13% of pair); residential vs transport → 174 [167–182] (56% vs 33%). **The excess CO requires more residential/biomass-type (high-CO) combustion than EDGAR assumes.**
  - **CO-constrained CO₂:NOx = 181 (95% range 167–196)** vs EDGAR 172 → **city fossil CO₂ 2.99 Mt/yr** (was 2.84 with the EDGAR ratio).
  - **Uncertainty budget revised: 31.5% → 23.1% (1σ).** The base paper's 25% representativeness term is replaced by the CO-scenario half-range (8.1%) plus an assumed 10% for EDGAR's per-sector ratios.
  - Caveats: secondary CO from VOC oxidation in the plume and the EMG +12% NOx bias would both raise the true CO:NOx further (toward more residential and a higher CO₂:NOx); the mixing model trusts EDGAR's per-sector ratios; residential CO₂ here is fossil only (EDGAR's framing), with biomass CO₂ excluded as biogenic.
- Docs updated for D4/D12: findings §4.8 + key finding 13 + D12 row + limitations + next steps + reproduce/outputs; decisions D12; README stage; memo update box.
- **Phase 1 completeness check against the proposal:** 3 items open: (1) IQR outlier removal (step 1) not implemented; (2) DE settings not sensitivity-tested (step 4); (3) Phase 1 report not written. Per-sub-zone line densities → cluster-scale flux divergence is a documented deviation (D1/D10). README corrected from 'Phase 1 complete' to 'substantively complete, 3 items open'; listed in findings §4.9.

## 2026-09-24 (closing Phase 1 open items)
- **IQR outlier removal** (proposal step 1), `src/ecotrack/qc.py`. Three variants were tested on the synthetic plume with 0.5% injected spikes (reference: clean E +11.5%, τ −16.4%; spikes with no filter +10.4% / −15.7%):
  - temporal k=1.5 → E +7.7%, τ −20.8% (distorts the plume)
  - domain k=1.5 → E −4.3%, τ −5.4% (clips the plume core; looks "better" only by accident)
  - local k=1.5 → E +9.8%, τ −15.3% (≈ clean)
- First chose "local" and started the full rerun. **Stopped it: "local" removed 28.96% of REAL pixels** (1.4% synthetic). Cause: GEE's 1 km L3 grid copies each ~3.5 × 5.5 km TROPOMI pixel into several cells, so local deviations are ~0 (median |dev| 0.66 µmol/m², ~2% of signal) except at footprint edges, which the fences flag. The synthetic noise (independent per cell) couldn't show this. **Lesson: check QC removal rates on real data, not only synthetic.**
- Real-data removal rates (150 overpasses): local 29.4% (k=1.5) / 22.0% (k=3) / 13.9% (k=10); domain 4.2% / 0.7%; **temporal 2.4% (k=1.5) / 0.11% (k=3)**.
- **Chosen: temporal, k = 3** (Tukey far-out): 0.11% of real pixels removed; on synthetic data it catches 92% of spikes with a 0.9% line-density change (local 1.8%, domain 7.3%). Config `tropomi.iqr`; applied to NO₂ in `load_cube()`. Tests rewritten (`tests/test_qc.py`, 3 tests); suite 11/11.
- Pre-IQR Phase 1 outputs archived in `outputs/phase1/v1_before_iqr/`. The aborted local-filter run gave E(NOx) 0.527 vs 0.524 kg/s. That shows the inversion is insensitive to the filter, but a filter that removes 29% of the data isn't defensible.
- **Full Phase 1 rerun with the temporal k=3 IQR filter** (`outputs/phase1_rerun_iqr.log`; 0.09% of pixels removed on the full cube):
  - EMG main E(NOx) **0.522 kg/s [0.486–0.555]**, τ 1.67 h [1.55–1.81] (was 0.524 / 1.68). Easterly 0.561, westerly 0.442, 2–4 m/s 0.478, 4–8 m/s 0.506, 100 m 0.456, 10 m 0.347.
  - Flux divergence: corridor 0.120 [0.116–0.125]; r25 0.570; shares 20.8–21.8% across sensitivity runs. Hotspots within 8 km: Pune 0.147, PCMC 0.112.
  - CO₂ (EDGAR ratio) **2.83 Mt/yr ± 31.9%**; wind regime term 10.4 → 11.4%.
  - OCO: β 2.00 ± 1.81 (25 km prior), 1.02 ± 0.94 (10 km prior); upper limits 14.1 / 7.3 Mt/yr unchanged; without the calm date 0.65 ± 1.93.
  - CO: CO:NOx **21.2 [18.7–23.8]**; CO₂:NOx 181 (167–197); **2.98 Mt CO₂/yr ± 23.6%**.
- **DE settings sensitivity (proposal step 4):** 36 fits (NP 150/300 × F dithered[0.5,1]/0.5/0.9 × CR 0.3/0.7/0.9 × 2 seeds), all converged to **E 0.5220 kg/s, τ 1.672 h; spread 1.4 × 10⁻⁶ relative**. The fit's optimum doesn't depend on the optimiser settings (`src/ecotrack/inversion/de_sensitivity.py`; vectorised cost for speed, same algorithm).
- Docs updated: findings (all post-IQR numbers, DE result, D13 row, open-items checklist), README stage, memo box, decisions (D12 numbers note, D13). **Phase 1: only the report remains.**
- **Phase 1 report written** (`docs/phase1_report.md`, for the guide): summary, methods, results with figures, deviations table, limitations, decisions needing sign-off (D8, D11, D12), implications for Phases 2–3, reproducibility appendix. **Phase 1 complete**, pending the guide's sign-off on D8/D11/D12. README and findings §4.9/§8 updated.
- **Learning guide written** (`docs/guide/`, 11 files: start-here, big picture, science basics, data A–Z, tools/setup, feasibility steps, Phase 1 methods with worked examples on real numbers, 25 mistakes/fixes, a 3-level replication walkthrough with expected values, glossary, 28 viva Q&As). Requested by the user to be able to understand and replicate the project independently. Linked from the README.

## 2026-10-01
- Guide chapter 11 added (`docs/guide/11_code_walkthrough.md`): how to read the code (start from `run()`), the file-level data-flow diagram, an 8-session reading order, hands-on REPL snippets, tracing the headline number back to its source, common code patterns. Linked from `00_START_HERE.md`.
- **Phase 2 started.** GEE availability checked: VIIRS monthly night lights (`NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG`, `avg_rad` + `cf_cvg`, to 2026-08), Sentinel-2 SR harmonized (6 images over Pune in January 2021), TROPOMI HCHO and O₃ L3 (the annual VIIRS V22 query returned nothing for 2021; the monthly product is used). → **D14:** chemistry proxy = TROPOMI HCHO + ERA5 temperature/radiation (TROPOMI O₃ is a stratosphere-dominated total column).
- **1 km grid built** (`src/ecotrack/grid.py`, config `phase2`): **268 cells** (C1 91, C2 63, C3 114), 268 km² vs a 269 km² corridor (D15).
- **Grid layers from GEE** (`src/ecotrack/acquire/grid_layers_gee.py`): monthly VIIRS radiance, TROPOMI HCHO, ERA5 t2m and solar radiation at 07 UTC; seasonal Sentinel-2 NDVI/NDBI (SCL-masked median).
  - **Bug, caught on the first months:** VIIRS and HCHO came back NaN for all 268 cells, while ERA5 worked. For a *single-band* image, `reduceRegions(mean)` names the output property `mean`, not the band name. Fix: `ee.Reducer.mean().setOutputs(names)`. Bad rows deleted; rerun started.
- **OSM roads** (`src/ecotrack/acquire/roads_osm.py`): road length per cell by class (major / mid / minor). The first run failed: Overpass refused 0.1° tiles 4 times (rate limit/timeout under load). A single small test query returned 200 afterwards → tiles 0.05° with 5 s pauses; rerun started. Assumption noted: today's OSM map is used for all study years.
- GEE band-name fix confirmed: 2019-10 → VIIRS median 14.2 nW/cm²/sr, HCHO 1.74e-4 mol/m², t2m 27.9 °C, no missing cells.
- OSM roads failed again at 0.05° tiles (repeated 504 Gateway Timeout from overpass-api.de; 4 tiles done). The downloader now **caches each tile** (`data/interim/osm_road_tiles/`, resumable) and **rotates across mirrors** (overpass-api.de, overpass.kumi.systems, overpass.private.coffee). Rerunning, with up to 3 passes.
- Feature-table builder written (`src/ecotrack/features.py`): cell × month table v1 with 16 features + `ref_*` inventory columns (EDGAR/ODIAC: comparison only, never features; D2/§5) + QA (missing audit, histograms, spot checks). Waiting on the GEE and roads layers.
- **GEE grid layers, first full run:** VIIRS and HCHO complete (40 months × 268 cells, 0 missing); the VIIRS median rises 15.6 (2019) → 23.6 nW/cm²/sr (2024), consistent with growth (possibly also sensor/processing drift, to note). Sentinel-2 complete for 5 seasons (40–47 scenes each; median NDVI 0.28–0.30, NDBI 0.02–0.03).
  - **Bug:** ERA5 t2m/ssrd missing in 7,560 of 10,720 rows. Reducing a 27.8 km raster at its native scale over 1 km polygons leaves most cells with no pixel centre. Fix: sample at 1 km (each cell takes its ERA5 cell value). Monthly layers re-fetched; the buggy file is kept as `layers_monthly_era5bug.csv` to check that VIIRS/HCHO are unchanged.
- OSM: the mirrors also returned 504 on the first attempts; the cached, multi-pass run continues.
- **ERA5 re-fetch at 1 km: 0 missing**; ~16 distinct ERA5 values per month across the corridor; VIIRS and HCHO bit-identical to the first run (max difference 0.0).
- Geofabrik (the alternative OSM source) was also down (502/timeouts) while our internet was fine (Google 200 in 2 s). The OSM infrastructure is struggling today; the cached roads job keeps retrying.
- **Draft feature table built without roads** (`data/processed/feature_table_v1_draft_noroads.csv`): **10,720 rows = 268 cells × 40 months**, 12 of 16 features complete with **0 missing**. Ranges: NO₂ 2.2–10.6e-5 mol/m² (C1 highest, C3 lowest, as in Phase 1); CO_norm 0.033–0.052 (bimodal, seasonal); HCHO 0.7–3.8e-4; VIIRS 1.9–63; NDVI 0.13–0.60; NDBI −0.16–0.19; t2m 23–36 °C; solar 2.2–3.5 MJ/m²/h (≈ 600–960 W/m²). Meteorology is uniform within a month (one ERA5 cell scale). EDGAR ref columns are blocky (~16 distinct values over 268 cells: 0.1° resolution). QA outputs: `outputs/phase2/qa_feature_table_v1.json`, `qa_histograms.png`.
- Fixed a Windows console crash: "→" can't print to a piped cp1252 console; prints switched to ASCII.
- Roads download job hit the background time limit with **9 of ~42 tiles cached** (errors seen: 504 ×9, 429 ×2, read timeouts ×3 across the three mirrors). Switched to **light queries**: one query per road class with `out skel geom` (geometry only; the class is known from the query), cached per tile and class; the 9 full-tile caches are reused. Restarted (resumable).
- **Data dictionary** written (`docs/data_dictionary.md`): every feature-table column with role (ID/context/feature/QA/reference), meaning, source, processing, units and time step; reference columns marked as never features or labels. Linked from the README.
- **Seasonal emissions (Phase 3 groundwork, `src/ecotrack/inversion/run_seasonal.py`):** EMG per Oct–May season (bootstrap 100) + flux-divergence corridor share:
  - E(NOx) kg/s [95% CI]: 2019–20 **0.405** [0.345–0.465] · 2020–21 0.538 [0.459–0.638] · 2021–22 0.568 [0.513–0.653] · 2022–23 0.502 [0.453–0.574] · 2023–24 **0.621** [0.538–0.682]. All R² ≥ 0.97.
  - **Between-season SD 0.081 kg/s vs typical within-season 1σ 0.036 → ratio 2.3: seasons are resolvable**, so Phase 3 labels can vary by season. The corridor share is stable at 19.7–22.8%.
- **COVID lockdown check (preliminary):** EMG for 25 Mar – 31 May 2020 gives 0.062 kg/s vs 0.384 for Mar–May of other years (−84%), but that fit is **unreliable** (R² 0.62, μ at bound, τ 8.8 h): the weak plume degenerates the EMG. Pre-lockdown Oct 2019 – Feb 2020 (0.581) vs Oct–Feb of other seasons (0.625): a normal −7%. The **direction** (a large drop) is clear; the magnitude needs a model-free check (city-minus-rural NO₂ excess by year, including the April–May 2021 Maharashtra restrictions). That check was blocked by the next item.
- **C: drive critically full (76 MB free)** → Windows "insufficient system resources" when starting Python. Found: pip cache 5.1 GB, Temp 6.7 GB, Downloads 3.3 GB. Asked the user to run `pip cache purge` and Disk Cleanup (not deleted by me: user's system outside the project).
- Roads: 12 of 35 tiles complete earlier; the light per-class download is still running (429/504 from servers).
- **Design issue for Phase 3 (to discuss with the guide):** flux-divergence-share labels (D10) are derived from NO₂, which is also a model feature → a circularity similar to D2's, via NO₂ instead of activity proxies. A design note with options is being drafted.
- **COVID check, model-free (confirmed):** city NO₂ excess (≤ 10 km minus a 35–45 km ring), 25 Mar – 31 May: 2020 **7.8** µmol/m², 2021 **21.5**, 2022 27.3, 2023 29.3, 2024 34.3 → **2020 −74%, 2021 −29%** vs the 2022–24 mean. Both lockdown periods are detected, in order of severity; growth 2022→2024 is visible. Added to findings §4.9 (new) and the Phase 3 note.
- **Phase 3 design note** written (`docs/phase3_design.md`, for the guide): label options (activity-weighted, FD-share, CO-based, inventory = ruled out), the NO₂ circularity of FD labels, proposal **D16** (seasonal FD labels + NO₂-independent CO-label test + circularity-aware evaluation), and 4 questions for the guide. Linked from the README; D16 added to decisions and findings.
- Roads: 13 of 35 tiles complete; the job keeps hitting the background time limit and is restarted each time (resumable). C: free space now ~1 GB (still critical; user asked to purge the pip cache).
- C: free space now **6.1 GB** after the user's cleanup (was 76 MB).
- **L-co feasibility (CO flux divergence, `src/ecotrack/inversion/run_co_divergence.py`):**
  - Synthetic, isotropic random winds: raw 97.7/100 at 25 km, terrain-only ≈ 0. **But with Pune's real winds** (mean wind ~1 m/s of 3.4 mean speed): raw 26.6/100 and terrain-only **−70** (terrain × directional mean wind fakes a divergence); **static-pattern removal fixes it: 88.4/100 (−12%), terrain-only −2.5.** Lesson: synthetic tests need the real wind distribution.
  - Real data (748 overpasses): totals 91/150/207/248/262/272 mol/s at 10–35 km (levels off); **25 km 248 mol/s (6.94 kg/s) vs the CO step 240 → 1.03**; bootstrap 217–280; r = 0.75 with the NO₂ FD map (5 km smoothing); **corridor share CO 14.5% [10.9–18.7] vs NO₂ 21.1%**. Main CO peak 18.455 N 73.835 E (central/south Pune); edge peaks are boundary artefacts.
  - Interpretation: L-co is feasible at ~5 km (noisier). Exploratory source-separation hint: corridor CO:NOx ≈ 15 vs the city's 21.2 → industrial corridor (low CO:NOx) vs residential core (high CO). Findings §4.10 (new), D16 update, Phase 3 note §5b + question 2 updated.
- Phase 1 report: addendum §10 added (seasonal resolution, COVID check, CO flux-divergence map) so the guide-facing report isn't incomplete.
- **Midday → annual-mean adjustment (D17, `src/ecotrack/inversion/temporal_adjust.py`):** EDGAR temporal profiles downloaded (`EDGAR_temporal_profiles_r1.xlsx` monthly; `auxiliary_tables.rar` hourly + weekly, extracted with Windows' built-in tar.exe; the folder can't be named `aux`, a reserved Windows name). Overpass hours IST: 12h 34%, 13h 57%, 14h 9%.
  - First run: name-based monthly matching fell back to flat for most sectors and matched AGS to "rice cultivation". **Fixed:** IPCC-code matching (India 1A4 for residential; region 7 otherwise).
  - **F = 1.231** (industry 1.08, road transport 1.60, residential 1.39, power 1.09); **flat residential month profile → 1.197** (EDGAR's India residential profile is heating-shaped: Jan 17.5%, Jul 2.9%).
  - **Annual mean: NOx 13.4–13.8 kt/yr; CO₂ 2.42–2.49 Mt/yr** (CO ratio), 2.30–2.37 (EDGAR ratio). Satellite vs EDGAR NOx: **−36% like-for-like**.
  - Docs: findings §4.11 (new) + key finding 16 + limitations + next steps; D17; Phase 1 report addendum item 4; guide chapter 6 §6.11.
- Roads job killed by the time limit again (15/35 tiles); restarted in the background.
- **Monte Carlo budget (D18, `src/ecotrack/inversion/mc_budget.py`, 200k draws, lognormal):**
  - symmetric: midday CO₂ **2.98 [1.94–4.54]** (68%: −19/+24%); annual **2.45 [1.54–3.90]**; NOx annual 13.5 [9.0–20.4];
  - bias-corrected: annual **2.20 [1.46–3.31]**.
  - ODIAC 11.8 outside the 95% range in both treatments; EDGAR 3.63 inside the symmetric range, outside the bias-corrected one. The medians reproduce the RSS point estimates.
  - Docs: findings §4.12 (new) + key finding 17 + limitations + next steps + reproduce; D18; Phase 1 report addendum item 5; README headline (now annual mean with a 95% range); guide §6.10b.
- **Sloped-background test → a major correction (D19).** EMG sloped vs flat at 60 km: 0.740 vs 0.522 kg/s. Synthetic: both +11–12% (τ −6% sloped vs −16% flat). Real by window: 60 km 0.522/0.740, **45 km 0.591/0.663**, 30 km 0.609/0.651 (flat/sloped). The far-downwind tail holds PCMC/Talegaon (a second source) → the original main fit was biased low ~20%. **Adopted: window ≤ 45 km, sloped background**; the structure spread becomes a budget term; flat-60 km kept as a sensitivity case. Code: optional slope `c` in `emg_model`/`fit_emg` (default flat, so the original tests still describe the original method), `fit_window()` in `run_city`, D19 variants appended to the city results, the budget term in `run_co2`, MC factor in `mc_budget`; a new parametrised test for the D19 configuration (13 tests pass). Pre-D19 outputs archived (`outputs/phase1/v2_before_d19/`). **Full chain rerun started.**
- **First D19 rerun exposed unconstrained fits:** with the 6-parameter (sloped) model, small subsets can make the slope and the plume decay degenerate. Westerly regime: E 1.173 kg/s, τ 0.42 h, bootstrap 0.80–3.96. Season 2023–24: E 0.983, τ 0.75 h, bootstrap 0.75–2.37. The westerly fit inflated the "wind regime" budget term to 43% → total ±52% (spurious). The main fit was healthy (E 0.663 [0.620–0.715], τ 1.09 h, R² 0.998), and the wind-level sensitivity dropped to 0.8% (100 m: 0.673).
  - **Quality rule added (`run_city.fit_subset`):** a sloped fit is *unconstrained* if τ < 0.6 h or its bootstrap 95% range spans > ×2; then the subset is refitted flat over the same window and flagged `fallback_flat`. Run stopped and the full chain restarted.
- **Roads fallback (D20):** OSM at 16/35 tiles after hours of 504/429. **GRIP4** found in the GEE community catalogue (219 segments in a 2 × 2 km test box near Pimpri; GP_RTP 1–5; source year ~2014). `roads_grip.py` computes length per class per cell in Earth Engine in minutes: total median 2.6 km, max 20.7; 145/268 cells with a major road; **minor-road median 0.07 km (sparse)**.
- **Feature table v1 built** (`data/processed/feature_table_v1.csv` + `.meta.json`, road_source = GRIP4): 10,720 rows, 16 features, **0 missing**. The draft-without-roads file was deleted (superseded). The features builder now prefers OSM, falls back to GRIP4, and keeps GRIP as `grip_*` when both exist. Docs: findings §4b, data dictionary, README, D20.
- **D19 full rerun complete** (with the quality rule): main 0.663 [0.620–0.715] kg/s, τ 1.09 h; westerly → flat fallback 0.484; 2023–24 → flat fallback 0.663; seasons 0.434/0.602/0.733/0.666/0.663 (ratio 2.8); FD 25 km 0.787; CO:NOx **16.7 [14.7–18.8]** (EDGAR 16.0); CO₂:NOx **163 (148–180)**; CO₂ midday 3.40 (CO ratio) / 3.60 (EDGAR ratio); RSS 23.0% / 30.9%; annual F 1.197–1.231 → NOx 17.0–17.5 kt, CO₂ 2.76–2.84; **MC annual 2.79 [1.79–4.36]** (bias-corrected 2.51 [1.69–3.69]); EDGAR inside, ODIAC outside; OCO β 0.81 ± 0.74 / 1.57 ± 1.44 (EDGAR β 1.01).
- **DE settings test under D19:** 24 converged fits identical (0.6627); 12 CR = 0.3 runs hit maxiter (6 parameters), within 3% of optimal cost → the script now reports converged-only stats; rerunning.
- **Conclusion withdrawn:** the "more household/biomass burning than EDGAR" interpretation (pre-D19 CO:NOx 21.2) was an artefact of the underestimated NOx.
- **Docs updated for D19:** findings §1 rewritten + new §4.0 (current tables; §4.3–4.12 kept as the pre-D19 record) + decisions/limitations rows; decisions (D19 results, D12 status); Phase 1 report (revision notice, new Summary, addendum item 6); Phase 3 note (seasonal numbers, ratio 163); README headline; guide ch.1, ch.6 (§6.12 + summary table), ch.7 (#26–27), ch.10 (Q5, Q18–Q20, new Q27b).
- Guide ch.8 (replication) updated to the current post-D19 expected outputs and Level 2 hand calculations; ch.6 gets a reading note (§6.5–6.10 use the original numbers to teach the arithmetic) and the summary renumbered to §6.13 with current values.
- DE sensitivity rerun (D19): **24 of 36 converged, E spread 0.0003%**; all 12 unconverged runs used CR = 0.3 (6-parameter model, maxiter reached). Guide ch.6 section order fixed (6.11 D19, 6.12 annual mean, 6.13 summary).
- `data/processed/feature_table_v1.csv` (+ meta) is committed as a frozen deliverable; raw/interim stay ignored. Guide ch.3 updated accordingly.

## 2026-10-04
- **Docs completeness audit** (user asked whether all docs reflect the full process). The core records (research log, decisions D1–D20, findings) were complete; **the learning guide lagged**: written before Phase 2 and the later Phase 1 work, and only patched for D19. Fixed:
  - **new guide chapter 12** (Phase 2 step by step: grid, availability checks, D14, GEE layers + 2 bugs, the roads saga + GRIP4/D20, features, QA, snags);
  - ch.0 (index); ch.3 (HCHO, VIIRS, Sentinel-2, GRIP4, EDGAR CO, EDGAR temporal profiles); ch.4 (new code files, openpyxl, config keys);
  - ch.6 (§6.14 seasons + COVID, §6.15 CO map); ch.7 (mistakes #28–37); ch.9 (~22 new terms); ch.10 (Q29–Q34); ch.11 (full pipeline incl. Phase 2, reading order 10 sessions);
  - findings §9 and Phase 1 report Appendix A gain the newer scripts.
- **Illustrated progress report PDF** (`docs/EcoTrack_Progress_Report.pdf`, 12 pages, A4), written for the faculty guide and panel. It covers the problem, study area and data, feasibility, the Phase 1 method and results, the CO₂ conversion and uncertainty, validation and the D19 correction, COVID, the Phase 2 feature table, decisions and lessons, status, next steps, and questions for the guide. Built by `src/ecotrack/progress_report.py`, which reuses the Phase 1/2 figures and draws seven new explanatory figures into `outputs/report/figures/`: pipeline, study area + grid, G2 coverage, COVID bars, D19 window comparison, cell feature maps, phase status. The numbers are read from `mc_budget.json` / `city_fit.json` or quoted from findings (post-D19). Layout was checked by rendering every page; the fixes were a table split across pages, a wrapped table label and an overlapping chart label.
- **Phase 2 completed: feature table v2.** The user asked to finish Phase 2 before regenerating the report.
  - **OSM, at last:** Overpass still failed (504 from all mirrors; the job was stopped at 21 of 35 tiles cached). Geofabrik was back, so `western-zone-261003.osm.pbf` (220,824,881 bytes, MD5 cfa964f0… matches the published one) went to `data/raw/osm/`. New `acquire/osm_pbf.py` (pyosmium) reads it in 2.5 min: 36,082 road ways and 223 `landuse=industrial` areas in the box. It writes `layers_roads.csv` (same format as the Overpass route) and the new `layers_landuse.csv` (`industrial_frac`; polygons merged so overlaps count once).
  - **Checks:**
    - OSM vs GRIP4 Spearman: major 0.84, mid 0.70, minor 0.59, total 0.78. Minor-road median 4.20 vs 0.07 km per cell confirms GRIP4's gap.
    - Major road present in 170 cells (GRIP4: 145).
    - Industrial: mean 5.3%, 19 cells > 25%. The top cells are MIDC Bhosari (97%), the Chinchwad/Akurdi belt and Talegaon MIDC. By cluster: C2 10.4%, C1 4.6%, C3 3.1%.
  - **`features.py` → v2:** 17 features (+ `industrial_frac`), OSM roads with `grip_*` cross-check columns, 0 missing. The meta file has the feature list, the OSM extract name and the CSV SHA-256 `de0200d6…`; a rebuild gave the same hash (deterministic). v1 is untouched.
  - **New QA:**
    - Spearman correlation matrix (`qa_correlation_v2.png`): |r| ≥ 0.8 only for minor/total roads 0.93, blh/ssrd 0.90, t2m/ssrd 0.80, wd850/frac_ese −0.84. `industrial_frac` is ≤ 0.4 with everything, so it adds new information.
    - **Spatial variance share:** static 1.0, NDVI/NDBI 0.97, VIIRS 0.89, **NO₂ 0.34, CO 0.02, HCHO 0.025**, weather 0. So at 1 km, CO/HCHO/weather carry timing, not location. This is recorded *before* modelling: Experiment B (+CO) can only help temporally, and Phases 4–6 need spatial-block CV.
    - Bug caught: the share first came out as 1.004 (sample vs population variance); fixed with `ddof=0`.
  - `requirements.txt` gains `openpyxl` (already used by temporal_adjust), `osmium` and `reportlab`.
  - **Docs:** findings §4b (v2 section, tables), §7 (two new limitations), §8 (next steps refreshed; it still quoted the pre-D19 2.98 Mt), §5 D20; decisions D20 "Resolved"; data dictionary (v2, `industrial_frac`); README; guide ch.3, 4, 7 (#38–39), 9 (6 terms), 11, 12 (§12.6 ending, new §12.9b, §12.11).
- **Progress report PDF regenerated** after Phase 2 completion: 13 pages. Section 7 now covers feature table v2 (four feature maps incl. industrial land; the OSM bulk-download story and GRIP4 comparison), plus a new page with the spatial-variance-share chart and the correlation matrix. Status chart: Phase 2 done. Decisions row D20 and lessons updated; the "Finish Phase 2" next step removed.
- **Progress report completeness audit** (the user asked whether the PDF follows everything). Checked the PDF text against decisions D1–D20, findings §1/§4.0, the mistake log and the proposal. **The 13-page version was a summary with gaps:**
  - D3–D7 were missing;
  - no limitations, references, synthetic-test table, Phase 3/D16 design or Experiments A–D;
  - no fit details (850 hPa, DE settings, bootstrap, DE sensitivity, IQR/QC rules, study period);
  - no robustness table (regimes, wind speeds, wind levels), zone shares, FD-vs-EMG comparison, annual conversion F, Monte Carlo table, OCO β, CO emission map, seasons, D19 quality rule, or the rejected lockdown EMG fit.

  **Now 23 pages and covers all of these:**
  - all 20 decisions with their status;
  - 16 science-changing mistakes;
  - a limitations table, references and a reproduce appendix;
  - automatic figure numbering (21 figures);
  - a new before/after uncertainty-budget chart (`outputs/report/figures/budget.png`): ratio term 25% → 14.1% (√(9.9² + 10²)), total 30.9% → 23.0%. This is the project's current answer to the research question.

  Also fixed: findings §9 reproduce block (added `osm_pbf`, `progress_report`).
- **Phase 2 report written** (`docs/phase2_report.md`; the user noticed it was missing; Phase 1 had one). It follows the Phase 1 report's structure: summary, objective, grid, layers table, roads/D20, results (column groups, meta/SHA, per-cluster means), QA (incl. correlation and spatial-variance share), deviations, limitations, implications for Phases 3–6, next steps, reproducibility, references.
  - **New finding while writing it: NDBI caveat.** NDBI is highest in rural C3 (0.054 vs C1 0.001, C2 0.027) and Spearman −0.28 with NO₂ and −0.33 with VIIRS. Dry-season bare soil has high SWIR, so NDBI is not a reliable built-up indicator here. It was added to findings §4b and §7, guide ch.12 and ch.7 (#40), and the progress-report PDF (Phase 2 page, limitations, mistakes table). README links the Phase 2 report.
  - Other per-cluster numbers: NO₂ 67.2/64.5/49.2 µmol/m²; VIIRS 24.4/27.4/10.0; roads 10.5/14.6/4.9 km; industrial 4.6/10.4/3.1%. NO₂ overpasses per cell-month 6–32 (median 25).

## 2026-10-09
- **Phase 3 started and built** (the user: "let's move on to the third phase"). D16 is still awaiting the guide, so both labels were built, and the primary is a config switch (`phase3.primary_label`) so the answer needs no rebuild.
  - **New `src/ecotrack/labels.py`** + config `phase3:` (smoothing 5 px, bootstrap 200/100). It reuses the Phase 1 inputs exactly (same day selection, τ, background, IQR).
    - **L-fd** = 5 km-smoothed NO₂ FD share × seasonal EMG NOx × 162.66.
    - **L-co** = CO FD share × multi-year city CO₂.
    - Units t CO₂/km²/yr (midday rate); `_annual` ÷ F = 1.214 (mean of the two D17 profile variants).
  - **Checks:**
    - the rebuilt NO₂ map equals `divergence_map.npz` exactly;
    - cell corridor shares 20.7% / 14.3% vs pixels 21.0% / 14.5%;
    - smoothing 3/7 px r ≥ 0.979;
    - per-season NO₂ maps r 0.98–0.99 vs multi-year; CO 0.24–0.86;
    - unit and conservation tests (`tests/test_labels.py`; 15 tests pass).
  - **D21 (new, proposed):** per-season CO FD totals 226/258/232/266/261 ± 28–48 mol/s give between/within **0.49** (NO₂ EMG 2.8), so seasonal CO totals are not resolvable. L-co is made spatial-only (`co_seasonal_scale: false`). First run (seasonal L-co): ceiling 0.69, corridor totals 444–523 kt; after D21: 0.75, 488 kt every season.
  - **Results:**
    - L-fd median 2,374 t/km²/yr [p1 649, p99 4,852], 0% negative, median rel. sd 8%, ceiling 0.97, spatial share 0.85.
    - L-co median 2,010 [−1,019, 5,203], 11.6% negative (rural C3, |value| < 1σ; kept to avoid an upward bias), rel. sd 34%, ceiling 0.75.
    - Cell r(L-fd, L-co) 0.93.
    - Clusters (L-fd / L-co): C1 3,427 / 2,880; C2 3,067 / 2,593; C3 1,358 / 545.
    - Corridor L-fd 462/642/781/709/706 kt/yr.
  - **Circularity measured (Spearman with season-mean features):**
    - L-fd: NO₂ 0.91 (link), VIIRS 0.75, roads 0.54, NDBI −0.45.
    - L-co: NO₂ 0.79, VIIRS 0.72, roads 0.61, `co_norm` only 0.27, because the CO column has ~no spatial variance (Phase 2), while the label comes from the emission map.
  - Inventories (reference): ODIAC 0.885/0.888, EDGAR 0.655/0.481.
  - **Docs:**
    - new `docs/phase3_report.md`; new guide ch.13; decisions (D16 implementation, D21);
    - findings §1 item 17, new §4c, §5 D21, §7 two rows, §8, §9;
    - phase3_design status box; data dictionary (labels section); README;
    - guide ch.0, 4, 9 (5 terms), 10 (Q35–Q39), 11.
- **Progress report PDF updated for Phase 3** (24 pages): section 8 now shows labels v1 (comparison table, label maps, checks, D21, measured circularity) and the experiments; D21 added to the decisions table; status chart, pipeline diagram, next steps and the questions for the guide updated.

## 2026-10-10
- **Enlarging the training data (D22)**, following the guide-style review: corridor-only labels give too few independent areas, are dominated by one gradient, and Experiment B is likely null. The user chose to enlarge the training data.
  - `grid.py` gains a regional mode (`ECOTRACK_GRID=region`): cells within 30 km of the source, ≥ 5 km inside the cube box, plus all corridor cells. Result: **2,894 cells** (268 corridor + 2,626 outside); all 268 corridor cells coincide with the corridor grid. Ids are UTM-km based (`g<E>_<N>`); columns `in_corridor` and `corridor_cell_id`. Every downstream output gets a `_region` suffix.
  - **OSM (regional):** first attempt failed with MemoryError (0.21 GB RAM free; C: only 2.6 GB free, so the page file can't grow). Fixed by caching node locations in a file on D: (`sparse_file_array`; a ~550 MB temp file, deleted after). Result: 75,639 road ways, 341 industrial areas; 840 cells with a major road; 65 cells > 25% industrial. **Corridor cells identical to the corridor-grid values** (max difference 1e-14).
  - **Earth Engine (regional):** the first run took ~6.5 min/month. Cause: `cells_fc()` built one client-side collection of all 2,894 polygons, so every chunked request uploaded ~1.5 MB. Fixed by building each chunk client-side from its own cells (also in `roads_grip.py`): **1.7 min/month**. Completed months are kept (resumable).
  - **Analysis plan drafted** (`docs/phase5_analysis_plan.md`): pre-registration of experiments, controls (geography-only null N0, shuffled N1, residual "beyond geography" target, feature-group ablation), splits (spatial blocks from the variogram; corridor transfer; PCMC hold-out; leave-one-season-out), fixed model settings, metrics (ΔR² over N0, spatial/temporal decomposition, ceiling-normalised), the paired block-bootstrap decision rule, and predictions P1–P7. To be frozen by commit before training.
  - **Phase 4 code** (`src/ecotrack/tensor.py`, config `phase4:`): season means (wind direction as sin/cos), label join, variogram of the detrended L-fd, blocks and folds, corridor and PCMC splits.
    - Dry run on the corridor: practical range 6.8 km, first lag at 95% of variance 5.5 km → **7 km blocks, only ~5–6 independent areas in the corridor** (worse than the ~11 guessed in Phase 3; supports D22).
    - The corridor variogram shows a hole effect (narrow, elongated domain), so the block rule now takes the larger of the fitted range and the empirical first crossing of 95% of the variance. Fixed before the regional result was seen.
  - Installed scikit-learn 1.9.1 and xgboost 3.2.0 (requirements updated).
- **Regional extraction finished** (the previous session ended while it ran; it had completed: 40 months, 5 seasons with 76–98 Sentinel-2 scenes each, GRIP4).
  - The user freed C: (now 14 GB).
  - 0 missing values. Corridor cells identical to the corridor grid for every Earth Engine layer (≤ 4e-14 relative; GRIP 1e-11).
- **Regional features** (`feature_table_v2_region.csv`): 115,760 rows; 0 missing in all features; ODIAC reference missing for 12 cells (480 rows).
  - Spatial variance share: NO₂ 0.57 (corridor 0.34), HCHO 0.15 (0.03), CO 0.04.
  - VIIRS 0.04–111; NDVI down to −0.33 (lakes); a few slightly negative monthly HCHO means (rural retrieval noise).
- **Regional labels** (`labels_v1_region.csv`, 14,470): checks unchanged (map identical to Phase 1; corridor shares 20.7% / 14.3%).
  - L-fd median 971 t/km²/yr, 6.7% negative, ceiling 0.99, spatial share 0.94.
  - L-co median rel. sd 63%, 20.4% negative, ceiling 0.78.
  - L-fd vs L-co r = 0.75 (corridor 0.93). L-fd vs features: NO₂ 0.93, VIIRS 0.87, HCHO 0.69. Inventories: ODIAC 0.90, EDGAR 0.78 (L-fd).
  - **Two bugs** found on the new grid: the figure read corridor cell shapes; the smoothing check summed all regional cells as "corridor" (117%). Fixed; the corridor labels were rebuilt byte-identical (git diff empty).
- **Phase 4, block size.**
  - The label-variogram rule failed on the region: the detrended label keeps rising to 30 km; the fit hit its 100 km bound (2 blocks).
  - Rethought (D23): block size from the variogram of label *errors* (30 bootstrap NO₂ maps − main map).
  - First fit failed numerically (values ~1e-18); fixed by fitting in units of the sill.
  - Regional range 14.7 km (first 95% crossing 14.5 km) → **15 km blocks, 23 blocks, ~13 independent areas**. Corridor: 9.5 km → 10 km, 9 blocks, ~3 areas.
  - Fixed-denominator and mean-removed variants also give 14.5 km (not a common-scale artefact).
  - Folds were badly unbalanced with random assignment (207–1,057 cells), so they are now balanced largest-first: 577–582. Refactored as `block_folds()`; the output hash is unchanged.
- `tests/test_tensor.py` (circular wind mean; fold balance and reproducibility): 17 tests pass.
- **Analysis plan updated** (still a draft, to be frozen): input SHA-256s, regional ceilings, the L-co corridor focus, §4.1 15 km with reasoning, robustness at 10/20 km, PCMC counts, §10 history table.
- **Docs:** new `docs/phase4_report.md`, guide ch.14; decisions D22 results + D23; findings §1 item 18, §4d, §5, §7, §8, §9; data dictionary (model table); README; guide ch.0, 4, 7 (#41–44), 9 (6 terms), 10 (Q40–Q43), 11.
- **Analysis plan finalised for freezing** (user: "next").
  - **Range check, no models** (tree models can't predict above their training maximum): the corridor-transfer and PCMC splits have no test row above their training max. **Block fold 3** (holding the central-Pune peak) has 139 of 2,890 test rows above its training max, so it gets per-fold reporting, the pooled comparison is repeated without fold 3, and ridge is shown for that fold.
  - **Test-set block counts:** corridor 7 blocks but uneven (117/55/44/31/14/4/3 cells); **PCMC only 2 blocks (58 + 5 cells)**, so it is a descriptive case study with no significance claim.
  - **Gaps closed** (each would otherwise have been a post-hoc choice):
    - primary model = Random Forest (ridge and XGBoost as robustness);
    - **four primary hypotheses H1–H4**; everything else is secondary;
    - spatial and temporal skill and N1 defined precisely;
    - leave-one-season-out scores temporal skill only;
    - the L-co experiment list and the residual-target scope.
  - Status set to **FROZEN**; it takes effect with the user's commit, before any training.
- **Phase 5 code written** (`src/ecotrack/experiments.py`).
  - It checks the model table's SHA-256 against the plan and refuses to run unless the plan says FROZEN.
  - A `--smoke` mode replaces the labels with random noise and uses 20-tree models, so the plumbing can be tested without revealing any real result.
- **The smoke test caught a flaw in the decision rule.** On pure-noise labels, 4 of 5 primary contrasts came out "SIGNIFICANT" (H1 −0.028, H2a +0.061, H2b +0.082, H3 −0.021).
  - **Cause:** on noise, a model's out-of-sample error grows with how much its predictions vary, and that differs between feature sets. A 1-feature RF (A) can't decorrelate its trees, so it varies more than a 2-feature RF (B), and B "beats" A on noise.
  - The block bootstrap resamples only the test blocks, so it measures this systematic model-variance difference very precisely and calls it significant. On real data it would masquerade as "CO adds skill".
  - **Proposed fix:** compare each experiment against its own shuffled twin (same features and model, feature rows permuted in training), i.e. [s(E1) − s(E1 shuffled)] − [s(E2) − s(E2 shuffled)]. The variance artefact cancels.
  - **Calibration started** (`--calibrate 3`): 3 noise seeds with the real 500-tree settings, plain rule vs shuffle-corrected rule, counting false positives. Still pre-freeze: the plan is not committed and no model has seen a real label.
- **Calibration of the bootstrap rule** (real 500-tree settings, 3 noise seeds):
  - plain rule: **7 of 9 false alarms**;
  - one-shuffled-twin correction: **2 of 9**.
  Neither is acceptable.
- **Decision rule redesigned as group permutation tests.**
  - **Method:** fit the base model + group G with real values, then refit 99 times with G's training rows shuffled; p = (1 + #null ≥ observed)/100; significant if p ≤ 0.05.
  - Both arms have identical inputs, and refits carry the training randomness.
  - **Hypotheses restated** as "does G add skill to a base model that includes geography":
    - H1: activity layers on geography + NO₂ + CO + weather/HCHO;
    - H2a/H2b: CO on geography + NO₂ (spatial / temporal);
    - H3: D's features on the residual target;
    - H4: NO₂ on geography for L-co in the corridor.
  - Secondary results are point estimates only. Robustness = the same sign with ridge, XGBoost, 10/20 km blocks and without fold 3 (9 shuffles each).
  - One RF fit (500 trees, 12 cores) takes 2.8 s.
  - `experiments.py` rewritten; the smoke test passes (noise: all "no detectable effect").
  - **Permutation-test calibration started:** 5 noise seeds × 5 tests, 19 shuffles, real settings (~2 h). The plan's §3.1, §7, §8 and §10 were updated (pre-freeze).
- **Permutation calibration, after 15 of 25 tests** (independent noise):
  - H1, H2a, H3, H4: p-values spread 0.10–0.85, no false alarms.
  - **H2b (CO temporal) gave p 0.10, 0.05 (false alarm), 0.10**, with positive effects each time. With 19 shuffles, three p ≤ 0.10 in a row has chance ≈ 0.001: **a bias**.
  - **Cause:** CO varies mostly between seasons, so shuffling its rows destroys its seasonal structure, and the shuffled versions are an unfair null for a *temporal* test.
  - **Fix:** H2b uses **season permutations**. Each row gets CO from the same cell in another season (all 119 non-identity orders of 5 seasons in the real run; 19 random ones in calibration). Each season's CO map stays realistic; only its alignment with the label's seasons breaks.
- **Second, harder null for the spatial tests:** smooth random maps (Gaussian-weighted white noise, σ = 6 km; the same in every season, plus 10% noise). Its variogram matches the real L-fd's (50% of the 30 km semivariance at 15.5 km vs 14.5 km).
  - Queued: H2b season-permutation calibration (5 seeds) and H1/H2a/H3/H4 on smooth nulls (5 seeds), after the current run.
  - `experiments.py`: `perm="seasons"` option; `noise_labels(smooth_km)`; `--smooth-km`, `--only`; a harmless sklearn warning silenced.
- **Permutation calibration finished** (independent noise, 5 seeds, 19 shuffles, real settings, 174 min): **2 of 25 false alarms (8%)**, both from the row-shuffled H2b (p 0.10, 0.05, 0.10, 0.55, 0.05). **H1, H2a, H3, H4: 0 of 20** (p 0.10–0.95). This confirms the H2b bias and the switch to season permutations. File: `outputs/phase5/permutation_test_calibration.json`.
  - Next (run manually by the user): `--calibrate 5 --only H2b` (season permutations) and `--calibrate 5 --smooth-km 6 --only H1 H2a H3 H4` (smooth nulls).
- The first H2b season-permutation run crashed ("assignment destination is read-only": pandas returned a read-only array). Fixed with `to_numpy(float, copy=True)`; the season path was smoke-tested on noise. The smooth-null calibration (H1/H2a/H3/H4, σ 6 km) is running; the H2b season calibration is queued after it.
- **Smooth-null calibration exposed a fundamental flaw in row shuffling.** Null labels: smooth random maps, σ = 6 km, as smooth as L-fd.
  - Partial run (13 tests): **8 of 12 false alarms** for H2a/H3/H4 (all at p = 0.05, the minimum with 19 shuffles), while H1 sat at p = 1.00 every time (the opposite extreme). Stopped early; the verdict was clear.
  - **Why:** two unrelated *smooth* maps often line up by chance; with ~13 independent areas, chance correlations of about 0.3 are common. A row-shuffled feature is no longer smooth, so it never lines up by chance, and the real (smooth) feature "wins" whenever it happens to resemble the label. Row shuffling is not a valid null for map data. The independent-noise calibration missed this because noise labels have no smoothness to line up with.
  - **Fix: rotation ("spin") null** for the spatial tests H1, H2a, H3, H4.
    - Each null rotates the tested group's maps about the emission source (the regional grid is a 30 km disk around it), alternating plain rotations and mirror-then-rotate, at angles spread over 20–340°. The same transform is applied to every season, for training and test rows.
    - A rotated map keeps its smoothness and its rings around the city; only its directions stop lining up. The test therefore asks whether the real *placement* matters beyond geography.
    - **Checks:** distance to the source is preserved within 30 km (median change 0.2–0.35 km, max 0.8 km). Corridor cells beyond 30 km (the Talegaon end, ~9% of corridor cells) take the nearest grid cell, with up to 9 km distortion (documented). Rotated NO₂ still correlates 0.43–0.93 with real NO₂ (the radial part is kept by design).
  - H2b keeps season permutations (the same idea in time).
  - **Calibration rerun:** spin tests on smooth nulls (5 seeds × H1, H2a, H3, H4) and H2b season permutations on independent noise (5 seeds).
- **Calibration of the final decision rule: passed.** Real settings throughout (RF 500 trees, 19 nulls per test, 5 seeds).
  - **Rotation tests on smooth null maps (σ 6 km): 1 false alarm in 20 (5%).** p-values: H1 0.70/0.40/0.65/0.15/0.60; H2a 0.85/0.50/0.90/0.05/0.45; H3 0.70/0.70/0.10/0.25/0.55; H4 0.30/0.10/0.10/0.95/0.40. File: `outputs/phase5/permutation_test_calibration_smooth6km_H1_H2a_H3_H4.json`. For comparison, row shuffling on the same null type gave 8 of 12.
  - **H2b season permutations on independent noise: 0 false alarms in 5** (p 0.45, 0.30, 0.25, 0.80, 0.30; row shuffling on the same seeds gave 2 of 5, with 4 of 5 p ≤ 0.10). File: `outputs/phase5/permutation_test_calibration_H2b.json`.
  - Code matched to the plan: the primary H2b run uses **all 119** season orders (calibration and robustness sample a subset).
  - **The plan is ready to freeze.** The user's commit of `docs/phase5_analysis_plan.md` will be the pre-registration timestamp; no model has seen a real label.

## 2026-10-11
- **Pre-run hardening of `experiments.py`** (no change to the analysis):
  - **Checkpointing:** every finished permutation test is saved to `outputs/phase5/results_partial.json`; a rerun with the same input SHA resumes and skips finished tests. The first version ran the robustness test before checking whether it was done, so resume saved no time; caught in review and fixed.
  - **Full end-to-end rehearsal** on noise labels with tiny models, after the rotation and season changes: all stages ran (5 primary, 21 robustness, descriptive, ablation, figures; exit 0, 3 min). All primaries were "no detectable effect" on noise; robustness signs flip at random (correct for noise).
  - **Resume tested:** "Resuming: 5 primary and 21 robustness tests already done".
- **Correction:** the row-shuffle calibration on smooth nulls (2026-10-10) had **8 false alarms in 13 tests**: 8 of the 9 H2a/H3/H4 tests, while the 4 H1 tests sat at p = 1.00. The entry above says "8 of 12"; that was a miscount. The conclusion is unchanged. Corrected in the plan as a dated post-freeze amendment (no rule changed).
- **Explanation figures** (`src/ecotrack/calibration_figures.py`, `outputs/phase5/figures/`; meaningless labels only):
  - `calibration_data.png`: the real label vs the two fake-label types (noise; smooth σ 6 km), and night lights real / scrambled / rotated.
  - `calibration_methods.png`: false-alarm rate and every p-value for each method. Compare scores 7/9; one twin 2/9; scramble on noise 2/25 (both H2b); scramble on smooth maps 8/13; rotate 1/20; season swap 0/5.
  - `calibration_example.png`: one test opened up (H4, NO₂, on smooth fake label seed 1).
    - Scrambled fakes scored 0.362–0.413 against real NO₂'s 0.492: real beats 19 of 19, p = 0.05, a false alarm.
    - Rotated fakes scored 0.387–0.559: real beats 14 of 19, p = 0.30, correct.
  - `perm_test` now also returns every null score (`null_scores`); output field only, no analysis change.
- **Numeric example values** (`src/ecotrack/calibration_values.py` → `outputs/phase5/calibration_example_values.csv`, `calibration_example_scores.csv`): six example cells, season 2022-23.
  - Real features and label: central Pune L-fd 5,064; PCMC industrial cell 3,572 (97% industrial); lowest −346.
  - Fake labels (noise / smooth, seed 1).
  - Night lights real / scrambled / rotated. The PCMC cell's rotated value comes from a cell at 18.8 km vs its own 18.6 km: same distance, wrong direction.
  - The example test's 19 scrambled and 19 rotated fake scores against real NO₂ 0.492: scrambled max 0.413, so p = 0.05 (wrong); rotated 0.387–0.559, real beats 14 of 19, so p = 0.30 (right).

## 2026-10-12
- **Worked example per decision-rule version** (`src/ecotrack/calibration_walkthrough.py` → `outputs/phase5/calibration_walkthrough.json`; fake labels only; recomputed with the current shuffling code).
  - Noise seed 2:
    - **V1:** A −0.1218, B −0.0636, B−A +0.0582 [+0.037, +0.081], a false alarm.
    - **V2** (one twin each): corrected −0.0161 [−0.067, +0.030], ok on this seed. It failed on seed 1 in the calibration (+0.052, significant).
    - **V3** (H2b, rows scrambled): real −0.0634 beats all 19 fakes (−0.1154 to −0.0660), p = 0.05, a false alarm.
    - **V4b** (seasons swapped): fakes −0.0776 to −0.0551, real beats 14 of 19, p = 0.30, ok.
  - **V3a/V4a** from `calibration_example.json`.
- Review 2 diagrams added (local, git-ignored folder): `12_srs_structure` (SRS sections, IEEE 830 / ISO 29148) and `13_requirement_analysis_model` (SRS §8: scenario, data, flow, behaviour, with requirement coverage).

## 2026-10-14
- **Live demo module** `src/ecotrack/demo.py` (for the guide's "working module" check): the real Phase 1 pipeline on the real data in about 17 s.
  - Steps: load cube (1,004 days) → pair with ERA5 (187 calm, 781 windy) → source 18.485 N 73.855 E → rotate and build the line density → one EMG/DE fit (R² 0.998) → τ 1.09 h, E(NOx) 0.663 kg/s → × 163 ÷ F 1.21 = 2.80 Mt CO₂/yr. Matches `city_fit.json`; the Monte Carlo median is 2.79.
  - `--boot 20` adds a quick 95% range (0.636–0.706 kg/s; the full run uses 200 refits: 0.620–0.715).
  - Writes only to `outputs/demo/`. README updated.

## 2026-10-19
- **User/machine-perspective diagram of the ideal final product** (requested by the guide). Published as a private artifact page: https://claude.ai/artifact/CcgaijquQv9JLb5wkxkQXd. No analysis changed; all numbers come from existing files.
  - Shows the planned tool: the user clicks a 1 km corridor cell and season; the machine locates the cell (lat/lon → UTM 43N → `c013_017`), runs the trained model on the saved 17-feature row, explains it by feature group, and adds wind, inventories and the 5-season trend. All heavy steps (download, QC, gridding, labels, training) run before any click, once per season.
  - Worked example, Pimpri `c013_017`, 2022–23 (from `labels_v1.csv`, `feature_table_v2.csv`): L-fd annual 3,110 t CO₂/km²/yr (±154 1σ, scaled from the midday sd 188), rank 38 of 268; corridor total 0.58 Mt/yr. Percentiles among the 268 cells: night lights 98th, road length 93rd (20.4 vs median 7.3 km), industrial land 87th, NO₂ 82nd, NDVI 18th. EDGAR 5,169 and ODIAC ≈ 22,000 t/km²/yr (1,834/month × 12). Wind 850 hPa from 165° at 3.9 m/s, ESE share 0.53. Seasons 2019–20 → 2023–24: 2,026 / 2,814 / 3,424 / 3,110 / 3,095.
  - The value shown is the Phase 3 label (the model's target); the model prediction slot fills after Phase 5. The app itself (click path and screen) is planned, not built.
- **System architecture diagram** (guide's request): `docs/figures/system_architecture.svg` + `.png`, built by `python docs/figures/make_system_architecture.py` (plain SVG via `_svgkit`, Figma-importable). Two parts, as the guide asked:
  - **What the user does:** open the map → select a grid cell + season → read the result → explore.
  - **What the machine does**, every step from the selection to the output (M1–M12): receive the selection (lat/lon → UTM 43N → `c013_017`) → collect raw data → preprocess (cloud ≤ 0.3, SZA ≤ 70°, ≥ 50% coverage, IQR k = 3, CO terrain correction, S2 cloud mask) → pair with ERA5 wind → put on the 1 km grid → 17-number feature vector → physics estimate (EMG NOx 0.663 kg/s × 163 → 2.79 Mt/yr; flux divergence → cell 3,110) → Random Forest prediction → uncertainty → explanation → inventory comparison and 5-season trend → send the result.
  - Footnote: in the working system M2–M8 run once per season for every cell and are saved, so a click returns in under a second. Dashed borders mark what is still to build (model: Phase 5; selection screen and output: the app).
  - A first layered version (presentation / application / store layers) was replaced: not what the guide asked for. PNG rendered with headless Edge (Playwright's bundled browser is not installed).
- **Cell-click flow diagram** (guide's request: once a cell is chosen on the finished dashboard, what happens inside the machine, headings only): `docs/figures/cell_click_flow.svg` + `.png`, built by `python docs/figures/make_cell_click_flow.py`. User clicks a cell → 1 Identify cell & date → 2 Fetch fresh data → 3 Quality control → 4 Pair with wind → 5 Map to 1 km grid → 6 Build feature vector → 7 Model prediction → 8 Uncertainty → 9 Explain drivers → 10 Compare & package → dashboard shows the result. Saved knowledge built in advance (pixel history 2019–24, static layers, trained model) feeds steps 3, 5, 7.
  - Assumes the "as of today" design discussed today: fresh TROPOMI from GEE's near-real-time collection (`S5P/NRTI`, hours of latency), ERA5T about 5 days behind, estimate from all usable days of the current season so far, bootstrap range over days. Open point for the guide: the model would need training on monthly windows (monthly labels) to support this. Not yet a decision entry.

## 2026-10-20
- **Cell-click diagram redrawn for real time** (`docs/figures/cell_click_flow.svg` / `.png`, same script). It now starts with the user: open the dashboard → **pick a date** (today or a recent day) → click a cell → see the result. Inside the machine, all 12 steps run live at each click: read the request → check data availability (incl. today's pass) → fetch live satellite data (TROPOMI via Earth Engine) → fetch live weather → quality control → pair with wind → map to 1 km grid → feature vector (season start → chosen date) → model prediction → uncertainty → explain drivers → package the result (incl. today's NO₂ map). Saved knowledge (pixel history, static layers, trained model) feeds steps 5, 7, 9. Same open point as yesterday: the model needs training on monthly windows to support this.

## 2026-10-29
- **Project report in the SPPU university format** (modelled on a sample BE report): `docs/EcoTrack_Project_Report.docx`, 39 pages. It is git-ignored (local only). Chapters follow the sample: introduction, literature review, requirements, design and methodology (system architecture and real-time cell-click figures, every method with its equations), feasibility, risks and plan, results and expected outcomes, future enhancements; references and appendices (test cases with actual results for the method tests; dashboard tests still to be run). Contains 12 figures and 12 tables, all values taken from existing outputs. Team members, PRNs, guide, HoD, principal, department and college are yellow-highlighted placeholders. Phase 5 is described as in progress and the dashboard as planned. Built with a docx-js script kept in the session scratchpad; the table of contents was filled in through Word.

## 2026-12-10
- **Phase 5 run complete** (`python -m ecotrack.experiments`, 151.1 min; frozen inputs `model_table_v1_region.csv` SHA-256 `347dbb72…`). Outputs: `outputs/phase5/results.json`, `oof_predictions.csv`, `figures/skill_label_fd.png`, `figures/skill_label_co.png`.
  - **Primary hypotheses (Random Forest, 99 spin nulls / 119 season orders):**
    - **H1** (activity layers on geo + NO₂ + CO + weather/HCHO, L-fd 15 km): 0.9569 vs null 0.9572, effect −0.0004, p = 0.63 (**no detectable effect**; sign flips across robustness variants).
    - **H2a** (CO on geo + NO₂, L-fd 15 km spatial): 0.9572 vs 0.9585, effect −0.0013, p = 0.83 (**no detectable effect**; sign flips).
    - **H2b** (CO on geo + NO₂, L-fd LOSO temporal): −0.3416 vs −0.1341, effect −0.2075, p = 0.80 (**no detectable effect**; sign flips).
    - **H3** (all of D on distance-detrended L-fd residual, 15 km): 0.7757 vs 0.6618, effect **+0.1139, p = 0.04** (**significant**; positive in all 5 robustness variants: ridge, xgb, 10/20 km, without fold 3).
    - **H4** (NO₂ on geo, L-co corridor 15 km): 0.8290 vs 0.7985, effect **+0.0305, p = 0.02** (**significant**; positive in all 4 variants).
  - **Descriptive highlights (RF, 15 km blocks):** L-fd `N0` 0.838, `N1` −0.171, `A` 0.825 (spatial 0.899, temporal −0.364), `B` 0.833, `C` 0.888 (temporal **+0.762**; corridor 0.956 / temporal +0.880), `D` **0.904** (spatial 0.908, temporal +0.844, ceiling-normalised 0.914). On PCMC hold-out: `N0` −2.828 (spatial −6.730), `A` spatial 0.757, `C` **0.780** (spatial **0.821**), `D` 0.665 (spatial 0.443). On L-co (corridor 15 km): `N0` 0.756, `N1` −0.340, `A` 0.282, `C` **0.675** (90% of ceiling), `D` 0.564.
  - **Ablation (L-fd / L-co ΔR²):** `NO2` +0.0842 / +0.0724; `weather+HCHO` +0.0357 / +0.1847; `night lights` +0.0070 / +0.0194; `roads` +0.0023 / +0.0166; `land cover` +0.0017 / −0.0022; `industrial land` +0.0006 / −0.0010; `CO` +0.0043 / —.
  - **Takeaway:** NO₂ genuinely locates emissions beyond geography (H4), weather + HCHO unlocks seasonal timing (`A` → `C`), CO has no 1 km ML skill (value stays in D12), and human-activity layers are redundant at the ~5 km resolution of `L-fd` (H1 null) and hurt out-of-area transfer to PCMC (`C` > `D`).

## 2026-12-11
- **Docs updated for Phase 5:** wrote `docs/phase5_report.md`; updated `docs/findings.md` (§1 item 19, §4e, §7, §8, §9), `README.md` (stage + report link), and `docs/research_log.md`. Ready for Phase 6 (nested-CV hyperparameter tuning on `D` per plan §5).

## 2026-12-12
- **Why H1, H2a and H2b are null: post-hoc diagnostics** (`src/ecotrack/phase5_diagnostics.py` → `outputs/phase5/null_diagnostics.json`; descriptive only, no frozen test, p-value or verdict changed).
  - **L-fd is exactly rank-1:** each cell's L-fd ÷ its 5-season mean = 0.700, 0.972, 1.183, 1.075, 1.070 in every cell (SD 3 × 10⁻¹⁶); 94.2% of the variance is spatial. Its time signal is therefore 5 numbers.
  - **H1:** geography + NO₂ give OOF spatial R² 0.958 on 15 km blocks (ceiling 0.99). Their cell-mean error correlates with the activity layers at ρ −0.208 (NDBI) to +0.190 (VIIRS). The best-case gain is 0.208² × 0.042 ≈ 0.0018, about 1 null SD (0.0014).
  - **H2a:** `co_norm` spatial variance share is 14.7% (NO₂ 85.8%); its map is ρ 0.86 with NO₂; its correlation with the leftover error is ρ +0.06.
  - **H2b:** CO season means correlate with the L-fd multipliers at r = −0.29 (NO₂ +0.77); the within-cell anomaly correlation is −0.20.
    - LOSO base (geo + NO₂) temporal R² is +0.081. Adding CO gives −0.342; the held-out 2022-23 multiplier is predicted at 1.397 (true 1.075).
    - Permuted CO averages −0.134, so any extra seasonal column already costs ~0.22.
  - **Correction: block-CV temporal R² is season identification.** RF, `blocks15`, L-fd, temporal R²:
    - geography + NO₂: 0.457;
    - + one-hot season ID: **0.915**;
    - + `blh_m` alone (spatial share 0.000): 0.782;
    - + all of C: **0.920**.
    - The 2026-12-10 takeaway "weather + HCHO unlocks seasonal timing" is withdrawn. On unseen seasons (LOSO) every set stays negative (C −0.991).
- **Docs updated:** `docs/phase5_report.md` (summary item 5 corrected, new §1.1, §2.1 LOSO bullets, P3, appendix), `docs/findings.md` (item 19, §4e, limitations, §9 commands, output index).
- **Exploratory feature check started (post-freeze, outside the plan's primary tests).** Goal: see whether processed CO and smoothed activity layers carry information that raw `co_norm` and 1 km layers did not. Criteria written **before** computing anything:
  - **Candidates:**
    - CO: `dco` (CO minus each overpass's scene median, season mean, ~5 km smoothed);
    - CO: `co_fd_season` (per-season CO flux divergence, the L-co method);
    - CO: `co_fd_multi` (multi-year CO flux divergence = L-co share map);
    - CO: `co_no2_slope` (per-pixel ΔCO/ΔNO₂ regression slope across overpasses, per season);
    - activity: VIIRS, roads and industrial land smoothed to 3 and 5 km.
  - **Spatial pass:**
    - |ρ| with the geography + NO₂ out-of-fold leftover (L-fd, cell means) **≥ 0.27**;
    - equivalently, best-case gain ρ² × 0.042 ≥ 0.003 (≈ 2 null SD of H1/H2a).
    - Raw `co_norm` gives 0.06.
  - **Temporal pass (descriptive, 5 points only):**
    - season means correlate with the L-fd multipliers at **r ≥ +0.7** (NO₂: +0.77; raw CO: −0.29);
    - within-cell anomaly correlation > 0.
  - **What happens next:** only candidates that pass go into an exploratory Phase 6 experiment, labelled post-hoc. H1/H2a/H2b keep their frozen null verdicts.
- **Exploratory feature screen: results** (`src/ecotrack/explore_features.py` → `data/processed/feature_extra_v3_region.csv`, `outputs/exploratory/feature_check.json`).
  - **Reference point:** geography + NO₂ out-of-fold spatial R² = 0.958; leftover share 0.042. The pass mark is |ρ| ≥ 0.27 with the cell-mean leftover.
  - **Results (ρ with L-fd leftover; best-case gain; ρ with L-co corridor leftover):**

    | Feature | ρ (L-fd leftover) | Best-case gain | ρ (L-co corridor leftover) | Screen |
    |---|---:|---:|---:|---|
    | raw `co_norm` | +0.059 | 0.0001 | — | fail |
    | `dco` (background removed) | +0.090 | 0.0003 | — | fail |
    | `co_fd_season` | **+0.279** | 0.0033 | — | **pass** |
    | `co_fd_multi` | **+0.273** | 0.0031 | — | **pass** |
    | `co_no2_slope` | −0.208 | 0.0018 | −0.520 | fail |
    | raw VIIRS / 5 km | +0.190 / +0.196 | — | — | fail |
    | raw major roads / 3 km / 5 km | +0.183 / +0.263 / **+0.284** | 0.0034 at 5 km | — | 5 km **passes** |
    | all roads 1 / 3 / 5 km | +0.171 / +0.177 / +0.170 | — | +0.192 / +0.246 / **+0.285** | fail on L-fd |
    | industrial land 1 / 5 km | +0.093 / +0.170 | — | — | fail |

  - **Background removal works, but only for time.**
    - Spatial share rises from 14.7% to **92.1%**. This is cosmetic: within a season, subtracting each day's scene median barely changes the map.
    - The leftover correlation stays low (+0.09).
    - The seasonal direction flips to the right sign: season-mean r from −0.29 to **+0.38**, anomaly corr from −0.20 to **+0.25**. Still below the +0.7 bar.
  - **Wind-aware CO (flux divergence) is the CO form with independent spatial information.** It is only weakly tied to NO₂ (ρ 0.66 vs 0.86 for raw CO).
  - **`co_fd_season`, time:** season r = **+0.864** (passes), but anomaly corr only +0.029. With 5 seasons and Phase 3's between/within ratio of 0.49 (D21), this is treated as unconfirmed until X3.
  - **Smoothing helps major roads**, matching the ~5 km label: 0.183 → 0.284.
  - **L-co (independent of roads):** all roads at 5 km reach ρ 0.285 with the corridor leftover.
  - **Circularity flags:**
    - `co_fd_*` and `co_no2_slope` use CO, so their L-co correlations are not independent evidence. `co_fd_multi` *is* the L-co share map.
    - The CO:NO₂ slope (−0.52 with the L-co leftover) is a sector/combustion indicator to revisit for D12 (sector split), not a feature.
  - **Caveats:**
    - With ~13 independent 15 km areas, a ρ of 0.27–0.28 is a screen, not evidence.
    - **Started exploratory permutation tests X1–X5** (`src/ecotrack/explore_tests.py`, 99 spins / 119 season orders, checkpointed to `outputs/exploratory/tests.json`):
      - X1 `co_fd_multi`, space;
      - X2 `co_fd_season`, space;
      - X3 `co_fd_season`, time (LOSO);
      - X4 major roads 5 km on geography + C;
      - X5 all roads 5 km on L-co corridor.
- **Exploratory permutation tests X1–X5 finished** (`src/ecotrack/explore_tests.py` → `outputs/exploratory/tests.json`, `tests.log`; RF, 99 spins / 119 season orders, about 66 min in total). "Base" = the same model without the feature.

  | Test | Base | With feature | Gain over base | Null mean ± SD | Effect | p |
  |---|---:|---:|---:|---:|---:|---:|
  | X1 `co_fd_multi`, geo + NO₂, L-fd spatial | 0.9579 | 0.9686 | **+0.0107** | 0.9576 ± 0.0039 | +0.0110 | **0.01** |
  | X2 `co_fd_season`, geo + NO₂, L-fd spatial | 0.9579 | 0.9611 | +0.0032 | 0.9587 ± 0.0013 | +0.0025 | 0.06 |
  | X3 `co_fd_season`, geo + NO₂, L-fd LOSO temporal | 0.0812 | 0.1209 | +0.0397 | 0.0992 ± 0.0183 | +0.0217 | 0.11 |
  | X4 `road_major_km_5km`, geo + C, L-fd spatial | 0.9591 | 0.9608 | +0.0017 | 0.9579 ± 0.0013 | +0.0029 | **0.01** |
  | X5 `road_total_km_5km`, geo + NO₂, L-co corridor spatial | 0.8290 | 0.8310 | +0.0020 | 0.7969 ± 0.0221 | +0.0341 | 0.05 |

  - **X1 is the only clear gain.** Wind-aware CO adds +0.011 spatial R² (raw CO in H2a: −0.0013, p = 0.83). Caveat: it is the L-co share map, and it uses the same ERA5 wind as L-fd's construction, so part of the gain may be shared processing.
  - **X4 is real but tiny:** +0.0017 over base, against roughly 0.03 of headroom.
  - **X5 is not meaningful.** Its low p comes from rotated roads hurting the model (null 0.797 < base 0.829); the real gain is only +0.002.
  - **X3 (CO timing):** wind-aware CO no longer hurts (raw CO took LOSO temporal R² to −0.34), but it is not significant with 5 seasons.
  - **Verdict (exploratory):**
    - candidate for Phase 6: `co_fd_multi`, labelled post-hoc, with a construction-link check;
    - minor: `road_major_km_5km`;
    - dropped: X2, X3, X5 features.
    - H1/H2a/H2b stay null.

## 2026-12-13
- **Construction-link check for X1 (wind-aware CO) started.** Criteria written before running:
  - **What it tests:** `co_fd_multi` (built with ERA5 850 hPa wind, the same wind as L-fd) is rebuilt three ways, keeping the same overpasses (the 850 hPa ≤ 8 m/s filter is unchanged):
    - **C1:** 100 m wind;
    - **C2:** 10 m wind;
    - **C3:** 850 hPa wind with each overpass's wind given to a random other overpass (shuffled-wind control).
  - Each version is run through the X1 test: geo + NO₂, L-fd, 15 km blocks, 99 spins.
  - **The X1 gain counts as CO information if:**
    - C1 and C2 each keep at least half of X1's gain (gain over base ≥ +0.005) with p ≤ 0.05;
    - **and** C3 loses it (p > 0.05).
  - **Otherwise** the gain is treated as a shared wind/method artifact.
- **Pre-run finding (before any test):** the 850 hPa rebuild reproduces `co_fd_multi` exactly (748 overpasses). But the 100 m and 10 m maps correlate **r = 0.996 / 0.994** with it. Wind direction is nearly the same at all three levels, and speed only rescales the map. **C1/C2 therefore cannot separate CO information from a wind artifact**; they are still run, as registered, but carry no weight. C3 (shuffled wind) is the discriminating control and runs first.
- **Construction-link check finished** (`src/ecotrack/explore_construction.py` → `outputs/exploratory/construction_check.json`, `.log`; about 33 min).

  | Variant | r with the 850 hPa map | Observed | Gain over base (0.9579) | Null mean ± SD | p |
  |---|---:|---:|---:|---:|---:|
  | C3 shuffled 850 hPa wind | −0.029 | 0.9555 | **−0.0024** | 0.9557 ± 0.0026 | 0.59 |
  | C1 100 m wind | +0.994 | 0.9690 | +0.0111 | 0.9576 ± 0.0038 | 0.01 |
  | C2 10 m wind | +0.993 | 0.9688 | +0.0109 | 0.9578 ± 0.0038 | 0.01 |

  - **The pre-set rule is met**, so X1's gain counts as CO information. The rule required C1/C2 gain ≥ +0.005 with p ≤ 0.05, and C3 p > 0.05.
  - **What carries the weight:**
    - C3 shows the gain needs the real day-by-day pairing of CO with wind, i.e. CO carried downwind of its sources. It does not come from the map processing or the wind values themselves.
    - C1/C2 add little, because their maps are near-copies of the 850 hPa map.
  - **What remains open:**
    - L-fd and `co_fd_multi` use the same method (flux divergence). An error that depends on the wind and affects both NO₂ and CO retrievals in the same way (e.g. cloud or viewing geometry tied to wind regimes) is not ruled out.
  - **Inventory check (EDGAR v8, 0.1°; uses no TROPOMI or wind; descriptive):** geography + NO₂ predict log EDGAR at OOF R² 0.82–0.83. Their leftover correlates with:

    | Leftover of | `co_fd_multi` | raw CO | 5 km major roads |
    |---|---:|---:|---:|
    | EDGAR CO | ρ +0.010 | +0.103 | **+0.261** |
    | EDGAR NOx | +0.015 | +0.078 | **+0.250** |
    | EDGAR CO₂ | −0.075 | +0.053 | **+0.165** |

    - So the inventory does **not** support the CO-map gain. It does favour roads, but EDGAR spreads its emissions using road maps, so that agreement is partly built in.
    - EDGAR is ~11 km and model-based, so this is weak evidence either way.
    - **ODIAC** (1 km, night-light based; 2,882 cells with data) agrees: `co_fd_multi` ρ **−0.117**, 5 km major roads **+0.283**.
    - Code: `python -m ecotrack.explore_construction --inventory` → `outputs/exploratory/inventory_check.json`.
  - **Verdict:** `co_fd_multi` goes into Phase 6 as a labelled post-hoc experiment. It is reported with both caveats: (1) same method as the label; (2) no support from EDGAR.
- **Plan amendment §9.1 written before any Phase 6 run** (`docs/phase5_analysis_plan.md`):
  1. `co_fd_multi` and `road_major_km_5km` enter Phase 6 only as labelled post-hoc secondary comparisons.
  2. Models are compared on spatial R²; temporal skill is judged only on LOSO. "Best configuration" stays D by the frozen rule (pooled ΔR² over N0: D +0.0667, C +0.0498).
  3. Tuning details fixed:
     - nested CV on every outer fold of all 4 splits;
     - inner GroupKFold(5) on `block_id`;
     - grid `min_samples_leaf` {1, 3, 5, 10, 20} × `max_features` {0.33, 0.5, 0.75, 1.0};
     - 200 inner / 500 outer trees;
     - inner objective: spatial R².
- **Phase 6 tuning code** (`src/ecotrack/tuning.py`; checkpoint per outer fold in `outputs/phase6/folds/`).
  - **Smoke run** (20 trees, 2 settings, `outputs/phase6/smoke/`): the code runs end to end. Its numbers are not results.
  - **Full run started** in the background, logging to `outputs/phase6/tuning.log`; about 2 hours expected.
- **Phase 6 nested-CV tuning finished** (`outputs/phase6/tuning.json`, `tuning.log`; input SHA `347dbb72…` checked).
  - **Runtime:** 490.7 min. One fold (LOSO 2022-23) took 466.8 min, almost certainly while the computer slept; every other fold took 2.0–2.4 min.
  - **Chosen setting:** **`min_samples_leaf` 1, `max_features` 1.0 in all 12 outer folds** (the most flexible corner of the grid). Inner spatial R² gain over the frozen setting (5, 0.5): +0.008 to +0.016.
  - **Outer scores, RF on D, L-fd (frozen → tuned):**

    | Split | Spatial R², all | Spatial R², corridor | Pooled R² | Temporal R² |
    |---|---|---|---|---|
    | 15 km blocks | 0.9080 → **0.9130** | 0.8765 → **0.8904** | 0.9046 → 0.9047 | 0.850 → 0.771 |
    | Corridor transfer | 0.9323 → **0.9395** | — | 0.9325 → 0.9333 | 0.933 → 0.898 |
    | PCMC hold-out | 0.4495 → **0.3216** | — | 0.6643 → 0.6270 | 0.820 → 0.848 |
    | LOSO | 0.9336 → 0.9292 | — | 0.8526 → 0.8125 | −0.461 → **−1.078** |

  - **Reading:** tuning helps slightly when predicting nearby, similar cells: +0.005 spatial on blocks, +0.014 on corridor cells, +0.007 on corridor transfer. It **hurts extrapolation**: −0.128 spatial on PCMC, and temporal R² on unseen seasons drops from −0.46 to −1.08. The inner CV rewards fitting the training region more closely, which does not carry over to a new hotspot or a new season.
  - **Recommendation:** keep the frozen setting as the main model; report the tuned one alongside it (plan §5: tuning is reported separately and decides nothing).
  - **Reproducibility finding (scaler tie-break):**
    - The frozen arm here gives slightly different numbers from Phase 5's D: corridor R² 0.9325 vs 0.9385; LOSO temporal −0.461 vs −0.686. Blocks: 0.9046 vs 0.9045.
    - **Cause, tested:** Phase 5 put a StandardScaler in front of the RF; `tuning.py` does not. Five D features (`ws850`, `wd850_sin`, `wd850_cos`, `blh_m`, `frac_ese`) are constant within every season, so they split rows identically. The tree's choice among them depends on rounding.
    - With the scaler, Phase 5 is reproduced exactly (LOSO −0.6863, corridor 0.9385). Without it, the tuning frozen arm is reproduced (−0.4605, 0.9325). Predictions differ by up to 529 t/km²/yr.
    - **Consequences:**
      - D's LOSO temporal R² carries about ±0.2 of arbitrary tie-break noise.
      - Spatial and block scores barely move.
      - Tuned vs frozen are compared like for like (both without the scaler).
      - Frozen Phase 5 numbers are unchanged.
  - The scaler test is reproducible: `python -m ecotrack.tuning --scaler-check` → `outputs/phase6/scaler_check.json` (same numbers). Docs updated: `findings.md` §4g, next steps, commands, output index; `README.md`.

### 2026-12-13: Phase 6 secondary comparisons (plan written before the run)
- **Plan:** plan §9.1 item 4 was added before running. Script: `src/ecotrack/secondary.py`.
- **Frame:** Phase 5's descriptive frame. L-fd; frozen Random Forest behind the scaler; no geography columns; all four splits.
- **Variants:**
  - C + fd and D + fd (`co_fd_multi`), and D + fd + roads5. These are post-hoc.
  - C-slim and D-slim: drop 4 of the 5 season-constant weather columns and keep `blh_m`. Also D-slim + fd.
  - D minus each activity group, on corridor transfer and PCMC.
- **Why:** Phase 5 already showed that C beats D on spatial R² on corridor transfer (0.970 vs 0.941) and PCMC (0.821 vs 0.443). D wins only on 15 km blocks (0.908 vs 0.895).
- **Rule fixed in advance:** a variant "differs" from its reference only if both hold:
  - |Δ spatial R²| is larger than the seed spread (C and D refitted with seeds 1–3) on both blocks15 and corridor transfer;
  - the change has the same sign on both.
  - PCMC is descriptive only. The block-bootstrap interval is shown but not used to decide.
- **Check:** C and D must reproduce Phase 5's results.json.
- **Results (6 min, `outputs/phase6/secondary/secondary.json`):**
  - C and D reproduce Phase 5 to 3e-16.
  - Seed spread ≤ 0.0005 on blocks15/corridor; 0.006/0.015 on PCMC.
- **D + fd vs D: differs (gain).** Blocks15 +0.0355 [bootstrap +0.015, +0.072]; corridor +0.0105; PCMC +0.299; LOSO temporal −0.686 → −0.412.
- **C + fd vs C: no (sign flips).** Blocks15 +0.035; corridor −0.017; PCMC −0.18.
- **D + fd + roads5 vs D: no.** Corridor −0.005.
- **Slim variants: hypothesis rejected.** Spatial change ≤ 0.002 on blocks/corridor. D-slim technically "differs" (−0.0011/−0.0017), but the loss is negligible. LOSO temporal gets worse (C −0.43, D −0.34).
- **Ablation (Δ vs D):**
  - D − roads: PCMC +0.188, corridor +0.0074;
  - D − night lights: +0.053 / +0.0074;
  - industrial land ≈ 0; land cover: PCMC −0.037.
  - So roads explain half of the 0.378 C − D gap at PCMC.
- **Best per split:**
  - blocks15: D + fd (0.944);
  - corridor transfer and PCMC: C (0.970, 0.821);
  - LOSO: still negative everywhere.
  - The frozen rule (D = "best") is kept and stated as such.
- **Docs:** findings §4h, item 20, limitations, next steps; README.

### 2026-12-13: Phase 6 interpretation package (plan written before the run)
- **Plan:** plan §9.1 item 5 was added before running. Script: `src/ecotrack/interpret.py`.
- **Main map model: C.** Reason: transfer (corridor 0.970, PCMC 0.821). D and D + fd are shown beside it. D stays the "best" under the frozen tuning rule.
- **(a) Permutation importance:** groups and single features; C, D and D + fd; 15 km blocks; test rows permuted; 5 repeats.
- **(b) Error maps** for C and D (corridor transfer, PCMC). Pre-set road check on the 63 PCMC test cells: the road explanation is supported only if |ρ(roads, D − C error)| ≥ 0.3 **and** |ρ(roads, D error)| > |ρ(roads, C error)|.
- **(c) 1 km CO₂ map** from C's out-of-fold block predictions. Totals (≤ 25 km and corridor; annual = ÷ F) are compared with the label and the Phase 1 headline. This is a consistency check only: the label comes from the same inversion.
- **Results (11 min, `outputs/phase6/interpret/interpret.json`):**
- **Importance (drop in spatial R²):**
  - NO₂: C 0.749, D 0.543, D + fd 0.365;
  - night lights in D: 0.051;
  - roads in D: 0.006;
  - co_fd_multi in D + fd: 0.085;
  - co_norm: ≤ 0.013;
  - each season-constant weather column: ≤ 0.002.
- **Road check passes (pre-set rule).** PCMC: ρ(roads, D − C error) = +0.90, and ρ(roads, D error) +0.64 vs C −0.12. Corridor: +0.46.
  - Mean error at PCMC: C +67, D +211 t/km²/yr. D over-predicts dense-road cells.
- **1 km map (C, out-of-fold), annual:**
  - ≤ 25 km: 2.63 Mt (label 2.61, +0.8%);
  - corridor: 0.560 (label 0.543, +3.1%);
  - seasonal corridor totals within −0.4% to +6.8%.
  - Central-Pune peak under-predicted by up to ~0.8 kt/km²/yr: the fold-3 extrapolation limit, flagged before the run.
  - Label vs Phase 1 headline: 2.61 vs 2.79 within 25 km, from 1 km smoothing across the 25 km edge.
- **Figure fix before writing up:** the first raster used np.round on x.5 km centres. Banker's rounding merged neighbouring cells, so the maps showed gaps and doubled cells. Changed to floor and redrew the figures from the saved predictions; the numbers are identical (asserted).
- **Docs:** findings §4i, item 20, limitations, next steps, reproduce commands, output index; README.
- **Predicted-vs-observed scatter added** (`python -m ecotrack.interpret --scatter`, no refit). It is a proposal Phase 6 deliverable.
  - Spatial R² values match secondary.json exactly.
  - On 15 km blocks, all three sets level off at ~3,500–3,800 t/km²/yr for labels 3,500–4,700 (fold 3, the central-Pune peak), which confirms the extrapolation limit.
- **Phase 6 report written:** `docs/phase6_report.md` (tuning, secondary comparisons, ablation, interpretation, assessment). Checked against Phase 5's ablation: activity groups 0.0006–0.007 pooled R². **Phase 6 complete.**
- **Next:** Phase 7 (map uncertainty, sub-zone hotspot maps, negative control); viva guide chapter; report PDFs.

### 2026-12-13: Phase 7 started (plan written and committed before any computation)
- **Plan:** `docs/phase7_plan.md`, committed as `aa0878f`. A §7 amendment was then added before running: pair separation from OpenStreetMap positions; the rule for when the prediction holds, fails or is not testable; 290 = the top 10% rounded up; ddof = 1.
- **Plan contents:**
  1. Ridge / RF / XGBoost on C and D (spatial R², 3 spatial splits);
  2. zone uncertainty budget: RSS of the Phase 1 MC common scale (0.230), label sampling, ML reconstruction, model choice and seed, with a lognormal 95% range;
  3. hotspot overlap, with the rule Jaccard ≥ 0.6;
  4. waypoint negative control (traffic Nigdi and Dehu Road vs industrial Dapodi, Kasarwadi and Akurdi). Distance-detrended 3 × 3-cell residuals; only pairs ≥ 5 km apart count, because the label resolution is ~5 km.
- **Before running:** Nigdi–Akurdi is ~1.8 km apart, so that pair is expected to be unresolvable.
- **Deferred:** SAFAR/MPCB (no station data in the repository).
- **Decided:** the U-Net stretch model is not pursued (5 seasons, ~5 km labels).
- **Code:** `src/ecotrack/phase7.py`.
- **Results (`outputs/phase7/phase7.json`):**
  - **Validation:** C ≥ D on transfer for Ridge, RF and XGBoost (holds; PCMC gap 0.38–0.56). "Ridge lower on blocks" was wrong: Ridge on C is 0.909, equal to XGBoost and above RF (0.895).
  - **Budget:** U1 (0.230) dominates every zone (holds).
    - ≤ 25 km: C 2.632 Mt [1.710–4.051] vs label 2.610.
    - Corridor: 0.560 [0.365–0.860].
    - "ML terms matter only in C2" was wrong: the largest ML term is in C3 (U3 0.178); in C2 it is 0.080.
    - U2 correlated vs independent bounds: ~0.08 vs ~0.008. U5 ≤ 0.001.
  - **Hotspots (rule Jaccard ≥ 0.6):** C 0.534 (fails), D 0.611, D + fd 0.657. C moves hotspot cells west and into PCMC (48 vs 36 in C2).
  - **Negative control: fails.**
    - Resolvable pairs: 4 of 6. Traffic is lower in 1/4 (label) and 0/4 (C).
    - Group means: label traffic 1,548 vs industrial 1,348.
    - Unresolvable: Nigdi–Akurdi 1.8 km, Dehu Road–Akurdi 4.7 km.
    - Post-hoc reasons: NOx-based label; the residual marks the PCMC ridge.
    - L-co ÷ L-fd is highest at Nigdi 0.96 and Shivajinagar 0.94 (descriptive only).
- **Figure fixes, display only (numbers unchanged):**
  - per-cell uncertainty colour scale capped at 100%: 364 rural cells exceed it (label ≤ 593);
  - budget legend moved; validation legend moved.
- **Docs:** `docs/phase7_report.md`; findings §4j, item 21, limitations, next steps, reproduce, output index; decisions D24 (map model C, U-Net not pursued, SAFAR/MPCB deferred); README.

### 2026-12-13: ML completeness review; two plan items closed late; ML guide chapter
- **Review:** checked every Phase 5–7 requirement in the proposal and the frozen plan against the outputs.
- **Two plan items had never been reported:**
  - plan §4.2: "Ridge is shown for fold 3";
  - plan §4.2 / §9: block-bootstrap intervals on the descriptive scores.
- **Both closed with no new training** (`src/ecotrack/ml_closeout.py` → `outputs/phase7/ml_closeout.json`).
- **Fold 3, the 139 rows above the training maximum** (4,615; mean label 4,943). Prediction ÷ label: Ridge 0.81, RF 0.79, XGBoost 0.82 (C; D 0.82 / 0.79 / 0.81).
  - **Correction:** Ridge, which can extrapolate, stays as low as RF. So the peak flattening is not only a tree limit, as Phase 6 §4.3/4.4 and findings §4i said; the features rise less steeply than the label.
  - Wording corrected in phase6_report.md, findings §4i, and the limitations row.
- **Intervals (1,000 block resamples):**
  - 15 km blocks: N0 0.890 [0.795, 0.935], A 0.899 [0.834, 0.927], B 0.891 [0.829, 0.922], C 0.895 [0.836, 0.930], D 0.908 [0.852, 0.937].
  - Corridor transfer: C 0.970 [0.918, 0.988], D 0.941 [0.854, 0.973].
  - The intervals of A–D overlap, consistent with point estimates only.
- **Still open, outside the ML:** SAFAR/MPCB (no station data); the guide's sign-off.
- **New guide chapter:** `docs/guide/15_machine_learning.md`, the full ML record (data, models, splits, metrics, rule calibration, Phases 5–7 results, the completeness checklist, viva Q&A). Added to the guide index.
