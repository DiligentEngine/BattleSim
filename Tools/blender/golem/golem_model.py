"""golem_model.py: the Rune Golem (BattleSim boss), from golem_sheet_v1: a stone body, a head with a
dark brow band and glowing eyes, a crystal core and glowing cracks, moss and a flower on top,
crystals on its left shoulder, and two floating fists each tied to its shoulder by two orbs.
Rigid parts on bones (no arms). About 1 m tall; it faces -Y, like Pip and the Slime.
Run: blender -b -P golem_model.py  (writes Golem.blend and preview renders beside this file)."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
K = 1.0 / 545.0                      # sheet units to metres (the sheet's figure: 545 units tall)
def sz(y): return (210.0 - y) * K    # sheet y (down) to height above the ground
OUT_W = 0.013                        # outline shell thickness

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for d in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.actions, bpy.data.cameras, bpy.data.lights):
    for x in list(d): d.remove(x)
scene = bpy.context.scene
scene.render.fps = 30

# ---- materials, named as units.py will know them ----
def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
def toon(name, lit, shade):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; em = nt.nodes.new("ShaderNodeEmission")
    ramp.color_ramp.interpolation = "CONSTANT"; ramp.color_ramp.elements[1].position = 0.12
    mix.inputs[6].default_value = (*lin(shade), 1); mix.inputs[7].default_value = (*lin(lit), 1)
    nt.links.new(dif.outputs[0], s2r.inputs[0]); nt.links.new(s2r.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs[0]); nt.links.new(mix.outputs[2], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = (*lin(lit), 1)
    return m
def unlit(name, col, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*lin(col), 1); em.inputs[1].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0]); m.diffuse_color = (*lin(col), 1)
    return m
def outline_mat():
    m = bpy.data.materials.new("Golem_Outline"); m.use_nodes = True; m.use_backface_culling = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    lp = nt.nodes.new("ShaderNodeLightPath"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    em.inputs[0].default_value = (*lin("#1F1A24"), 1)
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    return m
STONE = toon("Golem_Stone", "#BDB6CC", "#8C85A6")
DARK = toon("Golem_Dark", "#6E6888", "#524C6A")
MOSS = toon("Golem_Moss", "#86C46B", "#5E9A4A")
CRYS = toon("Golem_Crystal", "#9EEBFF", "#56B9E3")
PETAL = toon("Golem_Petal", "#FFFFFF", "#DCD6E6")
FMID = toon("Golem_FlowerMid", "#FFD45C", "#E0A030")
GLOW = unlit("Golem_Glow", "#7CF7E4", 1.6)
GLINT = unlit("Golem_Glint", "#FFFFFF")
OUTL = outline_mat()

PARTS = []  # (object, bone)
def finish(ob, mat, bone, outline=True, smooth=True):
    ob.data.materials.append(mat)
    if outline:
        ob.data.materials.append(OUTL)
        s = ob.modifiers.new("Outline", "SOLIDIFY"); s.thickness = OUT_W; s.offset = 1.0
        s.use_flip_normals = True; s.use_rim = False; s.material_offset = 1
    for p in ob.data.polygons: p.use_smooth = smooth
    PARTS.append((ob, bone)); return ob
def obj_from_bm(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); return ob

def superq(name, center, half, n=2.0, cuts=5, taper=None, jitter=0.0, seed=0):
    """A rounded box / ellipsoid (superquadric of exponent n) from a subdivided cube; taper(zrel)
    scales x and y along the height (zrel in -1..1)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    r = random.Random(seed)
    for v in bm.verts:
        d = v.co.normalized()
        k = (abs(d.x) ** n + abs(d.y) ** n + abs(d.z) ** n) ** (-1.0 / n)
        p = d * k
        if taper:
            t = taper(p.z); p.x *= t; p.y *= t
        if jitter:
            p *= 1.0 + r.uniform(-jitter, jitter)
        v.co = Vector((center[0] + p.x * half[0], center[1] + p.y * half[1], center[2] + p.z * half[2]))
    return obj_from_bm(name, bm)

def sphere(name, center, radii, seg=16, rings=10):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in bm.verts:
        v.co = Vector((center[0] + v.co.x * radii[0], center[1] + v.co.y * radii[1], center[2] + v.co.z * radii[2]))
    return obj_from_bm(name, bm)

def surface(ob, x, z, front=True):
    """The point on ob's surface at (x, z), seen from the front (-Y) or the back, and its normal."""
    o = Vector((x, -2.0 if front else 2.0, z)); d = Vector((0, 1 if front else -1, 0))
    hit, loc, nor, _ = ob.ray_cast(o, d)  # the mesh itself, not its outline shell
    assert hit, (ob.name, x, z)
    if nor.dot(d) > 0:
        nor = -nor  # toward the viewer
    return loc, nor

def strip(name, ob, pts, width, mat, bone, front=True, sink=0.003):
    """Glowing crack: thin boxes along a polyline of (x, z) points, laid on ob's surface."""
    bm = bmesh.new()
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        a, na = surface(ob, x0, z0, front); b, nb = surface(ob, x1, z1, front)
        n = (na + nb).normalized(); a = a - n * sink; b = b - n * sink
        t = (b - a); L = t.length; t.normalize(); s = t.cross(n).normalized()
        mid = (a + b) / 2
        m = Matrix((s, t, n)).transposed().to_4x4(); m.translation = mid
        g = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(bm, matrix=m @ Matrix.Diagonal((width, L + width, 0.01, 1)), verts=g["verts"])
    return finish(obj_from_bm(name, bm), mat, bone, outline=False, smooth=False)

# ---- body ----
legL = finish(superq("Golem_Leg.L", (50 * K, 0, sz(165)), (0.082, 0.085, 0.085), n=2.6, cuts=3), STONE, "leg.L")
legR = finish(superq("Golem_Leg.R", (-50 * K, 0, sz(165)), (0.082, 0.085, 0.085), n=2.6, cuts=3), STONE, "leg.R")
torso = superq("Golem_Torso", (0, 0.01, sz(-40)), (0.285, 0.205, 0.35), n=2.5, cuts=7,
               taper=lambda z: 0.86 + 0.16 * z - 0.12 * z * z, jitter=0.006, seed=3)
finish(torso, STONE, "chest")
shR = finish(sphere("Golem_Shoulder.R", (-165 * K, 0.0, sz(-175)), (0.135, 0.125, 0.12), 18, 12), STONE, "shoulder.R")
shL = finish(sphere("Golem_Shoulder.L", (165 * K, 0.0, sz(-175)), (0.135, 0.125, 0.12), 18, 12), STONE, "shoulder.L")
head = finish(sphere("Golem_Head", (0, -0.02, sz(-255)), (0.158, 0.145, 0.15), 20, 14), STONE, "head")

def cap(name, base, radii, cut, bone, waves=7, amp=0.12, seed=0):
    """Moss: the top of a slightly larger shell, its lower edge wavy."""
    ob = sphere(name, base, radii, 24, 16)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    drop = [v for v in bm.verts if (v.co.z - base[2]) / radii[2] < cut + amp * math.sin(waves * math.atan2(v.co.y - base[1], v.co.x - base[0]) + seed)]
    bmesh.ops.delete(bm, geom=drop, context="VERTS"); bm.to_mesh(ob.data); bm.free()
    s = ob.modifiers.new("Thick", "SOLIDIFY"); s.thickness = 0.008; s.offset = -1
    return finish(ob, MOSS, bone)
hc = head.data.vertices; hz = sz(-255)
cap("Golem_MossHead", (0, -0.02, hz), (0.166, 0.153, 0.158), 0.42, "head", seed=1)
cap("Golem_MossShoulder", (-165 * K, 0.0, sz(-175)), (0.143, 0.133, 0.128), 0.25, "shoulder.R", waves=6, seed=2)

# brow band: the front of a ring round the head
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, radius=1.0, segments=40)
geom = bmesh.ops.extrude_edge_only(bm, edges=bm.edges[:])["geom"]
for v in bm.verts: pass
bm.free()
band = sphere("Golem_Brow", (0, -0.02, hz), (0.163, 0.15, 0.155), 32, 20)
bm = bmesh.new(); bm.from_mesh(band.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not (0.06 < (v.co.z - hz) / 0.157 < 0.36 and v.co.y < 0.02)], context="VERTS")
bm.to_mesh(band.data); bm.free()
s = band.modifiers.new("Thick", "SOLIDIFY"); s.thickness = 0.008; s.offset = -1
finish(band, DARK, "head")

# eyes: glowing, ringed in ink, a white glint; a small mouth
for side, x in (("L", 38 * K), ("R", -38 * K)):
    p, n = surface(head, x, sz(-222))
    ring = sphere("Golem_EyeRing." + side, p - n * 0.006, (0.042, 0.014, 0.034), 16, 8); finish(ring, unlit("_tmp", "#1F1A24") if False else OUTL, "head", outline=False)
    ring.data.materials.clear(); ring.data.materials.append(bpy.data.materials.get("Golem_Ink") or unlit("Golem_Ink", "#1F1A24"))
    eye = sphere("Golem_Eye." + side, p + n * 0.002, (0.033, 0.014, 0.026), 16, 8); finish(eye, GLOW, "head", outline=False)
    gl = sphere("Golem_Glint." + side, p + n * 0.012 + Vector((-0.01, 0, 0.008)), (0.009, 0.005, 0.008), 8, 6); finish(gl, GLINT, "head", outline=False)
p, n = surface(head, 0, sz(-190))
finish(sphere("Golem_Mouth", p - n * 0.002, (0.03, 0.008, 0.006), 12, 6), bpy.data.materials["Golem_Ink"], "head", outline=False)

# flower on the head
top = Vector((22 * K, -0.02, hz + 0.15))
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.006, radius2=0.005, depth=0.075)
bmesh.ops.translate(bm, vec=Vector((0, 0, 0.037)), verts=bm.verts)
bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(0.25, 3, "Y"), verts=bm.verts)
bmesh.ops.translate(bm, vec=top, verts=bm.verts)
finish(obj_from_bm("Golem_Stem", bm), MOSS, "head", outline=False)
fc = top + Vector((0.02, 0, 0.072))
for i in range(5):
    a = 2 * math.pi * i / 5
    finish(sphere("Golem_Petal", fc + Vector((math.cos(a) * 0.017, -0.003, math.sin(a) * 0.017)), (0.013, 0.006, 0.013), 10, 6), PETAL, "head", outline=False)
finish(sphere("Golem_FlowerMid", fc + Vector((0, -0.007, 0)), (0.01, 0.006, 0.01), 10, 6), FMID, "head", outline=False)

# crystals on the left shoulder
def crystal(name, base, ang, lean_back, h, r, bone):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r * 0.92, depth=h * 0.72)
    bmesh.ops.translate(bm, vec=Vector((0, 0, h * 0.36)), verts=bm.verts)
    tip = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r * 0.92, radius2=0.0, depth=h * 0.28)
    bmesh.ops.translate(bm, vec=Vector((0, 0, h * 0.86)), verts=tip["verts"])
    bmesh.ops.rotate(bm, cent=Vector(), matrix=Euler((lean_back, math.radians(ang), 0)).to_matrix(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(base), verts=bm.verts)
    return finish(obj_from_bm(name, bm), CRYS, bone, smooth=False)
for i, (x, y, ang, h, w) in enumerate(((150, -225, 18, 95, 22), (195, -205, 42, 70, 18), (118, -232, -6, 62, 15))):
    crystal("Golem_Crystal%d" % i, (x * K + 0.02, 0.03 - 0.02 * i, sz(y) - 0.06), ang, 0.18 * (i - 1), h * K * 1.1, w * K * 0.9, "shoulder.L")

# the core: a glowing diamond in the chest, a dashed ring round it, and the cracks
cz = sz(-30)
p, n = surface(torso, 0, cz)
bm = bmesh.new()
vs = [bm.verts.new(v) for v in ((0, 0, 0.105), (0.072, 0, 0), (0, 0, -0.105), (-0.072, 0, 0), (0, -0.035, 0), (0, 0.02, 0))]
for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
    bm.faces.new((vs[a], vs[b], vs[4])); bm.faces.new((vs[b], vs[a], vs[5]))
bmesh.ops.translate(bm, vec=p - Vector((0, 0, 0)) + Vector((0, 0.008, 0)), verts=bm.verts)
core = finish(obj_from_bm("Golem_Core", bm), GLOW, "chest", outline=False, smooth=False)
dash = []
for i in range(14):
    a0, a1 = 2 * math.pi * i / 14, 2 * math.pi * (i + 0.55) / 14
    dash.append(((math.cos(a0) * 0.125, cz + math.sin(a0) * 0.125), (math.cos(a1) * 0.125, cz + math.sin(a1) * 0.125)))
bm_all = None
for i, (a, b) in enumerate(dash):
    strip("Golem_CoreRing%d" % i, torso, [a, b], 0.009, GLOW, "chest")
cracks = [[(-38, -30), (-80, -60), (-110, -50)], [(38, -30), (85, -10), (105, 30)], [(0, 25), (-15, 75), (10, 120)], [(0, -85), (20, -130), (5, -170)]]
for i, c in enumerate(cracks):
    strip("Golem_Crack%d" % i, torso, [(x * K, sz(y)) for x, y in c], 0.012, GLOW, "chest")
strip("Golem_CrackBack", torso, [(x * K, sz(y)) for x, y in ((20, -150), (-10, -60), (15, 0), (-15, 60), (5, 110))], 0.012, GLOW, "chest", front=False)

# fists, with knuckle grooves, and the orbs between them and the shoulders
FIST = {"L": (255 * K, 0.0, sz(40)), "R": (-255 * K, 0.0, sz(40))}
for side, c in FIST.items():
    f = superq("Golem_Fist." + side, c, (0.135, 0.12, 0.13), n=3.2, cuts=5, jitter=0.004, seed=7)
    finish(f, STONE, "fist." + side)
    bm = bmesh.new()
    for dx in (-0.055, 0.0, 0.055):
        p, n = surface(f, c[0] + dx, c[2] + 0.06)
        g = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(p + Vector((0, 0.004, -0.01))) @ Matrix.Diagonal((0.012, 0.016, 0.085, 1)), verts=g["verts"])
    finish(obj_from_bm("Golem_Knuckles." + side, bm), DARK, "fist." + side, outline=False, smooth=False)
ORBS = {}
for side, sx in (("L", 1), ("R", -1)):
    for i, (x, y, r) in enumerate(((200, -108, 14), (226, -72, 10))):
        c = (sx * x * K, 0.0, sz(y)); ORBS["orb%d.%s" % (i + 1, side)] = c
        finish(sphere("Golem_Orb%d.%s" % (i + 1, side), c, (r * K * 1.15,) * 3, 12, 8), STONE, "orb%d.%s" % (i + 1, side))

# ---- rig ----
arm = bpy.data.armatures.new("Golem_Rig"); rig = bpy.data.objects.new("Golem_Rig", arm)
scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
def bone(name, head, tail, parent=None, deform=True):
    b = arm.edit_bones.new(name); b.head = head; b.tail = tail; b.use_deform = deform
    if parent: b.parent = arm.edit_bones[parent]
    return b
bone("root", (0, 0, 0), (0, -0.2, 0), deform=False)
bone("body", (0, 0, 0.15), (0, 0, 0.32), "root")
bone("chest", (0, 0, 0.32), (0, 0, 0.7), "body")
bone("head", (0, -0.02, 0.72), (0, -0.02, 0.95), "chest")
for side, x in (("L", 165 * K), ("R", -165 * K)):
    bone("shoulder." + side, (x, 0, sz(-175)), (x, 0, sz(-175) + 0.15), "chest")
for side, x in (("L", 50 * K), ("R", -50 * K)):
    bone("leg." + side, (x, 0, 0.16), (x, 0, 0.0), "body")
for side, c in FIST.items():
    bone("fist." + side, c, (c[0], c[1] - 0.15, c[2]), "body")
for name, c in ORBS.items():
    bone(name, c, (c[0], c[1] - 0.06, c[2]), "body")
bone("fx_hit", (0, -0.15, 0.45), (0, -0.3, 0.45), "chest", deform=False)
bone("fx_cast", (FIST["R"][0], -0.13, FIST["R"][2]), (FIST["R"][0], -0.33, FIST["R"][2]), "fist.R", deform=False)
bone("fx_slam", (0, -0.35, 0.02), (0, -0.55, 0.02), "root", deform=False)
bpy.ops.object.mode_set(mode="OBJECT")
for ob, b in PARTS:
    vg = ob.vertex_groups.new(name=b); vg.add(range(len(ob.data.vertices)), 1.0, "REPLACE")
    ob.parent = rig
    m = ob.modifiers.new("Armature", "ARMATURE"); m.object = rig
    while ob.modifiers[0] != m:  # the armature first, so the outline shell follows it
        bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_move_up(modifier=m.name)

tris = sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons) for o, _ in PARTS)
print("GOLEM parts", len(PARTS), "tris (with outline)", tris)

# ---- preview ----
cam = bpy.data.objects.new("Golem_Cam", bpy.data.cameras.new("Golem_Cam")); scene.collection.objects.link(cam)
cam.data.lens = 70; scene.camera = cam
sun = bpy.data.objects.new("Golem_Sun", bpy.data.lights.new("Golem_Sun", "SUN")); scene.collection.objects.link(sun)
sun.data.energy = 3.0; sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-35)))
scene.world = scene.world or bpy.data.worlds.new("W"); scene.world.color = (0.9, 0.88, 0.92)
scene.render.engine = "BLENDER_EEVEE"; scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 700, 800
scene.render.film_transparent = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Golem.blend"))
os.makedirs(os.path.join(HERE, "renders"), exist_ok=True)
for name, yaw in (("front", 0), ("threequarter", 35), ("side", 90), ("back", 180)):
    a = math.radians(yaw); d = 3.0
    cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.75)
    cam.rotation_euler = Euler((math.radians(86), 0, a))
    scene.render.filepath = os.path.join(HERE, "renders", "model_%s.png" % name)
    bpy.ops.render.render(write_still=True)
print("GOLEM done")
