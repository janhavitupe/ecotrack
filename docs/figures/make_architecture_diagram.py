"""
Builds docs/figures/architecture_diagram.svg: the EcoTrack data + methodology diagram.

Plain SVG (rects, text, paths; no CSS, no markers, no foreignObject) so it imports into Figma
as editable layers: drag the .svg onto a Figma canvas. OCO-2/OCO-3 deliberately left out.

Run:  python docs/figures/make_architecture_diagram.py
"""

from pathlib import Path
from xml.sax.saxutils import escape

FONT = "Inter, Arial, Helvetica, sans-serif"
MONO = "JetBrains Mono, Consolas, Menlo, monospace"
W = 2400
M = 40  # outer margin

C = {  # (fill, stroke/header, text-on-header)
    "image": ("#EAF2FD", "#1F5FAD"),
    "num": ("#E8F6EF", "#1C7A4D"),
    "p1": ("#FFF3E6", "#C2610C"),
    "p2": ("#F3EEFC", "#6B3FB5"),
    "p3": ("#FDEBEC", "#B3262F"),
    "ml": ("#EEF1F4", "#3D4A5C"),
    "out": ("#FFF8DB", "#8A6A00"),
}
INK = "#1B1F24"
MUTED = "#55606E"
FORMULA_BG = "#FFFFFF"

out = []


def text_w(s, fs, mono=False):
    return len(s) * fs * (0.60 if mono else 0.53)


def wrap(s, width, fs, mono=False):
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, fs, mono) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def rect(x, y, w, h, fill, stroke="none", sw=1.5, r=10, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def txt(x, y, s, fs=14, fill=INK, weight="400", anchor="start", mono=False, italic=False):
    st = ' font-style="italic"' if italic else ""
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{MONO if mono else FONT}" font-size="{fs}" '
               f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{st}>{escape(s)}</text>')


def arrow(x1, y1, x2, y2, color=MUTED, sw=2.5, label=None):
    """Straight or one-elbow (vertical-horizontal-vertical) arrow with a filled triangle head."""
    if x1 == x2 or y1 == y2:
        out.append(f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{color}" stroke-width="{sw}" fill="none"/>')
    else:
        ym = (y1 + y2) / 2
        out.append(f'<path d="M{x1},{y1} L{x1},{ym} L{x2},{ym} L{x2},{y2}" stroke="{color}" '
                   f'stroke-width="{sw}" fill="none" stroke-linejoin="round"/>')
    # head
    if y2 > y1 and x1 == x2 or (x1 != x2 and y1 != y2):
        pts = f"{x2-8},{y2-13} {x2+8},{y2-13} {x2},{y2}"
    elif x2 > x1:
        pts = f"{x2-13},{y2-8} {x2-13},{y2+8} {x2},{y2}"
    elif x2 < x1:
        pts = f"{x2+13},{y2-8} {x2+13},{y2+8} {x2},{y2}"
    else:
        pts = f"{x2-8},{y2+13} {x2+8},{y2+13} {x2},{y2}"
    out.append(f'<polygon points="{pts}" fill="{color}"/>')
    if label:
        lx, ly = (x1 + x2) / 2, (y1 + y2) / 2
        tw = text_w(label, 13) + 16
        rect(lx - tw / 2, ly - 12, tw, 22, "#FFFFFF", color, 1.2, 11)
        txt(lx, ly + 4, label, 13, color, "600", "middle")


# ---------------------------------------------------------------- card content model
# A card is a list of rows: ("h", title) header, ("k", key, value) labelled line,
# ("b", text) bullet, ("f", formula) formula box, ("t", text) plain text, ("gap",)

def measure(rows, w, pad=16):
    h = 0
    inner = w - 2 * pad
    for r in rows:
        k = r[0]
        if k == "h":
            h += 44
        elif k == "k":
            h += 19 * len(wrap(r[2], inner - 0, 14)) + 19 + 4
        elif k == "b":
            h += 19 * len(wrap(r[1], inner - 14, 14)) + 3
        elif k == "t":
            h += 19 * len(wrap(r[1], inner, 14)) + 3
        elif k == "f":
            h += 20 * len(wrap(r[1], inner - 16, 13, True)) + 16 + 6
        elif k == "gap":
            h += 8
    return h + pad


def card(x, y, w, rows, theme, h=None, pad=16):
    fill, stroke = C[theme]
    h = h or measure(rows, w, pad)
    rect(x, y, w, h, fill, stroke, 1.8, 12)
    cy = y
    inner = w - 2 * pad
    for r in rows:
        k = r[0]
        if k == "h":
            out.append(f'<path d="M{x},{y+44} L{x},{y+12} Q{x},{y} {x+12},{y} L{x+w-12},{y} '
                       f'Q{x+w},{y} {x+w},{y+12} L{x+w},{y+44} Z" fill="{stroke}"/>')
            txt(x + pad, y + 28, r[1], 17, "#FFFFFF", "700")
            cy = y + 44 + 8
        elif k == "k":
            txt(x + pad, cy + 15, r[1].upper(), 11, stroke, "700")
            cy += 19
            for line in wrap(r[2], inner, 14):
                txt(x + pad, cy + 15, line, 14)
                cy += 19
            cy += 4
        elif k == "b":
            ls = wrap(r[1], inner - 14, 14)
            out.append(f'<circle cx="{x+pad+4}" cy="{cy+10}" r="2.6" fill="{stroke}"/>')
            for line in ls:
                txt(x + pad + 14, cy + 15, line, 14)
                cy += 19
            cy += 3
        elif k == "t":
            for line in wrap(r[1], inner, 14):
                txt(x + pad, cy + 15, line, 14, MUTED, italic=True)
                cy += 19
            cy += 3
        elif k == "f":
            ls = wrap(r[1], inner - 16, 13, True)
            fh = 20 * len(ls) + 16
            rect(x + pad, cy + 2, inner, fh, FORMULA_BG, stroke, 1, 6)
            for i, line in enumerate(ls):
                txt(x + pad + 8, cy + 2 + 8 + 15 + 20 * i, line, 13, INK, "500", mono=True)
            cy += fh + 6
        elif k == "gap":
            cy += 8
    return h


def band_label(y, label, color, sub=""):
    txt(M, y, label, 22, color, "800")
    if sub:
        txt(M + text_w(label, 22) * 1.35 + 18, y, sub, 15, MUTED)  # weight 800 runs wider


# ---------------------------------------------------------------- content
IMAGE = [
    [("h", "TROPOMI NO₂  (Sentinel-5P)"),
     ("k", "Source", "GEE COPERNICUS/S5P/OFFL/L3_NO2"),
     ("k", "Variable", "Tropospheric NO₂ column (mol/m²)"),
     ("k", "Resolution", "3.5×5.5 km → 0.01° (~1.1 km) L3 · daily ~13:30 LT"),
     ("k", "Processing", "Cloud fraction ≤ 0.3 · SZA ≤ 70° · overpass kept if ≥ 50% valid · fixed 90×95 grid cube · IQR temporal filter (k = 3)"),
     ("t", "1,004 overpasses")],
    [("h", "TROPOMI CO"),
     ("k", "Source", "GEE COPERNICUS/S5P/OFFL/L3_CO"),
     ("k", "Variable", "Total CO column (mol/m²)"),
     ("k", "Resolution", "~5.5×7 km → 0.01° L3 · daily"),
     ("k", "Processing", "SZA ≤ 70° · ≥ 50% valid · terrain normalisation (SRTM) · daily median removed · per-pixel long-term mean removed"),
     ("t", "907 overpasses")],
    [("h", "TROPOMI HCHO"),
     ("k", "Source", "GEE COPERNICUS/S5P/OFFL/L3_HCHO"),
     ("k", "Variable", "Tropospheric HCHO (mol/m²) – VOC / chemistry proxy"),
     ("k", "Resolution", "0.01° L3 · daily"),
     ("k", "Processing", "Cloud ≤ 0.3 · SZA ≤ 70° · monthly mean per 1 km cell")],
    [("h", "VIIRS DNB Night Lights"),
     ("k", "Source", "GEE NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG"),
     ("k", "Variable", "avg_rad (nW/cm²/sr) – human activity"),
     ("k", "Resolution", "~500 m · monthly composite"),
     ("k", "Processing", "Mask months with cf_cvg = 0 (no cloud-free nights) · cell mean")],
    [("h", "Sentinel-2 SR"),
     ("k", "Source", "GEE COPERNICUS/S2_SR_HARMONIZED"),
     ("k", "Variable", "B4 (red), B8 (NIR), B11 (SWIR) → NDVI, NDBI"),
     ("k", "Resolution", "10–20 m · ~5-day revisit"),
     ("k", "Processing", "Scene cloud < 60% · SCL mask keeps classes 4/5/6/7 · seasonal median (40–47 scenes) · cell mean")],
    [("h", "SRTM DEM"),
     ("k", "Source", "GEE USGS/SRTMGL1_003"),
     ("k", "Variable", "Elevation z (m)"),
     ("k", "Resolution", "30 m → 0.01°"),
     ("k", "Processing", "Averaged to cube grid · smoothed to ~5 km CO pixel · used only for CO terrain correction")],
]

NUM = [
    [("h", "ERA5 Reanalysis"),
     ("k", "Source", "GEE ECMWF/ERA5/HOURLY"),
     ("k", "Variables", "u, v wind (10 m, 100 m, 850 hPa) · boundary-layer height · 2 m temperature · solar radiation"),
     ("k", "Resolution", "0.25° (~28 km) · hourly"),
     ("k", "Processing", "Nearest hour to each overpass (≤ 30 min) · speed & direction · monthly vector-mean · frac_ese")],
    [("h", "EDGAR v8.1 AP / v8.0 GHG"),
     ("k", "Source", "EC-JRC"),
     ("k", "Variables", "NOx, CO, fossil CO₂ · 19 sectors"),
     ("k", "Resolution", "0.1° (~11 km) · t/cell/yr"),
     ("k", "Processing", "Clipped to Pune box · area-weighted within 25 km (10×10 sub-points per cell) · prior & comparison only")],
    [("h", "EDGAR Temporal Profiles"),
     ("k", "Source", "JRC (Crippa et al., 2020)"),
     ("k", "Variables", "Hourly, weekday, monthly factors per sector"),
     ("k", "Resolution", "Per country / world region"),
     ("k", "Processing", "Combined into midday → annual factor F")],
    [("h", "ODIAC v2024"),
     ("k", "Source", "NASA US GHG Center (titiler API)"),
     ("k", "Variable", "Fossil CO₂ (t C / km² / month)"),
     ("k", "Resolution", "1 km · monthly"),
     ("k", "Processing", "× 44/12 (carbon → CO₂) · server-side crop · comparison only")],
    [("h", "OpenStreetMap"),
     ("k", "Source", "Geofabrik .osm.pbf (India western zone) · Nominatim"),
     ("k", "Variables", "Roads (major / mid / minor) · landuse=industrial · place centres"),
     ("k", "Resolution", "Vector"),
     ("k", "Processing", "MD5 check · pyosmium parse · road km per cell per class · merged industrial area fraction · corridor geometry")],
    [("h", "GRIP4 Roads"),
     ("k", "Source", "GEE sat-io GRIP4 (Meijer et al., 2018)"),
     ("k", "Variable", "Road type GP_RTP 1–5"),
     ("k", "Resolution", "Vector"),
     ("k", "Processing", "Road km per cell per class · kept as grip_* cross-check columns")],
]

P1 = [  # (title, formula or None, note)
    ("1 · QC + data cube", "keep if cf ≤ 0.3, SZA ≤ 70°, valid ≥ 50%", "Fixed 0.01° grid · days × 90 × 95"),
    ("2 · IQR outlier removal", "IQR = Q3 − Q1 ; reject < Q1 − 3·IQR or > Q3 + 3·IQR", "Per pixel, over its own time series (0.09% removed)"),
    ("3 · Wind matching (ERA5 850 hPa)", "ws = √(u² + v²) ;  θ = atan2(v, u)", "Nearest hour to each overpass"),
    ("4 · Source location", "max of calm composite (ws < 2 m/s), 3×3 smoothed", "→ 18.485°N, 73.855°E (central Pune)"),
    ("5 · Wind rotation", "along = dx·cosθ + dy·sinθ ; across = −dx·sinθ + dy·cosθ", "Windy days 2–8 m/s · 2 km bins · −40…+60 km × ±20 km"),
    ("6 · Line density", "L(x) = Σ_across V(x, y) · Δy   [mol/m]", "Integrate rotated NO₂ across the plume"),
    ("7 · EMG model (Beirle 2011)", "L(x) = a·f(x; x₀, μ, σ) + B + c·x", "Fit window ≤ 45 km · sloped background (D19)"),
    ("8 · Differential Evolution fit", "min Σ (L_obs − L_model)² ; NP = 300, F ∈ [0.5, 1], CR = 0.7", "36-setting sensitivity test → identical optimum"),
    ("9 · Lifetime & emission", "τ = x₀ / w̄ ;  E_NO₂ = a / τ ;  E_NOx = 1.32 · E_NO₂", "× 0.046 kg/mol → kg/s · bootstrap 200× → 95% CI"),
    ("10 · Flux-divergence map (Beirle 2019)", "E = L_NOx · [ ∇·(V·w) + (V − V_bg) / τ ]", "Where the emission is → zone shares (corridor ≈ 21%)"),
    ("11 · TROPOMI CO sector constraint", "V′ = V_CO / exp(−z / 8.4 km) ;  E_CO = ΔL_step / ⟨1/w⟩", "CO:NOx → sector mix → CO₂:NOx ratio R = 163"),
    ("12 · NOx → CO₂, midday → annual", "E_CO₂ = E_NOx · R ;  F = Σ share·f_hour·f_week·f_month ≈ 1.23", "Annual = midday / F"),
    ("13 · Uncertainty", "σ_tot = √( Σ σᵢ² ) ;  Monte Carlo 200,000 lognormal draws", "Bootstrap, wind level/regime, EMG bias, NOx/NO₂, ratio"),
    ("14 · Method validation", "Synthetic plumes: EMG +11–12% · FD −4% · CO step −1.4%", "Known source → same pipeline → recovered"),
    ("15 · Inventory comparison", "EDGAR 3.63 Mt · ODIAC 11.8 Mt CO₂/yr (25 km)", "Plausibility check, never ground truth"),
]


# ---------------------------------------------------------------- layout
y = M
# title
txt(M, y + 34, "EcoTrack — Datasets & Methodology Architecture", 34, INK, "800")
txt(M, y + 64, "Meteorology-informed multi-source satellite estimation of urban fossil-fuel CO₂ · "
    "Shivajinagar → Talegaon Dabhade corridor, Pune", 17, MUTED)
y += 88

# study area strip
rect(M, y, W - 2 * M, 54, "#F6F7F9", "#C9CFD6", 1.2, 10)
items = ["STUDY AREA  Corridor: Old Pune–Mumbai Hwy + 3.5 km buffer + Talegaon MIDC (269 km²)",
         "Clusters: C1 Shivajinagar–Kasarwadi · C2 PCMC · C3 Dehu–Talegaon",
         "Period: Oct 2019 – May 2024 (Oct–May)",
         "Grid: 1 km UTM 43N · 268 cells"]
x = M + 18
for i, s in enumerate(items):
    txt(x, y + 33, s, 14.5, INK, "700" if i == 0 else "500")
    x += text_w(s, 14.5) + 34
y += 54 + 34

cw = (W - 2 * M - 5 * 20) / 6

# image datasets band
band_label(y + 22, "① IMAGE DATASETS", C["image"][1], "satellite rasters")
y += 38
h_img = max(measure(r, cw) for r in IMAGE)
img_top = y
for i, rows in enumerate(IMAGE):
    card(M + i * (cw + 20), y, cw, rows, "image", h_img)
y += h_img + 34

# numerical datasets band
band_label(y + 22, "② NUMERICAL DATASETS", C["num"][1], "reanalysis, inventories, profiles, vector maps")
y += 38
h_num = max(measure(r, cw) for r in NUM)
num_top = y
for i, rows in enumerate(NUM):
    card(M + i * (cw + 20), y, cw, rows, "num", h_num)
num_bottom = y + h_num
y += h_num + 70

# phase 1 + phase 2
p1_w = 1500
p2_x = M + p1_w + 40
p2_w = W - M - p2_x
cols = 3
sw_ = (p1_w - 2 * 16 - (cols - 1) * 14) / cols


def step_h(t, f, n):
    return 12 + 24 + (20 * len(wrap(f, sw_ - 40, 13, True)) + 16) + 19 * len(wrap(n, sw_ - 24, 13.5)) + 22


rows_of_steps = [P1[i:i + cols] for i in range(0, len(P1), cols)]
row_h = [max(step_h(*s) for s in r) for r in rows_of_steps]
p1_h = 56 + sum(row_h) + 14 * (len(row_h) - 1) + 18 + 70
p1_top = y

# arrows from dataset bands down to the phases
arrow(M + p1_w / 2, num_bottom, M + p1_w / 2, p1_top, C["p1"][1], 3, "NO₂ · CO cubes · ERA5 wind · SRTM · EDGAR")
arrow(p2_x + p2_w / 2, num_bottom, p2_x + p2_w / 2, p1_top, C["p2"][1], 3, "all layers → 1 km cells")

rect(M, y, p1_w, p1_h, C["p1"][0], C["p1"][1], 2, 14)
txt(M + 18, y + 34, "③ PHASE 1 — Physics-based NO₂ inversion → city fossil CO₂", 21, C["p1"][1], "800")
sy = y + 56
for r, rh in zip(rows_of_steps, row_h):
    for j, (t, f, n) in enumerate(r):
        sx = M + 16 + j * (sw_ + 14)
        rect(sx, sy, sw_, rh, "#FFFFFF", C["p1"][1], 1.3, 9)
        txt(sx + 12, sy + 26, t, 15, C["p1"][1], "700")
        fl = wrap(f, sw_ - 40, 13, True)
        fh = 20 * len(fl) + 16
        rect(sx + 12, sy + 36, sw_ - 24, fh, C["p1"][0], "none", 0, 6)
        for k, line in enumerate(fl):
            txt(sx + 20, sy + 36 + 8 + 15 + 20 * k, line, 13, INK, "500", mono=True)
        ny = sy + 36 + fh + 4
        for line in wrap(n, sw_ - 24, 13.5):
            txt(sx + 12, ny + 15, line, 13.5, MUTED)
            ny += 19
    sy += rh + 14
# result strip
rect(M + 16, sy + 4, p1_w - 32, 56, C["p1"][1], "none", 0, 9)
txt(M + 32, sy + 28, "RESULT  E_NOx = 0.663 kg/s [0.620–0.715] · τ = 1.09 h · R = 163 (CO-constrained)", 15, "#FFFFFF", "700")
txt(M + 32, sy + 49, "City fossil CO₂ = 2.79 Mt/yr [95%: 1.79–4.36] · corridor share ≈ 21% (≈ 0.63 Mt/yr)", 15, "#FFFFFF", "500")

# EMG unit-area function note under phase 1 title (right side)
emg = "f(x) = (1/2x₀)·exp(μ/x₀ + σ²/2x₀² − x/x₀)·erfc[(μ + σ²/x₀ − x)/(√2·σ)]"
txt(M + p1_w - 18, y + 34, emg, 13, C["p1"][1], "600", "end", mono=True)

# phase 2 card
p2_rows = [
    ("h", "④ PHASE 2 — 1 km multi-source feature table"),
    ("k", "Grid", "1 km UTM 43N cells, kept if ≥ 50% inside corridor → 268 cells (C1 91 · C2 63 · C3 114)"),
    ("k", "Mapping onto cells", "GEE reduceRegions(mean) · NO₂/CO cubes bilinear at cell centre · ERA5 sampled at 1 km · roads = km per class · industrial = area fraction"),
    ("f", "NDVI = (B8 − B4) / (B8 + B4)"),
    ("f", "NDBI = (B11 − B8) / (B11 + B8)"),
    ("f", "wd = atan2(ū, v̄)  (vector-mean direction)"),
    ("k", "17 features (v2)", ""),
    ("b", "Tracers: no2 · co_norm · hcho"),
    ("b", "Meteorology: ws850 · wd850 · blh_m · frac_ese · t2m_k · ssrd"),
    ("b", "Activity: viirs_rad · ndvi · ndbi · road_major / mid / minor / total_km · industrial_frac"),
    ("b", "Reference only (never features): EDGAR & ODIAC ref_* columns"),
    ("k", "QA", "Missing-data audit (0 missing) · histograms · spot checks · Spearman correlation · spatial-variance share · SHA-256 freeze"),
    ("gap",),
    ("t", "Output: feature_table_v2.csv — 268 cells × 40 months = 10,720 rows"),
]
card(p2_x, p1_top, p2_w, p2_rows, "p2", p1_h)
y = p1_top + p1_h + 70

# bottom row: phase 3 → ML → validation → output
bw = (W - 2 * M - 3 * 50) / 4
bottom = [
    ("p3", [("h", "⑤ PHASE 3 — CO₂ labels"),
            ("k", "Primary label L-fd (seasonal)", ""),
            ("f", "y(cell, s) = E_NOx(s) · R · FD_share(cell)"),
            ("k", "Second label L-co", "Same, with shares from the CO flux-divergence map (NO₂-independent)"),
            ("k", "Circularity rule", "Inputs used to build a label are removed from that model's features"),
            ("t", "5 seasons × 268 cells = 1,340 labelled samples")]),
    ("ml", [("h", "⑥ PHASES 4–6 — ML + ablation"),
            ("k", "Models", "XGBoost / Random Forest (U-Net stretch goal) · standardised features"),
            ("b", "A: TROPOMI NO₂ only"),
            ("b", "B: A + TROPOMI CO + HCHO*"),
            ("b", "C: B + meteorology"),
            ("b", "D: C + activity layers"),
            ("k", "Then", "Drop-one-group ablation · tuning on best config"),
            ("t", "* replaces OCO-3 XCO₂ — confirm with guide")]),
    ("ml", [("h", "⑦ PHASE 7 — Validation"),
            ("k", "Cross-validation", "Spatial-block CV · leave-one-cluster-out"),
            ("f", "RMSE = √( Σ(ŷ − y)² / n )"),
            ("f", "MAE = Σ|ŷ − y| / n ;  R² = 1 − SS_res / SS_tot"),
            ("k", "Physics checks", "Aggregated predictions vs city totals per season · season-to-season change · TROPOMI-CO city CO₂"),
            ("k", "Uncertainty", "RSS + Monte Carlo propagation")]),
    ("out", [("h", "⑧ OUTPUT"),
             ("b", "1 km corridor fossil-CO₂ map (per season)"),
             ("b", "Hotspots by cluster: C1 / C2 / C3"),
             ("b", "City total 2.79 Mt/yr with 95% range"),
             ("b", "Ablation table: which data sources add skill"),
             ("b", "Uncertainty budget + limitations")]),
]
bh = max(measure(r, bw) for _, r in bottom)
arrow(M + p1_w / 2, p1_top + p1_h, M + bw / 2, y, C["p3"][1], 3, "city CO₂ + FD shares")
arrow(p2_x + p2_w / 2, p1_top + p1_h, M + bw + 50 + bw / 2, y, C["ml"][1], 3, "17 features")
for i, (theme, rows) in enumerate(bottom):
    bx = M + i * (bw + 50)
    card(bx, y, bw, rows, theme, bh)
    if i < 3:
        arrow(bx + bw + 4, y + bh / 2, bx + bw + 46, y + bh / 2, MUTED, 3)
y += bh + 34

# legend
lx = M
for theme, name in [("image", "Image dataset"), ("num", "Numerical dataset"), ("p1", "Phase 1 physics"),
                    ("p2", "Phase 2 features"), ("p3", "Labels"), ("ml", "ML / validation"), ("out", "Output")]:
    rect(lx, y, 22, 22, C[theme][0], C[theme][1], 1.8, 5)
    txt(lx + 30, y + 16, name, 14, INK, "500")
    lx += 30 + text_w(name, 14) + 34
rect(lx, y, 120, 22, FORMULA_BG, MUTED, 1, 5)
txt(lx + 8, y + 16, "formula", 13, INK, "500", mono=True)
txt(W - M, y + 16, "OCO-2 / OCO-3 excluded by design", 13, MUTED, "500", "end", italic=True)
y += 22 + M

H = int(y)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>\n' + "\n".join(out) + "\n</svg>\n")
dst = Path(__file__).with_name("architecture_diagram.svg")
dst.write_text(svg, encoding="utf-8")
print(f"wrote {dst} ({W}×{H})")
