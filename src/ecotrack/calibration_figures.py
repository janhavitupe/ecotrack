"""
Figures explaining how the Phase 5 decision rule was tested and fixed (all on meaningless labels;
no real label is used for any test result).

  calibration_data.png      what the fake data looked like: the real label, the two kinds of fake
                            labels (random noise, smooth random map), and night lights real /
                            scrambled / rotated
  calibration_methods.png   every calibration test of every method: false-alarm rate and p-values
  calibration_example.png   one test opened up: the real score against its fakes, scrambled vs
                            rotated, on the same smooth fake label (recomputed here)

Inputs: outputs/phase5/*calibration*.json and outputs/phase5_calib_smooth.log (the row-shuffle run on
smooth nulls, stopped early, so it only exists as a log).

Usage:
    python -m ecotrack.calibration_figures
"""

import json
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Polygon as MplPolygon

from ecotrack.config import DATA_INTERIM, OUTPUTS
from ecotrack.experiments import HYPOTHESES, TABLE, noise_labels, perm_test, spin_maps
from ecotrack.inversion.run_city import BLUE, GRID, INK, INK2, ORANGE, SEQ, SURFACE

P5 = OUTPUTS / "phase5"
FIG = P5 / "figures"
RED, GREEN = "#e34948", "#1baf7a"


def cell_map(ax, values, rings, title, cmap=SEQ, sym=False):
    v = pd.Series(values)
    if sym:
        lim = np.nanpercentile(np.abs(v), 98)
        norm = plt.Normalize(-lim, lim)
    else:
        norm = plt.Normalize(np.nanpercentile(v, 2), np.nanpercentile(v, 98))
    for cid, val in v.items():
        ax.add_patch(MplPolygon(rings[cid], closed=True, fc=cmap(norm(val)), ec="none"))
    ax.autoscale_view(); ax.set_aspect(1 / np.cos(np.radians(18.5)))
    ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
    ax.set_title(title, fontsize=9, loc="left")


def fig_data(tab, rings):
    cm = tab.groupby("cell_id")
    real = cm.label_fd.mean()
    iid = noise_labels(tab.copy(), 1).groupby("cell_id").label_fd.mean()
    smooth = noise_labels(tab.copy(), 1, 6).groupby("cell_id").label_fd.mean()
    ntl = np.log10(cm.viirs_rad.mean().clip(lower=0.05))
    shuffled = pd.Series(np.random.default_rng(1).permutation(ntl.to_numpy()), index=ntl.index)
    mp = spin_maps(tab, 19)[4]
    rotated = pd.Series([ntl[mp[c]] for c in ntl.index], index=ntl.index)
    div = plt.get_cmap("RdBu_r")
    fig, axes = plt.subplots(2, 3, figsize=(12, 8.2))
    cell_map(axes[0, 0], real, rings, "Real answer (CO₂ label L-fd)")
    cell_map(axes[0, 1], iid, rings, "Fake answer type 1: random noise\n(salt-and-pepper)", div, sym=True)
    cell_map(axes[0, 2], smooth, rings, "Fake answer type 2: smooth random map\n(as smooth as the real answer)", div, sym=True)
    cell_map(axes[1, 0], ntl, rings, "Night lights: REAL")
    cell_map(axes[1, 1], shuffled, rings, "Night lights SCRAMBLED\n(bad fake: looks like TV static)")
    cell_map(axes[1, 2], rotated, rings, "Night lights ROTATED around Pune\n(good fake: looks real, points the wrong way)")
    fig.suptitle("The data used to test the testing method (fake answers; real features)", fontsize=12, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "calibration_data.png", dpi=170, bbox_inches="tight"); plt.close(fig)


def smooth_shuffle_log():
    rows = []
    for line in (OUTPUTS / "phase5_calib_smooth.log").read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.search(r"seed (\d+)\s+(H\w+).*?effect ([+-][\d.]+)\s+p ([\d.]+)\s+(ok|FALSE ALARM)", line)
        if m:
            rows.append({"seed": int(m[1]), "test": m[2], "p": float(m[4]), "alarm": m[5] == "FALSE ALARM"})
    return pd.DataFrame(rows)


def fig_methods():
    d12 = json.loads((P5 / "decision_rule_calibration.json").read_text())["runs"]
    shuf = json.loads((P5 / "permutation_test_calibration.json").read_text())["runs"]
    spin = json.loads((P5 / "permutation_test_calibration_smooth6km_H1_H2a_H3_H4.json").read_text())["runs"]
    seas = json.loads((P5 / "permutation_test_calibration_H2b.json").read_text())["runs"]
    sm = smooth_shuffle_log()
    tag = lambda name: name.split()[0]
    methods = [
        ("1. Compare two scores", sum(r["plain_sig"] for r in d12), len(d12), None),
        ("2. One scrambled twin", sum(r["corrected_sig"] for r in d12), len(d12), None),
        ("3. Scramble ×19 (noise)", sum(r["significant"] for r in shuf), len(shuf),
         [(tag(r["hypothesis"]), r["p_value"]) for r in shuf]),
        ("3a. Scramble ×19 (smooth)", int(sm.alarm.sum()), len(sm), list(zip(sm.test, sm.p))),
        ("4a. ROTATE ×19 (smooth)", sum(r["significant"] for r in spin), len(spin),
         [(tag(r["hypothesis"]), r["p_value"]) for r in spin]),
        ("4b. SWAP SEASONS (H2b)", sum(r["significant"] for r in seas), len(seas),
         [(tag(r["hypothesis"]), r["p_value"]) for r in seas]),
    ]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1, 1.3]})
    names = [m[0] for m in methods]
    rates = [100 * m[1] / m[2] for m in methods]
    cols = [RED if r > 10 else GREEN for r in rates]
    bars = a1.barh(names, rates, color=cols, height=0.6)
    for b, m in zip(bars, methods):
        a1.text(b.get_width() + 1.5, b.get_y() + b.get_height() / 2, f"{m[1]} of {m[2]}", va="center", fontsize=9)
    a1.axvline(5, color=INK, ls="--", lw=1); a1.text(6, 5.45, "acceptable: 5%", fontsize=8)
    a1.invert_yaxis(); a1.set_xlim(0, 100); a1.set_xlabel("False alarms on meaningless data (%)")
    a1.grid(axis="x", color=GRID); a1.spines[["top", "right"]].set_visible(False)
    a1.set_title("How often each method cried wolf", fontsize=11, loc="left")
    markers = {"H1": "o", "H2a": "s", "H2b": "D", "H3": "^", "H4": "v"}
    rng = np.random.default_rng(0)
    for i, m in enumerate(methods):
        if m[3] is None:
            continue
        for test, p in m[3]:
            a2.scatter(p, i + rng.uniform(-0.18, 0.18), marker=markers[test], s=36,
                       color=RED if p <= 0.05 else BLUE, alpha=0.85, edgecolor="white", lw=0.5)
    a2.axvline(0.05, color=RED, ls="--", lw=1); a2.text(0.065, 1.55, "p ≤ 0.05 = alarm", fontsize=8, color=RED)
    a2.set_yticks(range(len(names)), names); a2.invert_yaxis(); a2.set_xlim(-0.02, 1.05)
    a2.set_xlabel("p-value of each test (should be spread evenly 0–1 on meaningless data)")
    for t, mk in markers.items():
        a2.scatter([], [], marker=mk, color=INK2, label=t, s=30)
    a2.legend(frameon=False, fontsize=8, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.14))
    a2.grid(axis="x", color=GRID); a2.spines[["top", "right"]].set_visible(False)
    a2.set_title("Every single test (methods 1–2 had no p-values)", fontsize=11, loc="left")
    fig.tight_layout(); fig.savefig(FIG / "calibration_methods.png", dpi=170, bbox_inches="tight"); plt.close(fig)
    return methods


def fig_example(tab):
    """H4 on the smooth fake label of seed 1 (where row shuffling gave a false alarm): scrambled vs rotated fakes."""
    t = noise_labels(tab.copy(), 1, 6)
    h = dict(HYPOTHESES["H4 NO2 locates emissions in the CO label (L-co, corridor)"])
    out = {}
    for kind, perm in (("scrambled", None), ("rotated", "spin")):
        hh = dict(h); hh.pop("perm", None)
        if perm:
            hh["perm"] = perm
        r, _ = perm_test(t, hh, 19, seed=100)
        out[kind] = r
        print(f"  {kind}: real {r['observed']:.3f}, fakes {np.min(r['null_scores']):.3f}..{np.max(r['null_scores']):.3f}, p {r['p_value']:.2f}")
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.6), sharex=True)
    for ax, (kind, r) in zip(axes, out.items()):
        null = np.array(r["null_scores"])
        ax.scatter(null, np.random.default_rng(1).uniform(-0.3, 0.3, len(null)), s=40, color=INK2, alpha=0.7,
                   label=f"{len(null)} {kind} fakes")
        ax.axvline(r["observed"], color=ORANGE, lw=2.5, label="real NO₂")
        beat = int(np.sum(null < r["observed"]))
        verdict = "FALSE ALARM (real beats every fake)" if r["significant"] else "correctly: no effect"
        ax.set_title(f"{'Scrambled' if kind == 'scrambled' else 'Rotated'} fakes: real beats {beat} of {len(null)} → p = {r['p_value']:.2f}\n{verdict}",
                     fontsize=10, loc="left", color=RED if r["significant"] else GREEN)
        ax.set_yticks([]); ax.set_xlabel("Prediction skill on held-out corridor cells (R² of cell means)")
        ax.spines[["top", "right", "left"]].set_visible(False); ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("One test opened up: does NO₂ help predict a MEANINGLESS smooth map? (true answer: no)",
                 fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(FIG / "calibration_example.png", dpi=170, bbox_inches="tight"); plt.close(fig)
    return out


def run():
    FIG.mkdir(parents=True, exist_ok=True)
    tab = pd.read_csv(TABLE)
    geo = json.loads((DATA_INTERIM / "grid_region" / "cells.geojson").read_text())
    rings = {f["properties"]["cell_id"]: np.array(f["geometry"]["coordinates"][0]) for f in geo["features"]}
    fig_data(tab, rings)
    methods = fig_methods()
    for m in methods:
        print(f"  {m[0].replace(chr(10), ' '):40s} {m[1]} of {m[2]}")
    ex = fig_example(tab)
    (P5 / "calibration_example.json").write_text(json.dumps(ex, indent=2, default=float))
    print(f"Saved {FIG}/calibration_*.png")


if __name__ == "__main__":
    run()
