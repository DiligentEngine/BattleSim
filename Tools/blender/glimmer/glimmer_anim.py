"""glimmer_anim.py: Glimmer's clips, keyed on Glimmer.blend's rig, then the glTF export and a
key-pose contact sheet. 30 fps; it faces -Y. The body pivots at the hips (lean < 0 rears up), the
front legs ride on it, the back legs on the root; a leg's swing > 0 is forward.
Run: blender -b Glimmer.blend -P glimmer_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Glimmer_Rig"]
D = math.radians
LEGS = ("FL", "FR", "BL", "BR")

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
    d = dict(root_fwd=0.0, sink=0.0, up=0.0, fwd=0.0, lean=0.0, roll=0.0, yaw=0.0,
             head_pitch=0.0, head_roll=0.0, head_yaw=0.0, ears=0.0, ear_flick=0.0,
             tail_yaw=0.0, tail_pitch=0.0, FL=0.0, FR=0.0, BL=0.0, BR=0.0)
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = lvec("root", (0, -p["root_fwd"], -p["sink"]))
    pb["body"].location = lvec("body", (0, -p["fwd"], p["up"]))
    # lean: + tips the front down (toward -Y), - rears up, about the hips
    pb["body"].rotation_quaternion = lrot("body", p["lean"], p["roll"], p["yaw"])
    pb["head"].rotation_quaternion = lrot("head", p["head_pitch"], p["head_roll"], p["head_yaw"])
    for s, sx in (("L", 1), ("R", -1)):
        pb["ear." + s].rotation_quaternion = lrot("ear." + s, 0.0, sx * (p["ears"] + (p["ear_flick"] if s == "L" else 0.0)))
    pb["tail"].rotation_quaternion = lrot("tail", p["tail_pitch"], 0.0, p["tail_yaw"])
    for k in LEGS:
        pb["leg." + k].rotation_quaternion = lrot("leg." + k, -p[k])   # a hanging leg: -pitch swings the hoof forward
    for b in pb:
        for path in ("location", "rotation_quaternion"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)

# ---------------- clips ----------------
def idle(t):
    flick = K([(0, 0), (60, 0), (63, D(-25)), (66, 0), (69, D(-18)), (72, 0), (96, 0)], t)
    return P(up=wave(t, 48, 0.006), head_pitch=wave(t, 48, D(3), 12), head_roll=wave(t, 96, D(4)),
             ear_flick=flick, ears=wave(t, 48, D(4)), tail_yaw=wave(t, 24, D(20)), lean=wave(t, 48, D(1.5)))

def take_hit(t):
    return P(fwd=K([(0, 0), (3, -0.06), (10, -0.03), (24, 0)], t),
             lean=K([(0, 0), (3, D(-12)), (10, D(4)), (24, 0)], t),
             roll=K([(0, 0), (3, D(-6)), (10, D(3)), (24, 0)], t),
             head_pitch=K([(0, 0), (3, D(-22)), (10, D(8)), (24, 0)], t),
             ears=K([(0, 0), (3, D(-35)), (12, D(-10)), (24, 0)], t),
             FL=K([(0, 0), (3, D(15)), (12, 0), (24, 0)], t), FR=K([(0, 0), (3, D(15)), (12, 0), (24, 0)], t),
             tail_pitch=K([(0, 0), (4, D(-30)), (14, 0), (24, 0)], t))

def star_kick(t):
    # Rears up, forelegs drawn up, and strikes down with both hooves: lands at 12.
    return P(lean=K([(0, 0), (7, D(-34)), (12, D(8)), (16, D(4)), (28, 0)], t),
             fwd=K([(0, 0), (7, -0.02), (12, 0.06), (28, 0)], t),
             FL=K([(0, 0), (7, D(70)), (12, D(-10)), (16, D(-5)), (28, 0)], t),
             FR=K([(0, 0), (7, D(80)), (12, D(-5)), (16, D(-5)), (28, 0)], t),
             BL=K([(0, 0), (7, D(-8)), (12, D(6)), (28, 0)], t), BR=K([(0, 0), (7, D(-8)), (12, D(6)), (28, 0)], t),
             head_pitch=K([(0, 0), (7, D(20)), (12, D(10)), (28, 0)], t),
             ears=K([(0, 0), (7, D(-20)), (12, D(15)), (28, 0)], t),
             tail_pitch=K([(0, 0), (7, D(25)), (12, D(-10)), (28, 0)], t))

def blessing(t):
    # Bows its head, then lifts it high, antlers raised to the sky: the blessing takes hold at 16.
    return P(head_pitch=K([(0, 0), (8, D(25)), (16, D(-35)), (26, D(-25)), (34, 0)], t),
             lean=K([(0, 0), (8, D(5)), (16, D(-12)), (26, D(-8)), (34, 0)], t),
             up=K([(0, 0), (16, 0.02), (26, 0.015), (34, 0)], t),
             ears=K([(0, 0), (8, D(-15)), (16, D(25)), (26, D(20)), (34, 0)], t),
             FL=K([(0, 0), (16, D(10)), (34, 0)], t),
             tail_yaw=wave(t, 12, D(25)) * K([(0, 0), (16, 1), (34, 0)], t))

def starfall(t):
    # Rears up high, then stamps down: the stars land on every enemy at 18.
    return P(lean=K([(0, 0), (12, D(-45)), (16, D(-40)), (18, D(6)), (22, D(2)), (34, 0)], t),
             sink=K([(0, 0), (18, 0.0), (19, 0.03), (24, 0), (34, 0)], t),
             FL=K([(0, 0), (12, D(60)), (16, D(70)), (18, D(-8)), (34, 0)], t),
             FR=K([(0, 0), (12, D(50)), (16, D(60)), (18, D(-8)), (34, 0)], t),
             BL=K([(0, 0), (12, D(-12)), (18, D(5)), (34, 0)], t), BR=K([(0, 0), (12, D(-12)), (18, D(5)), (34, 0)], t),
             head_pitch=K([(0, 0), (12, D(22)), (16, D(20)), (18, D(12)), (26, D(4)), (34, 0)], t),
             ears=K([(0, 0), (12, D(25)), (18, D(-20)), (34, 0)], t),
             tail_pitch=K([(0, 0), (12, D(30)), (18, D(-15)), (34, 0)], t))

def die(t):
    # Legs give way, it folds down and rolls onto its side: down at 20.
    return P(sink=K([(0, 0), (6, -0.01), (20, 0.13), (24, 0.12), (54, 0.13)], t),
             roll=K([(0, 0), (8, D(5)), (20, D(-14)), (24, D(-10)), (54, D(-12))], t),
             lean=K([(0, 0), (10, D(14)), (20, D(6)), (54, D(6))], t),
             FL=K([(0, 0), (20, D(-80)), (54, D(-85))], t), FR=K([(0, 0), (20, D(-75)), (54, D(-80))], t),
             BL=K([(0, 0), (20, D(80)), (54, D(85))], t), BR=K([(0, 0), (20, D(75)), (54, D(80))], t),
             head_pitch=K([(0, 0), (8, D(-15)), (20, D(45)), (24, D(38)), (54, D(42))], t),
             head_roll=K([(0, 0), (20, D(-20)), (54, D(-24))], t),
             ears=K([(0, 0), (20, D(-30)), (54, D(-35))], t), tail_pitch=K([(0, 0), (20, D(-25)), (54, D(-30))], t))

def celebrate(t):
    c = t % 20
    hop = K([(0, 0), (4, -0.01), (10, 0.12), (16, 0), (20, 0)], c)
    up = max(0, hop) / 0.12
    return P(sink=-hop, lean=D(-12) * up, FL=D(35) * up, FR=D(35) * up, BL=D(-25) * up, BR=D(-25) * up,
             head_pitch=D(-20) * up + wave(t, 20, D(6)), ears=D(25) * up, tail_yaw=wave(t, 10, D(30)))

def trot(t):
    # Diagonal pairs: the left fore with the right hind, a little bob on each beat.
    ph = 2 * math.pi * t / 24
    a = math.sin(ph) * D(28)
    return dict(FL=a, BR=a, FR=-a, BL=-a, up=abs(math.cos(ph)) * 0.015, lean=D(3) + wave(t, 12, D(2)),
                head_pitch=wave(t, 12, D(4)), tail_yaw=wave(t, 12, D(15)), ears=D(-8))

def move_forward(t): return P(**trot(t))
def move_forward_root(t): return P(root_fwd=0.3 * t / 24, **trot(t))

CLIPS = [
    ("Idle", 96, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 18)]),
    ("StarKick", 28, star_kick, [("windup", 7), ("hit", 12), ("recovered", 22)]),
    ("Blessing", 34, blessing, [("windup", 8), ("shell", 16), ("recovered", 30)]),
    ("Starfall", 34, starfall, [("windup", 12), ("hit", 18), ("recovered", 30)]),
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
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Glimmer.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

scene = bpy.context.scene; cam = scene.camera
a = math.radians(60); d = 4.0
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.7); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = [("StarKick", 7), ("StarKick", 12), ("Blessing", 16), ("Starfall", 12), ("Starfall", 18), ("Die", 40), ("Celebrate", 10), ("MoveForward", 6)]
for clip, f in KEYS:
    RIG.animation_data.action = bpy.data.actions[clip]
    scene.frame_set(f)
    scene.render.filepath = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f))
    bpy.ops.render.render(write_still=True)
print("GLIMMER anim done")
