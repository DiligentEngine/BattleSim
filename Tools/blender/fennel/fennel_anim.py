"""fennel_anim.py: Fennel's clips, keyed on Fennel.blend's rig, then the glTF export and a key-pose
contact sheet. 30 fps; it faces -Y. Run: blender -b Fennel.blend -P fennel_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Fennel_Rig"]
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
             head_pitch=0.0, head_roll=0.0, head_yaw=0.0, ears=0.0, ear_roll=0.0, sprout=0.0,
             tail_yaw=0.0, tail_pitch=0.0, leaf_yaw=0.0, leaf_pitch=0.0, leaf_roll=0.0, leaf_scale=1.0,
             pawL=(0, 0, 0), pawR=(0, 0, 0), paw_pitch=(0.0, 0.0), footL=(0, 0, 0), footR=(0, 0, 0))
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = lvec("root", (0, -p["root_fwd"], 0))
    pb["body"].location = lvec("body", (p["side"], -p["fwd"], p["up"]))
    pb["body"].rotation_quaternion = lrot("body", p["lean"], p["roll"], p["yaw"])
    sq = p["squash"]; pb["body"].scale = (1.0 / sq ** 0.5, sq, 1.0 / sq ** 0.5)
    pb["head"].rotation_quaternion = lrot("head", p["head_pitch"], p["head_roll"], p["head_yaw"])
    for s, sx in (("L", 1), ("R", -1)):
        pb["ear." + s].rotation_quaternion = lrot("ear." + s, p["ears"], sx * p["ear_roll"])
        x, y, z = p["paw" + s]; pb["paw." + s].location = lvec("paw." + s, (x, -y, z))
        pb["paw." + s].rotation_quaternion = lrot("paw." + s, -p["paw_pitch"][0 if s == "L" else 1])
        x, y, z = p["foot" + s]; pb["foot." + s].location = lvec("foot." + s, (x, -y, z))
    pb["sprout"].rotation_quaternion = lrot("sprout", 0.0, p["sprout"])
    pb["tail"].rotation_quaternion = lrot("tail", p["tail_pitch"], 0.0, p["tail_yaw"])
    pb["leaf"].rotation_quaternion = lrot("leaf", p["leaf_pitch"], p["leaf_roll"], p["leaf_yaw"])
    pb["leaf"].scale = (p["leaf_scale"],) * 3
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)

# ---------------- clips ----------------
def idle(t):
    return P(squash=1.0 + wave(t, 48, 0.02), head_roll=wave(t, 96, D(5)), head_pitch=wave(t, 48, D(2), 6),
             ears=wave(t, 48, D(4), 12), ear_roll=(D(10) if 30 <= t % 96 <= 34 else 0.0),
             sprout=wave(t, 48, D(10), 10), leaf_roll=wave(t, 48, D(8)), leaf_yaw=wave(t, 96, D(10)), tail_yaw=wave(t, 48, D(6), 8))

def take_hit(t):
    return P(fwd=K([(0, 0), (3, -0.08), (10, -0.05), (20, 0), (24, 0)], t),
             lean=K([(0, 0), (3, D(-14)), (10, D(5)), (24, 0)], t),
             roll=K([(0, 0), (3, D(-8)), (10, D(3)), (24, 0)], t),
             squash=K([(0, 1), (3, 0.88), (8, 1.05), (16, 1), (24, 1)], t),
             head_pitch=K([(0, 0), (3, D(-18)), (10, D(8)), (24, 0)], t),
             ears=K([(0, 0), (3, D(-35)), (12, D(-20)), (24, 0)], t),
             leaf_pitch=K([(0, 0), (4, D(25)), (10, D(-12)), (24, 0)], t),
             sprout=K([(0, 0), (4, D(-30)), (9, D(20)), (16, D(-8)), (24, 0)], t))

def leaf_swipe(t):
    # Turns its back a little, winding the leaf round, then spins and whips it into the target
    # (hit at 12), and turns back.
    return P(yaw=K([(0, 0), (7, D(-35)), (12, D(60)), (16, D(70)), (26, 0)], t),
             fwd=K([(0, 0), (7, -0.03), (12, 0.12), (20, 0.04), (26, 0)], t),
             up=K([(0, 0), (8, 0.04), (12, 0.08), (16, 0), (26, 0)], t),
             lean=K([(0, 0), (7, D(-6)), (12, D(12)), (26, 0)], t),
             tail_yaw=K([(0, 0), (7, D(-30)), (12, D(55)), (16, D(60)), (26, 0)], t),
             leaf_yaw=K([(0, 0), (7, D(-20)), (12, D(40)), (16, D(30)), (26, 0)], t),
             leaf_pitch=K([(0, 0), (7, D(-20)), (12, D(45)), (18, D(20)), (26, 0)], t),
             head_yaw=K([(0, 0), (7, D(25)), (12, D(-35)), (16, D(-40)), (26, 0)], t),
             ears=K([(0, 0), (8, D(-15)), (12, D(-25)), (26, 0)], t),
             pawL=(0, 0, K([(0, 0), (8, 0.04), (12, 0), (26, 0)], t)), pawR=(0, 0, K([(0, 0), (8, 0.04), (12, 0), (26, 0)], t)))

def heal(t):
    # Rises onto its hind feet, paws up, and sweeps the leaf overhead: the healing takes at 16 (its
    # "shell", as the roster's support moves), and it settles back.
    rise = K([(0, 0), (8, 0.6), (14, 1.0), (24, 1.0), (32, 0)], t)
    return P(up=0.09 * rise + K([(0, 0), (16, 0.0), (18, 0.03), (22, 0.0), (36, 0)], t),
             lean=D(-10) * rise, squash=1.0 + 0.06 * rise,
             pawL=(0.0, 0.05 * rise, 0.14 * rise), pawR=(0.0, 0.05 * rise, 0.14 * rise), paw_pitch=(D(-110) * rise, D(-110) * rise),
             tail_pitch=K([(0, 0), (8, D(8)), (16, D(15)), (24, D(12)), (32, 0)], t),
             tail_yaw=K([(0, 0), (8, D(-10)), (16, D(-30)), (24, D(-20)), (32, 0)], t),
             leaf_pitch=K([(0, 0), (10, D(-6)), (16, D(-10)), (24, D(-8)), (32, 0)], t),
             leaf_roll=K([(0, 0), (10, D(30)), (16, D(38)), (20, D(28)), (24, D(40)), (32, 0)], t),
             leaf_scale=K([(0, 1.0), (10, 1.15), (16, 1.35), (24, 1.3), (32, 1.0)], t),
             head_pitch=K([(0, 0), (12, D(-18)), (24, D(-15)), (32, 0)], t),
             ears=K([(0, 0), (14, D(8)), (32, 0)], t), sprout=wave(t, 8, D(18)) if 14 <= t <= 26 else 0.0)

def pollen_puff(t):
    # Gathers itself, then shakes the leaf hard toward the enemies (the puff at 14), sneezing a
    # little itself.
    shake = wave(t, 3, D(18)) if 10 <= t <= 22 else 0.0
    return P(squash=K([(0, 1), (8, 0.9), (13, 1.08), (18, 1.0), (32, 1)], t),
             lean=K([(0, 0), (8, D(-8)), (14, D(10)), (22, D(8)), (32, 0)], t),
             fwd=K([(0, 0), (8, -0.03), (14, 0.04), (32, 0)], t),
             tail_pitch=K([(0, 0), (8, D(8)), (14, D(15)), (22, D(12)), (32, 0)], t),
             leaf_pitch=K([(0, 0), (8, D(-8)), (14, D(10)), (22, D(6)), (32, 0)], t),
             leaf_roll=K([(0, 0), (8, D(30)), (14, D(38)), (22, D(36)), (32, 0)], t) + shake, leaf_yaw=shake * 0.5,
             leaf_scale=K([(0, 1.0), (8, 1.15), (14, 1.25), (22, 1.2), (32, 1.0)], t),
             head_pitch=K([(0, 0), (8, D(-10)), (14, D(12)), (20, D(-6)), (24, D(10)), (32, 0)], t),
             ears=K([(0, 0), (14, D(-20)), (24, D(-10)), (32, 0)], t),
             sprout=K([(0, 0), (14, D(-25)), (18, D(25)), (22, D(-12)), (28, 0)], t))

def die(t):
    # Wobbles, sinks and curls up on its side, the leaf folding over it like a blanket; asleep
    # (hit_ground at 20).
    return P(up=K([(0, 0), (6, 0.02), (20, -0.08), (54, -0.08)], t),
             roll=K([(0, 0), (6, D(-6)), (12, D(8)), (20, D(78)), (24, D(72)), (28, D(76)), (54, D(76))], t),
             side=K([(0, 0), (20, 0.14), (54, 0.14)], t),
             squash=K([(0, 1), (20, 0.85), (24, 0.95), (54, 0.92)], t),
             head_pitch=K([(0, 0), (8, D(-12)), (20, D(25)), (54, D(30))], t),
             head_roll=K([(0, 0), (20, D(-15)), (54, D(-15))], t),
             ears=K([(0, 0), (20, D(-45)), (54, D(-50))], t),
             tail_yaw=K([(0, 0), (20, D(-50)), (54, D(-60))], t),
             leaf_pitch=K([(0, 0), (20, D(40)), (30, D(60)), (54, D(60))], t),
             leaf_roll=K([(0, 0), (24, D(-30)), (54, D(-30))], t),
             pawL=(0, K([(0, 0), (20, 0.04), (54, 0.04)], t), K([(0, 0), (20, 0.06), (54, 0.06)], t)),
             pawR=(0, K([(0, 0), (20, 0.04), (54, 0.04)], t), K([(0, 0), (20, 0.06), (54, 0.06)], t)),
             paw_pitch=(K([(0, 0), (20, D(-60)), (54, D(-60))], t), K([(0, 0), (20, D(-60)), (54, D(-60))], t)),
             sprout=K([(0, 0), (20, D(20)), (34, D(45)), (54, D(45))], t))

def celebrate(t):
    # Jumps for joy, paws up, the leaf waving (loops every 40).
    c = t % 20
    hop = K([(0, 0), (4, -0.02), (10, 0.18), (16, 0), (20, 0)], c)
    return P(up=hop, squash=K([(0, 1), (4, 0.88), (8, 1.1), (16, 0.9), (20, 1)], c),
             pawL=(0, 0.04, 0.12 * max(0, hop) / 0.18), pawR=(0, 0.04, 0.12 * max(0, hop) / 0.18),
             paw_pitch=(D(-100) * max(0, hop) / 0.18, D(-100) * max(0, hop) / 0.18),
             leaf_roll=wave(t, 20, D(25)), tail_yaw=wave(t, 20, D(20)), head_roll=wave(t, 40, D(10)),
             ears=wave(t, 20, D(10)), sprout=wave(t, 10, D(20)))

def hop(t):
    # A bounding hop: paws and feet together, the leaf trailing.
    p = t % 12
    air = K([(0, 0), (2, -0.01), (6, 0.09), (10, 0), (12, 0)], p)
    return dict(up=air, lean=K([(0, D(4)), (3, D(10)), (6, D(-4)), (10, D(8)), (12, D(4))], p),
                squash=K([(0, 1), (2, 0.9), (6, 1.06), (10, 0.92), (12, 1)], p),
                pawL=(0, K([(0, 0), (6, 0.04), (12, 0)], p), 0.02 * max(0, air) / 0.09), pawR=(0, K([(0, 0), (6, 0.04), (12, 0)], p), 0.02 * max(0, air) / 0.09),
                footL=(0, K([(0, 0), (6, -0.05), (12, 0)], p), 0), footR=(0, K([(0, 0), (6, -0.05), (12, 0)], p), 0),
                leaf_pitch=K([(0, D(10)), (6, D(-15)), (12, D(10))], p), ears=D(-10), sprout=wave(t, 12, D(15)))

def move_forward(t): return P(**hop(t))
def move_forward_root(t): return P(root_fwd=0.3 * t / 24, **hop(t))

CLIPS = [
    ("Idle", 96, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 18)]),
    ("LeafSwipe", 26, leaf_swipe, [("windup", 7), ("hit", 12), ("recovered", 22)]),
    ("Heal", 36, heal, [("windup", 8), ("shell", 16), ("recovered", 32)]),
    ("PollenPuff", 32, pollen_puff, [("windup", 8), ("hit", 14), ("recovered", 28)]),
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
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Fennel.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

scene = bpy.context.scene; cam = scene.camera
a = math.radians(30); d = 4.0
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.75); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = {"Heal": [16], "PollenPuff": [14]}
shots = []
for clip, frames in KEYS.items():
    RIG.animation_data.action = bpy.data.actions[clip]
    for f in frames:
        scene.frame_set(f)
        path = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f)); scene.render.filepath = path
        bpy.ops.render.render(write_still=True); shots.append(path)
print("FENNEL anim done", len(shots))
