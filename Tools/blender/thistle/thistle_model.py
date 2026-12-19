"""thistle_model.py: Thistle (BattleSim), the hedgehog tank of roster v3: a round brown ball of
quills with a cream face and belly, a little snout and black nose, stubby feet and arms, and a
purple thistle flower growing from the quills on top. About 0.8 m to the flower; it faces -Y.
The quills are one mesh (on their own bone, so Quill Burst can bristle them); the body bone rolls
the whole ball.
Run: blender -b -P thistle_model.py  (writes Thistle.blend and preview renders beside this file)."""
import math, os, sys, bmesh
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector, Matrix

U = Unit("Thistle", HERE)
QUILL = U.toon("Quill", "#8A6A52", "#6B4F3B")
TIP = U.toon("Tip", "#D9C3A5", "#B89E7E")
FACE = U.toon("Face", "#F6DDB8", "#E3BF8E")
FLOWER = U.toon("Flower", "#B88AE0", "#8E62BF")
LEAF = U.toon("Leaf", "#7CCB6B", "#4F9E47")
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
NOSE = U.toon("Nose", "#2A2028", "#1F1A24")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#F59AA8")
MOUTH = U.unlit("Mouth", "#1F1A24")

def cones(name, specs, seg=6):
    """Many cones in one mesh: specs (base, tip, r0)."""
    bm = bmesh.new()
    for base, tip, r0 in specs:
        before = set(bm.verts)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0, radius2=0.0005, depth=1.0)
        new = [v for v in bm.verts if v not in before]
        a, b = Vector(base), Vector(tip); d = b - a
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        m = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, d.length, 1))
        bmesh.ops.transform(bm, matrix=m, verts=new)
    return U.obj_from_bm(name, bm)

C = Vector((0, 0.03, 0.33)); R = 0.26
body = U.superq("Body", tuple(C), (R, R * 0.98, R * 0.95), n=2.0, cuts=7)
U.finish(body, QUILL, "body")
# the cream face and belly, a rounded mask on the front
U.finish(U.superq("Face", (0, -0.1, 0.3), (0.2, 0.17, 0.21), n=2.0, cuts=6), FACE, "body")
SN = Vector((0, -0.27, 0.29))
U.finish(U.sphere("Snout", tuple(SN), (0.07, 0.07, 0.06), 14, 9), FACE, "body")
U.finish(U.sphere("Nose", tuple(SN + Vector((0, -0.06, 0.012))), (0.028, 0.022, 0.022), 12, 8), NOSE, "body", outline=False)
U.finish(U.cone("Mouth0", tuple(SN + Vector((-0.03, -0.04, -0.04))), tuple(SN + Vector((0, -0.05, -0.05))), 0.005, 0.005, seg=6), MOUTH, "body", outline=False)
U.finish(U.cone("Mouth1", tuple(SN + Vector((0, -0.05, -0.05))), tuple(SN + Vector((0.03, -0.04, -0.04))), 0.005, 0.005, seg=6), MOUTH, "body", outline=False)
face = bpy_face = None
import bpy
face = bpy.data.objects["Thistle_Face"]
for sx, s in ((1, "L"), (-1, "R")):
    loc, nor = U.surface(face, sx * 0.075, 0.37)
    U.finish(U.sphere("Eye" + s, tuple(loc + nor * -0.01), (0.036, 0.026, 0.044), 16, 10), EYE, "body", outline=False)
    U.finish(U.sphere("Glint" + s, tuple(loc + Vector((-0.012, -0.02, 0.016))), (0.012, 0.007, 0.014), 10, 6), GLINT, "body", outline=False)
    U.finish(U.sphere("Glint2" + s, tuple(loc + Vector((0.011, -0.02, -0.017))), (0.005, 0.004, 0.005), 8, 5), GLINT, "body", outline=False)
    b, n = U.surface(face, sx * 0.13, 0.3)
    U.finish(U.sphere("Blush" + s, tuple(b + n * 0.003), (0.03, 0.01, 0.017), 12, 6), BLUSH, "body", outline=False)
    # little ears peeking out of the quills
    U.finish(U.sphere("Ear" + s, (sx * 0.17, -0.1, 0.5), (0.04, 0.025, 0.045), 12, 8), FACE, "body")
    # stubby arms and feet
    U.finish(U.sphere("Arm" + s, (sx * 0.15, -0.2, 0.2), (0.045, 0.05, 0.035), 12, 8), FACE, "arm." + s)
    U.finish(U.sphere("Foot" + s, (sx * 0.12, -0.13, 0.055), (0.055, 0.075, 0.045), 12, 8), FACE, "foot." + s)

# the quills: cones over the back and top, leaning back, a pale tip on each
specs, tips = [], []
N = 220
for i in range(N):
    z = 1.0 - 2.0 * (i + 0.5) / N
    r = math.sqrt(1 - z * z); a = i * math.pi * (3 - math.sqrt(5))
    d = Vector((r * math.cos(a), r * math.sin(a), z))
    if d.y < -0.25 + 0.5 * max(0.0, -d.z) or d.z < -0.45:      # not on the face, nor underneath
        continue
    if d.y < 0.1 and d.z < 0.2 and abs(d.x) < 0.75:             # keep the face's sides clear
        continue
    base = C + Vector((d.x * R * 0.92, d.y * R * 0.92, d.z * R * 0.88))
    out = (d + Vector((0, 0.55, 0.15))).normalized()
    L = 0.12 + 0.03 * math.sin(i * 1.7)
    specs.append((base, base + out * L, 0.032))
    tips.append((base + out * L * 0.62, base + out * (L + 0.004), 0.016))
U.finish(cones("Quills", specs), QUILL, "quills", smooth=False)
U.finish(cones("QuillTips", tips), TIP, "quills", outline=False, smooth=False)
print("THISTLE quills", len(specs))

# the thistle flower, growing from the top, a little to its right as the concept
FB = C + Vector((-0.07, 0.02, R * 0.95))
FT = FB + Vector((-0.03, 0.0, 0.12))
U.finish(U.cone("Stem", tuple(FB), tuple(FT), 0.016, 0.014, seg=8), LEAF, "flower")
U.finish(U.superq("Cup", tuple(FT + Vector((0, 0, 0.02))), (0.05, 0.05, 0.04), n=2.0, cuts=4), LEAF, "flower")
petals = []
for i in range(14):
    a = i * 2 * math.pi / 14; k = 0.6 if i % 2 else 1.0
    base = FT + Vector((math.cos(a) * 0.025, math.sin(a) * 0.025, 0.04))
    petals.append((base, base + Vector((math.cos(a) * 0.05 * k, math.sin(a) * 0.05 * k, 0.09)), 0.018))
petals.append((FT + Vector((0, 0, 0.04)), FT + Vector((0, 0, 0.14)), 0.025))
U.finish(cones("Petals", petals, seg=6), FLOWER, "flower")
for sx in (1, -1):
    U.finish(U.superq("Leaf%d" % sx, tuple(FB + Vector((sx * 0.05, 0, 0.05))), (0.045, 0.012, 0.018), n=2.0, cuts=3), LEAF, "flower")

U.rig([
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", tuple(C - Vector((0, 0, R))), tuple(C + Vector((0, 0, R))), "root", True),
    ("quills", tuple(C), tuple(C + Vector((0, 0.15, 0.15))), "body", True),
    ("flower", tuple(FB), tuple(FT + Vector((0, 0, 0.15))), "body", True),
    ("arm.L", (0.13, -0.15, 0.22), (0.17, -0.25, 0.18), "body", True),
    ("arm.R", (-0.13, -0.15, 0.22), (-0.17, -0.25, 0.18), "body", True),
    ("foot.L", (0.12, -0.08, 0.08), (0.12, -0.18, 0.02), "root", True),
    ("foot.R", (-0.12, -0.08, 0.08), (-0.12, -0.18, 0.02), "root", True),
    ("fx_hit", (0, -0.1, 0.33), (0, -0.3, 0.33), "body", False),
    ("fx_cast", tuple(C + Vector((0, 0, R + 0.1))), tuple(C + Vector((0, 0, R + 0.2))), "body", False),
])
U.bind()
print("THISTLE parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=0.8, dist=3.0)
print("THISTLE done")
