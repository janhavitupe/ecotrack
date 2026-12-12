"""
The actual numbers behind the calibration figures, for a handful of example cells.

For each example cell (one season, 2022-23): its real features and real label, the two fake labels
(random noise and smooth random map, seed 1, as in the calibration), and night lights scrambled
(row shuffle, seed 1) and rotated (spin map 4: the cell it was taken from is shown), exactly as in
calibration_data.png. Plus the real-vs-fake scores of the example test (calibration_example.json).

Output: outputs/phase5/calibration_example_values.csv, calibration_example_scores.csv

Usage:
    python -m ecotrack.calibration_values
"""

import json

import numpy as np
import pandas as pd

from ecotrack.config import OUTPUTS
from ecotrack.experiments import TABLE, noise_labels, spin_maps

P5 = OUTPUTS / "phase5"
SEASON = "2022-23"


def run():
    tab = pd.read_csv(TABLE)
    iid = noise_labels(tab.copy(), 1)
    smooth = noise_labels(tab.copy(), 1, 6)
    cm = tab.groupby("cell_id")
    ntl = cm.viirs_rad.mean()
    scrambled = pd.Series(np.random.default_rng(1).permutation(np.log10(ntl.clip(lower=0.05)).to_numpy()), index=ntl.index)
    mp = spin_maps(tab, 19)[4]

    s = tab[tab.season == SEASON].set_index("cell_id")
    picks = {
        "highest CO2 (central Pune)": s.label_fd.idxmax(),
        "PCMC industrial (corridor C2)": s[s.cluster == "C2_pcmc"].industrial_frac.idxmax(),
        "Talegaon end (corridor C3)": s[s.cluster == "C3_dehu_talegaon"].dist_to_source_km.idxmax(),
        "rural, 25 km south": (s.dist_to_source_km.sub(25).abs() + (s.y_utm > s.y_utm.median()) * 100).idxmin(),
        "darkest cell (fewest lights)": s.viirs_rad.idxmin(),
        "lowest CO2": s.label_fd.idxmin(),
    }
    rows = []
    for what, c in picks.items():
        r = s.loc[c]
        rows.append({
            "example": what, "cell_id": c, "dist_to_pune_km": round(r.dist_to_source_km, 1),
            "REAL no2_umol_m2": round(r.no2 * 1e6, 1), "REAL night_lights": round(r.viirs_rad, 2),
            "REAL industrial_pct": round(100 * r.industrial_frac, 1), "REAL roads_km": round(r.road_total_km, 1),
            "REAL label_fd_tCO2_km2_yr": round(r.label_fd),
            "FAKE label: noise": round(float(iid.loc[(iid.cell_id == c) & (iid.season == SEASON), "label_fd"].iloc[0]), 2),
            "FAKE label: smooth": round(float(smooth.loc[(smooth.cell_id == c) & (smooth.season == SEASON), "label_fd"].iloc[0]), 2),
            "night_lights log10 REAL": round(float(np.log10(max(ntl[c], 0.05))), 2),
            "night_lights log10 SCRAMBLED": round(float(scrambled[c]), 2),
            "night_lights log10 ROTATED": round(float(np.log10(max(ntl[mp[c]], 0.05))), 2),
            "rotated value taken from cell": mp[c],
            "that cell's dist_to_pune_km": round(float(cm.dist_to_source_km.first()[mp[c]]), 1),
        })
    vals = pd.DataFrame(rows)
    vals.to_csv(P5 / "calibration_example_values.csv", index=False)

    ex = json.loads((P5 / "calibration_example.json").read_text())
    sc = pd.DataFrame({"fake_number": range(1, 20),
                       "scrambled_fake_score": ex["scrambled"]["null_scores"],
                       "rotated_fake_score": ex["rotated"]["null_scores"]})
    sc.loc[len(sc)] = ["REAL NO2", ex["scrambled"]["observed"], ex["rotated"]["observed"]]
    sc.to_csv(P5 / "calibration_example_scores.csv", index=False)

    pd.set_option("display.width", 250)
    print(vals.T.to_string(header=False))
    print()
    print(sc.round(3).to_string(index=False))
    for k in ("scrambled", "rotated"):
        r = ex[k]
        print(f"{k}: real {r['observed']:.3f}; fakes {min(r['null_scores']):.3f}-{max(r['null_scores']):.3f}; "
              f"real beats {sum(v < r['observed'] for v in r['null_scores'])} of 19; p = {r['p_value']:.2f}")


if __name__ == "__main__":
    run()
