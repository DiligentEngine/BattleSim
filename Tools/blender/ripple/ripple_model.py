"""ripple_model.py: Ripple (BattleSim), from roster_concept_v3: an axolotl water mage. Stands upright:
a pink pear of a body with a pale belly, stubby legs and arms, a wide round head with three feathery
gills a side, big eyes, a wide smile and blush; behind it a tail with a fin; a bead collar round its
neck with a water pearl on the chest (the cast socket). About 0.95 m to the gill tips; it faces -Y.
Run: blender -b -P ripple_model.py  (writes Ripple.blend and preview renders beside this file)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector, Matrix

U = Unit("Ripple", HERE)
SKIN = U.toon("Skin", "#FFB3D1", "#E883AE")
BELLY = U.toon("Belly", "#FFE3EE", "#F5C2D6")
GILL = U.toon("Gill", "#FF7FB0", "#E0558D")
WATER = U.toon("Water", "#7FD8FF", "#45AEE0")
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#FF8FB0")
INK = U.unlit("Ink", "#1F1A24")
BEAD = U.toon("Bead", "#FFF6E0", "#E8D2A8")

def moved(ob, m):
    ob.data.transform(m); return ob

# ---- body ----
body = U.superq("Body", (0, 0.0, 0.25), (0.16, 0.14, 0.2), n=2.1, cuts=6, taper=lambda z: 1.0 - 0.18 * z)
U.finish(body, SKIN, "body")
bl, bn = U.surface(body, 0.0, 0.2)
U.finish(U.superq("BellyPatch", tuple(bl + bn * -0.03), (0.1, 0.05, 0.13), n=2.0, cuts=4), BELLY, "body", outline=False)
for sx, s in ((1, "L"), (-1, "R")):
    U.finish(U.superq("Foot." + s, (sx * 0.1, -0.04, 0.035), (0.06, 0.08, 0.035), n=2.2, cuts=3), SKIN, "foot." + s)
    for k in (-1, 0, 1):
        U.finish(U.sphere("Toe.%s%d" % (s, k), (sx * 0.1 + k * 0.025, -0.115, 0.03), (0.016, 0.016, 0.014), 8, 5), SKIN, "foot." + s, outline=False)
# arms: stubby, down by the sides
for sx, s in ((1, "L"), (-1, "R")):
    U.finish(U.cone("Arm." + s, (sx * 0.14, -0.02, 0.32), (sx * 0.2, -0.06, 0.2), 0.04, 0.032, seg=10), SKIN, "arm." + s)
    U.finish(U.sphere("Hand." + s, (sx * 0.205, -0.065, 0.19), (0.04, 0.035, 0.035), 12, 7), SKIN, "arm." + s)

# ---- tail: tapering behind and to the right, a fin along its top ----
TAIL = [Vector(p) for p in ((0.0, 0.1, 0.14), (0.1, 0.24, 0.09), (0.22, 0.34, 0.07), (0.34, 0.38, 0.09))]
for i, (a, b) in enumerate(zip(TAIL, TAIL[1:])):
    U.finish(U.cone("Tail%d" % i, tuple(a), tuple(b), 0.085 - i * 0.025, 0.06 - i * 0.022, seg=10), SKIN, "tail")
for i, (a, b) in enumerate(zip(TAIL, TAIL[1:])):
    fin = U.superq("Fin%d" % i, tuple((a + b) / 2 + Vector((0, 0, 0.07 - i * 0.012))), ((b - a).length * 0.55, 0.008, 0.045 - i * 0.008), n=2.0, cuts=3)
    d = (b - a); ang = math.atan2(d.y, d.x)
    c = (a + b) / 2
    fin.data.transform(Matrix.Translation(c) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation(-c))
    U.finish(fin, GILL, "tail", width=0.007)

# ---- head ----
HC = Vector((0, -0.02, 0.6))
head = U.superq("Head", tuple(HC), (0.27, 0.2, 0.17), n=2.3, cuts=6, taper=lambda z: 1.0 - 0.08 * z)
U.finish(head, SKIN, "head")
for sx, s in ((1, "L"), (-1, "R")):
    x, z = sx * 0.11, HC.z + 0.02
    loc, nor = U.surface(head, x, z)
    U.finish(U.sphere("Eye" + s, tuple(loc + nor * -0.012), (0.04, 0.03, 0.05), 16, 10), EYE, "head", outline=False)
    U.finish(U.sphere("Glint" + s, tuple(loc + Vector((-0.013, -0.022, 0.019))), (0.013, 0.008, 0.015), 10, 6), GLINT, "head", outline=False)
    U.finish(U.sphere("Glint2" + s, tuple(loc + Vector((0.013, -0.022, -0.019))), (0.006, 0.005, 0.006), 8, 5), GLINT, "head", outline=False)
    b, n = U.surface(head, sx * 0.19, HC.z - 0.05)
    U.finish(U.sphere("Blush" + s, tuple(b + n * 0.002), (0.034, 0.01, 0.018), 12, 6), BLUSH, "head", outline=False)
mouth = [(-0.07, HC.z - 0.05), (-0.035, HC.z - 0.075), (0.0, HC.z - 0.082), (0.035, HC.z - 0.075), (0.07, HC.z - 0.05)]
for i, ((x0, z0), (x1, z1)) in enumerate(zip(mouth, mouth[1:])):
    a, na = U.surface(head, x0, z0); b, nb = U.surface(head, x1, z1)
    U.finish(U.cone("Mouth%d" % i, tuple(a + na * 0.003), tuple(b + nb * 0.003), 0.006, 0.006, seg=8), INK, "head", outline=False)
# gills: three feathery fronds a side, fanning up and out from behind the head's sides
GILLS = []
for sx, s in ((1, "L"), (-1, "R")):
    for k, (z, ang, ln) in enumerate(((0.1, 35, 0.2), (0.03, 5, 0.22), (-0.04, -25, 0.18))):
        base = Vector((sx * 0.24, 0.02, HC.z + z))
        dirv = Vector((sx * math.cos(math.radians(ang)), 0.02, math.sin(math.radians(ang))))
        tip = base + dirv * ln
        name = "gill.%s%d" % (s, k)
        GILLS.append((name, base, tip))
        U.finish(U.cone("GillStem.%s%d" % (s, k), tuple(base), tuple(tip), 0.022, 0.012, seg=8), GILL, name, width=0.008)
        for t in (0.35, 0.6, 0.85):
            p = base + (tip - base) * t
            for side in (1, -1):
                q = p + Vector((-sx * 0.0, 0, 0)) + (Vector((0, 0, 1)) if abs(ang) < 60 else Vector((1, 0, 0))) * side * 0.035 + dirv * 0.03
                U.finish(U.cone("Frond.%s%d_%g_%d" % (s, k, t, side), tuple(p), tuple(q), 0.013, 0.005, seg=6), GILL, name, outline=False)

# ---- the water pearl: a bead collar round the neck, the pearl hanging on the chest ----
for i in range(18):
    t = math.radians(i * 20)
    x, y = 0.135 * math.sin(t), -0.005 - 0.125 * math.cos(t)
    U.finish(U.sphere("Bead%d" % i, (x, y, 0.43), (0.016, 0.016, 0.016), 8, 5), BEAD, "body", outline=False)
pl, pn = U.surface(body, 0.0, 0.37)
ORB = pl + pn * 0.035
U.finish(U.sphere("Orb", tuple(ORB), (0.05, 0.045, 0.055), 18, 10), WATER, "orb", width=0.008)
U.finish(U.sphere("OrbGlint", tuple(ORB + Vector((-0.017, -0.04, 0.02))), (0.012, 0.006, 0.008), 8, 5), GLINT, "orb", outline=False)

# ---- rig ----
bones = [
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0, 0.06), (0, 0, 0.42), "root", True),
    ("head", (0, -0.02, 0.42), (0, -0.02, 0.78), "body", True),
    ("arm.L", (0.14, -0.02, 0.32), (0.205, -0.065, 0.18), "body", True),
    ("arm.R", (-0.14, -0.02, 0.32), (-0.205, -0.065, 0.18), "body", True),
    ("orb", tuple(ORB + Vector((0, 0, 0.05))), tuple(ORB - Vector((0, 0, 0.03))), "body", True),
    ("tail", tuple(TAIL[0]), tuple(TAIL[-1]), "body", True),
]
for name, base, tip in GILLS:
    bones.append((name, tuple(base), tuple(tip), "head", True))
for sx, s in ((1, "L"), (-1, "R")):
    bones.append(("foot." + s, (sx * 0.1, 0.0, 0.1), (sx * 0.1, -0.12, 0.03), "body", True))
bones += [
    ("fx_hit", (0, 0, 0.3), (0, -0.2, 0.3), "body", False),
    ("fx_cast", tuple(ORB + Vector((0, -0.06, 0))), tuple(ORB + Vector((0, -0.16, 0))), "orb", False),
]
U.rig(bones)
U.bind()
print("RIPPLE parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=0.95, dist=3.5)
print("RIPPLE done")
