"""glimmer_model.py: Glimmer (BattleSim), the star fawn from glimmer_options (option A): a chibi
fawn on four short legs, navy with star speckles, a big head with a pale muzzle, a crescent moon on
its brow, golden antlers tipped with stars, a red scarf, gold hooves and a pale tail tuft. About
1.0 m to its antler tips; it faces -Y. The back legs hang from the root (they stay planted when it
rears), the front legs from the body, which pivots at the hips.
Run: blender -b -P glimmer_model.py  (writes Glimmer.blend and preview renders beside this file)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector

U = Unit("Glimmer", HERE)
COAT = U.toon("Coat", "#3D438C", "#292D66")
PALE = U.toon("Pale", "#CDD3FF", "#9EA6E8")
GOLD = U.toon("Gold", "#FFD45A", "#E0A030")
SCARF = U.toon("Scarf", "#EA6048", "#B83C2C")
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
NOSE = U.toon("Nose", "#26284F", "#1C1D3C")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#F59AB0")
MOUTH = U.unlit("Mouth", "#1F1A24")
SPECK = U.unlit("Speck", "#F2F4FF")
STAR = U.unlit("Star", "#FFE68A")
MOON = U.unlit("Moon", "#FFE9A8")

def star_outline(r, inner=0.45, n=5, rot=90.0):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180.0 / n); rr = r if i % 2 == 0 else r * inner
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    return pts

# ---- body: a short barrel along Y ----
BODY_C = Vector((0, 0.03, 0.25))
body = U.superq("Body", tuple(BODY_C), (0.135, 0.18, 0.12), n=2.2, cuts=6)
U.finish(body, COAT, "body")
U.finish(U.superq("Chest", (0, -0.1, 0.24), (0.1, 0.06, 0.09), n=2.1, cuts=4), PALE, "body", outline=False)
# legs: front on the body, back on the root; gold hooves
LEGS = {"FL": (0.08, -0.09), "FR": (-0.08, -0.09), "BL": (0.08, 0.14), "BR": (-0.08, 0.14)}
for k, (x, y) in LEGS.items():
    U.finish(U.cone("Leg." + k, (x, y, 0.21), (x, y - 0.01, 0.06), 0.046, 0.037, seg=10), COAT, "leg." + k)
    U.finish(U.cone("Hoof." + k, (x, y - 0.01, 0.07), (x, y - 0.01, 0.0), 0.034, 0.04, seg=10, round_tip=False), GOLD, "leg." + k)
# tail tuft
U.finish(U.sphere("Tail", (0, 0.22, 0.33), (0.045, 0.05, 0.055), 12, 8), PALE, "tail")
U.finish(U.cone("TailTip", (0, 0.23, 0.35), (0, 0.28, 0.41), 0.035, 0.0, seg=10), PALE, "tail")
# scarf: a band round the neck and an end hanging down the chest
U.finish(U.superq("Scarf", (0, -0.13, 0.37), (0.105, 0.1, 0.04), n=2.4, cuts=4), SCARF, "body")
U.finish(U.superq("ScarfEnd", (0.05, -0.215, 0.29), (0.032, 0.012, 0.07), n=3.0, cuts=3), SCARF, "body")

# ---- head ----
HC = Vector((0, -0.19, 0.57))
U.finish(U.cone("Neck", (0, -0.12, 0.3), (0, -0.17, 0.47), 0.075, 0.065, seg=12), COAT, "head")
head = U.superq("Head", tuple(HC), (0.215, 0.17, 0.18), n=2.3, cuts=6, taper=lambda z: 1.0 - 0.06 * z)
U.finish(head, COAT, "head")
m, mn = U.surface(head, 0.0, HC.z - 0.07)
U.finish(U.superq("Muzzle", tuple(m + mn * 0.015), (0.085, 0.05, 0.058), n=2.2, cuts=4), PALE, "head")
U.finish(U.sphere("Nose", tuple(m + mn * 0.05 + Vector((0, 0, 0.022))), (0.024, 0.015, 0.016), 10, 6), NOSE, "head", outline=False)
U.finish(U.cone("Mouth0", tuple(m + mn * 0.062 + Vector((-0.02, 0, -0.012))), tuple(m + mn * 0.068 + Vector((0, 0, -0.022))), 0.005, 0.005, seg=6), MOUTH, "head", outline=False)
U.finish(U.cone("Mouth1", tuple(m + mn * 0.068 + Vector((0, 0, -0.022))), tuple(m + mn * 0.062 + Vector((0.02, 0, -0.012))), 0.005, 0.005, seg=6), MOUTH, "head", outline=False)
for sx, s in ((1, "L"), (-1, "R")):
    loc, nor = U.surface(head, sx * 0.085, HC.z + 0.03)
    U.finish(U.sphere("Eye" + s, tuple(loc + nor * -0.012), (0.04, 0.03, 0.048), 16, 10), EYE, "head", outline=False)
    U.finish(U.sphere("Glint" + s, tuple(loc + Vector((-0.013, -0.022, 0.018))), (0.013, 0.008, 0.015), 10, 6), GLINT, "head", outline=False)
    U.finish(U.sphere("Glint2" + s, tuple(loc + Vector((0.013, -0.022, -0.018))), (0.006, 0.005, 0.006), 8, 5), GLINT, "head", outline=False)
    b, n = U.surface(head, sx * 0.14, HC.z - 0.04)
    U.finish(U.sphere("Blush" + s, tuple(b + n * 0.003), (0.03, 0.01, 0.017), 12, 6), BLUSH, "head", outline=False)
    # ears: long and flat, out to the sides
    U.finish(U.superq("Ear" + s, (sx * 0.27, -0.17, HC.z + 0.08), (0.09, 0.02, 0.035), n=2.0, cuts=4), COAT, "ear." + s)
    U.finish(U.superq("EarIn" + s, (sx * 0.275, -0.19, HC.z + 0.08), (0.065, 0.006, 0.022), n=2.0, cuts=3), PALE, "ear." + s, outline=False)
    # antlers: a main tine and two branches, a star on each tip
    base = Vector((sx * 0.075, -0.16, HC.z + 0.15))
    tip = Vector((sx * 0.13, -0.15, HC.z + 0.4))
    br1a, br1b = base.lerp(tip, 0.45), Vector((sx * 0.22, -0.15, HC.z + 0.32))
    br2a, br2b = base.lerp(tip, 0.7), Vector((sx * 0.035, -0.15, HC.z + 0.39))
    for i, (a, b2, r) in enumerate(((base, tip, 0.022), (br1a, br1b, 0.016), (br2a, br2b, 0.014))):
        U.finish(U.cone("Antler%s%d" % (s, i), tuple(a), tuple(b2), r, r * 0.6, seg=8), GOLD, "head")
        st = U.flat_shape("AntlerStar%s%d" % (s, i), star_outline(0.04 if i == 0 else 0.03), 0.014, at=tuple(b2 + Vector((0, 0, 0.012))))
        U.finish(st, STAR, "head", smooth=False)
# the crescent moon on its brow
crescent = []
for i in range(13):
    a = math.radians(200 + i * 140 / 12); crescent.append((math.cos(a) * 0.04, math.sin(a) * 0.04 + 0.0))
for i in range(12, -1, -1):
    a = math.radians(205 + i * 130 / 12); crescent.append((math.cos(a) * 0.03 + 0.012, math.sin(a) * 0.03 + 0.012))
mloc, mnor = U.surface(head, 0.0, HC.z + 0.1)
U.finish(U.flat_shape("Moon", [(-x, z) for x, z in crescent], 0.008, at=tuple(mloc + mnor * 0.004)), MOON, "head", outline=False, smooth=False)

# ---- star speckles on its coat ----
def speck(name, ob, x, z, r, bone, front=True):
    loc, nor = U.surface(ob, x, z, front=front)
    U.finish(U.sphere(name, tuple(loc + nor * 0.002), (r, r * 0.4, r), 8, 5), SPECK, bone, outline=False)
for i, (x, z, r) in enumerate(((-0.12, HC.z + 0.07, 0.009), (0.13, HC.z + 0.09, 0.007), (0.15, HC.z - 0.08, 0.006), (-0.15, HC.z - 0.06, 0.007))):
    speck("SpeckHead%d" % i, head, x, z, r, "head")
for i, (x, z, r) in enumerate(((-0.06, HC.z + 0.06, 0.009), (0.08, HC.z + 0.02, 0.008), (0.0, HC.z - 0.06, 0.007))):
    speck("SpeckNape%d" % i, head, x, z, r, "head", front=False)
for i, (x, z, r) in enumerate(((-0.07, 0.37, 0.01), (0.08, 0.33, 0.008), (0.02, 0.25, 0.007), (-0.1, 0.27, 0.007))):
    speck("SpeckBack%d" % i, body, x, z - 0.06, r, "body", front=False)

# the cast socket, between the antlers (where blessings and starfall rise)
CAST = Vector((0.0, -0.16, HC.z + 0.45))

# ---- rig ----
bones = [
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0.14, 0.24), (0, -0.12, 0.24), "root", True),
    ("head", (0, -0.14, 0.34), (0, -0.19, 0.76), "body", True),
    ("tail", (0, 0.2, 0.32), (0, 0.28, 0.41), "body", True),
    ("ear.L", (0.16, -0.17, HC.z + 0.08), (0.36, -0.17, HC.z + 0.08), "head", True),
    ("ear.R", (-0.16, -0.17, HC.z + 0.08), (-0.36, -0.17, HC.z + 0.08), "head", True),
]
for k, (x, y) in LEGS.items():
    bones.append(("leg." + k, (x, y, 0.21), (x, y - 0.01, 0.0), "body" if k[0] == "F" else "root", True))
bones += [
    ("fx_hit", (0, -0.05, 0.36), (0, -0.25, 0.36), "body", False),
    ("fx_cast", tuple(CAST), tuple(CAST + Vector((0, 0, 0.1))), "head", False),
]
U.rig(bones)
U.bind()
print("GLIMMER parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=1.0, dist=3.4)
print("GLIMMER done")
