"""ember_anim.py: Ember's clips, keyed on Ember.blend's rig, then the glTF export and a key-pose
contact sheet. 30 fps; it faces -Y. Run: blender -b Ember.blend -P ember_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Ember_Rig"]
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
             head_pitch=0.0, head_roll=0.0, head_yaw=0.0, head_scale=1.0,
             armL=0.0, armR=0.0, armL_out=0.0, armR_out=0.0,
             tail_yaw=0.0, tail_pitch=0.0, tip_pitch=0.0, tip_yaw=0.0, footL=(0, 0, 0), footR=(0, 0, 0))
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = lvec("root", (0, -p["root_fwd"], 0))
    pb["body"].location = lvec("body", (p["side"], -p["fwd"], p["up"]))
    pb["body"].rotation_quaternion = lrot("body", p["lean"], p["roll"], p["yaw"])
    sq = p["squash"]; pb["body"].scale = (1.0 / sq ** 0.5, sq, 1.0 / sq ** 0.5)
    pb["head"].rotation_quaternion = lrot("head", p["head_pitch"], p["head_roll"], p["head_yaw"])
    pb["head"].scale = (p["head_scale"],) * 3
    for s, sx in (("L", 1), ("R", -1)):
        pb["arm." + s].rotation_quaternion = lrot("arm." + s, -p["arm" + s], sx * p["arm%s_out" % s])
        x, y, z = p["foot" + s]; pb["foot." + s].location = lvec("foot." + s, (x, -y, z))
    pb["tail"].rotation_quaternion = lrot("tail", p["tail_pitch"], 0.0, p["tail_yaw"])
    pb["tail_tip"].rotation_quaternion = lrot("tail_tip", p["tip_pitch"], 0.0, p["tip_yaw"])
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)

# ---------------- clips ----------------
def idle(t):
    return P(squash=1.0 + wave(t, 48, 0.02), up=wave(t, 48, 0.008), head_roll=wave(t, 96, D(4)), head_pitch=wave(t, 48, D(2), 6),
             armL=wave(t, 48, D(6)), armR=wave(t, 48, D(6), 24), tail_yaw=wave(t, 64, D(10)), tip_yaw=wave(t, 32, D(15), 8))

def take_hit(t):
    return P(fwd=K([(0, 0), (3, -0.08), (10, -0.05), (20, 0), (24, 0)], t),
             lean=K([(0, 0), (3, D(-14)), (10, D(5)), (24, 0)], t),
             roll=K([(0, 0), (3, D(-8)), (10, D(3)), (24, 0)], t),
             squash=K([(0, 1), (3, 0.88), (8, 1.05), (16, 1), (24, 1)], t),
             head_pitch=K([(0, 0), (3, D(-18)), (10, D(8)), (24, 0)], t),
             armL=K([(0, 0), (3, D(30)), (12, D(10)), (24, 0)], t), armR=K([(0, 0), (3, D(30)), (12, D(10)), (24, 0)], t),
             tail_yaw=K([(0, 0), (4, D(25)), (10, D(-12)), (24, 0)], t), tip_pitch=K([(0, 0), (4, D(-30)), (12, D(10)), (24, 0)], t))

def flick(t):
    # Whips round, the tail tip flicking an ember over its shoulder at the enemy ("projectile" at 12).
    return P(yaw=K([(0, 0), (7, D(25)), (12, D(-20)), (18, D(-10)), (26, 0)], t),
             lean=K([(0, 0), (7, D(-6)), (12, D(10)), (26, 0)], t),
             tail_yaw=K([(0, 0), (7, D(-35)), (12, D(40)), (18, D(25)), (26, 0)], t),
             tail_pitch=K([(0, 0), (7, D(15)), (12, D(-25)), (18, D(-10)), (26, 0)], t),
             tip_pitch=K([(0, 0), (7, D(30)), (12, D(-50)), (16, D(-30)), (26, 0)], t),
             head_yaw=K([(0, 0), (7, D(-15)), (12, D(10)), (26, 0)], t),
             armL=K([(0, 0), (12, D(25)), (26, 0)], t), armR=K([(0, 0), (12, D(25)), (26, 0)], t))

def fire_spit(t):
    # Breathes in (head back, puffing up), then spits: the fireball leaves its mouth at 14.
    return P(lean=K([(0, 0), (10, D(-14)), (14, D(16)), (20, D(8)), (30, 0)], t),
             fwd=K([(0, 0), (10, -0.03), (14, 0.05), (30, 0)], t),
             squash=K([(0, 1), (10, 1.08), (14, 0.9), (20, 1.02), (30, 1)], t),
             head_pitch=K([(0, 0), (10, D(-22)), (14, D(18)), (20, D(8)), (30, 0)], t),
             head_scale=K([(0, 1.0), (10, 1.08), (14, 0.96), (20, 1.0), (30, 1.0)], t),
             armL=K([(0, 0), (10, D(-20)), (14, D(40)), (30, 0)], t), armR=K([(0, 0), (10, D(-20)), (14, D(40)), (30, 0)], t),
             tail_pitch=K([(0, 0), (10, D(-15)), (14, D(20)), (30, 0)], t), tip_pitch=K([(0, 0), (10, D(-20)), (14, D(30)), (30, 0)], t))

def flare(t):
    # Crouches and gathers its heat, then bursts upright, arms flung wide, tail up: the flare lands
    # on every enemy at 18 ("hit").
    shiver = wave(t, 3, D(4)) if 6 <= t <= 15 else 0.0
    return P(up=K([(0, 0), (10, -0.04), (16, 0.1), (19, 0.05), (24, 0), (34, 0)], t),
             squash=K([(0, 1), (10, 0.84), (16, 1.15), (20, 1.0), (34, 1)], t),
             roll=shiver, lean=K([(0, 0), (10, D(10)), (16, D(-12)), (24, D(-4)), (34, 0)], t),
             armL=K([(0, 0), (10, D(-25)), (16, D(120)), (24, D(90)), (34, 0)], t), armR=K([(0, 0), (10, D(-25)), (16, D(120)), (24, D(90)), (34, 0)], t),
             armL_out=K([(0, 0), (10, D(20)), (16, D(70)), (24, D(55)), (34, 0)], t), armR_out=K([(0, 0), (10, D(20)), (16, D(70)), (24, D(55)), (34, 0)], t),
             head_pitch=K([(0, 0), (10, D(15)), (16, D(-20)), (24, D(-8)), (34, 0)], t),
             head_scale=K([(0, 1.0), (16, 1.06), (24, 1.0), (34, 1.0)], t),
             tail_pitch=K([(0, 0), (10, D(10)), (16, D(-35)), (24, D(-20)), (34, 0)], t),
             tip_pitch=K([(0, 0), (16, D(-40)), (24, D(-20)), (34, 0)], t))

def die(t):
    # Wobbles and sits down hard, then slumps forward onto its belly, the tail flopping (hit_ground at 20).
    return P(up=K([(0, 0), (6, 0.03), (20, -0.13), (54, -0.13)], t),
             fwd=K([(0, 0), (20, 0.12), (54, 0.12)], t),
             lean=K([(0, 0), (6, D(-8)), (20, D(78)), (24, D(70)), (28, D(74)), (54, D(74))], t),
             roll=K([(0, 0), (6, D(6)), (12, D(-6)), (20, 0), (54, 0)], t),
             squash=K([(0, 1), (20, 0.86), (24, 0.95), (54, 0.92)], t),
             head_pitch=K([(0, 0), (8, D(-15)), (20, D(-55)), (54, D(-60))], t),
             armL=K([(0, 0), (20, D(60)), (54, D(60))], t), armR=K([(0, 0), (20, D(60)), (54, D(60))], t),
             armL_out=K([(0, 0), (20, D(60)), (54, D(70))], t), armR_out=K([(0, 0), (20, D(60)), (54, D(70))], t),
             tail_yaw=K([(0, 0), (20, D(-20)), (30, D(-35)), (54, D(-35))], t),
             tail_pitch=K([(0, 0), (20, D(-30)), (54, D(-35))], t), tip_pitch=K([(0, 0), (24, D(30)), (54, D(35))], t))

def celebrate(t):
    c = t % 20
    hop = K([(0, 0), (4, -0.02), (10, 0.16), (16, 0), (20, 0)], c)
    up = max(0, hop) / 0.16
    return P(up=hop, squash=K([(0, 1), (4, 0.88), (8, 1.1), (16, 0.9), (20, 1)], c),
             armL=D(150) * up, armR=D(150) * up, armL_out=D(30) * up, armR_out=D(30) * up,
             tail_yaw=wave(t, 20, D(25)), tip_pitch=wave(t, 10, D(25)), head_roll=wave(t, 40, D(10)))

def hop(t):
    p = t % 12
    air = K([(0, 0), (2, -0.01), (6, 0.08), (10, 0), (12, 0)], p)
    return dict(up=air, lean=K([(0, D(4)), (3, D(10)), (6, D(-4)), (10, D(8)), (12, D(4))], p),
                squash=K([(0, 1), (2, 0.9), (6, 1.06), (10, 0.92), (12, 1)], p),
                armL=D(20) * max(0, air) / 0.08, armR=D(20) * max(0, air) / 0.08,
                footL=(0, K([(0, 0), (6, -0.04), (12, 0)], p), 0), footR=(0, K([(0, 0), (6, -0.04), (12, 0)], p), 0),
                tail_yaw=wave(t, 24, D(15)), tip_yaw=wave(t, 24, D(20), 4))

def move_forward(t): return P(**hop(t))
def move_forward_root(t): return P(root_fwd=0.3 * t / 24, **hop(t))

CLIPS = [
    ("Idle", 96, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 18)]),
    ("Flick", 26, flick, [("windup", 7), ("projectile", 12), ("recovered", 22)]),
    ("FireSpit", 30, fire_spit, [("windup", 10), ("projectile", 14), ("recovered", 26)]),
    ("Flare", 34, flare, [("windup", 10), ("hit", 18), ("recovered", 30)]),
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
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Ember.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

scene = bpy.context.scene; cam = scene.camera
a = math.radians(30); d = 4.0
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.75); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = {"Flick": [6, 12], "FireSpit": [8, 14], "Flare": [10, 18], "Die": [40]}
shots = []
for clip, frames in KEYS.items():
    RIG.animation_data.action = bpy.data.actions[clip]
    for f in frames:
        scene.frame_set(f)
        path = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f)); scene.render.filepath = path
        bpy.ops.render.render(write_still=True); shots.append(path)
print("EMBER anim done", len(shots))
