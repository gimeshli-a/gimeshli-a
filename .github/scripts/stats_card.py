#!/usr/bin/env python3
"""Render a GitHub stats card (495x195) in the profile palette.

Usage: GITHUB_TOKEN=... python stats_card.py <username> <output.svg>
"""
import json
import os
import sys
import urllib.request

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100) {
      totalCount nodes { stargazerCount }
    }
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions
      totalIssueContributions totalPullRequestReviewContributions
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
  }
}
"""

BG, BORDER, TITLE, LABEL, VALUE, ACCENT = "#0d1117", "#1f2a33", "#00fff7", "#8b949e", "#e6edf3", "#ff003c"


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    u = data.get("data", {}).get("user")
    if not u:
        raise SystemExit(f"GraphQL error: {data.get('errors')}")
    c = u["contributionsCollection"]
    days = [d["contributionCount"] for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return [
        ("Contributions (1y)", c["contributionCalendar"]["totalContributions"]),
        ("Commits (1y)", c["totalCommitContributions"]),
        ("Pull requests", c["totalPullRequestContributions"]),
        ("Active days (1y)", sum(1 for d in days if d)),
        ("Best day", max(days, default=0)),
        ("Public repos", u["repositories"]["totalCount"]),
    ]


def render(login, rows):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" '
        'font-family="Segoe UI, Ubuntu, sans-serif" role="img" aria-label="GitHub stats">',
        f'<rect x="0.5" y="0.5" width="494" height="194" rx="8" fill="{BG}" stroke="{BORDER}"/>',
        f'<text x="25" y="36" font-size="18" font-weight="600" fill="{TITLE}">GitHub Stats</text>',
        f'<rect x="25" y="46" width="40" height="2" fill="{ACCENT}"/>',
    ]
    for i, (label, value) in enumerate(rows):
        col, row = i % 2, i // 2
        x, y = 25 + col * 235, 85 + row * 38
        out.append(f'<text x="{x}" y="{y}" font-size="13" fill="{LABEL}">{label}</text>')
        out.append(f'<text x="{x + 210}" y="{y}" font-size="15" font-weight="700" fill="{VALUE}" '
                   f'text-anchor="end">{value:,}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is not set")
    svg = render(sys.argv[1], fetch(sys.argv[1], token))
    tmp = sys.argv[2] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(svg)
    os.replace(tmp, sys.argv[2])


if __name__ == "__main__":
    main()
