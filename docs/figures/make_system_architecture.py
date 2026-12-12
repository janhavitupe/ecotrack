"""
Builds docs/figures/system_architecture.svg: the final EcoTrack system in two parts, as the guide asked:
  WHAT THE USER DOES     open the map → select a grid cell + season → read the result → explore it
  WHAT THE MACHINE DOES  every step that leads from the selection to the output: locate the cell, collect the
                         raw data, preprocess it, pair it with wind, put it on the 1 km grid, build the feature
                         vector, estimate CO₂ from physics, predict with the model, add uncertainty, explain,
                         compare, and send the result back.

Worked example values are real: cell c013_017 (Pimpri), season 2022-23 (labels_v1, feature_table_v2).
Dashed border = not built yet (the model is Phase 5; the selection screen and output panel are the app).

Figma: drag the .svg onto the canvas, then ungroup. OCO-2/OCO-3 not shown (city-scale check only, D8/D11).

Run:  python docs/figures/make_system_architecture.py
"""

from pathlib import Path

from _svgkit import box, box_h, head, hlink, out, panel, path, rect, save, tw, txt

W, M = 2200, 30
CH = 70  # right channel for the result arrow back to the user
TH = {
    "user": ("#E0F4F1", "#00796B"),
    "data": ("#E6F4E8", "#2E7D32"),
    "prep": ("#E3F0FD", "#1E63B5"),
    "feat": ("#FFF6DA", "#B58900"),
    "est": ("#FFEFE0", "#D9640F"),
    "ml": ("#EDE4F7", "#6A3FA0"),
    "out": ("#E0F4F1", "#00796B"),
}
TODO = "7 5"

USER = [
    ("1 · Open the map", ["Corridor Shivajinagar → Talegaon", "268 squares of 1 km each"], TODO),
    ("2 · Select a grid cell", ["Clicks one square, picks a season", ("b", "Pimpri, 2022–23")], TODO),
    ("3 · Read the result", [("b", "3,110 t CO₂/km²/yr ± 154"), "Rank 38 of 268 squares"], TODO),
    ("4 · Explore", ["Why it is high, wind, inventories", "5-season trend · export CSV / PDF"], TODO),
]

# (theme, title, items, status) in the order the machine works through them
MACHINE = [
    ("user", "M1 · Receive the selection",
     ["Click at 18.6227 N, 73.8009 E", "→ UTM 43N metres ÷ 1 km", ("b", "→ row 13, col 17 = cell c013_017"),
      "Season 2022–23 = Oct 2022 – May 2023"], TODO),
    ("data", "M2 · Collect raw data",
     ["TROPOMI NO₂, CO, HCHO (daily)", "ERA5 wind, boundary layer, temp, sun", "VIIRS night lights (monthly)",
      "Sentinel-2 bands · SRTM elevation", "OpenStreetMap roads, industrial land"], None),
    ("prep", "M3 · Preprocess (clean)",
     ["Drop pixels with cloud > 0.3 or sun zenith > 70°", "Keep days with ≥ 50% clear coverage",
      "Remove spikes: each pixel vs its own history (IQR, k = 3)", "CO: correct for ground height",
      "Sentinel-2: mask cloud, seasonal median"], None),
    ("prep", "M4 · Pair with wind",
     ["ERA5 hour nearest each satellite pass (11:30–13:30 IST)", "Wind at 850 hPa (~1 km up)",
      ("b", "This season: from 165°, 3.9 m/s"), "Calm days vs windy days"], None),

    ("feat", "M5 · Put on the 1 km grid",
     ["NO₂, CO, HCHO: monthly mean at the cell centre", "Night lights, NDVI, NDBI: mean over the cell",
      "Road km and industrial share inside the cell"], None),
    ("feat", "M6 · Build the feature vector",
     ["8 monthly rows averaged into 1 season row", ("b", "17 numbers, e.g. NO₂ 7.4×10⁻⁵ mol/m²,"),
      ("b", "roads 20.4 km, lights 43, industry 10%"), "+ location: 16.3 km from city source"], None),
    ("est", "M7 · Physics estimate (CO₂ label)",
     ["Calm days → source in central Pune", "Windy days: rotate plumes, fit EMG → NOx 0.663 kg/s",
      "× 163 (CO₂ : NOx from TROPOMI CO) → 2.79 Mt/yr", ("b", "Flux divergence → this cell 3,110")], None),
    ("ml", "M8 · ML prediction",
     ["Random Forest, 500 trees", "Trained on 2,894 regional cells", "Tested on 15 km held-out blocks",
      ("b", "17 numbers + location → CO₂")], TODO),

    ("ml", "M9 · Uncertainty",
     ["Spread across the 500 trees", "+ label error (± 154, 1σ)", "City total: Monte Carlo 95% range"], TODO),
    ("ml", "M10 · Explain",
     ["How much each feature group moves this prediction", "Lights 98th, roads 93rd, industry 87th,",
      "NO₂ 82nd percentile of 268"], TODO),
    ("out", "M11 · Compare and add context",
     ["EDGAR 5,169 · ODIAC ≈ 22,000 t/km²/yr", "(comparison only, never model input)",
      "Same steps for all 5 seasons → trend", "2,026 → 2,814 → 3,424 → 3,110 → 3,095"], TODO),
    ("out", "M12 · Send the result",
     ["Highlight the cell on the map", "Value, ± range, rank", "Driver bars, wind, inventories, trend"], TODO),
]
ROW_LABELS = ["Data collection → preprocessing", "Features → estimation → prediction", "Uncertainty → explanation → output"]

PAD, G, AG, LAB = 14, 16, 30, 40
XW = W - 2 * M - CH
NCOL = 4
bw = (XW - 2 * PAD - (NCOL - 1) * AG) / NCOL
colx = [M + PAD + i * (bw + AG) for i in range(NCOL)]
cx = [x + bw / 2 for x in colx]


def up_head(x, y):
    out.append(f'<polygon points="{x - 5.5:.1f},{y + 10:.1f} {x + 5.5:.1f},{y + 10:.1f} {x:.1f},{y:.1f}" '
               f'fill="#333333"/>')


def left_head(x, y):
    out.append(f'<polygon points="{x + 10:.1f},{y - 5.5:.1f} {x + 10:.1f},{y + 5.5:.1f} {x:.1f},{y:.1f}" '
               f'fill="#333333"/>')


def label(x, y, lines, colour="#333333", anchor="start"):
    for k, s in enumerate(lines):
        txt(x, y + k * 16, s, 14, "700" if k == 0 else "400", anchor, italic=k > 0, fill=colour)


# ---------------------------------------------------------------- title
y = 14
tt = "EcoTrack – System Architecture: what the user does and what the machine does"
tw_t = tw(tt, 30, True) + 80
rect(W / 2 - tw_t / 2, y, tw_t, 50, "#EDE4F7", "#333333", 1.6, 4)
txt(W / 2, y + 34, tt, 30, "700", "middle")
y += 50 + 26

# ---------------------------------------------------------------- user part
uh = max(box_h(t, it, bw) for t, it, _ in USER)
user_top = y
panel(M, y, XW, LAB + uh + PAD, "WHAT THE USER DOES", TH["user"], "#F5FBFA")
for i, (t, it, st) in enumerate(USER):
    box(colx[i], y + LAB, bw, t, it, TH["user"], uh, dash=st)
    if i < NCOL - 1:
        hlink(colx[i] + bw + 3, colx[i + 1] - 3, y + LAB + uh / 2)
user_bot = y + LAB + uh + PAD
y = user_bot + 110

# ---------------------------------------------------------------- machine part
rows = [MACHINE[i:i + NCOL] for i in range(0, len(MACHINE), NCOL)]
rh = [max(box_h(t, it, bw) for _, t, it, _ in r) for r in rows]
RLAB, RG = 26, 58
mach_h = LAB + sum(RLAB + h for h in rh) + RG * (len(rows) - 1) + PAD
mach_top = y
panel(M, y, XW, mach_h, "WHAT THE MACHINE DOES", ("", "#333333"),
      "#FBFBFB")
ry = y + LAB
row_tops, row_bots = [], []
for r, (items, h, rl) in enumerate(zip(rows, rh, ROW_LABELS)):
    txt(colx[-1] + bw, ry + 17, rl.upper(), 13.5, "700", "end", fill="#666666")
    ry += RLAB
    row_tops.append(ry)
    for i, (th, t, it, st) in enumerate(items):
        box(colx[i], ry, bw, t, it, TH[th], h, dash=st)
        if i < len(items) - 1:
            hlink(colx[i] + bw + 3, colx[i + 1] - 3, ry + h / 2)
    row_bots.append(ry + h)
    if r < len(rows) - 1:  # snake: last box of this row → first box of the next row
        mid = ry + h + RG / 2 + 6
        path([(cx[-1], ry + h), (cx[-1], mid), (cx[0], mid), (cx[0], ry + h + RG + RLAB - 1)])
        head(cx[0], ry + h + RG + RLAB)
    ry += h + RG
mach_bot = mach_top + mach_h

# ---------------------------------------------------------------- user ↔ machine links
# selection: user box 2 → M1
sel_y = user_bot + 38
path([(cx[1], user_bot), (cx[1], sel_y), (cx[0], sel_y), (cx[0], row_tops[0] - 1)])
head(cx[0], row_tops[0])
label(cx[0] + 12, sel_y + 22, ["selection", "cell c013_017, season 2022–23"], TH["user"][1])
# result: M12 → right channel → user box 3
chan = W - M - CH / 2
res_y = user_bot + 72
m12y = row_tops[-1] + rh[-1] / 2
path([(colx[-1] + bw, m12y), (chan, m12y), (chan, res_y), (cx[2], res_y), (cx[2], user_bot + 1)])
up_head(cx[2], user_bot)
label(cx[2] + 12, res_y - 26, ["result", "value ± range, drivers, context, trend"], TH["out"][1])

y = mach_bot + 16
txt(M, y + 14, "In the working system M2–M8 are run once per season for every cell and saved, so a click "
    "returns in under a second; they are drawn here in full so every step behind the answer is visible.",
    14, italic=True, fill="#444444")
y += 32

# ---------------------------------------------------------------- legend
lx = M
for th, name in [("user", "User action / selection"), ("data", "Data collection"), ("prep", "Preprocessing"),
                 ("feat", "Feature engineering"), ("est", "Physics estimate"), ("ml", "Machine learning"),
                 ("out", "Output")]:
    rect(lx, y, 20, 20, TH[th][0], TH[th][1], 1.5, 3)
    txt(lx + 27, y + 15, name, 14)
    lx += 27 + tw(name, 14) + 28
rect(lx, y, 34, 20, "#FFFFFF", "#333333", 1.5, 3, TODO)
txt(lx + 42, y + 15, "dashed = still to build (model: Phase 5; screen: the app)", 14)
txt(W - M, y + 15, "Example: Pimpri cell c013_017, 2022–23 · real values", 13, italic=True, anchor="end",
    fill="#555555")

save(Path(__file__).with_name("system_architecture.svg"), W, y + 20 + M)
