"""Current focus: six modules on a control panel, each with a dense ASCII pictogram and a status lamp.

On load the lamps switch on one after another and stay lit; the gear in the 'learning' module keeps turning.
"""
import math
from common import svg_open, write, f
from asc import discrete
from dense import Canvas, css, box, circle, capsule, runs, ORANGE, STEEL, DIMSTEEL

CW, CH = 4, 8
W, H = 1000, 312
MW, MH = 320, 146         # module size
GAP_X, GAP_Y = 10, 12
PIC = 80                  # pictogram drawing box, px
S = 1.5                   # pictograms are drawn S times larger than their coordinates

ITEMS = [
    ("working on", "a scheduling system", "calendar"),
    ("learning", "concurrency, DevOps", "gears"),
    ("collaborating on", "AI, IoT, computer vision", "network"),
    ("seeking help with", "agentic AI, LangChain, RAG", "robot"),
    ("ask me about", "machine learning", "chart"),
    ("fun fact", "I have a messed up sense of humor", "smile"),
]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wrap(s, n):
    lines, cur = [], ""
    for word in s.split():
        if cur and len(cur) + 1 + len(word) > n:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + [cur]


# ---------------- pictograms (drawn in a PIC x PIC box at the origin) ----------------
def calendar(cv, k=0):
    cv.paint(box(8, 16, 72, 74, rad=4, bevel=4), STEEL, scale=0.75)
    cv.paint(box(8, 16, 72, 30, rad=4, bevel=3), ORANGE)
    for x in (24, 56):
        cv.paint(capsule(x, 8, x, 22, 3.5), STEEL, scale=1.1)
    for i in range(4):
        for j in range(3):
            x, y = 18 + i * 15, 40 + j * 11
            mat = ORANGE if (i, j) == (2, 1) else STEEL
            cv.paint(box(x - 4, y - 3, x + 4, y + 3, bevel=1), mat, scale=1.2 if mat is ORANGE else 0.6)


def gear(cv, cx, cy, r, teeth, rot, mat):
    cv.paint(circle(cx, cy, r), mat)
    for t in range(teeth):
        a = rot + t * 2 * math.pi / teeth
        cv.paint(capsule(cx + math.cos(a) * r, cy + math.sin(a) * r,
                         cx + math.cos(a) * (r + 6), cy + math.sin(a) * (r + 6), 3.5), mat)
    hole = [key for key in cv.cells if math.hypot((key[0] + .5) * cv.cw - cx, (key[1] + .5) * cv.ch - cy) < r * 0.38]
    cv.erase(hole)


def gears(cv, k=0):
    gear(cv, 30, 34, 18, 8, k * math.pi / 16, ORANGE)
    gear(cv, 58, 58, 13, 6, -k * math.pi / 12 + 0.3, STEEL)


def network(cv, k=0):
    nodes = [(16, 20), (62, 16), (40, 44), (14, 66), (66, 64)]
    for a, b in ((0, 2), (1, 2), (2, 3), (2, 4), (0, 1), (3, 4)):
        cv.paint(capsule(*nodes[a], *nodes[b], 1.6), DIMSTEEL, scale=0.9)
    for i, (x, y) in enumerate(nodes):
        cv.paint(circle(x, y, 11 if i == 2 else 8), ORANGE if i == 2 else STEEL)


def robot(cv, k=0):
    cv.paint(capsule(40, 4, 40, 16, 2), STEEL)
    cv.paint(circle(40, 6, 4), ORANGE, scale=1.2)
    cv.paint(box(12, 16, 68, 62, rad=8, bevel=6), STEEL, scale=0.9)
    for x in (28, 52):
        cv.paint(circle(x, 36, 7), ORANGE, scale=1.15)
    cv.paint(box(26, 49, 54, 54, bevel=1), DIMSTEEL)
    cv.paint(box(4, 30, 12, 46, rad=2, bevel=2), STEEL, scale=0.7)
    cv.paint(box(68, 30, 76, 46, rad=2, bevel=2), STEEL, scale=0.7)
    cv.paint(box(30, 62, 50, 74, rad=2, bevel=2), STEEL, scale=0.6)


def chart(cv, k=0):
    for i, hgt in enumerate((18, 30, 26, 44, 60)):
        x = 10 + i * 13
        cv.paint(box(x, 72 - hgt, x + 10, 72, bevel=2), ORANGE if i == 4 else STEEL, scale=1.0 if i == 4 else 0.75)
    cv.paint(capsule(6, 74, 76, 74, 1.5), DIMSTEEL)


def smile(cv, k=0):
    cv.paint(circle(40, 40, 32), ORANGE, scale=0.95)
    cv.erase([key for key in cv.cells if math.hypot((key[0] + .5) * cv.cw - 40, (key[1] + .5) * cv.ch - 40) < 26])
    cv.paint(circle(29, 31, 5), STEEL, scale=1.2)
    cv.paint(capsule(46, 32, 56, 28, 2.5), STEEL, scale=1.2)        # a wink
    cv.paint(capsule(24, 50, 58, 54, 2.5), STEEL, scale=1.1)        # a slightly crooked grin
    cv.paint(capsule(58, 54, 62, 48, 2.5), STEEL, scale=1.1)


PICTO = {"calendar": calendar, "gears": gears, "network": network, "robot": robot, "chart": chart, "smile": smile}


def picto(name, ox, oy, k=0):
    cv = Canvas(CW / S, CH / S)
    PICTO[name](cv, k)
    return runs(cv.cells, CW, CH, ox, oy)


def build():
    alt = "Current focus. " + " ".join(f"{label.capitalize()}: {value}." for label, value, _ in ITEMS)
    out = svg_open(W, H, "Current focus", alt,
                   css(CW, CH) + ".l{font-size:13px}.v{font-size:15px;font-weight:600}.f{font-size:13.33px}")
    live, still = "", ""
    for i, (label, value, pic) in enumerate(ITEMS):
        col, row = i % 3, i // 3
        x0 = 4 + col * (MW + GAP_X)
        y0 = 4 + row * (MH + GAP_Y)
        # module frame drawn in characters
        cells = {}
        ncol, nrow = MW // CW, MH // CH
        x0c, y0r = int(x0 // CW), int(y0 // CH)
        for c in range(ncol):
            cells[(x0c + c, y0r)] = ("-", "d")
            cells[(x0c + c, y0r + nrow - 1)] = ("-", "d")
        for r in range(nrow):
            cells[(x0c, y0r + r)] = ("|", "d")
            cells[(x0c + ncol - 1, y0r + r)] = ("|", "d")
        for c, r in ((0, 0), (ncol - 1, 0), (0, nrow - 1), (ncol - 1, nrow - 1)):
            cells[(x0c + c, y0r + r)] = ("+", "g")
        out += runs(cells, CW, CH)
        px, py = x0c * CW + 14, y0r * CH + (MH - PIC * S) // 2
        tx = px + int(PIC * S) + 12
        if pic == "gears":
            states = [picto(pic, px, py, k) for k in range(4)]
            live += "".join(f'<g opacity="0">{discrete([(k * 0.25, (k + 1) * 0.25)], 1.0)}{s}</g>'
                            for k, s in enumerate(states))
            still += states[0]
        else:
            out += picto(pic, px, py)
        lines = wrap(value, 17)
        ty = y0r * CH + MH // 2 - (len(lines) * 20) // 2 + 2
        out += f'<text x="{tx}" y="{ty}" class="l o">{esc(label)}</text>'
        for j, line in enumerate(lines):
            out += f'<text x="{tx}" y="{ty + 22 + j * 20}" class="v w">{esc(line)}</text>'
        # status lamp in the top-right corner of the module
        lx, ly = (x0c + ncol - 6) * CW, y0r * CH + 22
        out += f'<text x="{lx}" y="{ly}" class="f d">( )</text>'
        lamp = f'<text x="{lx}" y="{ly}" class="f y">(*)</text>'
        live += f'<g opacity="0"><set attributeName="opacity" to="1" begin="{f(0.4 + i * 0.25)}s" fill="freeze"/>{lamp}</g>'
        still += lamp
    out += f'<g class="live">{live}</g><g class="still">{still}</g></svg>'
    return write("focus.svg", out)


if __name__ == "__main__":
    build()
