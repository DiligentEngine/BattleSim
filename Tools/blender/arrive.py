"""arrive.py: each fighter's Arrive clip, its entrance onto the battlefield, played once as a battle
is set up and then into Idle. Run headless on a unit's .blend:

  blender -b C:/DEV/Blender/<Unit>/<Unit>.blend --python arrive.py -- <Unit> <out.glb> [sheet.png]

It (re)makes the "Arrive" action on the unit's rig, saves the .blend, and exports the rig to
<out.glb> (a scratch glb: arrive_merge.py copies its Arrive into the unit's own glb, so the clips
already there stay exactly as they were). With a sheet path it also renders six frames of it.

Every Arrive ends exactly on Idle's first frame (so the blend into Idle is seamless), with the root
back at rest. The root carries the entrance (a drop, a rise from the ground, a roll, a leap, a
swoop, a float, a sprout); in the air the other bones take a borrowed pose (Celebrate's jump, or
another of the unit's actions), which eases back to Idle's after the landing. The landing is the
"land" pose marker.

The rigs share their conventions: the root bone at the feet, its axes the world's turned half
round Z (x and y negated), the unit facing -Y. Distances below are in the unit's heights.
"""
import bpy, math, os, sys
from mathutils import Quaternion, Vector

UNITS = {
    # style, length (frames at 30 fps), land frame, and the style's own settings.
    "Pip":       dict(style="drop", L=40, land=22, H=2.6, behind=0.7, squash=0.78, borrow=("Celebrate", 6, 24)),
    "Slime":     dict(style="drop", L=42, land=20, H=3.2, behind=0.0, squash=0.5, borrow=("Celebrate", 6, 24)),
    "Golem":     dict(style="rise", L=46, land=32, squash=0.9, borrow=None),
    "Bat":       dict(style="swoop", L=42, land=26, squash=0.94, borrow=("Celebrate", 10, 28)),
    "Bramble":   dict(style="roll", L=44, land=24, turns=2.0, from_=(0.0, 2.8), squash=0.82, borrow=None),
    "Fennel":    dict(style="leap", L=40, land=22, from_=(0.0, 2.4, 0.0), apex=1.1, squash=0.84, borrow=("Celebrate", 4, 16)),
    "Glimmer":   dict(style="leap", L=42, land=24, from_=(2.6, 0.9, 0.0), apex=1.4, squash=0.86, borrow=("Celebrate", 4, 16)),
    "Ripple":    dict(style="leap", L=42, land=24, from_=(0.0, 2.0, 0.8), apex=1.2, flip=1.0, squash=0.8, borrow=("Celebrate", 4, 16)),
    "Ember":     dict(style="drop", L=40, land=22, H=2.4, behind=0.3, spin=1.0, squash=0.75, borrow=("Celebrate", 4, 16)),
    "Elemental": dict(style="drop", L=44, land=26, H=2.2, behind=0.0, spin=1.5, grow=0.25, squash=0.86, borrow=None),
    "Thistle":   dict(style="roll", L=44, land=26, turns=2.5, from_=(0.0, 2.8), squash=0.8, borrow=("CurlUp", None, None)),
    "Puffcap":   dict(style="sprout", L=38, land=14, stretch=1.28, borrow=None),
    "Wisp":      dict(style="float", L=46, land=34, H=2.2, grow=0.15, borrow=None),
}


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def ease_out(x, p=3.0):
    x = min(1.0, max(0.0, x))
    return 1.0 - (1.0 - x) ** p


def settle(u, span):
    """A damped wobble after the landing, 1 at the touch, nothing at the clip's end."""
    if u < 0:
        return 0.0
    return math.exp(-u * 0.32) * math.cos(u * 0.55) * (1.0 - smooth(u / max(1.0, span)))


def to_local(v):
    """A world vector in the root bone's space (half a turn round Z)."""
    return Vector((-v.x, -v.y, v.z))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    unit, out = argv[0], argv[1]
    sheet = argv[2] if len(argv) > 2 else None
    cfg = UNITS[unit]
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    scene = bpy.context.scene
    L, land = cfg["L"], cfg["land"]

    # The height, and the body's middle (the pivot a roll or a flip turns round).
    pts = []
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.parent == rig or (o.parent and o.parent.parent == rig)):
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = min(p.z for p in pts)
    h = max(p.z for p in pts) - lo
    centre = Vector((0.0, 0.0, lo + h * 0.5))

    if rig.animation_data is None:
        rig.animation_data_create()

    def pose_at(action, frame):
        rig.animation_data.action = action
        scene.frame_set(int(frame))
        return {b.name: (b.location.copy(), b.rotation_quaternion.copy(), b.scale.copy()) for b in rig.pose.bones}

    idle = pose_at(bpy.data.actions["Idle"], 0)

    borrow = None
    if cfg["borrow"]:
        name, a, b = cfg["borrow"]
        act = bpy.data.actions[name]
        if a is None:  # its fullest pose: the middle of the action
            a = b = int((act.frame_range[0] + act.frame_range[1]) / 2)
        borrow = {f: pose_at(act, a + (b - a) * f / max(1, land)) for f in range(land + 1)}

    old = bpy.data.actions.get("Arrive")
    if old:
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new("Arrive")
    act.use_fake_user = True
    rig.animation_data.action = act

    def root_motion(f):
        """The root's world offset, world rotation (axis, angle pairs) and scale (xy, z) at frame f."""
        style = cfg["style"]
        t = f / land
        off = Vector((0.0, 0.0, 0.0))
        rots = []
        sxy = sz = 1.0
        squash = cfg.get("squash", 1.0)
        u = f - land
        if style == "drop":
            if f <= land:
                off = Vector((0.0, cfg["behind"] * h * (1.0 - t), cfg["H"] * h * (1.0 - t * t)))
                if cfg.get("spin"):
                    rots.append(((0, 0, 1), cfg["spin"] * 2 * math.pi * (1.0 - ease_out(t, 2.0))))
                if cfg.get("grow"):
                    g = cfg["grow"] + (1.0 - cfg["grow"]) * ease_out(t, 2.0)
                    sxy = sz = g
        elif style == "rise":
            r = land - 7
            if f <= r:
                off.z = -1.15 * h + (1.15 + 0.1) * h * ease_out(f / r, 2.5)
                shake = 0.06 * (1.0 - f / r)
                rots.append(((1, 0, 0), shake * math.sin(f * 1.9)))
                rots.append(((0, 1, 0), shake * math.sin(f * 2.3 + 1.0)))
            elif f <= land:
                k = (f - r) / (land - r)
                off.z = 0.1 * h * (1.0 - k * k)
        elif style == "roll":
            fx, fy = cfg["from_"]
            if f <= land:
                k = ease_out(t, 1.6)
                off = Vector((fx * h * (1.0 - k), fy * h * (1.0 - k), 0.12 * h * abs(math.sin(t * math.pi * 2.0)) * (1.0 - t)))
                rots.append(((1, 0, 0), -cfg["turns"] * 2 * math.pi * (1.0 - k)))
        elif style == "leap":
            fx, fy, fz = cfg["from_"]
            if f <= land:
                off = Vector((fx * h * (1.0 - t), fy * h * (1.0 - t), fz * h * (1.0 - t) + cfg["apex"] * h * 4.0 * t * (1.0 - t)))
                if cfg.get("flip"):
                    rots.append(((1, 0, 0), -cfg["flip"] * 2 * math.pi * (1.0 - smooth(t))))
        elif style == "swoop":
            if f <= land:
                p0, p1, p2 = Vector((0.0, 3.2 * h, 2.4 * h)), Vector((0.0, 0.8 * h, -0.45 * h)), Vector((0.0, 0.0, 0.0))
                off = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
                rots.append(((0, 1, 0), 0.55 * math.sin(math.pi * t)))
                rots.append(((1, 0, 0), 0.45 * (1.0 - t) ** 2))
            else:
                off.z = 0.06 * h * settle(u, L - land)
        elif style == "float":
            if f <= land:
                off.z = cfg["H"] * h * (1.0 - ease_out(t, 3.0))
                rots.append(((0, 0, 1), 0.5 * math.sin(t * math.pi * 2.0) * (1.0 - t)))
                g = cfg["grow"] + (1.0 - cfg["grow"]) * ease_out(t, 2.0)
                sxy = sz = g
            else:
                off.z = -0.05 * h * settle(u, L - land)
        elif style == "sprout":
            if f <= land:
                k = ease_out(t, 2.0)
                off.z = -0.35 * h * (1.0 - k)
                sxy = sz = max(0.02, k)
        if u > 0 and style in ("drop", "rise", "roll", "leap", "swoop"):
            w = settle(u, L - land)
            sz = 1.0 - (1.0 - squash) * w
            sxy = 1.0 + (1.0 - squash) * 0.5 * w
        if u > 0 and style == "sprout":
            w = settle(u, L - land)
            sz = 1.0 + (cfg["stretch"] - 1.0) * w
            sxy = 1.0 - (cfg["stretch"] - 1.0) * 0.4 * w
        return off, rots, sxy, sz

    for f in range(L + 1):
        off, rots, sxy, sz = root_motion(f)
        if f == L:
            off, rots, sxy, sz = Vector(), [], 1.0, 1.0
        # The world rotation, and the shift that makes it turn round the body's middle.
        qw = Quaternion()
        for axis, angle in rots:
            qw = Quaternion(Vector(axis), angle) @ qw
        off = off + (centre - qw @ centre)
        ql = Quaternion(to_local(Vector(qw.axis)), qw.angle) if abs(qw.angle) > 1e-9 else Quaternion()

        # The other bones: the borrowed pose in the air, easing back to Idle's after the landing.
        if borrow is not None and f < L:
            wb = 1.0 if f <= land else 1.0 - smooth((f - land) / ((L - land) * 0.75))
            src = borrow[min(f, land)]
        else:
            wb, src = 0.0, None

        for b in rig.pose.bones:
            loc, rot, scl = idle[b.name]
            if b.parent is None:
                b.location = loc + to_local(off)
                b.rotation_quaternion = ql @ rot
                b.scale = Vector((scl.x * sxy, scl.y * sxy, scl.z * sz))
            else:
                if src is not None and wb > 0:
                    r = rot.slerp(src[b.name][1], wb)
                    r.make_compatible(rot)
                    b.rotation_quaternion = r
                else:
                    b.rotation_quaternion = rot
                b.location = loc
                b.scale = scl
            for path in ("location", "rotation_quaternion", "scale"):
                b.keyframe_insert(path, frame=f, group=b.name)

    act.pose_markers.new("land").frame = land
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, L

    rig.animation_data.action = bpy.data.actions["Idle"]
    bpy.ops.wm.save_mainfile()

    # The rig and its meshes, as the unit's own export takes them; only its Arrive is used.
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for o in rig.children_recursive:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, use_selection=True, export_apply=True, export_format="GLB",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                              export_def_bones=False, export_skins=True, export_frame_range=False)

    if sheet:
        render_sheet(rig, act, h, lo, L, land, sheet)


def render_sheet(rig, act, h, lo, L, land, sheet):
    """Six frames of the Arrive, from the front and a little to the side, in Workbench."""
    scene = bpy.context.scene
    rig.animation_data.action = act
    cam_data = bpy.data.cameras.new("ArriveCam")
    cam = bpy.data.objects.new("ArriveCam", cam_data)
    scene.collection.objects.link(cam)
    reach = max(h * 4.2, 2.6)
    a = math.radians(35)
    target = Vector((0.0, h * 0.9, lo + h * 1.3))
    cam.location = target + Vector((math.sin(a) * reach, -math.cos(a) * reach * 1.15, h * 0.6))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 30
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "RANDOM"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 300, 340
    scene.render.film_transparent = False
    frames = sorted({0, land // 2, max(0, land - 3), min(L, land + 2), min(L, land + 8), L})
    base = os.path.splitext(sheet)[0]
    for i, f in enumerate(frames):
        scene.frame_set(f)
        scene.render.filepath = "%s_%02d_f%d.png" % (base, i, f)
        bpy.ops.render.render(write_still=True)
    print("SHEETFRAMES", frames)


main()
