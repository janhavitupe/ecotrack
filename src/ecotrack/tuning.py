"""Phase 6, step 1: nested-CV hyperparameter tuning of Random Forest on D (L-fd), exactly as fixed in
plan §5 and amendment §9.1 (2026-12-13), written before this was run.

For every outer fold of every split (15 km blocks x5, corridor transfer, PCMC hold-out, LOSO x5):
  1. inner CV on the outer TRAINING rows only: GroupKFold(5) on block_id;
  2. grid min_samples_leaf {1,3,5,10,20} x max_features {0.33,0.5,0.75,1.0}, 200 trees, seed 42;
     inner objective = spatial R2 (cell means) of the pooled inner out-of-fold predictions;
  3. refit the winning setting with 500 trees on the outer training rows; predict the outer test rows.
The frozen setting (500 trees, leaf 5, max_features 0.5) is scored on the same folds for comparison.
Tuning never decides between experiments (plan §5).

Each finished outer fold is saved to outputs/phase6/folds/ and skipped on a rerun.
    python -m ecotrack.tuning            # full run
    python -m ecotrack.tuning --smoke    # 20 trees, 2 settings, quick code check (separate folder)
    python -m ecotrack.tuning --scaler-check   # frozen RF on D with vs without StandardScaler (tie-break check)
Output: outputs/phase6/tuning.json
"""
import argparse
import itertools
import json
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupKFold

from ecotrack import experiments as E
from ecotrack.config import OUTPUTS

LABEL, SET = "label_fd", "D"
SCHEMES = ["blocks15", "corridor", "pcmc", "loso"]
GRID = {"min_samples_leaf": [1, 3, 5, 10, 20], "max_features": [0.33, 0.5, 0.75, 1.0]}
FROZEN = {"min_samples_leaf": 5, "max_features": 0.5}
N_INNER_TREES, N_OUTER_TREES, INNER_FOLDS = 200, 500, 5


def rf(params, n_trees):
    return RandomForestRegressor(n_estimators=n_trees, random_state=E.SEED, n_jobs=-1, **params)


def spatial_r2(cells, y, p):
    return E.scores(cells, y, p)["spatial_r2"]


def tune_fold(X, y, cells, groups, grid, n_trees):
    """Inner GroupKFold on the outer training rows; returns the best setting and every setting's score."""
    folds = list(GroupKFold(n_splits=min(INNER_FOLDS, len(np.unique(groups)))).split(X, y, groups))
    results = []
    for params in grid:
        p = np.full(len(y), np.nan)
        for tr, te in folds:
            p[te] = rf(params, n_trees).fit(X[tr], y[tr]).predict(X[te])
        results.append({**params, "inner_spatial_r2": spatial_r2(cells, y, p)})
    best = max(results, key=lambda r: r["inner_spatial_r2"])
    return {k: best[k] for k in GRID}, results


def main(smoke=False):
    out = OUTPUTS / "phase6" / ("smoke" if smoke else "")
    fold_dir = out / "folds"
    fold_dir.mkdir(parents=True, exist_ok=True)
    tab = pd.read_csv(E.TABLE)
    feats = E.feature_set(SET, LABEL)
    X, y = tab[feats].to_numpy(float), tab[LABEL].to_numpy(float)
    cells, groups = tab.cell_id.to_numpy(), tab.block_id.to_numpy()
    grid = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]
    if smoke:
        grid = [FROZEN, {"min_samples_leaf": 1, "max_features": 1.0}]
    n_inner, n_outer = (20, 20) if smoke else (N_INNER_TREES, N_OUTER_TREES)

    res = {"label": LABEL, "set": SET, "features": feats, "grid": GRID, "frozen": FROZEN, "smoke": smoke,
           "trees": {"inner": n_inner, "outer": n_outer}, "input_sha256": E.check_inputs(smoke) if not smoke else None,
           "schemes": {}}
    t_all = time.time()
    for scheme in SCHEMES:
        p_tuned, p_frozen = np.full(len(y), np.nan), np.full(len(y), np.nan)
        chosen = {}
        for name, tr, te in E.splits(tab, scheme):
            f = fold_dir / f"{scheme}_{name}.npz"
            if f.exists():
                d = np.load(f, allow_pickle=True)
                best, grid_scores = d["best"].item(), list(d["grid_scores"])
                print(f"skip (done): {scheme} {name}", flush=True)
            else:
                t0 = time.time()
                best, grid_scores = tune_fold(X[tr], y[tr], cells[tr], groups[tr], grid, n_inner)
                pt = rf(best, n_outer).fit(X[tr], y[tr]).predict(X[te])
                pf = rf(FROZEN, n_outer).fit(X[tr], y[tr]).predict(X[te])
                np.savez(f, te=np.flatnonzero(te), tuned=pt, frozen=pf, best=np.array(best, dtype=object),
                         grid_scores=np.array(grid_scores, dtype=object))
                print(f"{scheme} {name}: best {best}  ({(time.time() - t0) / 60:.1f} min)", flush=True)
            d = np.load(f, allow_pickle=True)
            p_tuned[d["te"]], p_frozen[d["te"]] = d["tuned"], d["frozen"]
            chosen[name] = {"best": best, "grid": [dict(g) for g in grid_scores]}
        entry = {"chosen": chosen}
        for tag, p in (("tuned", p_tuned), ("frozen", p_frozen)):
            entry[tag] = {rows: E.scores(cells[m], y[m], p[m])
                          for rows, m in (("all", np.ones(len(y), bool)), ("corridor", tab.in_corridor.to_numpy(bool)))}
        res["schemes"][scheme] = entry
        a, b = entry["frozen"]["all"], entry["tuned"]["all"]
        print(f"== {scheme}: frozen R2 {a['r2']:.4f} spatial {a['spatial_r2']:.4f} temporal {a['temporal_r2']:+.4f} | "
              f"tuned R2 {b['r2']:.4f} spatial {b['spatial_r2']:.4f} temporal {b['temporal_r2']:+.4f}", flush=True)
    res["runtime_min"] = (time.time() - t_all) / 60
    (out / "tuning.json").write_text(json.dumps(res, indent=2, default=float))
    print("wrote", out / "tuning.json")


def scaler_check():
    """Phase 5 fitted RF behind a StandardScaler; this module does not. Five D features are constant within
    each season, so they split rows identically and the tree's choice among them depends on rounding.
    Scores the frozen RF both ways on LOSO and corridor transfer -> outputs/phase6/scaler_check.json."""
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    tab = pd.read_csv(E.TABLE)
    feats = E.feature_set(SET, LABEL)
    X, y = tab[feats].to_numpy(float), tab[LABEL].to_numpy(float)
    res = {"season_constant_features": [c for c in feats if tab.groupby("season")[c].nunique().max() == 1]}
    for scheme in ("loso", "corridor"):
        preds = {}
        for name in ("scaler", "raw"):
            p = np.full(len(y), np.nan)
            for _, tr, te in E.splits(tab, scheme):
                m = E.make_model("rf", False)
                m = make_pipeline(StandardScaler(), m) if name == "scaler" else m
                p[te] = m.fit(X[tr], y[tr]).predict(X[te])
            preds[name] = p
            res[f"{scheme}|{name}"] = E.scores(tab.cell_id.to_numpy(), y, p)
            print(scheme, name, {k: round(v, 4) for k, v in res[f"{scheme}|{name}"].items() if k != "n_rows"}, flush=True)
        res[f"{scheme}|max_abs_pred_diff"] = float(np.nanmax(np.abs(preds["scaler"] - preds["raw"])))
    (OUTPUTS / "phase6" / "scaler_check.json").write_text(json.dumps(res, indent=2))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--smoke", action="store_true")
    a.add_argument("--scaler-check", action="store_true")
    args = a.parse_args()
    scaler_check() if args.scaler_check else main(args.smoke)
