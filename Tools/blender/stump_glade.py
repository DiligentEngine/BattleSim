"""stump_glade.py: Arena B, Stump Glade: the fight on top of a giant tree stump in a forest clearing:
growth rings on its top, bark ridges down its side, roots running out to the ground, mushrooms,
lanterns on posts and fireflies, a ring of forest beyond. Run: blender -b -P stump_glade.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from arena_lib import *

reset()
H = hexrgb
wood = mat("StumpWood", H("#E3BC85")); ring_m = mat("StumpRing", H("#C99A62")); heart = mat("StumpHeart", H("#B8834F"))
bark = mat("Bark", H("#8A5A3B")); bark_dark = mat("BarkDark", H("#6A4029")); ground = mat("GladeGround", H("#6FB85A"))
grass = mat("GladeGrass", H("#5AA54C")); leaf = mat("Leaf", H("#4E9E52")); leaf_dark = mat("LeafDark", H("#357A44"))
trunk = mat("Trunk", H("#7A4E33")); cap_red = mat("CapRed", H("#FF6B6B")); cap_orange = mat("CapOrange", H("#FFA65C"))
cap_violet = mat("CapViolet", H("#B98BFF")); stem = mat("MushroomStem", H("#F4E6D0")); dot = mat("MushroomDot", H("#FFFFFF"))
post = mat("LanternPost", H("#5A3A28")); lantern = mat("LanternGlow", H("#FFD27A"), emit=5.0); firefly = mat("Firefly", H("#FFF6A8"), emit=8.0)
moss = mat("Moss", H("#7DC060")); rock_m = mat("RockGrey", H("#9C94A8")); ivy = mat("Ivy", H("#4C9A48"))

arena = group("Arena")
STUMP_H = 1.1
rnd = random.Random(11)
# The ground of the glade, lower than the stump's top.
cyl("Ground", ground, arena, 45.0, 0.1, (0, 0, -STUMP_H - 0.05), verts=48)
# The stump: an oval drum, its side's vertices pushed in and out in columns (bark ridges), wider at
# the foot where it meets the ground.
# Its top stops 2 cm under the wood (they were both at 0: the whole floor z-fought); the bark rim
# covers the seam.
o = cyl("StumpSide", bark, arena, 1.0, STUMP_H + 0.08, (0, 0, -STUMP_H / 2 - 0.06), (FLOOR_RX + 0.25, FLOOR_RY + 0.25, 1), verts=72)
for v in o.data.vertices:
    a = math.atan2(v.co.y / (FLOOR_RY + 0.25), v.co.x / (FLOOR_RX + 0.25))
    ridge = 0.08 * math.sin(a * 36) + 0.05 * math.sin(a * 13 + 1.0)
    foot = 0.28 if v.co.z < -STUMP_H / 2 else 0.0
    k = 1.0 + (ridge + foot) / FLOOR_RX
    v.co.x *= k; v.co.y *= k
# The top: pale wood, with the growth rings and a darker heart, a crack across it.
cyl("StumpTop", wood, arena, 1.0, 0.06, (0, 0, -0.03), (FLOOR_RX + 0.05, FLOOR_RY + 0.05, 1), verts=72)
ring_band("BarkRim", bark_dark, arena, FLOOR_RX + 0.12, FLOOR_RY + 0.12, 0.28, -0.005, height=0.04)
for k in (0.16, 0.3, 0.45, 0.6, 0.74, 0.87):
    wob = rnd.uniform(-0.02, 0.02)
    ring_band("GrowthRing", ring_m, arena, FLOOR_RX * (k + wob) + 0.08, FLOOR_RY * (k + wob), 0.05, -0.004, height=0.016)  # its top 12 mm over the wood
cyl("Heart", heart, arena, 1.0, 0.03, (0.15, 0.05, 0.0), (FLOOR_RX * 0.1, FLOOR_RY * 0.1, 1), verts=24)
for i, (x0, y0, x1, y1) in enumerate(((0.6, 0.1, 3.2, 1.3), (3.2, 1.3, 4.9, 1.6), (-1.0, -0.8, -3.6, -2.4))):
    L = math.hypot(x1 - x0, y1 - y0)
    box("Crack", bark_dark, arena, (L, 0.06, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, 0.0), (0, 0, math.atan2(y1 - y0, x1 - x0)))
# Moss creeping over the rim.
for a, s in ((2.5, 1.0), (0.7, 0.8), (4.1, 0.9), (1.55, 0.7)):
    x, y = on_oval(FLOOR_RX * 0.98, FLOOR_RY * 0.98, a)
    for k in range(3):
        ico("Moss", moss, arena, 1.0, (x + rnd.uniform(-0.4, 0.4) * s, y + rnd.uniform(-0.2, 0.2) * s, 0.0),
            (0.5 * s, 0.3 * s, 0.07), 1, 0.25, seed=int(a * 100) + k)

# Roots: bent tubes from the stump's side out onto the ground.
def root(a, length, thick, seed):
    r = random.Random(seed)
    x0, y0 = on_oval(FLOOR_RX + 0.3, FLOOR_RY + 0.3, a)
    ox, oy = math.cos(a), math.sin(a) * 0.8
    cu = bpy.data.curves.new("Root", "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
    pts = [(x0 - ox * 0.2, y0 - oy * 0.2, -0.45), (x0 + ox * length * 0.4, y0 + oy * length * 0.4 + r.uniform(-0.4, 0.4), -STUMP_H + 0.05),
           (x0 + ox * length, y0 + oy * length + r.uniform(-0.8, 0.8), -STUMP_H - 0.05)]
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    sp.bezier_points[0].radius = 1.0; sp.bezier_points[1].radius = 0.7; sp.bezier_points[2].radius = 0.2
    cu.bevel_depth = thick; cu.bevel_resolution = 2; cu.resolution_u = 6
    ob = bpy.data.objects.new("Root", cu); arena.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    for o2 in bpy.context.view_layer.objects: o2.select_set(o2 == ob)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.active_object; ob.data.materials.clear(); ob.data.materials.append(bark)
for i, a in enumerate((0.25, 0.95, 1.55, 2.25, 2.85, 3.5, 4.0, 5.55, 6.0)):
    root(a, rnd.uniform(2.0, 3.4), rnd.uniform(0.32, 0.45), i)

# Mushrooms: a few on the stump's top by the rim, clusters on the ground.
def mushroom(x, y, z, s, cap, seed):
    r = random.Random(seed)
    cyl("Stem", stem, arena, 0.09 * s, 0.32 * s, (x, y, z + 0.16 * s), verts=8)
    sphere("Cap", cap, arena, 0.3 * s, (x, y, z + 0.3 * s), (1, 1, 0.6), seg=12, rings=6)
    for k in range(3):
        a = r.uniform(0, 2 * math.pi)
        sphere("Dot", dot, arena, 0.05 * s, (x + math.cos(a) * 0.17 * s, y + math.sin(a) * 0.17 * s, z + 0.43 * s), seg=6, rings=4)
# Only at the rim's back middle, between the teams, so none stands behind or beside a fighter (the front stays clear for the skill bar).
for i, (a, s, cap) in enumerate(((1.45, 1.5, cap_red), (1.57, 1.0, cap_orange), (1.37, 0.8, cap_violet))):
    x, y = on_oval(FLOOR_RX * 0.93, FLOOR_RY * 0.93, a)
    mushroom(x, y, 0.0, s, cap, i)
for i, (x, y, s, cap) in enumerate(((-8.2, -3.4, 1.8, cap_red), (-7.5, -4.1, 1.2, cap_orange), (-8.8, -2.6, 1.0, cap_red),
                                     (8.0, -3.0, 1.6, cap_red), (8.6, -2.2, 1.1, cap_violet), (9.4, 6.4, 1.5, cap_orange),
                                     (-9.6, 6.8, 1.4, cap_violet), (-8.9, 7.4, 0.9, cap_red))):
    mushroom(x, y, -STUMP_H, s, cap, 20 + i)

# Fallen leaves on the top, and a sapling sprouting from the back of the rim.
leaf_cols = [mat("FallenLeaf", H("#F2A13A")), mat("FallenLeafRed", H("#E0683A")), mat("FallenLeafYellow", H("#F5CF4E"))]
for i in range(26):
    a, k = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.uniform(0.05, 0.9))
    x, y = on_oval(FLOOR_RX * k, FLOOR_RY * k, a)
    o = sphere("FallenLeaf", rnd.choice(leaf_cols), arena, 0.16, (x, y, 0.01), (1.0, 0.55, 0.08), seg=8, rings=4)
    o.rotation_euler = (0, 0, rnd.uniform(0, 3.14))
sx, sy = on_oval(FLOOR_RX * 0.9, FLOOR_RY * 0.9, 1.75)
cyl("SaplingStem", trunk, arena, 0.05, 1.0, (sx, sy, 0.5), verts=6, rot=(0.12, -0.06, 0))
for k, (dx, dz, r) in enumerate(((0.0, 1.15, 0.42), (-0.28, 0.9, 0.3), (0.3, 0.95, 0.32))):
    ico("SaplingLeaves", leaf if k == 0 else leaf_dark, arena, r, (sx + dx, sy + 0.1, dz), (1, 1, 0.85), 1, 0.15, seed=90 + k)
# Lanterns on crooked posts at the stump's back corners, and fireflies over the glade.
for x, y in ((-5.2, 3.9), (5.2, 3.9)):
    cyl("LanternPost", post, arena, 0.09, 3.0, (x, y, 1.5), verts=8, rot=(0.05, -0.05 if x > 0 else 0.05, 0))
    box("LanternArm", post, arena, (0.9, 0.08, 0.08), (x + (0.4 if x < 0 else -0.4), y, 2.95))
    lx = x + (0.8 if x < 0 else -0.8)
    cyl("LanternWire", post, arena, 0.015, 0.3, (lx, y, 2.8), verts=4)
    box("Lantern", lantern, arena, (0.32, 0.32, 0.42), (lx, y, 2.45))
    cone("LanternRoof", post, arena, 0.28, 0.0, 0.2, (lx, y, 2.75), verts=4, rot=(0, 0, math.pi / 4))
for i in range(28):
    x, y, z = rnd.uniform(-10, 10), rnd.uniform(-1, 11), rnd.uniform(0.6, 4.5)
    if abs(x) < 6.5 and y < 4.5:
        z = rnd.uniform(2.2, 4.0)
    sphere("Firefly", firefly, arena, 0.08, (x, y, z), seg=6, rings=4)

# The forest: a dense ring beyond the glade, rocks and grass tufts on its ground.
for i in range(26):
    a = math.pi * (0.02 + 0.96 * i / 25)
    rr = rnd.uniform(11.5, 15.5)
    x, y = math.cos(a) * rr * 1.1, math.sin(a) * rr * 0.75 + 2.0
    tree(arena, x, y, rnd.uniform(1.1, 1.6), leaf, leaf_dark, trunk, z=-STUMP_H, seed=i)
for i, (x, y) in enumerate(((-15, -2), (15, -1.5), (-16, -6), (16, -6.5), (-12.5, -9), (12.5, -9))):
    tree(arena, x, y, rnd.uniform(1.2, 1.5), leaf, leaf_dark, trunk, z=-STUMP_H, seed=40 + i)
for x, y, s, sd in ((-9.6, 1.0, 0.6, 1), (9.8, 1.8, 0.7, 2), (-4.0, 8.0, 0.5, 3), (4.5, 8.4, 0.6, 4)):
    rock(arena, rock_m, x, y, s, z=-STUMP_H, seed=sd)
for i in range(40):
    x, y = rnd.uniform(-12, 12), rnd.uniform(-7, 9)
    if (x / (FLOOR_RX + 1.6)) ** 2 + (y / (FLOOR_RY + 1.6)) ** 2 < 1.0:
        continue
    cone("Grass", grass, arena, 0.22, 0.0, rnd.uniform(0.35, 0.6), (x, y, -STUMP_H + 0.2), verts=3, rot=(0, 0, rnd.uniform(0, 3)))

preview = group("Preview")
fighter_marks(preview)
camera_and_light()
save_and_export("StumpGlade", preview)
