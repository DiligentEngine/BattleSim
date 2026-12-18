"""fennel_model.py: Fennel (BattleSim), from roster_concept_v2: a fox kit, the roster's healer. Sits up:
an orange pear of a body with a cream belly, cream front paws and hind feet, a big round head with
cheek fluff, a cream face, big eyes, a black nose, a smile and blush, tall ears with pink insides, a
sprout on top; behind it a big green leaf for a tail, on an orange tail base. About 1 m to the ear
tips; it faces -Y.
Run: blender -b -P fennel_model.py  (writes Fennel.blend and preview renders beside this file)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector, Matrix

U = Unit("Fennel", HERE)
FUR = U.toon("Fur", "#FFA25C", "#E07A3A")
CREAM = U.toon("Cream", "#FFF1DC", "#F0CFA4")
LEAF = U.toon("Leaf", "#7CCB6B", "#4F9E47")
VEIN = U.toon("Vein", "#3E7F38", "#2E6229")
EAR_IN = U.toon("EarIn", "#FFB3C1", "#E8899C")
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#FF9BB0")
INK = U.unlit("Ink", "#1F1A24")

def moved(ob, m):
    ob.data.transform(m); return ob

# ---- body ----
body = U.superq("Body", (0, 0.0, 0.25), (0.17, 0.15, 0.21), n=2.1, cuts=6, taper=lambda z: 1.0 - 0.2 * z)
U.finish(body, FUR, "body")
bl, bn = U.surface(body, 0.0, 0.22)
U.finish(U.superq("Belly", tuple(bl + bn * -0.03), (0.105, 0.05, 0.14), n=2.0, cuts=4), CREAM, "body", outline=False)
for sx, s in ((1, "L"), (-1, "R")):
    U.finish(U.sphere("Haunch." + s, (sx * 0.13, 0.03, 0.11), (0.08, 0.11, 0.085), 14, 8), FUR, "body")
    U.finish(U.superq("Foot." + s, (sx * 0.14, -0.08, 0.03), (0.05, 0.075, 0.03), n=2.2, cuts=3), CREAM, "foot." + s)
    U.finish(U.cone("Leg." + s, (sx * 0.07, -0.08, 0.27), (sx * 0.075, -0.115, 0.06), 0.042, 0.036, seg=10), FUR, "paw." + s)
    U.finish(U.superq("Paw." + s, (sx * 0.075, -0.13, 0.035), (0.042, 0.05, 0.033), n=2.2, cuts=3), CREAM, "paw." + s)
    for k in (-1, 1):
        U.finish(U.cone("Toe.%s%d" % (s, k), (sx * 0.075 + k * 0.014, -0.17, 0.045), (sx * 0.075 + k * 0.014, -0.18, 0.03), 0.004, 0.004, seg=5), INK, "paw." + s, outline=False)

# ---- tail: an orange base, then the leaf ----
U.finish(U.cone("TailBase", (0.04, 0.12, 0.1), (0.2, 0.22, 0.17), 0.06, 0.045, seg=10), FUR, "tail")
LEAF_AT = Matrix.Translation((0.24, 0.24, 0.16)) @ Matrix.Rotation(math.radians(38), 4, "Y") @ Matrix.Rotation(math.radians(-10), 4, "X")
leaf = U.superq("Leaf", (0, 0, 0.35), (0.17, 0.022, 0.35), n=2.0, cuts=7,
                taper=lambda z: max(0.04, 1.0 - 0.9 * max(0.0, z) ** 1.6 - 0.35 * max(0.0, -z) ** 2))
U.finish(moved(leaf, LEAF_AT), LEAF, "leaf", width=0.01)
# its stalk, from the tail base's end into the leaf
U.finish(U.cone("Stalk", (0.18, 0.21, 0.165), tuple(LEAF_AT @ Vector((0, 0, 0.1))), 0.026, 0.014, seg=8), VEIN, "leaf", width=0.007)
for y in (-0.024, 0.024):
    U.finish(moved(U.cone("Midrib", (0, y, 0.03), (0, y, 0.66), 0.008, 0.003, seg=6), LEAF_AT), VEIN, "leaf", outline=False)
    for z, w in ((0.16, 0.12), (0.3, 0.12), (0.44, 0.085)):
        for sx in (1, -1):
            U.finish(moved(U.cone("Vein", (0, y, z), (sx * w, y, z + 0.07), 0.005, 0.002, seg=5), LEAF_AT), VEIN, "leaf", outline=False)

# ---- head ----
HC = Vector((0, -0.02, 0.6))
head = U.superq("Head", tuple(HC), (0.25, 0.2, 0.19), n=2.25, cuts=6, taper=lambda z: 1.0 - 0.1 * z)
U.finish(head, FUR, "head")
for sx, s in ((1, "L"), (-1, "R")):
    U.finish(U.cone("Cheek." + s, (sx * 0.19, -0.04, HC.z - 0.04), (sx * 0.32, -0.06, HC.z - 0.1), 0.07, 0.008, seg=8), FUR, "head")
    U.finish(U.cone("Cheek2." + s, (sx * 0.17, -0.04, HC.z - 0.08), (sx * 0.27, -0.07, HC.z - 0.16), 0.055, 0.008, seg=8), FUR, "head")
ml, mn = U.surface(head, 0.0, HC.z - 0.07)
mask = U.superq("Face", tuple(ml + mn * -0.045), (0.17, 0.06, 0.1), n=2.2, cuts=5)
U.finish(mask, CREAM, "head", outline=False)
nl, nn = U.surface(mask, 0.0, HC.z - 0.02)
U.finish(U.sphere("Nose", tuple(nl + nn * 0.004), (0.027, 0.016, 0.018), 12, 6), EYE, "head", outline=False)
for sx, s in ((1, "L"), (-1, "R")):
    x, z = sx * 0.095, HC.z + 0.03
    loc, nor = U.surface(head, x, z)
    U.finish(U.sphere("Eye" + s, tuple(loc + nor * -0.012), (0.045, 0.03, 0.056), 16, 10), EYE, "head", outline=False)
    U.finish(U.sphere("Glint" + s, tuple(loc + Vector((-0.015, -0.022, 0.021))), (0.015, 0.008, 0.017), 10, 6), GLINT, "head", outline=False)
    U.finish(U.sphere("Glint2" + s, tuple(loc + Vector((0.015, -0.022, -0.021))), (0.007, 0.005, 0.007), 8, 5), GLINT, "head", outline=False)
    b, n = U.surface(head, sx * 0.17, HC.z - 0.04)
    U.finish(U.sphere("Blush" + s, tuple(b + n * 0.002), (0.032, 0.01, 0.018), 12, 6), BLUSH, "head", outline=False)
mouth = [(-0.03, HC.z - 0.06), (-0.012, HC.z - 0.074), (0.0, HC.z - 0.066), (0.012, HC.z - 0.074), (0.03, HC.z - 0.06)]
for i, ((x0, z0), (x1, z1)) in enumerate(zip(mouth, mouth[1:])):
    a, na = U.surface(mask, x0, z0); b, nb = U.surface(mask, x1, z1)
    U.finish(U.cone("Mouth%d" % i, tuple(a + na * 0.003), tuple(b + nb * 0.003), 0.006, 0.006, seg=8), INK, "head", outline=False)
# ears: tall, a little apart, flattened front to back, pink inside
for sx, s in ((1, "L"), (-1, "R")):
    base, tip = Vector((sx * 0.13, -0.01, HC.z + 0.13)), Vector((sx * 0.21, 0.0, HC.z + 0.43))
    ear = U.cone("Ear." + s, tuple(base), tuple(tip), 0.095, 0.01, seg=12)
    for v in ear.data.vertices:
        v.co.y = -0.01 + (v.co.y + 0.01) * 0.55
    U.finish(ear, FUR, "ear." + s)
    inner = U.cone("EarIn." + s, tuple(base + Vector((0, -0.04, 0.04))), tuple(tip + Vector((-sx * 0.012, -0.03, -0.06))), 0.06, 0.005, seg=10)
    for v in inner.data.vertices:
        t = min(1.0, max(0.0, (v.co.z - base.z - 0.04) / (tip.z - base.z - 0.1)))
        cy = -0.05 + 0.025 * t
        v.co.y = cy + (v.co.y - cy) * 0.25
    U.finish(inner, EAR_IN, "ear." + s, outline=False)
# the sprout
st, sn = Vector((0.0, -0.02, HC.z + 0.185)), Vector((0, 0, 1))
U.finish(U.cone("Stem", tuple(st), tuple(st + Vector((0.01, 0, 0.09))), 0.01, 0.007, seg=6), VEIN, "sprout", width=0.006)
sl = U.superq("Sprout", (0, 0, 0), (0.05, 0.012, 0.022), n=2.0, cuts=3, taper=lambda z: 1.0)
U.finish(moved(sl, Matrix.Translation(st + Vector((0.055, 0, 0.1))) @ Matrix.Rotation(math.radians(-20), 4, "Y")), LEAF, "sprout", width=0.007)

# ---- rig ----
bones = [
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0, 0.06), (0, 0, 0.42), "root", True),
    ("head", (0, -0.02, 0.42), (0, -0.02, 0.8), "body", True),
    ("ear.L", (0.13, -0.01, HC.z + 0.13), (0.21, 0, HC.z + 0.43), "head", True),
    ("ear.R", (-0.13, -0.01, HC.z + 0.13), (-0.21, 0, HC.z + 0.43), "head", True),
    ("sprout", (0, -0.02, HC.z + 0.18), (0.04, -0.02, HC.z + 0.3), "head", True),
    ("tail", (0.04, 0.12, 0.1), (0.2, 0.22, 0.17), "body", True),
    ("leaf", (0.2, 0.22, 0.17), tuple(LEAF_AT @ Vector((0, 0, 0.7))), "tail", True),
]
for sx, s in ((1, "L"), (-1, "R")):
    bones.append(("paw." + s, (sx * 0.07, -0.08, 0.27), (sx * 0.075, -0.13, 0.03), "body", True))
    bones.append(("foot." + s, (sx * 0.13, 0.03, 0.12), (sx * 0.14, -0.1, 0.03), "body", True))
bones += [
    ("fx_hit", (0, 0, 0.3), (0, -0.2, 0.3), "body", False),
    ("fx_cast", tuple(LEAF_AT @ Vector((0, 0, 0.5))), tuple(LEAF_AT @ Vector((0, 0, 0.66))), "leaf", False),
]
U.rig(bones)
U.bind()
print("FENNEL parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=1.0, dist=3.6)
print("FENNEL done")
