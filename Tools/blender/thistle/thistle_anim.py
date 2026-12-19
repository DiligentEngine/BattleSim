"""thistle_anim.py: Thistle's clips, keyed on Thistle.blend's rig, then the glTF export and a
key-pose contact sheet. 30 fps; it faces -Y. The body bone carries the ball (tip > 0 pitches the
face down and forward; a full turn is a roll), the quills bristle (bristle > 1 scales them out),
the feet hang on the root.
Run: blender -b Thistle.blend -P thistle_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Thistle_Rig"]
D = math.radians

def K(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if t <= f1:
            u = (t - f0) / (f1 - f0); u = 0.5 - 0.5 * math.cos(math.pi * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]

def rest3(n): return RIG.data.bones[n].matrix_local.to_3x3()
def lvec(n, v): return rest3(n).inverted() @ Vector(v)
def lrot(n, pitch=0.0, roll=0.0, yaw=0.0):
    """World axes: pitch about X, roll about -Y, yaw about Z."""
    q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, -1, 0), roll)
    r = rest3(n); return (r.inverted() @ q.to_matrix() @ r).to_quaternion()

def P(**kw):
    d = dict(fwd=0.0, up=0.0, tip=0.0, roll=0.0, yaw=0.0, squash=1.0, bristle=1.0, flower=0.0, flower_side=0.0,
             arms=0.0, step=0.0, feet_up=0.0)
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = (0, 0, 0)
    pb["body"].location = lvec("body", (0, -p["fwd"], p["up"]))
    # tip about the ball's middle (not its bottom, where the bone starts): offset to keep it put
    q = Quaternion((0, 0, 1), p["yaw"]) @ Quaternion((1, 0, 0), p["tip"]) @ Quaternion((0, -1, 0), p["roll"])
    r = rest3("body")
    pb["body"].rotation_quaternion = (r.inverted() @ q.to_matrix() @ r).to_quaternion()
    mid = Vector((0, 0, 0.26))     # the ball's middle above the bone's head
    pb["body"].location = pb["body"].location + lvec("body", tuple(mid - q @ mid))
    pb["body"].scale = (1.0 / math.sqrt(p["squash"]), p["squash"], 1.0 / math.sqrt(p["squash"]))
    pb["quills"].scale = (p["bristle"],) * 3
    pb["flower"].rotation_quaternion = lrot("flower", p["flower"], p["flower_side"], 0.0)
    for s, sx in (("L", 1), ("R", -1)):
        pb["arm." + s].rotation_quaternion = lrot("arm." + s, -p["arms"], 0.0, 0.0)
        st = p["step"] * (1 if s == "L" else -1)
        pb["foot." + s].location = lvec("foot." + s, (0, -0.05 * st, max(0.0, st) * 0.03 + p["feet_up"]))
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)

def idle(t):
    return P(squash=1.0 + wave(t, 48, 0.02), flower=wave(t, 48, D(8), 6), flower_side=wave(t, 96, D(10)),
             tip=wave(t, 96, D(3)), bristle=1.0 + max(0.0, wave(t, 96, 0.06)), arms=wave(t, 48, D(8)))

def take_hit(t):
    return P(fwd=K([(0, 0), (3, -0.07), (12, -0.03), (24, 0)], t), tip=K([(0, 0), (3, D(-14)), (12, D(4)), (24, 0)], t),
             squash=K([(0, 1), (3, 0.86), (9, 1.06), (18, 1)], t), bristle=K([(0, 1), (3, 1.18), (14, 1.0)], t),
             flower=K([(0, 0), (4, D(-25)), (10, D(15)), (24, 0)], t), arms=K([(0, 0), (3, D(40)), (18, 0)], t))

def roll(t):
    # Tucks in, rolls a full turn forward into the foe (the hit at 14), and pops back up.
    return P(tip=K([(0, 0), (6, D(30)), (14, D(270)), (18, D(360)), (28, D(360))], t),
             fwd=K([(0, 0), (6, -0.02), (14, 0.14), (18, 0.1), (28, 0)], t),
             up=K([(0, 0), (6, 0), (10, 0.06), (14, 0.02), (18, 0), (28, 0)], t),
             squash=K([(0, 1), (6, 0.88), (14, 0.92), (18, 1.05), (24, 1)], t),
             bristle=K([(0, 1), (8, 1.15), (16, 1.15), (24, 1)], t), arms=K([(0, 0), (6, D(60)), (18, D(60)), (24, 0)], t),
             feet_up=K([(0, 0), (6, 0.08), (18, 0.08), (24, 0)], t))

def curl_up(t):
    # Tucks its face down into a tight ball, quills bristling out: braced at 16, then peeks out.
    return P(tip=K([(0, 0), (8, D(55)), (16, D(65)), (26, D(60)), (34, 0)], t),
             squash=K([(0, 1), (8, 0.85), (16, 0.9), (26, 0.9), (34, 1)], t),
             bristle=K([(0, 1), (12, 1.0), (16, 1.3), (20, 1.22), (28, 1.2), (34, 1)], t),
             arms=K([(0, 0), (8, D(70)), (28, D(70)), (34, 0)], t), feet_up=K([(0, 0), (8, 0.05), (28, 0.05), (34, 0)], t),
             flower=K([(0, 0), (16, D(-15)), (34, 0)], t))

def quill_burst(t):
    # Draws in small, then bursts big, every quill flung out: the burst at 18.
    return P(squash=K([(0, 1), (12, 0.82), (18, 1.12), (24, 1.0)], t),
             bristle=K([(0, 1), (12, 0.85), (18, 1.32), (22, 1.22), (32, 1)], t),
             up=K([(0, 0), (12, -0.02), (18, 0.08), (22, 0.04), (28, 0)], t),
             tip=K([(0, 0), (12, D(15)), (18, D(-10)), (30, 0)], t),
             arms=K([(0, 0), (12, D(50)), (18, D(-40)), (30, 0)], t),
             flower=K([(0, 0), (12, D(10)), (18, D(-20)), (26, D(10)), (34, 0)], t))

def die(t):
    # Topples over onto its back, feet up, dizzy: down at 20.
    return P(tip=K([(0, 0), (6, D(10)), (20, D(-110)), (24, D(-100)), (54, D(-105))], t),
             fwd=K([(0, 0), (20, -0.1), (54, -0.1)], t), up=K([(0, 0), (8, 0.04), (20, 0.0), (54, 0)], t),
             squash=K([(0, 1), (20, 0.9), (26, 1.0), (54, 1.0)], t), bristle=K([(0, 1), (20, 0.85), (54, 0.85)], t),
             roll=K([(0, 0), (20, D(15)), (54, D(10))], t), arms=K([(0, 0), (20, D(-60)), (54, D(-50))], t),
             flower=K([(0, 0), (20, D(30)), (26, D(-15)), (54, D(10))], t), feet_up=K([(0, 0), (20, 0.0), (54, 0.0)], t))

def celebrate(t):
    c = t % 20
    hop = K([(0, 0), (4, -0.01), (10, 0.12), (16, 0), (20, 0)], c)
    k = max(0.0, hop) / 0.12
    return P(up=hop, squash=K([(0, 1), (4, 0.88), (10, 1.1), (16, 0.92), (20, 1)], c), bristle=1.0 + 0.2 * k,
             arms=D(-70) * k, flower=wave(t, 10, D(20)), feet_up=0.04 * k)

def walk(t):
    ph = 2 * math.pi * t / 24
    return dict(step=math.sin(ph), up=abs(math.cos(ph)) * 0.02, roll=wave(t, 24, D(6)), tip=D(4),
                flower=wave(t, 12, D(10)), arms=wave(t, 24, D(25)))

def move_forward(t): return P(**walk(t))
def move_forward_root(t):
    p = P(**walk(t)); p["fwd"] = 0.3 * t / 24; return p

CLIPS = [
    ("Idle", 96, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 18)]),
    ("Roll", 28, roll, [("windup", 6), ("hit", 14), ("recovered", 22)]),
    ("CurlUp", 34, curl_up, [("windup", 8), ("shell", 16), ("recovered", 30)]),
    ("QuillBurst", 34, quill_burst, [("windup", 12), ("hit", 18), ("recovered", 30)]),
    ("Die", 54, die, [("hit_ground", 20), ("settled", 36)]),
    ("Celebrate", 40, celebrate, [("jump", 4), ("land", 16)]),
    ("MoveForward", 24, move_forward, [("foot_left", 0), ("foot_right", 12)]),
    ("MoveForwardRoot", 24, move_forward_root, [("foot_left", 0), ("foot_right", 12)]),
]

RIG.animation_data_create()
for name, length, fn, events in CLIPS:
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    RIG.animation_data.action = act
    for f in range(length + 1): apply(fn(f), f)
    for n, f in events: act.pose_markers.new(n).frame = f
    act.use_frame_range = True; act.frame_start, act.frame_end = 0, length
RIG.animation_data.action = bpy.data.actions["Idle"]
bpy.ops.wm.save_mainfile()

bpy.ops.object.select_all(action="DESELECT")
RIG.select_set(True)
for o in RIG.children: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Thistle.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

scene = bpy.context.scene; cam = scene.camera
a = math.radians(55); d = 3.4
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.55); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = [("Roll", 6), ("Roll", 12), ("CurlUp", 16), ("QuillBurst", 12), ("QuillBurst", 18), ("Die", 40), ("Celebrate", 10), ("MoveForward", 6)]
for clip, f in KEYS:
    RIG.animation_data.action = bpy.data.actions[clip]
    scene.frame_set(f)
    scene.render.filepath = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f))
    bpy.ops.render.render(write_still=True)
print("THISTLE anim done")
