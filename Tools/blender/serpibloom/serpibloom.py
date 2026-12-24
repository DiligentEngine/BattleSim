"""serpibloom.py: Serpibloom (BattleSim), form 1 of the serpent line (concepts/line-serpent.png): a
gentle serpent with a budding bloom. A green back over a cream belly, its neck risen from a body
that winds along the ground, a round head with dark button eyes under a crest of leaves and petals,
and a pink bud at the tip of its tail. One skinned mesh, faceted, with its rig and clips
(creature_lib). It faces -Y.
Run: blender -b --factory-startup -P serpibloom.py   (writes Serpibloom.glb, Serpibloom.blend and renders/)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib")):
    sys.path.insert(0, lib)
from mathutils import Vector
from skin_lib import Builder, tube, ellipsoid, catmull, interp_list, rot_to, smooth
from creature_lib import E, merge, wave, bump, fin, tipped, on_ellipsoid, paint, build

# The line's colours (its sheet's palette) and the material each is.
CREAM = "#f3e8c8"
GREEN, DGREEN, LIME = "#93cb68", "#4f9a4c", "#d2e28c"
PINK, ROSE = "#f590b2", "#e0588c"
EYE, SHINE, INK = "#18261a", "#ffffff", "#2f5a34"
MATERIALS = {
    GREEN: ("Skin", "toon", "#93cb68", "#62a352"),
    CREAM: ("Belly", "toon", "#f3e8c8", "#cfc09a"),
    DGREEN: ("Leaf", "toon", "#4f9a4c", "#397a3c"),
    LIME: ("LeafHi", "toon", "#d2e28c", "#a9c06a"),
    PINK: ("Petal", "toon", "#f590b2", "#d86a94"),
    ROSE: ("PetalDeep", "toon", "#e0588c", "#b84474"),
    EYE: ("Eye", "toon", "#18261a", "#18261a"),
    SHINE: ("Glint", "unlit", "#ffffff"),
    INK: ("Ink", "unlit", "#2f5a34"),
}

# Its bones: (name, head, tail, parent): the chest on the ground, the neck up from it in two, the
# body trailing behind in three, and the tail's tip (the bud) turned up.
BONES = [
    ("Root",  (0, 0, 0),                (0, 0, 0.10),             None),
    ("Body",  (0.020, 0.030, 0.078),    (0, -0.085, 0.090),       "Root"),
    ("fx_hit", (0, -0.190, 0.200),      (0, -0.290, 0.200),       "Body"),
    ("Neck1", (0, -0.105, 0.100),       (0, -0.115, 0.205),       "Body"),
    ("Neck2", (0, -0.115, 0.205),       (0, -0.112, 0.300),       "Neck1"),
    ("Head",  (0, -0.112, 0.300),       (0, -0.165, 0.385),       "Neck2"),
    ("fx_cast", (0, -0.345, 0.350),     (0, -0.405, 0.350),       "Head"),
    ("Tail1", (0.020, 0.030, 0.078),    (0.080, 0.150, 0.066),    "Body"),
    ("Tail2", (0.080, 0.150, 0.066),    (-0.070, 0.380, 0.050),   "Tail1"),
    ("Tail3", (-0.070, 0.380, 0.050),   (0.045, 0.570, 0.080),    "Tail2"),
    ("Tail4", (0.045, 0.570, 0.080),    (0.050, 0.600, 0.185),    "Tail3"),
]


# ---- poses ----
def slither(t, amp, k=1.0):
    """The body behind the chest winding side to side, each bone behind the last."""
    return {"Tail1": E(z=amp * 0.6 * wave(t, k)), "Tail2": E(z=-amp * wave(t, k, -0.15)),
            "Tail3": E(z=amp * wave(t, k, -0.30))}


def neck(lean=0.0, curl=0.0, head=0.0):
    """The neck leaned forward by `lean` at its base and `curl` above it, the head tipped down by `head`."""
    return {"Neck1": E(x=lean), "Neck2": E(x=curl), "Head": E(x=head)}


def c_idle(t):
    w = wave(t)
    return merge(neck(2.0 * w, -3.0 * w, 1.5 * w), {"Neck1": E(y=3.0 * wave(t, 1, 0.25)), "Head": E(z=4.0 * wave(t, 1, 0.1))},
                 slither(t, 5.0), {"Tail4": E(x=-6.0 * wave(t, 1, 0.3), y=5.0 * w)})


def c_hit(t):
    k = bump(t, 0.0, 0.18, 0.30, 1.0)
    return merge({"root": Vector((0, 0.050 * k, 0))}, neck(-20 * k, -12 * k, -10 * k), {"Head": E(y=10 * k)},
                 slither(t, 10 * k, 2.0), {"Tail4": E(x=-18 * k)})


def c_die(t):
    k = smooth(min(1.0, t / 0.55))                  # sinks to the ground
    settle = bump(t, 0.50, 0.62, 0.62, 0.80)
    return merge({"Neck1": E(x=44 * k - 4 * settle, y=26 * k), "Neck2": E(x=38 * k, y=22 * k), "Head": E(x=16 * k, y=24 * k)},
                 {"Tail1": E(z=8 * k), "Tail2": E(z=-10 * k), "Tail3": E(z=8 * k), "Tail4": E(x=-80 * k, y=20 * k)})


def c_melee(t):
    back = bump(t, 0.0, 0.22, 0.28, 0.42)           # draws its neck back
    go = bump(t, 0.30, 0.46, 0.56, 0.90)            # and strikes
    return merge({"root": Vector((0, 0.050 * back - 0.260 * go, 0))},
                 neck(-22 * back + 40 * go, -10 * back + 22 * go, 14 * back - 44 * go), slither(t, 8 + 10 * go, 2.0),
                 {"Tail4": E(x=-14 * go)})


def c_projectile(t):
    rear = bump(t, 0.0, 0.25, 0.36, 0.52)           # head back
    spit = bump(t, 0.40, 0.52, 0.66, 0.95)          # thrown forward
    return merge({"root": Vector((0, 0.020 * rear - 0.040 * spit, 0))},
                 neck(-16 * rear + 16 * spit, -8 * rear + 8 * spit, -8 * rear + 4 * spit), slither(t, 5, 2.0))


def c_spell(t):
    up = bump(t, 0.0, 0.28, 0.70, 1.0)              # rises tall and sways, its bud lifted and shaking
    return merge(neck(-6 * up, -6 * up, 8 * up), {"Neck1": E(y=10 * wave(t, 3) * up), "Neck2": E(y=-8 * wave(t, 3) * up)},
                 slither(t, 6 + 6 * up, 3.0), {"Tail3": E(x=26 * up), "Tail4": E(x=-10 * up, y=16 * wave(t, 5) * up)})


def c_arrive(t):
    hop = math.sin(math.pi * min(1.0, t / 0.55)) if t < 0.55 else 0.0
    land = bump(t, 0.52, 0.62, 0.66, 0.90)
    return merge({"root": Vector((0, 0, 0.200 * hop - 0.012 * land))}, neck(-10 * hop + 12 * land, 8 * land, 6 * hop),
                 slither(t, 14, 3.0), {"Tail3": E(x=20 * hop), "Tail4": E(x=-16 * hop)})


def c_celebrate(t):
    """Bobs and sways, its bud waving; loops."""
    hop = abs(math.sin(2 * math.pi * t))
    return merge({"root": Vector((0, 0, 0.070 * hop))}, neck(-6 - 4 * hop, -4, -8),
                 {"Neck1": E(y=12 * wave(t, 2)), "Head": E(y=-8 * wave(t, 2))}, slither(t, 10, 2.0),
                 {"Tail3": E(x=22), "Tail4": E(y=20 * wave(t, 4))})


def c_walk(t):
    """Slithers in place: the body winding, the neck held steady against it; loops."""
    return merge({"Body": E(z=5 * wave(t)), "Neck1": E(x=6, z=-5 * wave(t)), "Head": E(x=-4)}, slither(t, 16))


# The clips: (name, pose at t, frames at 30 a second, loops, [(event, frame)]); the three skills are
# its card's (Vine Snap, Entangle, Pollen Burst).
CLIPS = [
    ("Idle", c_idle, 54, True, []),
    ("Arrive", c_arrive, 26, False, [("land", 14), ("arrived", 24)]),
    ("TakeHit", c_hit, 16, False, [("recovered", 15)]),
    ("VineSnap", c_melee, 24, False, [("windup", 6), ("hit", 11), ("recovered", 22)]),
    ("Entangle", c_projectile, 26, False, [("windup", 8), ("hit", 13), ("recovered", 24)]),
    ("PollenBurst", c_spell, 36, False, [("windup", 10), ("hit", 18), ("recovered", 34)]),
    ("Die", c_die, 34, False, [("hit_ground", 19), ("settled", 28)]),
    ("Celebrate", c_celebrate, 40, True, [("jump", 1), ("land", 20)]),
    ("MoveForward", c_walk, 20, True, [("foot_left", 0), ("foot_right", 10)]),
]


# ---- the model ----
def belly(b, path, radii, col, w, drop, narrow, segs):
    """The lighter belly of a body that rears up: the same path moved `drop` toward its belly side
    (down where it lies, forward where it rises: carried along the path from its first point) and
    narrower, so it shows along the belly alone."""
    P = [Vector(p) for p in path]
    T = [((P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()) for i in range(len(P))]
    d = Vector((0, 0, -1))
    out = []
    for i, p in enumerate(P):
        if i:
            d = T[i - 1].rotation_difference(T[i]) @ d
        out.append(p + d * drop)
    b.add(tube(out, [(rx * narrow, ry) for rx, ry in radii], segs=segs, up=(0, 0, 1)), col, w)


def serpibloom():
    b = Builder("Serpibloom", {n: (h, t) for n, h, t, _ in BONES})
    bodyw = b.chain(["Tail4", "Tail3", "Tail2", "Tail1", "Body", "Neck1", "Neck2", "Head"], power=5.0)

    # The body: one length from the tail's upturned tip, winding along the ground to the chest, and
    # up the neck; green above, cream along the belly.
    path = catmull([(0.050, 0.600, 0.175), (0.046, 0.575, 0.085), (-0.020, 0.490, 0.046), (-0.070, 0.380, 0.050),
                    (0.020, 0.270, 0.058), (0.080, 0.150, 0.066), (0.035, 0.030, 0.076), (0, -0.070, 0.088),
                    (0, -0.118, 0.150), (0, -0.114, 0.230), (0, -0.118, 0.315)], 30)
    radii = interp_list([(0.014, 0.014), (0.022, 0.021), (0.032, 0.030), (0.044, 0.041), (0.056, 0.052), (0.068, 0.062),
                         (0.080, 0.072), (0.088, 0.080), (0.078, 0.074), (0.066, 0.064), (0.060, 0.058)], 30)
    b.add(tube(path, radii, segs=10, up=(0, 0, 1)), GREEN, bodyw)
    belly(b, path[6:], radii[6:], CREAM, bodyw, 0.016, 0.86, 10)
    # Leaves lying back along it, darker than its skin.
    for root, end, w, bone in (((0.040, 0.040, 0.140), (0.085, 0.150, 0.150), 0.034, "Tail1"),
                               ((0.070, 0.170, 0.120), (0.020, 0.290, 0.125), 0.030, "Tail2"),
                               ((-0.020, 0.300, 0.105), (-0.085, 0.400, 0.105), 0.026, "Tail2"),
                               ((0, -0.060, 0.240), (0, 0.030, 0.215), 0.030, "Neck1")):
        tipped(b, fin(root, end, w, 0.014, (0, 0, 0.012), (0, 0, 1), n=6), DGREEN, GREEN, root, end, bone, 0.60)

    # The bud at its tail's tip: pink petals closed round a deeper heart, on two small leaves.
    tip = Vector((0.050, 0.600, 0.175))
    for end, w, col, hi in (((0.050, 0.625, 0.345), 0.050, ROSE, PINK), ((-0.030, 0.600, 0.320), 0.046, PINK, ROSE),
                            ((0.130, 0.610, 0.320), 0.046, PINK, ROSE), ((0.040, 0.690, 0.310), 0.044, PINK, ROSE),
                            ((0.060, 0.535, 0.305), 0.042, PINK, ROSE)):
        e = Vector(end)
        out = (e - tip); out.z = 0
        tipped(b, fin(tip, e, w, 0.016, out * 0.22, out if out.length > 0.01 else (0, 1, 0), n=7), col, hi, tip, e, "Tail4", 0.62)
    for end in ((-0.030, 0.560, 0.190), (0.125, 0.640, 0.190)):
        b.add(fin(tip - Vector((0, 0, 0.020)), end, 0.030, 0.012, (0, 0, -0.012), (0, 0, 1), n=6), DGREEN, "Tail4", smooth=False)

    # The head: round, with a short soft snout; green above, cream from the lip line down.
    head = Vector((0, -0.170, 0.385))
    hr = (0.112, 0.124, 0.098)
    s = len(b.F)
    b.add(ellipsoid(head, hr, 14, 9), GREEN, "Head")
    mc, mr = head + Vector((0, -0.088, -0.026)), (0.080, 0.086, 0.060)
    b.add(ellipsoid(mc, mr, 12, 7), GREEN, "Head")
    paint(b, s, lambda c: c.z < head.z - 0.030 and c.y < head.y + 0.050, CREAM)
    # The eyes: dark glossy buttons on the sides of its face, a big shine and a small one.
    for sx in (-1, 1):
        out = Vector((sx * 0.70, -0.70, 0.08)).normalized()
        at = on_ellipsoid(head, hr, Vector((sx * 0.74, -0.66, 0.10))) - out * 0.005
        R = rot_to(out)
        side = Vector((sx, 0, 0)) - out * out.x * sx
        b.add(ellipsoid(at, (0.034, 0.038, 0.016), 12, 6, rot=R), EYE, "Head")
        b.add(ellipsoid(at + out * 0.014 - side * 0.010 + Vector((0, 0, 0.014)), (0.011, 0.011, 0.005), 8, 4, rot=R), SHINE, "Head")
        b.add(ellipsoid(at + out * 0.015 + side * 0.010 + Vector((0, 0, -0.011)), (0.005, 0.005, 0.003), 6, 4, rot=R), SHINE, "Head")
    # A small smile.
    lip = [on_ellipsoid(mc, mr, (math.sin(a), -math.cos(a), -0.10 - 0.12 * math.cos(a * 2.2))) for a in
           (math.radians(d) for d in (-36, -24, -12, 0, 12, 24, 36))]
    b.add(tube(lip, [0.0015, 0.003, 0.0034, 0.0034, 0.0034, 0.003, 0.0015], segs=5), INK, "Head")

    # Its crest: a tall leaf on its crown with a smaller one either side, swept up and back, and
    # two pink petals fanned out behind each cheek.
    crown = head + Vector((0, 0.030, 0.075))
    for tip, w, col, hi in (((0, 0.200, 0.250), 0.052, GREEN, LIME), ((-0.095, 0.170, 0.160), 0.040, DGREEN, GREEN),
                            ((0.095, 0.170, 0.160), 0.040, DGREEN, GREEN)):
        e = head + Vector(tip)
        tipped(b, fin(crown, e, w, 0.016, (0, -0.020, 0.030), (0, -0.5, 1), n=7), col, hi, crown, e, "Head", 0.60)
    for sx in (-1, 1):
        root = head + Vector((sx * 0.085, 0.060, 0.020))
        for tip, w in (((sx * 0.215, 0.150, 0.105), 0.040), ((sx * 0.225, 0.140, -0.010), 0.034)):
            e = head + Vector(tip)
            tipped(b, fin(root, e, w, 0.014, (0, 0.012, 0), (0, 1, 0), n=6), PINK, ROSE, root, e, "Head", 0.60)
    return b


if __name__ == "__main__":
    build("Serpibloom", HERE, serpibloom, MATERIALS, BONES, CLIPS, scale=1.5, render="--no-render" not in sys.argv)
