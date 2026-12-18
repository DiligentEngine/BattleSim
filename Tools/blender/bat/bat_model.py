"""bat_model.py: the Bat (BattleSim), from roster_concept_v2: a round fluffy purple body hovering off the
ground, a tuft on top, tall ears with pink insides, big glossy eyes, blush, a little smile with one
fang, a pale belly, scalloped wings (each on an arm and a tip bone, to flap and fold), two tiny feet.
About 1 m to the ear tips; it faces -Y, like the roster.
Run: blender -b -P bat_model.py  (writes Bat.blend and preview renders beside this file)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
from toon_lib import Unit
from mathutils import Vector

U = Unit("Bat", HERE)
FUR = U.toon("Fur", "#9A86D6", "#6E5BB0")
FUR_DARK = U.toon("FurDark", "#6E5BB0", "#4E3E8E")
WING = U.toon("Wing", "#C6B6F0", "#9C88D8")
BELLY = U.toon("Belly", "#E8DEFF", "#C9BBF0")
EAR_IN = U.toon("EarIn", "#FFB3C1", "#E8899C")
FANG = U.toon("Fang", "#FFFFFF", "#DCD6E6")
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#FF9BB0")
INK = U.unlit("Ink", "#1F1A24")

BZ = 0.62                    # the body's centre: it hovers
R = (0.26, 0.23, 0.25)       # the body's radii

# ---- body ----
body = U.superq("Body", (0, 0, BZ), R, n=2.0, cuts=7, taper=lambda z: 1.0 - 0.06 * z, jitter=0.004, seed=5)
U.finish(body, FUR, "body")
U.finish(U.cone("Tuft", (0.0, -0.02, BZ + 0.22), (0.03, -0.07, BZ + 0.33), 0.05, 0.0, seg=10), FUR, "body")
U.finish(U.cone("Tuft2", (-0.03, 0.0, BZ + 0.22), (-0.07, -0.02, BZ + 0.3), 0.04, 0.0, seg=10), FUR, "body")
U.finish(U.sphere("Belly", (0, -0.185, BZ - 0.12), (0.11, 0.06, 0.07), 16, 10), BELLY, "body", outline=False)

# ears: a tall cone each, a flattened pink one in front
for side, sx in (("L", 1), ("R", -1)):
    base = (sx * 0.12, -0.01, BZ + 0.16); tip = (sx * 0.2, 0.0, BZ + 0.42)
    U.finish(U.cone("Ear." + side, base, tip, 0.08, 0.008, seg=12), FUR, "ear." + side)
    # in front of the ear's face: its radius shrinks toward the tip, so the pink follows it
    inner = U.cone("EarIn." + side, (base[0] + sx * 0.004, -0.08, base[2] + 0.04), (tip[0] - sx * 0.01, -0.03, tip[2] - 0.04), 0.042, 0.004, seg=10)
    for v in inner.data.vertices:
        t = min(1.0, max(0.0, (v.co.z - (base[2] + 0.04)) / (tip[2] - 0.04 - base[2] - 0.04)))
        cy = -0.08 + 0.05 * t
        v.co.y = cy + (v.co.y - cy) * 0.4
    U.finish(inner, EAR_IN, "ear." + side, outline=False)

# face: glossy eyes, blush, a smile and one fang
for sx in (1, -1):
    x, z = sx * 0.095, BZ + 0.035
    U.finish(U.sphere("Eye" + ("L" if sx > 0 else "R"), (x, -0.198, z), (0.056, 0.03, 0.066), 16, 10), EYE, "body", outline=False)
    U.finish(U.sphere("Glint" + ("L" if sx > 0 else "R"), (x - 0.02, -0.226, z + 0.026), (0.019, 0.008, 0.02), 10, 6), GLINT, "body", outline=False)
    U.finish(U.sphere("Glint2" + ("L" if sx > 0 else "R"), (x + 0.019, -0.226, z - 0.023), (0.009, 0.005, 0.009), 8, 5), GLINT, "body", outline=False)
    loc, nor = U.surface(body, sx * 0.168, BZ - 0.035)
    U.finish(U.sphere("Blush" + ("L" if sx > 0 else "R"), tuple(loc + nor * 0.002), (0.038, 0.01, 0.021), 12, 6), BLUSH, "body", outline=False)
# a little smile: a bent line of three short segments laid on the face, a fang under its left end
mouth = [(-0.032, BZ - 0.05), (-0.012, BZ - 0.062), (0.012, BZ - 0.062), (0.032, BZ - 0.05)]
for i, ((x0, z0), (x1, z1)) in enumerate(zip(mouth, mouth[1:])):
    a, na = U.surface(body, x0, z0); b, nb = U.surface(body, x1, z1)
    U.finish(U.cone("Mouth%d" % i, tuple(a + na * 0.004), tuple(b + nb * 0.004), 0.0065, 0.0065, seg=8), INK, "body", outline=False)
fa, fn = U.surface(body, -0.014, BZ - 0.064)
U.finish(U.cone("Fang", tuple(fa + fn * 0.006), tuple(fa + fn * 0.01 + Vector((0, 0, -0.03))), 0.011, 0.001, seg=8), FANG, "body", width=0.006)

# feet: two tiny dangling legs
for side, sx in (("L", 1), ("R", -1)):
    U.finish(U.cone("Foot." + side, (sx * 0.05, -0.02, BZ - 0.22), (sx * 0.056, -0.03, BZ - 0.29), 0.018, 0.012, seg=8), FUR_DARK, "foot." + side, width=0.008)

# wings: a scalloped plate each, an arm bone to the elbow and a tip bone beyond
WING_PTS = [(0.0, 0.05), (0.14, 0.13), (0.32, 0.21), (0.5, 0.27), (0.62, 0.28), (0.6, 0.16), (0.58, -0.02), (0.5, 0.03),
            (0.42, -0.08), (0.33, -0.01), (0.24, -0.1), (0.14, -0.04), (0.0, -0.07)]
ELBOW = 0.3
weights = {}
for side, sx in (("L", 1), ("R", -1)):
    pts = [(sx * u, v) for u, v in WING_PTS]
    if sx < 0:
        pts.reverse()
    w = U.flat_shape("Wing." + side, pts, 0.018, at=(sx * 0.2, 0.03, BZ + 0.02), subdiv=3)
    U.finish(w, WING, None, width=0.011, smooth=False)
    # the finger bones: thin dark ribs from the shoulder to the points
    ribs = []
    for (u0, v0), (u1, v1) in (((0.0, 0.0), (0.6, 0.27)), ((0.0, 0.0), (0.58, -0.02)), ((0.02, -0.01), (0.42, -0.08)), ((0.02, -0.02), (0.24, -0.1))):
        a = (sx * (0.2 + u0), 0.012, BZ + 0.02 + v0); b = (sx * (0.2 + u1), 0.012, BZ + 0.02 + v1)
        rib = U.cone("Rib.%s%d" % (side, len(ribs)), a, b, 0.008, 0.004, seg=6)
        U.finish(rib, FUR_DARK, None, outline=False)
        ribs.append(rib)
    def wfn(co, sx=sx, side=side):
        u = abs(co.x) - 0.2
        t = min(1.0, max(0.0, (u - (ELBOW - 0.08)) / 0.16))
        return {"wing." + side: 1.0 - t, "wingtip." + side: t} if 0.0 < t < 1.0 else ({"wingtip." + side: 1.0} if t >= 1.0 else {"wing." + side: 1.0})
    for ob in [w] + ribs:
        weights[ob.name] = wfn

# ---- rig ----
bones = [
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0, BZ - 0.2), (0, 0, BZ + 0.2), "root", True),
    ("ear.L", (0.12, 0, BZ + 0.16), (0.2, 0, BZ + 0.42), "body", True),
    ("ear.R", (-0.12, 0, BZ + 0.16), (-0.2, 0, BZ + 0.42), "body", True),
    ("foot.L", (0.05, 0, BZ - 0.2), (0.056, 0, BZ - 0.29), "body", True),
    ("foot.R", (-0.05, 0, BZ - 0.2), (-0.056, 0, BZ - 0.29), "body", True),
]
for side, sx in (("L", 1), ("R", -1)):
    bones.append(("wing." + side, (sx * 0.2, 0.02, BZ + 0.02), (sx * (0.2 + ELBOW), 0.02, BZ + 0.15), "body", True))
    bones.append(("wingtip." + side, (sx * (0.2 + ELBOW), 0.02, BZ + 0.15), (sx * 0.82, 0.02, BZ + 0.3), "wing." + side, True))
bones += [
    ("fx_hit", (0, -0.2, BZ), (0, -0.35, BZ), "body", False),
    ("fx_cast", (0, -0.24, BZ - 0.06), (0, -0.4, BZ - 0.06), "body", False),
]
U.rig(bones)
U.bind(weights)
print("BAT parts", len(U.parts), "tris (with outline)", U.tris())
U.preview(height=1.0, dist=4.2)
print("BAT done")
