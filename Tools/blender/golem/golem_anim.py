"""golem_anim.py: the Rune Golem's clips, keyed on Golem.blend's rig, then the glTF export and a
key-pose contact sheet. 30 fps; it faces -Y. Run: blender -b Golem.blend -P golem_anim.py
Events are pose markers (units.py gives them to the engine), named as Pip's and the Slime's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Golem_Rig"]
D = math.radians

def K(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if t <= f1:
            u = (t - f0) / (f1 - f0); u = 0.5 - 0.5 * math.cos(math.pi * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]
def KV(keys, t):  # keys of 3-vectors
    return tuple(K([(f, v[i]) for f, v in keys], t) for i in range(3))

def rest3(n): return RIG.data.bones[n].matrix_local.to_3x3()
def lvec(n, v): return rest3(n).inverted() @ Vector(v)
def lrot(n, pitch=0.0, roll=0.0, yaw=0.0):
    """World axes: pitch about X (+ leans forward, toward -Y), roll about -Y, yaw about Z."""
    q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, -1, 0), roll)
    r = rest3(n); return (r.inverted() @ q.to_matrix() @ r).to_quaternion()

SHOULDER = {"L": Vector((0.30, 0.0, 0.705)), "R": Vector((-0.30, 0.0, 0.705))}
ORB_T = {"orb1": 0.35, "orb2": 0.68}

def P(**kw):
    d = dict(root_fwd=0.0, up=0.0, fwd=0.0, side=0.0, lean=0.0, roll=0.0, yaw=0.0,
             chest_lean=0.0, chest_roll=0.0, chest_yaw=0.0, head_lean=0.0, head_roll=0.0, head_yaw=0.0,
             legL=(0, 0, 0), legR=(0, 0, 0), fistL=(0, 0, 0), fistR=(0, 0, 0),
             fistL_rot=(0, 0), fistR_rot=(0, 0), fist_scale=1.0, fistR_scale=1.0,
             shL=(0, 0, 0), shR=(0, 0, 0), shL_rot=(0, 0), shR_rot=(0, 0), head_drop=(0, 0, 0),
             body_squash=1.0)
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = lvec("root", (0, -p["root_fwd"], 0))
    pb["body"].location = lvec("body", (p["side"], -p["fwd"], p["up"]))
    pb["body"].rotation_quaternion = lrot("body", p["lean"], p["roll"], p["yaw"])
    pb["chest"].rotation_quaternion = lrot("chest", p["chest_lean"], p["chest_roll"], p["chest_yaw"])
    pb["head"].rotation_quaternion = lrot("head", p["head_lean"], p["head_roll"], p["head_yaw"])
    hx, hy, hz = p["head_drop"]
    pb["head"].location = lvec("head", (hx, -hy, hz))
    sq = p["body_squash"]
    pb["chest"].scale = (1.0 / sq ** 0.5, sq, 1.0 / sq ** 0.5)  # the chest bone points up: its Y is height
    for s in ("L", "R"):
        x, y, z = p["sh" + s]
        pb["shoulder." + s].location = lvec("shoulder." + s, (x, -y, z))
        pitch, roll = p["sh%s_rot" % s]
        pb["shoulder." + s].rotation_quaternion = lrot("shoulder." + s, pitch, roll)
    for s in ("L", "R"):
        x, y, z = p["leg" + s]
        pb["leg." + s].location = lvec("leg." + s, (x, -y, z))
        fx, fy, fz = p["fist" + s]
        pb["fist." + s].location = lvec("fist." + s, (fx, -fy, fz))
        pitch, roll = p["fist%s_rot" % s]
        pb["fist." + s].rotation_quaternion = lrot("fist." + s, pitch, roll)
        pb["fist." + s].scale = (p["fist_scale"] * (p["fistR_scale"] if s == "R" else 1.0),) * 3
        # The orbs keep to the line from the shoulder (carried by the chest's lean) to the fist.
        h = 0.385; cl = p["chest_lean"]; cr = p["chest_roll"]
        sh = Vector((h * math.sin(cr) * (1 if s == "L" else 1) * 0.0 - 0.0, -(-h * math.sin(cl)), -h * (1 - math.cos(cl))))
        sh = Vector((0.0, -h * math.sin(cl), -h * (1 - math.cos(cl)) + (0.30 if s == "L" else -0.30) * math.sin(cr) * -1))
        fist = Vector((fx, -fy, fz))
        for o, t in ORB_T.items():
            off = sh * (1 - t) + fist * t
            pb["%s.%s" % (o, s)].location = lvec("%s.%s" % (o, s), off)
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

# ---------------- clips ----------------
def bob(t, period, a): return a * math.sin(2 * math.pi * t / period)

def idle(t):
    return P(up=bob(t, 48, 0.008), chest_lean=bob(t + 6, 48, D(1.5)), head_roll=bob(t, 96, D(2.0)),
             fistL=(0, 0, bob(t, 48, 0.035)), fistR=(0, 0, bob(t + 24, 48, 0.035)),
             fistL_rot=(bob(t, 48, D(4)), 0), fistR_rot=(bob(t + 24, 48, D(4)), 0))

def take_hit(t):
    return P(fwd=K([(0, 0), (3, -0.06), (8, -0.05), (16, 0), (24, 0)], t),
             lean=K([(0, 0), (3, D(-10)), (9, D(4)), (15, D(-1.5)), (24, 0)], t),
             chest_lean=K([(0, 0), (2, D(-8)), (8, D(3)), (24, 0)], t),
             head_lean=K([(0, 0), (3, D(-14)), (9, D(6)), (16, 0), (24, 0)], t),
             roll=K([(0, 0), (3, D(4)), (10, D(-2)), (24, 0)], t),
             fistL=KV([(0, (0, 0, 0)), (3, (0.08, -0.12, 0.08)), (10, (0.02, -0.03, -0.02)), (18, (0, 0, 0)), (24, (0, 0, 0))], t),
             fistR=KV([(0, (0, 0, 0)), (4, (-0.08, -0.14, 0.1)), (11, (-0.02, -0.03, -0.02)), (19, (0, 0, 0)), (24, (0, 0, 0))], t))

def ground_slam(t):
    up = (0, 0, 0)
    fL = KV([(0, (0, 0, 0)), (8, (-0.28, 0.02, 0.62)), (14, (-0.3, 0.0, 0.7)), (18, (-0.22, 0.2, 0.12)), (20, (-0.18, 0.24, -0.2)), (28, (-0.18, 0.22, -0.2)), (36, (0, 0, 0)), (40, (0, 0, 0))], t)
    fR = tuple(v * (-1 if i == 0 else 1) for i, v in enumerate(fL))
    return P(up=K([(0, 0), (8, 0.0), (14, 0.03), (20, -0.04), (26, -0.03), (34, 0), (40, 0)], t),
             lean=K([(0, 0), (8, D(-6)), (14, D(-8)), (19, D(14)), (26, D(12)), (36, 0), (40, 0)], t),
             chest_lean=K([(0, 0), (8, D(-8)), (14, D(-10)), (19, D(10)), (28, D(8)), (36, 0)], t),
             head_lean=K([(0, 0), (8, D(-12)), (14, D(-14)), (19, D(16)), (28, D(10)), (36, 0)], t),
             fistL=fL, fistR=fR,
             fistL_rot=(K([(0, 0), (8, D(-40)), (14, D(-50)), (20, D(30)), (30, D(30)), (38, 0)], t), 0),
             fistR_rot=(K([(0, 0), (8, D(-40)), (14, D(-50)), (20, D(30)), (30, D(30)), (38, 0)], t), 0),
             legL=KV([(0, (0, 0, 0)), (18, (0, 0, 0)), (20, (0, 0, 0)), (40, (0, 0, 0))], t))

def rock_throw(t):
    # The right fist draws back and is flung (released at 14: the game flies a stone fist to the
    # target from fx_cast); the fist on the rig is hidden until it is caught back at 30.
    fR = KV([(0, (0, 0, 0)), (8, (0.06, -0.22, 0.12)), (12, (0.02, -0.24, 0.14)), (14, (0.0, 0.3, 0.12)),
             (15, (0.0, 0.3, 0.12)), (16, (0, 0, 0)), (28, (0, 0, 0)), (29, (0.0, 0.12, 0.04)), (31, (0, -0.04, 0)), (35, (0, 0, 0)), (40, (0, 0, 0))], t)
    hidden = 0.0 if 14.5 <= t < 28.5 else 1.0
    return P(yaw=K([(0, 0), (8, D(18)), (12, D(20)), (15, D(-14)), (22, D(-10)), (32, D(-2)), (38, 0)], t),
             lean=K([(0, 0), (8, D(-4)), (15, D(8)), (24, D(5)), (34, 0)], t),
             chest_yaw=K([(0, 0), (8, D(10)), (15, D(-10)), (24, D(-6)), (34, 0)], t),
             head_lean=K([(0, 0), (8, D(-4)), (15, D(8)), (34, 0)], t),
             fistR=fR, fistR_scale=hidden if t >= 14.5 else 1.0,
             fistR_rot=(K([(0, 0), (8, D(-30)), (14, D(80)), (15, D(80)), (16, 0), (29, D(20)), (34, 0)], t), 0),
             fistL=KV([(0, (0, 0, 0)), (10, (-0.04, 0.12, 0.12)), (18, (-0.06, 0.16, 0.16)), (30, (-0.02, 0.06, 0.05)), (38, (0, 0, 0))], t),
             legR=KV([(0, (0, 0, 0)), (10, (0, -0.02, 0.0)), (14, (0, 0.06, 0.04)), (17, (0, 0.08, 0)), (32, (0, 0.08, 0)), (38, (0, 0, 0))], t))

def harden(t):
    fL = KV([(0, (0, 0, 0)), (6, (-0.1, 0.06, 0.18)), (12, (-0.4, 0.2, 0.1)), (16, (-0.4, 0.18, 0.08)), (24, (-0.4, 0.18, 0.08)), (32, (0, 0, 0)), (36, (0, 0, 0))], t)
    fR = KV([(0, (0, 0, 0)), (6, (0.1, 0.06, 0.18)), (12, (0.38, 0.26, 0.17)), (16, (0.38, 0.24, 0.15)), (24, (0.38, 0.24, 0.15)), (32, (0, 0, 0)), (36, (0, 0, 0))], t)
    return P(up=K([(0, 0), (12, -0.035), (24, -0.035), (32, 0)], t),
             chest_lean=K([(0, 0), (12, D(6)), (24, D(6)), (32, 0)], t),
             head_lean=K([(0, 0), (6, D(-8)), (12, D(10)), (24, D(10)), (32, 0)], t),
             fistL=fL, fistR=fR, fistL_rot=(0, K([(0, 0), (12, D(25)), (24, D(25)), (32, 0)], t)),
             fistR_rot=(0, K([(0, 0), (12, D(-25)), (24, D(-25)), (32, 0)], t)),
             legL=KV([(0, (0, 0, 0)), (12, (0.02, 0, 0)), (24, (0.02, 0, 0)), (32, (0, 0, 0))], t),
             legR=KV([(0, (0, 0, 0)), (12, (-0.02, 0, 0)), (24, (-0.02, 0, 0)), (32, (0, 0, 0))], t))

def die(t):
    # It crumbles: a stagger, the glow failing; the fists and orbs drop; the head topples off
    # backward and the shoulders slide away and roll; the body sinks in on itself into a pile of
    # stone between its splayed legs. (FxCrumble's rubble and dust come at hit_ground.)
    drop = lambda side: KV([(0, (0, 0, 0)), (4, (0.05 * side, -0.08, 0.08)), (8, (0.08 * side, -0.02, 0.0)),
                            (13, (0.16 * side, 0.06, -0.17)), (15, (0.17 * side, 0.07, -0.14)), (17, (0.18 * side, 0.08, -0.17)), (54, (0.18 * side, 0.08, -0.17))], t)
    sh = lambda side: KV([(0, (0, 0, 0)), (10, (0, 0, 0)), (14, (0.04 * side, 0.0, -0.06)), (20, (0.2 * side, 0.04, -0.42)),
                          (23, (0.24 * side, 0.05, -0.38)), (26, (0.27 * side, 0.06, -0.42)), (54, (0.27 * side, 0.06, -0.42))], t)
    return P(up=K([(0, 0), (4, 0.01), (12, -0.01), (20, -0.08), (30, -0.2), (34, -0.19), (38, -0.2), (54, -0.2)], t),
             body_squash=K([(0, 1.0), (12, 1.0), (22, 0.85), (30, 0.6), (34, 0.64), (38, 0.6), (54, 0.6)], t),
             lean=K([(0, 0), (4, D(-8)), (10, D(4)), (22, D(-4)), (30, D(6)), (54, D(6))], t),
             roll=K([(0, 0), (6, D(5)), (12, D(-4)), (24, D(3)), (30, D(-5)), (54, D(-5))], t),
             head_lean=K([(0, 0), (4, D(-16)), (10, D(10)), (14, D(-20)), (22, D(-95)), (26, D(-80)), (29, D(-90)), (54, D(-90))], t),
             head_roll=K([(0, 0), (12, D(-6)), (22, D(25)), (54, D(25))], t),
             head_drop=KV([(0, (0, 0, 0)), (12, (0, 0, 0)), (16, (0.02, 0.06, 0.03)), (22, (0.08, 0.3, -0.42)), (25, (0.09, 0.33, -0.37)),
                           (28, (0.1, 0.36, -0.42)), (54, (0.1, 0.36, -0.42))], t),
             shL=sh(1), shR=sh(-1),
             shL_rot=(K([(0, 0), (12, 0), (26, D(-50)), (54, D(-50))], t), K([(0, 0), (12, 0), (26, D(-70)), (54, D(-70))], t)),
             shR_rot=(K([(0, 0), (12, 0), (26, D(40)), (54, D(40))], t), K([(0, 0), (12, 0), (26, D(80)), (54, D(80))], t)),
             legL=KV([(0, (0, 0, 0)), (20, (0, 0, 0)), (30, (0.05, -0.02, -0.03)), (54, (0.05, -0.02, -0.03))], t),
             legR=KV([(0, (0, 0, 0)), (20, (0, 0, 0)), (30, (-0.05, 0.01, -0.03)), (54, (-0.05, 0.01, -0.03))], t),
             fistL=drop(1), fistR=drop(-1),
             fistL_rot=(K([(0, 0), (13, D(40)), (54, D(40))], t), K([(0, 0), (13, D(-20)), (54, D(-20))], t)),
             fistR_rot=(K([(0, 0), (13, D(35)), (54, D(35))], t), K([(0, 0), (13, D(25)), (54, D(25))], t)))

def celebrate(t):
    p = t % 20
    pumpL = KV([(0, (0, 0, 0)), (5, (-0.12, 0.05, 0.55)), (10, (-0.1, 0.03, 0.48)), (15, (-0.04, 0.0, 0.1)), (20, (0, 0, 0))], p)
    pumpR = KV([(0, (0, 0, 0)), (5, (0.04, 0, 0.08)), (10, (0.12, 0.05, 0.55)), (15, (0.1, 0.03, 0.48)), (20, (0, 0, 0))], (p + 10) % 20)
    return P(up=K([(0, 0), (6, 0.0), (10, 0.06), (14, 0.0), (20, 0.0), (26, 0.0), (30, 0.06), (34, 0), (40, 0)], t),
             chest_lean=K([(0, 0), (6, D(-6)), (12, D(2)), (26, D(-6)), (32, D(2)), (40, 0)], t),
             head_lean=K([(0, 0), (6, D(-12)), (12, D(-6)), (26, D(-12)), (32, D(-6)), (40, 0)], t),
             head_roll=bob(t, 40, D(8)), roll=bob(t, 40, D(3)),
             fistL=pumpL, fistR=pumpR, fistL_rot=(D(-60) * (pumpL[2] / 0.55), 0), fistR_rot=(D(-60) * (pumpR[2] / 0.55), 0))

def stomp(t):
    p = t % 24
    lift = lambda ph: max(0.0, math.sin(2 * math.pi * ph / 24)) * 0.06
    swing = lambda ph: 0.07 * math.cos(2 * math.pi * ph / 24)
    return dict(up=0.012 * abs(math.sin(2 * math.pi * p / 24)) - 0.006, roll=D(4) * math.sin(2 * math.pi * p / 24),
                lean=D(4), chest_yaw=D(5) * math.sin(2 * math.pi * p / 24),
                legL=(0, -swing(p), lift(p)), legR=(0, swing(p), lift(p + 12)),
                fistL=(0, swing(p) * 1.3, 0.02 * math.sin(4 * math.pi * p / 24)), fistR=(0, -swing(p) * 1.3, 0.02 * math.sin(4 * math.pi * p / 24 + 1)),
                fistL_rot=(D(10) * math.cos(2 * math.pi * p / 24), 0), fistR_rot=(-D(10) * math.cos(2 * math.pi * p / 24), 0))

def move_forward(t): return P(**stomp(t))
def move_forward_root(t): return P(root_fwd=0.3 * t / 24, **stomp(t))

CLIPS = [
    ("Idle", 48, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 16)]),
    ("GroundSlam", 40, ground_slam, [("windup", 8), ("hit", 20), ("recovered", 32)]),
    ("RockThrow", 40, rock_throw, [("windup", 8), ("projectile", 14), ("catch", 30), ("recovered", 34)]),
    ("Harden", 36, harden, [("windup", 4), ("shell", 14), ("recovered", 30)]),
    ("Die", 54, die, [("hit_ground", 22), ("settled", 42)]),
    ("Celebrate", 40, celebrate, [("jump", 6), ("land", 14)]),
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
    for fc in (act.fcurves if hasattr(act, "fcurves") else []):
        if fc.data_path.endswith("scale"):
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    act.use_frame_range = True; act.frame_start, act.frame_end = 0, length
RIG.animation_data.action = bpy.data.actions["Idle"]
bpy.ops.wm.save_mainfile()

# glTF: the rig and its meshes
bpy.ops.object.select_all(action="DESELECT")
RIG.select_set(True)
for o in RIG.children: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Golem.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

# The flying fist (Rock Throw's projectile): the right fist and its knuckles, unrigged, centred,
# facing -Y, outline applied.
src = [bpy.data.objects["Golem_Fist.R"], bpy.data.objects["Golem_Knuckles.R"]]
made = []
c = Vector(bpy.data.objects["Golem_Fist.R"].data.vertices[0].co) * 0
vs = bpy.data.objects["Golem_Fist.R"].data.vertices
c = sum((v.co for v in vs), Vector()) / len(vs)
for o in src:
    n = o.copy(); n.data = o.data.copy(); n.name = "GolemFist_" + o.name.split("_", 1)[1].split(".")[0]
    bpy.context.scene.collection.objects.link(n); n.parent = None
    for m in list(n.modifiers):
        if m.type == "ARMATURE": n.modifiers.remove(m)
    n.vertex_groups.clear()
    for v in n.data.vertices: v.co -= c
    made.append(n)
bpy.ops.object.select_all(action="DESELECT")
for n in made: n.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "GolemFist.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=False, export_skins=False)
for n in made: bpy.data.objects.remove(n, do_unlink=True)

# key poses
scene = bpy.context.scene; cam = scene.camera
a = math.radians(30); d = 3.6
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.8); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = {"Idle": [0, 24], "TakeHit": [3, 9], "GroundSlam": [14, 21], "RockThrow": [12, 20], "Harden": [4, 16],
        "Die": [20, 44], "Celebrate": [5, 15], "MoveForward": [6, 18]}
shots = []
for clip, frames in KEYS.items():
    RIG.animation_data.action = bpy.data.actions[clip]
    for f in frames:
        scene.frame_set(f)
        path = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f)); scene.render.filepath = path
        bpy.ops.render.render(write_still=True); shots.append(path)
print("GOLEM anim done", len(shots))
