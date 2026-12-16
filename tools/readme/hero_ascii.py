"""ASCII hero: a character-drawn robot arm welds DOMINIC on a conveyor, then welds 'I design systems.'"""
import math
import random
from common import svg_open, write, Track, LIN, EASE, f
from asc import CW, CH, css, runs, put, text, discrete, frame

random.seed(7)
COLS, ROWS = 96, 17
W, H = 1000, 360
OX, OY = (W - COLS * CW) / 2, 10
DUR = 23.0
FPS = 12

# ---------------- layout (rows) ----------------
LET_R0 = 3            # letters occupy rows 3..7
BELT_R = 8
ROLL_R = 9
PLATE_R = 10          # plate rows 10..12, text on row 11
SHOULDER_R = 13
FLOOR_R = 16
X0C, PITCHC = 24, 7   # letter start col at the weld station, pitch in cols
L1, L2 = 150, 132
TORCH = 2 * CH        # wrist sits two rows above the tip

FONT5 = {
    "D": ["####.", "#...#", "#...#", "#...#", "####."],
    "O": [".###.", "#...#", "#...#", "#...#", ".###."],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#"],
    "C": [".####", "#....", "#....", "#....", ".####"],
}
NAME = "DOMINIC"
SIG = "I design systems."
SIG_COL = 31
PLATE_C0, PLATE_W = 26, 44


def cx(col):
    return col * CW + CW / 2


def cy(row):
    return row * CH + CH / 2


SHOULDER_Y = cy(SHOULDER_R)


def carriage_for(tx):
    return max(cx(20), min(cx(90), tx + 120))


def ik(tip, bx):
    wx, wy = tip[0], tip[1] - TORCH
    dx, dy = wx - bx, wy - SHOULDER_Y
    d = max(abs(L1 - L2) + 1, min(L1 + L2 - 0.5, math.hypot(dx, dy)))
    c2 = (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    a2 = -math.acos(max(-1, min(1, c2)))
    a1 = math.atan2(dy, dx) - math.atan2(L2 * math.sin(a2), L1 + L2 * math.cos(a2))
    return a1, a2


# ---------------- choreography ----------------
events = []           # (t, tip, arc)
PARK = (cx(80), cy(5))
t = 0.0
events.append((t, PARK, 0))
belt_steps = []       # times of each one-cell belt step
weld_rows = {}        # (letter, row) -> t
for s in range(len(NAME)):
    li = len(NAME) - 1 - s
    lift = (cx(X0C + 2), cy(LET_R0 - 1))
    t += 0.35
    events.append((t, lift, 0))
    for k in range(PITCHC):
        t += 0.06
        belt_steps.append(t)
    events.append((t, lift, 0))
    for r in range(5):
        tip = (cx(X0C + 2), cy(LET_R0 + r))
        t += 0.14
        events.append((t, tip, 0))
        weld_rows[(li, r)] = t
        events.append((t + 0.001, tip, 1))
        t += 0.16
        events.append((t, tip, 1))
        events.append((t + 0.001, tip, 0))
WELD_END = t
sig_times = {}
t += 0.5
events.append((t, (cx(SIG_COL), cy(PLATE_R)), 0))
for i, ch in enumerate(SIG):
    tip = (cx(SIG_COL + i), cy(PLATE_R + 1))
    t += 0.08
    events.append((t, tip, 0))
    if ch != " ":
        sig_times[i] = t
        events.append((t + 0.001, tip, 1))
        t += 0.12
        events.append((t, tip, 1))
        events.append((t + 0.001, tip, 0))
SIG_END = t
t += 0.9
events.append((t, PARK, 0))
PARK_T = t
assert PARK_T < DUR - 1.5, PARK_T
print("weld end", round(WELD_END, 2), "sig end", round(SIG_END, 2), "park", round(PARK_T, 2))


def pose_at(tt):
    """Interpolated (tip, arc) at time tt with ease in/out between events."""
    for (t0, p0, a0), (t1, p1, a1) in zip(events, events[1:]):
        if t0 <= tt < t1:
            u = (tt - t0) / (t1 - t0)
            u = u * u * (3 - 2 * u)
            return (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u), a0
    return events[-1][1], 0


# ---------------- arm rasteriser ----------------
def seg_char(dx, dy):
    a = math.degrees(math.atan2(-dy, dx)) % 180
    if a < 22 or a >= 158:
        return "="
    if a < 68:
        return "/"
    if a < 112:
        return "|"
    return "\\"


def line(cells, p, q, cls, thick=0):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    ch = seg_char(dx, dy)
    n = max(2, int(L / 4))
    nx, ny = (-dy / L, dx / L) if L else (0, 0)
    for i in range(n + 1):
        x = p[0] + dx * i / n
        y = p[1] + dy * i / n
        for o in ([0] if not thick else [-thick, thick]):
            c, r = int((x + nx * o) // CW), int((y + ny * o) // CH)
            cells[(c, r)] = (ch, cls)


def arm_cells(tip, arc):
    bx = carriage_for(tip[0])
    a1, a2 = ik(tip, bx)
    sh = (bx, SHOULDER_Y)
    el = (sh[0] + L1 * math.cos(a1), sh[1] + L1 * math.sin(a1))
    wr = (el[0] + L2 * math.cos(a1 + a2), el[1] + L2 * math.sin(a1 + a2))
    cells = {}
    sc = int(bx // CW)
    put(cells, sc - 2, SHOULDER_R + 1, "/###\\", "g")
    put(cells, sc - 3, SHOULDER_R + 2, "[=====]", "g")
    line(cells, sh, el, "o", thick=5)
    line(cells, el, wr, "o", thick=0)
    tc, tr = int(tip[0] // CW), int(tip[1] // CH)
    cells[(tc, tr - 1)] = ("|", "g")
    cells[(tc, tr)] = ("V", "j" if not arc else "y")
    for p in (sh, el, wr):
        cells[(int(p[0] // CW), int(p[1] // CH))] = ("@", "j")
    if arc:
        for _ in range(5):
            dc, dr = random.choice([-3, -2, -1, 1, 2, 3]), random.choice([-1, 0, 0, 1])
            cells.setdefault((tc + dc, tr + dr), (random.choice("*+.'`"), random.choice("yyo")))
    return cells


def arm_frames():
    frames, cur, start = [], None, 0.0
    n = int(DUR * FPS)
    for i in range(n + 1):
        tt = i / FPS
        tip, arc = pose_at(tt)
        key = runs(arm_cells(tip, arc), OX, OY)
        if key != cur:
            if cur is not None:
                frames.append((cur, start, tt))
            cur, start = key, tt
    frames.append((cur, start, DUR))
    # merge identical frames into one element with several intervals
    merged = {}
    for content, a, b in frames:
        merged.setdefault(content, []).append((a, b))
    return "".join(frame(c, iv, DUR) for c, iv in merged.items()), len(merged)


# ---------------- static scene ----------------
def static_scene():
    cells = {}
    put(cells, 0, FLOOR_R, "_" * COLS, "d")
    for c in (9, 86):
        for r in range(ROLL_R, FLOOR_R):
            cells[(c, r)] = ("|", "d")
    for c in range(14, 84, 6):
        cells[(c, ROLL_R)] = ("o", "d")
    # plate
    put(cells, PLATE_C0, PLATE_R, "+" + "-" * (PLATE_W - 2) + "+", "d")
    put(cells, PLATE_C0, PLATE_R + 1, "|", "d")
    put(cells, PLATE_C0 + PLATE_W - 1, PLATE_R + 1, "|", "d")
    put(cells, PLATE_C0, PLATE_R + 2, "+" + "-" * (PLATE_W - 2) + "+", "d")
    put(cells, SIG_COL - 2, PLATE_R + 1, ">", "o")
    # motor
    put(cells, 0, 13, ".-----.", "g")
    put(cells, 0, 14, "| ( ) |", "g")
    put(cells, 0, 15, "'-----'", "g")
    for r in range(ROLL_R, 13):
        cells[(3, r)] = (":", "d")
    return runs(cells, OX, OY)


SPIN = "|/-\\"


def spinner_states():
    """State index of every spinner over time (advances one step per belt step)."""
    changes = [(0.0, 0)]
    for i, ts in enumerate(belt_steps):
        changes.append((ts, (i + 1) % 4))
    return changes


def stateful(changes, nstates, draw):
    """draw(k) -> markup for state k. Each state's group is visible while that state is active."""
    out = ""
    for k in range(nstates):
        iv = []
        for (t0, s0), (t1, _) in zip(changes, changes[1:] + [(DUR, None)]):
            if s0 == k:
                iv.append((t0, t1))
        out += frame(draw(k), iv, DUR) if iv else ""
    return out


def belt(k):
    cells = {}
    pat = ("=-" * 60)[k % 2:]
    put(cells, 2, BELT_R, "(" + SPIN[k % 4] + ")", "g")
    put(cells, 5, BELT_R, pat[:86], "w" if False else "g")
    put(cells, 91, BELT_R, "(" + SPIN[k % 4] + ")", "g")
    cells[(2, BELT_R)] = ("(", "g")
    cells[(3, BELT_R)] = (SPIN[k % 4], "j")
    cells[(92, BELT_R)] = (SPIN[k % 4], "j")
    cells[(3, 14)] = (SPIN[k % 4], "j")
    return runs(cells, OX, OY)


def belt_live():
    ch = spinner_states()
    # four spinner states x two cleat parities share the same step counter
    changes = [(t0, i % 4) for t0, i in [(c[0], j) for j, c in enumerate(ch)]]
    return stateful(changes, 4, belt)


# ---------------- letters ----------------
COOL = "#E3E6EA"


def letters_live():
    out = ""
    for li, ch in enumerate(NAME):
        col0 = X0C + PITCHC * li - PITCHC * len(NAME)
        for r, rowpat in enumerate(FONT5[ch]):
            raw = "".join("." if c == "#" else " " for c in rowpat)
            hot = "".join("#" if c == "#" else " " for c in rowpat)
            tw = weld_rows[(li, r)]
            out += f'<g>{discrete([(0, tw)], DUR)}{text(col0, LET_R0 + r, raw, "d", OX, OY)}</g>'
            col = Track(DUR, "#FFFFFF").hold(tw).to(tw + 0.3, "#FFE08A", LIN).to(tw + 1.0, "#F26522", LIN).to(tw + 3.2, COOL, LIN)
            out += (f'<g opacity="0">{discrete([(tw, DUR)], DUR)}'
                    f'<text x="{f(OX + col0 * CW)}" y="{f(OY + (LET_R0 + r) * CH + 15)}" fill="#FFFFFF">{hot}{col.anim("fill")}</text></g>')
    # belt carries all letters, one cell per step
    tr = Track(DUR, 0)
    for i, ts in enumerate(belt_steps):
        tr.jump(ts, (i + 1) * CW)
    tr.hold(DUR)
    return f'<g>{tr.smil("animateTransform", "transform", chr(116) + "ype=" + chr(34) + "translate" + chr(34))}{out}</g>'


def letters_still():
    cells = {}
    for li, ch in enumerate(NAME):
        for r, rowpat in enumerate(FONT5[ch]):
            put(cells, X0C + PITCHC * li, LET_R0 + r, rowpat.replace(".", " "), "w")
    return runs(cells, OX, OY)


def signature_live():
    out = ""
    for i, ch in enumerate(SIG):
        if ch == " ":
            continue
        tw = sig_times[i]
        col = Track(DUR, "#FFFFFF").hold(tw).to(tw + 0.3, "#FFE08A", LIN).to(tw + 1.0, "#F26522", LIN).to(tw + 3, COOL, LIN)
        out += (f'<g opacity="0">{discrete([(tw, DUR)], DUR)}<text x="{f(OX + (SIG_COL + i) * CW)}" '
                f'y="{f(OY + (PLATE_R + 1) * CH + 15)}" fill="#FFFFFF">{ch}{col.anim("fill")}</text></g>')
    # blinking cursor after the signature is done
    cur_iv = []
    tt = SIG_END + 0.3
    while tt < DUR - 0.2:
        cur_iv.append((tt, tt + 0.45))
        tt += 0.9
    out += frame(text(SIG_COL + len(SIG), PLATE_R + 1, "_", "o", OX, OY), cur_iv, DUR)
    return out


def build():
    out = svg_open(W, H, "Robot arm welding DOMINIC",
                   "ASCII animation: a robot arm drawn in characters welds the letters DOMINIC on a conveyor, "
                   "then welds the words I design systems onto a plate.", css())
    out += static_scene()
    arm, nframes = arm_frames()
    out += f'<g class="live">{belt_live()}{letters_live()}{signature_live()}{arm}</g>'
    still_cells = arm_cells(PARK, 0)
    still = runs(still_cells, OX, OY) + letters_still() + text(SIG_COL, PLATE_R + 1, SIG, "w", OX, OY) + belt(0)
    out += f'<g class="still">{still}</g></svg>'
    print("arm frames", nframes)
    return write("weld-cell-hero.svg", out)


if __name__ == "__main__":
    build()
