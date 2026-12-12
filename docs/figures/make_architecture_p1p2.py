"""
Builds docs/figures/architecture_p1p2.svg: the overall EcoTrack architecture for the work completed
(Phase 1 + Phase 2), compact: methods described in words, formulas only for the headline numbers.

Layout (methods kept separate by data type, as the guide asked):
  Image datasets → image processing  |  Numerical datasets → numerical processing
  → shared processing (steps that combine both types, incl. the Phase 2 feature table)
  → emission estimation (Phase 1) → final output.

Figma: drag the .svg onto the canvas, then ungroup. OCO-2/OCO-3 not used. Values after correction D19.

Run:  python docs/figures/make_architecture_p1p2.py
"""

from pathlib import Path

from _svgkit import box, box_h, hlink, merge, panel, path, head, rect, save, tw, txt, vlink

W, M = 2200, 30
TH = {
    "img": ("#E3F0FD", "#1E63B5"),
    "num": ("#E6F4E8", "#2E7D32"),
    "shared": ("#FFF6DA", "#B58900"),
    "p1": ("#FFEFE0", "#D9640F"),
    "out": ("#E0F4F1", "#00796B"),
    "next": ("#F2F3F5", "#6B7480"),
}

# ---------------------------------------------------------------- content
# Boxes describe each method in words; formulas only where they produce a headline number.
IMAGE = [  # dataset chips, in the order their processing boxes span them
    ("TROPOMI NO₂", ["Tropospheric NO₂ column", "~1 km, daily", "1,004 usable days"]),
    ("TROPOMI HCHO", ["Formaldehyde (VOC proxy)", "~1 km, daily"]),
    ("TROPOMI CO", ["Total CO column", "~1 km, daily", "907 usable days"]),
    ("SRTM DEM", ["Ground elevation", "30 m"]),
    ("Sentinel-2", ["Red, NIR, SWIR bands", "10–20 m, ~5-day"]),
    ("VIIRS Night Lights", ["Night-time brightness", "~500 m, monthly"]),
]
IMG_PROC = [  # (first chip, number of chips spanned, title, items)
    (0, 2, "Quality Control",
     ["Drop cloudy and low-sun pixels", "Keep days with enough clear coverage",
      "Remove rare spikes: each pixel vs its own history (IQR)"]),
    (2, 2, "CO Terrain Correction",
     ["Adjust for ground height (hills hold less air above)", "Remove regional day-to-day swings",
      "Remove fixed patterns → only the moving city plume stays"]),
    (4, 1, "Surface Indices",
     ["Cloud-free seasonal composite", "Vegetation (NDVI) and built-up (NDBI) index"]),
    (5, 1, "Night-Light Averaging",
     ["Monthly mean brightness", "Cloudy months removed", "Proxy for human activity"]),
]
NUM = [
    ("ERA5 Reanalysis", ["Wind, boundary layer, temp", "0.25°, hourly"]),
    ("EDGAR v8", ["Sector emissions + profiles", "0.1°, annual"]),
    ("ODIAC", ["Fossil CO₂ inventory", "1 km, monthly"]),
    ("OpenStreetMap", ["Roads, industrial land", "Vector"]),
]
NUM_PROC = [
    ("Wind Preparation", ["u, v wind at ~1 km height", "Matched to satellite pass", "→ speed & direction",
                          ("b", "Used to align plumes")]),
    ("Inventory Ratios", ["CO₂ : NOx by sector", "Midday → annual factor", "Comparison only"]),
    ("Unit Conversion", ["Carbon → CO₂", "Comparison only"]),
    ("Land-Use Metrics", ["Road length per cell", "Industrial share per cell"]),
]
SHARED = [
    ("Study Area & 1 km Grid", ["Highway corridor, 269 km²", "Divided into 268 cells of 1 km"]),
    ("Wind–Satellite Pairing", ["Each satellite day paired with its wind",
                                "Calm days → find source · windy days → plume analysis"]),
    ("Layers onto Cells (Phase 2)", ["Every layer resampled to the same 1 km cells",
                                     "Monthly (Sentinel-2 seasonal)"]),
    ("Feature Table (Phase 2)", ["268 cells × 40 months = 10,720 rows",
                                 "17 features: tracers, weather, activity", "Quality-checked and frozen"]),
]
EST = [
    ("Locate Source", ["Average of calm days: NO₂ piles up over its source", ("b", "Central Pune")]),
    ("Align Plumes", ["Rotate each day so the wind points one way, then average",
                      "Sum NO₂ across the plume → profile vs distance"]),
    ("EMG Model + DE Fit", ["Model: plume builds over city, decays downwind",
                            "Differential Evolution finds the best fit: NO₂ amount (a), decay distance (x₀)"]),
    ("NOx Emission", [("f", "τ = x₀ / wind ;  E(NOx) = 1.32 · a / τ"), ("b", "0.663 kg/s · lifetime 1.09 h")]),
    ("CO Sector Check", ["CO does not decay: its downwind rise gives CO emission",
                         "CO:NOx reveals the sector mix", ("b", "CO₂ : NOx ratio = 163")]),
    ("Annual Fossil CO₂", [("f", "E(CO₂) = E(NOx) × ratio ÷ F"), "F: midday view → annual average",
                           ("b", "2.79 Mt CO₂/yr")]),
]
EST_MAP = ("Spatial Map (Flux Divergence)", ["NO₂ flowing out vs in for each pixel, plus NO₂ lost → local emission",
                                             ("b", "Hotspots: Pune, Pimpri-Chinchwad · corridor ≈ 21%")])
EST_UNC = ("Uncertainty & Checks", ["Monte Carlo: calculation repeated 200,000× with varied inputs → 95% range",
                                    "Methods tested on synthetic plumes · compared with EDGAR and ODIAC"])
OUT = [
    ("NOx Emission (city)", [("b", "0.663 kg/s [0.620–0.715]"), "Lifetime 1.09 h"]),
    ("Fossil CO₂ Emission", [("b", "2.79 Mt/yr [95%: 1.79–4.36]"), "Annual mean, Pune + PCMC"]),
    ("Hotspot Map", [("b", "Corridor ≈ 21% of city"), "Central Pune, Pimpri-Chinchwad"]),
    ("Feature Table v2", [("b", "10,720 rows × 17 features"), "0 missing · frozen"]),
]
NEXT = ("Next: Phase 3", ["Phase 1 → CO₂ labels", "Phase 2 → model inputs", "ML experiments A–D"])
# ---------------------------------------------------------------- title
y = 14
tt = "EcoTrack – Overall Architecture (Phase 1 + Phase 2)"
tw_t = tw(tt, 32, True) + 80
rect(W / 2 - tw_t / 2, y, tw_t, 50, "#EDE4F7", "#333333", 1.6, 4)
txt(W / 2, y + 35, tt, 32, "700", "middle")
y += 50 + 26

# ---------------------------------------------------------------- data-type panels
PAD, G, PG, LAB, SUB = 14, 12, 30, 36, 40
n = len(IMAGE) + len(NUM)
cw = (W - 2 * M - PG - 4 * PAD - (len(IMAGE) - 1 + len(NUM) - 1) * G) / n
iw = len(IMAGE) * cw + (len(IMAGE) - 1) * G + 2 * PAD
nw = len(NUM) * cw + (len(NUM) - 1) * G + 2 * PAD
ix, nx = M, M + iw + PG
img_x = [ix + PAD + i * (cw + G) for i in range(len(IMAGE))]
num_x = [nx + PAD + i * (cw + G) for i in range(len(NUM))]


def span_w(k):
    return k * cw + (k - 1) * G


ch = max(box_h(t, it, cw) for t, it in IMAGE + NUM)
prh = max([box_h(t, it, span_w(k)) for _, k, t, it in IMG_PROC] + [box_h(t, it, cw) for t, it in NUM_PROC])
ph = LAB + ch + SUB + prh + PAD
panel(ix, y, iw, ph, "IMAGE DATASETS  →  image processing", TH["img"], "#F7FAFE")
panel(nx, y, nw, ph, "NUMERICAL DATASETS  →  numerical processing", TH["num"], "#F7FBF7")
chip_y, proc_y = y + LAB, y + LAB + ch + SUB
for x, (t, it) in zip(img_x, IMAGE):
    box(x, chip_y, cw, t, it, TH["img"], ch)
    vlink(x + cw / 2, chip_y + ch, proc_y)
for first, k, t, it in IMG_PROC:
    box(img_x[first], proc_y, span_w(k), t, it, TH["img"], prh, dash="6 4")
for x, (t, it), (pt, pit) in zip(num_x, NUM, NUM_PROC):
    box(x, chip_y, cw, t, it, TH["num"], ch)
    vlink(x + cw / 2, chip_y + ch, proc_y)
    box(x, proc_y, cw, pt, pit, TH["num"], prh, dash="6 4")
src_bottom = y + ph
y = src_bottom + 50

# ---------------------------------------------------------------- shared processing
sw = (W - 2 * M - 2 * PAD - (len(SHARED) - 1) * 16) / len(SHARED)
shh = max(box_h(t, it, sw) for t, it in SHARED)
sh_h = LAB + shh + PAD
merge([(ix + iw / 2, src_bottom), (nx + nw / 2, src_bottom)], W / 2, y)
panel(M, y, W - 2 * M, sh_h, "SHARED PROCESSING  (image + numerical combined)", TH["shared"], "#FFFCF2")
sh_x = [M + PAD + i * (sw + 16) for i in range(len(SHARED))]
for x, (t, it) in zip(sh_x, SHARED):
    box(x, y + LAB, sw, t, it, TH["shared"], shh)
shared_top, shared_bottom = y, y + sh_h
y = shared_bottom + 50

# ---------------------------------------------------------------- emission estimation (Phase 1)
CH = 70  # right-hand channel for the feature-table bypass to the output
EW = W - 2 * M - CH
CG = 34
ew = (EW - 2 * PAD - (len(EST) - 1) * CG) / len(EST)
ex = [M + PAD + i * (ew + CG) for i in range(len(EST))]
r1h = max(box_h(t, it, ew) for t, it in EST)
mw = 2 * ew + CG  # row-2 boxes each span two columns
r2h = max(box_h(*EST_MAP, mw), box_h(*EST_UNC, mw))
RG = 44
est_h = LAB + r1h + RG + r2h + PAD
vlink(M + EW / 2, shared_bottom, y)
panel(M, y, EW, est_h, "EMISSION ESTIMATION  (Phase 1 – physics-based NO₂ inversion)", TH["p1"], "#FFFBF6")
ry = y + LAB
for i, (t, it) in enumerate(EST):
    box(ex[i], ry, ew, t, it, TH["p1"], r1h)
    if i < len(EST) - 1:
        hlink(ex[i] + ew + 3, ex[i + 1] - 2, ry + r1h / 2)
ry2 = ry + r1h + RG
# map branches from NOx emission (col 3), sits under cols 2–3; uncertainty under cols 4–5
mx = ex[2]
box(mx, ry2, mw, *EST_MAP, TH["p1"], r2h)
box(ex[4], ry2, mw, *EST_UNC, TH["p1"], r2h)
vlink(ex[3] + ew / 2, ry + r1h, ry2)
vlink(ex[5] + ew / 2, ry + r1h, ry2)
est_bottom = y + est_h
y = est_bottom + 50

# ---------------------------------------------------------------- final output
ow = (W - 2 * M - 2 * PAD - len(OUT) * 16) / (len(OUT) + 1)
oh = max([box_h(t, it, ow) for t, it in OUT] + [box_h(*NEXT, ow)])
out_h = LAB + oh + PAD
vlink(M + EW / 2, est_bottom, y)
# bypass: feature table (last shared box) → right channel → output panel
fx = sh_x[-1] + sw / 2
chan_x = W - M - CH / 2
path([(fx, shared_bottom), (fx, shared_bottom + 22), (chan_x, shared_bottom + 22), (chan_x, y - 1)])
head(chan_x, y)
txt(chan_x - 8, shared_bottom + 40, "feature table", 13, "700", "end", italic=True, fill=TH["shared"][1])
panel(M, y, W - 2 * M, out_h, "FINAL OUTPUT", TH["out"], "#F5FBFA")
ox = [M + PAD + i * (ow + 16) for i in range(len(OUT) + 1)]
for x, (t, it) in zip(ox, OUT):
    box(x, y + LAB, ow, t, it, TH["out"], oh)
box(ox[-1], y + LAB, ow, *NEXT, TH["next"], oh, dash="7 5")
hlink(ox[-2] + ow + 3, ox[-1] - 2, y + LAB + oh / 2)
y += out_h + 12

# ---------------------------------------------------------------- legend
lx = M
for th, name, dash in [("img", "Image dataset", None), ("num", "Numerical dataset", None),
                       ("img", "Processing step (dashed)", "6 4"), ("shared", "Shared processing", None),
                       ("p1", "Emission estimation", None), ("out", "Output", None)]:
    rect(lx, y, 20, 20, TH[th][0], TH[th][1], 1.5, 3, dash)
    txt(lx + 27, y + 15, name, 14)
    lx += 27 + tw(name, 14) + 30
rect(lx, y, 60, 20, "#FFFFFF", "#888888", 0.8, 3)
txt(lx + 30, y + 15, "formula", 13, italic=True, anchor="middle")
txt(W - M, y + 15, "OCO-2 / OCO-3 not used · values after correction D19", 13, italic=True, anchor="end",
    fill="#555555")

save(Path(__file__).with_name("architecture_p1p2.svg"), W, y + 20 + M)
