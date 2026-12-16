"""Dense ASCII hero: a ceiling arm welds DOMINIC on a belt conveyor while a floor arm spray-paints
'I design systems.' onto a nameplate.

Everything is drawn with characters on a 5x10 px grid; shading comes from character density.
"""
import math
import random
from common import svg_open, write, Track, LIN, f
from asc import discrete, frame
from dense import (Canvas, css, circle, capsule, box, runs, occluder, text, char_for,
                   ORANGE, STEEL, DIMSTEEL, HOT)

random.seed(11)
CW, CH = 5, 10
W, H = 1000, 440
COLS, ROWS = W // CW, H // CH
DUR = 18.0
FPS = 12

# ---------------- layout (px) ----------------
LET_Y0 = 130                # name letters: y 130..230, font pixel = 3 cols x 2 rows
PX_C, PX_R = 3, 2
STATION_X = 185             # left edge of the letter under the torch
PITCH = 90                  # letter pitch on the belt (18 cols)
BELT_Y = 230                # top run y 230..240, bottom run 250..260
PUL_Y, PUL_R = 245, 15
PUL_X = (35, 965)
PLATE = (190, 294, 810, 398)
SIG_R0 = 31                 # signature glyph rows; 1 cell per font pixel
TORCH = 34
MOTOR = (14, 328, 78, 398)
MOTOR_C = (46, 363)
CEIL_Y = 10                 # ceiling rail y 4..12

FONT5 = {
    "D": ["####.", "#...#", "#...#", "#...#", "####."],
    "O": [".###.", "#...#", "#...#", "#...#", ".###."],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#"],
    "C": [".####", "#....", "#....", "#....", ".####"],
}
FONT7 = {
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "d": ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"],
    "e": [".....", ".....", ".###.", "#...#", "#####", "#....", ".###."],
    "s": [".....", ".....", ".####", "#....", ".###.", "....#", "####."],
    "i": [".#.", "...", "##.", ".#.", ".#.", ".#.", "###"],
    "g": [".....", ".####", "#...#", "#...#", ".####", "....#", ".###."],
    "n": [".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"],
    "y": [".....", "#...#", "#...#", "#...#", ".####", "....#", ".###."],
    "t": [".#..", ".#..", "####", ".#..", ".#..", ".#..", "..##"],
    "m": [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#...#"],
    ".": ["..", "..", "..", "..", "..", "##", "##"],
    " ": ["...", "...", "...", "...", "...", "...", "..."],
    ">": ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
}
NAME = "DOMINIC"
SIG = "I design systems."
SIG_X = []                  # column offset of each signature glyph (proportional widths, 1-col gap)
_x = 0
for _ch in SIG:
    SIG_X.append(_x)
    _x += len(FONT7[_ch][0]) + 1
SIG_W = _x - 1
SIG_C0 = (PLATE[0] + PLATE[2]) // 2 // CW - SIG_W // 2 + 4
PROMPT_C = SIG_C0 - 8
COOL = "#E3E6EA"


# ---------------- arms ----------------
class Arm:
    """A two-link arm on a carriage. Floor arms stand on a rail; ceiling arms hang from one."""

    def __init__(self, shoulder_y, rail_y, l1, l2, offset, lo, hi, ceiling, park, torch=TORCH, tool="torch"):
        self.sy, self.rail_y, self.l1, self.l2 = shoulder_y, rail_y, l1, l2
        self.offset, self.lo, self.hi, self.ceiling = offset, lo, hi, ceiling
        self.park, self.torch, self.tool = park, torch, tool
        self.events = [(0.0, park)]

    def carriage_for(self, tx):
        return max(self.lo, min(self.hi, tx + self.offset))

    def joints(self, tip):
        bx = self.carriage_for(tip[0])
        wx, wy = tip[0], tip[1] - self.torch
        dx, dy = wx - bx, wy - self.sy
        L1, L2 = self.l1, self.l2
        d = max(abs(L1 - L2) + 1, min(L1 + L2 - 0.5, math.hypot(dx, dy)))
        c2 = (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)
        a2 = -math.acos(max(-1, min(1, c2)))
        a1 = math.atan2(dy, dx) - math.atan2(L2 * math.sin(a2), L1 + L2 * math.cos(a2))
        sh = (bx, self.sy)
        el = (sh[0] + L1 * math.cos(a1), sh[1] + L1 * math.sin(a1))
        wr = (el[0] + L2 * math.cos(a1 + a2), el[1] + L2 * math.sin(a1 + a2))
        return bx, sh, el, wr

    def at(self, t, tip):
        self.events.append((t, tip))

    def pose_at(self, tt):
        ev = self.events + [(DUR, self.park)]
        for (t0, p0), (t1, p1) in zip(ev, ev[1:]):
            if t0 <= tt < t1:
                u = (tt - t0) / (t1 - t0)
                u = u * u * (3 - 2 * u)
                return (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u)
        return self.park

    def canvas(self, tip):
        bx, sh, el, wr = self.joints(tip)
        cv = Canvas(CW, CH)
        if self.ceiling:
            cv.paint(box(bx - 36, self.rail_y - 4, bx + 36, self.rail_y + 12, rad=3, bevel=4), STEEL)
            cv.paint(box(bx - 18, self.rail_y + 12, bx + 18, self.sy, rad=2, bevel=5), STEEL, scale=0.85)
            r1, r2, jr = 16, 13, (18, 15, 11)
        else:
            cv.paint(box(bx - 36, self.rail_y - 12, bx + 36, self.rail_y + 4, rad=3, bevel=4), STEEL)
            cv.paint(box(bx - 20, self.sy, bx + 20, self.rail_y - 12, rad=2, bevel=5), STEEL, scale=0.85)
            r1, r2, jr = 19, 15, (21, 17, 12)
        cv.paint(capsule(*sh, *el, r1), ORANGE)
        cv.paint(capsule(*el, *wr, r2), ORANGE)
        if self.tool == "spray":                                                             # spray gun
            cv.paint(capsule(wr[0], wr[1], tip[0], tip[1] - 12, 6), STEEL)
            cv.paint(box(tip[0] - 7, tip[1] - 14, tip[0] + 7, tip[1] - 2, rad=2, bevel=2), ORANGE, scale=1.1)
        else:                                                                                # welding torch
            cv.paint(capsule(wr[0], wr[1], tip[0], tip[1] - 4, 5), STEEL)
        for pt, r in zip((sh, el, wr), jr):
            cv.paint(circle(pt[0], pt[1], r), STEEL, scale=1.05)
            cv.paint(circle(pt[0], pt[1], r * 0.45), ORANGE, scale=1.2)
        return cv.cells

    def frames(self):
        frames, cur, start = [], None, 0.0
        for i in range(int(DUR * FPS) + 1):
            tt = i / FPS
            cells = self.canvas(self.pose_at(tt))
            key = occluder(cells, CW, CH) + runs(cells, CW, CH)
            if key != cur:
                if cur is not None:
                    frames.append((cur, start, tt))
                cur, start = key, tt
        frames.append((cur, start, DUR))
        merged = {}
        for content, a, b in frames:
            merged.setdefault(content, []).append((a, b))
        return "".join(frame(c, iv, DUR) for c, iv in merged.items()), len(merged)


TOP = Arm(shoulder_y=70, rail_y=CEIL_Y + 4, l1=108, l2=108, offset=190, lo=140, hi=870, ceiling=True,
          park=(680.0, 122.0), torch=60)
BOT = Arm(shoulder_y=376, rail_y=412, l1=180, l2=160, offset=190, lo=130, hi=870, ceiling=False,
          park=(760.0, 276.0), torch=30, tool="spray")

# ---------------- choreography ----------------
arcs = []             # (t0, t1, tip)
belt_steps = []
weld_rows = {}        # (letter, font row) -> t
sig_times = {}
t = 0.0
LET_CX = STATION_X + 5 * PX_C * CW / 2
for step in range(len(NAME)):
    li = len(NAME) - 1 - step
    lift = (LET_CX, LET_Y0 - 14)
    t += 0.3
    TOP.at(t, lift)
    for k in range(PITCH // CW):
        t += 0.03
        belt_steps.append(t)
    TOP.at(t, lift)
    for r in range(5):
        tip = (LET_CX, LET_Y0 + (r + 0.5) * PX_R * CH)
        t += 0.12
        TOP.at(t, tip)
        weld_rows[(li, r)] = t
        arcs.append((t, t + 0.14, tip))
        t += 0.14
        TOP.at(t, tip)
WELD_END = t
TOP.at(t + 0.9, TOP.park)
sprays = []           # (t0, t1, tip)
t = 0.6
BOT.at(t, BOT.park)
SPRAY_Y = SIG_R0 * CH - 14                  # nozzle hovers just above the glyph row
t += 0.8
BOT.at(t, ((SIG_C0 - 4) * CW, SPRAY_Y))
for i, chh in enumerate(SIG):
    tip = ((SIG_C0 + SIG_X[i] + len(FONT7[chh][0]) / 2) * CW, SPRAY_Y)
    t += 0.12
    BOT.at(t, tip)
    if chh != " ":
        sig_times[i] = t
        sprays.append((t, t + 0.42, tip))
        t += 0.42
        BOT.at(t, tip)
SIG_END = t
t += 0.9
BOT.at(t, BOT.park)
PARK_T = max(t, WELD_END + 0.9)
assert PARK_T < DUR - 1.2, PARK_T
print("weld end", round(WELD_END, 2), "sig end", round(SIG_END, 2), "park", round(PARK_T, 2))


def arc_frames():
    """Arc flash and sparks: a hot halo at the torch tip plus particles, redrawn every 1/FPS s."""
    out = []
    for (t0, t1, tip) in arcs:
        tt = t0
        while tt < t1 - 1e-6:
            b = min(t1, tt + 1 / FPS)
            cv = Canvas(CW, CH)
            tc, tr = int(tip[0] // CW), int(tip[1] // CH)
            for dc in range(-6, 7):
                for dr in range(-2, 3):
                    d = math.hypot(dc * CW, dr * CH)
                    if d < 30 and random.random() < 1.1 - d / 30:
                        v = 1.0 - d / 32
                        cv.cells[(tc + dc, tr + dr)] = (char_for(v), "h" if v > 0.8 else "y")
            for _ in range(9):
                ang = random.uniform(-math.pi, 0.2)
                dist = random.uniform(30, 75)
                c = tc + int(math.cos(ang) * dist / CW)
                r = tr + int(math.sin(ang) * dist / CH) + random.choice((0, 1))
                cv.cells[(c, r)] = (random.choice("*'.`+"), random.choice("yyj"))
            out.append(frame(runs(cv.cells, CW, CH, gap=0), [(tt, b)], DUR))
            tt = b
    return "".join(out)


def spray_frames():
    """Paint mist: a cone of fine characters fanning down from the nozzle over the glyph being painted."""
    out = []
    for (t0, t1, tip) in sprays:
        tt = t0
        while tt < t1 - 1e-6:
            b = min(t1, tt + 1 / FPS)
            cv = Canvas(CW, CH)
            tc, tr = int(tip[0] // CW), int(tip[1] // CH)
            for dr in range(1, 9):
                half = 1 + dr * 0.55
                for dc in range(-int(half) - 1, int(half) + 2):
                    if abs(dc) <= half and random.random() < 0.55 - dr * 0.03:
                        cv.cells[(tc + dc, tr + dr)] = (random.choice(".,:'`"), random.choice(("j", "o", "y")))
            out.append(frame(runs(cv.cells, CW, CH, gap=1), [(tt, b)], DUR))
            tt = b
    return "".join(out)


# ---------------- static machinery ----------------
def back_wall(cv):
    """A faint dot field over the whole frame, brighter around the weld station, so the cell reads as one image."""
    for r in range(ROWS - 2):
        for c in range(COLS):
            x, y = c * CW, r * CH
            glow = max(0.0, 1 - math.hypot((x - 260) / 520, (y - 200) / 300))
            v = 0.12 + 0.5 * glow * glow
            if (c * 7 + r * 13) % 5 < 4 * v + 0.6:
                cv.cells[(c, r)] = (".,:"[min(2, int(v * 4))], "z")


def static_canvas():
    cv = Canvas(CW, CH)
    back_wall(cv)
    # floor: a fading dot field gives the cell depth
    for c in range(COLS):
        cv.cells[(c, ROWS - 1)] = ("_", "d")
        if c % 3 == 0:
            cv.cells[(c, ROWS - 2)] = (".", "d")
    # conveyor legs and brace
    for x in (110, 890):
        cv.paint(box(x - 6, 260, x + 6, 420, bevel=3), DIMSTEEL, scale=0.8)
    cv.paint(capsule(110, 380, 890, 380, 3), DIMSTEEL, scale=0.6)
    # floor rail and ceiling rail the two carriages ride on, the ceiling rail on hangers
    cv.paint(box(120, BOT.rail_y, 940, BOT.rail_y + 8, bevel=2), STEEL, scale=0.75)
    cv.paint(box(20, CEIL_Y - 6, 980, CEIL_Y + 2, bevel=2), STEEL, scale=0.75)
    # motor with cooling fins and a drive belt up to the left pulley
    cv.paint(box(*MOTOR, rad=4, bevel=6), STEEL, scale=0.9)
    for k in range(4):
        y = MOTOR[1] + 10 + k * 15
        cv.paint(box(MOTOR[0] - 8, y, MOTOR[0], y + 7, bevel=2), DIMSTEEL)
    cv.paint(capsule(MOTOR_C[0] - 12, MOTOR_C[1], PUL_X[0] - 14, PUL_Y, 2), DIMSTEEL)
    cv.paint(capsule(MOTOR_C[0] + 12, MOTOR_C[1], PUL_X[0] + 14, PUL_Y, 2), DIMSTEEL)
    # nameplate the signature gets welded onto
    x0, y0, x1, y1 = PLATE
    cv.paint(box(x0, y0, x1, y1, rad=6, bevel=7), STEEL, scale=0.78, amb=0.62, dif=0.5, hollow=True)
    for x, y in ((x0 + 14, y0 + 13), (x1 - 14, y0 + 13), (x0 + 14, y1 - 13), (x1 - 14, y1 - 13)):
        cv.paint(circle(x, y, 5), STEEL)
    for r, row in enumerate(FONT7[">"]):
        for c, p in enumerate(row):
            if p == "#":
                cv.cells[(PROMPT_C + c, SIG_R0 + r)] = ("#", "o")
    return cv.cells


def spokes(cv, cx, cy, r, k, mat):
    cv.paint(circle(cx, cy, r), mat, scale=0.9)
    cv.erase([key for key in list(cv.cells) if math.hypot(key[0] * CW + 2.5 - cx, key[1] * CH + 5 - cy) < r - 5])
    for s in range(2):
        a = math.radians(k * 22.5 + s * 90)
        cv.paint(capsule(cx - math.cos(a) * (r - 3), cy - math.sin(a) * (r - 3),
                         cx + math.cos(a) * (r - 3), cy + math.sin(a) * (r - 3), 2.5), ORANGE, scale=1.1)


def belt_state(k):
    cv = Canvas(CW, CH)
    for c in range(PUL_X[0] // CW + 2, PUL_X[1] // CW - 2):
        top = (c - k) % 4 == 0
        bot = (c + k) % 4 == 0
        cv.cells[(c, BELT_Y // CH)] = ("#" if top else "=", "g" if top else "d")
        cv.cells[(c, BELT_Y // CH + 2)] = ("-" if bot else "_", "d")
    for x in range(160, 860, 70):
        cv.cells[(x // CW, BELT_Y // CH + 1)] = ("o", "d")
    for x in PUL_X:
        spokes(cv, x, PUL_Y, PUL_R, k, STEEL)
    spokes(cv, MOTOR_C[0], MOTOR_C[1], 14, k, STEEL)
    return runs(cv.cells, CW, CH)


def belt_live():
    changes = [(0.0, 0)] + [(ts, (i + 1) % 4) for i, ts in enumerate(belt_steps)]
    out = ""
    for k in range(4):
        iv = [(t0, t1) for (t0, s0), (t1, _) in zip(changes, changes[1:] + [(DUR, None)]) if s0 == k]
        out += frame(belt_state(k), iv, DUR)
    return out


# ---------------- welded parts ----------------
def letter_cells(chh):
    """Shaded block letter: each font pixel is a 3x2 cell block with a bevel (lit top/left, dark bottom/right)."""
    g = FONT5[chh]
    on = lambda r, c: 0 <= r < 5 and 0 <= c < 5 and g[r][c] == "#"
    rows = {}
    for r in range(5):
        for c in range(5):
            if not on(r, c):
                continue
            for i in range(PX_R):
                for j in range(PX_C):
                    b = 0.78
                    if i == 0 and not on(r - 1, c) or j == 0 and not on(r, c - 1):
                        b = 1.0
                    elif i == PX_R - 1 and not on(r + 1, c) or j == PX_C - 1 and not on(r, c + 1):
                        b = 0.45
                    rows.setdefault(r, {})[(c * PX_C + j, r * PX_R + i)] = (char_for(b, solid=True), None)
    return rows


def hot_fill(tw, cool_to=COOL, t_cool=3.0):
    return Track(DUR, "#FFFFFF").hold(tw).to(tw + 0.25, "#FFE08A", LIN).to(tw + 0.9, "#F26522", LIN) \
        .to(tw + t_cool, cool_to, LIN).anim("fill")


def letters_live():
    out = ""
    oy = LET_Y0
    for li, chh in enumerate(NAME):
        ox = STATION_X + PITCH * li - PITCH * len(NAME)
        for r, cells in letter_cells(chh).items():
            tw = weld_rows[(li, r)]
            raw = {k: (v[0], "d") for k, v in cells.items()}
            out += f'<g>{discrete([(0, tw)], DUR)}{runs(raw, CW, CH, ox, oy)}</g>'
            out += (f'<g opacity="0" fill="#FFFFFF">{discrete([(tw, DUR)], DUR)}{hot_fill(tw)}'
                    f'{runs(cells, CW, CH, ox, oy, cls_override="")}</g>')
    tr = Track(DUR, 0)
    for i, ts in enumerate(belt_steps):
        tr.jump(ts, (i + 1) * CW)
    tr.hold(DUR)
    return f'<g>{tr.smil("animateTransform", "transform", chr(116) + "ype=" + chr(34) + "translate" + chr(34))}{out}</g>'


def letters_still():
    out = ""
    for li, chh in enumerate(NAME):
        for cells in letter_cells(chh).values():
            out += runs({k: (v[0], "w") for k, v in cells.items()}, CW, CH, STATION_X + PITCH * li, LET_Y0)
    return out


def glyph_cells(chh, i):
    cells = {}
    for r, row in enumerate(FONT7.get(chh, ["....."] * 7)):
        for c, p in enumerate(row):
            if p == "#":
                cells[(SIG_C0 + SIG_X[i] + c, SIG_R0 + r)] = "#"
    return cells


def signature_live():
    out = ""
    for i, chh in enumerate(SIG):
        if chh == " ":
            continue
        cells = glyph_cells(chh, i)
        tw = sig_times[i]
        out += f'<g>{discrete([(0, tw)], DUR)}{runs({k: (".", "d") for k in cells}, CW, CH)}</g>'
        coats = ((tw, tw + 0.14, ":", "o1"), (tw + 0.14, tw + 0.28, "+", "o"), (tw + 0.28, DUR, "#", "o"))
        for a, b, chh_, cls in coats:
            out += frame(runs({k: (chh_, cls) for k in cells}, CW, CH), [(a, b)], DUR)
    cur_iv, tt = [], SIG_END + 0.3
    while tt < DUR - 0.2:
        cur_iv.append((tt, tt + 0.45))
        tt += 0.9
    cur = {(SIG_C0 + SIG_W + 2 + c, SIG_R0 + 6): ("_", "o") for c in range(4)}
    out += frame(runs(cur, CW, CH), cur_iv, DUR)
    return out


def signature_still():
    cells = {}
    for i, chh in enumerate(SIG):
        cells.update({k: ("#", "o") for k in glyph_cells(chh, i)})
    return runs(cells, CW, CH)


def build():
    out = svg_open(W, H, "Robot arms welding and painting",
                   "Dense ASCII animation: a robot arm hanging from the ceiling welds the letters DOMINIC on a "
                   "belt conveyor while a floor-mounted arm spray-paints the words I design systems onto a nameplate.",
                   css(CW, CH) + "path{fill:#000}")
    out += runs(static_canvas(), CW, CH)
    top, n1 = TOP.frames()
    bot, n2 = BOT.frames()
    out += f'<g class="live">{belt_live()}{letters_live()}{signature_live()}{top}{bot}{arc_frames()}{spray_frames()}</g>'
    still = belt_state(0) + letters_still() + signature_still()
    for arm in (TOP, BOT):
        park = arm.canvas(arm.park)
        still += occluder(park, CW, CH) + runs(park, CW, CH)
    out += f'<g class="still">{still}</g></svg>'
    print("arm frames", n1, n2)
    return write("weld-cell-hero.svg", out)


if __name__ == "__main__":
    build()
