"""Phase 6, step 3: interpretation package, as fixed in plan §9.1 item 5 (2026-12-13), written before
this was run. Descriptive only.

 (a) Permutation importance on 15 km blocks for C, D, D + fd (frame of plan §9.1 item 4): each fold's
     model is fitted once; a feature group (or single feature) is permuted across the fold's TEST rows
     (5 repeats); drop in pooled spatial R2 (cell means) and pooled R2.
 (b) Error maps: cell-mean out-of-fold error of C and D on corridor transfer and PCMC (predictions saved
     by ecotrack.secondary) + the pre-set road check on the 63 PCMC test cells: road explanation supported
     only if |rho(road_total_km, D - C error)| >= 0.3 AND |rho(roads, D error)| > |rho(roads, C error)|.
 (c) 1 km CO2 map from C's out-of-fold 15 km-block predictions; totals (<= 25 km, corridor; annual = / F)
     vs the label's own totals and the Phase 1 headline.

    python -m ecotrack.interpret             (needs outputs/phase6/secondary/preds from ecotrack.secondary)
    python -m ecotrack.interpret --scatter   (only add the predicted-vs-observed figure; no refit)
Output: outputs/phase6/interpret/interpret.json and figures/
"""
import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ecotrack import experiments as E
from ecotrack.config import OUTPUTS, ROOT
from ecotrack.explore_features import EXTRA_CSV
from ecotrack.inversion.run_city import BLUE, GRID, INK, INK2, ORANGE, SURFACE
from ecotrack.secondary import OUT as SEC, VARIANTS

OUT = OUTPUTS / "phase6" / "interpret"
LABEL = "label_fd"
N_REPEATS = 5
HEADLINE_MT = 2.79  # Phase 1 annual mean, Pune + PCMC within 25 km (findings item 11)
SETS = ["C", "D", "D + fd"]


def pred_file(v, scheme):
    return SEC / "preds" / f"{v.replace(' ', '_')}__{scheme}__seed{E.SEED}.npy"


def importance(tab, name):
    feats = VARIANTS[name][0]
    groups = {g: [c for c in cols if c in feats] for g, cols in E.GROUPS.items()}
    groups = {g: c for g, c in groups.items() if c}
    if "co_fd_multi" in feats:
        groups["co_fd_multi"] = ["co_fd_multi"]
    units = {**{f"group: {g}": c for g, c in groups.items()}, **{f: [f] for f in feats}}
    X, y, cells = tab[feats].to_numpy(float), tab[LABEL].to_numpy(float), tab.cell_id.to_numpy()
    base = np.full(len(y), np.nan)
    perm = {u: np.full((N_REPEATS, len(y)), np.nan) for u in units}
    rng = np.random.default_rng(E.SEED)
    for _, tr, te in E.splits(tab, "blocks15"):
        m = make_pipeline(StandardScaler(), RandomForestRegressor(n_estimators=500, min_samples_leaf=5,
                                                                  max_features=0.5, random_state=E.SEED, n_jobs=-1))
        m.fit(X[tr], y[tr])
        Xte = X[te]
        base[te] = m.predict(Xte)
        for u, cols in units.items():
            idx = [feats.index(c) for c in cols]
            for r in range(N_REPEATS):
                Xp = Xte.copy()
                Xp[:, idx] = Xte[rng.permutation(len(Xte))][:, idx]
                perm[u][r, te] = m.predict(Xp)
    s0 = E.scores(cells, y, base)
    out = {"base": {k: s0[k] for k in ("r2", "spatial_r2")}, "units": {}}
    for u in units:
        d_sp = [s0["spatial_r2"] - E.scores(cells, y, perm[u][r])["spatial_r2"] for r in range(N_REPEATS)]
        d_r2 = [s0["r2"] - E.scores(cells, y, perm[u][r])["r2"] for r in range(N_REPEATS)]
        out["units"][u] = {"drop_spatial_r2": float(np.mean(d_sp)), "sd_spatial": float(np.std(d_sp)),
                           "drop_r2": float(np.mean(d_r2)), "sd_r2": float(np.std(d_r2))}
    return out


def cell_frame(tab, p):
    d = pd.DataFrame({"cell": tab.cell_id, "x": tab.x_utm, "y": tab.y_utm, "y_true": tab[LABEL], "p": p,
                      "roads": tab.road_total_km, "corr": tab.in_corridor, "dist": tab.dist_to_source_km}).dropna(subset=["p"])
    return d.groupby("cell").agg(x=("x", "first"), y=("y", "first"), roads=("roads", "first"), corr=("corr", "first"),
                                 dist=("dist", "first"), y_true=("y_true", "mean"), p=("p", "mean"))


def raster(ax, cf, col, cmap, vmin, vmax, title):
    xs, ys = np.floor(cf.x / 1000).astype(int), np.floor(cf.y / 1000).astype(int)  # centres at x.5 km
    img = np.full((ys.max() - ys.min() + 1, xs.max() - xs.min() + 1), np.nan)
    img[ys - ys.min(), xs - xs.min()] = cf[col]
    h = ax.imshow(img, origin="lower", cmap=cmap, vmin=vmin, vmax=vmax,
                  extent=(xs.min(), xs.max() + 1, ys.min(), ys.max() + 1))
    ax.set_title(title, fontsize=9, loc="left", color=INK)
    ax.set_xlabel("UTM easting (km)", fontsize=7); ax.set_ylabel("UTM northing (km)", fontsize=7)
    ax.tick_params(labelsize=6)
    return h


def error_maps(tab, figdir):
    res = {}
    fig, axes = plt.subplots(2, 2, figsize=(9, 7.5))
    for i, scheme in enumerate(("corridor", "pcmc")):
        cf = {v: cell_frame(tab, np.load(pred_file(v, scheme))) for v in ("C", "D")}
        for v in cf:
            cf[v]["err"] = cf[v].p - cf[v].y_true
        lim = float(np.nanpercentile(np.abs(np.r_[cf["C"].err, cf["D"].err]), 98))
        for j, v in enumerate(("C", "D")):
            h = raster(axes[i, j], cf[v], "err", "RdBu_r", -lim, lim,
                       f"{v}: {'corridor transfer' if scheme == 'corridor' else 'PCMC hold-out'} error (pred − label)")
        fig.colorbar(h, ax=axes[i, :], shrink=0.8, label="t CO₂/km²/yr (midday rate)")
        diff = cf["D"].err - cf["C"].err
        roads = cf["C"].roads
        rho = lambda a: float(spearmanr(roads, a).statistic)
        res[scheme] = {"n_cells": int(len(roads)),
                       "mean_abs_err": {v: float(cf[v].err.abs().mean()) for v in cf},
                       "mean_err": {v: float(cf[v].err.mean()) for v in cf},
                       "rho_roads_vs_err": {v: rho(cf[v].err) for v in cf},
                       "rho_roads_vs_D_minus_C": rho(diff)}
        if scheme == "pcmc":
            r = res[scheme]
            r["road_explanation_supported"] = bool(abs(r["rho_roads_vs_D_minus_C"]) >= 0.3 and
                                                   abs(r["rho_roads_vs_err"]["D"]) > abs(r["rho_roads_vs_err"]["C"]))
            f2, ax = plt.subplots(figsize=(4.6, 3.4))
            ax.scatter(roads, diff, s=14, color=BLUE)
            ax.axhline(0, color=INK2, lw=0.8); ax.grid(color=GRID); ax.spines[["top", "right"]].set_visible(False)
            ax.set_xlabel("Road length in cell (km)"); ax.set_ylabel("D error − C error (t CO₂/km²/yr)")
            ax.set_title(f"PCMC test cells: ρ = {r['rho_roads_vs_D_minus_C']:+.2f}", fontsize=9, loc="left", color=INK)
            f2.tight_layout(); f2.savefig(figdir / "pcmc_error_vs_roads.png", dpi=200); plt.close(f2)
    fig.savefig(figdir / "error_maps_C_vs_D.png", dpi=200, bbox_inches="tight"); plt.close(fig)
    return res


def co2_map(tab, figdir):
    F = json.loads((ROOT / "data" / "processed" / "labels_v1_region.meta.json").read_text())["constants"]["annual_factor_F"]
    res = {"annual_factor_F": F, "units": "Mt CO2/yr = sum over 1 km2 cells of the multi-season mean",
           "phase1_headline_annual_mt": HEADLINE_MT, "totals": {}, "seasonal_corridor_kt_midday": {}}
    frames = {v: cell_frame(tab, np.load(pred_file(v, "blocks15"))) for v in SETS}
    lab = frames["C"][["y_true"]].rename(columns={"y_true": "p"}).join(frames["C"][["corr", "dist"]])
    for name, cf in (("label L-fd", lab), *frames.items()):
        tot = {}
        for area, m in (("within_25km", cf.dist <= 25), ("corridor", cf["corr"].astype(bool)), ("grid_30km", cf.dist >= 0)):
            midday = float(cf.p[m].sum()) / 1e6
            tot[area] = {"midday_mt": midday, "annual_mt": midday / F, "n_cells": int(m.sum())}
        res["totals"][name] = tot
    for v in ("C",):
        d = pd.DataFrame({"season": tab.season, "corr": tab.in_corridor.astype(bool), "y": tab[LABEL],
                          "p": np.load(pred_file(v, "blocks15"))})
        g = d[d["corr"]].groupby("season")[["y", "p"]].sum() / 1e3
        res["seasonal_corridor_kt_midday"] = {s: {"label": float(r.y), "C": float(r.p)} for s, r in g.iterrows()}
    cf = frames["C"].copy()
    cf["p_ann"], cf["y_ann"] = cf.p / F / 1e3, cf.y_true / F / 1e3
    cf["diff"] = cf.p_ann - cf.y_ann
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    vmax = float(np.nanpercentile(cf.y_ann, 99.5))
    h = raster(axes[0], cf, "y_ann", "viridis", 0, vmax, "Label L-fd (annual, multi-season mean)")
    raster(axes[1], cf, "p_ann", "viridis", 0, vmax, "Model C, out-of-fold (15 km blocks)")
    fig.colorbar(h, ax=axes[:2], shrink=0.85, label="kt CO₂/km²/yr")
    lim = float(np.nanpercentile(np.abs(cf["diff"]), 98))
    h2 = raster(axes[2], cf, "diff", "RdBu_r", -lim, lim, "C − label")
    fig.colorbar(h2, ax=axes[2], shrink=0.85, label="kt CO₂/km²/yr")
    for ax in axes:
        c = cf[cf["corr"].astype(bool)]
        ax.scatter(c.x / 1000, c.y / 1000, s=0.6, color="white", alpha=0.35, marker="s", linewidths=0)
    fig.savefig(figdir / "co2_map_C.png", dpi=200, bbox_inches="tight"); plt.close(fig)
    return res


def importance_figure(imp, figdir):
    fig, axes = plt.subplots(1, len(SETS), figsize=(12, 3.4), sharex=True)
    for ax, name in zip(axes, SETS):
        u = {k.replace("group: ", ""): v for k, v in imp[name]["units"].items() if k.startswith("group: ")}
        ks = sorted(u, key=lambda k: u[k]["drop_spatial_r2"])
        ax.barh(ks, [u[k]["drop_spatial_r2"] for k in ks], xerr=[u[k]["sd_spatial"] for k in ks], color=BLUE)
        ax.axvline(0, color=INK2, lw=0.8); ax.grid(axis="x", color=GRID); ax.spines[["top", "right"]].set_visible(False)
        ax.set_title(f"{name} (base spatial R² {imp[name]['base']['spatial_r2']:.3f})", fontsize=9, loc="left", color=INK)
        ax.set_xlabel("Drop in spatial R² when permuted"); ax.tick_params(labelsize=7)
    fig.tight_layout(); fig.savefig(figdir / "importance_groups.png", dpi=200); plt.close(fig)


def scatter_figure(tab, figdir):
    """Proposal Phase 6 deliverable: predicted vs observed cell means (t CO2/km2/yr, midday) for C, D, D + fd
    on 15 km blocks, corridor transfer and PCMC (saved out-of-fold predictions; no refit)."""
    schemes = (("blocks15", "15 km blocks (all cells)"), ("corridor", "Corridor transfer"), ("pcmc", "PCMC hold-out"))
    fig, axes = plt.subplots(len(SETS), len(schemes), figsize=(10, 9.6))
    res = {}
    for i, v in enumerate(SETS):
        for j, (sch, title) in enumerate(schemes):
            cf, ax = cell_frame(tab, np.load(pred_file(v, sch))), axes[i, j]
            ax.scatter(cf.y_true, cf.p, s=3 if sch == "blocks15" else 9, color=BLUE, alpha=0.5, linewidths=0)
            hi = float(max(cf.y_true.max(), cf.p.max())) * 1.05
            ax.plot([0, hi], [0, hi], color=ORANGE, lw=1)
            sp = E.r2(cf.y_true.to_numpy(), cf.p.to_numpy())
            res[f"{v}|{sch}"] = {"spatial_r2": sp, "n_cells": int(len(cf))}
            ax.set_title(f"{v} · {title}\nspatial R² {sp:.3f}  (n = {len(cf)})", fontsize=8, loc="left", color=INK)
            ax.set_xlim(0, hi); ax.set_ylim(0, hi); ax.grid(color=GRID); ax.spines[["top", "right"]].set_visible(False)
            ax.tick_params(labelsize=6)
            if i == len(SETS) - 1:
                ax.set_xlabel("Label L-fd, cell mean (t CO₂/km²/yr)", fontsize=7)
            if j == 0:
                ax.set_ylabel("Predicted, out-of-fold", fontsize=7)
    fig.tight_layout(); fig.savefig(figdir / "pred_vs_obs.png", dpi=200); plt.close(fig)
    return res


def main():
    figdir = OUT / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "font.size": 9})
    tab = pd.read_csv(E.TABLE).merge(pd.read_csv(EXTRA_CSV), on=["cell_id", "season"], how="left")
    t0 = time.time()
    res = {"input_sha256": E.check_inputs(False), "importance": {}}
    for name in SETS:
        res["importance"][name] = importance(tab, name)
        g = {k: round(v["drop_spatial_r2"], 4) for k, v in res["importance"][name]["units"].items() if k.startswith("group")}
        print(name, "base", round(res["importance"][name]["base"]["spatial_r2"], 4), g, flush=True)
    importance_figure(res["importance"], figdir)
    res["error_maps"] = error_maps(tab, figdir)
    print("error maps:", json.dumps(res["error_maps"], indent=1), flush=True)
    res["co2_map"] = co2_map(tab, figdir)
    res["pred_vs_obs"] = scatter_figure(tab, figdir)
    print("totals:", json.dumps(res["co2_map"]["totals"], indent=1), flush=True)
    res["runtime_min"] = (time.time() - t0) / 60
    (OUT / "interpret.json").write_text(json.dumps(res, indent=2, default=float))
    print("wrote", OUT / "interpret.json", f"({res['runtime_min']:.1f} min)")


def scatter_only():
    """Add the predicted-vs-observed figure to an existing interpret.json without refitting."""
    plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "font.size": 9})
    tab = pd.read_csv(E.TABLE).merge(pd.read_csv(EXTRA_CSV), on=["cell_id", "season"], how="left")
    path = OUT / "interpret.json"
    res = json.loads(path.read_text())
    res["pred_vs_obs"] = scatter_figure(tab, OUT / "figures")
    path.write_text(json.dumps(res, indent=2, default=float))
    print(json.dumps(res["pred_vs_obs"], indent=1))


if __name__ == "__main__":
    import sys
    scatter_only() if "--scatter" in sys.argv else main()
