"""elemental_anim.py: the Elemental's clips, keyed on Elemental.blend's rig (one set for all four
elements), then the glTF export and a key-pose contact sheet. 30 fps; it faces -Y and floats.
Run: blender -b Elemental.blend -P elemental_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Elemental_Rig"]
D = math.radians
FLOAT = 0.06  # it hovers: the body raised this much at rest, bobbing about it

def K(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if t <= f1:
            u = (t - f0) / (f1 - f0); u = 0.5 - 0.5 * math.cos(math.pi * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]

def KV(keys, t):
    """K over 3-vectors."""
    return tuple(K([(f, v[i]) for f, v in keys], t) for i in range(3))

def rest3(n): return RIG.data.bones[n].matrix_local.to_3x3()
def lvec(n, v): return rest3(n).inverted() @ Vector(v)
def lrot(n, pitch=0.0, roll=0.0, yaw=0.0):
    """World axes: pitch about X (+ leans forward, toward -Y), roll about -Y, yaw about Z."""
    q = Quaternion((0, 0, 1), yaw) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, -1, 0), roll)
    r = rest3(n); return (r.inverted() @ q.to_matrix() @ r).to_quaternion()

def P(**kw):
    d = dict(root_fwd=0.0, up=0.0, fwd=0.0, side=0.0, lean=0.0, roll=0.0, yaw=0.0, squash=1.0,
             crown_pitch=0.0, crown_roll=0.0, crown_scale=1.0,
             handL=(0, 0, 0), handR=(0, 0, 0), handL_scale=1.0, handR_scale=1.0,
             orbit_spin=0.0, orbit_up=0.0, orbit_scale=1.0, orbit_tilt=0.0,
             tail_yaw=0.0, tail_pitch=0.0)
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = lvec("root", (0, -p["root_fwd"], 0))
    pb["body"].location = lvec("body", (p["side"], -p["fwd"], FLOAT + p["up"]))
    pb["body"].rotation_quaternion = lrot("body", p["lean"], p["roll"], p["yaw"])
    sq = p["squash"]; pb["body"].scale = (1.0 / sq ** 0.5, sq, 1.0 / sq ** 0.5)
    pb["crown"].rotation_quaternion = lrot("crown", p["crown_pitch"], p["crown_roll"])
    pb["crown"].scale = (p["crown_scale"],) * 3
    for s, sx in (("L", 1), ("R", -1)):
        x, y, z = p["hand" + s]
        pb["hand." + s].location = lvec("hand." + s, (sx * x, -y, z))   # x outward, y forward, z up
        pb["hand." + s].scale = (p["hand%s_scale" % s],) * 3
    pb["orbit"].location = lvec("orbit", (0, 0, p["orbit_up"]))
    pb["orbit"].rotation_quaternion = lrot("orbit", p["orbit_tilt"], 0.0, p["orbit_spin"])
    # The spread: each chunk moved out along its own direction from the core (at rest).
    for k in range(4):
        n = "chunk%d" % k
        head = RIG.data.bones[n].head_local
        out = Vector((head.x, head.y, 0.0))
        pb[n].location = lvec(n, out * (p["orbit_scale"] - 1.0))
    pb["tail"].rotation_quaternion = lrot("tail", p["tail_pitch"], 0.0, p["tail_yaw"])
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)

def base(t):
    """The hover every clip floats on: a bob, the hands drifting, the chunks turning (half a turn
    in 96 frames: the four chunks, alternately high and low, are where they started)."""
    return dict(up=wave(t, 48, 0.03), handL=(0, 0, wave(t, 48, 0.02, 8)), handR=(0, 0, wave(t, 48, 0.02, 32)),
                orbit_spin=D(180) * t / 96, crown_roll=wave(t, 64, D(5)), tail_yaw=wave(t, 32, D(18)),
                tail_pitch=wave(t, 48, D(6), 12))

# ---------------- clips ----------------
def idle(t):
    return P(**base(t), squash=1.0 + wave(t, 48, 0.015, 12))

def take_hit(t):
    b = base(t)
    return P(**{**b, "fwd": K([(0, 0), (3, -0.12), (10, -0.06), (20, 0), (24, 0)], t),
                "lean": K([(0, 0), (3, D(-18)), (10, D(6)), (24, 0)], t),
                "roll": K([(0, 0), (3, D(-10)), (10, D(4)), (24, 0)], t),
                "squash": K([(0, 1), (3, 0.85), (8, 1.06), (16, 1), (24, 1)], t),
                "handL": KV([(0, (0, 0, 0)), (3, (0.08, -0.06, 0.1)), (12, (0.02, 0, 0.02)), (24, (0, 0, 0))], t),
                "handR": KV([(0, (0, 0, 0)), (3, (0.08, -0.06, 0.1)), (12, (0.02, 0, 0.02)), (24, (0, 0, 0))], t),
                "orbit_tilt": K([(0, 0), (3, D(-20)), (12, D(8)), (24, 0)], t),
                "orbit_scale": K([(0, 1), (3, 1.25), (12, 0.95), (24, 1)], t),
                "crown_pitch": K([(0, 0), (3, D(-25)), (10, D(10)), (24, 0)], t)})

def bolt(t):
    # Draws its right hand back, then thrusts it forward: the bolt leaves at 12.
    b = base(t)
    return P(**{**b, "yaw": K([(0, 0), (7, D(18)), (12, D(-12)), (26, 0)], t),
                "lean": K([(0, 0), (7, D(-6)), (12, D(10)), (26, 0)], t),
                "handR": KV([(0, (0, 0, 0)), (7, (0.02, -0.14, 0.08)), (12, (-0.12, 0.2, 0.0)), (18, (-0.08, 0.12, 0)), (26, (0, 0, 0))], t),
                "handR_scale": K([(0, 1), (7, 1.2), (12, 0.9), (26, 1)], t),
                "handL": KV([(0, (0, 0, 0)), (12, (0.04, -0.04, 0.03)), (26, (0, 0, 0))], t),
                "crown_pitch": K([(0, 0), (7, D(-10)), (12, D(15)), (26, 0)], t)})

def imbue(t):
    # Gathers both hands before it, the core swelling and the crown flaring, then pushes the
    # charged shot out: it leaves at 14.
    b = base(t)
    gather = (-0.17, 0.2, -0.12)
    return P(**{**b, "up": b["up"] + K([(0, 0), (10, 0.05), (14, 0.0), (30, 0)], t),
                "lean": K([(0, 0), (10, D(-10)), (14, D(14)), (20, D(6)), (30, 0)], t),
                "fwd": K([(0, 0), (10, -0.03), (14, 0.06), (30, 0)], t),
                "squash": K([(0, 1), (10, 1.06), (14, 0.9), (20, 1.02), (30, 1)], t),
                "handL": KV([(0, (0, 0, 0)), (10, gather), (14, (-0.12, 0.3, -0.06)), (22, (-0.05, 0.1, 0)), (30, (0, 0, 0))], t),
                "handR": KV([(0, (0, 0, 0)), (10, gather), (14, (-0.12, 0.3, -0.06)), (22, (-0.05, 0.1, 0)), (30, (0, 0, 0))], t),
                "crown_scale": K([(0, 1), (10, 1.25), (14, 0.95), (22, 1.0), (30, 1)], t),
                "orbit_spin": b["orbit_spin"] + K([(0, 0), (14, D(140)), (30, D(180))], t),
                "orbit_scale": K([(0, 1), (10, 0.8), (14, 1.15), (30, 1)], t)})

def surge(t):
    # Rises with its chunks whirling out wide, then drops and slams its hands down: the surge
    # lands on every enemy at 18.
    b = base(t)
    return P(**{**b, "up": b["up"] + K([(0, 0), (10, 0.16), (16, 0.2), (19, -0.04), (24, 0.0), (34, 0)], t),
                "squash": K([(0, 1), (10, 1.08), (16, 1.12), (19, 0.82), (24, 1.03), (34, 1)], t),
                "lean": K([(0, 0), (10, D(-12)), (16, D(-8)), (19, D(14)), (26, 0), (34, 0)], t),
                "handL": KV([(0, (0, 0, 0)), (10, (0.1, 0.0, 0.2)), (16, (0.08, -0.02, 0.24)), (19, (0.0, 0.14, -0.14)), (26, (0.02, 0.06, -0.05)), (34, (0, 0, 0))], t),
                "handR": KV([(0, (0, 0, 0)), (10, (0.1, 0.0, 0.2)), (16, (0.08, -0.02, 0.24)), (19, (0.0, 0.14, -0.14)), (26, (0.02, 0.06, -0.05)), (34, (0, 0, 0))], t),
                "crown_scale": K([(0, 1), (16, 1.3), (20, 1.05), (34, 1)], t),
                "orbit_spin": b["orbit_spin"] + K([(0, 0), (16, D(500)), (24, D(600)), (34, D(630))], t),
                "orbit_scale": K([(0, 1), (12, 1.5), (18, 1.75), (26, 1.15), (34, 1)], t),
                "orbit_up": K([(0, 0), (16, 0.08), (19, -0.04), (34, 0)], t)})

def die(t):
    # Flickers, then sinks to the ground and topples onto its side; its chunks fall and its crown
    # dims (shrinks): it lands at 20.
    b = base(min(t, 6))
    drop = -(FLOAT + 0.26)   # the core's bottom on the ground
    return P(**{**b, "up": K([(0, 0), (6, 0.05), (20, drop), (24, drop + 0.02), (28, drop), (54, drop)], t),
                "roll": K([(0, 0), (6, D(8)), (12, D(-6)), (20, D(-60)), (24, D(-52)), (28, D(-58)), (54, D(-58))], t),
                "lean": K([(0, 0), (20, D(12)), (54, D(12))], t),
                "squash": K([(0, 1), (20, 0.85), (24, 0.95), (54, 0.92)], t),
                "handL": KV([(0, (0, 0, 0)), (20, (0.04, 0.0, -0.25)), (54, (0.06, 0.0, -0.27))], t),
                "handR": KV([(0, (0, 0, 0)), (20, (0.04, 0.0, -0.25)), (54, (0.06, 0.0, -0.27))], t),
                "orbit_up": K([(0, 0), (14, 0.02), (22, -0.24), (54, -0.25)], t),
                "orbit_scale": K([(0, 1), (22, 1.3), (54, 1.35)], t),
                "orbit_spin": b["orbit_spin"],
                "crown_scale": K([(0, 1), (20, 0.75), (54, 0.6)], t),
                "tail_pitch": K([(0, 0), (20, D(-40)), (54, D(-45))], t)})

def celebrate(t):
    c = t % 20
    hop = K([(0, 0), (4, -0.02), (10, 0.18), (16, 0), (20, 0)], c)
    up = max(0, hop) / 0.18
    b = base(t)
    return P(**{**b, "up": b["up"] + hop, "squash": K([(0, 1), (4, 0.88), (8, 1.1), (16, 0.9), (20, 1)], c),
                "yaw": D(360) * t / 40,
                "handL": (0.04 * up, 0.0, 0.22 * up), "handR": (0.04 * up, 0.0, 0.22 * up),
                "orbit_spin": D(180) * t / 40 + b["orbit_spin"], "orbit_scale": 1.0 + 0.25 * up,
                "crown_scale": 1.0 + 0.15 * up})

def glide(t):
    b = base(t)
    return {**b, "lean": D(10) + wave(t, 24, D(3)), "up": b["up"] + wave(t, 24, 0.015),
            "handL": (0, -0.06, 0.02), "handR": (0, -0.06, 0.02), "tail_pitch": D(-25) + wave(t, 12, D(8)),
            "orbit_tilt": D(-10)}

def move_forward(t): return P(**glide(t))
def move_forward_root(t): return P(root_fwd=0.3 * t / 24, **glide(t))

CLIPS = [
    ("Idle", 96, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 18)]),
    ("Bolt", 26, bolt, [("windup", 7), ("projectile", 12), ("recovered", 22)]),
    ("Imbue", 30, imbue, [("windup", 10), ("projectile", 14), ("hit", 14), ("recovered", 26)]),
    ("Surge", 34, surge, [("windup", 10), ("hit", 18), ("recovered", 30)]),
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

for o in RIG.children: o.hide_render = False
bpy.ops.object.select_all(action="DESELECT")
RIG.select_set(True)
for o in RIG.children: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Elemental.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

# Key poses, one element each so the sheet shows them all.
scene = bpy.context.scene; cam = scene.camera
a = math.radians(30); d = 4.2
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.75); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
def show(el):
    for o in RIG.children:
        n = o.name[len("Elemental_"):]
        o.hide_render = n.startswith("V") and not n.startswith("V%s_" % el)
KEYS = [("Bolt", 7, "Fire"), ("Bolt", 12, "Fire"), ("Imbue", 10, "Water"), ("Imbue", 14, "Water"),
        ("Surge", 16, "Earth"), ("Surge", 19, "Earth"), ("TakeHit", 3, "Air"), ("Die", 40, "Air")]
shots = []
for clip, f, el in KEYS:
    show(el)
    RIG.animation_data.action = bpy.data.actions[clip]
    scene.frame_set(f)
    path = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f)); scene.render.filepath = path
    bpy.ops.render.render(write_still=True); shots.append(path)
print("ELEMENTAL anim done", len(shots))
