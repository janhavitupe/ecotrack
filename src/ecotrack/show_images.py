"""
Show the image data the project is built on, for an examiner. Read-only: nothing is recomputed.

Writes six PNGs to outputs/examiner/ and prints what each array is (shape, unit, values):
  1_raw_overpasses.png   four real single-day TROPOMI NO2 images (clear, cloudy, calm, windy), with wind arrows
  2_composites.png       5-year NO2 mean, calm-day mean, CO mean, and the SRTM elevation used for the CO correction
  3_rotation.png         the same days before and after rotating them into the wind direction (the inversion's input)
  4_feature_layers.png   the 1 km input layers on the 2,894-cell grid (one season)
  5_label.png            the label (t CO2/km2/yr) the model learns, on the same grid
  6_one_day.png          only with --date: any day you name, e.g. --date 2021-01-15

Usage:
    python -m ecotrack.show_images                     # about 15 s
    python -m ecotrack.show_images --date 2021-01-15   # also plot that day
    python -m ecotrack.show_images --season 2022-23    # feature layers for another season
    python -m ecotrack.show_images --date 2021-01-15 --export   # also save that day's raw array (.asc/.csv/.npy)
"""

import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ecotrack.acquire.tropomi_cube import load_cube
from ecotrack.config import DATA_INTERIM, OUTPUTS, ROOT, load_config
from ecotrack.geometry import corridor_polygon, waypoints
from ecotrack.inversion.emg import offsets_km, rotate

OUT = OUTPUTS / "examiner"
DATA_PROCESSED = ROOT / "data" / "processed"
UMOL = 1e6  # mol/m2 -> umol/m2 for readable colour bars


def outline(ax):
    """Corridor outline and the waypoint names, on a lon/lat axis."""
    poly = corridor_polygon()
    geoms = getattr(poly, "geoms", [poly])
    for g in geoms:
        x, y = g.exterior.xy
        ax.plot(x, y, color="white", lw=1.2)
        ax.plot(x, y, color="black", lw=0.5, ls="--")
    for w in waypoints():
        ax.plot(w["lon"], w["lat"], "k^", ms=3)


def img(ax, arr, lat, lon, title, unit, vmin=None, vmax=None, cmap="viridis"):
    extent = [lon[0] - 0.005, lon[-1] + 0.005, lat[-1] - 0.005, lat[0] + 0.005]
    im = ax.imshow(arr, extent=extent, origin="upper", cmap=cmap, vmin=vmin, vmax=vmax)
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("lon (deg E)", fontsize=8)
    ax.set_ylabel("lat (deg N)", fontsize=8)
    ax.tick_params(labelsize=7)
    plt.colorbar(im, ax=ax, shrink=0.8).set_label(unit, fontsize=8)
    return im


def wind_for(times, cfg):
    met = pd.read_csv(DATA_INTERIM / "era5" / "overpass_met.csv", parse_dates=["time_utc"])
    met = met[met.cluster == "C2_pcmc"].sort_values("time_utc")
    lvl = cfg["inversion"]["wind_level"]
    met["time_utc"] = met.time_utc.astype("datetime64[ns]")
    cube = pd.DataFrame({"t": pd.DatetimeIndex(times).astype("datetime64[ns]"), "k": np.arange(len(times))})
    m = pd.merge_asof(cube.sort_values("t"), met, left_on="t", right_on="time_utc", direction="nearest",
                      tolerance=pd.Timedelta("30min")).sort_values("k").reset_index(drop=True)
    return m[f"u{lvl}"].to_numpy(), m[f"v{lvl}"].to_numpy(), lvl


def arrow(ax, u, v, lat, lon):
    if np.isfinite(u):
        ax.quiver(lon[8], lat[8], u, v, color="red", scale=25, width=0.015)


def export_day(arr, stem, lat, lon):
    """Save one day's raw array, unchanged, in formats that need no extra software:
    .asc + .prj  ESRI ASCII grid, georeferenced (drag into QGIS / ArcGIS); cloud-masked = -9999
    .csv         one row per pixel: lat, lon, value in mol/m2 (Excel)
    .npy         the NumPy array itself"""
    res = float(round(lon[1] - lon[0], 6))
    head = (f"ncols {len(lon)}\nnrows {len(lat)}\nxllcorner {lon[0] - res / 2:.6f}\n"
            f"yllcorner {lat[-1] - res / 2:.6f}\ncellsize {res}\nNODATA_value -9999\n")
    body = "\n".join(" ".join("-9999" if not np.isfinite(x) else f"{x:.6e}" for x in row) for row in arr)
    (OUT / f"{stem}.asc").write_text(head + body + "\n")
    (OUT / f"{stem}.prj").write_text(
        'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],'
        'PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]]')
    lo2, la2 = np.meshgrid(lon, lat)
    pd.DataFrame({"lat": la2.ravel(), "lon": lo2.ravel(), "value_mol_m2": arr.ravel()}).to_csv(
        OUT / f"{stem}.csv", index=False)
    np.save(OUT / f"{stem}.npy", arr)
    print(f"   exported raw {stem}: .asc/.prj (GIS), .csv (Excel), .npy  [{arr.shape}, mol/m2, NaN/-9999 = cloud]")


def describe(name, arr, unit):
    f = arr[np.isfinite(arr)]
    print(f"  {name:<28} shape {str(arr.shape):<16} unit {unit:<14} "
          f"min {f.min():.3g}  median {np.median(f):.3g}  max {f.max():.3g}  ({100 * f.size / arr.size:.0f}% valid)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="also plot this day, YYYY-MM-DD")
    ap.add_argument("--season", default="2021-22")
    ap.add_argument("--export", action="store_true",
                    help="with --date: also save that day's raw array as a georeferenced grid (.asc) and a CSV")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_config()

    print("Loading the TROPOMI cubes (raw, as downloaded from Earth Engine) ...")
    no2, times, lat, lon, frac = load_cube("no2", apply_qc=False)
    co, tco, _, _, _ = load_cube("co", apply_qc=False)
    t = pd.DatetimeIndex(times)
    u, v, lvl = wind_for(times, cfg)
    ws = np.hypot(u, v)
    valid = np.isfinite(no2).mean(axis=(1, 2))

    print("\nWhat the arrays are:")
    describe("NO2 cube (day, lat, lon)", no2, "mol/m2")
    describe("CO cube (day, lat, lon)", co, "mol/m2")
    print(f"  grid: {len(lat)} x {len(lon)} pixels of 0.01 deg (~1.1 km), "
          f"{lon[0]:.3f}-{lon[-1]:.3f} E, {lat[-1]:.3f}-{lat[0]:.3f} N")
    print(f"  NO2 days: {len(t)} ({t.min():%Y-%m-%d} to {t.max():%Y-%m-%d}); CO days: {len(tco)}")
    print(f"  1 mol/m2 of NO2 = 6.022e23 molecules over 1 m2; colour bars below are in umol/m2 (x 1e6)")

    # ---- 1. four real single days -------------------------------------------------------------------
    has = np.isfinite(ws)
    picks = {
        "clearest day": int(np.argmax(np.where(has, valid, -1))),
        "partly cloudy day": int(np.argmin(np.where(has & (valid > 0.5), np.abs(valid - 0.6), 9))),
        "calm day (wind < 2 m/s)": int(np.nanargmax(np.where(has & (ws < 2) & (valid > 0.9),
                                                            np.nanmean(no2, axis=(1, 2)), -1))),
        "windy day (6-8 m/s)": int(np.argmax(np.where(has & (ws > 6) & (ws <= 8), valid, -1))),
    }
    vmax = np.nanpercentile(no2, 99) * UMOL
    fig, axs = plt.subplots(2, 2, figsize=(11, 9))
    print("\n1) Raw single overpasses:")
    for ax, (name, k) in zip(axs.flat, picks.items()):
        img(ax, no2[k] * UMOL, lat, lon,
            f"{name}\n{t[k]:%Y-%m-%d %H:%M} UTC | {100 * valid[k]:.0f}% pixels valid | wind {ws[k]:.1f} m/s",
            "NO2 column (umol/m2)", 0, vmax)
        outline(ax)
        arrow(ax, u[k], v[k], lat, lon)
        print(f"   {name:<26} {t[k]:%Y-%m-%d}  valid {100 * valid[k]:.0f}%  wind {ws[k]:.1f} m/s")
    fig.suptitle("TROPOMI NO2, single satellite passes (white = cloud-masked; red arrow = ERA5 wind at "
                 f"{lvl} hPa; dashed = corridor)", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "1_raw_overpasses.png", dpi=130)
    plt.close(fig)

    # ---- 2. composites -----------------------------------------------------------------------------
    calm = has & (ws < 2)
    dem = np.load(DATA_INTERIM / "dem_cube_grid.npz")["elevation_m"]
    fig, axs = plt.subplots(2, 2, figsize=(11, 9))
    img(axs[0, 0], np.nanmean(no2, axis=0) * UMOL, lat, lon, f"NO2, mean of all {len(no2)} days", "umol/m2")
    img(axs[0, 1], np.nanmean(no2[calm], axis=0) * UMOL, lat, lon,
        f"NO2, mean of {calm.sum()} calm days (source location)", "umol/m2")
    img(axs[1, 0], np.nanmean(co, axis=0) * 1e3, lat, lon,
        f"CO, mean of {len(co)} days (raw; low over the hills)", "mmol/m2", cmap="magma")
    img(axs[1, 1], dem, lat, lon, "SRTM elevation (used to correct CO)", "m", cmap="terrain")
    for ax in axs.flat:
        outline(ax)
    fig.tight_layout()
    fig.savefig(OUT / "2_composites.png", dpi=130)
    plt.close(fig)
    print("\n2) Composites: averaging hundreds of noisy days reveals the Pune-PCMC hotspot.")

    # ---- 3. rotation into the wind -----------------------------------------------------------------
    src = cfg["inversion"].get("source") or {}
    lat0, lon0 = src.get("lat", 18.485), src.get("lon", 73.855)
    dx, dy = offsets_km(lat, lon, lat0, lon0)
    windy = np.where(has & (ws >= 2) & (ws <= 8))[0]
    ae = np.arange(-40, 61, 2.0)
    ce = np.arange(-20, 21, 2.0)
    s = np.zeros((len(ae) - 1, len(ce) - 1))
    c = np.zeros_like(s)
    for k in windy:
        along, across = rotate(dx, dy, u[k], v[k])
        ok = np.isfinite(no2[k])
        hs, _, _ = np.histogram2d(along[ok], across[ok], [ae, ce], weights=no2[k][ok])
        hc, _, _ = np.histogram2d(along[ok], across[ok], [ae, ce])
        s += hs
        c += hc
    rot = np.where(c > 0, s / np.maximum(c, 1), np.nan)
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6))
    img(axs[0], np.nanmean(no2[windy], axis=0) * UMOL, lat, lon,
        f"Mean of {len(windy)} windy days, NOT rotated (plume smeared)", "umol/m2")
    outline(axs[0])
    im = axs[1].imshow(rot.T * UMOL, origin="lower", extent=[ae[0], ae[-1], ce[0], ce[-1]], aspect="auto")
    axs[1].axvline(0, color="white", lw=0.8)
    axs[1].set_title("Same days, each rotated so the wind blows left -> right", fontsize=9)
    axs[1].set_xlabel("distance downwind of the source (km)", fontsize=8)
    axs[1].set_ylabel("across-wind (km)", fontsize=8)
    plt.colorbar(im, ax=axs[1], shrink=0.8).set_label("umol/m2", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "3_rotation.png", dpi=130)
    plt.close(fig)
    print(f"3) Rotation: {len(windy)} windy days lined up into one plume (input to the EMG fit).")

    # ---- 4. 1 km feature layers --------------------------------------------------------------------
    tab = pd.read_csv(DATA_PROCESSED / "model_table_v1_region.csv")
    sea = tab[tab.season == args.season]
    layers = [("no2", "NO2 (mol/m2)", "viridis"), ("co_norm", "CO, terrain-corrected (mol/m2)", "magma"),
              ("hcho", "HCHO (mol/m2)", "viridis"), ("viirs_rad", "night lights (nW/cm2/sr)", "inferno"),
              ("ndvi", "NDVI (unitless)", "Greens"), ("ndbi", "NDBI (unitless)", "Greys"),
              ("road_total_km", "roads (km per cell)", "Blues"), ("industrial_frac", "industrial (fraction)", "Reds"),
              ("t2m_k", "2 m temperature (K)", "coolwarm")]
    fig, axs = plt.subplots(3, 3, figsize=(13, 12))
    print(f"\n4) 1 km input layers, season {args.season} ({len(sea)} cells):")
    for ax, (col, lab, cm) in zip(axs.flat, layers):
        vals = sea[col]
        lo_, hi_ = np.nanpercentile(vals, [2, 98])
        sc = ax.scatter(sea.lon, sea.lat, c=vals, s=5, marker="s", cmap=cm, vmin=lo_, vmax=hi_)
        ax.set_title(lab, fontsize=9)
        ax.set_aspect(1 / np.cos(np.radians(18.5)))
        ax.tick_params(labelsize=6)
        plt.colorbar(sc, ax=ax, shrink=0.75)
        outline(ax)
        print(f"   {col:<16} {lab:<34} median {vals.median():.3g}")
    fig.suptitle(f"Feature layers on the 2,894-cell 1 km grid, season {args.season}", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "4_feature_layers.png", dpi=130)
    plt.close(fig)

    # ---- 5. the label ------------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 6.5))
    sc = ax.scatter(sea.lon, sea.lat, c=sea.label_fd, s=8, marker="s", cmap="YlOrRd",
                    vmin=0, vmax=np.nanpercentile(sea.label_fd, 99))
    plt.colorbar(sc, ax=ax, shrink=0.8).set_label("t CO2 / km2 / yr (midday rate)")
    ax.set_aspect(1 / np.cos(np.radians(18.5)))
    outline(ax)
    ax.set_title(f"Label L-fd, season {args.season}: what the model learns to predict", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "5_label.png", dpi=130)
    plt.close(fig)
    print(f"\n5) Label L-fd: median {sea.label_fd.median():.0f}, max {sea.label_fd.max():.0f} t CO2/km2/yr")

    # ---- 6. any day ---------------------------------------------------------------------------------
    if args.date:
        day = np.where(t.normalize() == pd.Timestamp(args.date))[0]
        if not len(day):
            near = t[np.argmin(np.abs(t - pd.Timestamp(args.date)))]
            print(f"\nNo usable overpass on {args.date} (cloudy or < 50% valid). Nearest: {near:%Y-%m-%d}")
        else:
            k = int(day[0])
            fig, ax = plt.subplots(figsize=(7, 6.5))
            img(ax, no2[k] * UMOL, lat, lon,
                f"{t[k]:%Y-%m-%d %H:%M} UTC | {100 * valid[k]:.0f}% valid | wind {ws[k]:.1f} m/s",
                "NO2 column (umol/m2)", 0, vmax)
            outline(ax)
            arrow(ax, u[k], v[k], lat, lon)
            fig.tight_layout()
            fig.savefig(OUT / "6_one_day.png", dpi=130)
            plt.close(fig)
            print(f"\n6) {args.date}: centre pixel {no2[k][45, 50]:.3g} mol/m2; saved 6_one_day.png")
            if args.export:
                export_day(no2[k], f"{t[k]:%Y-%m-%d}_no2", lat, lon)
                c = np.where(pd.DatetimeIndex(tco).normalize() == t[k].normalize())[0]
                if len(c):
                    export_day(co[int(c[0])], f"{t[k]:%Y-%m-%d}_co", lat, lon)

    print(f"\nSaved to {OUT}")


if __name__ == "__main__":
    main()
