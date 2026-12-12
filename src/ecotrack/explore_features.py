"""Exploratory feature check (post-freeze; NOT part of the Phase 5 primary tests).

Question: does *processed* CO, or activity layers smoothed to the label's ~5 km scale, carry
information that raw `co_norm` and the 1 km layers did not? Criteria were written to the research
log (2026-12-12) before this was run:
  spatial pass   |rho| with the geography + NO2 out-of-fold leftover (L-fd cell means) >= 0.27
                 (best-case gain rho^2 x leftover >= ~0.003, about 2 null SD of H1/H2a)
  temporal pass  season means vs the L-fd season multipliers r >= +0.7, within-cell anomaly corr > 0

Candidates (all per cell x season on the D22 regional grid, sampled at cell centres):
  dco            terrain-normalised CO minus each overpass's scene median (removes the day's regional
                 background), season mean, ~5 km smoothed
  co_fd_season   per-season CO flux divergence (the L-co method, run on one season's overpasses)
  co_fd_multi    multi-year CO flux divergence (= the L-co share pattern; static)
  co_no2_slope   per-pixel regression slope of dCO on dNO2 across overpasses within the season
                 (enhancement ratio: CO emitted per unit NOx; a combustion-type indicator), smoothed
  viirs/roads/industrial at 3 and 5 km  box-smoothed over the 1 km cell grid

    $env:ECOTRACK_GRID="region"; python -m ecotrack.explore_features
Outputs: data/processed/feature_extra_v3_region.csv, outputs/exploratory/feature_check.json
"""
import json
import os

import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter
from scipy.stats import pearsonr, spearmanr

os.environ.setdefault("ECOTRACK_GRID", "region")

from ecotrack import experiments as E  # noqa: E402
from ecotrack.acquire.tropomi_cube import load_cube  # noqa: E402
from ecotrack.config import OUTPUTS, ROOT, load_config  # noqa: E402
from ecotrack.grid import load_cells  # noqa: E402
from ecotrack.inversion.run_co_ratio import SCALE_HEIGHT_KM, prepare_co  # noqa: E402
from ecotrack.inversion.run_seasonal import season_of  # noqa: E402
from ecotrack.labels import co_inputs, co_map, sample_cells  # noqa: E402

OUT = OUTPUTS / "exploratory"
EXTRA_CSV = ROOT / "data" / "processed" / "feature_extra_v3_region.csv"
K = 5                      # ~5 km smoothing, as for the labels (phase3.smoothing_px)
SPATIAL_PASS, TEMPORAL_PASS = 0.27, 0.70
MIN_PAIRS = 10


def nan_smooth(a, k):
    """Box mean that ignores NaNs (normalised convolution)."""
    ok = np.isfinite(a)
    num = uniform_filter(np.where(ok, a, 0.0), size=k)
    den = uniform_filter(ok.astype(float), size=k)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0.2, num / den, np.nan)


def scene_anomaly(cube):
    """Subtract each overpass's scene median: removes the day's regional background."""
    return cube - np.nanmedian(cube.reshape(len(cube), -1), axis=1)[:, None, None]


def co_candidates(cells):
    cfg = load_config()
    co, t_co, lat, lon, z = prepare_co(cfg)
    dco = scene_anomaly(co / np.exp(-z / (SCALE_HEIGHT_KM * 1000))[None])
    no2, t_no2, *_ = load_cube("no2")
    dno2 = scene_anomaly(no2)
    s_co = season_of(pd.DatetimeIndex(t_co))
    # pair CO and NO2 overpasses with the same timestamp
    idx_no2 = pd.Series(np.arange(len(t_no2)), index=pd.DatetimeIndex(t_no2))
    common = pd.DatetimeIndex(t_co).isin(idx_no2.index)
    i_co = np.flatnonzero(common)
    i_no2 = idx_no2.loc[pd.DatetimeIndex(t_co)[common]].to_numpy()
    dc = co_inputs(cfg)  # flux-divergence inputs exactly as for L-co
    rows, meta = [], {}
    for s in sorted(set(s_co)):
        sel = np.asarray(s_co == s)
        f_dco = nan_smooth(np.nanmean(dco[sel], axis=0), K)
        # enhancement-ratio slope per pixel, from paired overpasses of this season
        ps = sel[i_co]
        a, b = dco[i_co[ps]], dno2[i_no2[ps]]
        ok = np.isfinite(a) & np.isfinite(b)
        n = ok.sum(0)
        a0, b0 = np.where(ok, a, 0.0), np.where(ok, b, 0.0)
        with np.errstate(invalid="ignore", divide="ignore"):
            ma, mb = a0.sum(0) / n, b0.sum(0) / n
            cov = (np.where(ok, (a - ma) * (b - mb), 0.0)).sum(0) / n
            var = (np.where(ok, (b - mb) ** 2, 0.0)).sum(0) / n
            slope = np.where(n >= MIN_PAIRS, cov / var, np.nan)
        f_slope = nan_smooth(slope, K)
        fd_sel = np.asarray(dc["seasons"] == s)
        f_fd = uniform_filter(np.nan_to_num(co_map(dc, sel=fd_sel)), size=K)
        meta[s] = {"n_co_overpasses": int(sel.sum()), "n_paired": int(ps.sum()), "n_fd_overpasses": int(fd_sel.sum())}
        rows.append(pd.DataFrame({"cell_id": cells.cell_id, "season": s,
                                  "dco": sample_cells(f_dco, lat, lon, cells),
                                  "co_no2_slope": sample_cells(f_slope, lat, lon, cells),
                                  "co_fd_season": sample_cells(f_fd, lat, lon, cells)}))
    out = pd.concat(rows, ignore_index=True)
    multi = uniform_filter(np.nan_to_num(co_map(dc)), size=K)
    out = out.merge(pd.DataFrame({"cell_id": cells.cell_id, "co_fd_multi": sample_cells(multi, lat, lon, cells)}), on="cell_id")
    return out, meta


def smoothed_activity(t):
    """Box-smooth static activity layers over the 1 km cell grid at 3 and 5 km."""
    c = t.groupby("cell_id")[["x_utm", "y_utm", "viirs_rad", "road_total_km", "road_major_km", "industrial_frac"]].mean()
    ix = np.round((c.x_utm - c.x_utm.min()) / 1000).astype(int).to_numpy()
    iy = np.round((c.y_utm - c.y_utm.min()) / 1000).astype(int).to_numpy()
    out = pd.DataFrame(index=c.index)
    for f in ["viirs_rad", "road_total_km", "road_major_km", "industrial_frac"]:
        r = np.full((iy.max() + 1, ix.max() + 1), np.nan)
        r[iy, ix] = c[f].to_numpy()
        for k in (3, 5):
            out[f"{f}_{k}km"] = nan_smooth(r, k)[iy, ix]
    return out.reset_index()


def leftover(t, label, rows_mask=None):
    """Cell-mean out-of-fold leftover of geography + NO2 (RF, 15 km blocks) and its share of variance."""
    p, y = E.oof(t, label, E.GEO + ["no2"], "blocks15", "rf", False)
    d = pd.DataFrame({"cell": t.cell_id, "y": y, "p": p}).groupby("cell").mean()
    if rows_mask is not None:
        d = d.loc[d.index.isin(t.loc[rows_mask, "cell_id"])]
    r2 = E.r2(d.y.to_numpy(), d.p.to_numpy())
    return d.y - d.p, r2


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(E.TABLE)
    cells = load_cells()
    co, meta = co_candidates(cells)
    act = smoothed_activity(t)
    extra = co.merge(act, on="cell_id", how="left")
    extra.to_csv(EXTRA_CSV, index=False)
    t = t.merge(extra, on=["cell_id", "season"], how="left")

    res_fd, r2_fd = leftover(t, "label_fd")
    res_co, r2_co = leftover(t, "label_co", t.in_corridor.astype(bool))
    left_share = 1 - r2_fd
    cm = t.groupby("cell_id").mean(numeric_only=True)
    sm = t.groupby("season").mean(numeric_only=True)

    co_cols = ["co_norm", "dco", "co_fd_season", "co_fd_multi", "co_no2_slope"]
    act_cols = [c for c in extra.columns if c.endswith("km") and not c.startswith("co")]
    act_cols = ["viirs_rad", "road_total_km", "road_major_km", "industrial_frac"] + act_cols
    report = {"note": "exploratory, post-freeze; criteria in research_log 2026-12-12",
              "criteria": {"spatial_abs_rho_min": SPATIAL_PASS, "temporal_season_r_min": TEMPORAL_PASS},
              "leftover_geo_no2": {"label_fd_oof_spatial_r2": r2_fd, "label_fd_leftover_share": left_share,
                                   "label_co_corridor_oof_spatial_r2": r2_co},
              "overpasses": meta, "features": {}}
    for f in co_cols + act_cols:
        v = t[f]
        sp_share = float(t.groupby("cell_id")[f].transform("mean").var() / v.var()) if v.var() > 0 else None
        rho_fd = float(spearmanr(res_fd, cm.loc[res_fd.index, f], nan_policy="omit")[0])
        rho_co = float(spearmanr(res_co, cm.loc[res_co.index, f], nan_policy="omit")[0])
        r = {"spatial_share": sp_share,
             "rho_vs_no2_map": float(spearmanr(cm[f], cm.no2, nan_policy="omit")[0]),
             "rho_vs_Lfd_leftover": rho_fd, "best_case_gain_Lfd": rho_fd ** 2 * left_share,
             "rho_vs_Lco_leftover_corridor": rho_co,
             "spatial_pass": abs(rho_fd) >= SPATIAL_PASS}
        if f in co_cols and sm[f].std() > 0 and f != "co_fd_multi":
            an = t[["label_fd", f]] - t.groupby("cell_id")[["label_fd", f]].transform("mean")
            r["season_means"] = sm[f].to_dict()
            r["season_r_vs_Lfd"] = float(pearsonr(sm[f], sm.label_fd)[0])
            r["anomaly_corr_vs_Lfd"] = float(an[f].corr(an.label_fd))
            r["temporal_pass"] = r["season_r_vs_Lfd"] >= TEMPORAL_PASS and r["anomaly_corr_vs_Lfd"] > 0
        report["features"][f] = r
        print(f"{f:22s} spatial {sp_share if sp_share is None else round(sp_share, 3)!s:6s} "
              f"rho(no2) {r['rho_vs_no2_map']:+.3f}  rho(Lfd left) {rho_fd:+.3f}  gain {r['best_case_gain_Lfd']:.4f}  "
              f"rho(Lco left, corr) {rho_co:+.3f}" + (f"  season r {r['season_r_vs_Lfd']:+.3f} anom {r['anomaly_corr_vs_Lfd']:+.3f}"
                                                     if "season_r_vs_Lfd" in r else ""), flush=True)
    (OUT / "feature_check.json").write_text(json.dumps(report, indent=2, default=float))
    print("leftover: L-fd OOF spatial R2", round(r2_fd, 4), " L-co corridor", round(r2_co, 4))
    print("wrote", EXTRA_CSV, "and", OUT / "feature_check.json")


if __name__ == "__main__":
    main()
