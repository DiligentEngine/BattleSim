# arena_concepts.py: BattleSim arena concept sheet, three directions (SVG, then a PNG through headless Edge).
import math, os, random, subprocess
OUT = os.path.dirname(os.path.abspath(__file__))
INK = "#2B2431"; SW = 5
def P(d, fill, sw=SW, stroke=INK, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'
def E(cx, cy, rx, ry, fill, sw=SW, stroke=INK, extra=""):
    return f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'
def C(cx, cy, r, fill, sw=SW, stroke=INK, extra=""): return E(cx, cy, r, r, fill, sw, stroke, extra)
def poly(pts): return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"
def disc(cx, cy, rx, ry, depth, top, side, sw=SW):
    """A drum seen from above at an angle: its side band, then its top."""
    d = (f"M{cx-rx:.1f} {cy:.1f} A{rx:.1f} {ry:.1f} 0 0 0 {cx+rx:.1f} {cy:.1f} L{cx+rx:.1f} {cy+depth:.1f} "
         f"A{rx:.1f} {ry:.1f} 0 0 1 {cx-rx:.1f} {cy+depth:.1f} Z")
    return P(d, side, sw) + E(cx, cy, rx, ry, top, sw)
def on_ring(cx, cy, rx, ry, a): return cx + rx * math.cos(a), cy + ry * math.sin(a)
def fighters(cx, cy, rx, ry, blue="#6EB7FF", red="#FF6B6B"):
    """The six fighters' spots, as soft coloured footprints (the teams' sides)."""
    s = ""
    for side, col in ((-1, blue), (1, red)):
        for (u, v) in ((0.45, -0.45), (0.72, 0.0), (0.42, 0.5)):
            x, y = cx + side * u * rx, cy + v * ry
            s += E(x, y, 30, 12, col, 3, INK, 'opacity="0.55"')
    return s
def pillar(x, y, h, w, top, body, broken=False, moss=None):
    s = P(poly([(x-w/2, y), (x-w/2, y-h), (x+w/2, y-h), (x+w/2, y)]), body)
    if broken:
        s += P(poly([(x-w/2-6, y-h), (x-w/2+4, y-h-18), (x+2, y-h-6), (x+w/2-6, y-h-22), (x+w/2+6, y-h)]), body)
    else:
        s += P(poly([(x-w/2-10, y-h), (x-w/2-10, y-h-16), (x+w/2+10, y-h-16), (x+w/2+10, y-h)]), top)
    s += P(poly([(x-w/2-8, y), (x-w/2-8, y-12), (x+w/2+8, y-12), (x+w/2+8, y)]), top)
    if moss:
        s += P(f"M{x-w/2-2:.0f} {y-h*0.55:.0f} C {x-w/4:.0f} {y-h*0.62:.0f}, {x:.0f} {y-h*0.5:.0f}, {x+w/2+2:.0f} {y-h*0.58:.0f} "
               f"L{x+w/2+2:.0f} {y-h*0.42:.0f} C {x:.0f} {y-h*0.36:.0f}, {x-w/4:.0f} {y-h*0.46:.0f}, {x-w/2-2:.0f} {y-h*0.4:.0f} Z", moss, 3)
    return s
def tree(x, y, s=1.0, leaf="#5FAE5A", dark="#3E8A4A", trunk="#8A5A3B"):
    t = P(poly([(x-8*s, y), (x-6*s, y-50*s), (x+6*s, y-50*s), (x+8*s, y)]), trunk, 4)
    for i, (dy, w) in enumerate(((50, 46), (85, 38), (115, 28))):
        t += P(poly([(x-w*s, y-(dy-10)*s), (x, y-(dy+48)*s), (x+w*s, y-(dy-10)*s)]), leaf if i % 2 == 0 else dark, 4)
    return t
def flag(x, y, col):
    return (P(f"M{x} {y} L{x} {y-130}", "none", 6) +
            P(f"M{x} {y-128} L{x+52} {y-120} L{x+46} {y-96} L{x+54} {y-74} L{x} {y-80} Z", col, 4))
def brazier(x, y):
    return (P(poly([(x-6, y), (x-4, y-60), (x+4, y-60), (x+6, y)]), "#5A4A44", 4) +
            P(f"M{x-20} {y-60} L{x+20} {y-60} L{x+14} {y-76} L{x-14} {y-76} Z", "#7A6A60", 4) +
            C(x, y-92, 34, "url(#glowAmber)", 0, "none") +
            P(f"M{x-12} {y-76} C {x-16} {y-96}, {x-2} {y-100}, {x} {y-118} C {x+6} {y-100}, {x+18} {y-94}, {x+12} {y-76} Z", "#FFB347", 3))
def mushroom(x, y, s, cap="#FF7B7B"):
    return (P(poly([(x-6*s, y), (x-5*s, y-18*s), (x+5*s, y-18*s), (x+6*s, y)]), "#F4E6D0", 3) +
            P(f"M{x-20*s} {y-16*s} C {x-20*s} {y-38*s}, {x+20*s} {y-38*s}, {x+20*s} {y-16*s} Z", cap, 3) +
            C(x-7*s, y-25*s, 3*s, "#FFF", 0, "none") + C(x+6*s, y-28*s, 2.5*s, "#FFF", 0, "none"))
def crystal(x, y, s, col="#9BE7FF", dark="#5FC4F0"):
    return (P(poly([(x-10*s, y), (x-12*s, y-40*s), (x, y-62*s), (x+12*s, y-40*s), (x+10*s, y)]), col, 4) +
            P(poly([(x, y-62*s), (x+12*s, y-40*s), (x+10*s, y), (x+2*s, y)]), dark, 0, "none"))
def cloud(x, y, s, col="#FFFFFF"):
    return "".join(C(x+dx*s, y+dy*s, r*s, col, 4) for dx, dy, r in ((-40, 4, 24), (-12, -10, 32), (22, -4, 28), (46, 8, 20))) + \
        P(f"M{x-64*s} {y+10*s} L{x+66*s} {y+10*s} L{x+66*s} {y+28*s} L{x-64*s} {y+28*s} Z", col, 0, "none")

def ruins(cx, cy):
    """A: an old rune ring: worn flagstones, broken pillars with moss, a glowing rune circle."""
    rx, ry = 300, 120
    s = E(cx, cy+40, 360, 150, "#8CCB6A", 0, "none")  # meadow
    for x, sc in ((cx-330, 1.0), (cx-250, 0.8), (cx+260, 0.85), (cx+335, 1.05), (cx-30, 0.7), (cx+70, 0.75)):
        s += tree(x, cy-130 + (20 if sc < 0.8 else 0), sc)
    s += pillar(cx-230, cy-70, 120, 34, "#B8B0C8", "#A59DB8", moss="#7DC060")
    s += pillar(cx-90, cy-110, 90, 30, "#B8B0C8", "#A59DB8", broken=True, moss="#7DC060")
    s += pillar(cx+110, cy-110, 140, 30, "#B8B0C8", "#A59DB8", moss="#7DC060")
    s += pillar(cx+235, cy-70, 80, 34, "#B8B0C8", "#A59DB8", broken=True)
    s += flag(cx-160, cy-95, "#4A7BD8") + flag(cx+165, cy-95, "#D84A4A")
    s += disc(cx, cy, rx, ry, 34, "#C9C1D6", "#8E84A3")
    # flagstone joints: rings and spokes
    for k in (0.36, 0.68):
        s += E(cx, cy, rx*k, ry*k, "none", 3, "#9C93AE")
    for i in range(12):
        a = i * math.pi / 6 + 0.13
        x0, y0 = on_ring(cx, cy, rx*0.36, ry*0.36, a); x1, y1 = on_ring(cx, cy, rx*0.97, ry*0.97, a)
        s += P(f"M{x0:.1f} {y0:.1f} L{x1:.1f} {y1:.1f}", "none", 3, "#9C93AE")
    # the rune circle
    s += E(cx, cy, rx*0.36, ry*0.36, "url(#glowTeal)", 0, "none")
    s += E(cx, cy, rx*0.3, ry*0.3, "none", 4, "#5FE6D2", 'stroke-dasharray="16 10"')
    for i in range(6):
        a = i * math.pi / 3
        x, y = on_ring(cx, cy, rx*0.2, ry*0.2, a)
        s += P(f"M{x-7:.0f} {y:.0f} L{x:.0f} {y-6:.0f} L{x+7:.0f} {y:.0f} L{x:.0f} {y+6:.0f} Z", "#7CF7E4", 2, "#3FBFAE")
    # moss patches and fallen stones on the rim
    for a in (2.3, 0.6, 4.0):
        x, y = on_ring(cx, cy, rx*0.86, ry*0.86, a)
        s += E(x, y, 34, 12, "#7DC060", 3)
    for a, r in ((2.75, 16), (0.25, 12), (1.4, 14)):
        x, y = on_ring(cx, cy+34, rx*1.03, ry*1.03, a)
        s += P(poly([(x-r, y), (x-r*0.6, y-r), (x+r*0.7, y-r*0.9), (x+r, y)]), "#A59DB8", 4)
    s += fighters(cx, cy, rx, ry)
    s += brazier(cx-300, cy+40) + brazier(cx+300, cy+40)
    return s

def glade(cx, cy):
    """B: a giant tree stump in a forest glade: rings on its top, roots for a rim, mushrooms, fireflies."""
    rx, ry = 290, 115
    s = E(cx, cy+40, 370, 155, "#6FB85A", 0, "none")
    for x, sc in ((cx-340, 1.15), (cx-260, 1.0), (cx-170, 0.85), (cx+180, 0.9), (cx+270, 1.05), (cx+345, 1.2), (cx-60, 0.8), (cx+60, 0.85)):
        s += tree(x, cy-120 + (0 if sc > 0.95 else 15), sc, "#4E9E52", "#357A44")
    # roots reaching out
    for a in (0.3, 1.1, 1.9, 2.8, 3.6, 5.6):
        x0, y0 = on_ring(cx, cy+40, rx*0.95, ry*0.95, a); x1, y1 = on_ring(cx, cy+52, rx*1.22, ry*1.3, a)
        s += P(f"M{x0-22:.0f} {y0:.0f} C {x0:.0f} {y0+10:.0f}, {x1-10:.0f} {y1-8:.0f}, {x1:.0f} {y1:.0f} "
               f"C {x1+12:.0f} {y1-12:.0f}, {x0+22:.0f} {y0-4:.0f}, {x0+22:.0f} {y0-6:.0f} Z", "#8A5A3B", 4)
    s += disc(cx, cy, rx, ry, 56, "#E8C48E", "#9A6440")
    # bark ridges on the side
    for i in range(14):
        a = math.pi * (i + 0.5) / 14
        x, y = on_ring(cx, cy, rx, ry, a)
        s += P(f"M{x:.0f} {y+4:.0f} L{x:.0f} {y+50:.0f}", "none", 3, "#7A4A2E")
    # growth rings on top
    for k in (0.2, 0.42, 0.62, 0.82):
        s += E(cx+8*k, cy-3*k, rx*k, ry*k, "none", 3, "#C99A62")
    s += P(f"M{cx+40} {cy-10} L{cx+180} {cy+30}", "none", 3, "#B07F4A")  # a crack
    s += fighters(cx, cy, rx, ry)
    for x, y, sc, col in ((cx-250, cy+70, 1.2, "#FF7B7B"), (cx-215, cy+90, 0.8, "#FFB36B"), (cx+240, cy+80, 1.1, "#FF7B7B"),
                          (cx+200, cy-60, 0.9, "#C78BFF"), (cx-150, cy-75, 0.7, "#FF7B7B")):
        s += mushroom(x, y, sc, col)
    # lanterns hung on posts, fireflies
    for x in (cx-150, cx+150):
        s += P(f"M{x} {cy-95} L{x} {cy-205} L{x+30} {cy-205}", "none", 6, "#5A3A28")
        s += C(x+30, cy-175, 30, "url(#glowAmber)", 0, "none") + P(poly([(x+20, cy-190), (x+40, cy-190), (x+42, cy-162), (x+18, cy-162)]), "#FFD27A", 4)
    rnd = random.Random(3)
    for i in range(18):
        x, y = cx + rnd.uniform(-340, 340), cy + rnd.uniform(-190, -40)
        s += C(x, y, 10, "url(#glowYellow)", 0, "none") + C(x, y, 3, "#FFF6A8", 0, "none")
    return s

def sky(cx, cy):
    """C: a floating sky island: grass and stone, crystal shards, waterfalls off its edge, clouds."""
    rx, ry = 295, 115
    s = E(cx, cy-40, 420, 260, "url(#skyFade)", 0, "none")
    s += cloud(cx-280, cy-150, 1.0) + cloud(cx+250, cy-180, 0.8) + cloud(cx+40, cy-215, 0.6)
    # the island's rock underside
    under = (f"M{cx-rx:.0f} {cy+20:.0f} C {cx-rx+30:.0f} {cy+120:.0f}, {cx-120:.0f} {cy+170:.0f}, {cx-40:.0f} {cy+250:.0f} "
             f"L{cx:.0f} {cy+290:.0f} L{cx+40:.0f} {cy+240:.0f} C {cx+120:.0f} {cy+170:.0f}, {cx+rx-30:.0f} {cy+120:.0f}, {cx+rx:.0f} {cy+20:.0f} Z")
    s += P(under, "#9A8A9E") + P(f"M{cx-150} {cy+120} L{cx-60} {cy+150} L{cx-90} {cy+190}", "none", 3, "#7A6A80")
    # waterfalls
    for x, h in ((cx-200, 160), (cx+170, 200)):
        s += P(poly([(x-14, cy+70), (x+14, cy+74), (x+18, cy+70+h), (x-18, cy+70+h)]), "#8FD8FF", 3)
        s += P(f"M{x-4} {cy+80} L{x-6} {cy+60+h}", "none", 3, "#FFFFFF")
        s += cloud(x, cy+70+h, 0.35, "#E8F7FF")
    s += disc(cx, cy, rx, ry, 40, "#97D86E", "#8C7A92")
    # a stone ring inset in the grass
    s += E(cx, cy, rx*0.78, ry*0.78, "#D8D0E2", 4)
    s += E(cx, cy, rx*0.78, ry*0.78, "none", 3, "#B9AFC9", 'stroke-dasharray="40 8"')
    s += E(cx, cy, rx*0.22, ry*0.22, "#C3B9D2", 3)
    for x, y, sc in ((cx-250, cy-20, 1.1), (cx-225, cy-30, 0.7), (cx+255, cy-15, 1.2), (cx+230, cy-30, 0.8), (cx+40, cy-95, 0.8)):
        s += crystal(x, y, sc)
    s += C(cx-250, cy-55, 40, "url(#glowBlue)", 0, "none") + C(cx+255, cy-55, 44, "url(#glowBlue)", 0, "none")
    s += fighters(cx, cy, rx, ry)
    # small floating rocks
    for x, y, r in ((cx-345, cy+60, 20), (cx+340, cy+30, 26), (cx+300, cy+150, 14)):
        s += P(poly([(x-r, y-r*0.3), (x+r, y-r*0.3), (x+r*0.5, y+r), (x-r*0.4, y+r*0.8)]), "#9A8A9E", 4) + E(x, y-r*0.3, r, r*0.35, "#97D86E", 3)
    return s

PANELS = [
    ("A - Rune Ruins", ruins, ["an old ring of worn flagstones among broken, mossy pillars",
                               "its rune circle glows as skills charge; kin to the Rune Golem"],
     ["#C9C1D6", "#8E84A3", "#7DC060", "#7CF7E4", "#FFB347"]),
    ("B - Stump Glade", glade, ["a giant tree stump in a forest clearing, roots for a rim",
                                "growth rings, mushrooms, lanterns and fireflies; warm and cozy"],
     ["#E8C48E", "#9A6440", "#4E9E52", "#FF7B7B", "#FFD27A"]),
    ("C - Sky Island", sky, ["a floating island over the clouds, a stone ring set in its grass",
                             "crystal shards and waterfalls off its edge; bright and airy"],
     ["#97D86E", "#D8D0E2", "#9A8A9E", "#9BE7FF", "#8FD8FF"]),
]
W, H, PW = 2400, 1000, 780
defs = """<defs>
<radialGradient id="glowTeal"><stop offset="0" stop-color="#7CF7E4" stop-opacity="0.8"/><stop offset="0.5" stop-color="#7CF7E4" stop-opacity="0.3"/><stop offset="1" stop-color="#7CF7E4" stop-opacity="0"/></radialGradient>
<radialGradient id="glowAmber"><stop offset="0" stop-color="#FFC857" stop-opacity="0.85"/><stop offset="0.45" stop-color="#FFC857" stop-opacity="0.3"/><stop offset="1" stop-color="#FFC857" stop-opacity="0"/></radialGradient>
<radialGradient id="glowYellow"><stop offset="0" stop-color="#FFF6A8" stop-opacity="0.9"/><stop offset="1" stop-color="#FFF6A8" stop-opacity="0"/></radialGradient>
<radialGradient id="glowBlue"><stop offset="0" stop-color="#9BE7FF" stop-opacity="0.7"/><stop offset="1" stop-color="#9BE7FF" stop-opacity="0"/></radialGradient>
<linearGradient id="skyFade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#BFE6FF"/><stop offset="1" stop-color="#E8F6FF" stop-opacity="0"/></linearGradient>
</defs>"""
body = [f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
        '<text x="40" y="78" font-family="Segoe UI, sans-serif" font-weight="700" font-size="50" fill="#2B2431">BattleSim arena - three directions</text>']
for i, (title, draw, notes, swatches) in enumerate(PANELS):
    x0 = 12 + i * (PW + 22)
    body.append(f'<rect x="{x0}" y="110" width="{PW}" height="850" rx="28" fill="#FFFFFF" stroke="#E8DED4" stroke-width="4"/>')
    body.append(f'<clipPath id="clip{i}"><rect x="{x0+4}" y="114" width="{PW-8}" height="600" rx="24"/></clipPath>')
    body.append(f'<g clip-path="url(#clip{i})"><rect x="{x0}" y="110" width="{PW}" height="610" fill="#F3F8EE"/>{draw(x0 + PW/2, 430)}</g>')
    body.append(f'<text x="{x0+38}" y="790" font-family="Segoe UI, sans-serif" font-weight="700" font-size="44" fill="#2B2431">{title}</text>')
    for k, n in enumerate(notes):
        body.append(f'<text x="{x0+38}" y="{835+k*34}" font-family="Segoe UI, sans-serif" font-size="25" fill="#4A4250">{n}</text>')
    for k, c in enumerate(swatches):
        body.append(f'<rect x="{x0+38+k*56}" y="895" width="46" height="46" rx="9" fill="{c}" stroke="#2B2431" stroke-width="4"/>')
svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{defs}{"".join(body)}</svg>'
path = os.path.join(OUT, "arena_concepts_v1.svg")
open(path, "w", encoding="utf-8").write(svg)
png = os.path.join(OUT, "arena_concepts_v1.png")
edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
subprocess.run([edge, "--headless", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png}", f"--window-size={W},{H}",
                "file:///" + path.replace("\\", "/")], check=False, capture_output=True, timeout=60)
print(png, os.path.exists(png))
