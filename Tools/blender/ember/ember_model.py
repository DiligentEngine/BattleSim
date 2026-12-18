"""ember_model.py: Ember (BattleSim), from roster_concept_v3: a fire salamander. Stands upright: a
charcoal pear of a body with an orange belly, stubby legs and arms, a wide round head, big eyes, a
smile and blush, glowing ember spots over its head, body and tail, and a long tail curling up at
the tip (the cast socket at its mouth, where it spits fire). About 0.85 m; it faces -Y.
Run: blender -b -P ember_model.py  (writes Ember.blend and preview renders beside this file)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector, Matrix

U = Unit("Ember", HERE)
SKIN = U.toon("Skin", "#4B3F52", "#342A3A")
BELLY = U.toon("Belly", "#FF9F5A", "#E07A3A")
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
SPOT = U.unlit("Spot", "#FF8A2A")
SPOT_HI = U.unlit("SpotHi", "#FFD36E")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#FF7A45")
INK = U.unlit("Ink", "#1F1A24")
MOUTH = U.unlit("Mouth", "#FFD36E")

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

# ---- tail: long, behind and to the right, curling up at the tip, spotted ----
TAIL = [Vector(p) for p in ((0.0, 0.1, 0.14), (0.1, 0.24, 0.08), (0.24, 0.34, 0.07), (0.36, 0.36, 0.14), (0.4, 0.33, 0.25))]
for i, (a, b) in enumerate(zip(TAIL, TAIL[1:])):
    U.finish(U.cone("Tail%d" % i, tuple(a), tuple(b), 0.085 - i * 0.018, 0.067 - i * 0.017, seg=10), SKIN, "tail" if i < 2 else "tail_tip")
    U.finish(U.sphere("TailJoint%d" % i, tuple(b), (0.067 - i * 0.017,) * 3, 10, 6), SKIN, "tail" if i < 2 else "tail_tip", outline=False)
    m = (a + b) / 2
    U.finish(U.sphere("TailSpot%d" % i, tuple(m + Vector((0, 0, 0.075 - i * 0.017))), (0.016 - i * 0.002, 0.016 - i * 0.002, 0.008), 10, 5), SPOT, "tail" if i < 2 else "tail_tip", outline=False)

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
mouth = [(-0.05, HC.z - 0.05), (-0.025, HC.z - 0.07), (0.0, HC.z - 0.075), (0.025, HC.z - 0.07), (0.05, HC.z - 0.05)]
for i, ((x0, z0), (x1, z1)) in enumerate(zip(mouth, mouth[1:])):
    a, na = U.surface(head, x0, z0); b, nb = U.surface(head, x1, z1)
    U.finish(U.cone("Mouth%d" % i, tuple(a + na * 0.003), tuple(b + nb * 0.003), 0.007, 0.007, seg=8), MOUTH, "head", outline=False)
# ---- ember spots: glowing discs pressed onto the head and body ----
def spot(name, ob, x, z, r, bone, front=True):
    loc, nor = U.surface(ob, x, z, front=front)
    U.finish(U.sphere(name, tuple(loc + nor * 0.002), (r, r * 0.35, r * 0.85), 12, 6), SPOT, bone, outline=False)
    U.finish(U.sphere(name + "Hi", tuple(loc + nor * 0.008 + Vector((-r * 0.25, 0, r * 0.25))), (r * 0.45, r * 0.2, r * 0.35), 8, 5), SPOT_HI, bone, outline=False)
for i, (x, z, r) in enumerate(((-0.17, HC.z + 0.09, 0.03), (0.06, HC.z + 0.135, 0.024), (0.2, HC.z + 0.05, 0.02), (-0.235, HC.z - 0.03, 0.017))):
    spot("SpotHead%d" % i, head, x, z, r, "head")
for i, (x, z, r) in enumerate(((-0.12, 0.27, 0.022), (0.125, 0.33, 0.018))):
    spot("SpotBody%d" % i, body, x, z, r, "body")

for i, (x, z, r) in enumerate(((-0.12, HC.z + 0.06, 0.032), (0.1, HC.z + 0.1, 0.026), (0.03, HC.z - 0.04, 0.022), (0.2, HC.z - 0.02, 0.018), (-0.21, HC.z - 0.06, 0.016))):
    spot("SpotNape%d" % i, head, x, z, r, "head", front=False)
for i, (x, z, r) in enumerate(((-0.06, 0.3, 0.026), (0.08, 0.36, 0.02), (0.05, 0.2, 0.018))):
    spot("SpotBack%d" % i, body, x, z, r, "body", front=False)

# the mouth socket, where Fire Spit leaves
ORB = Vector((0.0, -0.2, HC.z - 0.06))

# ---- rig ----
bones = [
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0, 0.06), (0, 0, 0.42), "root", True),
    ("head", (0, -0.02, 0.42), (0, -0.02, 0.78), "body", True),
    ("arm.L", (0.14, -0.02, 0.32), (0.205, -0.065, 0.18), "body", True),
    ("arm.R", (-0.14, -0.02, 0.32), (-0.205, -0.065, 0.18), "body", True),
    ("tail", tuple(TAIL[0]), tuple(TAIL[2]), "body", True),
    ("tail_tip", tuple(TAIL[2]), tuple(TAIL[-1]), "tail", True),
]
for sx, s in ((1, "L"), (-1, "R")):
    bones.append(("foot." + s, (sx * 0.1, 0.0, 0.1), (sx * 0.1, -0.12, 0.03), "body", True))
bones += [
    ("fx_hit", (0, 0, 0.3), (0, -0.2, 0.3), "body", False),
    ("fx_cast", tuple(ORB), tuple(ORB + Vector((0, -0.1, 0))), "head", False),
]
U.rig(bones)
U.bind()
print("EMBER parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=0.85, dist=3.3)
print("EMBER done")
