"""Shared helpers for the mechatronics README SVGs."""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(REPO, "assets")

# Palette
BG = "#000000"
PANEL = "#15171C"
STEEL_DK = "#2A2E36"
YELLOW = "#F5C400"
CYAN = "#2EC4F1"
ARC = "#E8F4FF"
ORANGE = "#FF8A00"
RED = "#FF4D3D"
STEEL = "#8A94A6"
GREEN = "#3DDC84"

SANS = "'Segoe UI', system-ui, -apple-system, Roboto, 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, 'Cascadia Code', 'SF Mono', Consolas, 'Liberation Mono', monospace"

EASE = ".45 0 .55 1"
LIN = "0 0 1 1"


def f(x):
    """Compact number formatting."""
    if isinstance(x, str):
        return x
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Track:
    """Keyframed value over a looping timeline of length `dur` seconds.

    Keyframes are (t, value, ease). `ease` applies to the interval ending at that keyframe.
    Values may be numbers, tuples (joined with spaces) or strings (colours).
    """

    def __init__(self, dur, v0):
        self.dur = dur
        self.k = [(0.0, v0, LIN)]

    def hold(self, t):
        self.k.append((t, self.k[-1][1], LIN))
        return self

    def to(self, t, v, ease=EASE):
        self.k.append((t, v, ease))
        return self

    def jump(self, t, v):
        self.hold(t)
        self.k.append((t, v, LIN))
        return self

    def last(self):
        return self.k[-1][1]

    def at_end(self):
        return self.k[-1][1]

    def _fmt(self, v):
        if isinstance(v, (tuple, list)):
            return " ".join(f(x) for x in v)
        return f(v)

    def smil(self, tag, attr, extra=""):
        k = list(self.k)
        if k[-1][0] < self.dur:
            k.append((self.dur, k[-1][1], LIN))
        times = ";".join(f"{min(1.0, t / self.dur):.4f}".rstrip("0").rstrip(".") or "0" for t, _, _ in k)
        vals = ";".join(self._fmt(v) for _, v, _ in k)
        eases = [e for _, _, e in k[1:]]
        if all(e == LIN for e in eases):
            return (f'<{tag} attributeName="{attr}" {extra} dur="{f(self.dur)}s" repeatCount="indefinite" '
                    f'keyTimes="{times}" values="{vals}"/>')
        splines = ";".join(eases)
        return (f'<{tag} attributeName="{attr}" {extra} dur="{f(self.dur)}s" repeatCount="indefinite" '
                f'calcMode="spline" keyTimes="{times}" values="{vals}" keySplines="{splines}"/>')

    def anim(self, attr):
        return self.smil("animate", attr)

    def transform(self, kind):
        return self.smil("animateTransform", "transform", f'type="{kind}"')

    def color(self, attr):
        # colours: use discrete-ish linear (spline works for colours in browsers)
        return self.smil("animate", attr)


def svg_open(w, h, title, desc="", extra_css=""):
    css = (
        ".still{display:none}"
        "@media (prefers-reduced-motion: reduce){.live{display:none}.still{display:inline}"
        "*{animation:none!important}}" + extra_css
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">'
        f'<title id="t">{title}</title><desc id="d">{desc}</desc>'
        f"<style>{css}</style>"
        f'<rect width="{w}" height="{h}" fill="{BG}"/>'
    )


def metal_defs(p=""):
    """Common gradients/filters. p = id prefix."""
    return f"""
<linearGradient id="{p}steel" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#C9D0DA"/><stop offset=".45" stop-color="#8A94A6"/><stop offset="1" stop-color="#4A515E"/></linearGradient>
<linearGradient id="{p}steelH" x1="0" y1="0" x2="1" y2="0">
 <stop offset="0" stop-color="#5A6270"/><stop offset=".5" stop-color="#B9C1CC"/><stop offset="1" stop-color="#5A6270"/></linearGradient>
<linearGradient id="{p}plate" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#2E333C"/><stop offset="1" stop-color="#1A1D23"/></linearGradient>
<linearGradient id="{p}yel" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#FFE066"/><stop offset=".5" stop-color="#F5C400"/><stop offset="1" stop-color="#B38A00"/></linearGradient>
<linearGradient id="{p}cyan" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#8FE3FA"/><stop offset=".5" stop-color="#2EC4F1"/><stop offset="1" stop-color="#147A99"/></linearGradient>
<linearGradient id="{p}belt" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#3A3F48"/><stop offset=".3" stop-color="#23272E"/><stop offset="1" stop-color="#121418"/></linearGradient>
<radialGradient id="{p}glow"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".2" stop-color="#E8F4FF" stop-opacity=".95"/>
 <stop offset=".5" stop-color="#8FD3FF" stop-opacity=".35"/><stop offset="1" stop-color="#2EC4F1" stop-opacity="0"/></radialGradient>
<radialGradient id="{p}ember"><stop offset="0" stop-color="#FFF6D0"/><stop offset=".4" stop-color="#FF8A00" stop-opacity=".8"/>
 <stop offset="1" stop-color="#FF4D3D" stop-opacity="0"/></radialGradient>
<filter id="{p}blur4" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
<filter id="{p}blur2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6"/></filter>
"""


def rivet(x, y, r=3.2, p=""):
    return (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="url(#{p}steel)"/>'
            f'<circle cx="{f(x - r * .3)}" cy="{f(y - r * .3)}" r="{f(r * .35)}" fill="#E6EBF2" opacity=".7"/>')


def gear_path(cx, cy, r_out, r_in, teeth, hole=0):
    pts = []
    n = teeth * 4
    for i in range(n):
        a = 2 * math.pi * i / n
        r = r_out if (i % 4) in (1, 2) else r_in
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d = "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts) + "Z"
    if hole:
        d += (f" M{f(cx + hole)},{f(cy)} A{f(hole)},{f(hole)} 0 1 0 {f(cx - hole)},{f(cy)}"
              f" A{f(hole)},{f(hole)} 0 1 0 {f(cx + hole)},{f(cy)}Z")
    return d


def roller(cx, cy, r, spin_anim="", p=""):
    """Spoked roller. spin_anim = animateTransform rotate markup about (0,0)."""
    spokes = "".join(
        f'<line x1="0" y1="0" x2="{f(r * .72 * math.cos(a))}" y2="{f(r * .72 * math.sin(a))}" stroke="#1A1D23" stroke-width="1.6"/>'
        for a in [i * math.pi / 3 for i in range(6)])
    return (f'<g transform="translate({f(cx)},{f(cy)})"><circle r="{f(r)}" fill="url(#{p}steel)" stroke="#111" stroke-width="1"/>'
            f'<g>{spokes}<circle r="{f(r * .25)}" fill="{CYAN}"/>{spin_anim}</g></g>')


def write(name, content):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name)
    content = re.sub(r"\n\s*", "\n", content.strip()) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)
    print(f"{name}: {len(content.encode()) / 1024:.1f} KB")
    return path
