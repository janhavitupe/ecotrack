"""
Builds docs/figures/methodology_tree.svg: EcoTrack methodology as a branching tree.

Datasets (root) → Image / Numerical branches → one node per dataset → its processing (with formulas)
→ merge into data preparation → branch into physics emission estimation (Phase 1) and feature
engineering (Phase 2) → merge into labels → ML ablation (A/B/C/D branches) → validation → outputs.

Plain SVG (rects, text, paths only) so it imports into Figma as editable layers. OCO-2/OCO-3 left out.
Numbers are the current (post-D19) values from docs/findings.md.

Run:  python docs/figures/make_methodology_tree.py
"""

from pathlib import Path
from xml.sax.saxutils import escape

SERIF = "Times New Roman, Times, Georgia, serif"
W = 2400
M = 30
INK = "#111111"
LINE = "#333333"

# theme: (pastel fill, stroke / solid header colour)
T = {
    "root": ("#EDE4F7", "#4A2C82"),
    "img": ("#E3F0FD", "#1E63B5"),
    "num": ("#E6F4E8", "#2E7D32"),
    "prep": ("#FFF6DA", "#B58900"),
    "p1": ("#FFEFE0", "#D9640F"),
    "p2": ("#F3E5F5", "#7B3FA0"),
    "lab": ("#FCE4EC", "#C2185B"),
    "ml": ("#E8EDF3", "#3D4A5C"),
    "out": ("#E0F4F1", "#00796B"),
}

out = []
BF, FF, TF = 13.5, 13, 15.5
LH = 17


def tw(s, fs, bold=False):
    return len(s) * fs * (0.50 if bold else 0.46)


def wrap(s, width, fs, bold=False):
    lines, cur = [], ""
    for word in s.split(" "):
        t = word if not cur else cur + " " + word
        if tw(t, fs, bold) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


def rect(x, y, w, h, fill, stroke="none", sw=1.4, r=4, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def txt(x, y, s, fs, weight="400", anchor="start", italic=False, fill=INK):
    it = ' font-style="italic"' if italic else ""
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{SERIF}" font-size="{fs}" font-weight="{weight}" '
               f'fill="{fill}" text-anchor="{anchor}"{it}>{escape(s)}</text>')


def head(x, y, direction="down"):
    if direction == "down":
        pts = f"{x - 5.5:.1f},{y - 10:.1f} {x + 5.5:.1f},{y - 10:.1f} {x:.1f},{y:.1f}"
    else:  # right
        pts = f"{x - 10:.1f},{y - 5.5:.1f} {x - 10:.1f},{y + 5.5:.1f} {x:.1f},{y:.1f}"
    out.append(f'<polygon points="{pts}" fill="{LINE}"/>')


def path(pts, sw=1.8):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    out.append(f'<path d="{d}" stroke="{LINE}" stroke-width="{sw}" fill="none" stroke-linejoin="round"/>')


def branch(px, py, children, bus_y=None, arrow=True):
    """Tree connector: parent bottom-centre (px, py) to each child top-centre (cx, cy)."""
    top = min(cy for _, cy in children)
    bus_y = bus_y if bus_y is not None else (py + top) / 2
    path([(px, py), (px, bus_y)])
    xs = [cx for cx, _ in children] + [px]
    path([(min(xs), bus_y), (max(xs), bus_y)])
    for cx, cy in children:
        path([(cx, bus_y), (cx, cy - (1 if arrow else 0))])
        if arrow:
            head(cx, cy)


def merge(parents, cx, cy, bus_y=None):
    """Inverse tree: several parent bottoms join a bus, which drops into one child top."""
    bus_y = bus_y if bus_y is not None else (max(py for _, py in parents) + cy) / 2
    for px, py in parents:
        path([(px, py), (px, bus_y)])
    xs = [px for px, _ in parents] + [cx]
    path([(min(xs), bus_y), (max(xs), bus_y)])
    path([(cx, bus_y), (cx, cy - 1)])
    head(cx, cy)


def vlink(x, y1, y2):
    path([(x, y1), (x, y2 - 1)])
    head(x, y2)


def hlink(x1, x2, y):
    path([(x1, y), (x2 - 1, y)])
    head(x2, y, "right")


# ---------------------------------------------------------------- boxes
# items: "bullet" | ("f", formula) | ("b", bold bullet) | ("t", centred plain line)

def lines_of(title, items, w, solid):
    ls = [("title", l) for l in wrap(title, w - 16, TF + (2 if solid else 0), True)]
    for it in items:
        if isinstance(it, tuple):
            kind, s = it
            if kind == "f":
                ls += [("f", l) for l in wrap(s, w - 34, FF)]
            elif kind == "t":
                ls += [("t", l) for l in wrap(s, w - 20, BF)]
            else:
                b = wrap(s, w - 32, BF, True)
                ls += [("bb0", b[0])] + [("bb", l) for l in b[1:]]
        else:
            b = wrap(it, w - 32, BF)
            ls += [("b0", b[0])] + [("b", l) for l in b[1:]]
    return ls


def box_h(title, items, w, solid=False):
    ls = lines_of(title, items, w, solid)
    nt = sum(1 for k, _ in ls if k == "title")
    nfb = sum(1 for i, (k, _) in enumerate(ls) if k == "f" and (i == 0 or ls[i - 1][0] != "f"))
    body = len(ls) - nt
    return 10 + nt * (21 if solid else 19) + (6 if body else 0) + body * LH + nfb * 8 + 8


def box(x, y, w, title, items, theme, h=None, solid=False, dash=None):
    fill, stroke = T[theme]
    h = h or box_h(title, items, w, solid)
    rect(x, y, w, h, stroke if solid else fill, stroke, 1.5, 5, dash)
    ink = "#FFFFFF" if solid else INK
    ls = lines_of(title, items, w, solid)
    cy, i = y + 10, 0
    while i < len(ls):
        k, s = ls[i]
        if k == "title":
            txt(x + w / 2, cy + 15, s, TF + (2 if solid else 0), "700", "middle", fill=ink)
            cy += 21 if solid else 19
            if i + 1 < len(ls) and ls[i + 1][0] != "title":
                cy += 6
            i += 1
        elif k == "f":
            j = i
            while j < len(ls) and ls[j][0] == "f":
                j += 1
            n = j - i
            rect(x + 10, cy + 1, w - 20, n * LH + 6, "#FFFFFF", stroke, 0.8, 3)
            for m in range(n):
                txt(x + w / 2, cy + 16 + m * LH, ls[i + m][1], FF, "400", "middle", italic=True)
            cy += n * LH + 8
            i = j
        elif k == "t":
            txt(x + w / 2, cy + 13, s, BF, "400", "middle", italic=solid, fill=ink)
            cy += LH
            i += 1
        else:
            if k.endswith("0"):
                txt(x + 13, cy + 13, "•", BF, "700", fill=ink)
            txt(x + 25, cy + 13, s, BF, "700" if k.startswith("bb") else "400", fill=ink)
            cy += LH
            i += 1
    return h


# ---------------------------------------------------------------- content
IMAGE = [  # (leaf title, leaf items, processing items)
    ("TROPOMI NO₂",
     ["Sentinel-5P L3 (GEE)", "Tropospheric NO₂ column, mol/m²", "3.5×5.5 km → 0.01°, daily 13:30",
      "1,004 usable overpasses"],
     ["Cloud fraction ≤ 0.3, SZA ≤ 70°", "Overpass kept if ≥ 50% valid", "Fixed 0.01° cube (90 × 95)",
      ("f", "IQR = Q3 − Q1"), ("f", "drop x < Q1 − 3·IQR"), ("f", "drop x > Q3 + 3·IQR")]),
    ("TROPOMI CO",
     ["Sentinel-5P L3 (GEE)", "Total CO column, mol/m²", "~5.5×7 km → 0.01°, daily", "907 usable overpasses"],
     ["SZA ≤ 70°, ≥ 50% valid", ("f", "V′ = V_CO / exp(−z / 8.4 km)"), "Remove daily median",
      "Remove per-pixel long-term mean"]),
    ("TROPOMI HCHO",
     ["Sentinel-5P L3 (GEE)", "Formaldehyde column (VOC / chemistry proxy)", "0.01°, daily"],
     ["Cloud ≤ 0.3, SZA ≤ 70°", "Monthly mean per 1 km cell"]),
    ("VIIRS Night Lights",
     ["NOAA DNB monthly composite", "Radiance avg_rad, nW/cm²/sr", "~500 m, monthly"],
     ["Mask months with no cloud-free nights (cf_cvg = 0)", "Monthly mean per cell"]),
    ("Sentinel-2",
     ["Surface reflectance (GEE)", "B4 red, B8 NIR, B11 SWIR", "10–20 m, ~5-day revisit"],
     ["Scene cloud < 60%", "SCL mask keeps classes 4–7", "Seasonal median composite",
      ("f", "NDVI = (B8 − B4) / (B8 + B4)"), ("f", "NDBI = (B11 − B8) / (B11 + B8)")]),
    ("SRTM DEM",
     ["NASA Shuttle Radar Topography", "Elevation z, m", "30 m"],
     ["Averaged to 0.01° grid", "Smoothed to ~5 km CO pixel", "Gives z for CO terrain correction"]),
]
NUM = [
    ("ERA5 Reanalysis",
     ["ECMWF hourly (GEE)", "u, v wind (10 m, 100 m, 850 hPa)", "BLH, 2 m temp, solar radiation",
      "0.25° (~28 km), hourly"],
     ["Nearest hour to overpass (≤ 30 min)", ("f", "ws = √(u² + v²)"), ("f", "θ = atan2(v, u)"),
      "Monthly vector-mean direction"]),
    ("EDGAR v8",
     ["EC-JRC emission inventory", "NOx, CO, fossil CO₂ by sector", "+ hourly / weekly / monthly profiles",
      "0.1° (~11 km), annual"],
     ["Clip to Pune; area-weight within 25 km", ("f", "R = CO₂ / NOx = 172"),
      ("f", "F = Σ s · f_h · f_w · f_m"), "Prior & comparison only"]),
    ("ODIAC",
     ["NIES / NASA GHG Center", "Fossil CO₂, tonnes carbon", "1 km, monthly"],
     [("f", "CO₂ = C × 44 / 12"), "Server-side crop to Pune box", "Comparison only (never truth)"]),
    ("OSM + GRIP4",
     ["Geofabrik .osm.pbf · GRIP4 (GEE)", "Roads, industrial land, places", "Vector"],
     ["MD5 check, pyosmium parse", "Road km per cell (major / mid / minor)",
      ("f", "ind_frac = A_ind / A_cell"), "GRIP4 kept as cross-check"]),
]

P1_ROW1 = [
    ("Identify Source", ["Calm days (ws < 2 m/s) composite", "3×3 smoothed maximum",
                         ("b", "Central Pune 18.485°N, 73.855°E")]),
    ("Rotate Plumes to Wind", ["Windy days 2–8 m/s, 850 hPa wind", ("f", "along = dx·cosθ + dy·sinθ"),
                               ("f", "across = −dx·sinθ + dy·cosθ")]),
    ("Line-Density Profile", ["Integrate across the plume (±20 km)", ("f", "L(x) = Σ V(x, y) · Δy  [mol/m]")]),
    ("EMG Model + DE Fit", [("f", "L(x) = a · f(x; x₀, μ, σ) + B + c·x"),
                            ("f", "f = (1/2x₀)·e^(μ/x₀ + σ²/2x₀² − x/x₀)·erfc(…)"),
                            "Differential Evolution: NP 300, F 0.5–1, CR 0.7; fit ≤ 45 km"]),
]
P1_ROW2 = [
    ("Lifetime & NOx Emission", [("f", "τ = x₀ / w̄"), ("f", "E(NO₂) = a / τ ;  E(NOx) = 1.32 · E(NO₂)"),
                                 ("b", "0.663 kg/s, τ = 1.09 h"), "Bootstrap 200× → 95% CI"]),
    ("CO Sector Constraint", [("f", "E(CO) = ΔL_step / ⟨1/w⟩"), "CO:NOx = 16.7 → sector mix",
                              ("b", "CO₂:NOx ratio R = 163")]),
    ("NOx → Annual CO₂", [("f", "E(CO₂) = E(NOx) · R"), ("f", "annual = midday / F ,  F ≈ 1.23"),
                          ("b", "2.79 Mt CO₂/yr")]),
    ("Spatial Map (Flux Divergence)", [("f", "E = 1.32 · [ ∇·(V·w) + (V − V_bg) / τ ]"),
                                       "Hotspots: central Pune, Pimpri-Chinchwad", ("b", "Corridor share ≈ 21%")]),
]
P1_RESULT = ("Uncertainty & Checks",
             [("f", "σ_total = √( Σ σᵢ² )   ·   Monte Carlo, 200,000 lognormal draws"),
              "Synthetic plume tests: EMG +11–12%, flux divergence −4%, CO step −1.4%",
              "Inventory comparison (25 km): EDGAR 3.63 Mt/yr, ODIAC 11.8 Mt/yr",
              ("b", "City fossil CO₂ = 2.79 Mt/yr [95%: 1.79–4.36]")])

P2 = [
    ("Map Layers onto 1 km Cells", ["GEE reduceRegions(mean): VIIRS, HCHO, Sentinel-2",
                                    "NO₂ / CO cubes: bilinear at cell centre", "ERA5 sampled at 1 km",
                                    "Roads: km per class · industry: area fraction"]),
    ("Feature Table v2", ["268 cells × 40 months = 10,720 rows", ("b", "17 features:"),
                          "Tracers: NO₂, CO, HCHO", "Weather: ws850, wd850, BLH, frac_ese, T2m, SSRD",
                          "Activity: VIIRS, NDVI, NDBI, roads ×4, industrial_frac",
                          "EDGAR / ODIAC as reference columns only"]),
    ("Quality Assurance", ["Missing-data audit (0 missing)", "Histograms, spot checks",
                           "Spearman correlation, spatial-variance share", "SHA-256 freeze"]),
]

# ---------------------------------------------------------------- layout
y = 14
tt = "EcoTrack – Datasets & Methodology"
tw_t = tw(tt, 34, True) + 90
rect(W / 2 - tw_t / 2, y, tw_t, 52, T["root"][0], "#333333", 1.6, 4)
txt(W / 2, y + 37, tt, 34, "700", "middle")
y += 52 + 26

# root
rw = 560
rh = box(W / 2 - rw / 2, y, rw, "Datasets", [("t", "Pune corridor · Oct–May 2019–2024 · 269 km² · 268 × 1 km cells")],
         "root", solid=True)
root_bottom = y + rh
y = root_bottom + 46

# leaf column positions
G, GG = 16, 48
n_img, n_num = len(IMAGE), len(NUM)
lw = (W - 2 * M - (n_img + n_num - 2) * G - GG) / (n_img + n_num)
xs = [M + i * (lw + G) for i in range(n_img)]
xs += [M + n_img * (lw + G) - G + GG + i * (lw + G) for i in range(n_num)]
img_cx = (xs[0] + xs[n_img - 1] + lw) / 2
num_cx = (xs[n_img] + xs[-1] + lw) / 2

# level 1: image / numerical
gw = 440
gh = max(box_h("Image Datasets", [("t", "x")], gw, True), 0)
box(img_cx - gw / 2, y, gw, "Image Datasets", [("t", "Satellite rasters (6)")], "img", gh, solid=True)
box(num_cx - gw / 2, y, gw, "Numerical Datasets", [("t", "Reanalysis, inventories, vector maps (4)")], "num", gh,
    solid=True)
branch(W / 2, root_bottom, [(img_cx, y), (num_cx, y)])
l1_bottom = y + gh
y = l1_bottom + 46

# level 2: dataset leaves
DATA = [(t, a, p, "img") for t, a, p in IMAGE] + [(t, a, p, "num") for t, a, p in NUM]
leaf_h = max(box_h(t, a, lw) for t, a, _, _ in DATA)
for x, (t, a, _, th) in zip(xs, DATA):
    box(x, y, lw, t, a, th, leaf_h)
branch(img_cx, l1_bottom, [(x + lw / 2, y) for x in xs[:n_img]])
branch(num_cx, l1_bottom, [(x + lw / 2, y) for x in xs[n_img:]])
leaf_bottom = y + leaf_h
y = leaf_bottom + 34

# level 3: processing per dataset
proc_h = max(box_h("Processing", p, lw) for _, _, p, _ in DATA)
for x, (_, _, p, th) in zip(xs, DATA):
    box(x, y, lw, "Processing", p, th, proc_h, dash="6 4")
    vlink(x + lw / 2, leaf_bottom, y)
proc_bottom = y + proc_h
y = proc_bottom + 60

# level 4: data preparation (merge)
pw = 1240
prep_items = ["Common study area: Old Pune–Mumbai highway + 3.5 km buffer + Talegaon MIDC = 269 km², 3 clusters",
              "1 km UTM 43N grid; cell kept if ≥ 50% inside corridor → 268 cells",
              "All layers time-matched to the TROPOMI overpass (~13:30 LT), Oct–May only (monsoon excluded)"]
ph = box(W / 2 - pw / 2, y, pw, "Data Preparation & Harmonisation", prep_items, "prep")
merge([(x + lw / 2, proc_bottom) for x in xs], W / 2, y)
prep_bottom = y + ph
y = prep_bottom + 50

# level 5: two branches
LX0, LW_ = M, 1590
RX0 = M + LW_ + 50
RW_ = W - M - RX0
hw = 520
h1 = box(LX0 + LW_ / 2 - hw / 2, y, hw, "Emission Estimation (Phase 1)", [("t", "Physics-based NO₂ inversion")], "p1",
         solid=True)
box(RX0 + RW_ / 2 - min(hw, RW_) / 2, y, min(hw, RW_), "Feature Engineering (Phase 2)",
    [("t", "Multi-source 1 km feature table")], "p2", h1, solid=True)
branch(W / 2, prep_bottom, [(LX0 + LW_ / 2, y), (RX0 + RW_ / 2, y)])
l5_bottom = y + h1
y = l5_bottom + 46

# phase 1 chain: two rows of 4, snake
cg = 44
cw = (LW_ - 3 * cg) / 4
r1h = max(box_h(t, it, cw) for t, it in P1_ROW1)
r2h = max(box_h(t, it, cw) for t, it in P1_ROW2)
cx = [LX0 + i * (cw + cg) for i in range(4)]
for i, (t, it) in enumerate(P1_ROW1):
    box(cx[i], y, cw, t, it, "p1", r1h)
    if i < 3:
        hlink(cx[i] + cw + 4, cx[i + 1] - 3, y + r1h / 2)
path([(LX0 + LW_ / 2, l5_bottom), (LX0 + LW_ / 2, l5_bottom + 23), (cx[0] + cw / 2, l5_bottom + 23),
      (cx[0] + cw / 2, y - 1)])
head(cx[0] + cw / 2, y)
y2 = y + r1h + 46
path([(cx[3] + cw / 2, y + r1h), (cx[3] + cw / 2, y + r1h + 23), (cx[0] + cw / 2, y + r1h + 23),
      (cx[0] + cw / 2, y2 - 1)])
head(cx[0] + cw / 2, y2)
for i, (t, it) in enumerate(P1_ROW2):
    box(cx[i], y2, cw, t, it, "p1", r2h)
    if i < 3:
        hlink(cx[i] + cw + 4, cx[i + 1] - 3, y2 + r2h / 2)
y3 = y2 + r2h + 46
resw = LW_ * 0.72
res_h = box(LX0 + LW_ / 2 - resw / 2, y3, resw, *P1_RESULT, "p1")
merge([(c + cw / 2, y2 + r2h) for c in cx], LX0 + LW_ / 2, y3)
left_bottom = y3 + res_h

# phase 2 chain: vertical
ry = l5_bottom + 46
vlink(RX0 + RW_ / 2, l5_bottom, ry)
p2_bottoms = []
for k, (t, it) in enumerate(P2):
    hh = box(RX0, ry, RW_, t, it, "p2")
    if k < len(P2) - 1:
        vlink(RX0 + RW_ / 2, ry + hh, ry + hh + 40)
        ry += hh + 40
    else:
        ry += hh
right_bottom = ry

# level 6: labels (merge)
y = max(left_bottom, right_bottom) + 64
lw6 = 760
lab_items = [("f", "y(cell, season) = E(NOx)(season) · R · FD_share(cell)"),
             "Primary label L-fd (flux-divergence shares) · second label L-co (CO-based shares)",
             "Circularity rule: a label's construction inputs are removed from the features",
             "5 seasons × 268 cells = 1,340 labelled samples"]
lab_h = box(W / 2 - lw6 / 2, y, lw6, "CO₂ Label Construction (Phase 3)", lab_items, "lab")
merge([(LX0 + LW_ / 2, left_bottom), (RX0 + RW_ / 2, right_bottom)], W / 2, y)
y += lab_h + 46

# level 7: ML node → A/B/C/D
ml_h = box(W / 2 - lw6 / 2, y, lw6, "Machine Learning & Ablation (Phases 4–6)",
           [("t", "XGBoost / Random Forest · standardised features · spatial-block splits")], "ml", solid=True)
vlink(W / 2, y - 46, y)
ml_bottom = y + ml_h
y = ml_bottom + 46
EXP = [("Experiment A", ["TROPOMI NO₂ only", "(construction baseline)"]),
       ("Experiment B", ["A + TROPOMI CO + HCHO", "(second tracers)*"]),
       ("Experiment C", ["B + meteorology", "(wind, BLH, T2m, SSRD)"]),
       ("Experiment D", ["C + activity layers", "(VIIRS, NDVI, NDBI, roads, industry)"])]
ew, eg = 380, 40
ex0 = W / 2 - (4 * ew + 3 * eg) / 2
eh = max(box_h(t, it, ew) for t, it in EXP)
for i, (t, it) in enumerate(EXP):
    box(ex0 + i * (ew + eg), y, ew, t, it, "ml", eh)
branch(W / 2, ml_bottom, [(ex0 + i * (ew + eg) + ew / 2, y) for i in range(4)])
exp_bottom = y + eh
y = exp_bottom + 60

# level 8: validation (merge)
val_items = ["Spatial-block cross-validation · leave-one-cluster-out · drop-one-group ablation",
             ("f", "RMSE = √( Σ (ŷ − y)² / n )   ·   MAE = Σ |ŷ − y| / n   ·   R² = 1 − SS_res / SS_tot"),
             "Physics checks: summed predictions vs seasonal city totals; TROPOMI-CO city CO₂"]
val_h = box(W / 2 - lw6 / 2, y, lw6, "Validation & Uncertainty (Phase 7)", val_items, "ml")
merge([(ex0 + i * (ew + eg) + ew / 2, exp_bottom) for i in range(4)], W / 2, y)
val_bottom = y + val_h
y = val_bottom + 46

# level 9: outputs
OUTS = [("NOx Emission (city)", [("b", "0.663 kg/s [0.620–0.715]")]),
        ("Fossil CO₂ Emission", [("b", "2.79 Mt/yr [95%: 1.79–4.36]")]),
        ("Major Hotspots", ["Central Pune + Pimpri-Chinchwad"]),
        ("1 km CO₂ Map", ["Corridor emission map per season"])]
oh = max(box_h(t, it, ew) for t, it in OUTS)
for i, (t, it) in enumerate(OUTS):
    box(ex0 + i * (ew + eg), y, ew, t, it, "out", oh)
branch(W / 2, val_bottom, [(ex0 + i * (ew + eg) + ew / 2, y) for i in range(4)])
y += oh + 18

# legend
lx = M
for th, name in [("img", "Image dataset"), ("num", "Numerical dataset"), ("prep", "Preparation"),
                 ("p1", "Emission estimation"), ("p2", "Feature engineering"), ("lab", "Labels"),
                 ("ml", "ML / validation"), ("out", "Output")]:
    rect(lx, y, 20, 20, T[th][0], T[th][1], 1.5, 3)
    txt(lx + 27, y + 15, name, 14)
    lx += 27 + tw(name, 14) + 30
rect(lx, y, 34, 20, "#FFFFFF", LINE, 1.2, 3, "6 4")
txt(lx + 42, y + 15, "processing step", 14)
txt(W - M, y + 15, "* replaces OCO-3 XCO₂ (to be confirmed) · OCO-2/OCO-3 not used · values after correction D19",
    13, italic=True, anchor="end", fill="#555555")
H = int(y + 20 + M)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>\n' + "\n".join(out) + "\n</svg>\n")
dst = Path(__file__).with_name("methodology_tree.svg")
dst.write_text(svg, encoding="utf-8")
print(f"wrote {dst} ({W}x{H})")
