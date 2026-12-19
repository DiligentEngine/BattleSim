"""wisp_anim.py: Wisp's clips, keyed on Wisp.blend's rig, then the glTF export and a key-pose
contact sheet. 30 fps; it faces -Y. It floats: the body bone carries it (hover lifts it, lean tips
it forward), the arm lifts the lantern (arm_up > 0 raises it), the lantern swings on the hand.
Run: blender -b Wisp.blend -P wisp_anim.py
Events are pose markers (units.py gives them to the engine), named as the roster's."""
import bpy, math, os
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
RIG = bpy.data.objects["Wisp_Rig"]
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
    d = dict(fwd=0.0, side=0.0, hover=0.0, lean=0.0, roll=0.0, yaw=0.0, puff=1.0, squash=1.0,
             flame=1.0, flame_lean=0.0, tail=0.0, arm_up=0.0, arm_fwd=0.0, reach=0.0, reach_up=0.0, swing=0.0, swing_side=0.0)
    d.update(kw); return d

def apply(p, f):
    pb = RIG.pose.bones
    for b in pb: b.rotation_mode = "QUATERNION"
    pb["root"].location = (0, 0, 0)
    pb["body"].location = lvec("body", (p["side"], -p["fwd"], p["hover"]))
    pb["body"].rotation_quaternion = lrot("body", -p["lean"], p["roll"], p["yaw"])
    pb["body"].scale = (p["puff"], p["puff"] * p["squash"], p["puff"])    # bone Y is up the body
    pb["flame"].scale = (p["flame"],) * 3
    pb["flame"].rotation_quaternion = lrot("flame", p["flame_lean"], 0.0, 0.0)
    pb["tail"].rotation_quaternion = lrot("tail", 0.0, 0.0, p["tail"])
    pb["arm"].rotation_quaternion = lrot("arm", 0.0, p["arm_up"], -p["arm_fwd"])
    # its ghostly arm stretches: the shoulder slides out (and up) so a raised lantern clears it
    pb["arm"].location = lvec("arm", (p["reach"], -p["reach"] * 0.6, p["reach_up"]))
    # the lantern hangs: it swings against the arm's lift so it stays upright, plus its swing
    pb["lantern"].rotation_quaternion = lrot("lantern", p["swing"], -p["arm_up"] + p["swing_side"], 0.0)
    for b in pb:
        for path in ("location", "rotation_quaternion", "scale"):
            b.keyframe_insert(path, frame=f, group=b.name)

def wave(t, period, a, phase=0.0): return a * math.sin(2 * math.pi * (t + phase) / period)

def floating(t):
    return dict(hover=wave(t, 48, 0.03), swing=wave(t, 48, D(6), 8), tail=wave(t, 32, D(18)),
                flame=1.0 + wave(t, 12, 0.08), flame_lean=wave(t, 16, D(8)), roll=wave(t, 96, D(3)))

def idle(t): return P(**floating(t))

def take_hit(t):
    return P(fwd=K([(0, 0), (3, -0.08), (12, -0.03), (24, 0)], t),
             lean=K([(0, 0), (3, D(-16)), (12, D(4)), (24, 0)], t),
             squash=K([(0, 1), (3, 0.85), (8, 1.08), (16, 1)], t),
             flame=K([(0, 1), (3, 0.6), (12, 1.1), (24, 1)], t),
             swing=K([(0, 0), (4, D(30)), (10, D(-18)), (18, D(8)), (24, 0)], t),
             hover=K([(0, 0), (3, 0.03), (24, 0)], t))

def spook(t):
    # Draws back small, then swells up huge at the foe with a flare of its flame: the fright at 12.
    return P(puff=K([(0, 1), (7, 0.85), (12, 1.35), (16, 1.3), (26, 1)], t),
             lean=K([(0, 0), (7, D(-12)), (12, D(14)), (26, 0)], t),
             fwd=K([(0, 0), (7, -0.04), (12, 0.08), (26, 0)], t),
             hover=K([(0, 0), (7, -0.03), (12, 0.06), (26, 0)], t),
             flame=K([(0, 1), (7, 0.7), (12, 1.4), (18, 1.2), (26, 1)], t),
             arm_up=K([(0, 0), (12, D(30)), (26, 0)], t), reach=K([(0, 0), (12, 0.06), (26, 0)], t),
             swing=K([(0, 0), (12, D(-25)), (18, D(12)), (26, 0)], t),
             tail=K([(0, 0), (7, D(-25)), (12, D(30)), (26, 0)], t))

def mend(t):
    # Lifts its lantern high and forward, the flame swelling: the light reaches its friend at 16.
    return P(arm_up=K([(0, 0), (10, D(35)), (16, D(40)), (26, D(35)), (34, 0)], t),
             arm_fwd=K([(0, 0), (10, D(30)), (26, D(30)), (34, 0)], t),
             reach=K([(0, 0), (10, 0.1), (26, 0.1), (34, 0)], t), reach_up=K([(0, 0), (10, 0.06), (26, 0.06), (34, 0)], t),
             hover=K([(0, 0), (16, 0.06), (26, 0.05), (34, 0)], t) + wave(t, 34, 0.0),
             lean=K([(0, 0), (16, D(-6)), (34, 0)], t),
             flame=K([(0, 1), (10, 1.1), (16, 1.3), (26, 1.15), (34, 1)], t),
             swing=K([(0, 0), (8, D(-15)), (16, D(10)), (24, D(-5)), (34, 0)], t),
             tail=wave(t, 17, D(20)))

def purify(t):
    # Rises with the lantern swung overhead in a circle, then a bright flare washes out at 18.
    a = K([(0, 0), (6, 0), (18, 1), (24, 1), (34, 0)], t)
    return P(arm_up=K([(0, 0), (10, D(45)), (18, D(55)), (26, D(45)), (34, 0)], t),
             reach=K([(0, 0), (10, 0.08), (26, 0.08), (34, 0)], t), reach_up=K([(0, 0), (10, 0.2), (18, 0.24), (26, 0.2), (34, 0)], t),
             hover=K([(0, 0), (12, 0.1), (18, 0.12), (26, 0.08), (34, 0)], t),
             yaw=K([(0, 0), (9, D(-20)), (18, D(20)), (26, 0), (34, 0)], t),
             puff=K([(0, 1), (14, 1.0), (18, 1.15), (24, 1.05), (34, 1)], t),
             flame=1.0 + 0.35 * a, swing_side=wave(t, 12, D(20)) * a, swing=wave(t, 12, D(20), 3) * a,
             tail=wave(t, 12, D(25)))

def die(t):
    # Wavers, then sinks to the ground on its side, its flame shrinking to nothing: down at 22.
    return P(hover=K([(0, 0), (6, 0.04), (22, -0.24), (26, -0.22), (54, -0.24)], t),
             roll=K([(0, 0), (8, D(8)), (22, D(-50)), (26, D(-44)), (54, D(-48))], t),
             lean=K([(0, 0), (22, D(10)), (54, D(10))], t),
             squash=K([(0, 1), (22, 0.88), (26, 0.94), (54, 0.9)], t),
             flame=K([(0, 1), (10, 0.8), (30, 0.15), (54, 0.01)], t),
             arm_up=K([(0, 0), (22, D(-30)), (54, D(-35))], t),
             swing=K([(0, 0), (22, D(25)), (30, D(-10)), (54, 0)], t))

def celebrate(t):
    c = t % 20
    return P(hover=K([(0, 0), (8, 0.14), (16, 0.02), (20, 0)], c), yaw=K([(0, 0), (20, D(360))], t % 40 if t < 20 else 0),
             arm_up=K([(0, D(10)), (8, D(45)), (20, D(10))], c), reach=K([(0, 0.0), (8, 0.06), (20, 0.0)], c), flame=1.1 + wave(t, 10, 0.1),
             swing=wave(t, 10, D(20)), tail=wave(t, 10, D(30)), puff=K([(0, 1), (8, 1.08), (20, 1)], c))

def glide(t):
    f = floating(t); f.update(lean=D(10), tail=wave(t, 12, D(30)), swing=D(14) + wave(t, 24, D(6)), flame_lean=D(-20))
    return f

def move_forward(t): return P(**glide(t))
def move_forward_root(t):
    p = P(**glide(t)); p["fwd"] = 0.3 * t / 24; return p

CLIPS = [
    ("Idle", 96, idle, []),
    ("TakeHit", 24, take_hit, [("recovered", 18)]),
    ("Spook", 26, spook, [("windup", 7), ("hit", 12), ("recovered", 20)]),
    ("Mend", 34, mend, [("windup", 10), ("shell", 16), ("recovered", 30)]),
    ("Purify", 34, purify, [("windup", 10), ("shell", 18), ("recovered", 30)]),
    ("Die", 54, die, [("hit_ground", 22), ("settled", 36)]),
    ("Celebrate", 40, celebrate, [("jump", 2), ("land", 16)]),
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
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "Wisp.glb"), use_selection=True, export_apply=True, export_format="GLB",
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_def_bones=False, export_skins=True, export_frame_range=False)

scene = bpy.context.scene; cam = scene.camera
a = math.radians(40); d = 3.8
cam.location = (math.sin(a) * d, -math.cos(a) * d, 0.6); cam.rotation_euler = Euler((math.radians(86), 0, a))
scene.render.resolution_x, scene.render.resolution_y = 420, 480
os.makedirs(os.path.join(HERE, "anim"), exist_ok=True)
KEYS = [("Spook", 7), ("Spook", 12), ("Mend", 16), ("Purify", 18), ("TakeHit", 3), ("Die", 40), ("Celebrate", 8), ("MoveForward", 6)]
for clip, f in KEYS:
    RIG.animation_data.action = bpy.data.actions[clip]
    scene.frame_set(f)
    scene.render.filepath = os.path.join(HERE, "anim", "%s_%02d.png" % (clip, f))
    bpy.ops.render.render(write_still=True)
print("WISP anim done")
