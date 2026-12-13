"""Phase 7: validation, uncertainty and spatial analysis, exactly as fixed in docs/phase7_plan.md
(written 2026-12-13 before any Phase 7 computation; amendment §7 before running).

 §1 validation across models: Ridge / RF / XGBoost on C and D, L-fd, blocks15 / corridor / PCMC, spatial R2
 §2 zone uncertainty budget: RSS of U1 common scale (Phase 1 MC), U2 label sampling, U3 ML reconstruction,
    U4 model choice (C, D, D + fd), U5 RF seed; lognormal 95% range
 §3 hotspots: top 290 cells; Jaccard of C / D / D + fd vs the label (rule: >= 0.6); per-cell uncertainty map
 §4 waypoint negative control: 3x3-cell distance-detrended residuals; pairs >= 5 km apart only

    $env:ECOTRACK_GRID="region"; python -m ecotrack.phase7
Output: outputs/phase7/phase7.json, figures/, preds/ (Ridge/XGBoost checkpoints)
"""
import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from ecotrack import experiments as E
from ecotrack.config import OUTPUTS, ROOT
from ecotrack.explore_features import EXTRA_CSV
from ecotrack.interpret import cell_frame, pred_file, raster
from ecotrack.inversion.run_city import BLUE, GRID, INK, INK2, ORANGE, SURFACE
from ecotrack.secondary import OUT as SEC, VARIANTS

OUT = OUTPUTS / "phase7"
LABEL = "label_fd"
F = json.loads((ROOT / "data" / "processed" / "labels_v1_region.meta.json").read_text())["constants"]["annual_factor_F"]
U1 = json.loads((OUTPUTS / "phase1" / "mc_budget.json").read_text())["rss_total_rel_1sigma"]
N_HOT = 290
JACCARD_RULE = 0.6
RESOLVE_KM = 5.0
TRAFFIC, INDUSTRIAL = ["Nigdi", "Dehu Road"], ["Dapodi", "Kasarwadi", "Akurdi"]
ZONES = {"C1 Shivajinagar-Kasarwadi": lambda c: c.cluster == "C1_shivajinagar_kasarwadi",
         "C2 PCMC": lambda c: c.cluster == "C2_pcmc",
         "C3 Dehu Road-Talegaon": lambda c: c.cluster == "C3_dehu_talegaon",
         "corridor": lambda c: c["corr"].astype(bool),
         "within 25 km": lambda c: c.dist <= 25,
         "whole 30 km grid": lambda c: c.dist >= 0}


def style(ax):
    ax.grid(color=GRID); ax.spines[["top", "right"]].set_visible(False)


# ------------------------------------------------------------------ §1
def validation(tab):
    cells, y = tab.cell_id.to_numpy(), tab[LABEL].to_numpy(float)
    (OUT / "preds").mkdir(parents=True, exist_ok=True)
    res = {}
    for s in ("C", "D"):
        for scheme in ("blocks15", "corridor", "pcmc"):
            for kind in ("ridge", "rf", "xgb"):
                if kind == "rf":
                    p = np.load(pred_file(s, scheme))
                else:
                    f = OUT / "preds" / f"{s}__{scheme}__{kind}.npy"
                    if not f.exists():
                        p, _ = E.oof(tab, LABEL, E.feature_set(s, LABEL), scheme, kind, False)
                        np.save(f, p)
                    p = np.load(f)
                res[f"{s}|{scheme}|{kind}"] = E.scores(cells, y, p)["spatial_r2"]
            print(s, scheme, {k: round(res[f"{s}|{scheme}|{k}"], 4) for k in ("ridge", "rf", "xgb")}, flush=True)
    res["C_ge_D_transfer_all_models"] = all(res[f"C|{sc}|{k}"] >= res[f"D|{sc}|{k}"]
                                            for sc in ("corridor", "pcmc") for k in ("ridge", "rf", "xgb"))
    return res


# ------------------------------------------------------------------ §2
def cells_with_meta(tab, p):
    cf = cell_frame(tab, p)
    meta = tab.groupby("cell_id").agg(cluster=("cluster", "first"), co=("label_co", "mean"), sd=("label_fd_sd", "mean"),
                                      lat=("lat", "first"), lon=("lon", "first"))
    return cf.join(meta)


def budget(tab):
    cf = cells_with_meta(tab, np.load(pred_file("C", "blocks15")))
    others = {v: cell_frame(tab, np.load(pred_file(v, "blocks15"))).p for v in ("D", "D + fd")}
    seeds = [cf.p] + [cell_frame(tab, np.load(SEC / "preds" / f"C__blocks15__seed{s}.npy")).p for s in (1, 2, 3)]
    season = tab.assign(sd=tab.label_fd_sd)
    res = {"U1_common_scale": U1, "annual_factor_F": F, "zones": {}}
    for z, rule in ZONES.items():
        m = rule(cf).to_numpy()
        cells_z = set(cf.index[m])
        lab, pc = cf.y_true[m].sum(), cf.p[m].sum()
        sz = season[season.cell_id.isin(cells_z)].groupby("season")
        u2_hi = float((sz.sd.sum() / sz[LABEL].sum()).mean())
        u2_lo = float((np.sqrt(sz.sd.apply(lambda s: (s ** 2).sum())) / sz[LABEL].sum()).mean())
        u3 = float(abs(pc - lab) / lab)
        tots = np.array([pc] + [others[v][m].sum() for v in others])
        u4 = float(tots.std(ddof=1) / tots.mean())
        st = np.array([s[m].sum() for s in seeds])
        u5 = float(st.std(ddof=1) / st.mean())
        rss = float(np.sqrt(U1 ** 2 + u2_hi ** 2 + u3 ** 2 + u4 ** 2 + u5 ** 2))
        ann = pc / F / 1e6
        s_ln = np.log1p(rss)
        res["zones"][z] = {"n_cells": int(m.sum()), "label_annual_mt": float(lab / F / 1e6), "C_annual_mt": float(ann),
                           "U2_label_sampling_upper": u2_hi, "U2_label_sampling_lower": u2_lo,
                           "U3_ml_reconstruction": u3, "U4_model_choice": u4, "U5_seed": u5, "rss_rel_1sigma": rss,
                           "C_annual_mt_95": [float(ann * np.exp(-1.96 * s_ln)), float(ann * np.exp(1.96 * s_ln))],
                           "dominant_term": max((("U1", U1), ("U2", u2_hi), ("U3", u3), ("U4", u4), ("U5", u5)), key=lambda t: t[1])[0]}
        r = res["zones"][z]
        print(f"{z:26s} C {ann:.3f} Mt [{r['C_annual_mt_95'][0]:.3f}-{r['C_annual_mt_95'][1]:.3f}]  U1 {U1:.3f} "
              f"U2 {u2_hi:.3f} ({u2_lo:.3f}) U3 {u3:.3f} U4 {u4:.3f} U5 {u5:.4f}  RSS {rss:.3f}", flush=True)
    big = ["corridor", "within 25 km", "whole 30 km grid"]
    res["expectation_U1_dominates_large_zones"] = all(res["zones"][z]["dominant_term"] == "U1" for z in big)
    ml = {z: max(res["zones"][z][k] for k in ("U3_ml_reconstruction", "U4_model_choice", "U5_seed")) for z in ZONES}
    res["largest_ml_term_by_zone"] = ml
    return res, cf


# ------------------------------------------------------------------ §3
def hotspots(tab, cf, figdir, wps):
    res = {"n_hot": N_HOT, "rule_jaccard": JACCARD_RULE}
    hot_lab = set(cf.y_true.nlargest(N_HOT).index)
    for v in ("C", "D", "D + fd"):
        p = cell_frame(tab, np.load(pred_file(v, "blocks15"))).p
        hot = set(p.nlargest(N_HOT).index)
        j = len(hot & hot_lab) / len(hot | hot_lab)
        res[v] = {"jaccard": j, "reproduces_label_hotspots": j >= JACCARD_RULE, "shared": len(hot & hot_lab)}
        res[v]["by_zone"] = {z: {"label": int(sum(rule(cf).loc[list(hot_lab)])), "model": int(sum(rule(cf).loc[list(hot)]))}
                             for z, rule in list(ZONES.items())[:4]}
    hot_c = set(cf.p.nlargest(N_HOT).index)
    cf = cf.copy()
    cf["hot"] = [(2 if (c in hot_c and c in hot_lab) else 1 if c in hot_lab else 3 if c in hot_c else 0) for c in cf.index]
    rel_err = (cf.p - cf.y_true).abs() / cf.y_true.clip(lower=1)
    cf["unc_rel"] = np.sqrt(U1 ** 2 + (cf.sd / cf.y_true.clip(lower=1)) ** 2 + rel_err ** 2)
    res["cell_uncertainty_rel_1sigma"] = {"median": float(cf.unc_rel.median()),
                                         "median_hotspots": float(cf.unc_rel.loc[list(hot_c)].median()),
                                         "median_corridor": float(cf.unc_rel[cf["corr"].astype(bool)].median()),
                                         "n_cells_above_100pct": int((cf.unc_rel > 1).sum()),
                                         "label_max_of_cells_above_100pct": float(cf.y_true[cf.unc_rel > 1].max())}
    cf["ann"] = cf.p / F / 1e3
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
    h = raster(axes[0], cf, "ann", "viridis", 0, float(cf.ann.quantile(0.995)), "Model C, annual density (out-of-fold)")
    fig.colorbar(h, ax=axes[0], shrink=0.8, label="kt CO₂/km²/yr")
    from matplotlib.colors import ListedColormap
    h2 = raster(axes[1], cf, "hot", ListedColormap(["#eeeeee", ORANGE, "#444444", BLUE]), -0.5, 3.5,
                f"Top-{N_HOT} hotspots: grey both, orange label only, blue C only (Jaccard {res['C']['jaccard']:.2f})")
    h3 = raster(axes[2], cf, "unc_rel", "magma_r", 0, 1.0,  # capped: near-zero labels give huge ratios
                f"C per-cell relative uncertainty (1σ; {int((cf.unc_rel > 1).sum())} near-zero cells > 100%)")
    fig.colorbar(h3, ax=axes[2], shrink=0.8, label="relative 1σ")
    for ax in axes:
        c = cf[cf["corr"].astype(bool)]
        ax.scatter(np.floor(c.x / 1000) + .5, np.floor(c.y / 1000) + .5, s=0.5, color="white", alpha=0.4, marker="s", linewidths=0)
        for w in wps:
            ax.plot(w["x_km"], w["y_km"], "^", ms=4, color="red" if w["name"] in TRAFFIC else "cyan" if w["name"] in INDUSTRIAL else "white",
                    mec="black", mew=0.4)
    fig.savefig(figdir / "hotspots_uncertainty.png", dpi=200, bbox_inches="tight"); plt.close(fig)
    return res


# ------------------------------------------------------------------ §4
def waypoints(cf):
    wps = json.loads((OUTPUTS / "feasibility" / "g4_waypoints.json").read_text())
    kx = 111.0 * np.cos(np.radians(18.6))
    iso = {k: IsotonicRegression(increasing=False, out_of_bounds="clip").fit(cf.dist, cf[k]) for k in ("y_true", "p")}
    resid = {k: cf[k] - iso[k].predict(cf.dist) for k in iso}
    out = []
    for w in wps:
        d = np.hypot((cf.lat - w["osm_lat"]) * 111.0, (cf.lon - w["osm_lon"]) * kx)
        c0 = d.idxmin()
        nb = cf[(abs(cf.x - cf.x[c0]) <= 1000) & (abs(cf.y - cf.y[c0]) <= 1000)].index
        out.append({"name": w["name"], "category": w["category"], "osm_lat": w["osm_lat"], "osm_lon": w["osm_lon"],
                    "nearest_cell_km": float(d.min()), "dist_to_source_km": float(cf.dist[c0]), "n_cells": int(len(nb)),
                    "x_km": float(np.floor(cf.x[c0] / 1000) + .5), "y_km": float(np.floor(cf.y[c0] / 1000) + .5),
                    "label_density": float(cf.y_true[nb].mean()), "C_density": float(cf.p[nb].mean()),
                    "label_resid": float(resid["y_true"][nb].mean()), "C_resid": float(resid["p"][nb].mean()),
                    "co_over_fd": float((cf.co[nb] / cf.y_true[nb]).mean())})
    by = {w["name"]: w for w in out}
    pairs = []
    for t in TRAFFIC:
        for i in INDUSTRIAL:
            a, b = by[t], by[i]
            sep = float(np.hypot((a["osm_lat"] - b["osm_lat"]) * 111.0, (a["osm_lon"] - b["osm_lon"]) * kx))
            pairs.append({"traffic": t, "industrial": i, "separation_km": sep, "resolvable": sep >= RESOLVE_KM,
                          "label_traffic_lower": a["label_resid"] < b["label_resid"],
                          "C_traffic_lower": a["C_resid"] < b["C_resid"]})
    rp = [p for p in pairs if p["resolvable"]]
    verdict = ("not testable at this resolution" if not rp else
               "holds" if all(p["label_traffic_lower"] and p["C_traffic_lower"] for p in rp) else "fails")
    gm = {k: {g: float(np.mean([by[n][k] for n in grp])) for g, grp in (("traffic", TRAFFIC), ("industrial", INDUSTRIAL))}
          for k in ("label_resid", "C_resid", "co_over_fd")}
    return {"waypoints": out, "pairs": pairs, "n_resolvable": len(rp), "verdict": verdict, "group_means": gm}, out


def figures(res, figdir):
    v = res["validation"]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.2), sharey=False)
    for ax, sc in zip(axes, ("blocks15", "corridor", "pcmc")):
        x = np.arange(3)
        for j, (s, col) in enumerate((("C", BLUE), ("D", ORANGE))):
            ax.bar(x + (j - .5) * .38, [v[f"{s}|{sc}|{k}"] for k in ("ridge", "rf", "xgb")], .36, color=col, label=s)
        ax.set_xticks(x, ["Ridge", "Random Forest", "XGBoost"], fontsize=7); style(ax)
        ax.set_title({"blocks15": "15 km blocks", "corridor": "Corridor transfer", "pcmc": "PCMC hold-out"}[sc], fontsize=9, loc="left", color=INK)
        ax.set_ylabel("Spatial R²", fontsize=8); ax.axhline(0, color=INK2, lw=.8)
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout(); fig.savefig(figdir / "validation_models.png", dpi=200); plt.close(fig)

    z = res["budget"]["zones"]
    names = list(z)
    terms = [("U1 common scale", lambda r: res["budget"]["U1_common_scale"]), ("U2 label sampling", lambda r: r["U2_label_sampling_upper"]),
             ("U3 ML reconstruction", lambda r: r["U3_ml_reconstruction"]), ("U4 model choice", lambda r: r["U4_model_choice"]),
             ("U5 seed", lambda r: r["U5_seed"])]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    x = np.arange(len(names))
    cols = [BLUE, ORANGE, "#5aa469", "#a05195", "#888888"]
    for j, ((t, f), c) in enumerate(zip(terms, cols)):
        ax.bar(x + (j - 2) * .16, [f(z[n]) for n in names], .15, color=c, label=t)
    ax.plot(x, [z[n]["rss_rel_1sigma"] for n in names], "k_", ms=22, mew=2, label="RSS total")
    ax.set_xticks(x, names, fontsize=7, rotation=15); ax.set_ylabel("Relative 1σ"); style(ax)
    ax.legend(frameon=False, fontsize=7, ncol=6, loc="upper center", bbox_to_anchor=(0.5, -0.28))
    ax.set_ylim(0, 0.34)
    ax.set_title("Uncertainty budget of model C's zone totals", fontsize=9, loc="left", color=INK)
    fig.tight_layout(); fig.savefig(figdir / "uncertainty_budget.png", dpi=200); plt.close(fig)

    w = res["negative_control"]["waypoints"]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    x = np.arange(len(w))
    ax.bar(x - .2, [r["label_resid"] for r in w], .38, color=BLUE, label="label L-fd")
    ax.bar(x + .2, [r["C_resid"] for r in w], .38, color=ORANGE, label="model C")
    ax.set_xticks(x, [f"{r['name']}\n({'T' if r['name'] in TRAFFIC else 'I' if r['name'] in INDUSTRIAL else '·'}, {r['dist_to_source_km']:.0f} km)"
                      for r in w], fontsize=6.5)
    ax.axhline(0, color=INK2, lw=.8); style(ax); ax.legend(frameon=False, fontsize=8)
    ax.set_ylabel("Residual after distance trend\n(t CO₂/km²/yr, midday)", fontsize=8)
    ax.set_title(f"Waypoints (T traffic, I industrial): negative control {res['negative_control']['verdict']}", fontsize=9, loc="left", color=INK)
    fig.tight_layout(); fig.savefig(figdir / "waypoint_residuals.png", dpi=200); plt.close(fig)


def main():
    figdir = OUT / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "font.size": 9})
    tab = pd.read_csv(E.TABLE).merge(pd.read_csv(EXTRA_CSV), on=["cell_id", "season"], how="left")
    t0 = time.time()
    res = {"input_sha256": E.check_inputs(False), "plan": "docs/phase7_plan.md"}
    res["validation"] = validation(tab)
    res["budget"], cf = budget(tab)
    res["negative_control"], wps = waypoints(cf)
    print("negative control:", res["negative_control"]["verdict"],
          [(p["traffic"], p["industrial"], round(p["separation_km"], 1), p["label_traffic_lower"], p["C_traffic_lower"])
           for p in res["negative_control"]["pairs"]], flush=True)
    res["hotspots"] = hotspots(tab, cf, figdir, wps)
    print("hotspots:", {v: round(res["hotspots"][v]["jaccard"], 3) for v in ("C", "D", "D + fd")}, flush=True)
    figures(res, figdir)
    res["runtime_min"] = (time.time() - t0) / 60
    (OUT / "phase7.json").write_text(json.dumps(res, indent=2, default=float))
    print("wrote", OUT / "phase7.json", f"({res['runtime_min']:.1f} min)")


if __name__ == "__main__":
    main()
