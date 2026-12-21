#!/usr/bin/env python3
"""Render the profile artwork: card.svg (neofetch) + graph.svg (contribution year).

Live data comes from the GitHub API (GH_TOKEN optional), the avatar from the
profile. Everything is SVG; the photo is embedded as a data URI so the files
render through GitHub's image proxy with no external requests.
"""
import base64
import io
import json
import math
import os
import urllib.request
from datetime import date, datetime

from PIL import Image, ImageEnhance, ImageOps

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
ACCENT, KEY, VALUE, DIM, BG = "#7ee787", "#a5d6ff", "#f0f6fc", "#8b949e", "#0d1117"
LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

W = 960                   # both images
TOP = 88                  # y where card content starts
ORB_R = 84                # avatar orb radius
ORB_X = 152               # orb centre x
INFO_X, KEY_W, LINE_H = 288, 112, 21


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


def avatar_uri(path):
    """Fetch the profile photo, square-crop it, return a compact data URI."""
    with urllib.request.urlopen(f"https://github.com/{USER}.png", timeout=30) as r:
        open(path, "wb").write(r.read())
    im = ImageOps.fit(Image.open(path).convert("RGB"), (320, 320),
                      method=Image.LANCZOS, centering=(0.5, 0.42))
    # the source photo is a dark B&W frame; lift it before the blue grade eats the shadows
    im = ImageEnhance.Brightness(ImageOps.autocontrast(im, cutoff=1)).enhance(1.18)
    im = ImageEnhance.Contrast(im).enhance(1.06)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def defs(h, orb_cy):
    return f"""<defs>
<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="#7ee787"/><stop offset=".5" stop-color="#79c0ff"/><stop offset="1" stop-color="#d2a8ff"/></linearGradient>
<linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7ee787"/><stop offset=".45" stop-color="#79c0ff"/><stop offset="1" stop-color="#d2a8ff"/></linearGradient>
<linearGradient id="glass" x1="0" y1="0" x2=".6" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".30"/><stop offset=".42" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="wash" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#79c0ff" stop-opacity=".22"/><stop offset="1" stop-color="#d2a8ff" stop-opacity=".20"/></linearGradient>
<radialGradient id="glow"><stop offset=".45" stop-color="#79c0ff" stop-opacity=".30"/><stop offset="1" stop-color="#79c0ff" stop-opacity="0"/></radialGradient>
<radialGradient id="vig"><stop offset=".58" stop-color="#0d1117" stop-opacity="0"/><stop offset="1" stop-color="#0d1117" stop-opacity=".62"/></radialGradient>
<radialGradient id="haze"><stop offset="0" stop-color="#7ee787" stop-opacity=".10"/><stop offset="1" stop-color="#7ee787" stop-opacity="0"/></radialGradient>
<radialGradient id="haze2"><stop offset="0" stop-color="#d2a8ff" stop-opacity=".12"/><stop offset="1" stop-color="#d2a8ff" stop-opacity="0"/></radialGradient>
<filter id="duo" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/><feComponentTransfer><feFuncR type="linear" slope=".86" intercept=".06"/><feFuncG type="linear" slope=".93" intercept=".10"/><feFuncB type="linear" slope=".96" intercept=".19"/></feComponentTransfer></filter>
<filter id="soft" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="9"/></filter>
<filter id="rim" x="-25%" y="-25%" width="150%" height="150%"><feGaussianBlur stdDeviation="2.5"/></filter>
<clipPath id="orb"><circle cx="{ORB_X}" cy="{orb_cy}" r="{ORB_R - 6}"/></clipPath>
<clipPath id="win"><rect width="{W}" height="{h}" rx="14"/></clipPath>
</defs>"""


def frame(title, h, orb_cy=0):
    """Opening tags shared by both images: rounded window, traffic lights, rule."""
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
        f'font-family="{FONT}">',
        defs(h, orb_cy),
        f'<g clip-path="url(#win)"><rect width="{W}" height="{h}" fill="{BG}"/>'
        f'<ellipse cx="{W-90}" cy="40" rx="330" ry="200" fill="url(#haze2)"/>'
        f'<ellipse cx="60" cy="{h}" rx="300" ry="220" fill="url(#haze)"/></g>',
        f'<rect x=".5" y=".5" width="{W-1}" height="{h-1}" rx="14" fill="none" stroke="#30363d"/>',
        f'<rect x="14" y="1" width="{W-28}" height="1" fill="url(#glass)" opacity=".8"/>',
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


def arc(cx, cy, r, a0, a1):
    """SVG arc path between two angles (degrees, y-down)."""
    x0, y0 = cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0))
    x1, y1 = cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1))
    large = 1 if abs(a1 - a0) > 180 else 0
    return f"M {x0:.2f},{y0:.2f} A {r},{r} 0 {large} 1 {x1:.2f},{y1:.2f}"


def orb(uri, cy):
    """The photo as a lit glass orb: halo, gradient ring, colour grade, sheen."""
    r = ORB_R
    return [
        f'<ellipse cx="{ORB_X}" cy="{cy+r*0.95}" rx="{r*0.78}" ry="{r*0.16}" fill="#000" opacity=".55" filter="url(#soft)"/>',
        f'<circle cx="{ORB_X}" cy="{cy}" r="{r*1.32}" fill="url(#glow)"/>',
        f'<circle cx="{ORB_X}" cy="{cy}" r="{r-2}" fill="none" stroke="url(#ring)" stroke-width="4" opacity=".85" filter="url(#rim)"/>',
        f'<image href="{uri}" x="{ORB_X-r+6}" y="{cy-r+6}" width="{2*(r-6)}" height="{2*(r-6)}" '
        f'preserveAspectRatio="xMidYMid slice" clip-path="url(#orb)" filter="url(#duo)"/>',
        f'<g clip-path="url(#orb)">'
        f'<circle cx="{ORB_X}" cy="{cy}" r="{r-6}" fill="url(#wash)" opacity=".75"/>'
        f'<circle cx="{ORB_X}" cy="{cy}" r="{r-6}" fill="url(#glass)"/>'
        f'<circle cx="{ORB_X}" cy="{cy}" r="{r-6}" fill="url(#vig)"/>'
        f'<circle cx="{ORB_X}" cy="{cy}" r="{r-7}" fill="none" stroke="#000" stroke-width="5" opacity=".55" filter="url(#rim)"/></g>',
        f'<circle cx="{ORB_X}" cy="{cy}" r="{r-2}" fill="none" stroke="url(#ring)" stroke-width="2"/>',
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

    text_top = TOP + 20
    text_bottom = text_top + 16 + LINE_H + 2 + (len(rows) - 1) * LINE_H
    H = int(text_bottom + 34)
    cy = (text_top + text_bottom) / 2

    p = frame("neofetch", H, cy)
    p += orb(avatar_uri(avatar_path), cy)

    y = text_top
    p.append(f'<text x="{INFO_X}" y="{y}" fill="url(#ring)" font-size="17" font-weight="700">mahmoud@github</text>')
    y += 16
    p.append(f'<rect x="{INFO_X}" y="{y}" width="{KEY_W + 190}" height="1" fill="url(#bar)" opacity=".5"/>')
    y += LINE_H + 8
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

    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    seen = ""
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
