"""creature_lib.py: a unit made as one skinned mesh (Salamite's line): shapes on skin_lib's Builder
(fins, flames, a lighter underside), its rig, its clips written as poses, the .glb and the review
renders. A unit's script gives the model, the bones, the clips and their events; build() does the rest.

A pose is {bone: Quaternion} in the unit's axes (X across, -Y forward, Z up), each bone turned about
its head on top of its parent's, plus "root": Vector, the Root bone's move. E(x, y, z) makes one, in
degrees; merge() lays poses over each other. A clip is fn(t), t from 0 to 1.

Materials are flat, one per colour, named <Unit>_<Name> as units.py knows them (toon_lib's toon and
unlit, and its ink outline as an inverted-hull shell). Models face -Y, stand on z = 0; 30 fps."""
import bpy, math, os
from mathutils import Vector, Matrix, Quaternion, Euler
from skin_lib import Builder, Palette, tube, ellipsoid, catmull, interp_list, rot_to, eul, smooth
from toon_lib import Unit, OUT_W


# ------------------------------------------------------------------ shapes --
def paint(b, start, pred, col):
    """Recolours the faces added since `start` whose centre passes `pred`."""
    for fi in range(start, len(b.F)):
        c = sum((b.V[i] for i in b.F[fi]), Vector()) / len(b.F[fi])
        if pred(c):
            b.FCOL[fi] = col


def fin(root, tip, width, thick=0.012, bend=(0, 0, 0), flat=(0, 0, 1), n=7, belly=0.38):
    """A leaf-shaped fin from root to tip: widest `belly` of the way along, a point at the tip,
    its flat side facing `flat`, bowed sideways by `bend` at the middle."""
    root, tip, bend = Vector(root), Vector(tip), Vector(bend)
    pts = [root, (root + tip) / 2 + bend, tip]
    P = catmull(pts, n)
    R = []
    for i in range(n):
        t = i / (n - 1)
        w = math.sin(math.pi * min(1.0, t / (2 * belly))) if t < belly else math.cos(math.pi / 2 * (t - belly) / (1 - belly)) ** 0.8
        R.append((max(width * w, 0.004), thick * (0.5 + 0.5 * w)))
    axis = (tip - root).normalized()
    up = Vector(flat) - axis * Vector(flat).dot(axis)
    return tube(P, R, segs=8, up=up, cap0="dome", cap1="point")


def underside(b, path, radii, col, w, drop=0.012, narrow=0.80, segs=12):
    """The lighter underside of a tube: the same path a little lower and narrower, so it shows
    only underneath, with a clean edge along each flank."""
    P = [Vector(p) + Vector((0, 0, -drop)) for p in path]
    b.add(tube(P, [(rx * narrow, ry) for rx, ry in radii], segs=segs, up=(0, 0, 1)), col, w)


def on_ellipsoid(c, r, d):
    """The point of the ellipsoid (centre c, radii r) along direction d from its centre."""
    d = Vector(d)
    k = 1.0 / math.sqrt((d.x / r[0]) ** 2 + (d.y / r[1]) ** 2 + (d.z / r[2]) ** 2)
    return Vector(c) + d * k


def flame(b, root, tips, width, bone, cols, thick=0.014, flat=(1, 0, 0)):
    """A flame of fins fanned from `root` to each of `tips`: the outer ones in the first colour,
    a smaller one of the second colour laid on the middle of each."""
    for k, (tip, bend) in enumerate(tips):
        # Each tongue turned a little from the last, so the flame has a shape from every side.
        f = Vector(flat) + Vector((0, 0.55, 0.0)) * (1 if k % 2 else -1)
        b.add(fin(root, tip, width, thick, bend, f), cols[0], bone, smooth=False)
        r, t = Vector(root), Vector(tip)
        b.add(fin(r + (t - r) * 0.12, r + (t - r) * 0.72, width * 0.55, thick * 1.5, Vector(bend) * 0.6, f),
              cols[1], bone, smooth=False)



def tipped(b, g, base, tip, root, end, bone, at=0.50):
    """Adds fin `g` in `base`, its faces past `at` of the way from root to end in `tip`."""
    s = len(b.F)
    b.add(g, base, bone, smooth=False)
    root, axis = Vector(root), Vector(end) - Vector(root)
    paint(b, s, lambda c: (c - root).dot(axis) / axis.length_squared > at, tip)


# --------------------------------------------------------------------- rig --
def E(x=0.0, y=0.0, z=0.0):
    """A rotation in the unit's axes, degrees, applied X then Y then Z."""
    return Euler((math.radians(x), math.radians(y), math.radians(z)), "XYZ").to_quaternion()


def merge(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            if k == "root":
                out[k] = out.get(k, Vector()) + v
            elif k in out:
                out[k] = out[k] @ v
            else:
                out[k] = v
    return out


def make_armature(name, bones, collection):
    ad = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, ad)
    collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for n, h, t, _ in bones:
        e = ad.edit_bones.new(n)
        e.head, e.tail = h, t
        e.align_roll(Vector((0, 0, 1)) if n != "Root" and abs((Vector(t) - Vector(h)).normalized().z) < 0.9
                     else Vector((0, -1, 0)))
        e.use_deform = True
        eb[n] = e
    for n, _, _, p in bones:
        if p:
            eb[n].parent = eb[p]
            eb[n].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def wave(t, k=1.0, phase=0.0):
    return math.sin(2 * math.pi * (t * k + phase))


def bump(t, a, b, c, d):
    """0 before a, up to 1 by b, held to c, back to 0 by d (eased)."""
    if t <= a or t >= d:
        return 0.0
    if t < b:
        return smooth((t - a) / (b - a))
    if t <= c:
        return 1.0
    return 1.0 - smooth((t - c) / (d - c))



def apply_pose(ob, pose, scale):
    for pb in ob.pose.bones:
        B = pb.bone.matrix_local.to_3x3()
        Bi = B.inverted()
        q = pose.get(pb.name, Quaternion())
        pb.rotation_quaternion = (Bi @ q.to_matrix() @ B).to_quaternion()
        pb.location = Bi @ (pose.get("root", Vector()) * scale) if pb.name == "Root" else (0, 0, 0)


def bake(ob, clips, scale):
    """One action per clip, keyed every frame, its events as pose markers. clips: (name, fn, frames,
    loops, [(event, frame)]). A looping clip's last frame is its first again; another ends at t = 1."""
    out = []
    ob.animation_data_create()
    for name, fn, n, loops, events in clips:
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        ob.animation_data.action = act
        prev = {}
        for f in range(n + 1):
            apply_pose(ob, fn((f % n) / n if loops else f / n), scale)
            for pb in ob.pose.bones:
                q = pb.rotation_quaternion.copy()
                if pb.name in prev and prev[pb.name].dot(q) < 0:
                    q.negate()
                    pb.rotation_quaternion = q
                prev[pb.name] = q
                pb.keyframe_insert("rotation_quaternion", frame=f, group=pb.name)
                if pb.name == "Root":
                    pb.keyframe_insert("location", frame=f, group=pb.name)
        for e, f in events:
            act.pose_markers.new(e).frame = f
        act.use_frame_range = True
        act.frame_start, act.frame_end = 0, n
        out.append((name, act, n))
    ob.animation_data.action = None
    return out


# ------------------------------------------------------------------- build --
VIEWS = (("front", 0), ("3q", -35), ("side", -90), ("back", 180), ("top3q", 140))
STRIP = (0.0, 0.2, 0.4, 0.6, 0.8, 0.98)


def build(name, here, model, materials, bones, clips, scale=1.0, portrait=None, render=True):
    """Builds the unit: `model()` a Builder whose parts are coloured by hex; `materials` maps each
    hex to (material name, "toon", lit, shade) or (name, "unlit", colour); `bones` (name, head, tail,
    parent); `clips` as bake() takes them. Writes <here>/<name>.glb and .blend, and the review renders
    in <here>/renders (and <name>_portrait.png from `portrait`: (look at, metres shown))."""
    U = Unit(name, here)
    b = model()
    b.V = [v * scale for v in b.V]
    b.SMOOTH = [False] * len(b.SMOOTH)
    mats = {}
    for hexc, (mat, kind, *cols) in materials.items():
        if mat not in mats:
            mats[mat] = U.toon(mat, *cols) if kind == "toon" else U.unlit(mat, *cols)
    b.FMAT = [materials[c][0] for c in b.FCOL]
    pal = Palette()
    ob = b.finish(pal, mats=mats)
    ob.name = name
    col = bpy.context.scene.collection
    arm = make_armature(name + "_Rig", [(n, Vector(h) * scale, Vector(t) * scale, p) for n, h, t, p in bones], col)
    col.objects.link(ob)
    ob.parent = arm
    # The ink outline: an inverted hull, under the armature so the skin moves it too.
    ob.data.materials.append(U.outline)
    shell = ob.modifiers.new("Outline", "SOLIDIFY")
    shell.thickness, shell.offset, shell.use_flip_normals, shell.use_rim = OUT_W, 1.0, True, False
    shell.material_offset = len(ob.data.materials) - 1
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    acts = bake(arm, clips, scale)
    print("%s: %d triangles, %d bones, %d clips" % (name, b.tris(), len(bones), len(acts)))
    for pb in arm.pose.bones:
        pb.rotation_quaternion, pb.location = (1, 0, 0, 0), (0, 0, 0)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = arm
    path = os.path.join(here, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format="GLB",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                              export_def_bones=False, export_skins=True, export_frame_range=False)
    print("wrote", path)
    # The scene's lights and colour settings go in the .blend either way: portraits.py renders from it.
    import review_lib as T
    cam = T.setup((760, 620))
    if render:
        out = os.path.join(here, "renders")
        T.shadow_disc(0.26 * scale, 0.40 * scale, col).location.y = 0.10 * scale
        lo = Vector((min(v.x for v in b.V), min(v.y for v in b.V), 0))
        hi = Vector((max(v.x for v in b.V), max(v.y for v in b.V), max(v.z for v in b.V)))
        mid = (lo + hi) / 2
        for view, yaw in VIEWS:
            T.frame_ortho(cam, tuple(mid), 1.22 * scale, tilt=30 if view == "top3q" else 10, yaw=yaw)
            T.render(os.path.join(out, "%s-%s.png" % (name, view)))
        if portrait:
            cam = T.setup((256, 256))
            T.frame_ortho(cam, Vector(portrait[0]) * scale, portrait[1] * scale, tilt=6, yaw=-28)
            T.render(os.path.join(here, name + "_portrait.png"))
        cam = T.setup((420, 380))
        for clip, act, n in acts:
            arm.animation_data.action = act
            for k, f in enumerate(STRIP):
                bpy.context.scene.frame_set(int(round(f * n)))
                T.frame_ortho(cam, (mid.x, mid.y - 0.05 * scale, mid.z + 0.03 * scale), 1.30 * scale, tilt=10, yaw=-60)
                T.render(os.path.join(out, "clips", "%s-%s-%d.png" % (name, clip, k)))
        arm.animation_data.action = None
        bpy.context.scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here, name + ".blend"))
