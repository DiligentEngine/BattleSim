"""bat_anim.py: the Bat's clips, keyed on Bat.blend's rig, then the glTF export and a key-pose contact
sheet. 30 fps; it faces -Y. Run: blender -b Bat.blend -P bat_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Bat_Rig"]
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
    """World axes: pitch about X (+ leans forward, toward -Y), roll about -Y, yaw about Z."""
    q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, -1, 0), roll)
    r = rest3(n); return (r.inverted() @ q.to_matrix() @ r).to_quaternion()

def P(**kw):
    d = dict(root_fwd=0.0, up=0.0, fwd=0.0, side=0.0, lean=0.0, roll=0.0, yaw=0.0, squash=1.0,
             flap=0.0, flapL=None, flapR=None, fold=0.0, tip=0.0, ears=0.0, feet=0.0)
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = lvec("root", (0, -p["root_fwd"], 0))
    pb["body"].location = lvec("body", (p["side"], -p["fwd"], p["up"]))
    pb["body"].rotation_quaternion = lrot("body", p["lean"], p["roll"], p["yaw"])
    sq = p["squash"]
    pb["body"].scale = (1.0 / sq ** 0.5, sq, 1.0 / sq ** 0.5)  # the body bone points up: its Y is height
    for s, sx in (("L", 1), ("R", -1)):
        flap = p["flap" + s] if p["flap" + s] is not None else p["flap"]
        # flap: + raises the wing; fold: + sweeps it back and in; tip: + bends the tip down
        pb["wing." + s].rotation_quaternion = lrot("wing." + s, 0.0, sx * flap, sx * p["fold"])
        pb["wingtip." + s].rotation_quaternion = lrot("wingtip." + s, 0.0, -sx * p["tip"], sx * p["fold"] * 0.8)
        pb["ear." + s].rotation_quaternion = lrot("ear." + s, p["ears"], 0.0)
        pb["foot." + s].rotation_quaternion = lrot("foot." + s, p["feet"], 0.0)
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)

def flapping(t, period=10, amp=D(38), bias=D(6)):
    """A hover's wingbeat: the wings beat about `bias`, the tips trail, the body rises on the down stroke."""
    return dict(flap=bias + wave(t, period, amp), tip=wave(t, period, D(18), -period * 0.2),
                up=wave(t, period, 0.018, -period * 0.25))

# ---------------- clips ----------------
def idle(t):
    w = flapping(t)
    return P(lean=D(4) + wave(t, 40, D(2)), ears=wave(t, 40, D(4)), feet=wave(t, 20, D(8)), **w)

def take_hit(t):
    w = flapping(t, 8)
    return P(fwd=K([(0, 0), (3, -0.12), (9, -0.08), (18, 0), (24, 0)], t),
             up=w["up"] + K([(0, 0), (3, 0.06), (10, -0.03), (24, 0)], t),
             lean=K([(0, 0), (3, D(-24)), (10, D(8)), (24, D(4))], t),
             roll=K([(0, 0), (3, D(10)), (10, D(-4)), (24, 0)], t),
             squash=K([(0, 1), (2, 0.86), (6, 1.08), (12, 1), (24, 1)], t),
             flap=K([(0, 0), (3, D(55)), (8, D(-20)), (14, D(20)), (24, D(6))], t), tip=w["tip"],
             ears=K([(0, 0), (3, D(-25)), (10, D(10)), (24, 0)], t))

def swoop(t):
    # Wings raised high, then a dive on the target (hit at 12), then a beat back up.
    fl = K([(0, D(6)), (6, D(70)), (10, D(-40)), (12, D(-45)), (16, D(30)), (20, D(-20)), (24, D(25)), (30, D(6))], t)
    return P(up=K([(0, 0), (6, 0.12), (10, -0.06), (12, -0.12), (18, 0.02), (30, 0)], t),
             fwd=K([(0, 0), (6, -0.05), (10, 0.28), (12, 0.34), (18, 0.12), (30, 0)], t),
             lean=K([(0, D(4)), (6, D(-14)), (10, D(38)), (12, D(42)), (18, D(10)), (30, D(4))], t),
             flap=fl, tip=K([(0, 0), (6, D(-20)), (10, D(25)), (14, D(10)), (30, 0)], t),
             fold=K([(0, 0), (6, 0), (9, D(20)), (12, D(25)), (16, 0), (30, 0)], t),
             ears=K([(0, 0), (8, D(-30)), (12, D(-35)), (18, 0), (30, 0)], t),
             squash=K([(0, 1), (12, 0.9), (15, 1.05), (20, 1), (30, 1)], t))

def screech(t):
    # It rears back, wings spread wide and trembling, then screeches forward (hit at 14), shaking.
    shake = wave(t, 2, D(3)) if 13 <= t <= 26 else 0.0
    w = flapping(t, 8, D(14), D(20))
    return P(up=w["up"] + K([(0, 0), (8, 0.06), (14, 0.0), (26, 0.0), (36, 0)], t),
             fwd=K([(0, 0), (8, 0.06), (14, -0.08), (26, -0.06), (36, 0)], t),
             lean=K([(0, D(4)), (8, D(-18)), (14, D(16)), (26, D(14)), (36, D(4))], t),
             roll=shake, squash=K([(0, 1), (8, 1.08), (14, 0.88), (18, 1.04), (26, 1.0), (36, 1)], t),
             flap=w["flap"] + K([(0, 0), (8, D(40)), (14, D(10)), (26, D(10)), (36, 0)], t), tip=w["tip"],
             ears=K([(0, 0), (8, D(-20)), (14, D(30)), (26, D(30)), (36, 0)], t))

def drain(t):
    # Clamps on with a bite (hit at 12) and holds, wings wrapped round, drinking; lets go and backs off.
    fl = K([(0, D(6)), (6, D(50)), (11, D(-30)), (14, D(-55)), (26, D(-55)), (30, D(20)), (36, D(6))], t)
    return P(up=K([(0, 0), (6, 0.08), (11, -0.06), (26, -0.06), (32, 0.02), (36, 0)], t),
             fwd=K([(0, 0), (6, -0.04), (11, 0.3), (26, 0.3), (32, 0.06), (36, 0)], t),
             lean=K([(0, D(4)), (6, D(-10)), (11, D(30)), (14, D(26)), (26, D(26)), (32, D(0)), (36, D(4))], t),
             flap=fl, fold=K([(0, 0), (11, D(20)), (14, D(40)), (26, D(40)), (30, 0), (36, 0)], t),
             tip=K([(0, 0), (11, D(20)), (14, D(50)), (26, D(50)), (30, 0)], t),
             squash=K([(0, 1), (14, 1.0)] + [(16 + 2 * k, 1.0 + 0.05 * (k % 2)) for k in range(6)] + [(28, 1.0), (36, 1)], t),
             ears=K([(0, 0), (11, D(-30)), (26, D(-30)), (32, 0), (36, 0)], t))

def die(t):
    # Struck: a jolt, then it drops onto its back (hit_ground at 16), bounces once, and lies there
    # face up, wings splayed flat on the ground, feet in the air.
    fl = K([(0, D(6)), (4, D(60)), (10, D(40)), (16, D(0)), (54, D(0))], t)
    return P(up=K([(0, 0), (4, 0.06), (16, -0.36), (20, -0.29), (24, -0.36), (54, -0.36)], t),
             lean=K([(0, D(4)), (4, D(-20)), (16, D(-80)), (24, D(-86)), (54, D(-86))], t),
             roll=K([(0, 0), (8, D(14)), (16, D(8)), (54, D(8))], t),
             squash=K([(0, 1), (16, 0.8), (19, 1.05), (24, 0.92), (30, 0.95), (54, 0.95)], t),
             flap=fl, fold=K([(0, 0), (6, D(25)), (16, D(5)), (54, D(5))], t),
             tip=K([(0, 0), (8, D(30)), (16, D(-6)), (54, D(-6))], t),
             ears=K([(0, 0), (16, D(-20)), (24, D(-14)), (54, D(-14))], t),
             feet=K([(0, 0), (16, D(-50)), (24, D(-35)), (54, D(-40))], t))

def celebrate(t):
    # Loops up and round in a happy flip (the clip loops every 40).
    w = flapping(t, 8, D(44), D(10))
    spin = K([(0, 0), (10, 0), (22, 2 * math.pi), (40, 2 * math.pi)], t)
    return P(up=w["up"] + K([(0, 0), (10, 0.0), (16, 0.22), (22, 0.04), (28, 0.0), (40, 0)], t),
             lean=D(4) - spin, flap=w["flap"], tip=w["tip"],
             ears=wave(t, 10, D(14)), feet=wave(t, 10, D(20)), squash=K([(0, 1), (8, 0.88), (12, 1.08), (26, 0.92), (30, 1.0), (40, 1)], t))

def fly(t):
    w = flapping(t, 8, D(42), D(8))
    return dict(lean=D(16), **w, ears=D(-10), feet=D(-25))

def move_forward(t): return P(**fly(t))
def move_forward_root(t): return P(root_fwd=0.5 * t / 24, **fly(t))

CLIPS = [
    ("Idle", 40, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 16)]),
    ("Swoop", 30, swoop, [("windup", 6), ("hit", 12), ("recovered", 24)]),
    ("Screech", 36, screech, [("windup", 8), ("hit", 14), ("recovered", 30)]),
    ("Drain", 36, drain, [("windup", 6), ("hit", 12), ("recovered", 32)]),
    ("Die", 54, die, [("hit_ground", 16), ("settled", 34)]),
    ("Celebrate", 40, celebrate, [("jump", 10), ("land", 28)]),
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
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Bat.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

scene = bpy.context.scene; cam = scene.camera
a = math.radians(30); d = 4.4
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.8); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = {"Idle": [0, 5], "TakeHit": [3, 9], "Swoop": [6, 12], "Screech": [8, 16], "Drain": [6, 18],
        "Die": [10, 40], "Celebrate": [12, 18], "MoveForward": [2, 6]}
shots = []
for clip, frames in KEYS.items():
    RIG.animation_data.action = bpy.data.actions[clip]
    for f in frames:
        scene.frame_set(f)
        path = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f)); scene.render.filepath = path
        bpy.ops.render.render(write_still=True); shots.append(path)
print("BAT anim done", len(shots))
