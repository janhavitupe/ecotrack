"""Phase 5 post-hoc diagnostics: WHY H1, H2a and H2b came out null, and what the block-CV
"temporal skill" really measures. Descriptive only: no hypothesis, decision rule or frozen result
is changed (plan §9). Writes outputs/phase5/null_diagnostics.json.

    python -m ecotrack.phase5_diagnostics
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

from ecotrack import experiments as E

Y = "label_fd"


def spatial_share(t, f):
    """Fraction of a column's variance that is between cells (cell means) rather than between seasons."""
    return float(t.groupby("cell_id")[f].transform("mean").var() / t[f].var())


def main():
    t = pd.read_csv(E.TABLE)
    out = {"input": str(E.TABLE.name)}

    # 1. L-fd = fixed spatial pattern x one city-wide multiplier per season (Phase 3 construction)
    piv = t.pivot(index="cell_id", columns="season", values=Y)
    ratio = piv.div(piv.mean(axis=1), axis=0)
    out["lfd_structure"] = {
        "season_multiplier": ratio.mean().round(4).to_dict(),
        "multiplier_sd_across_cells": float(ratio.std().max()),
        "spatial_variance_share": spatial_share(t, Y)}

    # 2. Spatial: what each feature's cell-mean map shares with L-fd and NO2
    cm = t.groupby("cell_id").mean(numeric_only=True)
    feats = ["no2", "co_norm", "hcho", "viirs_rad", "ndvi", "ndbi", "road_major_km", "road_total_km", "industrial_frac"]
    out["feature_maps"] = {f: {"spatial_share": round(spatial_share(t, f), 3),
                               "rho_cellmean_vs_Lfd": round(float(spearmanr(cm[f], cm[Y])[0]), 3),
                               "rho_cellmean_vs_no2": round(float(spearmanr(cm[f], cm.no2)[0]), 3)} for f in feats}

    # 3. What geography + NO2 leaves unexplained, and whether the tested groups track it
    p, y = E.oof(t, Y, E.GEO + ["no2"], "blocks15", "rf", False)
    d = pd.DataFrame({"cell": t.cell_id, "y": y, "p": p}).groupby("cell").mean()
    res = (d.y - d.p).reindex(cm.index)
    out["residual_after_geo_no2"] = {
        "oof_spatial_r2": E.r2(d.y.to_numpy(), d.p.to_numpy()),
        "rho_with": {f: round(float(spearmanr(res, cm[f])[0]), 3)
                     for f in ["co_norm"] + [c for c in E.ACTIVITY if cm[c].std() > 0]}}

    # 4. Block-CV temporal skill: real seasonal information, or recognising which season a row is?
    for i, s in enumerate(sorted(t.season.unique())):
        t[f"season_id_{i}"] = (t.season == s).astype(float)
    sid = [c for c in t if c.startswith("season_id_")]
    runs = {"geo+no2": E.GEO + ["no2"], "geo+no2+season_id": E.GEO + ["no2"] + sid,
            "geo+no2+blh_m": E.GEO + ["no2", "blh_m"], "geo+C": E.GEO + E.SETS["C"]}
    out["blocks15_temporal"] = {}
    for name, f in runs.items():
        p, y = E.oof(t, Y, f, "blocks15", "rf", False)
        s = E.scores(t.cell_id, y, p)
        out["blocks15_temporal"][name] = {"spatial_r2": s["spatial_r2"], "temporal_r2": s["temporal_r2"]}
        print(f"blocks15 {name:20s} spatial {s['spatial_r2']:.4f} temporal {s['temporal_r2']:+.4f}", flush=True)
    out["spatial_share_season_features"] = {f: round(spatial_share(t, f), 3) for f in ["blh_m", "ws850", "t2m_k", "hcho"]}

    # 5. H2b: season-level CO vs the L-fd multiplier, and the LOSO multipliers the model predicts
    sm = t.groupby("season").mean(numeric_only=True)
    an = t[[Y, "co_norm", "no2"]] - t.groupby("cell_id")[[Y, "co_norm", "no2"]].transform("mean")
    out["h2b"] = {"season_mean_co_norm": sm.co_norm.round(5).to_dict(),
                  "pearson_season_mean_vs_Lfd": {f: round(float(pearsonr(sm[f], sm[Y])[0]), 3)
                                                 for f in ["co_norm", "no2", "hcho", "blh_m", "ssrd_j_m2"]},
                  "within_cell_anomaly_corr_vs_Lfd": {f: round(float(an[f].corr(an[Y])), 3) for f in ["co_norm", "no2"]},
                  "loso": {}}
    for name, f in {"geo+no2": E.GEO + ["no2"], "geo+no2+co_norm": E.GEO + ["no2", "co_norm"]}.items():
        p, y = E.oof(t, Y, f, "loso", "rf", False)
        d = pd.DataFrame({"season": t.season, "y": y, "p": p})
        out["h2b"]["loso"][name] = {
            "temporal_r2": E.scores(t.cell_id, y, p)["temporal_r2"],
            "true_multiplier": (d.groupby("season").y.mean() / d.y.mean()).round(3).to_dict(),
            "predicted_multiplier": (d.groupby("season").p.mean() / d.y.mean()).round(3).to_dict()}
        print(f"LOSO {name}: {out['h2b']['loso'][name]}", flush=True)

    path = E.OUT / "null_diagnostics.json"
    path.write_text(json.dumps(out, indent=2))
    print("wrote", path)


if __name__ == "__main__":
    main()
