"""Skills: every tool logo drawn as coloured dense ASCII, one row per category, all in one image.

Logo colours/coverage come from icons_grid.json (sampled once by raster.html). On load the logos appear
left to right, one row after another; then the image rests.
"""
import json
import os
from common import svg_open, write, f
from dense import css, COLORS, RAMP
from icons import ROWS

HERE = os.path.dirname(os.path.abspath(__file__))
GRID = json.load(open(os.path.join(HERE, "icons_grid.json"), encoding="utf-8"))

CW, CH = 4, 8
LOGO_C, LOGO_R = 20, 10
W = 1000
PITCH = 90
ROW_H = 138
TOP = 6
SWEEP = 1.2             # seconds for a row to fill in
STAGGER = 0.35


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def shade(hexcol):
    """Quantise to 12-bit colour and lift very dark logo colours so they read on black."""
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (0, 2, 4))
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    if lum < 0.32:
        k = 0.75
        r, g, b = (int(v + (227 - v) * k) for v in (r, g, b))
        lum = 0.75
    q = lambda v: "0123456789abcdef"[min(15, round(v / 17))]
    return f"#{q(r)}{q(g)}{q(b)}", lum


def logo(name, x, y):
    """Return markup for one logo at (x, y) top-left: a <text> per row, a <tspan> per colour run."""
    out = []
    for r, row in enumerate(GRID[name]):
        pts = []
        for c, cell in enumerate(row.split()):
            a = int(cell[-1])
            if a >= 1:
                col, lum = shade(cell[:6])
                cov = (a / 9) ** 0.5          # lift thin strokes
                pts.append((c, RAMP[max(2, min(10, round(cov * (0.6 + 0.4 * lum) * 10)))], col))
        runs = []
        for c, ch, col in pts:
            if runs and runs[-1][2] == col and c - runs[-1][3] <= 2:
                st, s0, _, last = runs[-1]
                runs[-1] = (st, s0 + " " * (c - last - 1) + ch, col, c)
            else:
                runs.append((c, ch, col, c))
        runs = [(c, s0, col) for c, s0, col, _ in runs]
        spans = "".join(
            f'<tspan x="{f(x + c * CW)}" fill="{col}"{f" textLength={chr(34)}{len(s) * CW}{chr(34)}" if len(s) > 4 else ""}>{esc(s)}</tspan>'
            for c, s, col in runs)
        if spans:
            out.append(f'<text y="{f(y + r * CH + 6)}">{spans}</text>')
    return "".join(out)


def build():
    cats = list(ROWS.values())
    H = TOP + ROW_H * len(cats)
    alt = "; ".join(f"{label}: {', '.join(n for _, n in items)}" for label, items in cats)
    out = svg_open(W, H, "Languages and tools", alt + ".",
                   css(CW, CH) + ".n{font-size:11.5px}.h{font-size:13px}.b{font-size:13.33px}")
    live, still = [], []
    for k, (label, items) in enumerate(cats):
        y0 = TOP + k * ROW_H
        n = len(items)
        x0 = W / 2 - (n - 1) * PITCH / 2
        logo_y = y0 + 22
        name_y = logo_y + LOGO_R * CH + 18
        # heading with a dotted leader to the right edge
        lab = label.lower()
        lead = "." * int(max(0, (980 - 10 - (len(lab) + 1) * 7.8) // 7.8))
        out += (f'<text x="10" y="{f(y0 + 13)}" class="h"><tspan class="w">{esc(lab)} </tspan>'
                f'<tspan class="d">{lead}</tspan></text>')
        t0 = 0.3 + k * STAGGER * 2
        for i, (icon, name) in enumerate(items):
            cx = x0 + i * PITCH
            g = logo(icon, cx - LOGO_C * CW / 2, logo_y)
            nm = f'<text x="{f(cx)}" y="{f(name_y)}" text-anchor="middle" class="n g">{esc(name.lower())}</text>'
            still.append(g + nm)
            tb = t0 + SWEEP * i / max(1, n - 1)
            live.append(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{f(tb)}s" fill="freeze"/>{g}{nm}</g>')
    out += f'<g class="live">{"".join(live)}</g><g class="still">{"".join(still)}</g></svg>'
    return write("skills.svg", out)


if __name__ == "__main__":
    build()
