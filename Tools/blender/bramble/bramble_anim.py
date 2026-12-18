"""bramble_anim.py: Bramble's clips, keyed on Bramble.blend's rig, then the glTF export and a key-pose
contact sheet. 30 fps; it faces -Y. Run: blender -b Bramble.blend -P bramble_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Bramble_Rig"]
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
    """World axes: pitch about X (+ leans forward, toward -Y), roll about -Y, yaw about Z."""
    q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, -1, 0), roll)
    r = rest3(n); return (r.inverted() @ q.to_matrix() @ r).to_quaternion()

def P(**kw):
    d = dict(root_fwd=0.0, up=0.0, fwd=0.0, side=0.0, lean=0.0, roll=0.0, yaw=0.0, squash=1.0,
             head_in=0.0, head_pitch=0.0, head_yaw=0.0, head_roll=0.0, tuck=0.0,
             cap_pitch=0.0, cap_roll=0.0, cap_squash=1.0,
             lift={l: 0.0 for l in LEGS}, swing={l: 0.0 for l in LEGS})
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = lvec("root", (0, -p["root_fwd"], 0))
    pb["body"].location = lvec("body", (p["side"], -p["fwd"], p["up"]))
    pb["body"].rotation_quaternion = lrot("body", p["lean"], p["roll"], p["yaw"])
    sq = p["squash"]
    pb["body"].scale = (1.0 / sq ** 0.5, sq, 1.0 / sq ** 0.5)
    # head_in 1: pulled right back into the shell (and shrunk, so nothing pokes out)
    hi = p["head_in"]
    pb["head"].location = lvec("head", (0, 0.3 * hi, -0.04 * hi))
    pb["head"].rotation_quaternion = lrot("head", p["head_pitch"], p["head_roll"], p["head_yaw"])
    pb["head"].scale = (1.0 - 0.55 * hi,) * 3
    pb["cap"].rotation_quaternion = lrot("cap", p["cap_pitch"], p["cap_roll"])
    cs = p["cap_squash"]; pb["cap"].scale = (1.0 / cs ** 0.5, cs, 1.0 / cs ** 0.5)
    tk = p["tuck"]
    for l in LEGS:
        x = 1 if l.endswith("L") else -1
        pb["leg." + l].location = lvec("leg." + l, (-0.08 * x * tk, -p["swing"][l], p["lift"][l] + 0.12 * tk))
        pb["leg." + l].scale = (1.0 - 0.6 * tk,) * 3
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)
def legs(v): return {l: v for l in LEGS}

# ---------------- clips ----------------
def idle(t):
    return P(squash=1.0 + wave(t, 60, 0.015), head_pitch=wave(t, 60, D(3), 10), head_yaw=wave(t, 120, D(6)),
             cap_roll=wave(t, 60, D(3), 5), cap_squash=1.0 + wave(t, 60, 0.03, 15), up=wave(t, 60, 0.004))

def take_hit(t):
    return P(fwd=K([(0, 0), (3, -0.08), (10, -0.05), (20, 0), (24, 0)], t),
             lean=K([(0, 0), (3, D(-8)), (10, D(3)), (24, 0)], t),
             roll=K([(0, 0), (3, D(5)), (9, D(-2)), (24, 0)], t),
             head_in=K([(0, 0), (3, 0.55), (12, 0.4), (20, 0), (24, 0)], t),
             head_pitch=K([(0, 0), (3, D(-15)), (12, D(5)), (24, 0)], t),
             cap_pitch=K([(0, 0), (4, D(-18)), (9, D(12)), (14, D(-5)), (24, 0)], t),
             cap_squash=K([(0, 1), (4, 0.85), (9, 1.1), (16, 1), (24, 1)], t),
             squash=K([(0, 1), (3, 0.92), (9, 1.03), (16, 1), (24, 1)], t))

def shell_bash(t):
    # Rears back, charges in head-down and rams with the shell's front (hit at 13), rocks back.
    return P(fwd=K([(0, 0), (7, -0.08), (12, 0.26), (14, 0.3), (20, 0.06), (30, 0)], t),
             up=K([(0, 0), (7, 0.03), (11, 0.08), (13, 0.0), (16, 0.02), (30, 0)], t),
             lean=K([(0, 0), (7, D(-14)), (12, D(18)), (14, D(20)), (20, D(-4)), (30, 0)], t),
             head_in=K([(0, 0), (7, 0.0), (11, 0.6), (17, 0.6), (24, 0.0), (30, 0)], t),
             head_pitch=K([(0, 0), (7, D(-12)), (12, D(20)), (24, 0)], t),
             cap_pitch=K([(0, 0), (7, D(-14)), (13, D(22)), (17, D(-10)), (22, D(5)), (30, 0)], t),
             cap_squash=K([(0, 1), (13, 0.82), (17, 1.12), (24, 1)], t),
             squash=K([(0, 1), (7, 1.05), (13, 0.88), (17, 1.04), (24, 1)], t),
             lift={"FL": K([(0, 0), (5, 0.05), (9, 0), (30, 0)], t), "FR": K([(0, 0), (7, 0.05), (11, 0), (30, 0)], t),
                   "BL": K([(0, 0), (8, 0.04), (12, 0), (30, 0)], t), "BR": K([(0, 0), (6, 0.04), (10, 0), (30, 0)], t)})

def guard(t):
    # Plants its feet wide, ducks its head half in and braces: the shell takes hold at 14.
    br = K([(0, 0), (8, 0.3), (14, 1.0), (26, 1.0), (34, 0)], t)
    return P(up=K([(0, 0), (6, 0.05), (14, -0.05), (26, -0.05), (34, 0)], t),
             squash=K([(0, 1), (6, 1.06), (14, 0.9), (18, 0.95), (26, 0.95), (34, 1)], t),
             head_in=0.5 * br, head_pitch=K([(0, 0), (6, D(-15)), (14, D(10)), (26, D(10)), (34, 0)], t),
             cap_squash=K([(0, 1), (6, 1.15), (14, 0.85), (18, 1.05), (26, 1), (34, 1)], t),
             cap_roll=K([(0, 0), (14, 0), (17, D(6)), (20, D(-4)), (24, 0)], t),
             swing=legs(0.0), lift=legs(K([(0, 0), (6, 0.04), (12, 0), (34, 0)], t)))

def spin_attack(t):
    # Pulls everything into the shell (by 8), spins twice round on the spot (the hit at 18, as
    # it whirls), and pops back out.
    tk = K([(0, 0), (8, 1.0), (28, 1.0), (34, 0)], t)
    return P(tuck=tk, head_in=tk, up=K([(0, 0), (6, 0.08), (10, 0.0), (28, 0.0), (32, 0.06), (36, 0)], t),
             yaw=K([(0, 0), (8, 0), (26, 4 * math.pi), (40, 4 * math.pi)], t),
             roll=wave(t, 6, D(4)) if 8 <= t <= 26 else 0.0,
             squash=K([(0, 1), (6, 1.06), (10, 0.92), (28, 0.95), (32, 1.06), (36, 1)], t),
             cap_squash=K([(0, 1), (8, 0.85), (26, 0.9), (32, 1.15), (36, 1)], t),
             cap_roll=K([(0, 0), (10, D(-12)), (26, D(-12)), (30, D(10)), (34, D(-4)), (40, 0)], t))

def die(t):
    # A stagger, then it pulls everything into its shell and the shell drops to the ground
    # (hit_ground at 18), rocks, tips forward and settles; the mushroom wilts over.
    tk = K([(0, 0), (8, 0.2), (16, 1.0), (54, 1.0)], t)
    return P(tuck=tk, head_in=tk,
             up=K([(0, 0), (6, 0.04), (12, 0.06), (18, -0.13), (22, -0.1), (26, -0.13), (54, -0.13)], t),
             lean=K([(0, 0), (4, D(-8)), (10, D(6)), (18, D(0)), (22, D(10)), (28, D(4)), (34, D(8)), (54, D(8))], t),
             roll=K([(0, 0), (6, D(6)), (12, D(-6)), (18, 0), (24, D(-5)), (30, D(3)), (36, 0), (54, 0)], t),
             squash=K([(0, 1), (18, 0.86), (22, 1.04), (28, 0.97), (54, 0.97)], t),
             cap_pitch=K([(0, 0), (18, D(10)), (24, D(-8)), (34, D(48)), (54, D(48))], t),
             cap_roll=K([(0, 0), (24, 0), (34, D(-12)), (54, D(-12))], t),
             cap_squash=K([(0, 1), (18, 0.8), (22, 1.1), (34, 0.82), (54, 0.82)], t))

def celebrate(t):
    # Happy little hops, its mushroom boinging (loops every 40).
    hop = lambda c: K([(0, 0), (4, -0.03), (9, 0.12), (14, 0), (17, -0.02), (20, 0)], c)
    c = t % 20
    return P(up=hop(c), squash=K([(0, 1), (4, 0.9), (9, 1.08), (14, 0.88), (18, 1.02), (20, 1)], c),
             cap_squash=K([(0, 1), (5, 1.15), (10, 0.85), (15, 1.2), (20, 1)], c),
             cap_roll=wave(t, 20, D(8)), head_pitch=wave(t, 20, D(-10)), head_yaw=wave(t, 40, D(15)),
             lean=wave(t, 20, D(4)), lift=legs(max(0.0, hop(c)) * 0.4))

def plod(t):
    p = t % 24
    def step(l):
        ph = 0 if l in ("FL", "BR") else 12
        u = (p + ph) % 24
        return (max(0.0, math.sin(2 * math.pi * u / 24)) * 0.06, 0.06 * math.cos(2 * math.pi * u / 24))
    return dict(up=0.01 * abs(math.sin(2 * math.pi * p / 12)), roll=D(3) * math.sin(2 * math.pi * p / 24),
                head_yaw=D(4) * math.sin(2 * math.pi * p / 24), head_pitch=D(-5),
                cap_roll=D(4) * math.sin(2 * math.pi * p / 24 + 1),
                lift={l: step(l)[0] for l in LEGS}, swing={l: step(l)[1] for l in LEGS})

def move_forward(t): return P(**plod(t))
def move_forward_root(t): return P(root_fwd=0.28 * t / 24, **plod(t))

CLIPS = [
    ("Idle", 60, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 18)]),
    ("ShellBash", 30, shell_bash, [("windup", 7), ("hit", 13), ("recovered", 26)]),
    ("Guard", 34, guard, [("windup", 6), ("shell", 14), ("recovered", 30)]),
    ("SpinAttack", 40, spin_attack, [("windup", 8), ("hit", 18), ("recovered", 36)]),
    ("Die", 54, die, [("hit_ground", 18), ("settled", 40)]),
    ("Celebrate", 40, celebrate, [("jump", 4), ("land", 14)]),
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
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Bramble.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

scene = bpy.context.scene; cam = scene.camera
a = math.radians(30); d = 4.0
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.75); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = {"Idle": [0], "TakeHit": [3], "ShellBash": [7, 13], "Guard": [14], "SpinAttack": [8, 14], "Die": [12, 40],
        "Celebrate": [9], "MoveForward": [6, 18]}
shots = []
for clip, frames in KEYS.items():
    RIG.animation_data.action = bpy.data.actions[clip]
    for f in frames:
        scene.frame_set(f)
        path = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f)); scene.render.filepath = path
        bpy.ops.render.render(write_still=True); shots.append(path)
print("BRAMBLE anim done", len(shots))
