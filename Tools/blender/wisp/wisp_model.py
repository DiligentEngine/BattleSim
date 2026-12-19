"""wisp_model.py: Wisp (BattleSim), the lantern spirit of roster v3: a pale mint ghost that floats
over the ground, a warm glow in its middle and a flame tuft on its head, a lantern held out on a
little arm at its left. About 0.95 m to its flame; it faces -Y. It hovers: the body bone carries it
all (the root stays on the ground), the arm and lantern hang from the body.
Run: blender -b -P wisp_model.py  (writes Wisp.blend and preview renders beside this file)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector

U = Unit("Wisp", HERE)
GHOST = U.toon("Ghost", "#DFF7F2", "#A8E0D6")
GOLD = U.toon("Gold", "#E8B84A", "#B8862A")
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#F7A6B8")
MOUTH = U.unlit("Mouth", "#1F1A24")
GLOW = U.unlit("Glow", "#FFF1C4")
FLAME = U.unlit("Flame", "#FFE6A0")
CORE = U.unlit("Core", "#FFC75A")
GLASS = U.unlit("Glass", "#FFF4C8")

C = Vector((0, 0, 0.52))          # the body's middle (it floats: its skirt ends ~0.2 up)
body = U.superq("Body", tuple(C), (0.24, 0.21, 0.27), n=2.1, cuts=7, taper=lambda z: 1.0 - 0.1 * z)
U.finish(body, GHOST, "body")
# the skirt: three lobes round the bottom, and a wisp of tail curling back
for i, (x, y) in enumerate(((-0.13, -0.05), (0.0, -0.1), (0.13, -0.05))):
    U.finish(U.sphere("Lobe%d" % i, (x, y, C.z - 0.24), (0.085, 0.085, 0.08), 14, 9), GHOST, "body")
U.finish(U.cone("Tail0", (0, 0.06, C.z - 0.2), (0, 0.16, C.z - 0.32), 0.12, 0.07, seg=14), GHOST, "tail")
U.finish(U.cone("Tail1", (0, 0.16, C.z - 0.32), (0, 0.3, C.z - 0.3), 0.07, 0.0, seg=12), GHOST, "tail")
# the warm glow in its middle (seen through it, as the concept)
# an ellipsoid sunk in the body so only its front shows, following the body's curve
U.finish(U.sphere("Glow", (0, -0.07, C.z - 0.1), (0.11, 0.18, 0.12), 20, 12), GLOW, "body", outline=False)
# face
for sx, s in ((1, "L"), (-1, "R")):
    loc, nor = U.surface(body, sx * 0.08, C.z + 0.1)
    U.finish(U.sphere("Eye" + s, tuple(loc + nor * -0.012), (0.042, 0.03, 0.05), 16, 10), EYE, "body", outline=False)
    U.finish(U.sphere("Glint" + s, tuple(loc + Vector((-0.013, -0.022, 0.02))), (0.014, 0.008, 0.016), 10, 6), GLINT, "body", outline=False)
    U.finish(U.sphere("Glint2" + s, tuple(loc + Vector((0.013, -0.022, -0.02))), (0.006, 0.005, 0.006), 8, 5), GLINT, "body", outline=False)
    b, n = U.surface(body, sx * 0.15, C.z + 0.03)
    U.finish(U.sphere("Blush" + s, tuple(b + n * 0.003), (0.032, 0.01, 0.018), 12, 6), BLUSH, "body", outline=False)
m, mn = U.surface(body, 0.0, C.z + 0.025)
U.finish(U.cone("Mouth0", tuple(m + mn * 0.004 + Vector((-0.022, 0, 0.006))), tuple(m + mn * 0.006 + Vector((0, 0, -0.006))), 0.005, 0.005, seg=6), MOUTH, "body", outline=False)
U.finish(U.cone("Mouth1", tuple(m + mn * 0.006 + Vector((0, 0, -0.006))), tuple(m + mn * 0.004 + Vector((0.022, 0, 0.006))), 0.005, 0.005, seg=6), MOUTH, "body", outline=False)
# the flame tuft on its head
TOP = Vector((0, 0.0, C.z + 0.27))
U.finish(U.sphere("Flame", tuple(TOP + Vector((0, 0.0, 0.02))), (0.07, 0.07, 0.07), 16, 10), FLAME, "flame")
U.finish(U.cone("FlameTip", tuple(TOP + Vector((0, 0.0, 0.05))), tuple(TOP + Vector((0, 0.05, 0.17))), 0.066, 0.0, seg=14), FLAME, "flame")
U.finish(U.sphere("FlameCore", tuple(TOP + Vector((0, -0.04, 0.03))), (0.035, 0.035, 0.045), 12, 8), CORE, "flame", outline=False)
# its little arm at its left, out to the lantern's handle
SH = Vector((0.2, -0.02, C.z - 0.02)); HAND = Vector((0.33, -0.06, C.z + 0.0))
U.finish(U.cone("Arm", tuple(SH), tuple(HAND), 0.05, 0.035, seg=12), GHOST, "arm")
U.finish(U.sphere("Hand", tuple(HAND), (0.042, 0.042, 0.042), 12, 8), GHOST, "arm")
# the lantern, hanging from the hand
L = HAND + Vector((0.0, 0.0, -0.2))     # the lantern's middle
U.finish(U.cone("Handle0", tuple(HAND + Vector((-0.05, 0, -0.08))), tuple(HAND + Vector((0, 0, 0.0))), 0.01, 0.01, seg=6), GOLD, "lantern")
U.finish(U.cone("Handle1", tuple(HAND + Vector((0, 0, 0.0))), tuple(HAND + Vector((0.05, 0, -0.08))), 0.01, 0.01, seg=6), GOLD, "lantern")
U.finish(U.superq("Cap", tuple(L + Vector((0, 0, 0.1))), (0.075, 0.075, 0.025), n=2.4, cuts=3), GOLD, "lantern")
U.finish(U.superq("Glass", tuple(L), (0.06, 0.06, 0.085), n=2.6, cuts=4), GLASS, "lantern")
U.finish(U.sphere("LanternFlame", tuple(L + Vector((0, -0.04, -0.005))), (0.03, 0.03, 0.045), 12, 8), CORE, "lantern", outline=False)
U.finish(U.superq("Base", tuple(L + Vector((0, 0, -0.1))), (0.07, 0.07, 0.022), n=2.4, cuts=3), GOLD, "lantern")
for sx in (1, -1):
    for sy in (1, -1):
        U.finish(U.cone("Bar%d%d" % (sx, sy), tuple(L + Vector((sx * 0.055, sy * 0.055, -0.09))), tuple(L + Vector((sx * 0.055, sy * 0.055, 0.09))), 0.009, 0.009, seg=6), GOLD, "lantern", outline=False)

CAST = L + Vector((0, 0, 0.0))

U.rig([
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0, C.z - 0.25), (0, 0, C.z + 0.2), "root", True),
    ("flame", tuple(TOP), tuple(TOP + Vector((0, 0.04, 0.17))), "body", True),
    ("tail", (0, 0.06, C.z - 0.2), (0, 0.3, C.z - 0.3), "body", True),
    ("arm", tuple(SH), tuple(HAND), "body", True),
    ("lantern", tuple(HAND), tuple(L + Vector((0, 0, -0.1))), "arm", True),
    ("fx_hit", (0, -0.05, C.z), (0, -0.25, C.z), "body", False),
    ("fx_cast", tuple(CAST), tuple(CAST + Vector((0, 0, 0.1))), "lantern", False),
])
U.bind()
print("WISP parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=0.95, dist=3.2)
print("WISP done")
