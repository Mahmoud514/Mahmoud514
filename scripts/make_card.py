#!/usr/bin/env python3
"""Render card.svg: a neofetch-style terminal card for the GitHub profile README.

Live stats come from the GitHub API (GH_TOKEN optional), the avatar from the
profile. The avatar is drawn as coloured half-block cells, so the SVG is
self-contained: no fonts, no network, no external image references.
"""
import json
import os
import urllib.request
from datetime import date, datetime

from PIL import Image, ImageDraw

USER = "Mahmoud514"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PROFILE = {
    "OS": "Windows 11 · WSL2 Ubuntu",
    "Shell": "zsh",
    "Editor": "VS Code · Neovim",
    "Stack": "Rust · TypeScript · Python · Move",
    "Focus": "agent payments · onchain tooling",
    "AI": "Hermes · Claude Code · Codex",
    "Location": "Egypt",
}
ACCENT, KEY, VALUE, DIM, BG = "#7ee787", "#a5d6ff", "#e6edf3", "#8b949e", "#0d1117"

W, TOP = 960, 88          # card width, y where the content starts
ART_COLS, ART_ROWS = 56, 28
CW, CH = 6.0, 7.2         # cell width, cell height (two colour rows per cell)
INFO_X, KEY_W, LINE_H = 400, 112, 21


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    req.add_header("Accept", "application/vnd.github+json")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def stats():
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{USER}/repos?per_page=100&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    user = api("/users/" + USER)
    return {
        "repos": user["public_repos"],
        "stars": sum(r["stargazers_count"] for r in repos),
        "followers": user["followers"],
        "created": datetime.strptime(user["created_at"], "%Y-%m-%dT%H:%M:%SZ").date(),
    }


def uptime(since, now=None):
    now = now or date.today()
    months = (now.year - since.year) * 12 + now.month - since.month
    days = now.day - since.day
    if days < 0:
        months -= 1
        days += 28
    return f"{months // 12}y {months % 12}m {days}d"


def art(img, cols=ART_COLS, rows=ART_ROWS):
    """Return rows of (start_x, end_x, colour) runs, each one half-cell tall."""
    img = img.convert("RGBA").resize((cols * 8, rows * 16), Image.LANCZOS)
    # clip the avatar to a circle over the card background, so no white box shows
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, img.size[0] - 1, img.size[1] - 1), fill=255)
    canvas = Image.new("RGBA", img.size, BG)
    canvas.paste(img, (0, 0), mask)
    img = canvas.convert("RGB").resize((cols, rows * 2), Image.LANCZOS)
    px = img.load()
    out = []
    for y in range(rows * 2):
        runs, start, cur = [], 0, px[0, y]
        for x in range(1, cols + 1):
            c = px[x, y] if x < cols else None
            if c is None or sum(abs(a - b) for a, b in zip(c, cur)) > 40:
                runs.append((start, x, "#%02x%02x%02x" % cur))
                if c is not None:
                    start, cur = x, c
        out.append(runs)
    return out


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build(avatar_path, targets):
    s = stats()
    rows = [
        ("OS", PROFILE["OS"]),
        ("Uptime", uptime(s["created"])),
        ("Shell", PROFILE["Shell"]),
        ("Editor", PROFILE["Editor"]),
        ("Stack", PROFILE["Stack"]),
        ("Focus", PROFILE["Focus"]),
        ("AI", PROFILE["AI"]),
        ("Location", PROFILE["Location"]),
        ("Repos", str(s["repos"])),
        ("Stars", str(s["stars"])),
        ("Followers", str(s["followers"])),
        ("Link", "github.com/" + USER),
    ]

    art_h = ART_ROWS * CH
    text_top = TOP + 20
    text_bottom = text_top + 16 + LINE_H + 2 + (len(rows) - 1) * LINE_H
    H = int(text_bottom + 34)
    art_y = (text_top + text_bottom) / 2 - art_h / 2

    with urllib.request.urlopen(f"https://github.com/{USER}.png", timeout=30) as r:
        open(avatar_path, "wb").write(r.read())
    a = art(Image.open(avatar_path))

    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'Liberation Mono\',monospace">',
        "<defs>"
        '<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="#7ee787"/>'
        '<stop offset=".5" stop-color="#79c0ff"/><stop offset="1" stop-color="#d2a8ff"/></linearGradient>'
        f'<clipPath id="r"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>',
        f'<g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="#0d1117"/></g>',
        f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="#30363d"/>',
        '<circle cx="26" cy="26" r="6" fill="#ff5f57"/><circle cx="46" cy="26" r="6" fill="#febc2e"/>',
        '<circle cx="66" cy="26" r="6" fill="#28c840"/>',
        f'<text x="{W/2}" y="30" fill="{DIM}" font-size="12" text-anchor="middle">'
        f'{USER.lower()}@github ~ % neofetch</text>',
        f'<rect x="0" y="48" width="{W}" height="1" fill="#21262d"/>',
        '<g shape-rendering="crispEdges">',
    ]

    for row, runs in enumerate(a):
        for x0, x1, colour in runs:
            p.append(
                f'<rect x="{36 + x0*CW:.2f}" y="{art_y + row*CH/2:.2f}" '
                f'width="{(x1-x0)*CW:.2f}" height="{CH/2:.2f}" fill="{colour}"/>'
            )
    p.append("</g>")

    y = text_top
    p.append(f'<text x="{INFO_X}" y="{y}" fill="{ACCENT}" font-size="17" font-weight="700">mahmoud@github</text>')
    y += 16
    p.append(f'<rect x="{INFO_X}" y="{y}" width="{KEY_W + 150}" height="1" fill="#30363d"/>')
    y += LINE_H + 2
    for k, v in rows:
        p.append(
            f'<text x="{INFO_X}" y="{y}" fill="{KEY}" font-size="13" font-weight="600">{k}</text>'
            f'<text x="{INFO_X + KEY_W}" y="{y}" fill="{VALUE}" font-size="13">{esc(v)}</text>'
        )
        y += LINE_H

    p.append(f'<rect x="16" y="{H-18}" width="{W-32}" height="2" rx="1" fill="url(#bar)"/>')
    p.append("</svg>")
    open(targets, "w").write("\n".join(p))
    print(f"wrote {targets} ({os.path.getsize(targets)} bytes) — {s}")


if __name__ == "__main__":
    build(os.path.join(ROOT, ".avatar.png"), os.path.join(ROOT, "card.svg"))
