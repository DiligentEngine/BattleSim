"""puffcap_anim.py: Puffcap's clips, keyed on Puffcap.blend's rig, then the glTF export and a
key-pose contact sheet. 30 fps; it faces -Y. The body bone carries it (lean > 0 tips it forward),
the cap nods and wobbles on it, the spore puffs bob beside it.
Run: blender -b Puffcap.blend -P puffcap_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Puffcap_Rig"]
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
    """World axes: pitch about X (> 0 tips the top forward, toward -Y), roll about -Y, yaw about Z."""
    q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, -1, 0), roll)
    r = rest3(n); return (r.inverted() @ q.to_matrix() @ r).to_quaternion()

def P(**kw):
    d = dict(fwd=0.0, up=0.0, lean=0.0, roll=0.0, yaw=0.0, squash=1.0, cap=0.0, cap_roll=0.0, cap_squash=1.0,
             arms=0.0, step=0.0, puffs=0.0, puffs_out=0.0)
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["body"].location = lvec("body", (0, -p["fwd"], p["up"]))
    pb["body"].rotation_quaternion = lrot("body", p["lean"], p["roll"], p["yaw"])
    s = p["squash"]; pb["body"].scale = (1 / math.sqrt(s), s, 1 / math.sqrt(s))
    pb["cap"].rotation_quaternion = lrot("cap", p["cap"], p["cap_roll"], 0.0)
    c = p["cap_squash"]; pb["cap"].scale = (1 / math.sqrt(c), c, 1 / math.sqrt(c))
    for side, sx in (("L", 1), ("R", -1)):
        pb["arm." + side].rotation_quaternion = lrot("arm." + side, 0.0, sx * p["arms"], 0.0)
        st = p["step"] * (1 if side == "L" else -1)
        pb["foot." + side].location = lvec("foot." + side, (0, -0.04 * st, max(0.0, st) * 0.025))
    pb["puffs"].location = lvec("puffs", (p["puffs_out"], -p["puffs_out"] * 0.5, p["puffs"]))
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)

def idle(t):
    # Drowsy: a slow sway, its cap nodding forward and jerking back up now and then.
    nod = K([(0, 0), (50, 0), (66, D(14)), (70, D(-4)), (76, 0), (96, 0)], t)
    return P(roll=wave(t, 96, D(5)), squash=1.0 + wave(t, 48, 0.025), cap=nod + wave(t, 48, D(2)),
             cap_roll=wave(t, 96, D(-4), 10), puffs=wave(t, 48, 0.03, 12), arms=wave(t, 48, D(5)))

def take_hit(t):
    return P(fwd=K([(0, 0), (3, -0.06), (12, -0.02), (24, 0)], t), lean=K([(0, 0), (3, D(-14)), (12, D(4)), (24, 0)], t),
             squash=K([(0, 1), (3, 0.85), (9, 1.06), (18, 1)], t), cap=K([(0, 0), (4, D(-18)), (10, D(10)), (20, 0)], t),
             cap_squash=K([(0, 1), (3, 0.8), (9, 1.08), (18, 1)], t), arms=K([(0, 0), (3, D(50)), (18, 0)], t),
             puffs_out=K([(0, 0), (4, 0.06), (24, 0)], t))

def bonk(t):
    # Hops up and comes down cap-first on the foe: the bonk at 12.
    return P(up=K([(0, 0), (4, -0.02), (9, 0.16), (12, 0.04), (16, 0), (26, 0)], t),
             fwd=K([(0, 0), (9, 0.04), (12, 0.08), (26, 0)], t),
             lean=K([(0, 0), (4, D(-10)), (9, D(-15)), (12, D(35)), (16, D(25)), (26, 0)], t),
             squash=K([(0, 1), (4, 0.85), (9, 1.1), (12, 0.9), (16, 1.0)], t),
             cap_squash=K([(0, 1), (11, 1), (12, 0.75), (16, 1.08), (22, 1)], t),
             arms=K([(0, 0), (9, D(60)), (12, D(20)), (26, 0)], t))

def snooze_spores(t):
    # Leans in and shakes its cap at the foe, spores puffing out: they reach it at 16.
    shake = K([(0, 0), (8, 0), (10, 1), (20, 1), (24, 0)], t)
    return P(lean=K([(0, 0), (8, D(-8)), (14, D(20)), (24, D(12)), (34, 0)], t),
             cap=K([(0, 0), (8, D(-10)), (14, D(15)), (34, 0)], t), cap_roll=wave(t, 5, D(12)) * shake,
             squash=K([(0, 1), (8, 0.9), (14, 1.05), (34, 1)], t), arms=K([(0, 0), (8, D(40)), (14, D(70)), (30, 0)], t),
             puffs_out=K([(0, 0), (14, 0.1), (24, 0.05), (34, 0)], t))

def spore_cloud(t):
    # Squats, then springs up and shakes all over, a cloud bursting from its cap: at 18.
    shake = K([(0, 0), (14, 0), (16, 1), (26, 1), (30, 0)], t)
    return P(up=K([(0, 0), (10, -0.03), (16, 0.1), (20, 0.04), (26, 0.02), (34, 0)], t),
             squash=K([(0, 1), (10, 0.8), (16, 1.15), (22, 1.0)], t),
             cap_squash=K([(0, 1), (10, 0.85), (16, 1.15), (22, 1.0)], t),
             roll=wave(t, 4, D(10)) * shake, cap_roll=wave(t, 4, D(-14), 1) * shake,
             arms=K([(0, 0), (10, D(20)), (16, D(100)), (26, D(90)), (34, 0)], t),
             puffs=K([(0, 0), (16, 0.12), (34, 0)], t))

def die(t):
    # Wobbles, then topples over on its back, cap and all: down at 20.
    return P(lean=K([(0, 0), (6, D(8)), (20, D(-95)), (24, D(-85)), (54, D(-90))], t),
             fwd=K([(0, 0), (20, -0.08), (54, -0.08)], t),
             squash=K([(0, 1), (20, 0.9), (26, 1.0)], t), cap=K([(0, 0), (20, D(-15)), (24, D(5)), (54, 0)], t),
             arms=K([(0, 0), (20, D(70)), (54, D(60))], t), puffs=K([(0, 0), (30, -0.25), (54, -0.27)], t))

def celebrate(t):
    c = t % 20
    hop = K([(0, 0), (4, -0.01), (10, 0.12), (16, 0), (20, 0)], c); k = max(0.0, hop) / 0.12
    return P(up=hop, squash=K([(0, 1), (4, 0.86), (10, 1.1), (16, 0.92), (20, 1)], c), arms=D(100) * k,
             cap_squash=1.0 + 0.08 * k, cap_roll=wave(t, 20, D(8)), puffs=0.08 * k)

def walk(t):
    ph = 2 * math.pi * t / 24
    return dict(step=math.sin(ph), up=abs(math.cos(ph)) * 0.02, roll=wave(t, 24, D(8)), lean=D(4),
                cap_roll=wave(t, 24, D(-5), 3), arms=wave(t, 24, D(20)), puffs=wave(t, 12, 0.02))

def move_forward(t): return P(**walk(t))
def move_forward_root(t):
    p = P(**walk(t)); p["fwd"] = 0.3 * t / 24; return p

CLIPS = [
    ("Idle", 96, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 18)]),
    ("Bonk", 26, bonk, [("windup", 4), ("hit", 12), ("recovered", 20)]),
    ("SnoozeSpores", 34, snooze_spores, [("windup", 8), ("hit", 16), ("recovered", 30)]),
    ("SporeCloud", 34, spore_cloud, [("windup", 10), ("hit", 18), ("recovered", 30)]),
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
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Puffcap.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

scene = bpy.context.scene; cam = scene.camera
a = math.radians(55); d = 3.0
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.5); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = [("Bonk", 9), ("Bonk", 12), ("SnoozeSpores", 14), ("SporeCloud", 10), ("SporeCloud", 17), ("Die", 40), ("Idle", 66), ("MoveForward", 6)]
for clip, f in KEYS:
    RIG.animation_data.action = bpy.data.actions[clip]
    scene.frame_set(f)
    scene.render.filepath = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f))
    bpy.ops.render.render(write_still=True)
print("PUFFCAP anim done")
