"""
Builds docs/figures/cell_click_flow.svg: the finished EcoTrack dashboard in real time. The user picks a
present-day date and clicks a cell; the machine fetches live data and processes it at that moment.
Headings only, as the guide asked.

  User: open dashboard → pick a date → click a cell  ...  dashboard shows the result
  Machine (live, per click): request → check availability → fetch live satellite + weather → quality control
  → pair with wind → 1 km grid → feature vector → model → uncertainty → explain → package.
  Saved knowledge built in advance (pixel history, static layers, trained model) feeds steps 5, 7, 9.

The estimate uses every clear day of the current season up to the chosen date (one day alone is too noisy).

Figma: drag the .svg onto the canvas, then ungroup.

Run:  python docs/figures/make_cell_click_flow.py
"""

from pathlib import Path

from _svgkit import box, box_h, head, hlink, out, path, rect, save, tw, txt

W, M = 2000, 30
CH = 64  # right channel for the result arrow
TH = {
    "user": ("#E0F4F1", "#00796B"),
    "req": ("#E0F4F1", "#00796B"),
    "data": ("#E6F4E8", "#2E7D32"),
    "prep": ("#E3F0FD", "#1E63B5"),
    "feat": ("#FFF6DA", "#B58900"),
    "ml": ("#EDE4F7", "#6A3FA0"),
    "out": ("#FFEFE0", "#D9640F"),
    "store": ("#F2F3F5", "#6B7480"),
}

USER = [
    ("1. Open the Dashboard", "Live map of the corridor"),
    ("2. Pick a Date", "Today or any recent day"),
    ("3. Click a Cell", "Any 1 km square on the map"),
]
RESULT = ("4. See the Result", "Estimate as of the chosen date")

STEPS = [  # (theme, heading, one short line)
    ("req", "1. Read the Request", "Cell ID + date, e.g. 20 Oct 2026"),
    ("data", "2. Check Data Availability", "Which days are ready, incl. today"),
    ("data", "3. Fetch Live Satellite Data", "TROPOMI NO₂, CO, HCHO (Earth Engine)"),
    ("data", "4. Fetch Live Weather", "Latest wind and boundary layer"),
    ("prep", "5. Quality Control", "Remove cloudy pixels and spikes"),
    ("prep", "6. Pair with Wind", "Match each satellite pass to its wind"),
    ("feat", "7. Map to 1 km Grid", "Fresh layers onto the chosen cell"),
    ("feat", "8. Build Feature Vector", "Season start → chosen date, averaged"),
    ("ml", "9. Model Prediction", "Trained model → CO₂ estimate"),
    ("ml", "10. Uncertainty", "Range from the days available"),
    ("ml", "11. Explain Drivers", "Which factors push it up or down"),
    ("out", "12. Package the Result", "Estimate, range, today's NO₂ map"),
]
ROWS = ["REQUEST & LIVE DATA", "PREPROCESSING & FEATURES", "PREDICTION & OUTPUT"]
STORE = [  # (name, what it is for)
    ("Pixel History 2019–24", "lets step 5 spot spikes"),
    ("Roads, Industry, Land Cover", "static layers for step 7"),
    ("Trained Model", "learned from past seasons, used in step 9"),
]

PAD, AG, LAB, RLAB, RG = 16, 34, 44, 24, 54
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


# ---------------------------------------------------------------- title
y = 14
tt = "EcoTrack Dashboard – Real-Time Estimate for a Chosen Day and Cell"
tw_t = tw(tt, 30, True) + 80
rect(W / 2 - tw_t / 2, y, tw_t, 50, "#EDE4F7", "#333333", 1.6, 4)
txt(W / 2, y + 34, tt, 30, "700", "middle")
y += 50 + 26

# ---------------------------------------------------------------- user panel
UP = 14
uh = max(box_h(h, [("t", s)], bw, solid=True) for h, s in USER + [RESULT])
rect(M, y, XW, LAB + uh + UP, "#F5FBFA", TH["user"][1], 1.6, 8)
txt(M + 16, y + 28, "THE USER  (on the finished dashboard)", 17, "700", fill=TH["user"][1])
user_y = y + LAB
for i, (h, s) in enumerate(USER):
    box(colx[i], user_y, bw, h, [("t", s)], TH["user"], uh, solid=True)
    if i < len(USER) - 1:
        hlink(colx[i] + bw + 3, colx[i + 1] - 3, user_y + uh / 2)
box(colx[3], user_y, bw, RESULT[0], [("t", RESULT[1])], TH["out"], uh, solid=True)
user_bot = y + LAB + uh + UP
y = user_bot + 74

# ---------------------------------------------------------------- machine panel
sh = max(box_h(h, [("t", s)], bw) for _, h, s in STEPS)
nrow = len(STEPS) // NCOL
mach_top = y
mach_h = LAB + nrow * (RLAB + sh) + (nrow - 1) * RG + PAD
rect(M, y, XW, mach_h, "#FBFBFB", "#333333", 1.6, 8)
txt(M + XW - 16, y + 28, "INSIDE THE MACHINE  (runs live at each click)", 17, "700", "end")
ry = y + LAB
row_tops = []
for r in range(nrow):
    txt(colx[-1] + bw, ry + 16, ROWS[r], 13.5, "700", "end", fill="#666666") if r else \
        txt(colx[1], ry + 16, ROWS[r], 13.5, "700", fill="#666666")
    ry += RLAB
    row_tops.append(ry)
    for c in range(NCOL):
        th, h, s = STEPS[r * NCOL + c]
        box(colx[c], ry, bw, h, [("t", s)], TH[th], sh)
        if c < NCOL - 1:
            hlink(colx[c] + bw + 3, colx[c + 1] - 3, ry + sh / 2)
    if r < nrow - 1:  # snake: last box of this row → first box of the next row
        mid = ry + sh + RG / 2
        path([(cx[-1], ry + sh), (cx[-1], mid), (cx[0], mid), (cx[0], ry + sh + RG + RLAB - 1)])
        head(cx[0], ry + sh + RG + RLAB)
    ry += sh + RG
mach_bot = mach_top + mach_h

# click (user box 3) → step 1
sel_y = user_bot + 30
path([(cx[2], user_y + uh), (cx[2], sel_y), (cx[0], sel_y), (cx[0], row_tops[0] - 1)])
head(cx[0], row_tops[0])
txt(cx[0] + 12, sel_y + 24, "chosen cell + chosen date", 14, "700", fill=TH["user"][1])

# step 12 → result (right channel)
chan = W - M - CH / 2
s12y = row_tops[-1] + sh / 2
ry_res = user_y + uh / 2
path([(colx[-1] + bw, s12y), (chan, s12y), (chan, ry_res), (colx[3] + bw + 10, ry_res)])
left_head(colx[3] + bw, ry_res)
txt(chan - 10, user_bot + 30, "result", 14, "700", "end", fill=TH["out"][1])

# ---------------------------------------------------------------- saved knowledge
y = mach_bot + 50
path([(W / 2 - CH / 2, y), (W / 2 - CH / 2, mach_bot + 1)], dash="6 4")
up_head(W / 2 - CH / 2, mach_bot)
txt(W / 2 - CH / 2 + 12, mach_bot + 30, "used by steps 5, 7, 9", 14, "700", fill=TH["store"][1])
sbw = (XW - 2 * 16) / 3
sbh = box_h("x", [("t", "x")], sbw)
rect(M, y, XW, sbh + 50, "#FAFAFB", TH["store"][1], 1.4, 8, "7 5")
txt(M + 14, y + 24, "SAVED KNOWLEDGE (built in advance)", 16, "700", fill=TH["store"][1])
for i, (name, sub) in enumerate(STORE):
    box(M + 16 + i * sbw, y + 36, sbw - 16, name, [("t", sub)], TH["store"], sbh)
y += sbh + 50 + 24

# ---------------------------------------------------------------- legend + note
lx = M
for th, name in [("user", "User / request"), ("data", "Live data"), ("prep", "Preprocessing"),
                 ("feat", "Feature engineering"), ("ml", "Machine learning"), ("out", "Output"),
                 ("store", "Saved in advance")]:
    rect(lx, y, 20, 20, TH[th][0], TH[th][1], 1.5, 3, "6 4" if th == "store" else None)
    txt(lx + 27, y + 15, name, 14)
    lx += 27 + tw(name, 14) + 30
txt(W - M, y + 15, "Uses every clear day of the current season up to the chosen date · seconds to ~2 min per click",
    13, italic=True, anchor="end", fill="#555555")

save(Path(__file__).with_name("cell_click_flow.svg"), W, y + 20 + M)
