#!/usr/bin/env python3
"""Turn the green contribution cells of a pacman-contribution-graph SVG into pellets.

Every cell becomes an empty dark cell; a cell that had contributions gets a dot
in its centre (bigger dot = more contributions). The dot disappears at the
moment Pac-Man eats the cell, using the same timing as the original animation.

Usage: python pacman_dots.py <input.svg> <output.svg> [dot color]
"""
import re
import sys

EMPTY = "#161b22"
# GitHub level colours (light and dark themes) -> dot radius
LEVEL_RADIUS = {
    "#0e4429": 2.5, "#9be9a8": 2.5,
    "#006d32": 3.5, "#40c463": 3.5,
    "#26a641": 4.5, "#30a14e": 4.5,
    "#39d353": 6.0, "#216e39": 6.0,
}

RECT_RE = re.compile(
    r'<rect id="c-(\d+)-(\d+)" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="([\d.]+)" fill="(#[0-9a-fA-F]{6})">'
    r'(?:<animate attributeName="fill"[^>]*?values="([^"]*)"\s*keyTimes="([^"]*)"\s*/>)?</rect>'
)


def convert(svg: str, dot: str) -> str:
    empty = None

    def repl(m):
        nonlocal empty
        x, y, w, h, rx, fill = float(m[3]), float(m[4]), float(m[5]), float(m[6]), m[7], m[8].lower()
        values, key_times = m[9], m[10]
        start = values.split(";")[0].strip().lower() if values else fill
        if start not in LEVEL_RADIUS and empty is None:
            empty = start
        cell = f'<rect id="c-{m[1]}-{m[2]}" x="{m[3]}" y="{m[4]}" width="{m[5]}" height="{m[6]}" rx="{rx}" fill="{empty or EMPTY}"></rect>'
        r = LEVEL_RADIUS.get(start)
        if not r:
            return cell
        cx, cy = x + w / 2, y + h / 2
        if values:
            # visible until the cell turns empty (= eaten), then hidden
            vis = ";".join("1" if v.strip().lower() in LEVEL_RADIUS else "0" for v in values.split(";"))
            anim = (f'<animate attributeName="opacity" dur="{_dur(svg)}" repeatCount="indefinite" '
                    f'calcMode="discrete" values="{vis}" keyTimes="{key_times}"/>')
        else:
            anim = ""
        return cell + f'<circle cx="{cx:g}" cy="{cy:g}" r="{r}" fill="{dot}">{anim}</circle>'

    out, n = RECT_RE.subn(repl, svg)
    if n == 0:
        raise SystemExit("no contribution cells found: generator format changed?")
    return out


_DUR = None


def _dur(svg):
    global _DUR
    if _DUR is None:
        m = re.search(r'<animate attributeName="fill" dur="([^"]+)"', svg)
        _DUR = m[1] if m else "200000ms"
    return _DUR


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    dot = sys.argv[3] if len(sys.argv) > 3 else "#00fff7"
    svg = open(sys.argv[1], encoding="utf-8").read()
    _dur(svg)
    out = convert(svg, dot)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.write(out)


if __name__ == "__main__":
    main()
