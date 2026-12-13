"""Close two reporting items the frozen Phase 5 plan promised but the Phase 5/6 reports did not show.
No new models are trained: everything uses saved out-of-fold predictions.

 (1) plan §4.2: "results are also reported per fold, fold 3 is flagged ... Ridge (which extrapolates) is shown
     for fold 3". Fold-3 scores for Ridge / RF / XGBoost on C and D, and how each model handles the 139 fold-3
     rows whose label exceeds every training label (mean prediction / mean label on those rows).
 (2) plan §4.2 + §9: block-bootstrap 95% intervals for the descriptive spatial R2 (L-fd): every set on 15 km
     blocks (Phase 5 out-of-fold predictions) and C, D on corridor transfer (Phase 6 predictions);
     1,000 resamples of the 15 km blocks in the test set, seed 42. Descriptive only (plan §7: overconfident
     for comparing experiments).

    $env:ECOTRACK_GRID="region"; python -m ecotrack.ml_closeout
Output: outputs/phase7/ml_closeout.json
"""
import json

import numpy as np
import pandas as pd

from ecotrack import experiments as E
from ecotrack.config import OUTPUTS
from ecotrack.interpret import pred_file

LABEL = "label_fd"
N_BOOT = 1000


def fold3(tab):
    y = tab[LABEL].to_numpy(float)
    f3 = (tab.fold_block == 3).to_numpy()
    above = f3 & (y > y[~f3].max())
    res = {"n_rows_fold3": int(f3.sum()), "n_rows_above_training_max": int(above.sum()),
           "training_max": float(y[~f3].max()), "label_mean_above": float(y[above].mean())}
    for s in ("C", "D"):
        preds = {"ridge": np.load(OUTPUTS / "phase7" / "preds" / f"{s}__blocks15__ridge.npy"),
                 "rf": np.load(pred_file(s, "blocks15")),
                 "xgb": np.load(OUTPUTS / "phase7" / "preds" / f"{s}__blocks15__xgb.npy")}
        for k, p in preds.items():
            sc = E.scores(tab.cell_id.to_numpy()[f3], y[f3], p[f3])
            res[f"{s}|{k}"] = {"fold3_r2": sc["r2"], "fold3_spatial_r2": sc["spatial_r2"],
                               "pred_mean_above": float(p[above].mean()),
                               "pred_over_label_above": float(p[above].mean() / y[above].mean()),
                               "pred_max_fold3": float(p[f3].max())}
    return res


def boot_ci(tab, p, rows, seed=E.SEED):
    d = pd.DataFrame({"cell": tab.cell_id, "block": tab.block_id, "y": tab[LABEL], "p": p})[rows].dropna()
    cm = d.groupby("cell").agg(block=("block", "first"), y=("y", "mean"), p=("p", "mean"))
    blocks = cm.block.unique()
    idx = {b: np.flatnonzero(cm.block.to_numpy() == b) for b in blocks}
    rng = np.random.default_rng(seed)
    yv, pv = cm.y.to_numpy(), cm.p.to_numpy()
    vals = []
    for _ in range(N_BOOT):
        r = np.concatenate([idx[b] for b in rng.choice(blocks, len(blocks))])
        vals.append(E.r2(yv[r], pv[r]))
    return {"spatial_r2": E.r2(yv, pv), "ci95": [float(np.nanpercentile(vals, 2.5)), float(np.nanpercentile(vals, 97.5))],
            "n_blocks": int(len(blocks)), "n_cells": int(len(cm))}


def main():
    tab = pd.read_csv(E.TABLE)
    oof = pd.read_csv(E.OUT / "oof_predictions.csv")
    assert (oof.cell_id.to_numpy() == tab.cell_id.to_numpy()).all() and (oof.season.to_numpy() == tab.season.to_numpy()).all()
    res = {"fold3": fold3(tab), "intervals": {}}
    allrows = np.ones(len(tab), bool)
    for s in ("N0", "N1", "A", "B", "C", "D"):
        res["intervals"][f"blocks15|{s}"] = boot_ci(tab, oof[f"{LABEL}|{s}"].to_numpy(), allrows)
    test = (tab.split_corridor == "test").to_numpy()
    for s in ("C", "D"):
        res["intervals"][f"corridor|{s}"] = boot_ci(tab, np.load(pred_file(s, "corridor")), test)
    print(json.dumps(res["fold3"], indent=1))
    for k, v in res["intervals"].items():
        print(f"{k:16s} spatial R2 {v['spatial_r2']:.4f}  95% [{v['ci95'][0]:.4f}, {v['ci95'][1]:.4f}]  ({v['n_blocks']} blocks)")
    (OUTPUTS / "phase7" / "ml_closeout.json").write_text(json.dumps(res, indent=2, default=float))


if __name__ == "__main__":
    main()
