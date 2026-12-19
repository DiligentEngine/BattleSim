"""puffcap_model.py: Puffcap (BattleSim), the sleepy mushroom sprite of roster v3: a cream bell of
a body under a big blue cap with white spots, sleepy closed eyes and blush, stubby arms and feet,
and three spore puffs drifting beside it. About 0.75 m to the cap's top; it faces -Y.
Run: blender -b -P puffcap_model.py  (writes Puffcap.blend and preview renders beside this file)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector

U = Unit("Puffcap", HERE)
CAP = U.toon("Cap", "#6FA8DC", "#4A7FB8")
SPOT = U.toon("Spot", "#F4F8FF", "#D4DEEE")
BODY = U.toon("Body", "#FFF1DC", "#EBCFA8")
GILL = U.toon("Gill", "#EBCFA8", "#C9A67A")
PUFF = U.toon("Puff", "#E7F0FF", "#BFD0EA")
INK = U.unlit("Ink", "#1F1A24")
BLUSH = U.unlit("Blush", "#F59AB0")

B = Vector((0, 0, 0.21))
body = U.superq("Body", tuple(B), (0.16, 0.15, 0.18), n=2.1, cuts=6, taper=lambda z: 1.0 - 0.12 * z)
U.finish(body, BODY, "body")
# the cap: a broad dome, its rim a little lower at the front, gills underneath
CC = Vector((0, 0.01, 0.47))
cap = U.superq("Cap", tuple(CC), (0.31, 0.29, 0.18), n=2.3, cuts=7, taper=lambda z: 1.0 - 0.28 * max(z, 0.0) + 0.04 * min(z, 0.0))
U.finish(cap, CAP, "cap")
U.finish(U.superq("Gills", tuple(CC + Vector((0, 0, -0.1))), (0.27, 0.25, 0.035), n=2.2, cuts=5), GILL, "cap")
# white spots over the cap (front, top and back)
for i, (x, z, r, front) in enumerate(((-0.17, 0.5, 0.045, True), (0.05, 0.58, 0.04, True), (0.19, 0.49, 0.05, True),
                                      (-0.08, 0.6, 0.035, True), (0.0, 0.6, 0.05, False), (-0.18, 0.5, 0.04, False),
                                      (0.17, 0.53, 0.04, False), (0.26, 0.42, 0.03, True), (-0.26, 0.42, 0.03, True))):
    loc, nor = U.surface(cap, x, z, front=front)
    U.finish(U.sphere("Spot%d" % i, tuple(loc + nor * 0.004), (r, r * 0.35, r * 0.8), 12, 7), SPOT, "cap", outline=False)
# the sleepy face: closed eyes (two arcs), blush and a small smile
def arc(name, cx, cz, w, sag, bone):
    loc, nor = U.surface(body, cx, cz)
    pts = [loc + Vector((u * w, 0, -sag * (1 - u * u))) for u in (-1.0, -0.5, 0.0, 0.5, 1.0)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        U.finish(U.cone("%s%d" % (name, k), tuple(a + nor * 0.004), tuple(b + nor * 0.004), 0.007, 0.007, seg=6), INK, bone, outline=False)
for sx, s in ((1, "L"), (-1, "R")):
    arc("Eye" + s, sx * 0.065, B.z + 0.06, 0.035, 0.018, "body")
    b, n = U.surface(body, sx * 0.105, B.z + 0.01)
    U.finish(U.sphere("Blush" + s, tuple(b + n * 0.003), (0.028, 0.01, 0.016), 12, 6), BLUSH, "body", outline=False)
    U.finish(U.sphere("Arm" + s, (sx * 0.16, -0.03, B.z - 0.02), (0.045, 0.04, 0.06), 12, 8), BODY, "arm." + s)
    U.finish(U.sphere("Foot" + s, (sx * 0.08, -0.06, 0.035), (0.055, 0.07, 0.04), 12, 8), BODY, "foot." + s)
arc("Mouth", 0.0, B.z - 0.03, 0.016, -0.008, "body")
# spore puffs drifting at its left
for i, (x, y, z, r) in enumerate(((0.36, 0.0, 0.33, 0.045), (0.42, 0.02, 0.45, 0.032), (0.45, 0.03, 0.55, 0.022))):
    U.finish(U.sphere("Puff%d" % i, (x, y, z), (r, r, r), 12, 8), PUFF, "puffs")

U.rig([
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0, 0.05), (0, 0, 0.36), "root", True),
    ("cap", (0, 0, 0.36), (0, 0, 0.66), "body", True),
    ("arm.L", (0.13, -0.03, B.z), (0.2, -0.03, B.z - 0.06), "body", True),
    ("arm.R", (-0.13, -0.03, B.z), (-0.2, -0.03, B.z - 0.06), "body", True),
    ("foot.L", (0.08, -0.03, 0.08), (0.08, -0.12, 0.02), "root", True),
    ("foot.R", (-0.08, -0.03, 0.08), (-0.08, -0.12, 0.02), "root", True),
    ("puffs", (0.36, 0.0, 0.3), (0.45, 0.03, 0.58), "root", True),
    ("fx_hit", (0, -0.05, 0.3), (0, -0.25, 0.3), "body", False),
    ("fx_cast", (0, 0.0, 0.7), (0, 0.0, 0.8), "cap", False),
])
U.bind()
print("PUFFCAP parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=0.75, dist=2.8)
print("PUFFCAP done")
