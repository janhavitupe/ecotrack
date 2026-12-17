"""
Read-only summary of the saved results, for showing the project to an examiner.

Prints the headline number of every stage from the files in outputs/ and data/processed/.
Nothing is computed or written; it runs in a few seconds and needs no internet.

Usage:
    python -m ecotrack.show_results
"""

import json

import pandas as pd

from ecotrack.config import OUTPUTS, ROOT


def load(rel):
    return json.loads((OUTPUTS / rel).read_text())


def main():
    line = "=" * 72
    print(line, "\n EcoTrack: saved results, stage by stage\n", line, sep="")

    print("\n[Feasibility G2] TROPOMI coverage")
    g2 = pd.read_csv(OUTPUTS / "feasibility" / "g2_tropomi_overpasses.csv")
    print(f"  {len(g2):,} TROPOMI images scanned; {int((g2.valid_fraction >= 0.5).sum()):,} usable overpasses "
          f"(>= 50% of the corridor valid)")

    print("\n[Phase 1] Physics inversion")
    c = load("phase1/city_fit.json")["results"][0]
    lo, _, hi = c["bootstrap"]["e_nox_kg_s_ci95"]
    print(f"  EMG + Differential Evolution: E(NOx) = {c['emission']['e_nox_kg_s']:.3f} kg/s [{lo:.3f}-{hi:.3f}], "
          f"lifetime {c['emission']['tau_h']:.2f} h, fit R2 {c['fit']['r2']:.3f}")
    d = load("phase1/divergence_totals.json")["totals_kg_s"]
    print(f"  Flux divergence: 25 km total {d['r25km']:.3f} kg/s; corridor share {100 * d['corridor'] / d['r25km']:.1f}% "
          f"(C1 {100 * d['C1_shivajinagar_kasarwadi'] / d['r25km']:.1f}%, C2 {100 * d['C2_pcmc'] / d['r25km']:.1f}%, "
          f"C3 {100 * d['C3_dehu_talegaon'] / d['r25km']:.1f}%)")
    r = load("phase1/co_ratio.json")["co2_nox_co_constrained"]
    print(f"  CO2:NOx constrained by TROPOMI CO: {r['central']:.1f} [{r['range_95'][0]:.1f}-{r['range_95'][1]:.1f}]")
    mc = load("phase1/mc_budget.json")
    a = mc["results"]["symmetric"]["co2_annual_mt_yr"]
    b = mc["results"]["bias-corrected"]["co2_annual_mt_yr"]
    print(f"  Monte Carlo ({mc['n_draws']:,} draws): annual fossil CO2 {a[2]:.2f} Mt/yr, 95% [{a[0]:.2f}-{a[4]:.2f}] "
          f"(bias-corrected {b[2]:.2f} [{b[0]:.2f}-{b[4]:.2f}])")
    print(f"  Inventories: EDGAR {mc['edgar_co2_mt_yr']:.2f} (inside the range), ODIAC {mc['odiac_co2_mt_yr']:.1f} (outside)")

    print("\n[Phases 2-4] Dataset")
    t = pd.read_csv(ROOT / "data" / "processed" / "model_table_v1_region.csv")
    feats = ["no2", "co_norm", "hcho", "ws850", "wd850_sin", "wd850_cos", "blh_m", "frac_ese", "t2m_k", "ssrd_j_m2",
             "viirs_rad", "ndvi", "ndbi", "road_major_km", "road_mid_km", "road_minor_km", "road_total_km",
             "industrial_frac"]
    print(f"  Model table: {len(t):,} rows = {t.cell_id.nunique():,} cells x {t.season.nunique()} seasons; "
          f"{int(t.in_corridor.sum() / t.season.nunique())} corridor cells")
    print(f"  Missing values in the feature columns: {int(t[feats].isna().sum().sum())}")
    print(f"  15 km blocks: {t.block_id.nunique()}; fold sizes (cells): "
          f"{sorted(t.drop_duplicates('cell_id').fold_block.value_counts().tolist())}")
    print(f"  Corridor split (cells): {t.drop_duplicates('cell_id').split_corridor.value_counts().to_dict()}")
    print(f"  PCMC split (cells):     {t.drop_duplicates('cell_id').split_pcmc.value_counts().to_dict()}")

    print("\n[Phase 5] Pre-registered hypothesis tests (Random Forest, spin / season permutations)")
    for k, v in load("phase5/results.json")["primary"].items():
        print(f"  {k[:58]:58s} effect {v['effect']:+.4f}  p = {v['p_value']:.2f}")

    print("\n[Phase 7] Spatial R2 with block-bootstrap 95% intervals")
    for key, v in load("phase7/ml_closeout.json")["intervals"].items():
        if isinstance(v, dict) and "spatial_r2" in v:
            print(f"  {key:28s} {v['spatial_r2']:.3f} [{v['ci95'][0]:.3f}, {v['ci95'][1]:.3f}]  ({v['n_blocks']} blocks)")
    print("\nAll values read from saved files; see docs/findings.md for the full tables.")


if __name__ == "__main__":
    main()
