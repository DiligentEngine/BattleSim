"""bramble_model.py: Bramble (BattleSim), from roster_concept_v2: a mossy turtle, the roster's tank. A
domed green shell of raised scutes (their outlines draw the seams), moss tufts, a red mushroom with
cream spots on top; a tan rim and belly, four stubby legs, a round tan head out in front with big
eyes, blush, little brows and a smile. About 0.9 m to the mushroom's top; it faces -Y.
Run: blender -b -P bramble_model.py  (writes Bramble.blend and preview renders beside this file)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector, Matrix

U = Unit("Bramble", HERE)
SHELL = U.toon("Shell", "#8FBF6A", "#5E9446")
MOSS = U.toon("Moss", "#4F9E3A", "#336E26")
SKIN = U.toon("Skin", "#F4D79A", "#D9AE66")
RIM = U.toon("Rim", "#E2C27F", "#B8924F")
CAP = U.toon("Cap", "#E8614E", "#B8402F")
SPOT = U.toon("Spot", "#FFF1D6", "#EAD9B8")
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#FF9BB0")
INK = U.unlit("Ink", "#1F1A24")

def place(ob, loc, nor, spin=0.0):
    """Moves a part built round the origin (Z up) to `loc`, its Z along `nor`."""
    q = Vector((0, 0, 1)).rotation_difference(nor.normalized())
    ob.data.transform(Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z"))
    return ob

def top(ob, x, y):
    hit, loc, nor, _ = ob.ray_cast(Vector((x, y, 5.0)), Vector((0, 0, -1)))
    assert hit, (ob.name, x, y)
    return loc, (nor if nor.z > 0 else -nor)

# ---- shell ----
SZ = 0.36   # the shell's base
shell = U.superq("Shell", (0, 0.03, SZ), (0.4, 0.44, 0.34), n=2.15, cuts=6, taper=lambda z: 1.0 - 0.04 * z)
for v in shell.data.vertices:       # flat underneath: the rim and belly close it
    if v.co.z < SZ - 0.02:
        v.co.z = SZ - 0.02 + (v.co.z - SZ + 0.02) * 0.25
U.finish(shell, SHELL, "body")
# scutes: one on top, a ring of six round it, a lower ring of ten
scutes = [(0.0, 0.03, 0.135, 0.0)]
scutes += [(0.26 * math.cos(a), 0.03 + 0.28 * math.sin(a), 0.108, a) for a in [math.radians(30 + 60 * k) for k in range(6)]]
scutes += [(0.36 * math.cos(a), 0.03 + 0.4 * math.sin(a), 0.078, a) for a in [math.radians(18 + 36 * k) for k in range(10)]]
for i, (x, y, r, a) in enumerate(scutes):
    loc, nor = top(shell, x, y)
    s = U.superq("Scute%d" % i, (0, 0, 0), (r, r * 0.92, 0.025), n=2.6, cuts=2)
    U.finish(place(s, loc - nor * 0.008, nor, a), SHELL, "body", width=0.009)
# moss tufts, lumpy
for i, (x, y, r) in enumerate(((-0.27, -0.1, 0.13), (0.22, 0.22, 0.11), (-0.1, 0.32, 0.09))):
    loc, nor = top(shell, x, y)
    m = U.superq("Moss%d" % i, (0, 0, 0), (r, r * 0.8, r * 0.5), n=2.0, cuts=3, jitter=0.15, seed=i + 3)
    U.finish(place(m, loc + nor * 0.03, nor), MOSS, "body", width=0.008)
# rim and belly
U.finish(U.superq("Rim", (0, 0.03, SZ - 0.03), (0.44, 0.48, 0.06), n=3.0, cuts=6), RIM, "body")
U.finish(U.superq("Belly", (0, 0.03, SZ - 0.12), (0.34, 0.38, 0.11), n=2.4, cuts=5), SKIN, "body")
U.finish(U.cone("Tail", (0, 0.44, SZ - 0.08), (0, 0.56, SZ - 0.13), 0.05, 0.01, seg=10), SKIN, "body", width=0.008)

# ---- mushroom ----
cap_top = SZ + 0.34
stalk_base, _ = top(shell, 0.0, 0.03)
U.finish(U.cone("Stalk", tuple(stalk_base - Vector((0, 0, 0.03))), (0, 0.03, cap_top + 0.08), 0.05, 0.042, seg=12), SPOT, "cap", width=0.009)
cap = U.superq("Cap", (0, 0.03, cap_top + 0.1), (0.17, 0.17, 0.1), n=2.0, cuts=6, taper=lambda z: 1.0 + 0.08 * (1 - abs(z)))
for v in cap.data.vertices:
    if v.co.z < cap_top + 0.07:
        v.co.z = cap_top + 0.07 - (cap_top + 0.07 - v.co.z) * 0.2
U.finish(cap, CAP, "cap")
for i, (x, y, r) in enumerate(((-0.07, -0.06, 0.03), (0.06, -0.08, 0.025), (0.09, 0.07, 0.032), (-0.08, 0.1, 0.024), (0.0, 0.03, 0.03), (-0.13, 0.03, 0.02), (0.13, -0.01, 0.022))):
    loc, nor = top(cap, x, y + 0.03)
    sp = U.sphere("Spot%d" % i, (0, 0, 0), (r, r, r * 0.35), 10, 6)
    U.finish(place(sp, loc, nor), SPOT, "cap", outline=False)

# ---- legs ----
LEGS = {"FL": (0.27, -0.24), "FR": (-0.27, -0.24), "BL": (0.27, 0.3), "BR": (-0.27, 0.3)}
for n, (x, y) in LEGS.items():
    U.finish(U.superq("Leg." + n, (x, y, 0.11), (0.085, 0.09, 0.12), n=2.4, cuts=4, taper=lambda z: 1.0 + 0.1 * z), SKIN, "leg." + n)
    for k in (-1, 0, 1):
        U.finish(U.cone("Toe.%s%d" % (n, k + 1), (x + k * 0.03, y - 0.07, 0.025), (x + k * 0.032, y - 0.095, 0.022), 0.012, 0.01, seg=6), INK, "leg." + n, outline=False)

# ---- head ----
HC = Vector((0, -0.56, SZ + 0.08))
U.finish(U.cone("Neck", (0, -0.3, SZ - 0.02), tuple(HC + Vector((0, 0.08, -0.06))), 0.095, 0.09, seg=14), SKIN, "head")
head = U.superq("Head", tuple(HC), (0.19, 0.17, 0.165), n=2.1, cuts=6, taper=lambda z: 1.0 + 0.06 * z)
U.finish(head, SKIN, "head")
for sx, side in ((1, "L"), (-1, "R")):
    x, z = sx * 0.075, HC.z + 0.03
    loc, nor = U.surface(head, x, z)
    U.finish(U.sphere("Eye" + side, tuple(loc + nor * -0.012), (0.042, 0.03, 0.054), 16, 10), EYE, "head", outline=False)
    U.finish(U.sphere("Glint" + side, tuple(loc + Vector((-0.014, -0.022, 0.02))), (0.014, 0.008, 0.016), 10, 6), GLINT, "head", outline=False)
    U.finish(U.sphere("Glint2" + side, tuple(loc + Vector((0.014, -0.022, -0.02))), (0.007, 0.005, 0.007), 8, 5), GLINT, "head", outline=False)
    bl, bn = U.surface(head, sx * 0.13, HC.z - 0.035)
    U.finish(U.sphere("Blush" + side, tuple(bl + bn * 0.002), (0.03, 0.01, 0.017), 12, 6), BLUSH, "head", outline=False)
    a, na = U.surface(head, sx * 0.045, HC.z + 0.1); b, nb = U.surface(head, sx * 0.1, HC.z + 0.105)
    U.finish(U.cone("Brow" + side, tuple(a + na * 0.004), tuple(b + nb * 0.004), 0.007, 0.006, seg=6), INK, "head", outline=False)
mouth = [(-0.03, HC.z - 0.045), (-0.012, HC.z - 0.06), (0.012, HC.z - 0.06), (0.03, HC.z - 0.045)]
for i, ((x0, z0), (x1, z1)) in enumerate(zip(mouth, mouth[1:])):
    a, na = U.surface(head, x0, z0); b, nb = U.surface(head, x1, z1)
    U.finish(U.cone("Mouth%d" % i, tuple(a + na * 0.004), tuple(b + nb * 0.004), 0.0065, 0.0065, seg=8), INK, "head", outline=False)

# ---- rig ----
bones = [
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0.03, 0.12), (0, 0.03, 0.5), "root", True),
    ("head", (0, -0.3, SZ - 0.02), tuple(HC), "body", True),
    ("cap", (0, 0.03, cap_top - 0.02), (0, 0.03, cap_top + 0.2), "body", True),
]
for n, (x, y) in LEGS.items():
    bones.append(("leg." + n, (x, y, 0.24), (x, y, 0.0), "body", True))
bones += [
    ("fx_hit", (0, 0.03, SZ), (0, -0.2, SZ), "body", False),
    ("fx_cast", tuple(HC + Vector((0, -0.17, 0))), tuple(HC + Vector((0, -0.3, 0))), "head", False),
]
U.rig(bones)
U.bind()
print("BRAMBLE parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=0.9, dist=3.6)
print("BRAMBLE done")
