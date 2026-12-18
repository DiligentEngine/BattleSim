"""sky_island.py: Arena C, Sky Island: a floating island over the clouds: grass around a stone ring
set in it, a rocky underside tapering to a point, crystal clusters, two waterfalls pouring off its
back edge, small floating rocks and clouds around and below. Run: blender -b -P sky_island.py"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from arena_lib import *

reset()
H = hexrgb
grass = mat("IslandGrass", H("#8FD46A")); grass_dark = mat("IslandGrassDark", H("#6DB850")); soil = mat("IslandSoil", H("#9A7458"))
rockm = mat("IslandRock", H("#9A8AA6")); rock_dark = mat("IslandRockDark", H("#7A6A88")); ring_stone = mat("RingStone", H("#DCD4E6"))
ring_edge = mat("RingEdge", H("#B4A9C6")); ring_heart = mat("RingHeart", H("#C6BBD6")); crystal = mat("Crystal", H("#9BE7FF"), emit=1.2, rough=0.2)
crystal_deep = mat("CrystalDeep", H("#5FC4F0"), emit=0.8, rough=0.2); water = mat("Waterfall", H("#8FD8FF"), emit=0.4, rough=0.1)
foam = mat("Foam", H("#F2FBFF")); cloud_m = mat("Cloud", H("#FFFFFF"), rough=1.0); cloud_shade = mat("CloudShade", H("#E2EEF8"), rough=1.0)
flower_cols = [mat("FlowerPink", H("#FF9AC8")), mat("FlowerYellow", H("#FFE070")), mat("FlowerWhite", H("#FFFFFF"))]
gold = mat("Gold", H("#E8B84A"), rough=0.45)

arena = group("Arena")
rnd = random.Random(21)
IRX, IRY, IY = FLOOR_RX + 0.9, FLOOR_RY + 1.1, 0.6  # the island's half sizes and its centre's y (deeper at the back)
# The island's top: a grass drum (a little soil showing at its lip), its top at 0.
cyl("IslandTop", grass, arena, 1.0, 0.35, (0, IY, -0.175), (IRX, IRY, 1), verts=72)
o = cyl("IslandLip", soil, arena, 1.0, 0.6, (0, IY, -0.62), (IRX + 0.05, IRY + 0.05, 1), verts=72)
for v in o.data.vertices:
    a = math.atan2((v.co.y - IY) / IRY, v.co.x / IRX)
    if v.co.z < -0.6:
        k = 1.0 + 0.05 * math.sin(a * 9) + rnd.uniform(-0.03, 0.03)
        v.co.x *= k; v.co.y = IY + (v.co.y - IY) * k
# The underside: an inverted cone of rock with a jagged surface, and a second, offset lobe.
o = cone("Underside", rockm, arena, 1.0, 0.0, 6.0, (0, IY, -3.9), (IRX * 0.98, IRY * 0.98, 1), verts=24, rot=(math.pi, 0, 0))
bpy.context.view_layer.objects.active = o
for ob in bpy.context.view_layer.objects: ob.select_set(ob == o)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.subdivide(number_cuts=2); bpy.ops.object.mode_set(mode="OBJECT")
for v in o.data.vertices:
    if v.co.z < -1.0:
        v.co.x += rnd.uniform(-0.35, 0.35); v.co.y += rnd.uniform(-0.35, 0.35); v.co.z += rnd.uniform(-0.25, 0.25)
cone("UndersideLobe", rock_dark, arena, 1.0, 0.0, 3.4, (2.4, 1.2, -3.0), (3.2, 2.4, 1), verts=10, rot=(math.pi, 0, 0.3))
cone("UndersideLobe", rock_dark, arena, 1.0, 0.0, 2.6, (-3.0, 0.6, -2.5), (2.4, 1.8, 1), verts=10, rot=(math.pi, 0, -0.2))
# The stone ring set in the grass: a pale floor of curved slabs, an edge band and a round heart.
cyl("RingFloor", ring_edge, arena, 1.0, 0.04, (0, 0, -0.005),  # its top 1.5 cm over the grass
    (FLOOR_RX * 0.94, FLOOR_RY * 0.94, 1), verts=72)
def slab(k0, k1, a0, a1, m, gap=0.06, steps=6):
    bm = bmesh.new()
    da = gap / (FLOOR_RX * (k0 + k1) / 2)
    ring = [on_oval(FLOOR_RX * (k1 - gap / FLOOR_RY), FLOOR_RY * (k1 - gap / FLOOR_RY), a0 + da + (a1 - a0 - 2 * da) * t / steps) for t in range(steps + 1)] + \
           [on_oval(FLOOR_RX * (k0 + gap / FLOOR_RY), FLOOR_RY * (k0 + gap / FLOOR_RY), a1 - da - (a1 - a0 - 2 * da) * t / steps) for t in range(steps + 1)]
    vs = [bm.verts.new((x, y, -0.03)) for x, y in ring]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z = 0.03  # 2 cm over the ring floor under the gaps
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("RingSlab"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("RingSlab", me); arena.objects.link(ob); ob.data.materials.append(m)
for i in range(24):
    a0 = 2 * math.pi * i / 24
    slab(0.3, 0.92, a0, a0 + 2 * math.pi / 24, ring_stone if i % 3 else ring_heart)
cyl("RingHeart", ring_heart, arena, 1.0, 0.08, (0, 0, -0.01), (FLOOR_RX * 0.27, FLOOR_RY * 0.27, 1), verts=48)
ring_band("RingInlay", gold, arena, FLOOR_RX * 0.2, FLOOR_RY * 0.2, 0.08, 0.02, height=0.025)  # sunk in the heart, its top 1.5 cm over it
# Grass tufts and flowers around the ring.
for i in range(60):
    a = rnd.uniform(0, 2 * math.pi); k = rnd.uniform(0.98, 1.12)
    x, y = on_oval(FLOOR_RX * k, FLOOR_RY * k, a)
    if (x / IRX) ** 2 + ((y - IY) / IRY) ** 2 > 0.9:
        continue
    if rnd.random() < 0.6:
        cone("Tuft", grass_dark, arena, 0.16, 0.0, rnd.uniform(0.25, 0.45), (x, y, 0.12), verts=3, rot=(0, 0, rnd.uniform(0, 3)))
    else:
        cyl("FlowerStem", grass_dark, arena, 0.015, 0.2, (x, y, 0.1), verts=4)
        sphere("Flower", rnd.choice(flower_cols), arena, 0.08, (x, y, 0.22), seg=8, rings=4)
# Crystal clusters at the island's back corners and one at its back middle.
def crystals(cx, cy, s, seed):
    r = random.Random(seed)
    for k in range(5):
        h = s * r.uniform(1.0, 2.2); w = s * r.uniform(0.18, 0.3)
        tilt = (r.uniform(-0.35, 0.35), r.uniform(-0.35, 0.35), r.uniform(0, 3))
        x, y = cx + r.uniform(-0.5, 0.5) * s, cy + r.uniform(-0.3, 0.3) * s
        cyl("CrystalBody", crystal if k % 2 == 0 else crystal_deep, arena, w, h, (x, y, h / 2), verts=6, rot=tilt)
        z = h
        cone("CrystalTip", crystal, arena, w, 0.0, w * 2.2, (x + math.sin(tilt[1]) * h / 2, y - math.sin(tilt[0]) * h / 2, h + w), verts=6, rot=tilt)
crystals(-5.6, 4.6, 1.2, 1); crystals(5.8, 4.4, 1.3, 2); crystals(0.6, 6.4, 0.9, 3)
crystals(-6.8, -1.2, 0.6, 4); crystals(7.0, -0.8, 0.55, 5)
# Waterfalls off the island's back corners, falling into the sky beside it: a channel across the
# grass to the lip, the fall, foam at the lip and mist where it fades.
for a, w, h in ((2.45, 0.9, 9.0), (0.62, 1.1, 11.0)):
    ex, ey = IRX * math.cos(a), IY + IRY * math.sin(a)
    out = math.atan2(math.sin(a) / IRY, math.cos(a) / IRX)  # the outward normal's angle
    nx, ny = math.cos(out), math.sin(out)
    fx, fy = ex + nx * 0.12, ey + ny * 0.12
    box("Waterfall", water, arena, (w, 0.12, h), (fx, fy, -h / 2 - 0.05), (0, 0, out + math.pi / 2))
    box("WaterChannel", water, arena, (w * 0.8, 2.2, 0.04), (ex - nx * 1.1, ey - ny * 1.1, 0.005), (0, 0, out - math.pi / 2))
    for k in range(4):
        t = (k - 1.5) * w * 0.3
        sphere("Foam", foam, arena, 0.32, (fx - ny * t, fy + nx * t, -0.05), seg=8, rings=4)
        sphere("Mist", cloud_m, arena, 0.8, (fx - ny * t * 1.4 + nx * 0.3, fy + nx * t * 1.4 + ny * 0.3, -h + 0.2), seg=8, rings=5)
# Small floating rocks with grass caps around the island.
for i, (x, y, z, s) in enumerate(((-9.6, 1.0, -0.4, 0.9), (9.8, 2.5, 0.9, 1.1), (-9.0, 8.0, 2.4, 0.7), (9.5, -3.5, -1.6, 0.6),
                                  (3.0, 11.0, 1.5, 1.0), (-4.5, 12.5, -0.5, 0.8))):
    cone("FloatRock", rockm, arena, s, 0.0, s * 1.6, (x, y, z - s * 0.8), verts=7, rot=(math.pi, 0, rnd.uniform(0, 3)))
    cyl("FloatRockGrass", grass, arena, s, 0.15, (x, y, z), verts=7)
# Clouds: puffs below the island and around it.
def cloud(cx, cy, cz, s, seed):
    r = random.Random(seed)
    for k in range(7):
        sphere("Cloud", cloud_m if k % 3 else cloud_shade, arena, s * r.uniform(0.6, 1.0),
               (cx + r.uniform(-1.6, 1.6) * s, cy + r.uniform(-0.8, 0.8) * s, cz + r.uniform(-0.3, 0.4) * s), (1.3, 1.0, 0.75), seg=10, rings=6)
for i, (x, y, z, s) in enumerate(((-11, 3, -3.5, 1.8), (11.5, 2, -4.0, 2.0), (-10, -4, -5.0, 1.6), (10.5, -4.5, -5.5, 1.7),
                                  (-14, 8, -2.5, 2.2), (14, 9, -3.0, 2.4), (0, 15, -4, 2.4), (-6, 16, 1.0, 1.6), (8, 16, 2.5, 1.8),
                                  (-18, 10, 3, 2.0), (18, 12, 4, 2.2), (0, 4, -10, 3.0))):
    cloud(x, y, z, s, i)

preview = group("Preview")
fighter_marks(preview)
camera_and_light(sky_rgb=(0.55, 0.78, 0.98))
save_and_export("SkyIsland", preview)
