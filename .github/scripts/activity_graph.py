#!/usr/bin/env python3
"""Render a contribution activity graph (last N days) as SVG.

Replaces the external github-readme-activity-graph.vercel.app service.
Uses only the standard library and the GitHub GraphQL API.

Usage: GITHUB_TOKEN=... python activity_graph.py <username> <output.svg> [days]
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

# Colors close to the "noctis-minimus" theme used before.
BG = "#0d1117"
TITLE = "#00fff7"
TEXT = "#8b949e"
LINE = "#00fff7"
POINT = "#ff003c"
AREA = "#00fff7"
GRID = "#1f2a33"

W, H = 1200, 420
PAD_L, PAD_R, PAD_T, PAD_B = 70, 30, 70, 70
RADIUS = 8

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch(login: str, days: int, token: str):
    today = dt.datetime.now(dt.timezone.utc).date()
    start = today - dt.timedelta(days=days - 1)
    body = json.dumps({
        "query": QUERY,
        "variables": {
            "login": login,
            "from": f"{start}T00:00:00Z",
            "to": f"{today}T23:59:59Z",
        },
    }).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise SystemExit(f"GraphQL error: {data.get('errors')}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    counts = {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}
    out = []
    for i in range(days):
        day = start + dt.timedelta(days=i)
        out.append((day, counts.get(day.isoformat(), 0)))
    return out


def nice_max(v: int) -> int:
    if v <= 4:
        return 4
    step = 1
    while v / step > 8:
        for m in (2, 5, 10):
            if v / (step * m) <= 8:
                step *= m
                break
        else:
            step *= 10
    return -(-v // step) * step


def render(login: str, series) -> str:
    n = len(series)
    ymax = nice_max(max(c for _, c in series))
    ymax = -(-ymax // 4) * 4  # 4 grid steps with integer labels
    pw, ph = W - PAD_L - PAD_R, H - PAD_T - PAD_B

    def x(i):
        return PAD_L + pw * i / (n - 1)

    def y(v):
        return PAD_T + ph * (1 - v / ymax)

    pts = [(x(i), y(c)) for i, (_, c) in enumerate(series)]
    line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    base = PAD_T + ph
    area = f"{pts[0][0]:.1f},{base} {line} {pts[-1][0]:.1f},{base}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'font-family="Segoe UI, Ubuntu, sans-serif" role="img" aria-label="Contribution graph">',
        f'<rect width="{W}" height="{H}" rx="{RADIUS}" fill="{BG}"/>',
        f'<text x="{W / 2}" y="40" text-anchor="middle" font-size="22" fill="{TITLE}">'
        f"{escape(os.environ.get('GRAPH_TITLE') or login + chr(39) + 's Contribution Graph')}</text>",
    ]
    # horizontal grid + y labels
    ticks = 4
    for t in range(ticks + 1):
        v = ymax * t / ticks
        yy = y(v)
        parts.append(f'<line x1="{PAD_L}" x2="{W - PAD_R}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{GRID}" stroke-dasharray="4 4"/>')
        parts.append(f'<text x="{PAD_L - 10}" y="{yy + 4:.1f}" text-anchor="end" font-size="12" fill="{TEXT}">{v:g}</text>')
    # x labels (day of month)
    for i, (day, _) in enumerate(series):
        parts.append(f'<text x="{x(i):.1f}" y="{base + 20}" text-anchor="middle" font-size="11" fill="{TEXT}">{day.day}</text>')
    parts.append(f'<text x="{W / 2}" y="{H - 18}" text-anchor="middle" font-size="13" fill="{TEXT}">Days</text>')
    parts.append(f'<text x="20" y="{PAD_T + ph / 2}" text-anchor="middle" font-size="13" fill="{TEXT}" '
                 f'transform="rotate(-90 20 {PAD_T + ph / 2})">Contributions</text>')
    # area, line, points
    parts.append(f'<polygon points="{area}" fill="{AREA}" fill-opacity="0.15"/>')
    parts.append(f'<polyline points="{line}" fill="none" stroke="{LINE}" stroke-width="2.5" stroke-linejoin="round"/>')
    for (px, py), (day, c) in zip(pts, series):
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{POINT}"><title>{day}: {c}</title></circle>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    login, out = sys.argv[1], sys.argv[2]
    days = int(sys.argv[3]) if len(sys.argv) > 3 else 31
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is not set")
    svg = render(login, fetch(login, days, token))
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(svg)
    os.replace(tmp, out)


if __name__ == "__main__":
    main()
