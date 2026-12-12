"""Construction-link check for exploratory test X1 (research log 2026-12-13).

X1 found that the multi-year CO flux-divergence map (`co_fd_multi`) adds +0.011 spatial R2 to
geography + NO2 on L-fd. That map uses ERA5 850 hPa wind, the same wind L-fd is built with, so
part of the gain could be a shared wind/method artifact. The CO map is rebuilt three ways, with the
same overpasses (the 850 hPa <= windy_max filter is unchanged; only the wind vectors change):
  C1  100 m wind
  C2  10 m wind
  C3  850 hPa wind given to a random other overpass (shuffled-wind control; seed 42)
Each is run through the X1 test (geo + NO2, L-fd, 15 km blocks, RF, 99 spins).
Pass (set before running): C1 and C2 each gain >= +0.005 over base with p <= 0.05, and C3 p > 0.05.

    $env:ECOTRACK_GRID="region"; python -m ecotrack.explore_construction
Also: inventory check (EDGAR/ODIAC; no TROPOMI or wind): does each candidate track what geography + NO2
miss in the inventory? Descriptive.  python -m ecotrack.explore_construction --inventory
Output: outputs/exploratory/construction_check.json (checkpointed per variant), inventory_check.json
"""
import json
import os
import time

import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter
from scipy.stats import spearmanr

os.environ.setdefault("ECOTRACK_GRID", "region")

from ecotrack import experiments as E  # noqa: E402
from ecotrack.config import load_config  # noqa: E402
from ecotrack.explore_features import EXTRA_CSV, K, OUT  # noqa: E402
from ecotrack.grid import load_cells  # noqa: E402
from ecotrack.inversion.divergence import emission_map  # noqa: E402
from ecotrack.inversion.run_city import match_wind  # noqa: E402
from ecotrack.inversion.run_co_ratio import SCALE_HEIGHT_KM, prepare_co  # noqa: E402
from ecotrack.labels import sample_cells  # noqa: E402

# C3 first: C1/C2 maps turned out rho 0.996/0.994 with the 850 hPa map (same wind direction at all
# levels; speed only rescales the map), so they cannot separate CO information from a wind artifact.
VARIANTS = {"C3 shuffled 850 hPa wind": dict(level="850", shuffle=True),
            "C1 wind 100 m": dict(level="100"), "C2 wind 10 m": dict(level="10")}
BASE_SPATIAL_R2 = 0.9579  # geo + NO2, L-fd, 15 km blocks (feature_check.json)


def co_fd_map(cfg, level, shuffle=False, seed=42):
    """Multi-year CO flux divergence exactly as labels.co_inputs/co_map, with a chosen wind."""
    inv = cfg["inversion"]
    co, times, lat, lon, z = prepare_co(cfg)
    met, ref = match_wind(times, cfg)
    use = met[f"u{ref}"].notna().to_numpy() & (met[f"ws{ref}"].to_numpy() <= inv["windy_max_ms"])
    use &= met[f"u{level}"].notna().to_numpy()
    x = co[use] / np.exp(-z / (SCALE_HEIGHT_KM * 1000))[None]
    x = x - np.nanmedian(x.reshape(len(x), -1), axis=1)[:, None, None]
    x = x - np.nanmean(x, axis=0)[None]
    u, v = met[f"u{level}"].to_numpy()[use], met[f"v{level}"].to_numpy()[use]
    if shuffle:
        perm = np.random.default_rng(seed).permutation(len(u))
        u, v = u[perm], v[perm]
    e, *_ = emission_map(x, u, v, lat, lon, tau_s=1e15, v_bg=0.0, nox_no2_ratio=1.0)
    return uniform_filter(np.nan_to_num(e), size=K), lat, lon, int(use.sum())


def inventory_check():
    """Spearman of candidate cell means with the OOF leftover of geography + NO2 predicting log inventory."""
    from sklearn.ensemble import RandomForestRegressor
    from ecotrack.config import ROOT
    refs = ["ref_edgar_co_t_km2_yr", "ref_edgar_nox_t_km2_yr", "ref_edgar_co2_t_km2_yr", "ref_odiac_co2_t_km2_month"]
    ft = pd.read_csv(ROOT / "data" / "processed" / "feature_table_v2_region.csv", usecols=["cell_id"] + refs)
    t = pd.read_csv(E.TABLE).merge(pd.read_csv(EXTRA_CSV), on=["cell_id", "season"])
    cm = t.groupby("cell_id").mean(numeric_only=True).join(ft.groupby("cell_id").mean())
    cands = ["co_fd_multi", "co_norm", "dco", "road_major_km_5km", "road_total_km_5km", "viirs_rad"]
    out = {}
    for ref in refs:
        d = cm.dropna(subset=[ref])
        y = np.log1p(d[ref].clip(lower=0)).to_numpy()
        X = d[E.GEO + ["no2"]].to_numpy()
        g = d.fold_block.round().astype(int).to_numpy()
        p = np.zeros(len(d))
        for f in range(5):
            m = RandomForestRegressor(300, min_samples_leaf=5, n_jobs=-1, random_state=0).fit(X[g != f], y[g != f])
            p[g == f] = m.predict(X[g == f])
        res = y - p
        out[ref] = {"n_cells": len(d), "geo_no2_oof_r2": float(1 - np.sum(res ** 2) / np.sum((y - y.mean()) ** 2)),
                    "rho_leftover": {c: float(spearmanr(res, d[c])[0]) for c in cands}}
        print(ref, json.dumps(out[ref]), flush=True)
    (OUT / "inventory_check.json").write_text(json.dumps(out, indent=2))


def main():
    cfg = load_config()
    cells = load_cells()
    tab = pd.read_csv(E.TABLE).merge(pd.read_csv(EXTRA_CSV), on=["cell_id", "season"], how="left")
    path = OUT / "construction_check.json"
    done = json.loads(path.read_text()) if path.exists() else {}
    ref = tab.drop_duplicates("cell_id").set_index("cell_id").co_fd_multi
    for name, v in VARIANTS.items():
        if name in done:
            print("skip (done):", name, flush=True)
            continue
        t0 = time.time()
        m, lat, lon, n = co_fd_map(cfg, **v)
        col = "co_fd_variant"
        alt = pd.Series(sample_cells(m, lat, lon, cells), index=cells.cell_id)
        tab[col] = tab.cell_id.map(alt)
        h = dict(label="label_fd", scheme="blocks15", base=E.GEO + ["no2"], group=[col], score="spatial_r2",
                 rows="all", perm="spin")
        r, _ = E.perm_test(tab, h, E.R_PRIMARY)
        r.update({"n_overpasses": n, "rho_vs_co_fd_multi_850": float(spearmanr(alt.loc[ref.index], ref)[0]),
                  "gain_over_base": r["observed"] - BASE_SPATIAL_R2, "minutes": (time.time() - t0) / 60})
        done[name] = r
        path.write_text(json.dumps(done, indent=2))
        print(f"{name}: rho vs 850 map {r['rho_vs_co_fd_multi_850']:+.3f}  observed {r['observed']:.4f}  "
              f"gain {r['gain_over_base']:+.4f}  null {r['null_mean']:.4f} +- {r['null_sd']:.4f}  "
              f"effect {r['effect']:+.4f}  p = {r['p_value']:.2f}  ({r['minutes']:.1f} min)", flush=True)


if __name__ == "__main__":
    import sys
    inventory_check() if "--inventory" in sys.argv else main()
