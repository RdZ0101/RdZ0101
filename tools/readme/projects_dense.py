"""Project cards in dense ASCII: a shaded price chart that plots itself, and cars passing a road sensor."""
import math
import random
from common import svg_open, write, f
from asc import discrete
from dense import Canvas, css, box, circle, capsule, runs, char_for, STEEL, ORANGE

random.seed(5)
W, H = 480, 220
CW, CH = 4, 8
COLS, ROWS = W // CW, H // CH
DUR = 8.0


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def frame_cells():
    cv = Canvas(CW, CH)
    for c in range(1, COLS - 1):
        cv.cells[(c, 0)] = ("-", "d")
        cv.cells[(c, ROWS - 1)] = ("-", "d")
    for r in range(1, ROWS - 1):
        cv.cells[(0, r)] = ("|", "d")
        cv.cells[(COLS - 1, r)] = ("|", "d")
    for k in ((0, 0), (COLS - 1, 0), (0, ROWS - 1), (COLS - 1, ROWS - 1)):
        cv.cells[k] = ("+", "g")
    return cv


def header(title, tag, desc):
    out = f'<text x="14" y="26" class="t o">{esc(title)}</text>'
    out += f'<text x="{W - 14}" y="26" text-anchor="end" class="s g">[{esc(tag)}]</text>'
    out += f'<text x="14" y="46" class="s w">{esc(desc)}</text>'
    return out


def card_css():
    return css(CW, CH) + ".t{font-size:16px;font-weight:700}.s{font-size:12.5px}"


# ---------------- HousingProject ----------------
def housing():
    cv = frame_cells()
    c0, c1 = 4, COLS - 5
    base_r, top_r = ROWS - 3, 10
    split = int(c0 + (c1 - c0) * 0.7)
    vals = []
    n = c1 - c0
    for i in range(n):
        u = i / n
        v = 0.18 + 0.5 * u + 0.07 * math.sin(i / 3.1) + 0.04 * math.sin(i / 1.7)
        if c0 + i >= split:
            v = vals[split - c0 - 1] + 0.006 * (c0 + i - split + 1)
        vals.append(v)
    lo, hi = min(vals), max(vals)
    vals = [0.06 + 0.94 * (v - lo) / (hi - lo) for v in vals]
    for i, c in enumerate(range(c0, c1)):
        top = base_r - vals[i] * (base_r - top_r)
        fc = c >= split
        for r in range(int(top), base_r + 1):
            depth = (r - top) / max(1.0, base_r - top)
            if r == int(top):
                ch, cls = ("#" if not fc else "@"), ("w" if not fc else "j")
            else:
                ch = char_for(0.75 - 0.7 * depth, solid=depth < 0.35)
                cls = ("g" if depth < 0.4 else "d") if not fc else ("o" if depth < 0.4 else "o1")
            cv.cells[(c, r)] = (ch, cls)
    for c in range(c0, c1, 2):
        cv.cells[(c, base_r + 1)] = ("_", "d")
    chart = runs({k: v for k, v in cv.cells.items() if 9 <= k[1] < ROWS - 1 and 0 < k[0] < COLS - 1}, CW, CH)
    border = runs({k: v for k, v in cv.cells.items() if not (9 <= k[1] < ROWS - 1 and 0 < k[0] < COLS - 1)}, CW, CH)
    # a black shutter slides right in one-cell steps, revealing the chart as if plotted, then holds
    x0, x1 = c0 * CW, c1 * CW
    steps = c1 - c0
    t_plot = 3.2
    xs = [x0 + i * CW for i in range(steps + 1)]
    kt = [0.3 / DUR + i * (t_plot / steps) / DUR for i in range(steps + 1)]
    vals_s = ";".join(f(x) for x in [x0] + xs + [x1, x0])
    kts = ";".join(f"{k:.4f}" for k in [0] + kt + [(DUR - 0.4) / DUR, 1])
    shutter = (f'<rect x="{x0}" y="{9 * CH}" width="{x1 - x0}" height="{(ROWS - 10) * CH}" fill="#000">'
               f'<animate attributeName="x" calcMode="discrete" dur="{f(DUR)}s" repeatCount="indefinite" '
               f'keyTimes="{kts}" values="{vals_s}"/></rect>')
    legend = (f'<text x="{W - 14}" y="66" text-anchor="end" class="s"><tspan class="g">price </tspan>'
              f'<tspan class="o">forecast</tspan></text>')
    out = svg_open(W, H, "HousingProject",
                   "HousingProject: housing market analysis and price forecasting. Written in Python.", card_css())
    out += header("HousingProject", "Python", "Housing market analysis and price forecasting.") + legend
    out += f'<g class="live">{chart}{shutter}</g><g class="still">{chart}</g>{border}</svg>'
    return write("project-housing.svg", out)


# ---------------- Traffic-Flow-prediction ----------------
def car_cells(mat):
    cv = Canvas(CW, CH)
    cv.paint(box(0, 16, 96, 38, rad=7, bevel=5), mat)
    cv.paint(box(22, 0, 70, 20, rad=7, bevel=4), mat, scale=0.85)
    for x in (22, 74):
        cv.paint(circle(x, 40, 9), STEEL, scale=0.9)
    return cv.cells


def traffic():
    cv = frame_cells()
    road_top, road_bot = 8, 24
    for c in range(1, COLS - 1):
        cv.cells[(c, road_top)] = ("=", "g")
        cv.cells[(c, road_bot)] = ("=", "g")
        if c % 8 < 4:
            cv.cells[(c, (road_top + road_bot) // 2)] = ("-", "d")
    sensor_c = COLS // 2
    for c in range(sensor_c - 6, sensor_c + 7):
        cv.cells[(c, road_bot - 1)] = ("#", "d")
    out = svg_open(W, H, "Traffic-Flow-prediction",
                   "Traffic-Flow-prediction: traffic flow prediction using ML and DL. Written in Jupyter Notebook.",
                   card_css())
    out += runs(cv.cells, CW, CH)
    out += header("Traffic-Flow-prediction", "Jupyter", "Traffic flow prediction using ML and DL.")
    out += f'<text x="{W - 50}" y="{(road_top - 1) * CH + 2}" text-anchor="end" class="s g">loop sensor</text>'
    # two cars, one per lane, stepping one cell at a time
    lanes = [((road_top + 1) * CH + 2, ORANGE, 0.0, 1), ((road_top + 9) * CH, STEEL, DUR / 2, 1)]
    live, still, lamp = "", "", []
    span = W + 110
    nsteps = span // CW
    for y, mat, off, _ in lanes:
        body = runs(car_cells(mat), CW, CH)
        xs, kts = [], []
        for i in range(nsteps):
            t = (off + i * DUR / nsteps) % DUR
            kts.append(t)
            xs.append(-100 + i * CW)
        order = sorted(zip(kts, xs))
        if order[0][0] > 0:
            order.insert(0, (0.0, order[-1][1]))
        vals = ";".join(f"{x},{f(y)}" for _, x in order)
        kt = ";".join(f"{t / DUR:.4f}" for t, _ in order)
        live += (f'<g><animateTransform attributeName="transform" type="translate" calcMode="discrete" '
                 f'dur="{f(DUR)}s" repeatCount="indefinite" keyTimes="{kt}" values="{vals}"/>{body}</g>')
        # lamp lit while this car's body covers the sensor
        a = (off + ((sensor_c * CW - 6 * CW - 96) + 100) / CW * DUR / nsteps) % DUR
        lamp.append((a, a + (96 + 12 * CW) / CW * DUR / nsteps))
        still += f'<g transform="translate({f(140 if off == 0 else 300)},{f(y)})">{body}</g>'
    on = []
    for a, b in lamp:
        on += [(a, min(b, DUR))] + ([(0, b - DUR)] if b > DUR else [])
    lamp_x = W - 44
    lamp_y = (road_top - 1) * CH + 2
    live += (f'<text x="{lamp_x}" y="{lamp_y}" class="s d">[ ]</text>'
             f'<g opacity="0">{discrete(on, DUR)}<text x="{lamp_x}" y="{lamp_y}" class="s y">[*]</text></g>')
    out += f'<g class="live">{live}</g><g class="still">{still}</g></svg>'
    return write("project-traffic.svg", out)


if __name__ == "__main__":
    housing()
    traffic()
