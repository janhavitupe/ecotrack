"""Phase 6, step 2: secondary comparisons on spatial R2, as fixed in plan §9.1 item 4 (2026-12-13),
written before this was run. Secondary and descriptive: no significance claim.

Frame = Phase 5 descriptive runs: L-fd, frozen RF (500 trees, leaf 5, max_features 0.5) behind a
StandardScaler, no geography columns, all four splits (LOSO is read on temporal R2 only).

  C, D                      reproduction check (must equal outputs/phase5/results.json)
  C + fd, D + fd            + co_fd_multi                (post-hoc, §9.1 item 1)
  D + fd + roads5           + co_fd_multi + road_major_km_5km (post-hoc)
  C-slim, D-slim            minus ws850, wd850_sin, wd850_cos, frac_ese (season-constant; blh_m kept)
  D-slim + fd
  D - {group}               activity-group ablation on corridor transfer and PCMC
Seed spread: C and D refitted with seeds 1, 2, 3 on blocks15, corridor, PCMC.
A variant "differs" from its reference if |delta spatial R2| > the reference's seed spread on that split
AND the sign is the same on blocks15 and corridor transfer. PCMC is descriptive (one area).

Every finished (variant, split, seed) is saved to outputs/phase6/secondary/preds/ and skipped on rerun.
    python -m ecotrack.secondary
Output: outputs/phase6/secondary/secondary.json
"""
import json
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ecotrack import experiments as E
from ecotrack.config import OUTPUTS
from ecotrack.explore_features import EXTRA_CSV

OUT = OUTPUTS / "phase6" / "secondary"
LABEL = "label_fd"
SCHEMES = ["blocks15", "corridor", "pcmc", "loso"]
SEED_SCHEMES = ["blocks15", "corridor", "pcmc"]
EXTRA_SEEDS = [1, 2, 3]
N_BOOT = 1000
SEASON_CONST = ["ws850", "wd850_sin", "wd850_cos", "frac_ese"]  # blh_m kept as the one season-level column
FD, ROAD5 = "co_fd_multi", "road_major_km_5km"

C, D = E.SETS["C"], E.SETS["D"]
VARIANTS = {  # name: (features, reference, splits)
    "C": (C, None, SCHEMES),
    "D": (D, None, SCHEMES),
    "C + fd": (C + [FD], "C", SCHEMES),
    "D + fd": (D + [FD], "D", SCHEMES),
    "D + fd + roads5": (D + [FD, ROAD5], "D", SCHEMES),
    "C-slim": ([f for f in C if f not in SEASON_CONST], "C", SCHEMES),
    "D-slim": ([f for f in D if f not in SEASON_CONST], "D", SCHEMES),
    "D-slim + fd": ([f for f in D if f not in SEASON_CONST] + [FD], "D-slim", SCHEMES),
}
for g in ("night lights", "land cover", "roads", "industrial land"):
    VARIANTS[f"D - {g}"] = ([f for f in D if f not in E.GROUPS[g]], "D", ["corridor", "pcmc"])


def oof(tab, feats, scheme, seed):
    """Same as experiments.oof (no residual, no shuffle) with a chosen RF seed; seed 42 == Phase 5."""
    X, y = tab[feats].to_numpy(float), tab[LABEL].to_numpy(float)
    pred = np.full(len(tab), np.nan)
    for _, tr, te in E.splits(tab, scheme):
        rf = RandomForestRegressor(n_estimators=500, min_samples_leaf=5, max_features=0.5, random_state=seed, n_jobs=-1)
        pred[te] = make_pipeline(StandardScaler(), rf).fit(X[tr], y[tr]).predict(X[te])
    return pred


def cell_means(tab, p):
    d = pd.DataFrame({"cell": tab.cell_id, "block": tab.block_id, "y": tab[LABEL], "p": p}).dropna()
    return d.groupby("cell").agg(block=("block", "first"), y=("y", "mean"), p=("p", "mean"))


def block_bootstrap(tab, p_var, p_ref, seed=E.SEED):
    """Paired 15 km-block bootstrap of the spatial R2 difference (blocks15 only; overconfident, plan §7)."""
    a, b = cell_means(tab, p_var), cell_means(tab, p_ref)
    blocks = a.block.unique()
    idx = {k: np.flatnonzero(a.block.to_numpy() == k) for k in blocks}
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(N_BOOT):
        rows = np.concatenate([idx[k] for k in rng.choice(blocks, len(blocks))])
        diffs.append(E.r2(a.y.to_numpy()[rows], a.p.to_numpy()[rows]) - E.r2(b.y.to_numpy()[rows], b.p.to_numpy()[rows]))
    return [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))]


def main():
    (OUT / "preds").mkdir(parents=True, exist_ok=True)
    tab = pd.read_csv(E.TABLE).merge(pd.read_csv(EXTRA_CSV), on=["cell_id", "season"], how="left")
    cells, y, corridor = tab.cell_id.to_numpy(), tab[LABEL].to_numpy(float), tab.in_corridor.to_numpy(bool)
    jobs = [(v, s, E.SEED) for v, (_, _, sch) in VARIANTS.items() for s in sch]
    jobs += [(v, s, sd) for v in ("C", "D") for s in SEED_SCHEMES for sd in EXTRA_SEEDS]
    preds, t_all = {}, time.time()
    for v, s, sd in jobs:
        f = OUT / "preds" / f"{v.replace(' ', '_').replace('{', '').replace('}', '')}__{s}__seed{sd}.npy"
        if not f.exists():
            t0 = time.time()
            np.save(f, oof(tab, VARIANTS[v][0], s, sd))
            print(f"{v:22s} {s:9s} seed {sd:2d}  ({(time.time() - t0) / 60:.1f} min)", flush=True)
        preds[(v, s, sd)] = np.load(f)

    res = {"label": LABEL, "input_sha256": E.check_inputs(False), "variants": {}, "seed_spread": {},
           "reproduction": {}, "verdicts": {}}
    p5 = json.loads((E.OUT / "results.json").read_text())["descriptive"]
    for v, (feats, ref, sch) in VARIANTS.items():
        res["variants"][v] = {"features": feats, "reference": ref, "scores": {}}
        for s in sch:
            p = preds[(v, s, E.SEED)]
            res["variants"][v]["scores"][s] = {"all": E.scores(cells, y, p),
                                               "corridor": E.scores(cells[corridor], y[corridor], p[corridor])}
    for v in ("C", "D"):  # reproduction of Phase 5
        for s in SCHEMES:
            new, old = res["variants"][v]["scores"][s]["all"], p5[f"{LABEL}|{s}|{v}"]["all"]
            res["reproduction"][f"{v}|{s}"] = max(abs(new[k] - old[k]) for k in ("r2", "spatial_r2", "temporal_r2"))
        for s in SEED_SCHEMES:
            base = res["variants"][v]["scores"][s]["all"]["spatial_r2"]
            others = [E.scores(cells, y, preds[(v, s, sd)])["spatial_r2"] for sd in EXTRA_SEEDS]
            res["seed_spread"][f"{v}|{s}"] = {"seeds": [base] + others, "spread": max(abs(o - base) for o in others)}
    res["seed_spread"]["D-slim"] = "uses D's spread"

    for v, (_, ref, sch) in VARIANTS.items():
        if ref is None:
            continue
        spread_of = "D" if ref == "D-slim" else ref
        out = {}
        for s in sch:
            key = "temporal_r2" if s == "loso" else "spatial_r2"
            d = res["variants"][v]["scores"][s]["all"][key] - res["variants"][ref]["scores"][s]["all"][key]
            out[s] = {"score": key, "delta": d}
            if s in SEED_SCHEMES:
                out[s]["seed_spread"] = res["seed_spread"][f"{spread_of}|{s}"]["spread"]
                out[s]["beyond_seed_noise"] = abs(d) > out[s]["seed_spread"]
            if s == "blocks15":
                out[s]["block_bootstrap_95"] = block_bootstrap(tab, preds[(v, s, E.SEED)], preds[(ref, s, E.SEED)])
        if "blocks15" in out and "corridor" in out:
            b, c = out["blocks15"], out["corridor"]
            out["differs"] = bool(b["beyond_seed_noise"] and c["beyond_seed_noise"] and np.sign(b["delta"]) == np.sign(c["delta"]))
        res["verdicts"][f"{v} vs {ref}"] = out
        print(f"{v + ' vs ' + ref:32s} " + "  ".join(f"{s} {o['delta']:+.4f}" for s, o in out.items() if isinstance(o, dict))
              + (f"  differs={out['differs']}" if "differs" in out else ""), flush=True)
    res["runtime_min"] = (time.time() - t_all) / 60
    (OUT / "secondary.json").write_text(json.dumps(res, indent=2, default=float))
    print("reproduction max |diff| vs Phase 5:", max(res["reproduction"].values()))
    print("wrote", OUT / "secondary.json")


if __name__ == "__main__":
    main()
