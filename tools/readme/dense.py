"""Dense ASCII rendering: shapes are shaded with a character-density ramp on a fine monospace grid.

Brightness comes from a simple light model (signed-distance shapes with 3D normals); each material maps
brightness to a few colour tiers, and to a character from RAMP (denser glyph = brighter).
"""
import math
from common import f

RAMP = " .,:-=+*#%@"
FONT = "ui-monospace, 'Cascadia Mono', Consolas, 'SF Mono', Menlo, 'DejaVu Sans Mono', 'Liberation Mono', monospace"

COLORS = {
    "o1": "#9C3A12", "o": "#F26522", "j": "#FFB347",      # orange material: shadow, body, highlight
    "d": "#45414D", "g": "#8A8F98", "w": "#E3E6EA",       # steel: dim, mid, bright
    "y": "#FFE08A", "h": "#FFFFFF", "z": "#26232B",                      # hot / arc
}
ORANGE = ((0.0, "o1"), (0.42, "o"), (0.82, "j"))
STEEL = ((0.0, "d"), (0.45, "g"), (0.85, "w"))
DIMSTEEL = ((0.0, "d"), (0.7, "g"))
HOT = ((0.0, "y"), (0.85, "h"))

_L = (-0.5, -0.7, 0.55)
_n = math.sqrt(sum(v * v for v in _L))
LIGHT = tuple(v / _n for v in _L)


def css(cw, ch):
    fs = round(cw / 0.6, 2)
    rules = "".join(f".{k}{{fill:{v}}}" for k, v in COLORS.items())
    return f"text{{font-family:{FONT};font-size:{fs}px;white-space:pre}}" + rules


def char_for(b, solid=False):
    """Brightness -> glyph. Solid interiors start at '-' so filled shapes read as mass, not outline."""
    b = max(0.0, min(1.0, b))
    lo = 4 if solid else 1
    return RAMP[lo + int(round(b * (len(RAMP) - 1 - lo)))]


def tier(b, mat):
    cls = mat[0][1]
    for th, c in mat:
        if b >= th:
            cls = c
    return cls


# ---------------- signed-distance primitives: return (d, n3) ----------------
def _round_normal(dx, dy, dist, r):
    if dist < 1e-6:
        return (0.0, 0.0, 1.0)
    frac = min(1.0, dist / r)
    return (dx / dist * frac, dy / dist * frac, math.sqrt(max(0.0, 1 - frac * frac)))


def circle(cx, cy, r):
    def sd(x, y):
        dx, dy = x - cx, y - cy
        L = math.hypot(dx, dy)
        return L - r, _round_normal(dx, dy, L, r)
    return sd, (cx - r, cy - r, cx + r, cy + r)


def capsule(ax, ay, bx, by, r):
    vx, vy = bx - ax, by - ay
    vv = vx * vx + vy * vy or 1e-9

    def sd(x, y):
        t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / vv))
        dx, dy = x - (ax + vx * t), y - (ay + vy * t)
        L = math.hypot(dx, dy)
        return L - r, _round_normal(dx, dy, L, r)
    return sd, (min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r)


def box(x0, y0, x1, y1, rad=0.0, bevel=4.0):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hx, hy = (x1 - x0) / 2 - rad, (y1 - y0) / 2 - rad

    def sd(x, y):
        qx, qy = abs(x - cx) - hx, abs(y - cy) - hy
        ox, oy = max(qx, 0.0), max(qy, 0.0)
        d = math.hypot(ox, oy) + min(max(qx, qy), 0.0) - rad
        if -d >= bevel:
            return d, (0.0, 0.0, 1.0)
        # outward 2D normal
        if ox > 0 or oy > 0:
            L = math.hypot(ox, oy)
            nx, ny = ox / L, oy / L
        elif qx > qy:
            nx, ny = 1.0, 0.0
        else:
            nx, ny = 0.0, 1.0
        nx = math.copysign(nx, x - cx)
        ny = math.copysign(ny, y - cy)
        return d, (nx * 0.75, ny * 0.75, 0.66)
    return sd, (x0, y0, x1, y1)


def brightness(n3, amb=0.12, dif=0.88):
    return amb + dif * max(0.0, n3[0] * LIGHT[0] + n3[1] * LIGHT[1] + n3[2] * LIGHT[2])


class Canvas:
    def __init__(self, cw, ch):
        self.cw, self.ch = cw, ch
        self.cells = {}

    def paint(self, shape, mat, scale=1.0, amb=0.12, dif=0.88, hollow=False):
        """Shade `shape` (sd, bbox) into the grid. `hollow` paints only the bevelled rim of a box."""
        sd, (x0, y0, x1, y1) = shape
        cw, ch = self.cw, self.ch
        for r in range(int(y0 // ch), int(y1 // ch) + 1):
            py = r * ch + ch / 2
            for c in range(int(x0 // cw), int(x1 // cw) + 1):
                px = c * cw + cw / 2
                d, n3 = sd(px, py)
                cov = max(0.0, min(1.0, 0.5 - d / (cw * 0.8)))
                if cov < 0.3:
                    continue
                if hollow and n3[2] > 0.99:
                    continue
                b = brightness(n3, amb, dif) * scale
                self.cells[(c, r)] = (char_for(b, solid=cov > 0.8), tier(b, mat))
        return self

    def put(self, c, r, s, cls):
        for i, chh in enumerate(s):
            if chh != " ":
                self.cells[(c + i, r)] = (chh, cls)
        return self

    def erase(self, cells):
        for k in cells:
            self.cells.pop(k, None)
        return self


def text(c, r, s, cls, cw, ch, ox=0.0, oy=0.0):
    x = ox + c * cw
    y = oy + r * ch + round(ch * 0.8)
    tl = f' textLength="{f(len(s) * cw)}"' if len(s) > 2 else ""
    cl = f' class="{cls}"' if cls else ""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<text x="{f(x)}" y="{f(y)}"{cl}{tl}>{s}</text>'


def run_list(cells, gap=2):
    """Group cells into (col, row, string, cls) runs; same-class runs separated by <= gap blanks merge."""
    by_row = {}
    for (c, r), v in cells.items():
        by_row.setdefault(r, []).append((c, v))
    out = []
    for r, items in sorted(by_row.items()):
        items.sort()
        start, buf, cls, prev = None, "", None, None
        for c, (chh, k) in items:
            if cls == k and prev is not None and c - prev - 1 <= gap:
                buf += " " * (c - prev - 1) + chh
            else:
                if buf:
                    out.append((start, r, buf, cls))
                start, buf, cls = c, chh, k
            prev = c
        if buf:
            out.append((start, r, buf, cls))
    return out


def runs(cells, cw, ch, ox=0.0, oy=0.0, cls_override=None, gap=2):
    """One <text> per grid row, one <tspan> per run. Runs longer than 4 glyphs are pinned with textLength."""
    rows = {}
    for c, r, s, k in run_list(cells, gap):
        k = cls_override if cls_override is not None else k
        cl = f' class="{k}"' if k else ""
        tl = f' textLength="{len(s) * cw}"' if len(s) > 4 else ""
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        rows.setdefault(r, []).append(f'<tspan x="{f(ox + c * cw)}"{cl}{tl}>{s}</tspan>')
    return "".join(f'<text y="{f(oy + r * ch + round(ch * 0.8))}">{"".join(v)}</text>' for r, v in sorted(rows.items()))


def occluder(cells, cw, ch, ox=0.0, oy=0.0):
    """One black path behind the runs so a moving layer hides whatever is underneath it."""
    d = "".join(f"M{f(ox + c * cw)} {f(oy + r * ch)}h{len(s) * cw}v{ch}h-{len(s) * cw}z"
                for c, r, s, _ in run_list({k: (v[0], 0) for k, v in cells.items()}, gap=3))
    return f'<path d="{d}"/>' if d else ""
