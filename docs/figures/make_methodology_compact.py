"""
Builds docs/figures/methodology_compact.svg: a one-page compact EcoTrack methodology diagram
(stacked sections, pastel boxes), with image vs numerical datasets, their processing, and formulas.

Plain SVG (rects, text, paths only) so it imports into Figma as editable layers. OCO-2/OCO-3 left out.
Numbers are the current (post-D19) values from docs/findings.md.

Run:  python docs/figures/make_methodology_compact.py
"""

from pathlib import Path
from xml.sax.saxutils import escape

SERIF = "Times New Roman, Times, Georgia, serif"
W = 1600
M = 22
INK = "#111111"

PAL = {  # box fill, box stroke
    "pink": ("#FCE4EC", "#C2185B"),
    "green": ("#E8F5E9", "#388E3C"),
    "blue": ("#E3F2FD", "#1E63B5"),
    "yellow": ("#FFF8E1", "#C79A00"),
    "purple": ("#F3E5F5", "#7B3FA0"),
    "orange": ("#FFF0E0", "#E07B1A"),
}
SECTION = {  # section fill, stroke, title-tab fill
    "blue": ("#F2F8FE", "#2B6CB0", "#D6E8FB"),
    "green": ("#F4FAF4", "#3F8F4A", "#D5EDD5"),
    "orange": ("#FFF8F0", "#E07B1A", "#FFDDB8"),
    "purple": ("#F8F3FB", "#7B3FA0", "#E6D5F2"),
    "yellow": ("#FFFCEE", "#E0B400", "#FFF1B8"),
    "pink": ("#FFF4F7", "#D23C72", "#FBD3E0"),
}

out = []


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


def rect(x, y, w, h, fill, stroke="none", sw=1.4, r=3):
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def txt(x, y, s, fs, weight="400", anchor="start", italic=False, fill=INK):
    it = ' font-style="italic"' if italic else ""
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{SERIF}" font-size="{fs}" font-weight="{weight}" '
               f'fill="{fill}" text-anchor="{anchor}"{it}>{escape(s)}</text>')


def harrow(x1, x2, y):
    out.append(f'<path d="M{x1:.1f},{y:.1f} L{x2 - 9:.1f},{y:.1f}" stroke="{INK}" stroke-width="1.6" fill="none"/>')
    out.append(f'<polygon points="{x2 - 10:.1f},{y - 5:.1f} {x2 - 10:.1f},{y + 5:.1f} {x2:.1f},{y:.1f}" fill="{INK}"/>')


def varrow(x, y1, y2):
    out.append(f'<path d="M{x:.1f},{y1:.1f} L{x:.1f},{y2 - 9:.1f}" stroke="{INK}" stroke-width="1.6" fill="none"/>')
    out.append(f'<polygon points="{x - 5:.1f},{y2 - 10:.1f} {x + 5:.1f},{y2 - 10:.1f} {x:.1f},{y2:.1f}" fill="{INK}"/>')


# A box: (title, color, [items]); an item is "text" (bullet) or ("f", "formula") or ("b", "bold bullet")
BF, FF, TF = 13.5, 13, 15.5  # bullet, formula, title font sizes
LH = 17


def box_lines(box, w):
    title, _, items = box
    lines = [("title", l) for l in wrap(title, w - 16, TF, True)]
    for it in items:
        if isinstance(it, tuple) and it[0] == "f":
            lines += [("f", l) for l in wrap(it[1], w - 30, FF)]
        elif isinstance(it, tuple) and it[0] == "b":
            ls = wrap(it[1], w - 30, BF, True)
            lines += [("bb0", ls[0])] + [("bb", l) for l in ls[1:]]
        else:
            ls = wrap(it, w - 30, BF)
            lines += [("b0", ls[0])] + [("b", l) for l in ls[1:]]
    return lines


def box_h(box, w):
    ls = box_lines(box, w)
    nt = sum(1 for k, _ in ls if k == "title")
    nf_blocks = sum(1 for i, (k, _) in enumerate(ls) if k == "f" and (i == 0 or ls[i - 1][0] != "f"))
    return 10 + nt * 19 + 4 + (len(ls) - nt) * LH + nf_blocks * 8 + 8


def draw_box(x, y, w, h, box):
    title, color, _ = box
    fill, stroke = PAL[color]
    rect(x, y, w, h, fill, stroke, 1.3)
    ls = box_lines(box, w)
    cy = y + 10
    i = 0
    while i < len(ls):
        k, s = ls[i]
        if k == "title":
            txt(x + w / 2, cy + 14, s, TF, "700", "middle")
            cy += 19
            if i + 1 < len(ls) and ls[i + 1][0] != "title":
                cy += 4
            i += 1
        elif k == "f":
            j = i
            while j < len(ls) and ls[j][0] == "f":
                j += 1
            n = j - i
            rect(x + 10, cy + 1, w - 20, n * LH + 6, "#FFFFFF", stroke, 0.8, 3)
            for m in range(n):
                txt(x + w / 2, cy + 3 + 13 + m * LH, ls[i + m][1], FF, "400", "middle", italic=True)
            cy += n * LH + 8
            i = j
        else:
            bold = k.startswith("bb")
            if k.endswith("0"):
                txt(x + 14, cy + 13, "•", BF, "700")
            txt(x + 26, cy + 13, s, BF, "700" if bold else "400")
            cy += LH
            i += 1


def section(y, title, color, rows, chain=False):
    """rows: list of (boxes, sublabel or None, widths or None). Returns bottom y."""
    sf, ss, st = SECTION[color]
    inner_x, inner_w = M + 12, W - 2 * M - 24
    gap = 38 if chain else 14
    # measure
    layout = []
    cy = y + 30
    for boxes, sub, weights in rows:
        if sub:
            cy += 20
        weights = weights or [1] * len(boxes)
        avail = inner_w - gap * (len(boxes) - 1)
        ws = [avail * wt / sum(weights) for wt in weights]
        h = max(box_h(b, w_) for b, w_ in zip(boxes, ws))
        layout.append((boxes, sub, ws, cy, h))
        cy += h + 10
    bottom = cy + 2
    rect(M, y, W - 2 * M, bottom - y, sf, ss, 1.6, 4)
    tab_w = tw(title, 21, True) + 50
    rect(W / 2 - tab_w / 2, y - 14, tab_w, 32, st, ss, 1.4, 3)
    txt(W / 2, y + 9, title, 21, "700", "middle")
    for boxes, sub, ws, by, h in layout:
        if sub:
            txt(inner_x + 2, by - 6, sub, 14, "700", italic=True, fill=ss)
        bx = inner_x
        for k, (b, w_) in enumerate(zip(boxes, ws)):
            draw_box(bx, by, w_, h, b)
            if chain and k < len(boxes) - 1:
                harrow(bx + w_ + 4, bx + w_ + gap - 3, by + h / 2)
            bx += w_ + gap
    return bottom


# ---------------------------------------------------------------- content
IMAGE = [
    ("TROPOMI (Sentinel-5P) L3", "pink",
     ["NO₂ (main) · CO · HCHO columns, mol/m²", "0.01° (~1.1 km), daily ~13:30 LT",
      "QC: cloud ≤ 0.3, SZA ≤ 70°, ≥ 50% valid", "1,004 NO₂ / 907 CO overpasses"]),
    ("VIIRS Night Lights", "yellow",
     ["Monthly DNB composite, avg_rad (nW/cm²/sr)", "~500 m resolution",
      "Mask months with no cloud-free nights", "Proxy for human activity"]),
    ("Sentinel-2 Surface Reflectance", "green",
     ["Bands B4 (red), B8 (NIR), B11 (SWIR)", "10–20 m, ~5-day revisit",
      "Cloud < 60% + SCL cloud/shadow mask", "Seasonal median composites"]),
    ("SRTM Elevation (DEM)", "blue",
     ["Ground height z (m), 30 m", "Averaged to 0.01°, smoothed to ~5 km",
      "Used for CO terrain correction"]),
]
NUM = [
    ("ERA5 Meteorology", "green",
     ["Wind u, v at 850 hPa (also 10 m, 100 m)", "Boundary-layer height, 2 m temp, solar rad.",
      "0.25° hourly → nearest hour to overpass"]),
    ("EDGAR Inventory + Profiles", "purple",
     ["NOx, CO, fossil CO₂ by sector, 0.1°", "Hourly / weekly / monthly profiles",
      "Prior & comparison only (never truth)"]),
    ("ODIAC Inventory", "orange",
     ["Fossil CO₂, 1 km monthly", "× 44/12 (carbon → CO₂)", "Comparison only"]),
    ("OpenStreetMap + GRIP4", "yellow",
     ["Roads (major / mid / minor), km per cell", "Industrial land fraction (landuse=industrial)",
      "Corridor geometry · GRIP4 cross-check"]),
]

PREP = [
    ("Define Study Area & Grid", "yellow",
     ["Pune–PCMC–Talegaon corridor (OSM highway + 3.5 km)", "Area 269 km², 3 clusters",
      "1 km UTM grid → 268 cells"]),
    ("Filter Observations", "pink",
     ["Cloud fraction ≤ 0.3, SZA ≤ 70°", "Oct–May 2019–2024", ("f", "IQR = Q3 − Q1"),
      ("f", "drop x < Q1 − 3·IQR or x > Q3 + 3·IQR")]),
    ("Wind Matching", "green",
     ["ERA5 nearest hour (≤ 30 min)", ("f", "ws = √(u² + v²)"), ("f", "θ = atan2(v, u)")]),
    ("CO Terrain Correction", "blue",
     [("f", "V′ = V_CO / exp(−z / 8.4 km)"), "Remove daily median", "Remove per-pixel long-term mean"]),
    ("Surface Indices", "purple",
     [("f", "NDVI = (B8 − B4) / (B8 + B4)"), ("f", "NDBI = (B11 − B8) / (B11 + B8)")]),
]

EST1 = [
    ("Identify Source", "blue",
     ["Calm-wind days (ws < 2 m/s)", "Max of composite → central Pune (18.485°N, 73.855°E)"]),
    ("Align (Rotate) Plumes", "purple",
     ["Windy days 2–8 m/s", ("f", "along = dx·cosθ + dy·sinθ"), ("f", "across = −dx·sinθ + dy·cosθ")]),
    ("Line-Density Profile", "yellow",
     ["NO₂ vs distance from source", ("f", "L(x) = Σ V(x, y)·Δy")]),
    ("EMG Model + DE Fit", "pink",
     [("f", "L(x) = a·f(x; x₀, μ, σ) + B + c·x"), "Differential Evolution (NP 300, F 0.5–1, CR 0.7)",
      "Fit ≤ 45 km, bootstrap 200×"]),
    ("NOx Emission", "green",
     [("f", "τ = x₀ / w ;  E(NO₂) = a / τ"), ("f", "E(NOx) = 1.32 · E(NO₂)"),
      ("b", "0.663 kg/s, τ = 1.09 h")]),
]
EST2 = [
    ("CO-based Ratio Constraint", "blue",
     [("f", "E(CO) = ΔL_step / ⟨1/w⟩"), "CO:NOx → sector mix", ("b", "CO₂:NOx ratio R = 163")]),
    ("Convert to Annual CO₂", "pink",
     [("f", "E(CO₂) = E(NOx) · R"), ("f", "annual = midday / F,  F ≈ 1.23"),
      ("b", "2.79 Mt CO₂/yr [1.79–4.36]")]),
    ("Spatial Emission Mapping", "purple",
     [("f", "E = 1.32 · [∇·(V·w) + (V − V_bg) / τ]"), "Hotspots: central Pune, Pimpri-Chinchwad",
      "Corridor share ≈ 21%"]),
    ("Uncertainty & Checks", "yellow",
     [("f", "σ = √(Σ σᵢ²)  +  Monte Carlo"), "Synthetic tests: EMG +12%, FD −4%",
      "vs EDGAR 3.63, ODIAC 11.8 Mt/yr"]),
]

ML = [
    ("Feature Table (1 km)", "yellow",
     ["268 cells × 40 months = 10,720 rows", "17 features: NO₂, CO, HCHO, wind, BLH, temp, night lights, NDVI, NDBI, roads, industrial land"]),
    ("CO₂ Labels", "pink",
     [("f", "y(cell, season) = E(NOx) · R · FD_share"), "Second label from CO map",
      "Label inputs removed from features"]),
    ("Models & Ablation", "blue",
     ["XGBoost / Random Forest", "A: NO₂ → B: + CO, HCHO", "→ C: + weather → D: + activity"]),
    ("Validation", "green",
     ["Spatial-block CV, leave-one-cluster-out", ("f", "RMSE = √(Σ(ŷ − y)² / n)"),
      ("f", "R² = 1 − SS_res / SS_tot ;  MAE")]),
]

OUT = [
    ("NOx emission (city)", "pink", [("b", "0.663 kg/s [0.620–0.715]")]),
    ("Fossil CO₂ emission", "green", [("b", "2.79 Mt/yr [95%: 1.79–4.36]")]),
    ("Major hotspots", "blue", ["Central Pune + Pimpri-Chinchwad"]),
    ("Final output", "yellow", ["1 km corridor CO₂ map (ML + physics labels)"]),
]

# ---------------------------------------------------------------- layout
y = 10
tw_t = tw("EcoTrack – Methodology", 34, True) + 90
rect(W / 2 - tw_t / 2, y, tw_t, 50, "#E6D5F2", "#333333", 1.6, 3)
txt(W / 2, y + 36, "EcoTrack – Methodology", 34, "700", "middle")
y += 50 + 32

SG = 34  # gap between sections (room for arrow + next tab)
b = section(y, "Data Collection", "blue", [
    (IMAGE, "Image datasets (satellite rasters)", None),
    (NUM, "Numerical datasets (reanalysis, inventories, vector maps)", None)])
varrow(W / 2, b, b + SG - 14)
y = b + SG
b = section(y, "Data Preparation", "green", [(PREP, None, [1.15, 1.2, 0.9, 1.0, 1.05])], chain=True)
varrow(W / 2, b, b + SG - 14)
y = b + SG
b = section(y, "Emission Estimation", "orange", [(EST1, None, [1, 1.1, 0.85, 1.2, 1.0])], chain=True)
varrow(W / 2, b, b + SG - 14)
y = b + SG
b = section(y, "CO₂ Conversion, Mapping & Uncertainty", "purple", [(EST2, None, None)], chain=True)
varrow(W / 2, b, b + SG - 14)
y = b + SG
b = section(y, "Machine Learning Stage (1 km)", "yellow", [(ML, None, [1.05, 1.05, 0.9, 1.0])], chain=True)
varrow(W / 2, b, b + SG - 14)
y = b + SG
b = section(y, "Final Output", "pink", [(OUT, None, None)])
y = b + 10
txt(W - M, y + 8, "Values after correction D19 · OCO-2/OCO-3 not used", 12, italic=True, anchor="end", fill="#555555")
H = int(y + 18)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>\n' + "\n".join(out) + "\n</svg>\n")
dst = Path(__file__).with_name("methodology_compact.svg")
dst.write_text(svg, encoding="utf-8")
print(f"wrote {dst} ({W}x{H})")
