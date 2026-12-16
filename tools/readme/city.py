"""Contribution city: the last year of GitHub contributions as a dense ASCII 3D skyline.

One building per day (weeks run left to right, weekdays run toward the viewer). Height grows with the
day's contributions, so the busiest day is the tallest tower. The city rises once on load; a beacon on
the tallest tower keeps blinking.

Data: the public contributions page, with the GraphQL API (GITHUB_TOKEN) as a fallback. A scheduled
workflow (.github/workflows/city.yml) re-renders it daily.
"""
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.request
from common import svg_open, write, f
from dense import css, char_for, runs

USER = os.environ.get("CITY_USER", "RdZ0101")
CW, CH = 4, 8
W, H = 1000, 400
U, UY = 16.0, 0.8         # screen offset per week (right, and up as it recedes)
VX, VY = -8.0, 7.5        # screen offset per weekday (toward the viewer: left and down)
FOOT = 0.64               # building footprint as a fraction of the grid
MAX_H = 230
X0, Y0 = 84, 300          # screen position of week 0, Sunday, ground level


# ---------------- data ----------------
def fetch_graphql(token):
    q = ("query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{"
         "totalContributions weeks{contributionDays{date contributionCount}}}}}}")
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": q, "variables": {"l": USER}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "User-Agent": "readme-city"})
    cal = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"][
        "contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return days, cal["totalContributions"]


def fetch_html():
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions",
                                 headers={"User-Agent": "readme-city"})
    s = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    ids = dict(re.findall(r'data-date="([^"]+)" id="([^"]+)"', s))
    tips = dict(re.findall(r'for="([^"]+)"[^>]*>([^<]*)</tool-tip>', s))
    days = []
    for date, i in ids.items():
        m = re.match(r"([\d,]+) contribution", tips.get(i, ""))
        days.append((date, int(m.group(1).replace(",", "")) if m else 0))
    days.sort()
    m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", s)
    total = int(m.group(1).replace(",", "")) if m else sum(c for _, c in days)
    return days, total


def load():
    """Public contributions page first (it matches the numbers on the profile, including private
    contributions when those are shown); the GraphQL API is the fallback when a token is available."""
    try:
        days, total = fetch_html()
        if len(days) > 300:
            return days, total
    except Exception as e:                      # page layout changed or network hiccup
        print("contributions page failed:", e)
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("could not read contributions and no GITHUB_TOKEN for the API fallback")
    return fetch_graphql(token)


def streaks(days):
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur = 0
    seq = [c for _, c in days]
    if seq and seq[-1] == 0:          # today may simply not have started yet
        seq = seq[:-1]
    for c in reversed(seq):
        if not c:
            break
        cur += 1
    return cur, longest


# ---------------- geometry ----------------
def P(w, d, z=0.0):
    return (X0 + w * U + d * VX, Y0 - w * UY + d * VY - z)


def inside(poly, x, y):
    n, hit = len(poly), False
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def fill(cells, poly, shader):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    for r in range(int(min(ys) // CH), int(max(ys) // CH) + 1):
        for c in range(int(min(xs) // CW), int(max(xs) // CW) + 1):
            px, py = c * CW + CW / 2, r * CH + CH / 2
            if inside(poly, px, py):
                v = shader(c, r)
                if v:
                    cells[(c, r)] = v


def city_cells(days):
    first = dt.date.fromisoformat(days[0][0])
    pad = (first.weekday() + 1) % 7                     # calendar columns start on Sunday
    peak = max(c for _, c in days) or 1
    top_i = max(range(len(days)), key=lambda i: days[i][1])
    blds = []
    for i, (date, c) in enumerate(days):
        k = i + pad
        w, d = k // 7, k % 7
        h = 0 if c == 0 else 5 + (MAX_H - 5) * (c / peak) ** 0.7
        blds.append((w, d, h, c, i == top_i))
    # painter's order: far (high on screen) first
    blds.sort(key=lambda b: P(b[0], b[1])[1])
    cells = {}
    beacon = None
    for w, d, h, c, top in blds:
        w0, w1, d0, d1 = w, w + FOOT, d, d + FOOT
        if h == 0:
            fill(cells, [P(w0, d0), P(w1, d0), P(w1, d1), P(w0, d1)], lambda c_, r_: (".", "d"))
            continue
        lvl = math.sqrt(c / max(1, max(x[1] for x in days)))
        body = ("o", "j") if top else (("g", "w") if lvl > 0.45 else ("d", "g"))
        side = [P(w0, d0), P(w0, d1), P(w0, d1, h), P(w0, d0, h)]          # left face, in shadow
        front = [P(w0, d1), P(w1, d1), P(w1, d1, h), P(w0, d1, h)]         # front face, lit
        roof = [P(w0, d0, h), P(w1, d0, h), P(w1, d1, h), P(w0, d1, h)]
        fill(cells, side, lambda c_, r_: (":" if r_ % 2 else ".", "d" if not top else "o1"))

        def facade(c_, r_, body=body, top=top, seed=w * 7 + d):
            lit = (c_ * 3 + r_ * 5 + seed) % 7 == 0
            if r_ % 2 == 0 and lit:
                return ("#", "y")
            return ("=" if r_ % 2 else "|", body[0])
        fill(cells, front, facade)
        fill(cells, roof, lambda c_, r_, body=body: ("@" if top else "#", body[1]))
        if top:
            bx, by = P(w0 + FOOT / 2, d0 + FOOT / 2, h)
            beacon = (int(bx // CW), int(by // CH) - 1)
    return cells, beacon, days[top_i]


def fmt_date(s):
    return dt.date.fromisoformat(s).strftime("%d %b %Y").lstrip("0")


def build(days=None, total=None):
    if days is None:
        days, total = load()
    cells, beacon, (bdate, bcount) = city_cells(days)
    cur, longest = streaks(days)
    plural = lambda n: f"{n} day{'s' if n != 1 else ''}"
    stats = [(f"{total:,}", "contributions in the last year"), (plural(cur), "current streak"),
             (plural(longest), "longest streak")]
    alt = (f"Contribution city: one building per day for the last year, the tallest on {fmt_date(bdate)} with "
           f"{bcount} contributions. {total:,} contributions in the last year; current streak {cur} days; "
           f"longest streak {longest} days.")
    out = svg_open(W, H, "Contribution city", alt, css(CW, CH) + ".s{font-size:13px}.v{font-size:17px;font-weight:700}")
    city = runs(cells, CW, CH)
    rows = sorted({r for _, r in cells})
    top_y, bot_y = rows[0] * CH, (rows[-1] + 1) * CH
    # the city rises: a black curtain anchored at the top shrinks one text row at a time, uncovering
    # the skyline from the ground up
    n = (bot_y - top_y) // CH
    hs = [f((n - i) * CH) for i in range(n + 1)]
    kt = ";".join(f"{i / n:.4f}" for i in range(n + 1))
    curtain = (f'<rect x="0" y="{top_y}" width="{W}" height="{bot_y - top_y}" fill="#000">'
               f'<animate attributeName="height" calcMode="discrete" begin="0.3s" dur="2.4s" fill="freeze" '
               f'keyTimes="{kt}" values="{";".join(hs)}"/></rect>')
    bc, br = beacon
    blink = (f'<g opacity="0"><animate attributeName="opacity" values="0;1" dur="1.2s" begin="2.8s" '
             f'repeatCount="indefinite" calcMode="discrete"/>'
             f'<text x="{bc * CW - 2}" y="{br * CH + 6}" class="s y">*</text></g>')
    label = (f'<text x="{bc * CW - 10}" y="{br * CH - 6}" text-anchor="end" class="s o">busiest day: '
             f'{fmt_date(bdate)}, {bcount} contributions</text>')
    text = '<text x="14" y="386">' + "<tspan class=\"d s\">   /   </tspan>".join(
        f'<tspan class="v w">{v}</tspan><tspan class="s g"> {k}</tspan>' for v, k in stats) + "</text>"
    out += f'<g class="live">{city}{curtain}{blink}</g><g class="still">{city}</g>{label}{text}</svg>'
    return write("city.svg", out)


if __name__ == "__main__":
    if len(sys.argv) > 1:                 # offline: python city.py days.json
        data = json.load(open(sys.argv[1], encoding="utf-8"))
        build([tuple(x) for x in data["days"]], data["total"])
    else:
        build()
