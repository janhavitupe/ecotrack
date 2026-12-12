"""Exploratory permutation tests for the candidates that passed the pre-set screen in
explore_features.py (research log 2026-12-12). Post-freeze and exploratory: these do NOT replace
the frozen H1/H2a/H2b verdicts. Same machinery as Phase 5 (experiments.perm_test): Random Forest,
15 km blocks, 99 spin (rotation) nulls for space, all 119 season orders for time.

  X1  co_fd_multi        on geo + NO2         L-fd  15 km  spatial R2   (H2a analogue)
  X2  co_fd_season       on geo + NO2         L-fd  15 km  spatial R2   (H2a analogue)
  X3  co_fd_season       on geo + NO2         L-fd  LOSO   temporal R2  (H2b analogue)
  X4  road_major_km_5km  on geo + C           L-fd  15 km  spatial R2   (H1 analogue)
  X5  road_total_km_5km  on geo + NO2         L-co  15 km  corridor spatial R2 (independent label)

Each finished test is saved at once to outputs/exploratory/tests.json; a rerun skips finished tests.
    python -m ecotrack.explore_tests
"""
import json
import time

import pandas as pd

from ecotrack import experiments as E
from ecotrack.explore_features import EXTRA_CSV, OUT

TESTS = {
    "X1 multi-year CO flux divergence, space (L-fd)": dict(
        label="label_fd", scheme="blocks15", base=E.GEO + ["no2"], group=["co_fd_multi"], score="spatial_r2",
        rows="all", perm="spin"),
    "X2 seasonal CO flux divergence, space (L-fd)": dict(
        label="label_fd", scheme="blocks15", base=E.GEO + ["no2"], group=["co_fd_season"], score="spatial_r2",
        rows="all", perm="spin"),
    "X3 seasonal CO flux divergence, time (L-fd LOSO)": dict(
        label="label_fd", scheme="loso", base=E.GEO + ["no2"], group=["co_fd_season"], score="temporal_r2",
        rows="all", perm="seasons"),
    "X4 major roads smoothed to 5 km, space (L-fd)": dict(
        label="label_fd", scheme="blocks15", base=E.GEO + E.SETS["C"], group=["road_major_km_5km"],
        score="spatial_r2", rows="all", perm="spin"),
    "X5 all roads smoothed to 5 km, space (L-co corridor)": dict(
        label="label_co", scheme="blocks15", base=E.GEO + ["no2"], group=["road_total_km_5km"],
        score="spatial_r2", rows="corridor", perm="spin"),
}


def main():
    tab = pd.read_csv(E.TABLE).merge(pd.read_csv(EXTRA_CSV), on=["cell_id", "season"], how="left")
    path = OUT / "tests.json"
    done = json.loads(path.read_text()) if path.exists() else {}
    for name, h in TESTS.items():
        if name in done:
            print("skip (done):", name, flush=True)
            continue
        t0 = time.time()
        r, _ = E.perm_test(tab, h, E.R_PRIMARY)
        r["minutes"] = (time.time() - t0) / 60
        done[name] = r
        path.write_text(json.dumps(done, indent=2))
        print(f"{name}: observed {r['observed']:.4f}  null {r['null_mean']:.4f} +- {r['null_sd']:.4f}  "
              f"effect {r['effect']:+.4f}  p = {r['p_value']:.2f}  ({r['minutes']:.1f} min)", flush=True)


if __name__ == "__main__":
    main()
