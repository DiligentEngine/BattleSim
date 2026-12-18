"""arena_lib.py: shared helpers for BattleSim's arenas, built in a background Blender.

Units are metres; Blender is Z up (the glTF export turns it to Y up). The fight floor's top is at
z = 0, an oval of 13 by 9 (x across, y deep); the game camera sits at the front (-y), raised, so
nothing tall goes in front of the floor. Every part is low poly with flat colours (one material
per colour, its base colour the look; emissive for what glows).
"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
FLOOR_RX, FLOOR_RY = 6.5, 4.5

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)

_mats = {}
def mat(name, rgb, emit=0.0, rough=0.85, alpha=1.0):
    key = name
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    col = (*[c / 255.0 if c > 1 else c for c in rgb], 1.0)
    # sRGB in, linear for Blender
    lin = tuple((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in col[:3]) + (1.0,)
    b.inputs["Base Color"].default_value = lin
    b.inputs["Roughness"].default_value = rough
    if emit > 0:
        b.inputs["Emission Color"].default_value = lin
        b.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    _mats[key] = m
    return m

def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def link(obj, coll):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj

def group(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c

def finish(obj, material, coll, smooth=False, name=None):
    if name:
        obj.name = name
    obj.data.materials.clear()
    obj.data.materials.append(material)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    return link(obj, coll)

def apply(obj):
    bpy.context.view_layer.objects.active = obj
    for o in bpy.context.view_layer.objects:
        o.select_set(o == obj)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

def cyl(name, m, coll, r=1.0, depth=1.0, loc=(0, 0, 0), scale=(1, 1, 1), verts=32, rot=(0, 0, 0), smooth=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    apply(o)
    return finish(o, m, coll, smooth, name)

def cone(name, m, coll, r1=1.0, r2=0.0, depth=1.0, loc=(0, 0, 0), scale=(1, 1, 1), verts=16, rot=(0, 0, 0), smooth=False):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = scale
    apply(o)
    return finish(o, m, coll, smooth, name)

def box(name, m, coll, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    apply(o)
    return finish(o, m, coll, False, name)

def sphere(name, m, coll, r=1.0, loc=(0, 0, 0), scale=(1, 1, 1), seg=16, rings=8, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=r, location=loc)
    o = bpy.context.active_object
    o.scale = scale
    apply(o)
    return finish(o, m, coll, smooth, name)

def ico(name, m, coll, r=1.0, loc=(0, 0, 0), scale=(1, 1, 1), sub=1, jitter=0.0, seed=0, smooth=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.active_object
    if jitter:
        rnd = random.Random(seed)
        for v in o.data.vertices:
            v.co *= 1.0 + rnd.uniform(-jitter, jitter)
    o.scale = scale
    apply(o)
    return finish(o, m, coll, smooth, name)

def torus(name, m, coll, major=1.0, minor=0.1, loc=(0, 0, 0), scale=(1, 1, 1), maj_seg=48, min_seg=8):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=maj_seg,
                                     minor_segments=min_seg, location=loc)
    o = bpy.context.active_object
    o.scale = scale
    apply(o)
    return finish(o, m, coll, True, name)

def ring_band(name, m, coll, rx, ry, width, z, segs=96, height=0.01):
    """A flat elliptical band (a joint line or an inlay) lying at z."""
    bm = bmesh.new()
    outer, inner = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c, s = math.cos(a), math.sin(a)
        outer.append(bm.verts.new((c * (rx + width / 2), s * (ry + width / 2), z)))
        inner.append(bm.verts.new((c * (rx - width / 2), s * (ry - width / 2), z)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((inner[i], inner[j], outer[j], outer[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if height > 0:
        mod = o.modifiers.new("solid", "SOLIDIFY"); mod.thickness = height; mod.offset = 1.0
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier="solid")
    o.data.materials.append(m)
    return o

def on_oval(rx, ry, a):
    return rx * math.cos(a), ry * math.sin(a)

def tree(coll, x, y, s, leaf, dark, trunk, z=0.0, seed=0):
    rnd = random.Random(seed)
    cyl("Trunk", trunk, coll, 0.22 * s, 1.4 * s, (x, y, z + 0.7 * s), verts=8)
    for i, (h, r) in enumerate(((1.5, 1.35), (2.4, 1.05), (3.2, 0.72))):
        cone("Leaves", leaf if i % 2 == 0 else dark, coll, r * s, 0.0, 1.5 * s,
             (x, y, z + (h + 0.4) * s), verts=8, rot=(0, 0, rnd.uniform(0, 1)))

def rock(coll, m, x, y, s, z=0.0, seed=0, flat=0.6):
    return ico("Rock", m, coll, s, (x, y, z + s * flat * 0.4), (1.2, 1.0, flat), 1, 0.18, seed)

def camera_and_light(sky_rgb=(0.76, 0.86, 0.95)):
    """The game's camera (game (0, 4.6, 9.6) looking at (0, 0.9, 0.2), 46 degrees tall, 16:9) and a sun
    from the front left, for the preview render."""
    scn = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam"); cam_data.sensor_fit = "VERTICAL"; cam_data.angle = math.radians(46)
    cam = bpy.data.objects.new("PreviewCamera", cam_data); scn.collection.objects.link(cam)
    eye, at = Vector((0, -9.6, 4.6)), Vector((0, -0.2, 0.9))
    cam.location = eye
    cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
    scn.camera = cam
    sun_data = bpy.data.lights.new("Sun", "SUN"); sun_data.energy = 3.5; sun_data.angle = math.radians(3)
    sun = bpy.data.objects.new("PreviewSun", sun_data); scn.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), 0, math.radians(-140 + 180))
    world = bpy.data.worlds.new("World"); scn.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (*sky_rgb, 1.0); bg.inputs[1].default_value = 0.9
    scn.render.resolution_x, scn.render.resolution_y = 1280, 720
    try:
        scn.render.engine = "BLENDER_EEVEE_NEXT"
    except Exception:
        scn.render.engine = "BLENDER_EEVEE"
    scn.view_settings.view_transform = "Standard"
    return cam, sun

def fighter_marks(coll):
    """Stand-ins where the six fighters stand (the game's positions), for the preview only."""
    m_blue = mat("PreviewBlue", (110, 183, 255)); m_red = mat("PreviewRed", (255, 107, 107))
    spots = [(-2.8, -2.2), (-4.8, 0.2), (-2.6, 2.4)]
    for sx, mm in ((1, m_blue), (-1, m_red)):
        for gx, gz in spots:
            x, y = gx * sx * -1 if sx == -1 else gx, -gz
            x = gx if mm is m_blue else -gx
            cyl("Stand", mm, coll, 0.35, 1.2, (x, y, 0.6), verts=12)

def join_by_material():
    """Every mesh sharing a material joined into one object named for it: a handful of meshes (and
    draw calls) for the whole arena rather than hundreds of parts."""
    by = {}
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and o.data.materials:
            by.setdefault(o.data.materials[0].name, []).append(o)
    for mname, objs in by.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1:
            bpy.ops.object.join()
        joined = bpy.context.view_layer.objects.active
        joined.name = mname
        joined.data.name = mname


def save_and_export(name, preview_coll=None):
    out = os.path.join(HERE, name)
    os.makedirs(out, exist_ok=True)
    blend = os.path.join(out, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.context.scene.render.filepath = os.path.join(out, name + "_preview.png")
    bpy.ops.render.render(write_still=True)
    if preview_coll is not None:
        for o in list(preview_coll.objects):
            bpy.data.objects.remove(o)
    join_by_material()
    for o in bpy.context.scene.objects:
        o.select_set(o.type == "MESH")
    glb = os.path.join(out, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_cameras=False, export_lights=False)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    tris = sum(len(p.vertices) - 2 for o in bpy.context.scene.objects if o.type == "MESH" for p in o.data.polygons)
    print("ARENA", name, "objects", sum(1 for o in bpy.context.scene.objects if o.type == "MESH"), "tris", tris,
          "materials", len([m for m in bpy.data.materials if m.users]))
