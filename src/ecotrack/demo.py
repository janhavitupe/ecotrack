"""
Live demo of the core EcoTrack module: from satellite pictures to Pune's fossil CO2, in about a minute.

Runs the real Phase 1 pipeline on the real data, printing each step:
  1. load the cleaned TROPOMI NO2 pictures (QC + IQR)          5. fit the plume model (EMG, Differential Evolution)
  2. pair every picture with its wind (ERA5, <= 30 min)        6. NOx emission and lifetime
  3. find the source on calm days                              7. convert to annual fossil CO2 (CO-constrained ratio, F)
  4. rotate windy days to the wind -> line density              8. save a figure of the fit
It does one fit, plus an optional quick bootstrap (the full run, run_city, does 200 bootstrap fits and
all sensitivity variants). Results go to outputs/demo/, so the Phase 1 results are never overwritten;
the main numbers match outputs/phase1/city_fit.json.

Usage:
    python -m ecotrack.demo              # ~1 minute
    python -m ecotrack.demo --boot 20    # + a quick 95% range from 20 bootstrap refits
"""

import argparse
import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ecotrack.acquire.tropomi_cube import load_cube
from ecotrack.config import OUTPUTS, load_config
from ecotrack.inversion.emg import RotatedGrid, bin_days, emg_model, offsets_km
from ecotrack.inversion.run_city import BLUE, ORANGE, fit_subset, fit_window, locate_source, match_wind

OUT = OUTPUTS / "demo"
SECONDS_PER_YEAR = 31_557_600


def step(n, text):
    print(f"\n[{n}] {text}", flush=True)


def run(n_boot=0):
    t0 = time.time()
    cfg = load_config()
    inv = cfg["inversion"]
    OUT.mkdir(parents=True, exist_ok=True)
    print("=" * 70)
    print(" EcoTrack demo: satellite NO2 -> Pune's fossil CO2 emission")
    print("=" * 70)

    step(1, "Loading the cleaned TROPOMI NO2 pictures (cloud/sun filtered, IQR outliers removed)...")
    no2, times, lat, lon, _ = load_cube()
    print(f"    {len(times)} daily pictures, each {no2.shape[1]} x {no2.shape[2]} pixels (~1 km)")

    step(2, "Pairing every picture with the ERA5 wind at the same time (within 30 minutes)...")
    met, lvl = match_wind(times, cfg)
    ws = met[f"ws{lvl}"].to_numpy()
    has = met[f"u{lvl}"].notna().to_numpy()
    calm = has & (ws < inv["calm_max_ms"])
    windy = has & (ws >= inv["windy_min_ms"]) & (ws <= inv["windy_max_ms"])
    print(f"    calm days (< {inv['calm_max_ms']} m/s): {calm.sum()}   windy days "
          f"({inv['windy_min_ms']}-{inv['windy_max_ms']} m/s): {windy.sum()}   too windy / no wind: {(~calm & ~windy).sum()}")

    step(3, "Finding the source: where NO2 piles up on calm days...")
    lat0, lon0, _ = locate_source(no2, calm, lat, lon, inv)
    print(f"    source at {lat0:.3f} N, {lon0:.3f} E  (central Pune)")

    step(4, "Rotating every windy day so its wind points the same way, then summing across the plume...")
    grid = RotatedGrid.from_config(inv)
    dx, dy = offsets_km(lat, lon, lat0, lon0)
    sums, cnts = bin_days(no2, met[f"u{lvl}"].fillna(0).to_numpy(), met[f"v{lvl}"].fillna(0).to_numpy(), dx, dy, grid)
    print(f"    line density built from {grid.along.min():.0f} to {grid.along.max():.0f} km along the wind, "
          f"fitted up to {inv['fit_along_max_km']} km downwind")

    step(5, "Fitting the plume model (EMG) with Differential Evolution...")
    rng = np.random.default_rng(inv["de"]["seed"])
    res, L, _, fit = fit_subset(windy, sums, cnts, grid, ws, inv, "demo", n_boot=n_boot, rng=rng)
    print(f"    fit quality R2 = {fit['r2']:.3f}  (1.0 = perfect)")

    step(6, "NOx emission and NO2 lifetime:")
    e = res["emission"]
    print(f"    lifetime   tau = x0 / wind              = {e['tau_h']:.2f} hours")
    print(f"    emission   E(NOx) = 1.32 x a / tau     = {e['e_nox_kg_s']:.3f} kg/s")
    if "bootstrap" in res:
        lo, _, hi = res["bootstrap"]["e_nox_kg_s_ci95"]
        print(f"    95% range from {n_boot} bootstrap refits: {lo:.3f} - {hi:.3f} kg/s")

    step(7, "Converting NOx to annual fossil CO2:")
    ratio = json.loads((OUTPUTS / "phase1" / "co_ratio.json").read_text())["co2_nox_co_constrained"]["central"]
    ta = json.loads((OUTPUTS / "phase1" / "temporal_adjust.json").read_text())
    F = float(np.mean([ta["EDGAR profiles"]["F"], ta["flat residential month profile"]["F"]]))
    nox_kt = e["e_nox_kg_s"] * SECONDS_PER_YEAR / 1e6
    co2 = nox_kt * ratio / F / 1000
    print(f"    NOx per year: {e['e_nox_kg_s']:.3f} kg/s x 31.6 million s       = {nox_kt:.1f} thousand tonnes")
    print(f"    x CO2:NOx ratio {ratio:.0f} (constrained by TROPOMI CO)   = {nox_kt * ratio / 1000:.2f} Mt CO2/yr (midday rate)")
    print(f"    / F = {F:.2f} (midday -> annual average)          = {co2:.2f} Mt CO2/yr")
    print(f"    (full run with Monte Carlo uncertainty: 2.79 Mt/yr, 95% range 1.79-4.36; EDGAR 3.6 agrees, ODIAC 11.8 ruled out)")

    step(8, "Saving the figure...")
    m = fit_window(grid, inv)
    x = grid.along
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(x, L, "o", ms=4, color=BLUE, label="observed NO₂ (line density)")
    p = fit
    xf = np.linspace(x[m].min(), x[m].max(), 300)
    ax.plot(xf, emg_model(xf, p["a"], p["x0"], p["mu"], p["sigma"], p["b"], p.get("c", 0.0)), color=ORANGE,
            label="fitted plume model (EMG)")
    ax.axvspan(inv["fit_along_max_km"], x.max() + 2, color="#e4e3df", alpha=0.6, label="not fitted (second source)")
    ax.axvline(0, color="#52514e", lw=1, ls=":")
    ax.set_xlabel("Distance from central Pune along the wind (km); negative = upwind")
    ax.set_ylabel("NO₂ summed across the plume (mol per m)")
    ax.set_title(f"Live demo: E(NOx) = {e['e_nox_kg_s']:.3f} kg/s, lifetime {e['tau_h']:.2f} h → {co2:.2f} Mt CO₂/yr",
                 fontsize=10.5, loc="left")
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout(); fig.savefig(OUT / "demo_fit.png", dpi=170); plt.close(fig)
    print(f"    saved {OUT / 'demo_fit.png'}")
    print(f"\nDone in {time.time() - t0:.0f} s.")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--boot", type=int, default=0, help="quick bootstrap refits for a 95% range (full run: 200)")
    run(a.parse_args().boot)
