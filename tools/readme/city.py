"""Contribution city: the last year of GitHub contributions as an isometric 3D city.

One block per day (weeks run down and to the right, weekdays across), height grows with the day's
contributions, so the busiest day is the tallest tower. Blocks rise once on load (CSS, so reduced-motion
viewers get the finished city); a beacon on the tallest tower keeps blinking.

Data: the public contributions page, with the GraphQL API (GITHUB_TOKEN) as a fallback. A scheduled
workflow (.github/workflows/city.yml) re-renders it daily.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from common import svg_open, write, f
from dense import FONT

USER = os.environ.get("CITY_USER", "RdZ0101")
W, H = 1000, 470
EW = (11.6, 4.7)          # screen step per week (down-right)
ED = (9.4, -4.7)          # screen step per weekday (up-right)
ORIGIN = (318, 206)       # ground position of week 0, Sunday
FOOT = 0.8                # block footprint as a fraction of a grid step
MAX_H = 170
SLAB = 3                  # height of an empty day's tile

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
    return (ORIGIN[0] + w * EW[0] + d * ED[0], ORIGIN[1] + w * EW[1] + d * ED[1] - z)


def hexc(c):
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in c)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


STOPS = [(0.0, (92, 36, 14)), (0.45, (242, 101, 34)), (1.0, (255, 200, 110))]


def ramp(t):
    for (t0, c0), (t1, c1) in zip(STOPS, STOPS[1:]):
        if t <= t1:
            return mix(c0, c1, (t - t0) / (t1 - t0))
    return STOPS[-1][1]


def poly(pts, fill):
    return f'<path d="M{" L".join(f"{f(x)} {f(y)}" for x, y in pts)}Z" fill="{fill}"/>'


def blocks(days):
    first = dt.date.fromisoformat(days[0][0])
    pad = (first.weekday() + 1) % 7                     # calendar columns start on Sunday
    peak = max(c for _, c in days) or 1
    top_i = max(range(len(days)), key=lambda i: days[i][1])
    out, beacon = [], None
    order = []
    for i, (date, c) in enumerate(days):
        k = i + pad
        order.append((k // 7, k % 7, c, i == top_i))
    order.sort(key=lambda b: (b[0] - b[1], b[0]))       # far (top of screen) first
    for w, d, c, top in order:
        if c == 0:
            h, base = SLAB, (40, 36, 44)
        else:
            lv = (c / peak) ** 0.6
            h, base = 6 + (MAX_H - 6) * (c / peak) ** 0.75, ramp(lv)
        if top:
            base = (255, 214, 140)
        A, B, C, D = P(w, d), P(w + FOOT, d), P(w + FOOT, d + FOOT), P(w, d + FOOT)
        up = lambda p: (p[0], p[1] - h)
        faces = (poly([A, B, up(B), up(A)], hexc(mix(base, (0, 0, 0), 0.18))) +
                 poly([B, C, up(C), up(B)], hexc(mix(base, (0, 0, 0), 0.45))) +
                 poly([up(A), up(B), up(C), up(D)], hexc(mix(base, (255, 255, 255), 0.16))))
        if c == 0:
            out.append(faces)
        else:
            tile = (40, 36, 44)
            ut = lambda p: (p[0], p[1] - SLAB)
            out.append(poly([A, B, ut(B), ut(A)], hexc(mix(tile, (0, 0, 0), 0.18))) +
                       poly([B, C, ut(C), ut(B)], hexc(mix(tile, (0, 0, 0), 0.45))) +
                       poly([ut(A), ut(B), ut(C), ut(D)], hexc(mix(tile, (255, 255, 255), 0.16))))
            delay = 0.25 + w * 0.032 + d * 0.012
            out.append(f'<g class="b" style="animation-delay:{delay:.2f}s">{faces}</g>')
        if top:
            beacon = P(w + FOOT / 2, d + FOOT / 2, h)
    return "".join(out), beacon, days[top_i]


def fmt_date(s):
    return dt.date.fromisoformat(s).strftime("%d %b %Y").lstrip("0")


def build(days=None, total=None):
    if days is None:
        days, total = load()
    city, (bx, by), (bdate, bcount) = blocks(days)
    cur, longest = streaks(days)
    active = sum(1 for _, c in days if c)
    plural = lambda n: f"{n} day{'s' if n != 1 else ''}"
    alt = (f"Contribution city: an isometric 3D city with one block per day for the last year; taller means more "
           f"contributions. {total:,} contributions in the last year, {active} active days, busiest day "
           f"{fmt_date(bdate)} with {bcount}, current streak {plural(cur)}, longest streak {plural(longest)}.")
    style = (f"text{{font-family:{FONT}}}"
             ".b{transform-box:fill-box;transform-origin:50% 100%;animation:rise .9s cubic-bezier(.2,.8,.3,1) backwards}"
             "@keyframes rise{from{transform:scaleY(0)}}"
             ".lab{animation:appear .5s 2.8s backwards}@keyframes appear{from{opacity:0}}"
             ".bc{animation:appear .5s 2.8s backwards,blink 1.2s steps(1) 3.3s infinite}@keyframes blink{50%{opacity:0}}"
             ".k{fill:#F26522;font-size:12px;letter-spacing:2px}.n{fill:#FFE6CC;font-size:46px;font-weight:700}"
             ".l{fill:#F2A070;font-size:14px}.m{fill:#E3E6EA;font-size:14px;font-weight:600}"
             ".s{fill:#8A8F98;font-size:12px}")
    out = svg_open(W, H, "Contribution city", alt, style)
    out += ('<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#1c100a"/><stop offset=".6" stop-color="#0a0605"/>'
            '<stop offset="1" stop-color="#000"/></linearGradient></defs>'
            f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="url(#bg)" stroke="#5a2f1a"/>')
    out += city
    # beacon and busiest-day label
    out += f'<circle class="bc" cx="{f(bx)}" cy="{f(by - 7)}" r="3.5" fill="#FFE08A"/>'
    lx = bx - 16
    out += (f'<g class="lab"><path d="M{f(bx - 4)} {f(by - 8)}L{f(lx)} {f(by - 26)}" stroke="#F26522" fill="none"/>'
            f'<text x="{f(lx - 4)}" y="{f(by - 30)}" text-anchor="end" class="l">{fmt_date(bdate)}</text></g>')
    # stats panel
    big = f"{total / 1000:.1f}K" if total >= 10000 else f"{total:,}"
    out += (f'<text x="40" y="66" class="k">contribution city</text>'
            f'<text x="38" y="116" class="n">{big}</text>'
            f'<text x="40" y="140" class="l">contributions in the last year</text>'
            f'<text x="40" y="178" class="m">{active} active days</text>'
            f'<text x="40" y="200" class="m">busiest day: {bcount}</text>'
            f'<text x="40" y="222" class="m">current streak: {plural(cur)}</text>'
            f'<text x="40" y="244" class="m">longest streak: {plural(longest)}</text>'
            f'<text x="40" y="{H - 38}" class="s">@{USER}</text>'
            f'<text x="40" y="{H - 20}" class="s">every block is a day; taller means more contributions</text>')
    out += "</svg>"
    return write("city.svg", out)


if __name__ == "__main__":
    if len(sys.argv) > 1:                 # offline: python city.py days.json
        data = json.load(open(sys.argv[1], encoding="utf-8"))
        build([tuple(x) for x in data["days"]], data["total"])
    else:
        build()
