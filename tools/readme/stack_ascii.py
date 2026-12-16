"""Tech-stack rows, ASCII style: logo tiles slide in along a character conveyor, then rest (plays once)."""
from common import svg_open, write, f
from asc import CW, CH, css, runs, put, esc
from icons import ROWS, load_icon

W, H = 1000, 118
COLS = 96
OX = (W - COLS * CW) / 2
TILE, PITCH = 46, 84
BELT_ROW_Y = 92          # baseline area of the belt row
SPIN = "|/-\\"


def belt_text(k):
    cells = {}
    put(cells, 0, 0, "(" + SPIN[k % 4] + ")", "g")
    put(cells, 3, 0, ("=-" * 50)[k % 2:][:90], "g")
    put(cells, 93, 0, "(" + SPIN[k % 4] + ")", "g")
    cells[(1, 0)] = (SPIN[k % 4], "j")
    cells[(94, 0)] = (SPIN[k % 4], "j")
    return runs(cells, OX, BELT_ROW_Y - 15)


def build_row(fname, label, items):
    n = len(items)
    x0 = W / 2 - (n - 1) * PITCH / 2
    syms = "".join(load_icon(nm, f"i{k}") for k, (nm, _) in enumerate(items))
    names = ", ".join(t for _, t in items)
    out = svg_open(W, H, label, f"{label}: {names}.", css() + ".l{font-size:12px}")
    out += f"<defs>{syms}</defs>"
    last_end = 0.2 + 0.3 * (n - 1) + 1.4
    # belt: spinner states step every 0.1s while tiles are moving, then stop on state 0
    steps = int(last_end / 0.1)
    live_belt = ""
    for k in range(4):
        vals = ";".join("1" if (i % 4) == k else "0" for i in range(steps)) + (";1" if k == 0 else ";0")
        kt = ";".join(f"{i / (steps):.4f}" for i in range(steps + 1))
        live_belt += (f'<g opacity="{1 if k == 0 else 0}"><animate attributeName="opacity" calcMode="discrete" '
                      f'dur="{f(last_end)}s" fill="freeze" keyTimes="{kt}" values="{vals}"/>{belt_text(k)}</g>')
    out += f'<g class="live">{live_belt}</g><g class="still">{belt_text(0)}</g>'
    live, still = "", ""
    for k, (_, name) in enumerate(items):
        slot = x0 + k * PITCH
        order = n - 1 - k
        begin = 0.2 + 0.3 * order
        dur = 1.4
        tile = (f'<rect x="{-TILE / 2}" y="6" width="{TILE}" height="{TILE}" rx="8" fill="#E3E6EA"/>'
                f'<use href="#i{k}" xlink:href="#i{k}" x="-16" y="13" width="32" height="32"/>'
                f'<text x="0" y="70" text-anchor="middle" class="l g">{esc(name.lower())}</text>')
        live += (f'<g transform="translate(-80,0)"><animateTransform attributeName="transform" type="translate" '
                 f'values="-80,0;{f(slot)},0" begin="{f(begin)}s" dur="{f(dur)}s" fill="freeze" calcMode="spline" '
                 f'keyTimes="0;1" keySplines=".2 .7 .3 1"/>{tile}</g>')
        still += f'<g transform="translate({f(slot)},0)">{tile}</g>'
    out += f'<g class="live">{live}</g><g class="still">{still}</g></svg>'
    return write(fname, out)


if __name__ == "__main__":
    for fname, (label, items) in ROWS.items():
        build_row(fname, label, items)
