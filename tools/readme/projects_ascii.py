"""Project cards drawn as ASCII boxes with small character animations."""
from common import svg_open, write, f
from asc import CW, CH, css, runs, put, text, discrete, frame

CW_, CH_ = 480, 220
COLS, ROWS = 46, 10
OX, OY = (CW_ - COLS * CW) / 2, 8


def box(title, lang, desc_lines):
    cells = {}
    put(cells, 0, 0, "+" + "-" * (COLS - 2) + "+", "d")
    for r in range(1, ROWS - 1):
        cells[(0, r)] = ("|", "d")
        cells[(COLS - 1, r)] = ("|", "d")
    put(cells, 0, ROWS - 1, "+" + "-" * (COLS - 2) + "+", "d")
    out = runs(cells, OX, OY)
    out += text(2, 1, title, "o", OX, OY)
    tag = f"[{lang}]"
    out += text(COLS - 2 - len(tag), 1, tag, "g", OX, OY)
    for i, line in enumerate(desc_lines):
        out += text(2, 2 + i, line, "w", OX, OY)
    return out


def card(fname, title, lang, desc_lines, alt, anim):
    s = svg_open(CW_, CH_, title, alt, css())
    s += box(title, lang, desc_lines) + anim + "</svg>"
    return write(fname, s)


def housing_anim():
    """Price history is plotted character by character, then the forecast appears in orange."""
    dur = 7.0
    hist = [(3, 8, "_"), (4, 8, "."), (5, 8, "_"), (6, 7, "/"), (7, 7, "\\"), (8, 7, "_"), (9, 7, "_"), (10, 6, "/"),
            (11, 6, "^"), (12, 6, "\\"), (13, 6, "_"), (14, 6, "_"), (15, 5, "/"), (16, 5, "^"), (17, 5, "-"),
            (18, 5, "."), (19, 5, "_")]
    fc = [(21, 5, "-"), (23, 4, "/"), (25, 4, "-"), (27, 4, "-"), (29, 4, "-")]
    pts = [(c + 2, r, ch, "w") for (c, r, ch) in hist] + [(c + 2, r, ch, "o") for (c, r, ch) in fc]
    out = text(36, 5, "price", "g", OX, OY) + text(36, 6, "forecast", "o", OX, OY)
    t = 0.4
    for (c, r, ch, cls) in pts:
        out += frame(text(c, r, ch, cls, OX, OY), [(t, dur - 0.5)], dur)
        t += 0.18 if cls == "w" else 0.3
    # the plotting pen: a '*' that rides the latest point
    pen_iv = []
    t = 0.4
    for i, (c, r, ch, cls) in enumerate(pts):
        step = 0.18 if cls == "w" else 0.3
        pen_iv.append((c, r, t, t + step))
        t += step
    for (c, r, a, b) in pen_iv:
        out += frame(text(c, r - 1, "v", "j", OX, OY), [(a, b)], dur)
    return out


def traffic_anim():
    """Cars roll along a road; the loop sensor lights as each one passes."""
    dur = 4.0
    road_r = 7
    out = text(2, road_r + 1, "=" * (COLS - 4), "d", OX, OY)
    out += text(20, road_r + 1, "[==]", "g", OX, OY)
    car = "o=o>"
    steps = COLS - 4 + len(car)
    out_cars = ""
    for lane, (offset, cls) in enumerate([(0.0, "o"), (2.0, "w")]):
        for i in range(steps):
            c = 2 + i - len(car)
            a = (offset + i * dur / steps) % dur
            b = a + dur / steps
            visible = car[max(0, 2 - c):] if c < 2 else car
            cc = max(c, 2)
            if cc + len(visible) > COLS - 2:
                visible = visible[:COLS - 2 - cc]
            if not visible:
                continue
            ivs = [(a, min(b, dur))] + ([(0, b - dur)] if b > dur else [])
            out_cars += frame(text(cc, road_r, visible, cls, OX, OY), ivs, dur)
    # sensor lamp: lit while a car is over cols 20..23
    lit = []
    for offset in (0.0, 2.0):
        a = (offset + (20 - 2 + len(car)) * dur / steps) % dur
        lit.append((a, a + 4 * dur / steps))
    out += text(19, 5, "flow", "g", OX, OY)
    out += frame(text(24, 5, "[*]", "y", OX, OY), lit, dur)
    out += frame(text(24, 5, "[ ]", "d", OX, OY), [(0, dur)], dur)
    return out + out_cars


if __name__ == "__main__":
    card("project-housing.svg", "HousingProject", "Python",
         ["Housing market analysis and", "price forecasting."],
         "HousingProject: housing market analysis and price forecasting. Written in Python.", housing_anim())
    card("project-traffic.svg", "Traffic-Flow-prediction", "Jupyter",
         ["Traffic flow prediction using", "ML and DL."],
         "Traffic-Flow-prediction: traffic flow prediction using ML and DL. Written in Jupyter Notebook.", traffic_anim())
