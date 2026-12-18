"""rune_ruins.py: Arena A, Rune Ruins: an old ring of worn flagstones among broken, mossy pillars,
a rune circle at its heart (emissive teal, which the game can pulse), team banners and braziers,
trees and rocks beyond. Run: blender -b -P rune_ruins.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from arena_lib import *

reset()
H = hexrgb
stone = mat("RuinStone", H("#B3AAC4")); stone_side = mat("RuinStoneSide", H("#8E84A3"))
joint = mat("RuinJoint", H("#6E6582")); pillar_m = mat("RuinPillar", H("#9C93B0")); cap_m = mat("RuinCap", H("#B8B0C8"))
moss = mat("Moss", H("#7DC060")); meadow = mat("Meadow", H("#8CCB6A")); rune = mat("RuneGlow", H("#5FF0DA"), emit=2.0)
rune_dim = mat("RuneInlay", H("#5FB8AE")); leaf = mat("Leaf", H("#5FAE5A")); leaf_dark = mat("LeafDark", H("#3E8A4A"))
trunk = mat("Trunk", H("#8A5A3B")); rock_m = mat("RockGrey", H("#A59DB8")); pole = mat("Pole", H("#4A3A34"))
blue = mat("BannerBlue", H("#4A7BD8")); red = mat("BannerRed", H("#D84A4A")); gold = mat("Gold", H("#E8B84A"), rough=0.45)
iron = mat("Iron", H("#5A4A44")); flame = mat("Flame", H("#FF8A3D"), emit=4.0)
flame_core = mat("FlameCore", H("#FFE08A"), emit=6.0)

arena = group("Arena")
# The meadow, and the floor: a drum 13 by 9 whose top (dark, the joints) sits just under the
# flagstones laid on it, each its own slab in one of three shades of stone.
cyl("Meadow", meadow, arena, 45.0, 0.1, (0, 0, -0.16), verts=48)
cyl("FloorBed", joint, arena, 1.0, 0.25, (0, 0, -0.155), (FLOOR_RX, FLOOR_RY, 1), verts=96)
cyl("FloorSkirt", stone_side, arena, 1.0, 0.18, (0, 0, -0.2), (FLOOR_RX + 0.15, FLOOR_RY + 0.15, 1), verts=96)
shades = [stone, mat("RuinStone2", H("#BDB4CC")), mat("RuinStone3", H("#D2CBDD"))]
rnd = random.Random(7)
def slab(k0, k1, a0, a1, gap=0.05, steps=6):
    """One flagstone: the oval band k0..k1 between angles a0..a1, inset by the gap, 3 cm thick."""
    bm = bmesh.new()
    def pt(k, a, inward):
        x, y = on_oval(FLOOR_RX * k, FLOOR_RY * k, a)
        return x, y
    da = gap / (FLOOR_RX * (k0 + k1) / 2)
    a0g, a1g = a0 + da, a1 - da
    k0g, k1g = k0 + gap / FLOOR_RY, k1 - gap / FLOOR_RY
    ring = [pt(k1g, a0g + (a1g - a0g) * t / steps, 0) for t in range(steps + 1)] + \
           [pt(k0g, a1g - (a1g - a0g) * t / steps, 0) for t in range(steps + 1)]
    top = rnd.uniform(-0.012, 0.012)
    vs = [bm.verts.new((x, y, -0.06)) for x, y in ring]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z = top
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Flagstone"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("Flagstone", me); arena.objects.link(o)
    o.data.materials.append(rnd.choice(shades))
    rnd.uniform(0, 1); rnd.uniform(0, 1)  # (kept: the shades stay as they were)
for (k0, k1, n, off) in ((0.36, 0.68, 12, 0.13), (0.68, 1.0, 20, 0.05)):
    for i in range(n):
        a0 = off + 2 * math.pi * i / n
        # a few of the outer ones split in two along the band
        if n == 20 and rnd.random() < 0.35:
            km = (k0 + k1) / 2
            slab(k0, km, a0, a0 + 2 * math.pi / n); slab(km, k1, a0, a0 + 2 * math.pi / n)
        else:
            slab(k0, k1, a0, a0 + 2 * math.pi / n)
# The heart inside the rune ring: one round stone.
cyl("RuneFloor", shades[2], arena, 1.0, 0.06, (0, 0, -0.03), (FLOOR_RX * 0.34, FLOOR_RY * 0.34, 1), verts=64)
# A few flagstones cracked: short dark lines.
for i in range(10):
    a = rnd.uniform(0, 2 * math.pi); k = rnd.uniform(0.45, 0.9)
    x, y = on_oval(FLOOR_RX * k, FLOOR_RY * k, a)
    box("Crack", stone_side, arena, (rnd.uniform(0.3, 0.7), 0.035, 0.03), (x, y, 0.015), (0, 0, rnd.uniform(0, 3.1)))
# The rune circle: an inlaid ring, a dashed glowing ring inside it, six glowing diamonds.
ring_band("RuneInlay", rune_dim, arena, FLOOR_RX * 0.345, FLOOR_RY * 0.345, 0.16, -0.005, height=0.035)  # top at 3 cm, clear of the flagstones (+-12 mm)
for i in range(16):
    a = (i + 0.5) * 2 * math.pi / 16
    x, y = on_oval(FLOOR_RX * 0.3, FLOOR_RY * 0.3, a)
    box("RuneDash", rune, arena, (0.42, 0.08, 0.03), (x, y, 0.02), (0, 0, a + math.pi / 2))
for i in range(6):
    a = i * math.pi / 3
    x, y = on_oval(FLOOR_RX * 0.18, FLOOR_RY * 0.18, a)
    o = cyl("RuneMark", rune, arena, 0.16, 0.03, (x, y, 0.02), verts=4)
o = cyl("RuneHeart", rune, arena, 0.22, 0.03, (0, 0, 0.02), verts=6)  # the rune pieces 2 cm or more over the flagstones
# The rim: low kerb stones around the oval.
for i in range(40):
    a = 2 * math.pi * i / 40
    x, y = on_oval(FLOOR_RX + 0.22, FLOOR_RY + 0.22, a)
    h = 0.22 + rnd.uniform(-0.04, 0.05)
    box("Kerb", pillar_m, arena, (0.9, 0.38, h), (x, y, h / 2 - 0.02),
        (0, 0, math.atan2(FLOOR_RY * math.cos(a), -FLOOR_RX * math.sin(a)) + rnd.uniform(-0.06, 0.06)))
# Moss on the floor's edge and patches on it.
for a, s in ((2.35, 1.0), (0.6, 0.8), (3.9, 0.9), (5.2, 0.7), (1.6, 0.6)):
    x, y = on_oval(FLOOR_RX * 0.88, FLOOR_RY * 0.88, a)
    for k in range(3):
        ico("MossPatch", moss, arena, 1.0, (x + rnd.uniform(-0.4, 0.4) * s, y + rnd.uniform(-0.2, 0.2) * s, 0.0),
            (0.55 * s, 0.32 * s, 0.07), 1, 0.25, seed=int(a * 100) + k)

# Pillars behind the floor: whole, broken and fallen, with moss bands.
def pillar(x, y, h, w, broken=False, mossy=True, seed=0):
    r = random.Random(seed)
    cyl("PillarBase", cap_m, arena, w * 0.75, 0.25, (x, y, 0.125), verts=8)
    o = cyl("Pillar", pillar_m, arena, w / 2, h, (x, y, h / 2 + 0.25), verts=10)
    if broken:
        for v in o.data.vertices:
            if v.co.z > h * 0.4:
                v.co.z += r.uniform(-0.35, 0.15)
    else:
        cyl("PillarCap", cap_m, arena, w * 0.8, 0.3, (x, y, h + 0.4), verts=8)
        box("PillarTop", cap_m, arena, (w * 1.9, w * 1.9, 0.2), (x, y, h + 0.62))
    if mossy:
        cyl("PillarMoss", moss, arena, w / 2 + 0.05, 0.35, (x, y, h * 0.45), verts=10)
pillar(-5.6, 4.8, 4.2, 0.9, seed=1)
pillar(-2.4, 6.4, 3.0, 0.8, broken=True, seed=2)
pillar(2.6, 6.4, 4.8, 0.8, seed=3)
pillar(5.8, 4.6, 2.6, 0.9, broken=True, mossy=False, seed=4)
pillar(-8.6, 1.8, 3.4, 0.85, seed=5)
pillar(8.8, 1.6, 4.0, 0.85, broken=True, seed=6)
# A fallen drum of a pillar beside the broken one, and loose stones.
cyl("FallenPillar", pillar_m, arena, 0.4, 1.6, (6.9, 5.8, 0.4), verts=10, rot=(0, math.pi / 2, 0.5))
for x, y, s, sd in ((-7.4, 4.0, 0.45, 1), (7.6, 3.2, 0.35, 2), (-4.2, 6.8, 0.3, 3), (4.4, 7.0, 0.4, 4), (8.0, -2.6, 0.5, 5), (-8.2, -2.0, 0.55, 6)):
    rock(arena, rock_m, x, y, s, seed=sd)

# Banners: the player's blue on the left, the enemy's red on the right.
for x, m in ((-4.2, blue), (4.2, red)):
    cyl("BannerPole", pole, arena, 0.07, 4.6, (x, 6.0, 2.3), verts=8)
    sphere("BannerFinial", gold, arena, 0.14, (x, 6.0, 4.66), seg=10, rings=6)
    box("BannerBar", pole, arena, (1.5, 0.08, 0.08), (x, 6.0, 4.4))
    bm = bmesh.new()
    pts = [(-0.7, 4.38), (0.7, 4.38), (0.7, 2.1), (0.0, 2.5), (-0.7, 2.1)]
    vs = [bm.verts.new((x + px, 5.94, pz)) for px, pz in pts]
    bm.faces.new(vs)
    me = bpy.data.meshes.new("Banner"); bm.to_mesh(me); bm.free()
    b = bpy.data.objects.new("Banner", me); arena.objects.link(b); b.data.materials.append(m)
    mod = b.modifiers.new("s", "SOLIDIFY"); mod.thickness = 0.04
    bpy.context.view_layer.objects.active = b; bpy.ops.object.modifier_apply(modifier="s")
    box("BannerTrim", gold, arena, (1.42, 0.06, 0.1), (x, 5.92, 4.3))
# Braziers either side of the floor's back.
for x in (-7.2, 7.2):
    cyl("BrazierPost", iron, arena, 0.09, 1.6, (x, 2.6, 0.8), verts=8)
    cone("BrazierBowl", iron, arena, 0.25, 0.45, 0.35, (x, 2.6, 1.75), verts=10)
    cone("BrazierFlame", flame, arena, 0.36, 0.0, 0.8, (x, 2.6, 2.28), verts=8)
    cone("BrazierFlameCore", flame_core, arena, 0.2, 0.0, 0.55, (x, 2.6, 2.18), verts=8, rot=(0, 0, 0.4))

# Trees beyond, rocks in the meadow.
for i, (x, y, s) in enumerate(((-11, 8, 1.3), (-7.5, 10, 1.1), (-3, 11.5, 1.0), (1.5, 12, 1.2), (6, 10.5, 1.0), (10.5, 8.5, 1.3),
                               (-13.5, 3, 1.2), (13.5, 3.5, 1.1), (-14, -3, 1.0), (14, -2.5, 1.2), (-9.5, 13, 1.4), (9.5, 13, 1.4))):
    tree(arena, x, y, s, leaf, leaf_dark, trunk, seed=i)
for x, y, s, sd in ((-10.5, -5, 0.7, 11), (10.8, -5.5, 0.6, 12), (-12, 6, 0.5, 13), (12, 6.5, 0.7, 14)):
    rock(arena, rock_m, x, y, s, seed=sd)

preview = group("Preview")
fighter_marks(preview)
camera_and_light()
save_and_export("RuneRuins", preview)
