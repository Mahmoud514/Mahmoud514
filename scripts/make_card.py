#!/usr/bin/env python3
"""Render the profile artwork: card.svg (neofetch) + graph.svg (contribution year).

Live data comes from the GitHub API (GH_TOKEN optional), the avatar from the
profile. Everything is plain SVG made of rects and text, so it renders the same
through GitHub's image proxy.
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
LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

W = 960                   # both images
TOP = 88                  # y where card content starts
ART_COLS, ART_ROWS = 56, 28
CW, CH = 6.0, 7.2         # art cell width, cell height (two colour rows per cell)
INFO_X, KEY_W, LINE_H = 400, 112, 21


def token():
    return os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")


def api(path, data=None):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        data=json.dumps(data).encode() if data else None,
    )
    if token():
        req.add_header("Authorization", "Bearer " + token())
    req.add_header("Accept", "application/vnd.github+json")
    if data:
        req.add_header("Content-Type", "application/json")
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


def calendar():
    q = ('query { user(login:"%s") { contributionsCollection { contributionCalendar '
         '{ totalContributions weeks { contributionDays { date contributionCount weekday } } } } } }' % USER)
    return api("/graphql", {"query": q})["data"]["user"]["contributionsCollection"]["contributionCalendar"]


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


def frame(title, h, gradient="bar"):
    """Opening tags shared by both images: rounded window, traffic lights, rule."""
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
        f'font-family="{FONT}">',
        '<defs><linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="#7ee787"/>'
        '<stop offset=".5" stop-color="#79c0ff"/><stop offset="1" stop-color="#d2a8ff"/></linearGradient>'
        f'<clipPath id="r"><rect width="{W}" height="{h}" rx="14"/></clipPath></defs>',
        f'<g clip-path="url(#r)"><rect width="{W}" height="{h}" fill="{BG}"/></g>',
        f'<rect x=".5" y=".5" width="{W-1}" height="{h-1}" rx="14" fill="none" stroke="#30363d"/>',
        '<circle cx="26" cy="26" r="6" fill="#ff5f57"/><circle cx="46" cy="26" r="6" fill="#febc2e"/>'
        '<circle cx="66" cy="26" r="6" fill="#28c840"/>',
        f'<text x="{W/2}" y="30" fill="{DIM}" font-size="12" text-anchor="middle">'
        f'{USER.lower()}@github ~ % {title}</text>',
        f'<rect x="0" y="48" width="{W}" height="1" fill="#21262d"/>',
    ]


def close(h):
    return [
        f'<rect x="16" y="{h-18}" width="{W-32}" height="2" rx="1" fill="url(#bar)"/>',
        "</svg>",
    ]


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

    p = frame("neofetch", H)
    p.append('<g shape-rendering="crispEdges">')
    for row, runs in enumerate(art(Image.open(avatar_path))):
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

    p += close(H)
    open(targets, "w").write("\n".join(p))
    print(f"wrote {targets} ({os.path.getsize(targets)} bytes) — {s}")


def graph(targets):
    cal = calendar()
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    total = cal["totalContributions"]

    counts = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    cuts = [counts[int(len(counts) * q)] for q in (0.25, 0.5, 0.75)]

    def level(n):
        if n == 0:
            return 0
        return 1 + sum(n > c for c in cuts)

    best = max(days, key=lambda d: d["contributionCount"])
    streak = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        streak = max(streak, run)

    STEP, SIZE, GX, GY = 15, 13, 84, 148
    H = GY + 7 * STEP + 62
    p = frame("git log --graph --all", H)
    p.append(f'<text x="32" y="88" fill="{VALUE}" font-size="17" font-weight="700">'
             f'{total} contributions in the last year</text>')
    p.append(f'<text x="{W-32}" y="88" fill="{DIM}" font-size="12" text-anchor="end">'
             f'{days[0]["date"]} → {days[-1]["date"]}</text>')

    months, seen = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], ""
    for i, week in enumerate(cal["weeks"]):
        m = months[int(week["contributionDays"][0]["date"][5:7]) - 1]
        if m != seen:
            p.append(f'<text x="{GX + i*STEP}" y="{GY - 12}" fill="{DIM}" font-size="11">{m}</text>')
            seen = m

    for label, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        p.append(f'<text x="{GX - 12}" y="{GY + row*STEP + 10}" fill="{DIM}" font-size="11" '
                 f'text-anchor="end">{label}</text>')

    for i, week in enumerate(cal["weeks"]):
        for d in week["contributionDays"]:
            p.append(f'<rect x="{GX + i*STEP}" y="{GY + d["weekday"]*STEP}" width="{SIZE}" '
                     f'height="{SIZE}" rx="2" fill="{LEVELS[level(d["contributionCount"])]}"/>')

    # a little car doing laps over the grid (SMIL, works inside <img>)
    xs, xe, rad = GX - 14, GX + (len(cal["weeks"]) - 1) * STEP + SIZE + 14, 8
    ys = [GY + i * STEP + SIZE / 2 for i in range(7)]
    d = f"M {xs},{ys[0]}"
    for i, y in enumerate(ys):
        if i % 2 == 0:
            d += f" L {xe-rad},{y} Q {xe},{y} {xe},{y+rad}"
        else:
            d += f" L {xs+rad},{y} Q {xs},{y} {xs},{y+rad}"
        if i < 6:
            d += f" L {xs if i % 2 == 0 else xe},{ys[i+1]-rad}"
            d += f" Q {xs if i % 2 == 0 else xe},{ys[i+1]} "
            d += f"{xs+rad if i % 2 == 0 else xe-rad},{ys[i+1]}"
    p.append(
        '<g><animateMotion dur="22s" repeatCount="indefinite" rotate="auto" '
        f'path="{d}"/><g>'
        '<rect x="-11" y="-5" width="22" height="10" rx="3" fill="#f0883e"/>'
        '<rect x="-3" y="-4" width="9" height="8" rx="2" fill="#161b22"/>'
        '<rect x="-9" y="-4" width="4" height="3" rx="1" fill="#161b22"/>'
        '<rect x="-9" y="1" width="4" height="3" rx="1" fill="#161b22"/>'
        '<rect x="8" y="-4" width="2" height="2" fill="#ffe08a"/>'
        '<rect x="8" y="2" width="2" height="2" fill="#ffe08a"/>'
        '<rect x="-8" y="-7" width="5" height="2" rx="1" fill="#0d1117"/>'
        '<rect x="-8" y="5" width="5" height="2" rx="1" fill="#0d1117"/>'
        '<rect x="5" y="-7" width="5" height="2" rx="1" fill="#0d1117"/>'
        '<rect x="5" y="5" width="5" height="2" rx="1" fill="#0d1117"/>'
        '</g></g>'
    )

    sy = GY + 7 * STEP + 24
    p.append(f'<text x="32" y="{sy}" fill="{DIM}" font-size="12">best day {best["contributionCount"]} '
             f'({best["date"]}) · longest streak {streak}d · '
             f'{sum(1 for d in days if d["contributionCount"])} active days</text>')
    lx = W - 32 - 5 * 17 - 40
    p.append(f'<text x="{lx - 46}" y="{sy}" fill="{DIM}" font-size="12" text-anchor="end">Less</text>')
    for i, colour in enumerate(LEVELS):
        p.append(f'<rect x="{lx + i*17}" y="{sy - 10}" width="{SIZE}" height="{SIZE}" rx="2" fill="{colour}"/>')
    p.append(f'<text x="{lx + 5*17 + 6}" y="{sy}" fill="{DIM}" font-size="12">More</text>')

    p += close(H)
    open(targets, "w").write("\n".join(p))
    print(f"wrote {targets} ({os.path.getsize(targets)} bytes) — {total} contributions, streak {streak}d")


if __name__ == "__main__":
    build(os.path.join(ROOT, ".avatar.png"), os.path.join(ROOT, "card.svg"))
    graph(os.path.join(ROOT, "graph.svg"))
