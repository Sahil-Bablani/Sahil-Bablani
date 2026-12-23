#!/usr/bin/env python3
"""Render arcade-style profile cards from public pull request data."""
import base64
import json
import os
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


def frame(h):
    s = 4
    parts = [f'<rect x="0" y="0" width="{W}" height="{h}" fill="{BG}"/>']
    parts.append(f'<rect x="{s}" y="0" width="{W-2*s}" height="{h}" fill="{RED}"/>')
    parts.append(f'<rect x="0" y="{s}" width="{W}" height="{h-2*s}" fill="{RED}"/>')
    parts.append(f'<rect x="{2*s}" y="{s}" width="{W-4*s}" height="{h-2*s}" fill="{PANEL}"/>')
    parts.append(f'<rect x="{s}" y="{2*s}" width="{W-2*s}" height="{h-4*s}" fill="{PANEL}"/>')
    parts.append(f'<rect x="{3*s}" y="{3*s}" width="{W-6*s}" height="{h-6*s}" fill="none" stroke="{EDGE}" stroke-width="2"/>')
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


def scoreboard(prs):
    repos = {}
    for p in prs:
        r = repos.setdefault(p["repo"], {"repo": p["repo"], "stars": p["stars"], "total": 0, "merged": 0})
        r["total"] += 1
        r["merged"] += p["status"] == "merged"
    rows = sorted(repos.values(), key=lambda r: (-r["merged"], -r["total"], -r["stars"]))
    merged = sum(r["merged"] for r in rows)
    open_ = len(prs) - merged
    h = 150 + max(len(rows), 1) * 32 + 20
    out = [svg_open(h), frame(h), title("HIGH SCORES", 46)]
    out.append(t(W // 2 - 200, 84, "MERGED", 10, MUTED, "end") + t(W // 2 - 190, 84, f"{merged:02d}", 10, GREEN))
    out.append(t(W // 2 + 10, 84, "OPEN", 10, MUTED, "end") + t(W // 2 + 20, 84, f"{open_:02d}", 10, CYAN))
    out.append(t(W // 2 + 190, 84, "REPOS", 10, MUTED, "end") + t(W // 2 + 200, 84, f"{len(rows):02d}", 10, YELLOW))
    hy = 124
    out.append(t(44, hy, "RANK", 10, CYAN) + t(140, hy, "REPO", 10, CYAN)
               + t(590, hy, "STARS", 10, CYAN, "end") + t(690, hy, "PRS", 10, CYAN, "end")
               + t(800, hy, "MERGED", 10, CYAN, "end"))
    out.append(f'<rect x="40" y="{hy+14}" width="{W-80}" height="2" fill="{EDGE}"/>')
    if not rows:
        out.append(t(W // 2, hy + 44, "INSERT COIN", 12, YELLOW, "middle", "blink"))
    for i, r in enumerate(rows):
        y = hy + 44 + i * 32
        color = YELLOW if i == 0 else WHITE
        out.append(t(44, y, ordinal(i + 1), 12, color) + t(140, y, r["repo"], 12, color)
                   + t(590, y, short(r["stars"]), 12, MUTED, "end")
                   + t(690, y, r["total"], 12, WHITE, "end")
                   + t(800, y, r["merged"], 12, GREEN if r["merged"] else MUTED, "end"))
    out.append("</svg>")
    return "".join(out)


def pr_log(prs):
    row_h = 52
    h = 96 + max(len(prs), 1) * row_h + 16
    out = [svg_open(h), frame(h), title("PLAYER LOG", 46)]
    colors = {"merged": GREEN, "open": CYAN, "draft": MUTED}
    max_chars = 92
    for i, p in enumerate(prs):
        y = 98 + i * row_h
        c = colors[p["status"]]
        label = p["status"].upper()
        out.append(f'<rect x="40" y="{y-10}" width="{len(label)*10+16}" height="20" fill="{c}"/>')
        out.append(t(48, y + 1, label, 10, BG))
        out.append(t(len(label) * 10 + 68, y + 1, f'{p["repo"]} #{p["number"]}', 10, YELLOW))
        out.append(t(800, y + 1, datetime.strptime(p["date"], "%Y-%m-%d").strftime("%b %d %Y").upper(), 8, MUTED, "end"))
        title_text = p["title"] if len(p["title"]) <= max_chars else p["title"][: max_chars - 3] + "..."
        out.append(t(40, y + 24, title_text, 8, WHITE))
    if not prs:
        out.append(t(W // 2, 104, "INSERT COIN", 12, YELLOW, "middle", "blink"))
    out.append("</svg>")
    return "".join(out)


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


def main():
    prs = fetch_prs()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "scoreboard.svg").write_text(scoreboard(prs))
    (OUT / "pr-log.svg").write_text(pr_log(prs))
    (OUT / "website.svg").write_text(website_button())
    print(f"Rendered {len(prs)} pull requests across {len({p['repo'] for p in prs})} repositories", file=sys.stderr)


if __name__ == "__main__":
    main()
