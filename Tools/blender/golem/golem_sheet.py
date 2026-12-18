"""Rune Golem model sheet: turnaround (front, side, back) and the key pose of each move, in the
roster's style. Reuses golems.py's Rune Golem (A, approved), posed by moving its floating fists."""
import math, re
import sheet as S
from sheet import shape, flat, line, INK
src = open("golems.py", encoding="utf-8").read()
src = src[:src.index("# ---------------- B:")]
# Pose the approved drawing: fists, their orbs and which side of the body they sit, face and core.
fn = src[src.index("def rune_golem("):]
fn = fn.replace("def rune_golem(tag, ST, STS, DK, GL, gid, CR=None, CRS=None, moss=True, crystals=\"shoulder\", fist_crust=False):\n    g = []",
 "def rune_golem(tag, ST, STS, DK, GL, gid, CR=None, CRS=None, moss=True, crystals=\"shoulder\", fist_crust=False,\n"
 "               FL=(-255, 40), FR=(255, 40), front=False, face=True, core=1.0, angry=False):\n    g = []")
old_f = fn[fn.index("    for x, y, r in [(-200"):fn.index("    torso = ")]
new_f = '''    fs = []
    for (sx0, sy0), F in (((-200, -100), FL), ((200, -100), FR)):
        if F is None:
            continue
        fx, fy = F
        for t, r in ((0.3, 14), (0.6, 10)):
            x, y = sx0 + (fx - sx0) * t, sy0 + (fy - sy0) * t
            fs.append(halo(x, y, r * 2.6, gid) + '<circle cx="%g" cy="%g" r="%g" fill="%s" stroke="%s" stroke-width="5"/>' % (x, y, r, ST, INK))
    crust = (CR, CRS) if fist_crust else None
    for F, a, b, n, m in ((FL, STS, DK, "fistL", -1), (FR, ST, STS, "fistR", 1)):
        if F is not None:
            fs.append(halo(F[0], F[1], 120, gid) + fist(F[0], F[1], a, b, tag + n, m, crust))
    if not front:
        g.extend(fs)
'''
fn = fn.replace(old_f, new_f)
fn = fn.replace("    # core\n    g.append(halo(0, -30, 95, gid))", "    # core\n    for _ in range(int(core)):\n        g.append(halo(0, -30, 95 * (1 + 0.25 * _), gid))")
fn = fn.replace("    g.append('<circle cx=\"0\" cy=\"-30\" r=\"66\"", "    if core: g.append('<circle cx=\"0\" cy=\"-30\" r=\"66\"")
fn = fn.replace("    g.append(crystal([(0, -88)", "    if core: g.append(crystal([(0, -88)")
fn = fn.replace("    g.append(gleye(-38, -222, GL, gid)); g.append(gleye(38, -222, GL, gid))\n    g.append(line(\"M-18 -192 Q 0 -186 18 -192\", 6))",
 "    if face:\n        g.append(gleye(-38, -222, GL, gid)); g.append(gleye(38, -222, GL, gid))\n"
 "        g.append(line(\"M-18 -186 Q 0 -196 18 -186\" if angry else \"M-18 -192 Q 0 -186 18 -192\", 6))\n"
 "        if angry:\n            g.append(line(\"M-62 -250 L -18 -238 M 62 -250 L 18 -238\", 8))")
fn = fn.replace("    return \"\".join(g)", "    if front:\n        g.extend(fs)\n    return \"\".join(g)", 1)
src = src[:src.index("def rune_golem(")] + fn[:fn.index("    return \"\".join(g)") + len("    return \"\".join(g)")] + "\n"
src = src.replace('    g.append(flat("M-84 -262', '    if face: g.append(flat("M-84 -262')
exec(src)

PAL = ("#BDB6CC", "#8C85A6", "#6E6888", "#7CF7E4", "glowTeal", "#9EEBFF", "#56B9E3")
glow_def("glowTeal", "#7CF7E4"); glow_def("glowTealHot", "#B8FFF4")
def G(tag, **kw):
    return rune_golem(tag, *PAL, moss=True, crystals="shoulder", **kw)

# ---- side view (facing right): deep chest, brow over the eye, crystals on the far shoulder ----
def side():
    ST, STS, DK, GL, gid = "#BDB6CC", "#8C85A6", "#6E6888", "#7CF7E4", "glowTeal"
    g = []
    g.append(spike(-10, -225, -20, 90, 20, "#9EEBFF", "#56B9E3") + spike(-55, -210, -45, 70, 17, "#9EEBFF", "#56B9E3"))
    g.append(flat("M-60 120 C -70 170, -65 205, -30 210 L 40 210 C 70 205, 72 170, 60 120 Z", STS))
    torso = "M-110 -150 C -125 -205, -80 -232, -20 -232 L 30 -232 C 95 -230, 140 -190, 128 -130 C 150 -40, 135 80, 80 130 C 40 160, -40 160, -80 130 C -125 80, -130 -50, -110 -150 Z"
    g.append(shape(torso, ST, '<path d="M-160 -260 C -80 -120, -80 80, -40 170 L -200 180 L -200 -260 Z" fill="%s"/>' % STS, "sdT",
                   extra=line("M-60 -40 L -90 -20 L -85 20 M 40 40 L 70 60", 5)))
    g.append(halo(118, -30, 70, gid) + crystal([(112, -80), (140, -30), (112, 22), (100, -30)], GL, "#DFFFFA"))
    sh = "M-70 -150 C -80 -205, -40 -240, 10 -236 C 60 -232, 80 -195, 70 -158 C 62 -120, 25 -104, -15 -108 C -50 -112, -68 -128, -70 -150 Z"
    g.append('<g transform="translate(-45 25)">')
    g.append(shape(sh, ST, '<path d="M-100 -140 C -50 -100, 30 -95, 90 -140 L 90 -90 L -100 -90 Z" fill="%s"/>' % STS, "sdS"))
    g.append(flat("M-75 -172 C -60 -232, 40 -250, 70 -185 C 50 -175, 35 -190, 15 -178 C -5 -192, -25 -174, -45 -188 C -60 -176, -68 -182, -75 -172 Z", "#86C46B", 6))
    g.append('</g><g transform="translate(30 -10)">')
    head = "M-60 -235 C -70 -300, -30 -335, 15 -335 C 65 -333, 95 -295, 88 -238 C 84 -192, 50 -172, 10 -172 C -30 -174, -55 -195, -60 -235 Z"
    g.append(shape(head, ST, '<path d="M-90 -215 C -40 -168, 70 -168, 110 -215 L 110 -150 L -90 -150 Z" fill="%s"/>' % STS, "sdH"))
    g.append(flat("M0 -262 C 40 -280, 80 -276, 96 -258 L 94 -242 C 70 -254, 35 -256, 2 -248 Z", DK, 7))
    g.append(gleye(66, -222, GL, gid, 13, 15))
    g.append(line("M60 -190 L 80 -192", 6))
    g.append(flat("M-48 -305 C -30 -345, 60 -345, 78 -305 C 60 -296, 45 -310, 30 -298 C 12 -312, -10 -296, -26 -306 C -38 -296, -45 -306, -48 -305 Z", "#86C46B", 6))
    g.append(flat("M30 -334 C 32 -350, 36 -360, 42 -368", "none", 5) + flower(44, -372))
    g.append('</g>')
    for x, y, r in ((80, -70, 14), (150, -10, 10)):
        g.append(halo(x, y, r * 2.6, gid) + '<circle cx="%g" cy="%g" r="%g" fill="%s" stroke="%s" stroke-width="5"/>' % (x, y, r, ST, INK))
    g.append(halo(225, 70, 110, gid) + fist(225, 70, ST, STS, "sdF", 1))
    return "".join(g)

# ---- poses ----
def ground(y=212, w=330):
    return '<ellipse cx="0" cy="%d" rx="%d" ry="26" fill="#E9E3F0"/>' % (y, w)
def slam():
    g = ['<g transform="translate(0 30)">', ground(), '<ellipse cx="0" cy="212" rx="360" ry="40" fill="none" stroke="#7CF7E4" stroke-width="8" opacity="0.8"/>',
         '<ellipse cx="0" cy="212" rx="250" ry="28" fill="none" stroke="#7CF7E4" stroke-width="5" opacity="0.6"/>']
    for x, y, s in ((-330, 150, 18), (-290, 110, 12), (300, 140, 16), (340, 100, 11), (-150, 175, 10), (170, 170, 12)):
        g.append(flat("M%g %g l %g %g l %g %g l %g %g Z" % (x, y, s, -s * 0.6, s * 0.8, s, -s * 1.2, s * 0.7), "#8C85A6", 4))
    g.append('<g transform="translate(0 30) scale(1 0.94)">' + G("ps", FL=(-175, 145), FR=(175, 145), front=True, angry=True, core=2) + '</g>')
    g.append(line("M-175 230 L -230 260 M -175 230 L -150 275 M 175 230 L 235 255 M 175 230 L 150 278", 7, "#6E6888"))
    g.append('</g>')
    return "".join(g)
def throw():
    g = [ground(), G("pt", FL=(-150, -20), FR=None, front=True, angry=True)]
    fx, fy = 470, -120
    for k in range(5):
        x, y = 200 + k * 55, -100 - k * 4
        g.append(halo(x, y, 26 - k * 2, "glowTeal") + '<circle cx="%g" cy="%g" r="%g" fill="#BDB6CC" stroke="%s" stroke-width="4"/>' % (x, y, 9 - k, INK))
    g.append(line("M300 -175 L 380 -175 M 280 -120 L 370 -120 M 300 -65 L 380 -65", 8, "#7CF7E4"))
    g.append(halo(fx, fy, 130, "glowTeal") + '<g transform="rotate(-90 %g %g)">%s</g>' % (fx, fy, fist(fx, fy, "#BDB6CC", "#8C85A6", "thF", 1)))
    return '<g transform="translate(-90 0)">' + "".join(g) + '</g>'
def harden():
    g = [ground()]
    hexes = []
    for k in range(6):
        a = math.pi / 3 * k
        hexes.append("%g %g" % (math.cos(a) * 330, -40 + math.sin(a) * 340))
    g.append('<polygon points="%s" fill="#7CF7E4" fill-opacity="0.13" stroke="#7CF7E4" stroke-width="8" stroke-linejoin="round"/>' % " ".join(hexes))
    g.append('<polygon points="%s" fill="none" stroke="#B8FFF4" stroke-width="3" stroke-dasharray="18 14" transform="scale(0.88) translate(0 -5)"/>' % " ".join(hexes))
    g.append(G("ph", FL=(-70, -10), FR=(70, -40), front=True, core=3))
    for x, y in ((-300, -250), (290, -280), (-330, 120), (320, 90), (0, -410)):
        g.append('<path d="M%g %g l 8 -22 l 8 22 l 22 8 l -22 8 l -8 22 l -8 -22 l -22 -8 Z" fill="#DFFFFA" stroke="#7CF7E4" stroke-width="3"/>' % (x - 8, y - 8))
    return "".join(g)

W, H = 2400, 1900
cells = []
def cell(col, row, art, scale, title, sub, dy=0, h=760):
    x0, y0 = col * 800, 110 + row * (h + 20)
    cells.append('<rect x="%d" y="%d" width="776" height="%d" rx="28" fill="#FFFFFF" stroke="#E6DED2" stroke-width="3"/>' % (x0 + 12, y0, h))
    cells.append('<g transform="translate(%d %d) scale(%g)">%s</g>' % (x0 + 400, y0 + 360 + dy, scale, art))
    cells.append('<text x="%d" y="%d" font-family="Segoe UI, Arial" font-size="40" font-weight="700" fill="%s">%s</text>' % (x0 + 50, y0 + h - 70, INK, title))
    cells.append('<text x="%d" y="%d" font-family="Segoe UI, Arial" font-size="24" fill="#5A5262">%s</text>' % (x0 + 50, y0 + h - 32, sub))
back = '<g transform="scale(-1 1)">' + G("bk", face=False, core=0) + '</g>' + line("M-20 -120 L 10 -60 L -15 0 L 15 60", 7, "#7CF7E4")
cell(0, 0, G("fr"), 0.9, "Front", "core and eyes glow teal; floating fists, two orbs each")
cell(1, 0, side(), 0.9, "Side", "deep chest; brow shades the eyes; crystals on the left shoulder")
cell(2, 0, back, 0.9, "Back", "moss on head and shoulder; a rune crack down the back")
cell(0, 1, slam(), 0.72, "Ground Slam (all enemies)", "fists rise over the head, then hammer the ground: a teal shockwave")
cell(1, 1, throw(), 0.72, "Rock Throw (one enemy)", "the right fist flies at the target and returns along its orb trail")
cell(2, 1, harden(), 0.72, "Harden (self, defence up)", "fists cross over the core; a hex shell of rune light closes round it")
notes = [
 "Model: about 2.4 m tall, twice Pip's height; 6 to 8k triangles; hard-edged stone (flat shaded), the core, eyes, crack and orbs emissive teal.",
 "Rig: no arms. Bones: root, hips, chest, head, two legs, two fists and four orbs, each free in space, so a fist can leave the body for Rock Throw.",
 "Clips: Idle (fists bob out of step), Walk and Walk (root motion), Take Hit, Ground Slam, Rock Throw, Harden, Die (fists and orbs drop, the body cracks and sinks), Celebrate (fists pump).",
 "Effects to match: Slam shockwave decal and rock bits; Throw trail and impact dust; Harden shell. Sounds: stone thuds, a low hum on the core.",
]
for i, t in enumerate(notes):
    cells.append('<text x="50" y="%d" font-family="Segoe UI, Arial" font-size="27" fill="#3A3442">%s</text>' % (1700 + i * 44, t))
svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"><defs>%s%s</defs><rect width="%d" height="%d" fill="#FFFFFF"/>'
       '<text x="40" y="74" font-family="Segoe UI, Arial" font-size="52" font-weight="700" fill="%s">Rune Golem - model sheet</text>'
       '<text x="2360" y="74" text-anchor="end" font-family="Segoe UI, Arial" font-size="28" fill="#8A8294">Ground Slam - Rock Throw - Harden</text>%s</svg>') % (
       W, H, W, H, "".join(DEFS), "".join(S.clips), W, H, INK, "".join(cells))
OUT = r"C:\DEV\Blender\Art\golem_sheet_v1.svg"
open(OUT, "w", encoding="utf-8").write(svg); print("wrote", OUT)
