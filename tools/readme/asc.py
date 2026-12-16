"""ASCII rendering kit: coloured monospace characters on black, animated with discrete SMIL frames."""
from common import f

CW, CH = 10, 20                      # cell size in px
FONT = "ui-monospace, 'Cascadia Mono', Consolas, 'SF Mono', Menlo, 'DejaVu Sans Mono', 'Liberation Mono', monospace"

# colour classes (short names keep files small)
COLORS = {
    "o": "#F26522",   # orange (arm)
    "j": "#FFB347",   # joints / highlights
    "y": "#FFE08A",   # hot weld / sparks
    "w": "#E3E6EA",   # cooled metal / text
    "g": "#8A8F98",   # grey machinery
    "d": "#4A4552",   # dim (raw stock, frames)
    "b": "#3DA5F4",   # blue accent
    "r": "#FF5C5C",   # red accent
    "e": "#5FD38D",   # green accent
}


def css(font_size=16.4):
    rules = "".join(f".{k}{{fill:{v}}}" for k, v in COLORS.items())
    return f"text{{font-family:{FONT};font-size:{font_size}px;white-space:pre}}" + rules


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(col, row, s, cls, ox=0, oy=0):
    x = ox + col * CW
    y = oy + row * CH + 15
    tl = f' textLength="{len(s) * CW}" lengthAdjust="spacingAndGlyphs"' if len(s) > 5 else ""
    return f'<text x="{f(x)}" y="{f(y)}" class="{cls}"{tl}>{esc(s)}</text>'


def runs(cells, ox=0, oy=0):
    """cells: {(col,row): (ch, cls)} -> <text> runs grouped by row/colour."""
    out = []
    by_row = {}
    for (c, r), v in cells.items():
        by_row.setdefault(r, []).append((c, v))
    for r, items in sorted(by_row.items()):
        items.sort()
        start, buf, cls, prev = None, "", None, None
        for c, (ch, k) in items:
            if ch == " ":
                continue
            if cls == k and prev is not None and c == prev + 1:
                buf += ch
            else:
                if buf:
                    out.append(text(start, r, buf, cls, ox, oy))
                start, buf, cls = c, ch, k
            prev = c
        if buf:
            out.append(text(start, r, buf, cls, ox, oy))
    return "".join(out)


def put(cells, col, row, s, cls):
    for i, ch in enumerate(s):
        if ch != " ":
            cells[(col + i, row)] = (ch, cls)


def discrete(intervals, dur):
    """Opacity animation that is 1 inside any [a,b) interval, 0 elsewhere."""
    pts = []
    for a, b in sorted(intervals):
        pts.append((max(0.0, a), 1))
        pts.append((min(dur, b), 0))
    keys, vals = [0.0], [0]
    for t, v in pts:
        if t == keys[-1]:
            vals[-1] = v
        elif v != vals[-1]:
            keys.append(t)
            vals.append(v)
    if len(keys) == 1 and vals[0] == 0:
        return '<set attributeName="opacity" to="0"/>'
    kt = ";".join(f"{k / dur:.4f}".rstrip("0").rstrip(".") or "0" for k in keys)
    vs = ";".join(str(v) for v in vals)
    return (f'<animate attributeName="opacity" calcMode="discrete" dur="{f(dur)}s" repeatCount="indefinite" '
            f'keyTimes="{kt}" values="{vs}"/>')


def frame(content, intervals, dur):
    return f'<g opacity="0">{discrete(intervals, dur)}{content}</g>'
