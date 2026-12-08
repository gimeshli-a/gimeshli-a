#!/usr/bin/env python3
"""Render a pinned-repo card (400x120) in the profile palette.

Usage: GITHUB_TOKEN=... python repo_card.py <owner/repo> <output.svg> [description override]
"""
import json
import os
import sys
import textwrap
import urllib.request
from xml.sax.saxutils import escape

BG, BORDER, TITLE, TEXT, MUTED = "#0d1117", "#1f2a33", "#00fff7", "#c9d1d9", "#8b949e"


def fetch(full_name, token):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{full_name}",
        headers={"Authorization": f"bearer {token}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def lang_color(lang):
    return {"Python": "#3572A5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6"}.get(lang, MUTED)


def render(repo, description):
    lines = textwrap.wrap(description or "No description", 58)[:2]
    lang = repo.get("language") or ""
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="120" viewBox="0 0 400 120" '
        'font-family="Segoe UI, Ubuntu, sans-serif" role="img" aria-label="repository">',
        f'<rect x="0.5" y="0.5" width="399" height="119" rx="8" fill="{BG}" stroke="{BORDER}"/>',
        # book icon
        f'<path transform="translate(20 18)" fill="{MUTED}" d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.71 1.71.75.75 0 0 1-1.07 1.05A2.5 2.5 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.71A2.5 2.5 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.09a.25.25 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"/>',
        f'<text x="44" y="31" font-size="16" font-weight="600" fill="{TITLE}">{escape(repo["name"])}</text>',
    ]
    for i, line in enumerate(lines):
        out.append(f'<text x="20" y="{58 + i * 18}" font-size="12.5" fill="{TEXT}">{escape(line)}</text>')
    y = 102
    if lang:
        out.append(f'<circle cx="26" cy="{y - 4}" r="6" fill="{lang_color(lang)}"/>')
        out.append(f'<text x="38" y="{y}" font-size="12" fill="{MUTED}">{escape(lang)}</text>')
    out.append(f'<text x="120" y="{y}" font-size="12" fill="{MUTED}">★ {repo["stargazers_count"]}</text>')
    out.append(f'<text x="165" y="{y}" font-size="12" fill="{MUTED}">⑂ {repo["forks_count"]}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is not set")
    repo = fetch(sys.argv[1], token)
    desc = sys.argv[3] if len(sys.argv) > 3 else repo.get("description")
    svg = render(repo, desc)
    tmp = sys.argv[2] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(svg)
    os.replace(tmp, sys.argv[2])


if __name__ == "__main__":
    main()
