"""
One worked example per version of the decision rule, on FAKE labels (no real result involved), with
every number shown. Used to explain the calibration (research log 2026-10-10/11).

  V1  compare two scores (A = NO2 vs B = NO2 + CO), block bootstrap of the difference
  V2  same, each model corrected by ONE shuffled twin
  V3  group test, CO rows scrambled 19 times (timing test H2b, noise labels)
  V4b group test, CO seasons swapped 19 times (same test, same labels)
  V3a / V4a  scrambled vs rotated NO2 on a smooth fake map: read from calibration_example.json

Fake labels: noise seed 2 for V1, V2, V3, V4b (on this seed V1 and V3 raised false alarms in the
calibration); smooth map seed 1 for V3a/V4a. Recomputed, so the numbers can differ slightly from the
calibration runs, which used an earlier version of the shuffling code.

Output: outputs/phase5/calibration_walkthrough.json

Usage:
    python -m ecotrack.calibration_walkthrough
"""

import json

import numpy as np
import pandas as pd

from ecotrack.config import OUTPUTS
from ecotrack.experiments import HYPOTHESES, TABLE, noise_labels, oof, perm_test, scores

SEED = 2
N_BOOT = 200


def spatial(tab, y, p):
    return scores(tab.cell_id.to_numpy(), y, p)["spatial_r2"]


def boot_ci(tab, y, preds, signs):
    """95% interval of sum(sign * spatial score), resampling whole 15 km blocks (as V1/V2 did)."""
    rows_of = {b: np.flatnonzero(tab.block_id.to_numpy() == b) for b in tab.block_id.unique()}
    blocks = np.array(list(rows_of))
    rng = np.random.default_rng(42)
    out = []
    for _ in range(N_BOOT):
        pick = rng.choice(blocks, len(blocks), replace=True)
        idx = np.concatenate([rows_of[b] for b in pick])
        cells = (tab.cell_id.to_numpy()[idx] + "_" + np.repeat(np.arange(len(pick)), [len(rows_of[b]) for b in pick]).astype(str))
        out.append(sum(sg * scores(cells, y[idx], q[idx])["spatial_r2"] for sg, q in zip(signs, preds)))
    return [float(v) for v in np.percentile(out, [2.5, 97.5])]


def run():
    tab = noise_labels(pd.read_csv(TABLE), SEED)
    y = tab.label_fd.to_numpy(float)
    res = {"fake_labels": f"random noise, seed {SEED}"}

    # V1: compare A (NO2) with B (NO2 + CO)
    pA, _ = oof(tab, "label_fd", ["no2"], "blocks15", "rf", False)
    pB, _ = oof(tab, "label_fd", ["no2", "co_norm"], "blocks15", "rf", False)
    sA, sB = spatial(tab, y, pA), spatial(tab, y, pB)
    ci = boot_ci(tab, y, [pB, pA], [1, -1])
    res["V1"] = {"score_A": sA, "score_B": sB, "difference": sB - sA, "ci95": ci, "alarm": bool(ci[0] > 0 or ci[1] < 0)}
    print(f"V1  A {sA:.4f}  B {sB:.4f}  B-A {sB - sA:+.4f}  CI {ci[0]:+.4f}..{ci[1]:+.4f}  {'FALSE ALARM' if res['V1']['alarm'] else 'ok'}")

    # V2: each corrected by one shuffled twin (all inputs scrambled once)
    tA, _ = oof(tab, "label_fd", ["no2"], "blocks15", "rf", False, shuffle_cols=[0], perm_seed=42)
    tB, _ = oof(tab, "label_fd", ["no2", "co_norm"], "blocks15", "rf", False, shuffle_cols=[0, 1], perm_seed=42)
    stA, stB = spatial(tab, y, tA), spatial(tab, y, tB)
    corr = (sB - stB) - (sA - stA)
    ci = boot_ci(tab, y, [pB, tA, pA, tB], [1, 1, -1, -1])
    res["V2"] = {"score_A": sA, "twin_A": stA, "score_B": sB, "twin_B": stB, "corrected_difference": corr,
                 "ci95": ci, "alarm": bool(ci[0] > 0 or ci[1] < 0)}
    print(f"V2  A {sA:.4f} twinA {stA:.4f}  B {sB:.4f} twinB {stB:.4f}  corrected {corr:+.4f}  CI {ci[0]:+.4f}..{ci[1]:+.4f}  "
          f"{'FALSE ALARM' if res['V2']['alarm'] else 'ok'}")

    # V3 and V4b: the timing test H2b, CO scrambled by rows vs swapped by seasons
    h = dict(HYPOTHESES["H2b CO adds temporal skill (L-fd)"])
    h_rows = {k: v for k, v in h.items() if k != "perm"}
    for name, hh in (("V3", h_rows), ("V4b", h)):
        r, _ = perm_test(tab, hh, 19, seed=SEED * 100)
        res[name] = {k: r[k] for k in ("observed", "null_scores", "effect", "p_value", "significant")}
        beat = sum(v < r["observed"] for v in r["null_scores"])
        print(f"{name:4s} real {r['observed']:.4f}  fakes {min(r['null_scores']):.4f}..{max(r['null_scores']):.4f}  "
              f"beats {beat}/19  p {r['p_value']:.2f}  {'FALSE ALARM' if r['significant'] else 'ok'}")

    ex = json.loads((OUTPUTS / "phase5" / "calibration_example.json").read_text())
    res["V3a"] = {k: ex["scrambled"][k] for k in ("observed", "null_scores", "p_value", "significant")}
    res["V4a"] = {k: ex["rotated"][k] for k in ("observed", "null_scores", "p_value", "significant")}
    (OUTPUTS / "phase5" / "calibration_walkthrough.json").write_text(json.dumps(res, indent=2, default=float))
    print("saved outputs/phase5/calibration_walkthrough.json")


if __name__ == "__main__":
    run()
