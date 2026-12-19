"""elemental_model.py: the Elemental (BattleSim), from roster_concept_v3: one model in four
variants, fire, water, earth and air. A floating teardrop core with a face, a crown, two floating
hands, a tail wisp beneath and four chunks orbiting its middle. Every element's own parts are in
the model, named Elemental_V<Element>_...: ModelVariant shows only the variant's (the face is
shared). About 1.0 m with its crown; it faces -Y and floats (nothing touches the ground).
Run: blender -b -P elemental_model.py  (writes Elemental.blend and preview renders beside this file;
ELEMENT=Fire|Water|Earth|Air renders that variant alone, the default all four side by side)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from toon_lib import Unit
from mathutils import Vector

U = Unit("Elemental", HERE)
EYE = U.toon("Eye", "#1F1A24", "#1F1A24")
GLINT = U.unlit("Glint", "#FFFFFF")
BLUSH = U.unlit("Blush", "#FF8A8A")
MOUTH = U.unlit("Mouth", "#1F1A24")

# Each element's materials: core (lit, shade), accent and glow (unlit), chunk.
M = {
    "Fire": dict(core=U.toon("FireCore", "#FF6A3A", "#C9402A"), accent=U.unlit("FireFlame", "#FFA032"),
                 glow=U.unlit("FireGlow", "#FFF08A"), chunk=U.unlit("FireChunk", "#FFB040")),
    "Water": dict(core=U.toon("WaterCore", "#5EC8F2", "#3A8FD0"), accent=U.toon("WaterFoam", "#BFF1FF", "#7FCFF0"),
                  glow=U.unlit("WaterGlow", "#E6FBFF"), chunk=U.toon("WaterDrop", "#7FD6FF", "#4AA6E0")),
    "Earth": dict(core=U.toon("EarthCore", "#B08355", "#7E5A3A"), accent=U.toon("EarthMoss", "#7BBF4A", "#4E8A2E"),
                  glow=U.toon("EarthCrystal", "#7FE3C4", "#44A88C"), chunk=U.toon("EarthRock", "#9A8A7A", "#6C5E52")),
    "Air": dict(core=U.toon("AirCore", "#E6F4FF", "#A9C7E8"), accent=U.toon("AirPuff", "#FFFFFF", "#CFE3F5"),
                glow=U.unlit("AirGlow", "#F2FBFF"), chunk=U.toon("AirWisp", "#D6EEFF", "#9EC3E6")),
}

CORE_C, CORE_H = Vector((0, 0, 0.55)), (0.22, 0.2, 0.24)
TOP, BOTTOM = CORE_C.z + CORE_H[2], CORE_C.z - CORE_H[2]
taper = lambda z: 0.8 + 0.2 * z      # wide above, narrower below: a teardrop
ORBIT_R, ORBIT_Z = 0.42, 0.36

def V(el, name): return "V%s_%s" % (el, name)

cores = {}
for el, m in M.items():
    c = U.superq(V(el, "Core"), tuple(CORE_C), CORE_H, n=2.2, cuts=6, taper=taper, jitter=0.03 if el == "Earth" else 0.0, seed=3)
    U.finish(c, m["core"], "body"); cores[el] = c

# ---- the face, shared ----
FACE = cores["Fire"]
for sx, s in ((1, "L"), (-1, "R")):
    loc, nor = U.surface(FACE, sx * 0.085, 0.6)
    U.finish(U.sphere("Eye" + s, tuple(loc + nor * -0.012), (0.038, 0.03, 0.05), 16, 10), EYE, "body", outline=False)
    U.finish(U.sphere("Glint" + s, tuple(loc + Vector((-0.012, -0.022, 0.019))), (0.013, 0.008, 0.015), 10, 6), GLINT, "body", outline=False)
    U.finish(U.sphere("Glint2" + s, tuple(loc + Vector((0.012, -0.022, -0.019))), (0.006, 0.005, 0.006), 8, 5), GLINT, "body", outline=False)
    b, n = U.surface(FACE, sx * 0.15, 0.53)
    U.finish(U.sphere("Blush" + s, tuple(b + n * 0.003), (0.03, 0.01, 0.016), 12, 6), BLUSH, "body", outline=False)
mouth = [(-0.04, 0.535), (-0.02, 0.518), (0.0, 0.513), (0.02, 0.518), (0.04, 0.535)]
for i, ((x0, z0), (x1, z1)) in enumerate(zip(mouth, mouth[1:])):
    a, na = U.surface(FACE, x0, z0); b, nb = U.surface(FACE, x1, z1)
    U.finish(U.cone("Mouth%d" % i, tuple(a + na * 0.004), tuple(b + nb * 0.004), 0.006, 0.006, seg=8), MOUTH, "body", outline=False)

# ---- each element's crown, hands, tail and orbiting chunks ----
def orbit_at(k):
    a = math.radians(45 + 90 * k)
    return Vector((math.cos(a) * ORBIT_R, math.sin(a) * ORBIT_R, ORBIT_Z + (0.05 if k % 2 else -0.03)))

HAND = {"L": Vector((0.31, -0.05, 0.5)), "R": Vector((-0.31, -0.05, 0.5))}

# Fire: a crown of flame, flame hands, a flame tail, embers orbiting.
m = M["Fire"]
U.finish(U.cone(V("Fire", "Flame0"), (0, 0.02, TOP - 0.06), (0, 0.05, TOP + 0.24), 0.11, 0.0, seg=12), m["accent"], "crown")
for sx, s in ((1, "L"), (-1, "R")):
    U.finish(U.cone(V("Fire", "Flame" + s), (sx * 0.09, 0.03, TOP - 0.07), (sx * 0.17, 0.06, TOP + 0.11), 0.065, 0.0, seg=10), m["accent"], "crown")
U.finish(U.cone(V("Fire", "FlameIn"), (0, -0.04, TOP - 0.04), (0, -0.02, TOP + 0.13), 0.06, 0.0, seg=10), m["glow"], "crown", outline=False)
for s, h in HAND.items():
    U.finish(U.sphere(V("Fire", "Hand." + s), tuple(h), (0.065, 0.06, 0.065), 14, 8), m["core"], "hand." + s)
    U.finish(U.cone(V("Fire", "HandFlame." + s), tuple(h + Vector((0, 0.01, 0.03))), tuple(h + Vector((0, 0.03, 0.13))), 0.045, 0.0, seg=8), m["accent"], "hand." + s, outline=False)
U.finish(U.cone(V("Fire", "Tail"), (0, 0.0, BOTTOM + 0.08), (0, 0.05, BOTTOM - 0.2), 0.12, 0.0, seg=12), m["accent"], "tail")
for k in range(4):
    U.finish(U.sphere(V("Fire", "Ember%d" % k), tuple(orbit_at(k)), (0.04, 0.04, 0.04), 6, 4), m["chunk"], "chunk%d" % k, smooth=False)

# Water: a droplet crown with splashes, droplet hands and tail, droplets orbiting.
m = M["Water"]
U.finish(U.sphere(V("Water", "Drop"), (0, 0.02, TOP + 0.04), (0.08, 0.08, 0.08), 16, 10), m["core"], "crown")
U.finish(U.cone(V("Water", "DropTip"), (0, 0.02, TOP + 0.05), (0, 0.06, TOP + 0.23), 0.075, 0.0, seg=16), m["core"], "crown")
for sx, s in ((1, "L"), (-1, "R")):
    U.finish(U.sphere(V("Water", "Splash" + s), (sx * 0.14, 0.03, TOP - 0.01), (0.04, 0.04, 0.04), 12, 7), m["accent"], "crown")
    U.finish(U.sphere(V("Water", "Splash2" + s), (sx * 0.2, 0.04, TOP + 0.06), (0.025, 0.025, 0.025), 10, 6), m["accent"], "crown")
U.finish(U.sphere(V("Water", "Shine"), (-0.025, -0.06, TOP + 0.07), (0.018, 0.01, 0.03), 8, 5), m["glow"], "crown", outline=False)
for s, h in HAND.items():
    U.finish(U.sphere(V("Water", "Hand." + s), tuple(h), (0.065, 0.06, 0.065), 14, 8), m["core"], "hand." + s)
U.finish(U.cone(V("Water", "Tail"), (0, 0.0, BOTTOM + 0.08), (0, 0.05, BOTTOM - 0.18), 0.12, 0.0, seg=14), m["core"], "tail")
for k in range(4):
    p = orbit_at(k)
    U.finish(U.sphere(V("Water", "Droplet%d" % k), tuple(p), (0.038, 0.038, 0.038), 12, 7), m["chunk"], "chunk%d" % k)
    U.finish(U.cone(V("Water", "DropletTip%d" % k), tuple(p + Vector((0, 0, 0.01))), tuple(p + Vector((0, 0, 0.08))), 0.036, 0.0, seg=12), m["chunk"], "chunk%d" % k)

# Earth: a mossy cap with crystals, rock fists, a floating rock beneath, rocks orbiting.
m = M["Earth"]
U.finish(U.sphere(V("Earth", "Moss"), (0, 0.01, TOP - 0.025), (0.17, 0.15, 0.06), 16, 8), m["accent"], "crown")
for i, (a, b, r) in enumerate((((0, 0.02, TOP), (0.02, 0.06, TOP + 0.24), 0.055),
                               ((-0.09, 0.03, TOP - 0.02), (-0.18, 0.06, TOP + 0.13), 0.04),
                               ((0.1, 0.04, TOP - 0.02), (0.17, 0.08, TOP + 0.1), 0.035))):
    U.finish(U.cone(V("Earth", "Crystal%d" % i), a, b, r, 0.0, seg=5, round_tip=False), m["glow"], "crown", smooth=False)
for s, h in HAND.items():
    U.finish(U.superq(V("Earth", "Hand." + s), tuple(h), (0.075, 0.068, 0.075), n=2.0, cuts=2, jitter=0.12, seed=7 if s == "L" else 9), m["chunk"], "hand." + s, smooth=False)
U.finish(U.superq(V("Earth", "Tail"), (0, 0.01, BOTTOM - 0.07), (0.08, 0.075, 0.07), n=2.0, cuts=2, jitter=0.12, seed=11), m["chunk"], "tail", smooth=False)
for k in range(4):
    U.finish(U.superq(V("Earth", "Rock%d" % k), tuple(orbit_at(k)), (0.045, 0.042, 0.04), n=2.0, cuts=1, jitter=0.15, seed=20 + k), m["chunk"], "chunk%d" % k, smooth=False)

# Air: a swirl of puffs for a crown, puff hands, a whirl beneath, wisps orbiting.
m = M["Air"]
for i, (p, r) in enumerate((((0.06, 0.02, TOP + 0.02), 0.075), ((-0.04, 0.03, TOP + 0.1), 0.058), ((0.03, 0.04, TOP + 0.18), 0.042), ((-0.01, 0.05, TOP + 0.24), 0.026))):
    U.finish(U.sphere(V("Air", "Puff%d" % i), p, (r, r, r), 14, 8), m["accent"], "crown")
for s, h in HAND.items():
    U.finish(U.sphere(V("Air", "Hand." + s), tuple(h), (0.06, 0.055, 0.06), 14, 8), m["accent"], "hand." + s)
    U.finish(U.sphere(V("Air", "Hand2." + s), tuple(h + Vector((0.03 if s == "L" else -0.03, 0.02, 0.035))), (0.035, 0.035, 0.035), 10, 6), m["accent"], "hand." + s)
for i in range(3):
    z = BOTTOM + 0.04 - i * 0.08; r = 0.1 - i * 0.03
    U.finish(U.sphere(V("Air", "Whirl%d" % i), (0.015 * i, 0.02 * i, z), (r, r, 0.035), 14, 6), m["chunk"], "tail")
for k in range(4):
    p = orbit_at(k)
    U.finish(U.sphere(V("Air", "Wisp%d" % k), tuple(p), (0.04, 0.04, 0.035), 12, 7), m["chunk"], "chunk%d" % k)
    U.finish(U.sphere(V("Air", "WispB%d" % k), tuple(p + Vector((0.03, 0.0, 0.02))), (0.026, 0.026, 0.024), 10, 6), m["chunk"], "chunk%d" % k)

# the cast socket: in front of the core, between the hands, where bolts leave
CAST = Vector((0.0, -0.34, 0.5))

# ---- rig ----
U.rig([
    ("root", (0, 0, 0), (0, -0.2, 0), None, False),
    ("body", (0, 0, 0.3), (0, 0, 0.8), "root", True),
    ("crown", (0, 0, TOP - 0.05), (0, 0, TOP + 0.2), "body", True),
    ("hand.L", tuple(HAND["L"] + Vector((-0.05, 0.02, 0.04))), tuple(HAND["L"]), "body", True),
    ("hand.R", tuple(HAND["R"] + Vector((0.05, 0.02, 0.04))), tuple(HAND["R"]), "body", True),
    ("orbit", (0, 0, ORBIT_Z), (0, 0, ORBIT_Z + 0.2), "body", True),
    ("tail", (0, 0, BOTTOM + 0.05), (0, 0, BOTTOM - 0.2), "body", True),
] + [
    ("chunk%d" % k, tuple(orbit_at(k)), tuple(orbit_at(k) + Vector((0, 0, 0.1))), "orbit", True) for k in range(4)
] + [
    ("fx_hit", (0, 0, 0.55), (0, -0.2, 0.55), "body", False),
    ("fx_cast", tuple(CAST), tuple(CAST + Vector((0, -0.1, 0))), "body", False),
])
U.bind()
print("ELEMENTAL parts", len(U.parts), "tris (with outline)", U.tris())

# Previews: one element at a time (the others hidden from render), or the default lineup of four.
import bpy
only = os.environ.get("ELEMENT")
def show(el):
    for ob, _ in U.parts:
        n = ob.name[len("Elemental_"):]
        ob.hide_render = n.startswith("V") and not n.startswith("V%s_" % el)
if only:
    show(only)
    U.preview(height=1.0, dist=3.6)
else:
    show("Fire")
    U.preview(height=1.0, dist=3.6)
    for ob, _ in U.parts:
        ob.hide_render = False
    bpy.ops.wm.save_mainfile()
print("ELEMENTAL done")
