import random
from pathlib import Path

W, H = 840, 220
random.seed(7)
out = []
add = out.append

FONT = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["11111","00100","00100","00100","00100","00100","11111"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    " ": ["00000"] * 7,
}

def text(s, x0, y0, scale, color, cls=""):
    parts = []
    x = x0
    for ch in s:
        for r, row in enumerate(FONT[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    parts.append(f'<rect x="{x + c*scale}" y="{y0 + r*scale}" width="{scale}" height="{scale}"/>')
        x += 6 * scale
    return f'<g fill="{color}" class="{cls}">' + "".join(parts) + "</g>"

def text_width(s, scale):
    return len(s) * 6 * scale - scale

def build_car():
    w = 43
    g = [["."] * w for _ in range(10)]
    def fill(r, a, b, ch):
        for c in range(a, b + 1):
            g[r][c] = ch
    fill(0, 17, 26, "E")
    fill(1, 14, 16, "E"); fill(1, 17, 26, "T"); fill(1, 27, 28, "E")
    fill(2, 11, 13, "E"); fill(2, 14, 20, "T"); g[2][21] = "C"; fill(2, 22, 29, "T"); fill(2, 30, 31, "E")
    fill(3, 9, 10, "E"); fill(3, 11, 20, "T"); g[3][21] = "C"; fill(3, 22, 31, "T"); fill(3, 32, 33, "E")
    fill(4, 3, 8, "E"); fill(4, 9, 33, "C"); fill(4, 34, 41, "E")
    g[5][1] = "L"; fill(5, 2, 40, "M"); fill(5, 41, 42, "H")
    g[6][1] = "L"; fill(6, 2, 42, "M"); fill(6, 5, 38, "S")
    fill(7, 1, 42, "M")
    fill(8, 2, 41, "M")
    fill(9, 3, 40, "D")
    for r, spans in ((6, ((7, 13), (31, 37))), (7, ((6, 14), (30, 38))), (8, ((6, 14), (30, 38))), (9, ((6, 14), (30, 38)))):
        for x0, x1 in spans:
            for c in range(x0, x1 + 1):
                g[r][c] = "."
    return ["".join(row) for row in g]

CAR = build_car()
WHEEL_A = ["..KKKK..", ".KGGGGK.", "KGGKKGGK", "KGKGGKGK", "KGKGGKGK", "KGGKKGGK", ".KGGGGK.", "..KKKK.."]
WHEEL_B = ["..KKKK..", ".KGKKGK.", "KGGGGGGK", "KKGKKGKK", "KKGKKGKK", "KGGGGGGK", ".KGKKGK.", "..KKKK.."]
PAL = {
    "M": "#16161c", "E": "#7a7a96", "S": "#3c3c4e", "D": "#0e0e12",
    "T": "#2a3552", "C": "#d4d7e0", "L": "#ff2d3d", "H": "#eaf6ff",
    "K": "#08080a", "G": "#b8bcc8",
}

def sprite(rows, x0, y0, s):
    parts = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != ".":
                parts.append(f'<rect x="{x0 + c*s}" y="{y0 + r*s}" width="{s}" height="{s}" fill="{PAL[ch]}"/>')
    return "".join(parts)

add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" shape-rendering="crispEdges">')
add("""<style>
.scroll-slow{animation:scroll 24s linear infinite}
.scroll-fast{animation:scroll 1.2s linear infinite}
.bob{animation:bob .4s steps(2) infinite}
.wa{animation:blink .2s steps(1) infinite}
.wb{animation:blink .2s steps(1) infinite reverse}
.led{animation:blink 1.6s steps(1) infinite}
.star{animation:blink 2.4s steps(1) infinite}
.press{animation:blink 1.2s steps(1) infinite}
.puff{animation:puff .8s steps(4) infinite}
@keyframes scroll{from{transform:translateX(0)}to{transform:translateX(-840px)}}
@keyframes bob{0%{transform:translateY(0)}100%{transform:translateY(-4px)}}
@keyframes blink{0%{opacity:1}50%{opacity:0}}
@keyframes puff{0%{transform:translate(0,0);opacity:.9}100%{transform:translate(-40px,-8px);opacity:0}}
</style>""")

for i, col in enumerate(["#0b0820", "#130c33", "#1c1147", "#2a1660", "#3b1a6e"]):
    add(f'<rect x="0" y="{i*28}" width="{W}" height="28" fill="{col}"/>')
add(f'<rect x="0" y="140" width="{W}" height="{H-140}" fill="#2a1660"/>')

stars = 0
while stars < 28:
    x, y = random.randrange(0, W, 4), random.randrange(4, 90, 4)
    if 200 < x < 640 and y < 92:
        continue
    stars += 1
    add(f'<rect class="star" style="animation-delay:{random.random()*2.4:.2f}s" x="{x}" y="{y}" width="4" height="4" fill="#fff6c9"/>')
add('<g fill="#fff6c9"><rect x="724" y="24" width="24" height="24"/><rect x="720" y="28" width="32" height="16"/></g><g fill="#2a1660"><rect x="736" y="24" width="16" height="16"/></g>')

def skyline_tile(offset):
    parts = []
    x = 0
    while x < W:
        w = random.choice([40, 48, 56, 64])
        h = random.choice([48, 56, 64, 72, 80])
        top = 148 - h
        parts.append(f'<rect x="{offset+x}" y="{top}" width="{w-4}" height="{h}" fill="#1a1238"/>')
        parts.append(f'<rect x="{offset+x}" y="{top}" width="{w-4}" height="4" fill="#3d2c7a"/>')
        for ly in range(top + 8, 140, 8):
            for lx in range(x + 6, x + w - 8, 10):
                color = random.choice(["#39ff88", "#39ff88", "#7fe7ff", "#ff4d6d", "#ffe066"])
                if random.random() < 0.55:
                    parts.append(f'<rect class="led" style="animation-delay:{random.random()*1.6:.2f}s" x="{offset+lx}" y="{ly}" width="4" height="4" fill="{color}"/>')
        x += w
    return "".join(parts)

state = random.getstate()
tile = skyline_tile(0)
random.setstate(state)
tile2 = skyline_tile(W)
add(f'<g class="scroll-slow">{tile}{tile2}</g>')

add(f'<rect x="0" y="148" width="{W}" height="52" fill="#2c2c36"/>')
add(f'<rect x="0" y="148" width="{W}" height="4" fill="#e10600"/>')
add(f'<rect x="0" y="196" width="{W}" height="4" fill="#e10600"/>')
dashes = "".join(f'<rect x="{x}" y="172" width="24" height="4" fill="#ffe066"/>' for x in range(0, 2*W, 56))
add(f'<g class="scroll-fast">{dashes}</g>')
add(f'<rect x="0" y="200" width="{W}" height="20" fill="#0b0820"/>')

cx, cy, s = 250, 106, 6
add('<g class="bob">')
beam = "".join(f'<rect x="{cx + 43*s + i*8}" y="{cy + 5*s - i*2}" width="8" height="{10 + i*4}" fill="#fff6c9" opacity="{0.22 - i*0.012:.3f}"/>' for i in range(16))
add(beam)
for d in (0, .27, .54):
    add(f'<rect class="puff" style="animation-delay:{d}s" x="{cx}" y="{cy+8*s}" width="8" height="8" fill="#6b6b80"/>')
for i in range(3):
    add(f'<rect class="puff" style="animation-delay:{i*.25:.2f}s" x="{cx-30-i*24}" y="{cy+10+i*10}" width="12" height="4" fill="#7fe7ff"/>')
add(sprite(CAR, cx, cy, s))
for wx in (cx + 6*s, cx + 30*s):
    add(f'<g class="wa">{sprite(WHEEL_A, wx, cy + 6*s, s)}</g>')
    add(f'<g class="wb">{sprite(WHEEL_B, wx, cy + 6*s, s)}</g>')
add('</g>')

name = "SAHIL BABLANI"
ns = 5
nx = (W - text_width(name, ns)) // 2
add(text(name, nx + 4, 24 + 4, ns, "#e10600"))
add(text(name, nx, 24, ns, "#ffffff"))
ps = "PRESS START"
pss = 2
add(text(ps, (W - text_width(ps, pss)) // 2, 204, pss, "#ffe066", "press"))

add("</svg>")
(Path(__file__).resolve().parent.parent / "assets" / "banner.svg").write_text("".join(out))
print("ok", sum(len(x) for x in out))
