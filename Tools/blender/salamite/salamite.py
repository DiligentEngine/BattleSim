"""salamite.py: Salamite (BattleSim), form 1 of the salamander line (concepts/line-salamander.png):
a curious little salamander with a fiery tail. A big round head with a soft muzzle, glossy button
eyes, three gill fins each side, a chubby body on four short legs, and a thick tail that curls up
into a flame. One skinned mesh, faceted, with its rig and clips (creature_lib). It faces -Y.
Run: blender -b --factory-startup -P salamite.py   (writes Salamite.glb, Salamite.blend, Salamite_portrait.png and renders/)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from mathutils import Vector
from skin_lib import Builder, tube, ellipsoid, catmull, interp_list, rot_to, eul, smooth
from creature_lib import (E, merge, wave, bump, fin, flame as flame_of, tipped, underside, on_ellipsoid, paint, build)

# The line's colours (its sheet's palette), and the material each is: (name, toon, lit, shade) or
# (name, unlit, colour). The fins and flames glow (unlit), as Ember's spots do.
NAVY, NAVY_DARK = "#4b466f", "#3a3558"
CREAM = "#f1dfbf"
ORANGE, AMBER = "#f5893a", "#fbb144"
EYE, SHINE, IRIS = "#17132a", "#ffffff", "#6c5fae"
MATERIALS = {
    NAVY: ("Skin", "toon", "#4b466f", "#353052"),
    NAVY_DARK: ("Ink", "unlit", "#2a2542"),
    CREAM: ("Belly", "toon", "#f1dfbf", "#cdb690"),
    ORANGE: ("Fin", "unlit", "#f5893a"),
    AMBER: ("FinHi", "unlit", "#fbb144"),
    EYE: ("Eye", "toon", "#17132a", "#17132a"),
    IRIS: ("Iris", "toon", "#6c5fae", "#51468a"),
    SHINE: ("Glint", "unlit", "#ffffff"),
}


def flame(b, root, tips, width, bone, thick=0.014):
    flame_of(b, root, tips, width, bone, (ORANGE, AMBER), thick)


# Its bones: (name, head, tail, parent). fx_cast is where a spit leaves its mouth, fx_hit where a
# blow lands on it.
BONES = [
    ("Root",  (0, 0, 0),                (0, 0, 0.10),             None),
    ("Body",  (0, 0.130, 0.165),        (0, -0.085, 0.172),       "Root"),
    ("Head",  (0, -0.140, 0.225),       (0, -0.250, 0.350),       "Body"),
    # Where a spit or a breath leaves its mouth (BattleSim's CastSocket goes on it).
    ("fx_cast", (0, -0.455, 0.290),     (0, -0.515, 0.290),       "Head"),
    ("Tail1", (0, 0.150, 0.150),        (0.015, 0.270, 0.105),    "Body"),
    ("Tail2", (0.015, 0.270, 0.105),    (0.040, 0.380, 0.105),    "Tail1"),
    ("Tail3", (0.040, 0.380, 0.105),    (0.050, 0.470, 0.240),    "Tail2"),
    ("LegFL", (-0.088, -0.075, 0.135),  (-0.128, -0.089, 0.024),  "Body"),
    ("LegFR", (0.088, -0.075, 0.135),   (0.128, -0.089, 0.024),   "Body"),
    ("LegBL", (-0.088, 0.120, 0.135),   (-0.128, 0.106, 0.024),   "Body"),
    ("LegBR", (0.088, 0.120, 0.135),    (0.128, 0.106, 0.024),    "Body"),
]
BONES.insert(2, ("fx_hit", (0, 0.020, 0.180), (0, -0.080, 0.180), "Body"))


# ---- poses ----
def wag(t, amp, k=1.0, lift=0.0):
    """The tail swinging side to side, each bone a little behind the last; `lift` raises it."""
    return {"Tail1": E(x=lift * 0.4, z=amp * 0.5 * wave(t, k)),
            "Tail2": E(x=lift * 0.3, z=amp * 0.8 * wave(t, k, -0.12)),
            "Tail3": E(x=lift * 0.3, z=amp * wave(t, k, -0.24))}


def legs(front=0.0, back=0.0):
    """The legs swung about X: positive forward under the body."""
    return {"LegFL": E(x=front), "LegFR": E(x=front), "LegBL": E(x=back), "LegBR": E(x=back)}


def pitch(deg):
    """The body tipped nose-up by `deg` about its hips, the hind legs kept under it."""
    return {"Body": E(x=-deg), "LegBL": E(x=deg), "LegBR": E(x=deg)}


def c_idle(t):
    breathe = wave(t)
    return merge({"root": Vector((0, 0, 0.005 * breathe)), "Body": E(x=-1.5 * breathe),
                      "Head": E(x=-2.5 * wave(t, 1, -0.1) + 1.0, y=3.0 * wave(t, 1, 0.25), z=4.0 * wave(t, 1, 0.1))},
                     wag(t, 14.0, 1.0, lift=-3.0 * breathe), legs(1.5 * breathe, 1.5 * breathe))


def c_hit(t):
    k = bump(t, 0.0, 0.18, 0.30, 1.0)
    return merge({"root": Vector((0, 0.070 * k, 0.012 * k)), "Head": E(x=-22 * k, y=10 * k)},
                     pitch(9 * k), legs(-14 * k, 0), wag(t, 20 * k, 2.0, lift=-12 * k))


def c_die(t):
    k = smooth(min(1.0, t / 0.55))          # tips over
    settle = bump(t, 0.50, 0.62, 0.62, 0.80) * 0.5  # a small bounce as it lands
    return merge({"root": Vector((0.05 * k, 0.03 * k, -0.045 * k + 0.02 * settle)),
                      "Root": E(y=84 * k - 6 * settle), "Head": E(x=8 * k, y=-10 * k, z=-14 * k)},
                     {"LegFL": E(x=18 * k), "LegFR": E(x=-10 * k), "LegBL": E(x=-16 * k), "LegBR": E(x=12 * k)},
                     {"Tail1": E(z=10 * k), "Tail2": E(x=10 * k, z=14 * k), "Tail3": E(x=24 * k, z=10 * k)})


def c_melee(t):
    back = bump(t, 0.0, 0.22, 0.28, 0.42)           # gathers itself
    go = bump(t, 0.30, 0.46, 0.56, 0.90)            # and lunges
    return merge({"root": Vector((0, 0.060 * back - 0.300 * go, -0.020 * back + 0.050 * go * (1 - go) * 4)),
                      "Head": E(x=10 * back - 22 * go)},
                     pitch(-8 * back + 6 * go), legs(20 * back - 30 * go, -14 * back + 28 * go),
                     wag(t, 10 + 14 * go, 2.0, lift=-16 * go))


def c_projectile(t):
    rear = bump(t, 0.0, 0.25, 0.36, 0.52)           # head back, drawing breath
    spit = bump(t, 0.40, 0.52, 0.66, 0.95)          # thrown forward
    return merge({"root": Vector((0, 0.030 * rear - 0.050 * spit, 0)),
                      "Head": E(x=-26 * rear + 16 * spit)},
                     pitch(10 * rear - 6 * spit), legs(-8 * rear + 10 * spit, 0),
                     wag(t, 8, 2.0, lift=-20 * rear - 10 * spit))


def c_spell(t):
    up = bump(t, 0.0, 0.28, 0.70, 1.0)              # rears up on its hind legs
    return merge({"root": Vector((0, 0.020 * up, 0.010 * up)), "Head": E(x=14 * up + 3 * wave(t, 3) * up)},
                     pitch(34 * up), legs(-30 * up + 8 * wave(t, 3) * up, 0),
                     wag(t, 10 + 16 * up, 3.0, lift=-26 * up))


def c_arrive(t):
    hop = math.sin(math.pi * min(1.0, t / 0.55)) if t < 0.55 else 0.0
    land = bump(t, 0.52, 0.62, 0.66, 0.90)
    return merge({"root": Vector((0, 0, 0.200 * hop - 0.018 * land)), "Head": E(x=-12 * hop + 8 * land)},
                     pitch(8 * hop - 4 * land), legs(18 * hop, -18 * hop), wag(t, 22, 3.0, lift=-18 * hop))


def c_celebrate(t):
    """Two happy hops, head up, tail wagging hard; loops."""
    hop = abs(math.sin(2 * math.pi * t))
    return merge({"root": Vector((0, 0, 0.110 * hop)), "Head": E(x=-16 - 8 * hop, y=8 * wave(t, 2))},
                     pitch(6 + 8 * hop), legs(-16 * hop, 0), wag(t, 30, 4.0, lift=-22))


def c_walk(t):
    """A trot in place: the legs in diagonal pairs, the body swaying over them, the tail trailing; loops."""
    a, b = 24 * wave(t), 24 * wave(t, 1, 0.5)
    return merge({"root": Vector((0, 0, 0.008 * abs(wave(t, 1, 0.25)))),
                      "Body": E(z=4 * wave(t)), "Head": E(x=-3, z=-5 * wave(t))},
                     {"LegFL": E(x=a), "LegBR": E(x=a), "LegFR": E(x=b), "LegBL": E(x=b)},
                     wag(t, 12, 1.0, lift=-6))


# The clips the games play, named for what they are (Lumin Arena: Tools/art.py --own; BattleSim: its


# The clips: (name, pose at t, frames at 30 a second, loops, [(event, frame)]); the three attacks are
# its card's skills (Nip, Flame Spit, Tail Flare).
CLIPS = [
    ("Idle", c_idle, 54, True, []),
    ("Arrive", c_arrive, 26, False, [("land", 14), ("arrived", 24)]),
    ("TakeHit", c_hit, 16, False, [("recovered", 15)]),
    ("Nip", c_melee, 24, False, [("windup", 6), ("hit", 11), ("recovered", 22)]),
    ("FlameSpit", c_projectile, 26, False, [("windup", 8), ("projectile", 13), ("recovered", 24)]),
    ("TailFlare", c_spell, 36, False, [("windup", 10), ("hit", 18), ("recovered", 34)]),
    ("Die", c_die, 34, False, [("hit_ground", 19), ("settled", 28)]),
    ("Celebrate", c_celebrate, 40, True, [("jump", 1), ("land", 20)]),
    ("MoveForward", c_walk, 20, True, [("foot_left", 0), ("foot_right", 10)]),
]


# ---- the model ----
def salamite():
    """Form 1 of the salamander line: a curious little salamander with a fiery tail. A big round
    head with a soft muzzle, glossy button eyes, three gill fins each side, a chubby body on four
    short legs, and a thick tail that curls up into a flame. Faceted, as its sheet is."""
    b = Builder("Salamite", {n: (h, t) for n, h, t, _ in BONES})
    tailw = b.chain(["Body", "Tail1", "Tail2", "Tail3"], power=5.0)

    # The body: a short, chubby barrel from the chest to the hips, cream underneath.
    spine = catmull([(0, -0.085, 0.170), (0, 0.020, 0.178), (0, 0.130, 0.160)], 5)
    radii = interp_list([(0.112, 0.100), (0.128, 0.112), (0.108, 0.094)], 5)
    b.add(tube(spine, radii, segs=10, up=(0, 0, 1)), NAVY, "Body")
    underside(b, spine, radii, CREAM, "Body", drop=0.014, narrow=0.78, segs=10)
    # Its chest, up to the throat.
    b.add(ellipsoid((0, -0.178, 0.188), (0.084, 0.078, 0.112), 8, 5, rot=eul(x=32)), CREAM, {"Head": 0.4, "Body": 0.6})

    # The tail: thick at the hips, sweeping back, then curling up to where the flame sits.
    tail = catmull([(0, 0.150, 0.150), (0.015, 0.270, 0.105), (0.040, 0.380, 0.105), (0.055, 0.455, 0.165),
                    (0.050, 0.470, 0.240)], 9)
    radii = interp_list([(0.092, 0.082), (0.072, 0.060), (0.050, 0.042), (0.034, 0.030), (0.022, 0.020)], 9)
    b.add(tube(tail, radii, segs=8, up=(0, 0, 1)), NAVY, tailw)
    underside(b, tail[:6], radii[:6], CREAM, tailw, drop=0.010, narrow=0.78, segs=8)
    # Its flame: a broad one from the tail's tip, three tongues fanned up and back, and a lick below.
    tip = Vector((0.050, 0.468, 0.225))
    flame(b, tip, [((0.062, 0.560, 0.470), (0, 0.045, 0.0)),
                   ((0.070, 0.700, 0.385), (0, 0.030, -0.030)),
                   ((0.050, 0.420, 0.430), (0, -0.045, 0.010)),
                   ((0.070, 0.690, 0.255), (0, 0.010, -0.035))], 0.082, "Tail3", thick=0.022)
    # Little flames along its back: one over the hips, two down the tail.
    for root, end, w, bone in (((0, 0.060, 0.268), (0, 0.130, 0.345), 0.030, "Body"),
                               ((0.004, 0.190, 0.222), (0.010, 0.275, 0.262), 0.028, "Tail1"),
                               ((0.024, 0.315, 0.156), (0.036, 0.395, 0.196), 0.024, "Tail2")):
        tipped(b, fin(root, end, w, 0.016, (0, 0, 0.012), (1, 0, 0), n=6), ORANGE, AMBER, root, end, bone, 0.55)

    # The head: big and round, wider than tall, with a soft muzzle; cream from the lip line down.
    head = Vector((0, -0.245, 0.345))
    s = len(b.F)
    b.add(ellipsoid(head, (0.190, 0.176, 0.150), 14, 9), NAVY, "Head")
    mc, mr = head + Vector((0, -0.075, -0.052)), (0.158, 0.135, 0.092)
    b.add(ellipsoid(mc, mr, 12, 7), NAVY, "Head")
    paint(b, s, lambda c: c.z < head.z - 0.046 and c.y < head.y + 0.090, CREAM)
    # The neck, under the head, joining it to the shoulders.
    b.add(tube([(0, -0.205, 0.255), (0, -0.115, 0.200)], [(0.096, 0.084), (0.106, 0.094)], segs=10, up=(0, 0, 1)),
          NAVY, {"Head": 0.5, "Body": 0.5})

    # The eyes: big glossy buttons set wide on the front of the head, a violet ring round each,
    # with a large shine and a small one.
    for sx in (-1, 1):
        out = Vector((sx * 0.50, -0.86, 0.06)).normalized()
        at = on_ellipsoid(head, (0.190, 0.176, 0.150), Vector((sx * 0.56, -0.82, -0.02))) - out * 0.006
        R = rot_to(out)
        side = Vector((sx, 0, 0)) - out * out.x * sx
        b.add(ellipsoid(at - out * 0.004, (0.058, 0.060, 0.014), 12, 6, rot=R), IRIS, "Head")
        b.add(ellipsoid(at, (0.050, 0.052, 0.020), 12, 6, rot=R), EYE, "Head")
        b.add(ellipsoid(at + out * 0.018 - side * 0.016 + Vector((0, 0, 0.020)), (0.015, 0.015, 0.006), 8, 4, rot=R),
              SHINE, "Head")
        b.add(ellipsoid(at + out * 0.019 + side * 0.014 + Vector((0, 0, -0.016)), (0.007, 0.007, 0.004), 6, 4, rot=R),
              SHINE, "Head")
    # The marks on its brow: one in the middle, a smaller one either side.
    for x, y, r in ((0, -0.060, 0.034), (-0.075, -0.020, 0.020), (0.075, -0.020, 0.020)):
        at = on_ellipsoid(head, (0.190, 0.176, 0.150), Vector((x, y, 0.150)))
        b.add(ellipsoid(at, (r, r * 1.15, 0.010), 8, 4, rot=rot_to(at - head)), ORANGE, "Head")
    # A small smile: a thin dark line along the lip.
    lip = [on_ellipsoid(mc, mr, (math.sin(a), -math.cos(a), -0.02 - 0.10 * math.cos(a * 2.2))) for a in
           (math.radians(d) for d in (-34, -22, -11, 0, 11, 22, 34))]
    b.add(tube(lip, [0.002, 0.004, 0.0045, 0.0045, 0.0045, 0.004, 0.002], segs=5), NAVY_DARK, "Head")

    # The gills: three fins each side of the head, fanned up, out and back, amber at their tips.
    for sx in (-1, 1):
        root = head + Vector((sx * 0.165, 0.030, 0.005))
        for tip, w in (((sx * 0.300, 0.075, 0.150), 0.044), ((sx * 0.345, 0.090, 0.030), 0.050),
                       ((sx * 0.295, 0.085, -0.080), 0.040)):
            t = head + Vector(tip)
            tipped(b, fin(root, t, w, 0.016, (0, 0.010, 0), (0, 1, 0), n=6), ORANGE, AMBER, root, t, "Head", 0.62)

    # The legs: four short, sturdy ones, splayed a little, on cream feet with three toes.
    for name, sx, y in (("LegFL", -1, -0.075), ("LegFR", 1, -0.075), ("LegBL", -1, 0.120), ("LegBR", 1, 0.120)):
        hip = Vector((sx * 0.088, y, 0.135))
        foot = Vector((sx * 0.128, y - 0.014, 0.024))
        b.add(tube([hip, (hip + foot) / 2 + Vector((sx * 0.014, 0, 0)), foot + Vector((0, 0, 0.014))],
                   [0.056, 0.048, 0.044], segs=8), NAVY, name)
        b.add(ellipsoid(foot + Vector((0, -0.016, 0)), (0.046, 0.056, 0.024), 8, 4), NAVY, name)
        for k in (-1, 0, 1):
            b.add(ellipsoid(foot + Vector((k * 0.026, -0.064 + abs(k) * 0.012, -0.004)), (0.015, 0.024, 0.016), 6, 4),
                  CREAM, name)
    return b



if __name__ == "__main__":
    # Modelled small (0.5 m to the top of its head) and made 1.5 times that, beside Ember's 0.85 m.
    build("Salamite", HERE, salamite, MATERIALS, BONES, CLIPS, scale=1.5,
          portrait=((0, -0.235, 0.330), 0.62), render="--no-render" not in sys.argv)
