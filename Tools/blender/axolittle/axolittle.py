"""axolittle.py: Axolittle (BattleSim), form 1 of the axolotl dragon line (concepts/line-axolotl.png):
a curious little dragon with axolotl gills. Pale pink all over, a wide round head with dark button
eyes and a soft smile, three feathery pink gills each side, a slim body on four short legs, and a
long tail ending in a pink and lilac fin. One skinned mesh, faceted, with its rig and clips
(creature_lib); it moves as Salamite does (salamite.py's poses). It faces -Y.
Run: blender -b --factory-startup -P axolittle.py   (writes Axolittle.glb, Axolittle.blend and renders/)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for lib in (os.path.join(HERE, "..", "lib"), os.path.join(HERE, "..", "..", "lib"), os.path.join(HERE, "..", "salamite")):
    sys.path.insert(0, lib)
from mathutils import Vector
from skin_lib import Builder, tube, ellipsoid, catmull, interp_list, rot_to, eul
from creature_lib import fin, tipped, on_ellipsoid, build
from salamite import c_idle, c_hit, c_die, c_melee, c_projectile, c_spell, c_arrive, c_celebrate, c_walk

# The line's colours (its sheet's palette) and the material each is.
PALE, BELLY = "#f3dfe8", "#fdf4f5"
PINK, MAGENTA = "#e678b4", "#c2509f"
LILAC, VIOLET = "#ab80dc", "#7a5cc8"
EYE, SHINE, INK = "#241a38", "#ffffff", "#9a6890"
MATERIALS = {
    PALE: ("Skin", "toon", "#f3dfe8", "#d6bcd6"),
    BELLY: ("Belly", "toon", "#fdf4f5", "#e4d0dc"),
    PINK: ("Gill", "toon", "#e678b4", "#c2509f"),
    MAGENTA: ("GillTip", "toon", "#c2509f", "#9c3c84"),
    LILAC: ("Fin", "toon", "#ab80dc", "#8460c0"),
    VIOLET: ("FinTip", "toon", "#7a5cc8", "#5c44a4"),
    EYE: ("Eye", "toon", "#241a38", "#241a38"),
    SHINE: ("Glint", "unlit", "#ffffff"),
    INK: ("Ink", "unlit", "#9a6890"),
}

# Its bones: (name, head, tail, parent), Salamite's with a longer, lower tail.
BONES = [
    ("Root",  (0, 0, 0),                (0, 0, 0.10),             None),
    ("Body",  (0, 0.130, 0.165),        (0, -0.085, 0.172),       "Root"),
    ("fx_hit", (0, 0.020, 0.180),       (0, -0.080, 0.180),       "Body"),
    ("Head",  (0, -0.140, 0.225),       (0, -0.250, 0.340),       "Body"),
    ("fx_cast", (0, -0.440, 0.300),     (0, -0.500, 0.300),       "Head"),
    ("Tail1", (0, 0.150, 0.150),        (0.020, 0.290, 0.100),    "Body"),
    ("Tail2", (0.020, 0.290, 0.100),    (0.050, 0.420, 0.085),    "Tail1"),
    ("Tail3", (0.050, 0.420, 0.085),    (0.070, 0.540, 0.125),    "Tail2"),
    ("LegFL", (-0.078, -0.075, 0.130),  (-0.116, -0.089, 0.022),  "Body"),
    ("LegFR", (0.078, -0.075, 0.130),   (0.116, -0.089, 0.022),   "Body"),
    ("LegBL", (-0.078, 0.120, 0.130),   (-0.116, 0.106, 0.022),   "Body"),
    ("LegBR", (0.078, 0.120, 0.130),    (0.116, 0.106, 0.022),    "Body"),
]

# The clips: (name, pose at t, frames at 30 a second, loops, [(event, frame)]); the three skills are
# its card's (Tail Slap, Bubble Shot, Healing Mist: a guard, landing at "shell").
CLIPS = [
    ("Idle", c_idle, 54, True, []),
    ("Arrive", c_arrive, 26, False, [("land", 14), ("arrived", 24)]),
    ("TakeHit", c_hit, 16, False, [("recovered", 15)]),
    ("TailSlap", c_melee, 24, False, [("windup", 6), ("hit", 11), ("recovered", 22)]),
    ("BubbleShot", c_projectile, 26, False, [("windup", 8), ("projectile", 13), ("recovered", 24)]),
    ("HealingMist", c_spell, 36, False, [("windup", 10), ("shell", 18), ("recovered", 34)]),
    ("Die", c_die, 34, False, [("hit_ground", 19), ("settled", 28)]),
    ("Celebrate", c_celebrate, 40, True, [("jump", 1), ("land", 20)]),
    ("MoveForward", c_walk, 20, True, [("foot_left", 0), ("foot_right", 10)]),
]


def axolittle():
    b = Builder("Axolittle", {n: (h, t) for n, h, t, _ in BONES})
    tailw = b.chain(["Body", "Tail1", "Tail2", "Tail3"], power=5.0)

    # The body: slim and soft, a lighter belly under it.
    spine = catmull([(0, -0.085, 0.165), (0, 0.020, 0.172), (0, 0.130, 0.155)], 5)
    radii = interp_list([(0.096, 0.090), (0.108, 0.098), (0.092, 0.082)], 5)
    b.add(tube(spine, radii, segs=10, up=(0, 0, 1)), PALE, "Body")
    b.add(tube([Vector(p) + Vector((0, 0, -0.012)) for p in spine], [(rx * 0.74, ry) for rx, ry in radii], segs=10, up=(0, 0, 1)),
          BELLY, "Body")
    b.add(ellipsoid((0, -0.172, 0.182), (0.074, 0.070, 0.100), 8, 5, rot=eul(x=32)), BELLY, {"Head": 0.4, "Body": 0.6})
    # Pink diamonds on its flanks, two a side.
    for sx in (-1, 1):
        for y, z, r in ((0.000, 0.205, 0.020), (0.075, 0.180, 0.014)):
            b.add(ellipsoid((sx * 0.098, y, z), (r * 0.7, r * 1.5, 0.006), 4, 2, rot=rot_to((sx, 0, 0.35))), PINK, "Body")

    # The tail: long and low, tapering, lifting a little at its end.
    tail = catmull([(0, 0.150, 0.150), (0.020, 0.290, 0.100), (0.050, 0.420, 0.085), (0.070, 0.540, 0.125)], 9)
    radii = interp_list([(0.078, 0.072), (0.056, 0.050), (0.036, 0.034), (0.016, 0.018)], 9)
    b.add(tube(tail, radii, segs=8, up=(0, 0, 1)), PALE, tailw)
    # Its fin: a tall pink leaf rising from the tail's last third, lilac to its tip, a smaller one under it.
    root, end = Vector((0.045, 0.400, 0.105)), Vector((0.095, 0.690, 0.330))
    tipped(b, fin(root, end, 0.105, 0.018, (0, -0.020, 0.050), (1, 0, 0), n=8), PINK, LILAC, root, end, "Tail3", 0.55)
    root, end = Vector((0.055, 0.470, 0.090)), Vector((0.090, 0.700, 0.120))
    tipped(b, fin(root, end, 0.060, 0.016, (0, 0, -0.030), (1, 0, 0), n=7), LILAC, VIOLET, root, end, "Tail3", 0.60)
    # Small fins along its back.
    for root, end, w, bone in (((0, 0.050, 0.258), (0, 0.125, 0.318), 0.026, "Body"),
                               ((0.006, 0.200, 0.200), (0.014, 0.290, 0.232), 0.024, "Tail1"),
                               ((0.030, 0.320, 0.142), (0.042, 0.400, 0.170), 0.020, "Tail2")):
        tipped(b, fin(root, end, w, 0.014, (0, 0, 0.010), (1, 0, 0), n=6), PINK, LILAC, root, end, bone, 0.55)

    # The head: wide and round, flatter than Salamite's, with a broad soft muzzle.
    head = Vector((0, -0.240, 0.340))
    hr = (0.186, 0.168, 0.138)
    b.add(ellipsoid(head, hr, 14, 9), PALE, "Head")
    mc, mr = head + Vector((0, -0.080, -0.040)), (0.150, 0.118, 0.082)
    b.add(ellipsoid(mc, mr, 12, 7), PALE, "Head")
    b.add(tube([(0, -0.205, 0.250), (0, -0.115, 0.195)], [(0.090, 0.078), (0.098, 0.088)], segs=10, up=(0, 0, 1)),
          PALE, {"Head": 0.5, "Body": 0.5})
    # The eyes: dark glossy buttons set wide, a big shine and a small one.
    for sx in (-1, 1):
        out = Vector((sx * 0.52, -0.85, 0.06)).normalized()
        at = on_ellipsoid(head, hr, Vector((sx * 0.60, -0.79, 0.02))) - out * 0.006
        R = rot_to(out)
        side = Vector((sx, 0, 0)) - out * out.x * sx
        b.add(ellipsoid(at, (0.046, 0.050, 0.020), 12, 6, rot=R), EYE, "Head")
        b.add(ellipsoid(at + out * 0.018 - side * 0.014 + Vector((0, 0, 0.019)), (0.014, 0.014, 0.006), 8, 4, rot=R), SHINE, "Head")
        b.add(ellipsoid(at + out * 0.019 + side * 0.013 + Vector((0, 0, -0.015)), (0.007, 0.007, 0.004), 6, 4, rot=R), SHINE, "Head")
    # A wide smile: a thin line along the lip.
    lip = [on_ellipsoid(mc, mr, (math.sin(a), -math.cos(a), -0.06 - 0.12 * math.cos(a * 2.0))) for a in
           (math.radians(d) for d in (-40, -26, -13, 0, 13, 26, 40))]
    b.add(tube(lip, [0.002, 0.0038, 0.0042, 0.0042, 0.0042, 0.0038, 0.002], segs=5), INK, "Head")

    # The gills: three long feathery fronds each side, fanned up, out and back, deeper pink at their tips.
    for sx in (-1, 1):
        root = head + Vector((sx * 0.160, 0.035, 0.010))
        for tip, w in (((sx * 0.290, 0.090, 0.215), 0.046), ((sx * 0.385, 0.105, 0.075), 0.050),
                       ((sx * 0.320, 0.100, -0.075), 0.040)):
            t = head + Vector(tip)
            tipped(b, fin(root, t, w, 0.016, (0, 0.012, 0), (0, 1, 0), n=7), PINK, MAGENTA, root, t, "Head", 0.60)

    # The legs: four short ones, splayed a little, with three small toes.
    for name, sx, y in (("LegFL", -1, -0.075), ("LegFR", 1, -0.075), ("LegBL", -1, 0.120), ("LegBR", 1, 0.120)):
        hip = Vector((sx * 0.078, y, 0.130))
        foot = Vector((sx * 0.116, y - 0.014, 0.022))
        b.add(tube([hip, (hip + foot) / 2 + Vector((sx * 0.012, 0, 0)), foot + Vector((0, 0, 0.012))],
                   [0.048, 0.040, 0.036], segs=8), PALE, name)
        b.add(ellipsoid(foot + Vector((0, -0.014, 0)), (0.038, 0.048, 0.022), 8, 4), PALE, name)
        for k in (-1, 0, 1):
            b.add(ellipsoid(foot + Vector((k * 0.022, -0.056 + abs(k) * 0.010, -0.004)), (0.013, 0.021, 0.014), 6, 4), BELLY, name)
    return b


if __name__ == "__main__":
    build("Axolittle", HERE, axolittle, MATERIALS, BONES, CLIPS, scale=1.5, render="--no-render" not in sys.argv)
