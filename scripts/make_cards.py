#!/usr/bin/env python3
"""Render arcade-style profile cards from public pull request data."""
import base64
import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

LOGIN = os.environ.get("PROFILE_LOGIN", "Sahil-Bablani")
WEBSITE = os.environ.get("PROFILE_WEBSITE", "sahil-bablani.github.io")
ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("CARDS_OUT", ROOT / "assets"))
TOKEN = os.environ.get("GITHUB_TOKEN", "")
CARDS = OUT / "cards"
README = Path(os.environ.get("PROFILE_README", ROOT / "README.md"))
START, END = "<!-- cards:start -->", "<!-- cards:end -->"
ALL_PRS = "https://github.com/search?" + urllib.parse.urlencode({"q": f"is:pr is:public author:{LOGIN} -user:{LOGIN}", "type": "pullrequests"})

W = 840
BG, PANEL, EDGE, RED = "#0b0820", "#130c33", "#3d2c7a", "#e10600"
YELLOW, CYAN, GREEN, WHITE, MUTED = "#ffe066", "#7fe7ff", "#39ff88", "#f4f1ff", "#9b93c9"
FONT = base64.b64encode((ROOT / "assets" / "fonts" / "PressStart2P.woff2").read_bytes()).decode()


def api(path, params=None):
    url = "https://api.github.com" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fetch_prs():
    q = f"is:pr is:public author:{LOGIN} -user:{LOGIN}"
    items, page = [], 1
    while True:
        data = api("/search/issues", {"q": q, "per_page": 100, "page": page})
        items += data["items"]
        if len(items) >= data["total_count"] or not data["items"]:
            break
        page += 1
    prs, stars = [], {}
    for it in items:
        repo = it["repository_url"].split("/repos/", 1)[1]
        merged_at = (it.get("pull_request") or {}).get("merged_at")
        if merged_at:
            status = "merged"
        elif it["state"] == "open":
            status = "draft" if it.get("draft") else "open"
        else:
            continue
        if repo not in stars:
            stars[repo] = api(f"/repos/{repo}")["stargazers_count"]
        prs.append({
            "repo": repo, "number": it["number"], "title": it["title"], "status": status,
            "date": (merged_at or it["created_at"])[:10], "stars": stars[repo],
            "url": it["html_url"],
        })
    order = {"merged": 0, "open": 1, "draft": 2}
    prs.sort(key=lambda p: p["date"], reverse=True)
    prs.sort(key=lambda p: order[p["status"]])
    return prs


def svg_open(h, extra_css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}">'
        f'<style>@font-face{{font-family:"P";src:url(data:font/woff2;base64,{FONT}) format("woff2")}}'
        'text{font-family:"P",monospace;dominant-baseline:middle}'
        '.blink{animation:b 1.2s steps(1) infinite}@keyframes b{50%{opacity:0}}'
        f'{extra_css}</style>'
    )


def frame(h, border=RED):
    s = 4
    parts = [f'<rect x="{s}" y="0" width="{W-2*s}" height="{h}" fill="{border}"/>']
    parts.append(f'<rect x="0" y="{s}" width="{W}" height="{h-2*s}" fill="{border}"/>')
    parts.append(f'<rect x="{2*s}" y="{s}" width="{W-4*s}" height="{h-2*s}" fill="{PANEL}"/>')
    parts.append(f'<rect x="{s}" y="{2*s}" width="{W-2*s}" height="{h-4*s}" fill="{PANEL}"/>')
    return "".join(parts)


def t(x, y, s, size, fill, anchor="start", cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{c}>{escape(str(s))}</text>'


def title(text, y):
    return t(W // 2 + 3, y + 3, text, 20, RED, "middle") + t(W // 2, y, text, 20, YELLOW, "middle")


def short(n):
    return f"{n/1000:.1f}K" if n >= 1000 else str(n)


def ordinal(n):
    return {1: "1ST", 2: "2ND", 3: "3RD"}.get(n, f"{n}TH")


def tile(h, body, border=EDGE):
    return svg_open(h) + frame(h, border) + body + "</svg>"


def empty_tile():
    return tile(56, t(W // 2, 29, "INSERT COIN", 12, YELLOW, "middle", "blink"))


def scoreboard(prs):
    """Return the header tile and one (svg, href, alt) tile per repository."""
    repos = {}
    for p in prs:
        r = repos.setdefault(p["repo"], {"repo": p["repo"], "stars": p["stars"], "total": 0, "merged": 0})
        r["total"] += 1
        r["merged"] += p["status"] == "merged"
    rows = sorted(repos.values(), key=lambda r: (-r["merged"], -r["total"], -r["stars"]))
    merged = sum(r["merged"] for r in rows)
    open_ = len(prs) - merged
    head = [title("HIGH SCORES", 46)]
    head.append(t(W // 2 - 200, 84, "MERGED", 10, MUTED, "end") + t(W // 2 - 190, 84, f"{merged:02d}", 10, GREEN))
    head.append(t(W // 2 + 10, 84, "OPEN", 10, MUTED, "end") + t(W // 2 + 20, 84, f"{open_:02d}", 10, CYAN))
    head.append(t(W // 2 + 190, 84, "REPOS", 10, MUTED, "end") + t(W // 2 + 200, 84, f"{len(rows):02d}", 10, YELLOW))
    head.append(t(44, 124, "RANK", 10, CYAN) + t(140, 124, "REPO", 10, CYAN)
                + t(590, 124, "STARS", 10, CYAN, "end") + t(690, 124, "PRS", 10, CYAN, "end")
                + t(800, 124, "MERGED", 10, CYAN, "end"))
    tiles = []
    for i, r in enumerate(rows):
        color = YELLOW if i == 0 else WHITE
        body = (t(44, 23, ordinal(i + 1), 12, color) + t(140, 23, r["repo"], 12, color)
                + t(590, 23, short(r["stars"]), 12, MUTED, "end")
                + t(690, 23, r["total"], 12, WHITE, "end")
                + t(800, 23, r["merged"], 12, GREEN if r["merged"] else MUTED, "end"))
        alt = f'{ordinal(i + 1).lower()}: {r["repo"]}, {r["total"]} pull request{"s" if r["total"] != 1 else ""}, {r["merged"]} merged'
        tiles.append((tile(46, body, RED if i == 0 else EDGE), f'https://github.com/{r["repo"]}', alt))
    return tile(146, "".join(head), RED), tiles


def pr_log(prs):
    """Return the header tile and one (svg, href, alt) tile per pull request."""
    head = tile(96, title("PLAYER LOG", 40) + t(W // 2, 74, "SELECT A ROW TO VIEW THE PR", 8, MUTED, "middle", "blink"), RED)
    colors = {"merged": GREEN, "open": CYAN, "draft": MUTED}
    max_chars = 92
    tiles = []
    for p in prs:
        c = colors[p["status"]]
        label = p["status"].upper()
        body = [f'<rect x="32" y="14" width="{len(label)*10+16}" height="20" fill="{c}"/>',
                t(40, 25, label, 10, BG),
                t(len(label) * 10 + 60, 25, f'{p["repo"]} #{p["number"]}', 10, YELLOW),
                t(808, 25, datetime.strptime(p["date"], "%Y-%m-%d").strftime("%b %d %Y").upper(), 8, MUTED, "end")]
        title_text = p["title"] if len(p["title"]) <= max_chars else p["title"][: max_chars - 3] + "..."
        body.append(t(32, 49, title_text, 8, WHITE))
        alt = f'{label.lower()}: {p["repo"]} #{p["number"]}: {p["title"]}'
        tiles.append((tile(66, "".join(body), c), p["url"], alt))
    return head, tiles


def website_button():
    w, h, s = 420, 48, 4
    label = WEBSITE.upper()
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges">'
           f'<style>@font-face{{font-family:"P";src:url(data:font/woff2;base64,{FONT}) format("woff2")}}'
           'text{font-family:"P",monospace;dominant-baseline:middle}'
           '.blink{animation:b 1s steps(1) infinite}@keyframes b{50%{opacity:0}}</style>']
    out.append(f'<rect x="{s}" y="0" width="{w-2*s}" height="{h}" fill="{RED}"/>')
    out.append(f'<rect x="0" y="{s}" width="{w}" height="{h-2*s}" fill="{RED}"/>')
    out.append(f'<rect x="{2*s}" y="{s}" width="{w-4*s}" height="{h-2*s-s}" fill="{PANEL}"/>')
    out.append(f'<rect x="{s}" y="{2*s}" width="{w-2*s}" height="{h-4*s-s}" fill="{PANEL}"/>')
    out.append(f'<rect x="{s}" y="{h-2*s}" width="{w-2*s}" height="{s}" fill="#8b0000"/>')
    arrow = "".join(f'<rect x="{24 + c*4}" y="{h//2 - 2 - 8 + r*4}" width="4" height="4"/>'
                    for r, row in enumerate(["1000", "1100", "1110", "1111", "1110", "1100", "1000"])
                    for c, bit in enumerate(row) if bit == "1")
    out.append(f'<g class="blink" fill="{YELLOW}">{arrow}</g>')
    out.append(f'<text x="{(w + 44) // 2}" y="{h//2 - 1}" font-size="12" fill="{WHITE}" text-anchor="middle">{escape(label)}</text>')
    out.append("</svg>")
    return "".join(out)


def save(svg, name):
    """Write a tile under a content-hashed name so README links and images never disagree."""
    path = CARDS / f"{name}-{hashlib.sha256(svg.encode()).hexdigest()[:10]}.svg"
    path.write_text(svg)
    return path.relative_to(README.parent).as_posix()


def img(src, alt, href=None):
    tag = f'<img width="100%" alt="{escape(alt, {chr(34): "&quot;"})}" src="{src}">'
    return f'<a href="{escape(href, {chr(34): "&quot;"})}">{tag}</a>' if href else tag


def render_section(prs):
    for old in CARDS.glob("*.svg"):
        old.unlink()
    lines = []
    head, rows = scoreboard(prs)
    lines.append(img(save(head, "scores-head"), "High scores: pull requests and merged pull requests by repository", ALL_PRS))
    for svg, href, alt in rows or [(empty_tile(), ALL_PRS, "No pull requests yet")]:
        lines.append(img(save(svg, "score"), alt, href))
    lines += ["", "<details>", "<summary><b>All pull requests</b></summary>", "<br>", ""]
    head, rows = pr_log(prs)
    lines.append(img(save(head, "log-head"), "Player log: each pull request with its status, repository, and title", ALL_PRS))
    for svg, href, alt in rows or [(empty_tile(), ALL_PRS, "No pull requests yet")]:
        lines.append(img(save(svg, "pr"), alt, href))
    lines += ["", "</details>"]
    return "\n".join(lines)


def main():
    prs = fetch_prs()
    CARDS.mkdir(parents=True, exist_ok=True)
    (OUT / "website.svg").write_text(website_button())
    readme = README.read_text()
    section = f"{START}\n{render_section(prs)}\n{END}"
    updated, count = re.subn(re.escape(START) + r".*?" + re.escape(END), lambda _: section, readme, flags=re.S)
    if count != 1:
        sys.exit(f"Expected one {START} ... {END} block in {README}")
    README.write_text(updated)
    print(f"Rendered {len(prs)} pull requests across {len({p['repo'] for p in prs})} repositories", file=sys.stderr)


if __name__ == "__main__":
    main()
