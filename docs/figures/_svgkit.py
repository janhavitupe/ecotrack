"""
Tiny SVG drawing kit for the EcoTrack diagrams: boxes with bullets/formulas, tree connectors, arrows.

Plain SVG only (rects, text, paths, polygons; no CSS, markers or foreignObject) so the output imports
into Figma as editable layers.
"""

from pathlib import Path
from xml.sax.saxutils import escape

SERIF = "Times New Roman, Times, Georgia, serif"
INK = "#111111"
LINE = "#333333"
BF, FF, TF = 13.5, 13, 15.5  # bullet, formula, title font sizes
LH = 17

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


def rect(x, y, w, h, fill, stroke="none", sw=1.4, r=4, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def txt(x, y, s, fs, weight="400", anchor="start", italic=False, fill=INK):
    it = ' font-style="italic"' if italic else ""
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{SERIF}" font-size="{fs}" font-weight="{weight}" '
               f'fill="{fill}" text-anchor="{anchor}"{it}>{escape(s)}</text>')


def head(x, y, direction="down"):
    pts = {"down": f"{x - 5.5:.1f},{y - 10:.1f} {x + 5.5:.1f},{y - 10:.1f} {x:.1f},{y:.1f}",
           "right": f"{x - 10:.1f},{y - 5.5:.1f} {x - 10:.1f},{y + 5.5:.1f} {x:.1f},{y:.1f}"}[direction]
    out.append(f'<polygon points="{pts}" fill="{LINE}"/>')


def path(pts, sw=1.8, dash=None):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<path d="{d}" stroke="{LINE}" stroke-width="{sw}" fill="none" stroke-linejoin="round"{ds}/>')


def vlink(x, y1, y2, dash=None):
    path([(x, y1), (x, y2 - 1)], dash=dash)
    head(x, y2)


def hlink(x1, x2, y):
    path([(x1, y), (x2 - 1, y)])
    head(x2, y, "right")


def branch(px, py, children, bus_y=None):
    """Parent bottom-centre (px, py) fans out to each child top-centre (cx, cy)."""
    bus_y = bus_y if bus_y is not None else (py + min(cy for _, cy in children)) / 2
    path([(px, py), (px, bus_y)])
    xs = [cx for cx, _ in children] + [px]
    path([(min(xs), bus_y), (max(xs), bus_y)])
    for cx, cy in children:
        path([(cx, bus_y), (cx, cy - 1)])
        head(cx, cy)


def merge(parents, cx, cy, bus_y=None, dash=None):
    """Several parent bottoms join a bus that drops into one child top-centre (cx, cy)."""
    bus_y = bus_y if bus_y is not None else (max(py for _, py in parents) + cy) / 2
    for px, py in parents:
        path([(px, py), (px, bus_y)], dash=dash)
    xs = [px for px, _ in parents] + [cx]
    path([(min(xs), bus_y), (max(xs), bus_y)], dash=dash)
    path([(cx, bus_y), (cx, cy - 1)], dash=dash)
    head(cx, cy)


# ---------------------------------------------------------------- boxes
# items: "bullet" | ("f", formula) | ("b", bold bullet) | ("t", centred line)

def _lines(title, items, w, solid):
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
    ls = _lines(title, items, w, solid)
    nt = sum(1 for k, _ in ls if k == "title")
    nfb = sum(1 for i, (k, _) in enumerate(ls) if k == "f" and (i == 0 or ls[i - 1][0] != "f"))
    body = len(ls) - nt
    return 10 + nt * (21 if solid else 19) + (6 if body else 0) + body * LH + nfb * 8 + 8


def box(x, y, w, title, items, theme, h=None, solid=False, dash=None):
    """theme = (pastel fill, stroke colour). solid=True fills with the stroke colour, white text."""
    fill, stroke = theme
    h = h or box_h(title, items, w, solid)
    rect(x, y, w, h, stroke if solid else fill, stroke, 1.5, 5, dash)
    ink = "#FFFFFF" if solid else INK
    ls = _lines(title, items, w, solid)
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


def panel(x, y, w, h, label, theme, fill_alpha_hex="#FBFBFB"):
    """Grouping panel with a label at its top-left."""
    _, stroke = theme
    rect(x, y, w, h, fill_alpha_hex, stroke, 1.6, 8)
    txt(x + 14, y + 24, label, 17, "700", fill=stroke)


def save(path_, W, H):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{int(H)}" viewBox="0 0 {W} {int(H)}">\n'
           f'<rect x="0" y="0" width="{W}" height="{int(H)}" fill="#FFFFFF"/>\n' + "\n".join(out) + "\n</svg>\n")
    Path(path_).write_text(svg, encoding="utf-8")
    print(f"wrote {path_} ({W}x{int(H)})")
