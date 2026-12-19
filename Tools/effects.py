"""effects.py: BattleSim's attack effects (particle effects, their textures and the one-shot prefabs
that carry them), written through the editor's MCP (after Snowline's Tools/particles.py).

- BeamCharge, BeamFire: Pip's Dragon Beam (they ride a socket on the beam bone, under the fighter).
- BeamImpact (prefab FxBeamImpact): where the beam meets its target, for as long as it fires.
- ClawSlash (prefab FxClaw): Pip's Slash, on the target.
- BiteSnap (prefab FxBite): Pip's Bite, on the target: two rows of teeth snapping shut on it, a\n  flash, a shockwave ring, shards and sparks.
- GooBlob (prefab FxGooBlob): the Slime's Goo Spit in flight; GooSplat (prefab FxGooSplat): where
  it lands, and on a Bounce's target.
- BrambleLeafBurst (prefab FxLeafBurst): Bramble's Shell Bash and Spin Attack where they land.
- FennelHeal (prefab FxHeal): Fennel's Heal on each ally; FennelPollen (prefab FxPollen): its Pollen
  Puff on each enemy.
- BatScreech (prefab FxScreech): the Bat's Screech, on each enemy; BatDrain (prefab FxDrain): its
  Drain, on its target.
No lights: every glow is a particle. The textures are drawn here, into fx_textures/, and imported.
The prefabs carry FxLifetime, which removes them once their effect has played out.

Run after behaviors.py (FxLifetime's class asset) and markers.py (the ring the bite's shockwave uses). Safe to run again: it writes over what it made.
"""
import copy, math, os, struct, sys, zlib
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mcp as _m
TEX = os.path.join(HERE, "fx_textures")

def mcp(tool, args): return _m.call(tool, args)
def num(v):
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, float): return repr(v)
    return str(v)
def fnv(text):
    h = 14695981039346656037
    for b in text.encode(): h = ((h ^ b) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h
def el(kind, name, value=None):
    e = ET.Element(kind)
    if name is not None: e.set("name", name)
    if value is not None: e.text = num(value)
    return e
def vec(name, values, keys="xyzw"):
    o = el("object", name)
    for k, v in zip(keys, values): o.append(el("f32", k, float(v)))
    return o
def module(name, *fields):
    o = el("object", None); o.append(el("string", "type", "Particles." + name))
    body = el("object", None)
    for f in fields: body.append(f)
    o.append(body); return o
def shape(kind=0, radius=0.0, extents=(0, 0, 0), angle=0.7853982, arc=1.0, shell=False):
    return [el("u8", "type", kind), el("f32", "radius", float(radius)), vec("extents", extents),
            el("f32", "angle", float(angle)), el("f32", "arc", float(arc)), el("bool", "emitFromShell", shell)]
def position(**s): return module("PositionInitializer", *shape(**s), el("bool", "localSpace", False))
def lifetime(lo, hi): return module("LifetimeInitializer", el("f32", "min", float(lo)), el("f32", "max", float(hi)))
def velocity(base, randomness, outward=0.0, **s):
    return module("VelocityInitializer", vec("baseVelocity", base), vec("randomness", randomness),
                  el("f32", "shapeDirectionSpeed", float(outward)), el("f32", "velocityInheritance", 0.0), *shape(**s))
def size(lo, hi): return module("SizeInitializer", vec("min", lo, "xy"), vec("max", hi, "xy"))
def color(lo, hi=None): return module("ColorInitializer", vec("min", lo), vec("max", hi or lo))
def gravity(m): return module("GravityBehavior", el("f32", "multiplier", float(m)), vec("direction", (0, -1, 0)))
def drag(a): return module("DragBehavior", el("f32", "drag", float(a)))
def attractor(strength, pos=(0, 0, 0), radius=0.0):
    return module("AttractorBehavior", el("f32", "strength", float(strength)), vec("position", pos), el("f32", "radius", float(radius)))
def curve(name, keys):
    out = el("object", name); out.append(el("i32", "keyCount", len(keys)))
    for t, v in keys:
        k = el("object", "key")
        for n, x in (("time", t), ("value", v), ("tangentIn", 0.0), ("tangentOut", 0.0)): k.append(el("f32", n, float(x)))
        k.append(el("u8", "interpolation", 2)); k.append(el("u8", "tangentMode", 3)); out.append(k)
    return out
def alpha_over_life(*keys): return module("AlphaOverLifetimeBehavior", curve("curve", keys))
def size_over_life(*keys):
    return module("SizeOverLifetimeBehavior", curve("size", keys), el("bool", "separateAxes", False), curve("sizeY", ()))

ADD = 1
BILLBOARD, STRETCHED, LIGHT = 0, 1, 6
WORLD, LOCAL = 0, 1

def system(template, name, count, inits, behaviors, texture=None, render=BILLBOARD, space=LOCAL,
           rate=0.0, burst=0, blend=ADD):
    s = copy.deepcopy(template); f = {}
    for child in s: f.setdefault(child.get("name"), child)
    f["maxParticles"].text = str(max(count, 1)); f["name"].text = name
    f["seed"].text = str(fnv("pip.fx::" + name)); f["desiredMode"].text = "0"
    f["simSpace"].text = str(space); f["blend"].text = str(blend); f["render"].text = str(render)
    f["textureRef"].text = "00000000-0000-0000-0000-000000000000"; f["soft"].text = "false"
    em = f["emitter"]; cont = rate > 0.0
    for n, v in (("mode", 0 if cont else 1), ("spawnRate", rate), ("burstCount", 0 if cont else burst),
                 ("burstInterval", 0.0), ("burstCycles", 0 if cont else 1), ("isEmitting", True),
                 ("duration", 0.0), ("looping", cont)):
        em.find("*[@name='%s']" % n).text = num(v)
    for key, items in (("initializers", inits), ("behaviors", behaviors)):
        arr = f[key]
        for old in list(arr): arr.remove(old)
        for it in items: arr.append(it)
        arr.set("count", str(len(items)))
    return s, texture

def assets(): return mcp("asset_list", {})["assets"]
def asset(name, short_type, creator=None, source=None, group=None):
    for a in assets():
        if a["name"] == name and a["type"].endswith(short_type): return a["guid"]
    if source: return mcp("asset_import", {"source": source, "group": group})["guid"]
    return mcp("asset_create", {"creator": creator, "name": name, "group": "Effects"})["guid"]

def png(path, n, fn):
    rows = b"".join(b"\x00" + bytes(c for x in range(n) for c in fn(x, y)) for y in range(n))
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))

def soft_dot():
    os.makedirs(TEX, exist_ok=True); p = os.path.join(TEX, "BeamDot.png")
    def px(x, y, n=64):
        d = (((x + 0.5) / n - 0.5) ** 2 + ((y + 0.5) / n - 0.5) ** 2) ** 0.5 * 2.0
        a = max(0.0, 1.0 - d) ** 2.2
        return (255, 255, 255, int(a * 255 + 0.5))
    png(p, 64, px)
    asset("BeamDot", "TextureAsset", source=p, group="Effects")
    return "Effects/BeamDot"

def effect(name, build):
    guid = asset(name, "ParticleEffectAsset", creator="Particle Effect")
    root = ET.fromstring(mcp("asset_data_read", {"guid": guid})["xml"])
    payload = root.find("object[@name='payload']").find("object")
    payload.find("string[@name='name']").text = name
    systems = payload.find("array[@name='systems']")
    template = copy.deepcopy(systems[0])
    for old in list(systems): systems.remove(old)
    built = build(template)
    for s, _ in built: systems.append(s)
    systems.set("count", str(len(built)))
    paths = payload.find("array[@name='texturePaths']")
    for old in list(paths): paths.remove(old)
    for _, tex in built: paths.append(el("string", None, tex or ""))
    paths.set("count", str(len(built)))
    mcp("asset_data_write", {"guid": guid, "xml": ET.tostring(root, encoding="unicode")})
    print(name, guid); return guid

DOT = "Effects/BeamDot"  # drawn and imported by soft_dot() (main)
GOLD = (1.0, 0.78, 0.30, 1.0); HOT = (1.0, 0.93, 0.62, 1.0); WHITE = (1.0, 1.0, 0.96, 1.0); ORANGE = (1.0, 0.52, 0.15, 1.0)

# Charge-up: motes thrown inward from a shell round the mouth, timed to die as they arrive (so they
# converge rather than overshoot), a glowing orb swelling over the charge, no lights.
# Local space: it all rides the beam bone.
def charge(t):
    return [
        system(t, "Motes", 300, [position(kind=1, radius=0.6, shell=True), lifetime(0.13, 0.15),
                                 velocity((0, 0, 0), (0.0, 0.0, 0.0), outward=-4.2, kind=1, radius=0.6, shell=True),
                                 size((0.035, 0.035), (0.055, 0.055)), color(HOT, WHITE)],
               [alpha_over_life((0, 0), (0.3, 1), (1, 0.9))], texture=DOT, render=STRETCHED, rate=420.0),
        system(t, "Embers", 160, [position(kind=1, radius=0.35, shell=True), lifetime(0.3, 0.4),
                                  velocity((0, 0, 0), (0.05, 0.05, 0.05), outward=-1.0, kind=1, radius=0.35, shell=True),
                                  size((0.025, 0.025), (0.04, 0.04)), color(ORANGE, GOLD)],
               [alpha_over_life((0, 0), (0.4, 1), (1, 0.7))], texture=DOT, rate=200.0),
        system(t, "Orb", 4, [position(), lifetime(0.62, 0.62), velocity((0, 0, 0), (0, 0, 0)),
                             size((0.05, 0.05), (0.05, 0.05)), color(HOT)],
               [size_over_life((0, 0.06), (0.75, 0.34), (1, 0.42)), alpha_over_life((0, 0.6), (1, 1))],
               texture=DOT, burst=1),
        system(t, "OrbCore", 4, [position(), lifetime(0.62, 0.62), velocity((0, 0, 0), (0, 0, 0)),
                                 size((0.05, 0.05), (0.05, 0.05)), color(WHITE)],
               [size_over_life((0, 0.02), (0.75, 0.14), (1, 0.18)), alpha_over_life((0, 0.8), (1, 1))],
               texture=DOT, burst=1),
        system(t, "OrbFlicker", 60, [position(kind=1, radius=0.03), lifetime(0.06, 0.1), velocity((0, 0, 0), (0, 0, 0)),
                                     size((0.18, 0.18), (0.32, 0.32)), color(ORANGE, GOLD)],
               [alpha_over_life((0, 0.6), (1, 0))], texture=DOT, rate=60.0),
    ]

# Fire: the beam (fast streaks out along the socket's +Y, an orange-gold sheath round a white core;
# spawned along a short box so a frame's batch does not travel as a clump; one speed and one life,
# so where the farthest streak ends is known and the Fighter can stretch it onto its target; no
# fade at the end, so the beam ends there, on the target's surface, under the impact), a
# flaring flash at the mouth, sparks thrown off it (world space, falling), no lights.
def fire(t):
    return [
        system(t, "Sheath", 300, [position(kind=3, extents=(0.035, 0.16, 0.035)), lifetime(0.18, 0.18),
                                  velocity((0, 17.0, 0), (0.3, 0.0, 0.3)), size((0.24, 0.24), (0.3, 0.3)), color(ORANGE, GOLD)],
               [alpha_over_life((0, 0.75), (1, 0.55))], texture=DOT, render=STRETCHED, rate=900.0),
        system(t, "Core", 300, [position(kind=3, extents=(0.01, 0.16, 0.01)), lifetime(0.18, 0.18),
                                velocity((0, 17.0, 0), (0.03, 0.0, 0.03)), size((0.09, 0.09), (0.11, 0.11)), color(WHITE)],
               [alpha_over_life((0, 1), (1, 1))], texture=DOT, render=STRETCHED, rate=900.0),
        system(t, "Flash", 30, [position(kind=1, radius=0.02), lifetime(0.06, 0.1), velocity((0, 0.5, 0), (0, 0, 0)),
                                size((0.34, 0.34), (0.5, 0.5)), color(HOT, WHITE)],
               [alpha_over_life((0, 1), (1, 0))], texture=DOT, rate=60.0),
        system(t, "Sparks", 90, [position(kind=1, radius=0.04), lifetime(0.25, 0.45),
                                 velocity((0, 2.5, 0), (2.2, 1.0, 2.2)), size((0.02, 0.02), (0.035, 0.035)), color(ORANGE, HOT)],
               [gravity(1.0), drag(1.5), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, space=WORLD, rate=100.0),
    ]


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def claw_texture(n=256):
    """Three curved marks, upper right to lower left: a white-hot core, an orange-gold rim, a soft
    warm glow. The colour is baked in; the particle stays white."""
    slashes = []
    perp = (0.86, 0.50)
    for k, (t0, t1, w) in zip((-1, 0, 1), ((0.12, 0.88, 0.034), (0.02, 0.98, 0.042), (0.12, 0.88, 0.034))):
        o = (perp[0] * 0.14 * k, perp[1] * 0.14 * k)
        pts = []
        for i in range(64):
            t = t0 + (t1 - t0) * i / 63.0
            u = 1 - t
            x = u * u * 0.80 + 2 * u * t * 0.72 + t * t * 0.28 + o[0] - 0.04
            y = u * u * 0.08 + 2 * u * t * 0.60 + t * t * 0.92 + o[1] - 0.02
            s = (i / 63.0)
            pts.append((x, y, w * max(0.0, math.sin(math.pi * s)) ** 0.75))
        slashes.append(pts)
    img = [[(0, 0, 0, 0)] * n for _ in range(n)]
    for y in range(n):
        v = (y + 0.5) / n
        for x in range(n):
            u = (x + 0.5) / n
            best_d, glow = 9.0, 0.0
            for pts in slashes:
                for (ax, ay, aw), (bx, by, bw) in zip(pts, pts[1:]):
                    if min(abs(u - ax), abs(u - bx)) > 0.14 or min(abs(v - ay), abs(v - by)) > 0.14: continue
                    ex, ey = bx - ax, by - ay
                    h = max(0.0, min(1.0, ((u - ax) * ex + (v - ay) * ey) / (ex * ex + ey * ey)))
                    dx, dy = u - (ax + ex * h), v - (ay + ey * h)
                    dist = math.sqrt(dx * dx + dy * dy); w = aw + (bw - aw) * h
                    if w > 0.002: best_d = min(best_d, dist / w)
                    glow = max(glow, math.exp(-(dist / 0.045) ** 2) * min(1.0, w / 0.02))
            core = 1.0 - smooth(0.75, 1.15, best_d)
            rim = smooth(0.25, 0.85, best_d)
            r, g, b = 255, int(255 - 95 * rim), int(250 - 190 * rim)
            a = max(core, 0.45 * glow)
            if core < 0.5: r, g, b = 255, 150, 60
            img[y][x] = (r, g, b, int(a * 255 + 0.5))
    return img

def write_claw():
    os.makedirs(TEX, exist_ok=True); p = os.path.join(TEX, "ClawMarks.png")
    img = claw_texture()
    png(p, 256, lambda x, y: img[y][x])
    asset("ClawMarks", "TextureAsset", source=p, group="Effects")
    return "Effects/ClawMarks"

def write_snooze():
    """A sleepy "Z" (cream with an ink outline, as the roster's style), for the Zzz over a sleeper."""
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(TEX, exist_ok=True); p = os.path.join(TEX, "SnoozeZ.png")
    n = 128; img = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 104)
    d.text((n / 2, n / 2 + 4), "Z", font=font, anchor="mm", fill=(255, 246, 214, 255), stroke_width=9, stroke_fill=(31, 26, 36, 255))
    img.save(p)
    asset("SnoozeZ", "TextureAsset", source=p, group="Effects")
    return "Effects/SnoozeZ"

def rotation(lo, hi):
    return module("RotationInitializer", el("f32", "min", float(lo)), el("f32", "max", float(hi)), el("f32", "min", 0.0), el("f32", "max", 0.0))

CLAW = "Effects/ClawMarks"  # drawn and imported by write_claw() (main)
BITE = "Effects/BiteMarks"  # drawn and imported by write_bite() (main)
SNOOZE_Z = "Effects/SnoozeZ"  # drawn and imported by write_snooze() (main)

def bite_texture(n=256):
    """Two rows of teeth facing each other across a gap, the upper pointing down and the lower up,
    a longer fang at each end of the upper row: a white-hot core, a red-orange rim and a soft warm
    glow. The colour is baked in; the particle stays white. Drawn at four times the size and
    brought down, the glow a blur of it."""
    from PIL import Image, ImageDraw, ImageFilter
    big = 4 * n
    mask = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(mask)
    def row(y0, bend, direction, teeth, length, fangs):
        for i in range(teeth):
            u0, u1 = 0.18 + 0.64 * i / teeth, 0.18 + 0.64 * (i + 1) / teeth
            uc = (u0 + u1) / 2
            def arc(u): return y0 + bend * ((u - 0.5) / 0.32) ** 2
            fang = fangs and (i == 1 or i == teeth - 2)
            tip = length * (1.45 if fang else 1.0) * (0.75 + 0.25 * math.cos((uc - 0.5) * 2.4))
            pad = 0.006
            pts = [(u0 + pad, arc(u0)), (u1 - pad, arc(u1)), (uc, arc(uc) + direction * tip)]
            d.polygon([(x * big, y * big) for x, y in pts], fill=255)
    row(0.30, 0.10, +1, 6, 0.15, True)    # the upper jaw, its ends dropping: teeth down
    row(0.70, -0.10, -1, 6, 0.12, False)  # the lower jaw, its ends rising: teeth up
    core = mask.resize((n, n), Image.LANCZOS)
    rim = core.filter(ImageFilter.GaussianBlur(n * 0.012))
    glow = core.filter(ImageFilter.GaussianBlur(n * 0.04))
    c, r, g = core.load(), rim.load(), glow.load()
    img = [[(0, 0, 0, 0)] * n for _ in range(n)]
    for y in range(n):
        for x in range(n):
            k, e, w = c[x, y] / 255.0, r[x, y] / 255.0, g[x, y] / 255.0
            a = max(k, 0.9 * e, 0.5 * w)
            hot = smooth(0.35, 0.9, k)  # the core white, the edge and the glow red-orange
            img[y][x] = (255, int(110 + 145 * hot), int(80 + 165 * hot), int(min(1.0, a) * 255 + 0.5))
    return img

def write_bite():
    os.makedirs(TEX, exist_ok=True); p = os.path.join(TEX, "BiteMarks.png")
    img = bite_texture()
    png(p, 256, lambda x, y: img[y][x])
    asset("BiteMarks", "TextureAsset", source=p, group="Effects")

def claw(t):
    return [
        system(t, "Marks", 2, [position(), lifetime(0.36, 0.36), velocity((0, 0, 0), (0, 0, 0)), size((0.6, 0.6), (0.6, 0.6)),
                               color(WHITE), rotation(-0.3, 0.3)],
               [size_over_life((0, 0.55), (0.1, 0.92), (0.22, 0.84), (1, 0.86)), alpha_over_life((0, 1), (0.45, 1), (1, 0))],
               texture=CLAW, burst=1, space=WORLD),
        system(t, "Flash", 2, [position(), lifetime(0.1, 0.1), velocity((0, 0, 0), (0, 0, 0)), size((0.5, 0.5), (0.5, 0.5)), color(HOT)],
               [size_over_life((0, 0.3), (1, 0.6)), alpha_over_life((0, 0.9), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Sparks", 30, [position(kind=1, radius=0.05), lifetime(0.2, 0.4),
                                 velocity((0, 0.6, 0), (2.4, 2.0, 2.4), outward=1.5, kind=1, radius=0.05),
                                 size((0.02, 0.02), (0.035, 0.035)), color(ORANGE, HOT)],
               [gravity(1.5), drag(2.5), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, space=WORLD, burst=22),
    ]


RED = (1.0, 0.36, 0.22, 1.0)

RING = "Markers/TurnMark"  # markers.py's soft ring, here a shockwave

def bite(t):
    """The teeth: wide open, then snapped shut on the target in a tenth of a second (shrinking in),
    a jolt past and back, held and faded, over a dark red shadow of themselves (alpha blended) so
    they read on a pale body or a dark one. As they close: a flash, a red shockwave ring thrown out,
    white shards and a spray of red-orange sparks."""
    snap = size_over_life((0, 1.6), (0.16, 0.8), (0.26, 0.92), (1, 0.9))
    hold = alpha_over_life((0, 0.7), (0.15, 1), (0.6, 1), (1, 0))
    return [
        system(t, "Shadow", 2, [position(), lifetime(0.5, 0.5), velocity((0, 0, 0), (0, 0, 0)), size((1.12, 1.12), (1.12, 1.12)),
                                color((0.32, 0.0, 0.02, 0.9)), rotation(0.0, 0.0)],
               [snap, hold], texture=BITE, burst=1, space=WORLD, blend=ALPHA),
        system(t, "Teeth", 2, [position(), lifetime(0.5, 0.5), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)),
                               color(WHITE), rotation(0.0, 0.0)],
               [snap, hold], texture=BITE, burst=1, space=WORLD),
        system(t, "Flash", 2, [position(), lifetime(0.18, 0.18), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(HOT)],
               [size_over_life((0, 0.2), (0.45, 0.9), (1, 1.1)), alpha_over_life((0, 0), (0.4, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Shockwave", 2, [position(), lifetime(0.32, 0.32), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(RED)],
               [size_over_life((0, 0.1), (0.25, 0.35), (1, 1.7)), alpha_over_life((0, 0), (0.25, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Shards", 12, [position(kind=1, radius=0.06), lifetime(0.18, 0.3),
                                 velocity((0, 0, 0), (3.0, 3.0, 3.0), outward=3.5, kind=1, radius=0.06),
                                 size((0.05, 0.05), (0.08, 0.08)), color(WHITE, HOT)],
               [drag(4.0), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, space=WORLD, burst=10),
        system(t, "Sparks", 50, [position(kind=1, radius=0.08), lifetime(0.25, 0.5),
                                 velocity((0, 0.5, 0), (2.6, 2.2, 2.6), outward=2.2, kind=1, radius=0.08),
                                 size((0.03, 0.03), (0.05, 0.05)), color(RED, HOT)],
               [gravity(1.5), drag(2.2), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, space=WORLD, burst=40),
    ]


def impact(t):
    return [
        system(t, "Glow", 40, [position(kind=1, radius=0.02), lifetime(0.08, 0.12), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.42, 0.42), (0.58, 0.58)), color(ORANGE, GOLD)],
               [size_over_life((0, 0.8), (1, 1.15)), alpha_over_life((0, 0.85), (1, 0))], texture=DOT, rate=60.0),
        system(t, "Core", 30, [position(kind=1, radius=0.01), lifetime(0.05, 0.08), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.18, 0.18), (0.26, 0.26)), color(HOT, WHITE)],
               [alpha_over_life((0, 1), (1, 0))], texture=DOT, rate=60.0),
        system(t, "Sparks", 160, [position(kind=1, radius=0.04), lifetime(0.18, 0.38),
                                  velocity((0, 0.8, 0), (1.6, 1.2, 1.6), outward=2.6, kind=1, radius=0.04),
                                  size((0.018, 0.018), (0.032, 0.032)), color(ORANGE, HOT)],
               [gravity(1.6), drag(2.2), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED,
               space=WORLD, rate=260.0),
        system(t, "Embers", 60, [position(kind=1, radius=0.08), lifetime(0.45, 0.75),
                                 velocity((0, 0.5, 0), (0.3, 0.25, 0.3), outward=0.4, kind=1, radius=0.08),
                                 size((0.03, 0.03), (0.05, 0.05)), color(ORANGE, GOLD)],
               [drag(1.2), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, space=WORLD, rate=45.0),
    ]


# Goo: alpha-blended (goo is not a light), in the Slime's colours. A blob in flight: a solid core
# of overlapping soft dots riding the entity (local space), a white glint on it, and a trail of
# droplets left behind in the world, falling. The splat: a blot swelling and fading, droplets
# thrown out and falling, a few white glints.
ALPHA = 0
GOO = {"Blue": ((0.40, 0.72, 1.0, 1.0), (0.20, 0.48, 0.92, 1.0)),
       "Green": ((0.55, 0.88, 0.40, 1.0), (0.30, 0.66, 0.22, 1.0))}

def goo_blob(light, dark):
    def build(t):
        return [
            system(t, "Body", 40, [position(kind=1, radius=0.015), lifetime(0.07, 0.09), velocity((0, 0, 0), (0, 0, 0)),
                                   size((0.17, 0.17), (0.19, 0.19)), color(light, dark)],
                   [alpha_over_life((0, 1), (1, 1))], texture=DOT, rate=90.0, blend=ALPHA),
            system(t, "Glint", 12, [position(), lifetime(0.07, 0.07), velocity((0, 0, 0), (0, 0, 0)),
                                    size((0.05, 0.05), (0.05, 0.05)), color((1, 1, 1, 0.9))],
                   [], texture=DOT, rate=40.0, blend=ALPHA),
            system(t, "Trail", 80, [position(kind=1, radius=0.04), lifetime(0.25, 0.4), velocity((0, 0, 0), (0.25, 0.2, 0.25)),
                                    size((0.035, 0.035), (0.07, 0.07)), color(light, dark)],
                   [gravity(0.9), size_over_life((0, 1), (1, 0.4)), alpha_over_life((0, 0.95), (0.7, 0.8), (1, 0))],
                   texture=DOT, space=WORLD, rate=110.0, blend=ALPHA),
        ]
    return build

def goo_splat(light, dark):
    def build(t):
        return [
            system(t, "Blot", 2, [position(), lifetime(0.3, 0.3), velocity((0, 0, 0), (0, 0, 0)),
                                  size((0.2, 0.2), (0.2, 0.2)), color(light)],
                   [size_over_life((0, 0.22), (0.25, 0.42), (1, 0.48)), alpha_over_life((0, 1), (0.5, 0.85), (1, 0))],
                   texture=DOT, burst=1, space=WORLD, blend=ALPHA),
            system(t, "Drops", 40, [position(kind=1, radius=0.05), lifetime(0.35, 0.6),
                                    velocity((0, 1.1, 0), (1.4, 0.8, 1.4), outward=1.8, kind=1, radius=0.05),
                                    size((0.035, 0.035), (0.075, 0.075)), color(light, dark)],
                   [gravity(2.2), drag(0.8), alpha_over_life((0, 1), (0.75, 1), (1, 0))],
                   texture=DOT, burst=28, space=WORLD, blend=ALPHA),
            system(t, "Glints", 12, [position(kind=1, radius=0.06), lifetime(0.15, 0.25),
                                     velocity((0, 0.6, 0), (0.8, 0.5, 0.8)), size((0.025, 0.025), (0.04, 0.04)), color((1, 1, 1, 1))],
                   [alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=8, space=WORLD, blend=ALPHA),
        ]
    return build


# The Golem's: teal rune light and grey stone. Ground Slam's quake on each enemy: a teal flash and
# a wide shockwave ring, stone chips thrown up and falling, a cloud of dust (alpha) rolling out,
# teal sparks. Rock Throw's: the fist in flight trails teal motes; where it lands, a smaller burst
# of the same.
TEAL = (0.49, 0.97, 0.89, 1.0); PALE_TEAL = (0.85, 1.0, 0.97, 1.0)
STONE = (0.62, 0.58, 0.70, 1.0); STONE_DARK = (0.40, 0.37, 0.50, 1.0); DUST = (0.86, 0.83, 0.90, 0.75)

def quake(scale, chips, dust):
    def build(t):
        return [
            system(t, "Dust", dust + 4, [position(kind=1, radius=0.25 * scale), lifetime(0.6, 0.9),
                                         velocity((0, 0.25, 0), (0.6, 0.2, 0.6), outward=1.2 * scale, kind=1, radius=0.25 * scale),
                                         size((0.35 * scale, 0.35 * scale), (0.6 * scale, 0.6 * scale)), color(DUST)],
                   [drag(2.0), size_over_life((0, 0.6), (1, 1.5)), alpha_over_life((0, 0), (0.15, 0.8), (1, 0))],
                   texture=DOT, burst=dust, space=WORLD, blend=ALPHA),
            system(t, "Flash", 2, [position(), lifetime(0.2, 0.2), velocity((0, 0, 0), (0, 0, 0)), size((1.1 * scale, 1.1 * scale), (1.1 * scale, 1.1 * scale)), color(PALE_TEAL)],
                   [size_over_life((0, 0.3), (0.4, 1.0), (1, 1.2)), alpha_over_life((0, 0), (0.3, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
            system(t, "Shockwave", 2, [position(), lifetime(0.4, 0.4), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(TEAL)],
                   [size_over_life((0, 0.2 * scale), (0.3, 1.0 * scale), (1, 2.2 * scale)), alpha_over_life((0, 0), (0.2, 1), (1, 0))],
                   texture=RING, burst=1, space=WORLD),
            system(t, "Chips", chips + 4, [position(kind=1, radius=0.12 * scale), lifetime(0.5, 0.8),
                                            velocity((0, 2.2 * scale, 0), (1.6, 0.8, 1.6), outward=1.6 * scale, kind=1, radius=0.12 * scale),
                                            size((0.07 * scale, 0.07 * scale), (0.13 * scale, 0.13 * scale)), color(STONE, STONE_DARK)],
                   [gravity(3.0), drag(0.6), alpha_over_life((0, 1), (0.8, 1), (1, 0))],
                   texture=DOT, burst=chips, space=WORLD, blend=ALPHA),
            system(t, "Sparks", 40, [position(kind=1, radius=0.1), lifetime(0.25, 0.45),
                                     velocity((0, 0.8, 0), (2.2, 1.6, 2.2), outward=2.4 * scale, kind=1, radius=0.1),
                                     size((0.03, 0.03), (0.05, 0.05)), color(TEAL, PALE_TEAL)],
                   [gravity(1.2), drag(2.0), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, space=WORLD, burst=30),
        ]
    return build

def harden(t):
    """The guard taking hold: a ring of teal light closing in on it and flashing, motes drawn in,
    a ring thrown out as it sets."""
    return [
        system(t, "Close", 2, [position(), lifetime(0.35, 0.35), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(TEAL)],
               [size_over_life((0, 3.0), (0.7, 1.7), (1, 1.6)), alpha_over_life((0, 0), (0.3, 0.9), (0.8, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Flash", 2, [position(), lifetime(0.25, 0.25), velocity((0, 0, 0), (0, 0, 0)), size((1.8, 1.8), (1.8, 1.8)), color(PALE_TEAL)],
               [size_over_life((0, 0.5), (0.4, 1.0), (1, 1.1)), alpha_over_life((0, 0), (0.3, 0.8), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Motes", 50, [position(kind=1, radius=1.1), lifetime(0.3, 0.35), velocity((0, 0, 0), (0, 0, 0), outward=-3.2, kind=1, radius=1.1),
                                size((0.07, 0.07), (0.12, 0.12)), color(TEAL, PALE_TEAL)],
               [alpha_over_life((0, 0), (0.3, 1), (1, 0.4))], texture=DOT, burst=40, space=WORLD),
        system(t, "Ring", 2, [position(), lifetime(0.5, 0.5), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(TEAL)],
               [size_over_life((0, 1.6), (1, 3.2)), alpha_over_life((0, 0), (0.15, 0.8), (1, 0))], texture=RING, burst=1, space=WORLD),
    ]

def guard_aura(t):
    """For as long as a guard lasts: a soft teal shell pulsing round the body and slow motes rising."""
    return [
        system(t, "Shell", 6, [position(), lifetime(1.2, 1.2), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color((0.49, 0.97, 0.89, 0.55))],
               [size_over_life((0, 1.7), (0.5, 1.85), (1, 1.7)), alpha_over_life((0, 0), (0.3, 1), (0.7, 1), (1, 0))], texture=RING, rate=2.5),
        system(t, "Glow", 6, [position(), lifetime(1.2, 1.2), velocity((0, 0, 0), (0, 0, 0)), size((2.0, 2.0), (2.0, 2.0)), color((0.49, 0.97, 0.89, 0.18))],
               [alpha_over_life((0, 0), (0.5, 1), (1, 0))], texture=DOT, rate=2.5),
        system(t, "Motes", 60, [position(kind=1, radius=0.8), lifetime(0.9, 1.4), velocity((0, 0.5, 0), (0.1, 0.15, 0.1)),
                                size((0.04, 0.04), (0.08, 0.08)), color(TEAL, PALE_TEAL)],
               [alpha_over_life((0, 0), (0.3, 1), (1, 0))], texture=DOT, space=WORLD, rate=30.0),
    ]

def crumble(t):
    """A body of stone falling apart: rubble thrown out and falling, a heavy dust cloud rolling out
    low, the last of its glow escaping."""
    return [
        system(t, "Dust", 40, [position(kind=1, radius=0.7), lifetime(1.2, 1.8),
                               velocity((0, 0.4, 0), (0.6, 0.2, 0.6), outward=2.2, kind=1, radius=0.7),
                               size((1.3, 1.3), (1.9, 1.9)), color((0.78, 0.74, 0.84, 1.0))],
               [drag(1.6), size_over_life((0, 0.5), (1, 1.7)), alpha_over_life((0, 0), (0.1, 1), (0.6, 0.7), (1, 0))],
               texture=DOT, burst=32, space=WORLD, blend=ALPHA),
        system(t, "Rubble", 50, [position(kind=1, radius=0.5), lifetime(0.8, 1.2),
                                 velocity((0, 3.0, 0), (1.8, 1.0, 1.8), outward=1.8, kind=1, radius=0.5),
                                 size((0.18, 0.18), (0.32, 0.32)), color(STONE, STONE_DARK)],
               [gravity(3.2), drag(0.5), alpha_over_life((0, 1), (0.85, 1), (1, 0))], texture=DOT, burst=30, space=WORLD, blend=ALPHA),
        system(t, "Glow", 40, [position(kind=1, radius=0.3), lifetime(0.8, 1.3), velocity((0, 0.9, 0), (0.4, 0.3, 0.4)),
                               size((0.05, 0.05), (0.1, 0.1)), color(TEAL, PALE_TEAL)],
               [drag(0.8), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=30, space=WORLD),
    ]


LILAC = (0.78, 0.6, 1.0, 1.0); PINK = (1.0, 0.55, 0.75, 1.0); PALE_LILAC = (0.95, 0.9, 1.0, 1.0)

def screech(t):
    """The Bat's Screech on each enemy: three rings of sound beating out from it one after another
    (lilac, pink, lilac), a pale flash, and jittery motes shaken off."""
    rings = [system(t, "Ring%d" % i, 2, [position(), lifetime(0.35 + 0.12 * i, 0.35 + 0.12 * i), velocity((0, 0, 0), (0, 0, 0)),
                                        size((1.0, 1.0), (1.0, 1.0)), color(PINK if i == 1 else LILAC)],
                     [size_over_life((0, 0.2), (0.3 + 0.1 * i, 0.4 + 0.3 * i), (1, 1.4 + 0.5 * i)), alpha_over_life((0, 0), (0.15 + 0.15 * i, 1), (1, 0))],
                     texture=RING, burst=1, space=WORLD) for i in range(3)]
    return rings + [
        system(t, "Flash", 2, [position(), lifetime(0.2, 0.2), velocity((0, 0, 0), (0, 0, 0)), size((1.2, 1.2), (1.2, 1.2)), color(PALE_LILAC)],
               [size_over_life((0, 0.3), (0.4, 1.0), (1, 1.1)), alpha_over_life((0, 0), (0.3, 0.8), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Motes", 40, [position(kind=1, radius=0.3), lifetime(0.35, 0.6), velocity((0, 0.3, 0), (2.0, 1.4, 2.0), outward=1.6, kind=1, radius=0.3),
                                size((0.04, 0.04), (0.08, 0.08)), color(LILAC, PINK)],
               [drag(2.5), alpha_over_life((0, 1), (1, 0))], texture=DOT, space=WORLD, burst=30),
    ]

def drain(t):
    """The Bat's Drain on its target: the bite's teeth, and crimson motes pulled up and out of it,
    rising and fading (the life it drinks)."""
    return bite(t) + [
        system(t, "Life", 50, [position(kind=1, radius=0.35), lifetime(0.7, 1.1), velocity((0, 1.2, 0), (0.4, 0.4, 0.4)),
                               size((0.06, 0.06), (0.12, 0.12)), color((1.0, 0.25, 0.4, 1.0), PINK)],
               [drag(1.0), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, space=WORLD, burst=36),
    ]


LEAF = (0.49, 0.8, 0.35, 1.0); LEAF_DARK = (0.3, 0.6, 0.22, 1.0); LEAF_PALE = (0.85, 1.0, 0.7, 1.0)

def leaf_burst(t):
    """Bramble's Shell Bash and Spin Attack where they land: a pale green flash, a ring thrown out,
    leaves (alpha blended, so they read on a pale body) tossed up and drifting down, and a dust puff."""
    return [
        system(t, "Flash", 2, [position(), lifetime(0.18, 0.18), velocity((0, 0, 0), (0, 0, 0)), size((1.2, 1.2), (1.2, 1.2)), color(LEAF_PALE)],
               [size_over_life((0, 0.3), (0.4, 1.0), (1, 1.1)), alpha_over_life((0, 0), (0.3, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Ring", 2, [position(), lifetime(0.35, 0.35), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(LEAF)],
               [size_over_life((0, 0.2), (0.3, 0.8), (1, 1.9)), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Leaves", 30, [position(kind=1, radius=0.15), lifetime(0.8, 1.2),
                                 velocity((0, 1.8, 0), (1.6, 0.8, 1.6), outward=1.6, kind=1, radius=0.15),
                                 size((0.08, 0.08), (0.14, 0.14)), color(LEAF, LEAF_DARK), rotation(0.0, 6.28)],
               [gravity(1.0), drag(2.4), alpha_over_life((0, 1), (0.8, 1), (1, 0))], texture=DOT, burst=22, space=WORLD, blend=ALPHA),
        system(t, "Dust", 12, [position(kind=1, radius=0.2), lifetime(0.5, 0.8), velocity((0, 0.3, 0), (0.5, 0.2, 0.5), outward=1.0, kind=1, radius=0.2),
                               size((0.3, 0.3), (0.5, 0.5)), color(DUST)],
               [drag(2.0), size_over_life((0, 0.6), (1, 1.4)), alpha_over_life((0, 0), (0.15, 0.6), (1, 0))], texture=DOT, burst=8, space=WORLD, blend=ALPHA),
    ]

HEAL = (0.55, 1.0, 0.55, 1.0); HEAL_GOLD = (1.0, 0.92, 0.5, 1.0); POLLEN = (1.0, 0.88, 0.35, 1.0); POLLEN_PALE = (1.0, 0.97, 0.75, 1.0)

def heal_glow(t):
    """Fennel's Heal on each ally: a soft green-gold glow welling up, a ring rising round it and
    sparkles drifting up."""
    return [
        system(t, "Glow", 2, [position(), lifetime(0.9, 0.9), velocity((0, 0, 0), (0, 0, 0)), size((1.6, 1.6), (1.6, 1.6)), color((0.55, 1.0, 0.55, 0.5))],
               [size_over_life((0, 0.4), (0.4, 1.0), (1, 1.1)), alpha_over_life((0, 0), (0.3, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Ring", 2, [position(), lifetime(0.7, 0.7), velocity((0, 0.9, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(HEAL)],
               [size_over_life((0, 1.6), (1, 1.1)), alpha_over_life((0, 0), (0.2, 0.9), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Sparkles", 50, [position(kind=1, radius=0.45), lifetime(0.8, 1.3), velocity((0, 0.9, 0), (0.2, 0.3, 0.2)),
                                   size((0.05, 0.05), (0.1, 0.1)), color(HEAL, HEAL_GOLD)],
               [drag(0.6), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=40, space=WORLD),
    ]

def pollen(t):
    """Fennel's Pollen Puff on each enemy: a yellow cloud billowing out (alpha blended) and motes
    drifting slowly down through it."""
    return [
        system(t, "Cloud", 16, [position(kind=1, radius=0.3), lifetime(0.9, 1.3), velocity((0, 0.3, 0), (0.5, 0.2, 0.5), outward=0.8, kind=1, radius=0.3),
                                size((0.5, 0.5), (0.8, 0.8)), color((1.0, 0.9, 0.45, 0.7))],
               [drag(1.8), size_over_life((0, 0.5), (1, 1.6)), alpha_over_life((0, 0), (0.15, 1), (0.7, 0.6), (1, 0))], texture=DOT, burst=12, space=WORLD, blend=ALPHA),
        system(t, "Motes", 60, [position(kind=1, radius=0.6), lifetime(1.0, 1.5), velocity((0, 0.2, 0), (0.4, 0.2, 0.4)),
                                size((0.04, 0.04), (0.07, 0.07)), color(POLLEN, POLLEN_PALE)],
               [gravity(0.15), drag(1.2), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=50, space=WORLD),
    ]

# Ripple's water: Splash's ball (the goo blob's flight in water colours) and its splash; Soak's
# geyser on the target (a column of water bursting up and raining back down, a puddle ring);
# Tidal Wave's breaker on each enemy (a ring rolling out, spray thrown up, white foam).
WATER = (0.5, 0.85, 1.0, 1.0); WATER_DARK = (0.27, 0.68, 0.88, 1.0); FOAM = (0.92, 0.98, 1.0, 0.85)

def soak(t):
    return [
        system(t, "Column", 70, [position(kind=1, radius=0.1), lifetime(0.7, 1.0), velocity((0, 3.6, 0), (0.3, 0.7, 0.3)),
                                 size((0.14, 0.14), (0.24, 0.24)), color(WATER, WATER_DARK)],
               [gravity(0.7), alpha_over_life((0, 1), (0.8, 0.9), (1, 0))], texture=DOT, burst=55, space=WORLD, blend=ALPHA),
        system(t, "Rain", 120, [position(kind=1, radius=0.3), lifetime(1.0, 1.4), velocity((0, 3.0, 0), (1.1, 0.8, 1.1), outward=0.7, kind=1, radius=0.3),
                                size((0.05, 0.05), (0.09, 0.09)), color(WATER, FOAM)],
               [gravity(0.8), alpha_over_life((0, 1), (0.85, 1), (1, 0))], texture=DOT, burst=100, space=WORLD, blend=ALPHA),
        system(t, "Puddle", 2, [position(), lifetime(1.2, 1.2), velocity((0, 0, 0), (0, 0, 0)), size((1.1, 1.1), (1.1, 1.1)), color(WATER)],
               [size_over_life((0, 0.4), (0.5, 1.2), (1, 1.4)), alpha_over_life((0, 0), (0.2, 0.9), (1, 0))], texture=RING, burst=1, space=WORLD),
    ]

def tidal_wave(t):
    return [
        system(t, "Ring", 2, [position(), lifetime(0.7, 0.7), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(WATER)],
               [size_over_life((0, 0.4), (1, 2.6)), alpha_over_life((0, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Spray", 140, [position(kind=1, radius=0.35), lifetime(0.8, 1.2), velocity((0, 3.0, 0), (1.2, 0.8, 1.2), outward=2.0, kind=1, radius=0.35),
                                 size((0.08, 0.08), (0.16, 0.16)), color(WATER, WATER_DARK)],
               [gravity(0.8), drag(0.4), alpha_over_life((0, 1), (0.8, 0.9), (1, 0))], texture=DOT, burst=90, space=WORLD, blend=ALPHA),
        system(t, "Foam", 16, [position(kind=1, radius=0.35), lifetime(0.7, 1.0), velocity((0, 0.8, 0), (0.6, 0.3, 0.6), outward=1.0, kind=1, radius=0.35),
                               size((0.35, 0.35), (0.6, 0.6)), color(FOAM)],
               [drag(1.5), size_over_life((0, 0.6), (1, 1.5)), alpha_over_life((0, 0), (0.15, 1), (1, 0))], texture=DOT, burst=12, space=WORLD, blend=ALPHA),
    ]

# Ember's fire (additive): Flick's ember and Fire Spit's fireball in flight (a hot core, a flame
# halo, sparks trailing), the burst where either lands, Flare's eruption on each enemy (a flash, a
# ring, flames and embers thrown up), and a burn's tick (small flames licking up its holder).
FIRE = (1.0, 0.54, 0.16, 1.0); FIRE_HOT = (1.0, 0.83, 0.43, 1.0); FIRE_DEEP = (0.85, 0.25, 0.08, 1.0)

def fire_bolt(scale):
    def build(t):
        return [
            system(t, "Core", 30, [position(kind=1, radius=0.01), lifetime(0.06, 0.08), velocity((0, 0, 0), (0, 0, 0)),
                                   size((0.14 * scale, 0.14 * scale), (0.16 * scale, 0.16 * scale)), color(FIRE_HOT)],
                   [], texture=DOT, rate=90.0),
            system(t, "Halo", 30, [position(kind=1, radius=0.02), lifetime(0.08, 0.1), velocity((0, 0, 0), (0, 0, 0)),
                                   size((0.32 * scale, 0.32 * scale), (0.36 * scale, 0.36 * scale)), color(FIRE)],
                   [alpha_over_life((0, 0.7), (1, 0.7))], texture=DOT, rate=80.0),
            system(t, "Trail", 90, [position(kind=1, radius=0.05 * scale), lifetime(0.25, 0.45), velocity((0, 0.4, 0), (0.3, 0.3, 0.3)),
                                    size((0.05 * scale, 0.05 * scale), (0.11 * scale, 0.11 * scale)), color(FIRE, FIRE_DEEP)],
                   [size_over_life((0, 1), (1, 0.2)), alpha_over_life((0, 1), (1, 0))], texture=DOT, space=WORLD, rate=140.0),
        ]
    return build

def fire_hit(t):
    return [
        system(t, "Flash", 2, [position(), lifetime(0.25, 0.25), velocity((0, 0, 0), (0, 0, 0)), size((0.9, 0.9), (0.9, 0.9)), color(FIRE_HOT)],
               [size_over_life((0, 0.4), (1, 1.2)), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Flames", 40, [position(kind=1, radius=0.12), lifetime(0.35, 0.6), velocity((0, 1.2, 0), (1.2, 0.6, 1.2), outward=1.4, kind=1, radius=0.1),
                                 size((0.12, 0.12), (0.22, 0.22)), color(FIRE, FIRE_DEEP)],
               [drag(1.5), size_over_life((0, 1), (1, 0.3)), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=30, space=WORLD),
        system(t, "Sparks", 30, [position(kind=1, radius=0.08), lifetime(0.4, 0.8), velocity((0, 2.0, 0), (1.8, 1.0, 1.8), outward=1.5, kind=1, radius=0.08),
                                 size((0.025, 0.025), (0.045, 0.045)), color(FIRE_HOT)],
               [gravity(0.6), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=24, space=WORLD),
    ]

def flare(t):
    return [
        system(t, "Flash", 2, [position(), lifetime(0.35, 0.35), velocity((0, 0, 0), (0, 0, 0)), size((1.6, 1.6), (1.6, 1.6)), color(FIRE_HOT)],
               [size_over_life((0, 0.3), (1, 1.3)), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Ring", 2, [position(), lifetime(0.6, 0.6), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(FIRE)],
               [size_over_life((0, 0.4), (1, 2.4)), alpha_over_life((0, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Pillar", 70, [position(kind=1, radius=0.3), lifetime(0.5, 0.9), velocity((0, 2.4, 0), (0.5, 0.8, 0.5)),
                                 size((0.18, 0.18), (0.32, 0.32)), color(FIRE, FIRE_DEEP)],
               [drag(0.8), size_over_life((0, 1), (1, 0.2)), alpha_over_life((0, 1), (0.6, 0.8), (1, 0))], texture=DOT, burst=55, space=WORLD),
        system(t, "Embers", 50, [position(kind=1, radius=0.3), lifetime(0.8, 1.4), velocity((0, 2.6, 0), (1.6, 1.0, 1.6), outward=1.2, kind=1, radius=0.3),
                                 size((0.03, 0.03), (0.06, 0.06)), color(FIRE_HOT, FIRE)],
               [gravity(0.4), drag(0.4), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=40, space=WORLD),
    ]

# Ember's two shots, told apart: Flick a small, quick spark (a white-hot point, a glittering trail
# of sparks streaking behind) that pops in sparks; Fire Spit a big fireball (a hot core in a wide
# flame halo, flame licks and dark smoke rolling off behind) that bursts in a ring of flame.
SMOKE = (0.3, 0.24, 0.28, 0.55)

def ember_spark(t):
    return [
        system(t, "Core", 20, [position(kind=1, radius=0.005), lifetime(0.05, 0.06), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.11, 0.11), (0.12, 0.12)), color((1.0, 0.97, 0.85, 1.0))], [], texture=DOT, rate=90.0),
        system(t, "Glow", 20, [position(kind=1, radius=0.01), lifetime(0.06, 0.08), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.26, 0.26), (0.3, 0.3)), color(FIRE_HOT)], [alpha_over_life((0, 0.8), (1, 0.8))], texture=DOT, rate=80.0),
        system(t, "Glitter", 120, [position(kind=1, radius=0.02), lifetime(0.25, 0.5), velocity((0, 0.2, 0), (0.9, 0.9, 0.9)),
                                   size((0.03, 0.03), (0.05, 0.05)), color(FIRE_HOT, (1.0, 0.95, 0.7, 1.0))],
               [gravity(0.8), drag(1.0), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, space=WORLD, rate=220.0),
    ]

def spark_hit(t):
    return [
        system(t, "Pop", 2, [position(), lifetime(0.15, 0.15), velocity((0, 0, 0), (0, 0, 0)), size((0.45, 0.45), (0.45, 0.45)), color((1.0, 0.95, 0.75, 1.0))],
               [size_over_life((0, 0.4), (1, 1.1)), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Sparks", 50, [position(kind=1, radius=0.05), lifetime(0.25, 0.5), velocity((0, 1.0, 0), (2.4, 1.6, 2.4), outward=2.2, kind=1, radius=0.05),
                                 size((0.025, 0.025), (0.04, 0.04)), color(FIRE_HOT, (1.0, 0.95, 0.7, 1.0))],
               [gravity(1.4), drag(1.5), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, burst=40, space=WORLD),
    ]

def fireball(t):
    return [
        system(t, "Core", 30, [position(kind=1, radius=0.02), lifetime(0.06, 0.08), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.24, 0.24), (0.27, 0.27)), color(FIRE_HOT)], [], texture=DOT, rate=90.0),
        system(t, "Halo", 40, [position(kind=1, radius=0.05), lifetime(0.08, 0.12), velocity((0, 0, 0), (0.3, 0.3, 0.3)),
                               size((0.5, 0.5), (0.6, 0.6)), color(FIRE)], [alpha_over_life((0, 0.75), (1, 0.4))], texture=DOT, rate=110.0),
        system(t, "Licks", 120, [position(kind=1, radius=0.12), lifetime(0.2, 0.35), velocity((0, 0.8, 0), (0.6, 0.4, 0.6)),
                                 size((0.14, 0.14), (0.24, 0.24)), color(FIRE, FIRE_DEEP)],
               [size_over_life((0, 1), (1, 0.2)), alpha_over_life((0, 1), (1, 0))], texture=DOT, space=WORLD, rate=180.0),
        system(t, "Smoke", 80, [position(kind=1, radius=0.08), lifetime(0.5, 0.8), velocity((0, 0.6, 0), (0.25, 0.2, 0.25)),
                                size((0.18, 0.18), (0.28, 0.28)), color(SMOKE)],
               [size_over_life((0, 0.6), (1, 1.8)), alpha_over_life((0, 0), (0.2, 0.8), (1, 0))], texture=DOT, space=WORLD, rate=70.0, blend=ALPHA),
    ]

def fire_burst(t):
    return fire_hit(t) + [
        system(t, "Ring", 2, [position(), lifetime(0.5, 0.5), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(FIRE)],
               [size_over_life((0, 0.3), (1, 1.6)), alpha_over_life((0, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Wreath", 60, [position(kind=1, radius=0.35), lifetime(0.5, 0.8), velocity((0, 1.6, 0), (0.3, 0.5, 0.3)),
                                 size((0.14, 0.14), (0.24, 0.24)), color(FIRE, FIRE_DEEP)],
               [size_over_life((0, 1), (1, 0.2)), alpha_over_life((0, 0), (0.15, 1), (1, 0))], texture=DOT, burst=45, space=WORLD),
        system(t, "Smoke", 14, [position(kind=1, radius=0.2), lifetime(0.8, 1.2), velocity((0, 0.9, 0), (0.4, 0.3, 0.4)),
                                size((0.3, 0.3), (0.45, 0.45)), color(SMOKE)],
               [size_over_life((0, 0.6), (1, 1.6)), alpha_over_life((0, 0), (0.25, 0.7), (1, 0))], texture=DOT, burst=10, space=WORLD, blend=ALPHA),
    ]

# The Elementals' own: Earth's stone bolt (a tumbling chunk shedding grit) and Crush (rocks
# dropping onto the target in a cloud of dust); Air's gust (a pale whirl trailing streaks), where
# it lands (a puff ring and streaks thrown out), Squall (wisps whirling about the target) and
# Cyclone (a rising funnel of rings and streaks on each enemy). Fire's and Water's are Ember's
# and Ripple's.
EARTH = (0.62, 0.48, 0.34, 1.0); EARTH_DARK = (0.4, 0.3, 0.22, 1.0); GRIT = (0.78, 0.68, 0.55, 0.8)
WIND = (0.86, 0.95, 1.0, 0.85); WIND_BLUE = (0.62, 0.8, 0.96, 0.8)

def stone_bolt(t):
    return [
        system(t, "Rock", 20, [position(kind=1, radius=0.005), lifetime(0.06, 0.08), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.2, 0.2), (0.22, 0.22)), color(EARTH_DARK)], [], texture=DOT, rate=80.0, blend=ALPHA),
        system(t, "Face", 20, [position(kind=1, radius=0.01), lifetime(0.06, 0.08), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.14, 0.14), (0.15, 0.15)), color(EARTH)], [], texture=DOT, rate=80.0, blend=ALPHA),
        system(t, "Grit", 90, [position(kind=1, radius=0.06), lifetime(0.3, 0.5), velocity((0, 0.0, 0), (0.4, 0.4, 0.4)),
                               size((0.03, 0.03), (0.06, 0.06)), color(EARTH, GRIT)],
               [gravity(2.0), alpha_over_life((0, 1), (1, 0))], texture=DOT, space=WORLD, rate=120.0, blend=ALPHA),
        system(t, "Dust", 40, [position(kind=1, radius=0.05), lifetime(0.4, 0.6), velocity((0, 0.2, 0), (0.15, 0.15, 0.15)),
                               size((0.12, 0.12), (0.2, 0.2)), color(GRIT)],
               [size_over_life((0, 0.6), (1, 1.6)), alpha_over_life((0, 0.6), (1, 0))], texture=DOT, space=WORLD, rate=50.0, blend=ALPHA),
    ]

def rockfall(t):
    return [
        system(t, "Rocks", 24, [position(kind=1, radius=0.3), lifetime(0.7, 0.9), velocity((0, 3.4, 0), (0.6, 0.5, 0.6)),
                                size((0.12, 0.12), (0.22, 0.22)), color(EARTH, EARTH_DARK)],
               [gravity(4.0), alpha_over_life((0, 0), (0.1, 1), (0.85, 1), (1, 0))], texture=DOT, burst=14, space=WORLD, blend=ALPHA),
        system(t, "Dust", 20, [position(kind=1, radius=0.3), lifetime(0.7, 1.0), velocity((0, 0.3, 0), (0.6, 0.2, 0.6), outward=1.0, kind=1, radius=0.3),
                               size((0.35, 0.35), (0.55, 0.55)), color(GRIT)],
               [drag(2.0), size_over_life((0, 0.5), (1, 1.5)), alpha_over_life((0, 0), (0.3, 0.8), (1, 0))], texture=DOT, burst=14, space=WORLD, blend=ALPHA),
        system(t, "Chips", 30, [position(kind=1, radius=0.12), lifetime(0.4, 0.7), velocity((0, 1.8, 0), (1.4, 0.6, 1.4), outward=1.4, kind=1, radius=0.12),
                                size((0.05, 0.05), (0.09, 0.09)), color(EARTH, EARTH_DARK)],
               [gravity(3.0), alpha_over_life((0, 0), (0.3, 1), (1, 0))], texture=DOT, burst=20, space=WORLD, blend=ALPHA),
    ]

def wind_bolt(t):
    return [
        system(t, "Core", 20, [position(kind=1, radius=0.01), lifetime(0.06, 0.08), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.2, 0.2), (0.22, 0.22)), color(WIND)], [alpha_over_life((0, 0.8), (1, 0.8))], texture=DOT, rate=80.0),
        system(t, "Whirl", 30, [position(kind=1, radius=0.01), lifetime(0.1, 0.14), velocity((0, 0, 0), (0, 0, 0)),
                                size((0.38, 0.38), (0.42, 0.42)), color(WIND_BLUE)], [size_over_life((0, 0.6), (1, 1.2)), alpha_over_life((0, 0.7), (1, 0))], texture=RING, rate=60.0),
        system(t, "Streaks", 120, [position(kind=1, radius=0.1), lifetime(0.2, 0.35), velocity((0, 0, 0), (1.2, 1.2, 1.2)),
                                   size((0.03, 0.03), (0.05, 0.05)), color(WIND, WIND_BLUE)],
               [drag(2.0), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, space=WORLD, rate=200.0),
    ]

def wind_hit(t):
    return [
        system(t, "Puff", 2, [position(), lifetime(0.45, 0.45), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(WIND)],
               [size_over_life((0, 0.3), (1, 1.6)), alpha_over_life((0, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Clouds", 14, [position(kind=1, radius=0.15), lifetime(0.5, 0.8), velocity((0, 0.3, 0), (0.6, 0.3, 0.6), outward=1.5, kind=1, radius=0.15),
                                 size((0.25, 0.25), (0.4, 0.4)), color(WIND)],
               [drag(2.5), size_over_life((0, 0.6), (1, 1.4)), alpha_over_life((0, 0.9), (1, 0))], texture=DOT, burst=10, space=WORLD, blend=ALPHA),
        system(t, "Streaks", 50, [position(kind=1, radius=0.05), lifetime(0.25, 0.45), velocity((0, 0.3, 0), (2.6, 1.2, 2.6), outward=2.6, kind=1, radius=0.05),
                                  size((0.03, 0.03), (0.05, 0.05)), color(WIND, WIND_BLUE)],
               [drag(2.0), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, burst=40, space=WORLD),
    ]

def squall(t):
    return [
        system(t, "Rings", 8, [position(kind=1, radius=0.05), lifetime(0.7, 0.9), velocity((0, 0.9, 0), (0.1, 0.3, 0.1)),
                               size((0.7, 0.7), (0.9, 0.9)), color(WIND_BLUE)],
               [size_over_life((0, 0.5), (1, 1.3)), alpha_over_life((0, 0), (0.3, 0.8), (1, 0))], texture=RING, burst=5, space=WORLD),
        system(t, "Wisps", 80, [position(kind=1, radius=0.4), lifetime(0.6, 1.0), velocity((0, 0.8, 0), (1.6, 0.4, 1.6)),
                                size((0.04, 0.04), (0.07, 0.07)), color(WIND, WIND_BLUE)],
               [drag(1.2), attractor(2.5, (0, 0.6, 0), 0.0), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, render=STRETCHED, burst=60, space=LOCAL),
        system(t, "Clouds", 10, [position(kind=1, radius=0.3), lifetime(0.8, 1.1), velocity((0, 0.4, 0), (0.3, 0.2, 0.3)),
                                 size((0.3, 0.3), (0.45, 0.45)), color(WIND)],
               [size_over_life((0, 0.6), (1, 1.4)), alpha_over_life((0, 0), (0.3, 0.7), (1, 0))], texture=DOT, burst=8, space=WORLD, blend=ALPHA),
    ]

def cyclone(t):
    return [
        system(t, "Funnel", 16, [position(kind=1, radius=0.02), lifetime(0.6, 0.8), velocity((0, 2.2, 0), (0.05, 0.2, 0.05)),
                                 size((0.5, 0.5), (0.6, 0.6)), color(WIND_BLUE)],
               [size_over_life((0, 0.6), (1, 2.0)), alpha_over_life((0, 0), (0.2, 0.9), (1, 0))], texture=RING, burst=12, space=WORLD),
        system(t, "Swirl", 120, [position(kind=1, radius=0.5), lifetime(0.6, 1.0), velocity((0, 2.0, 0), (2.2, 0.6, 2.2)),
                                 size((0.04, 0.04), (0.07, 0.07)), color(WIND, WIND_BLUE)],
               [drag(1.0), attractor(3.0, (0, 1.0, 0), 0.0), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, render=STRETCHED, burst=90, space=LOCAL),
        system(t, "Dust", 14, [position(kind=1, radius=0.4), lifetime(0.6, 0.9), velocity((0, 0.3, 0), (0.6, 0.2, 0.6), outward=1.4, kind=1, radius=0.4),
                               size((0.3, 0.3), (0.5, 0.5)), color(WIND)],
               [drag(2.0), size_over_life((0, 0.5), (1, 1.5)), alpha_over_life((0, 0), (0.25, 0.7), (1, 0))], texture=DOT, burst=10, space=WORLD, blend=ALPHA),
    ]

# Glimmer's: Star Kick's hit (a gold star flash, sparkles thrown out), Blessing on each ally (gold
# motes rising round it in a ring of light), Starfall on each enemy (stars streaking down onto it
# from high above, bursting where they land) and Haste on each hastened ally (blue streaks rushing
# forward past it).
STARLIGHT = (1.0, 0.9, 0.54, 1.0); STAR_WHITE = (1.0, 0.98, 0.88, 1.0); NIGHT = (0.55, 0.6, 1.0, 1.0)

def star_hit(t):
    return [
        system(t, "Flash", 2, [position(), lifetime(0.25, 0.25), velocity((0, 0, 0), (0, 0, 0)), size((0.8, 0.8), (0.8, 0.8)), color(STAR_WHITE)],
               [size_over_life((0, 0.3), (1, 1.2)), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Ring", 2, [position(), lifetime(0.35, 0.35), velocity((0, 0, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(STARLIGHT)],
               [size_over_life((0, 0.2), (1, 1.1)), alpha_over_life((0, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Sparkles", 50, [position(kind=1, radius=0.06), lifetime(0.35, 0.6), velocity((0, 0.8, 0), (2.0, 1.4, 2.0), outward=2.0, kind=1, radius=0.06),
                                   size((0.04, 0.04), (0.07, 0.07)), color(STARLIGHT, STAR_WHITE)],
               [drag(2.5), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=36, space=WORLD),
    ]

def blessing_fx(t):
    return [
        system(t, "Ring", 2, [position(), lifetime(0.8, 0.8), velocity((0, 0, 0), (0, 0, 0)), size((1.2, 1.2), (1.2, 1.2)), color(STARLIGHT)],
               [size_over_life((0, 1.4), (1, 0.6)), alpha_over_life((0, 0), (0.3, 0.9), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Motes", 60, [position(kind=1, radius=0.35), lifetime(0.8, 1.3), velocity((0, 1.1, 0), (0.2, 0.4, 0.2)),
                                size((0.04, 0.04), (0.08, 0.08)), color(STARLIGHT, STAR_WHITE)],
               [drag(0.6), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=45, space=WORLD),
        system(t, "Glow", 2, [position(), lifetime(0.6, 0.6), velocity((0, 0.4, 0), (0, 0, 0)), size((0.9, 0.9), (0.9, 0.9)), color((1.0, 0.85, 0.45, 0.6))],
               [size_over_life((0, 0.5), (0.4, 1.0), (1, 1.2)), alpha_over_life((0, 0), (0.3, 0.7), (1, 0))], texture=DOT, burst=1, space=WORLD),
    ]

def starfall_fx(t):
    """Spawned high over the target (the prefab's emitter is raised): stars streak down and burst."""
    return [
        system(t, "Stars", 16, [position(kind=1, radius=0.45), lifetime(0.45, 0.6), velocity((0, -5.5, 0), (0.6, 0.6, 0.6)),
                                size((0.16, 0.16), (0.22, 0.22)), color(STARLIGHT, STAR_WHITE)],
               [alpha_over_life((0, 1), (0.9, 1), (1, 0))], texture=DOT, burst=10, space=WORLD),
        system(t, "Trails", 160, [position(kind=1, radius=0.45), lifetime(0.45, 0.6), velocity((0, -5.5, 0), (0.6, 0.6, 0.6)),
                                  size((0.05, 0.05), (0.07, 0.07)), color(NIGHT, STARLIGHT)],
               [alpha_over_life((0, 0.9), (1, 0))], texture=DOT, render=STRETCHED, burst=60, space=WORLD),
    ]

def starfall_land(t):
    return [
        # The stars take about half a second to fall: these stay unseen until then.
        system(t, "Flash", 2, [position(), lifetime(0.8, 0.8), velocity((0, 0, 0), (0, 0, 0)), size((1.2, 1.2), (1.2, 1.2)), color(STAR_WHITE)],
               [size_over_life((0, 0.2), (0.55, 0.3), (1, 1.3)), alpha_over_life((0, 0), (0.55, 0), (0.62, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Sparkles", 60, [position(kind=1, radius=0.3), lifetime(1.0, 1.3), velocity((0, 0.8, 0), (0.9, 0.5, 0.9), outward=0.8, kind=1, radius=0.3),
                                   size((0.04, 0.04), (0.07, 0.07)), color(STARLIGHT, STAR_WHITE)],
               [drag(0.5), alpha_over_life((0, 0), (0.4, 0), (0.45, 1), (1, 0))], texture=DOT, burst=45, space=WORLD),
    ]

def haste_fx(t):
    return [
        system(t, "Streaks", 60, [position(kind=1, radius=0.35), lifetime(0.3, 0.5), velocity((0, 0.3, 0), (0.2, 0.3, 0.2)),
                                  size((0.04, 0.04), (0.06, 0.06)), color(NIGHT, (0.8, 0.9, 1.0, 1.0))],
               [alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, render=STRETCHED, burst=40, space=WORLD),
        system(t, "Swirl", 4, [position(), lifetime(0.5, 0.6), velocity((0, 1.0, 0), (0, 0.2, 0)), size((0.8, 0.8), (0.8, 0.8)), color(NIGHT)],
               [size_over_life((0, 0.5), (1, 1.3)), alpha_over_life((0, 0), (0.3, 0.8), (1, 0))], texture=RING, burst=3, space=WORLD),
    ]

# Wisp's: Spook's fright on its foe (a violet puff with ghostly rings bursting out), Mend's lantern
# light on the one it mends (a warm glow and gold motes drifting up), Purify's wash on each ally (a
# bright mint flash and white sparkles rising, flecks of dark shaken off) and the Mending tick (a
# small warm glow as it heals at the start of its turn).
GHOSTLY = (0.75, 0.7, 1.0, 1.0); LANTERN = (1.0, 0.85, 0.45, 1.0); MINT = (0.6, 1.0, 0.88, 1.0)

def spook_hit(t):
    return [
        system(t, "Puff", 12, [position(kind=1, radius=0.15), lifetime(0.5, 0.8), velocity((0, 0.3, 0), (0.6, 0.4, 0.6), outward=1.2, kind=1, radius=0.15),
                               size((0.35, 0.35), (0.55, 0.55)), color((0.6, 0.55, 0.9, 0.6))],
               [drag(2.0), size_over_life((0, 0.5), (1, 1.5)), alpha_over_life((0, 0), (0.15, 1), (1, 0))], texture=DOT, burst=10, space=WORLD, blend=ALPHA),
        system(t, "Rings", 4, [position(), lifetime(0.45, 0.6), velocity((0, 0, 0), (0, 0, 0)), size((0.8, 0.8), (0.8, 0.8)), color(GHOSTLY)],
               [size_over_life((0, 0.2), (1, 1.6)), alpha_over_life((0, 1), (1, 0))], texture=RING, burst=3, space=WORLD),
        system(t, "Wisps", 40, [position(kind=1, radius=0.1), lifetime(0.4, 0.7), velocity((0, 0.6, 0), (1.6, 0.8, 1.6), outward=1.8, kind=1, radius=0.1),
                                size((0.05, 0.05), (0.08, 0.08)), color(GHOSTLY, (1, 1, 1, 1))],
               [drag(2.5), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=30, space=WORLD),
    ]

def mend_fx(t):
    return [
        system(t, "Glow", 2, [position(), lifetime(1.0, 1.0), velocity((0, 0, 0), (0, 0, 0)), size((1.6, 1.6), (1.6, 1.6)), color((1.0, 0.85, 0.5, 0.55))],
               [size_over_life((0, 0.4), (0.4, 1.0), (1, 1.1)), alpha_over_life((0, 0), (0.3, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Motes", 60, [position(kind=1, radius=0.4), lifetime(0.9, 1.4), velocity((0, 0.8, 0), (0.2, 0.3, 0.2)),
                                size((0.05, 0.05), (0.09, 0.09)), color(LANTERN, (1.0, 0.97, 0.8, 1.0))],
               [drag(0.6), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=45, space=WORLD),
        system(t, "Ring", 2, [position(), lifetime(0.7, 0.7), velocity((0, 0.8, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color(LANTERN)],
               [size_over_life((0, 1.5), (1, 1.0)), alpha_over_life((0, 0), (0.2, 0.9), (1, 0))], texture=RING, burst=1, space=WORLD),
    ]

def purify_fx(t):
    return [
        system(t, "Flash", 2, [position(), lifetime(0.5, 0.5), velocity((0, 0, 0), (0, 0, 0)), size((1.8, 1.8), (1.8, 1.8)), color((0.8, 1.0, 0.95, 0.8))],
               [size_over_life((0, 0.3), (0.5, 1.0), (1, 1.2)), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Ring", 2, [position(), lifetime(0.6, 0.6), velocity((0, 0, 0), (0, 0, 0)), size((1.4, 1.4), (1.4, 1.4)), color(MINT)],
               [size_over_life((0, 0.3), (1, 1.4)), alpha_over_life((0, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Sparkles", 60, [position(kind=1, radius=0.4), lifetime(0.8, 1.2), velocity((0, 1.2, 0), (0.3, 0.4, 0.3)),
                                   size((0.05, 0.05), (0.09, 0.09)), color(MINT, (1, 1, 1, 1))],
               [drag(0.8), alpha_over_life((0, 0), (0.15, 1), (1, 0))], texture=DOT, burst=45, space=WORLD),
        system(t, "Flecks", 30, [position(kind=1, radius=0.25), lifetime(0.5, 0.8), velocity((0, 0.4, 0), (0.8, 0.3, 0.8), outward=1.4, kind=1, radius=0.25),
                                 size((0.06, 0.06), (0.09, 0.09)), color((0.3, 0.25, 0.4, 0.9))],
               [gravity(0.6), drag(1.5), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=18, space=WORLD, blend=ALPHA),
    ]

def mending_tick(t):
    return [
        system(t, "Glow", 2, [position(), lifetime(0.7, 0.7), velocity((0, 0.2, 0), (0, 0, 0)), size((1.0, 1.0), (1.0, 1.0)), color((1.0, 0.85, 0.5, 0.5))],
               [size_over_life((0, 0.5), (1, 1.1)), alpha_over_life((0, 0), (0.3, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Motes", 30, [position(kind=1, radius=0.3), lifetime(0.6, 1.0), velocity((0, 0.7, 0), (0.15, 0.2, 0.15)),
                                size((0.04, 0.04), (0.07, 0.07)), color(LANTERN)],
               [alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=18, space=WORLD),
    ]

# Thistle's: Roll's hit (dust kicked up and quill flecks), Curl Up on itself (quills flaring in a
# ring and a red pulse: the taunt), Quill Burst on each enemy (a spray of quills streaking into it,
# a puff where they stick).
QUILL_BROWN = (0.55, 0.4, 0.3, 1.0); QUILL_PALE = (0.95, 0.85, 0.7, 1.0); TAUNT_RED = (1.0, 0.35, 0.25, 1.0)

def roll_hit(t):
    return [
        system(t, "Dust", 12, [position(kind=1, radius=0.15), lifetime(0.5, 0.8), velocity((0, 0.4, 0), (0.8, 0.3, 0.8), outward=1.0, kind=1, radius=0.15),
                               size((0.3, 0.3), (0.5, 0.5)), color((0.75, 0.65, 0.5, 0.7))],
               [drag(2.0), size_over_life((0, 0.5), (1, 1.4)), alpha_over_life((0, 0), (0.15, 1), (1, 0))], texture=DOT, burst=10, space=WORLD, blend=ALPHA),
        system(t, "Flecks", 40, [position(kind=1, radius=0.1), lifetime(0.35, 0.6), velocity((0, 1.0, 0), (1.8, 1.0, 1.8), outward=2.0, kind=1, radius=0.1),
                                 size((0.05, 0.05), (0.08, 0.08)), color(QUILL_BROWN, QUILL_PALE)],
               [gravity(1.5), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, burst=26, space=WORLD),
        system(t, "Flash", 2, [position(), lifetime(0.2, 0.2), velocity((0, 0, 0), (0, 0, 0)), size((0.7, 0.7), (0.7, 0.7)), color((1, 0.95, 0.85, 1))],
               [size_over_life((0, 0.4), (1, 1.1)), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
    ]

def curl_fx(t):
    return [
        system(t, "Quills", 50, [position(kind=1, radius=0.35), lifetime(0.35, 0.5), velocity((0, 0.2, 0), (0.2, 0.2, 0.2), outward=2.2, kind=1, radius=0.35),
                                 size((0.05, 0.05), (0.07, 0.07)), color(QUILL_PALE, QUILL_BROWN)],
               [drag(4.0), alpha_over_life((0, 1), (1, 0))], texture=DOT, render=STRETCHED, burst=36, space=WORLD),
        system(t, "Pulse", 4, [position(), lifetime(0.6, 0.6), velocity((0, 0, 0), (0, 0, 0)), size((1.4, 1.4), (1.4, 1.4)), color(TAUNT_RED)],
               [size_over_life((0, 0.4), (1, 1.6)), alpha_over_life((0, 0.9), (1, 0))], texture=RING, burst=2, space=WORLD),
        system(t, "Glow", 2, [position(), lifetime(0.5, 0.5), velocity((0, 0, 0), (0, 0, 0)), size((1.2, 1.2), (1.2, 1.2)), color((1.0, 0.4, 0.3, 0.45))],
               [size_over_life((0, 0.6), (1, 1.2)), alpha_over_life((0, 0), (0.3, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
    ]

def quill_burst_fx(t):
    """On each enemy: quills streak in from Thistle's side (it stands to their -X... any side: they
    come in from above and around) and stick with a puff."""
    return [
        system(t, "Quills", 40, [position(kind=1, radius=0.6), lifetime(0.18, 0.25), velocity((0, -1.5, 0), (0.3, 0.3, 0.3), outward=-3.5, kind=1, radius=0.6),
                                 size((0.06, 0.06), (0.08, 0.08)), color(QUILL_PALE, QUILL_BROWN)],
               [alpha_over_life((0, 0), (0.2, 1), (1, 1))], texture=DOT, render=STRETCHED, burst=24, space=WORLD),
        system(t, "Puff", 10, [position(kind=1, radius=0.12), lifetime(0.5, 0.8), velocity((0, 0.3, 0), (0.6, 0.3, 0.6), outward=0.8, kind=1, radius=0.12),
                               size((0.25, 0.25), (0.4, 0.4)), color((0.75, 0.65, 0.55, 0.6))],
               [drag(2.0), size_over_life((0, 0.4), (1, 1.4)), alpha_over_life((0, 0), (0.3, 0), (0.4, 1), (1, 0))], texture=DOT, burst=8, space=WORLD, blend=ALPHA),
        system(t, "Flecks", 30, [position(kind=1, radius=0.1), lifetime(0.4, 0.6), velocity((0, 0.8, 0), (1.2, 0.8, 1.2), outward=1.4, kind=1, radius=0.1),
                                 size((0.04, 0.04), (0.06, 0.06)), color(QUILL_BROWN)],
               [gravity(1.4), alpha_over_life((0, 0), (0.3, 0), (0.35, 1), (1, 0))], texture=DOT, burst=18, space=WORLD),
    ]

# Puffcap's: Bonk's hit (a soft thump of spores), Snooze Spores on its target (a drowsy lilac puff
# and sparkling spores), Spore Cloud on each enemy (a pale blue cloud billowing), and sleep itself,
# for any unit: Asleep (looping over its head while the stun lasts: Zs drifting up, swaying, growing)
# and Snooze (as its turn is slept through: a puff of Zs).
SPORE = (0.82, 0.9, 1.0, 1.0); SPORE_BLUE = (0.45, 0.66, 0.86, 1.0); DROWSY = (0.8, 0.7, 1.0, 1.0)

def bonk_hit(t):
    return [
        system(t, "Flash", 2, [position(), lifetime(0.22, 0.22), velocity((0, 0, 0), (0, 0, 0)), size((0.8, 0.8), (0.8, 0.8)), color((1, 1, 1, 1))],
               [size_over_life((0, 0.4), (1, 1.2)), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=1, space=WORLD),
        system(t, "Ring", 2, [position(), lifetime(0.35, 0.35), velocity((0, 0, 0), (0, 0, 0)), size((0.9, 0.9), (0.9, 0.9)), color(SPORE)],
               [size_over_life((0, 0.3), (1, 1.3)), alpha_over_life((0, 1), (1, 0))], texture=RING, burst=1, space=WORLD),
        system(t, "Spores", 40, [position(kind=1, radius=0.1), lifetime(0.5, 0.9), velocity((0, 0.6, 0), (1.2, 0.6, 1.2), outward=1.4, kind=1, radius=0.1),
                                 size((0.04, 0.04), (0.07, 0.07)), color(SPORE, SPORE_BLUE)],
               [drag(2.0), alpha_over_life((0, 1), (1, 0))], texture=DOT, burst=28, space=WORLD),
    ]

def snooze_spores(t):
    return [
        system(t, "Puff", 12, [position(kind=1, radius=0.2), lifetime(0.8, 1.2), velocity((0, 0.25, 0), (0.4, 0.2, 0.4), outward=0.6, kind=1, radius=0.2),
                               size((0.4, 0.4), (0.6, 0.6)), color((0.75, 0.65, 0.95, 0.55))],
               [drag(1.5), size_over_life((0, 0.5), (1, 1.6)), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=10, space=WORLD, blend=ALPHA),
        system(t, "Sparkles", 50, [position(kind=1, radius=0.4), lifetime(0.8, 1.3), velocity((0, 0.3, 0), (0.3, 0.3, 0.3)),
                                   size((0.04, 0.04), (0.07, 0.07)), color(DROWSY, (1, 1, 1, 1))],
               [drag(0.8), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=36, space=WORLD),
    ]

def spore_cloud(t):
    return [
        system(t, "Cloud", 16, [position(kind=1, radius=0.35), lifetime(1.0, 1.4), velocity((0, 0.2, 0), (0.5, 0.2, 0.5), outward=0.7, kind=1, radius=0.35),
                                size((0.5, 0.5), (0.8, 0.8)), color((0.7, 0.82, 0.95, 0.6))],
               [drag(1.6), size_over_life((0, 0.5), (1, 1.6)), alpha_over_life((0, 0), (0.15, 1), (0.7, 0.6), (1, 0))], texture=DOT, burst=12, space=WORLD, blend=ALPHA),
        system(t, "Spores", 60, [position(kind=1, radius=0.5), lifetime(1.0, 1.5), velocity((0, 0.15, 0), (0.4, 0.2, 0.4)),
                                 size((0.04, 0.04), (0.07, 0.07)), color(SPORE, SPORE_BLUE)],
               [gravity(0.1), drag(1.2), alpha_over_life((0, 0), (0.2, 1), (1, 0))], texture=DOT, burst=45, space=WORLD),
    ]

def asleep(t):
    """Looping over a sleeper's head: a Z every half second drifting up and to the side, growing,
    tilting, fading; a faint lilac haze."""
    return [
        system(t, "Zs", 6, [position(kind=1, radius=0.05), lifetime(1.6, 1.8), velocity((0.14, 0.3, 0), (0.04, 0.04, 0.04)),
                            size((0.08, 0.08), (0.08, 0.08)), color((1, 1, 1, 1)), rotation(-0.3, -0.1)],
               [size_over_life((0, 0.3), (0.5, 0.55), (1, 0.75)), alpha_over_life((0, 0), (0.15, 1), (0.75, 1), (1, 0))],
               texture=SNOOZE_Z, space=WORLD, rate=1.8, blend=ALPHA),
        system(t, "Haze", 4, [position(), lifetime(1.4, 1.4), velocity((0, 0.05, 0), (0, 0, 0)), size((0.35, 0.35), (0.35, 0.35)), color((0.7, 0.6, 1.0, 0.25))],
               [alpha_over_life((0, 0), (0.5, 1), (1, 0))], texture=DOT, rate=1.4),
    ]

def snooze(t):
    """As a sleeper's turn passes: three Zs puffed up together and a soft lilac ring."""
    return [
        system(t, "Zs", 4, [position(kind=1, radius=0.12), lifetime(1.0, 1.2), velocity((0, 0.8, 0), (0.5, 0.2, 0.5)),
                            size((0.06, 0.06), (0.09, 0.09)), color((1, 1, 1, 1)), rotation(-0.4, 0.2)],
               [drag(1.2), size_over_life((0, 0.25), (0.3, 0.6), (1, 0.75)), alpha_over_life((0, 0), (0.1, 1), (0.7, 1), (1, 0))],
               texture=SNOOZE_Z, burst=3, space=WORLD, blend=ALPHA),
        system(t, "Ring", 2, [position(), lifetime(0.6, 0.6), velocity((0, 0, 0), (0, 0, 0)), size((0.9, 0.9), (0.9, 0.9)), color(DROWSY)],
               [size_over_life((0, 0.3), (1, 1.4)), alpha_over_life((0, 0.8), (1, 0))], texture=RING, burst=1, space=WORLD),
    ]

def burn_tick(t):
    return [
        system(t, "Flames", 30, [position(kind=1, radius=0.22), lifetime(0.4, 0.7), velocity((0, 1.4, 0), (0.25, 0.4, 0.25)),
                                 size((0.1, 0.1), (0.2, 0.2)), color(FIRE, FIRE_DEEP)],
               [size_over_life((0, 1), (1, 0.2)), alpha_over_life((0, 0), (0.15, 1), (1, 0))], texture=DOT, burst=24, space=WORLD),
        system(t, "Smoke", 10, [position(kind=1, radius=0.2), lifetime(0.8, 1.2), velocity((0, 0.9, 0), (0.2, 0.3, 0.2)),
                                size((0.2, 0.2), (0.3, 0.3)), color((0.35, 0.3, 0.38, 0.5))],
               [size_over_life((0, 0.6), (1, 1.6)), alpha_over_life((0, 0), (0.3, 0.6), (1, 0))], texture=DOT, burst=8, space=WORLD, blend=ALPHA),
    ]

def looping_prefab(name, effect_guid):
    """An effect that plays until whoever made it removes it (no FxLifetime)."""
    from bsgen import Doc
    have = {a["name"]: a["guid"] for a in assets() if a["type"].endswith("PrefabDocument") and a.get("group") == "Effects"}
    d = Doc(name)
    r = d.entity(name)
    d.add(r, "particle_effect", effect=effect_guid)
    g = d.write(have.get(name), prefab=True, group="Effects")
    print("prefab %-14s %s" % (name, g))
    return g


def fist_trail(t):
    return [
        system(t, "Glow", 30, [position(kind=1, radius=0.02), lifetime(0.08, 0.1), velocity((0, 0, 0), (0, 0, 0)),
                               size((0.9, 0.9), (1.0, 1.0)), color((0.49, 0.97, 0.89, 0.45))],
               [alpha_over_life((0, 0.6), (1, 0))], texture=DOT, rate=60.0),
        system(t, "Motes", 120, [position(kind=1, radius=0.18), lifetime(0.25, 0.45), velocity((0, 0, 0), (0.3, 0.3, 0.3)),
                                 size((0.06, 0.06), (0.12, 0.12)), color(TEAL, PALE_TEAL)],
               [size_over_life((0, 1), (1, 0.3)), alpha_over_life((0, 1), (1, 0))], texture=DOT, space=WORLD, rate=160.0),
    ]


def fist_prefab(name, fist_model, trail_guid, lifetime_class, seconds, scale):
    """Rock Throw's projectile: the stone fist (its model's prefab, as `Body`, which the flight hides
    where it lands) in its teal trail."""
    from bsgen import Doc
    have = {a["name"]: a["guid"] for a in assets() if a["type"].endswith("PrefabDocument") and a.get("group") == "Effects"}
    d = Doc(name)
    r = d.entity(name)
    d.add(r, "particle_effect", effect=trail_guid)
    d.script(r, (lifetime_class, {"lifetime": float(seconds)}))
    body = d.entity("Body", parent=r)
    d.instance(fist_model, scale=(scale, scale, scale), parent=body)
    g = d.write(have.get(name), prefab=True, group="Effects")
    print("prefab %-14s %s" % (name, g))
    return g


def prefab(name, effect_guid, lifetime_class, seconds, raised=0.0, then=None):
    """A one-shot effect prefab: the effect, and FxLifetime to remove it after `seconds`. `raised`
    lifts the emitter that far over where the prefab is spawned (Starfall's stars fall from high);
    `then` a second effect at the spawn point itself."""
    from bsgen import Doc
    have = {a["name"]: a["guid"] for a in assets() if a["type"].endswith("PrefabDocument") and a.get("group") == "Effects"}
    d = Doc(name)
    r = d.entity(name)
    if raised:
        high = d.entity("High", (0.0, raised, 0.0), parent=r)
        d.add(high, "particle_effect", effect=effect_guid)
        if then:
            d.add(r, "particle_effect", effect=then)
    else:
        d.add(r, "particle_effect", effect=effect_guid)
    d.script(r, (lifetime_class, {"lifetime": float(seconds)}))
    g = d.write(have.get(name), prefab=True, group="Effects")
    print("prefab %-14s %s" % (name, g))
    return g


def main():
    soft_dot(); write_claw(); write_bite(); write_snooze()
    lifetime_class = {a["name"]: a["guid"] for a in assets()
                      if a["type"].endswith("BehaviorClassAsset")}.get("FxLifetime")
    if lifetime_class is None:
        raise SystemExit("no FxLifetime class asset: build the code and run behaviors.py first")
    effect("BeamCharge", charge); effect("BeamFire", fire)
    prefab("FxBeamImpact", effect("BeamImpact", impact), lifetime_class, 1.8)
    prefab("FxClaw", effect("ClawSlash", claw), lifetime_class, 1.0)
    prefab("FxBite", effect("BiteSnap", bite), lifetime_class, 1.0)
    for variant, (light, dark) in GOO.items():
        prefab("FxGooBlob" + variant, effect("GooBlob" + variant, goo_blob(light, dark)), lifetime_class, 3.0)
        prefab("FxGooSplat" + variant, effect("GooSplat" + variant, goo_splat(light, dark)), lifetime_class, 1.2)
    prefab("FxSlam", effect("GolemSlam", quake(1.0, 14, 10)), lifetime_class, 1.4)
    prefab("FxRockHit", effect("GolemRockHit", quake(0.7, 10, 6)), lifetime_class, 1.2)
    prefab("FxHarden", effect("GolemHarden", harden), lifetime_class, 1.0)
    prefab("FxCrumble", effect("GolemCrumble", crumble), lifetime_class, 2.0)
    looping_prefab("FxGuardAura", effect("GuardAura", guard_aura))
    prefab("FxLeafBurst", effect("BrambleLeafBurst", leaf_burst), lifetime_class, 1.4)
    prefab("FxHeal", effect("FennelHeal", heal_glow), lifetime_class, 1.6)
    prefab("FxPollen", effect("FennelPollen", pollen), lifetime_class, 1.8)
    prefab("FxEmberBolt", effect("EmberBolt", fire_bolt(0.7)), lifetime_class, 3.0)
    prefab("FxFireball", effect("EmberFireball", fire_bolt(1.2)), lifetime_class, 3.0)
    prefab("FxFireHit", effect("EmberFireHit", fire_hit), lifetime_class, 1.2)
    prefab("FxFlare", effect("EmberFlare", flare), lifetime_class, 1.6)
    prefab("FxBurnTick", effect("EmberBurnTick", burn_tick), lifetime_class, 1.4)
    prefab("FxEmberSpark", effect("EmberSpark", ember_spark), lifetime_class, 3.0)
    prefab("FxSparkHit", effect("EmberSparkHit", spark_hit), lifetime_class, 1.0)
    prefab("FxBigFireball", effect("EmberBigFireball", fireball), lifetime_class, 3.0)
    prefab("FxFireBurst", effect("EmberFireBurst", fire_burst), lifetime_class, 1.6)
    prefab("FxStoneBolt", effect("ElementalStoneBolt", stone_bolt), lifetime_class, 3.0)
    prefab("FxRockfall", effect("ElementalRockfall", rockfall), lifetime_class, 1.6)
    prefab("FxWindBolt", effect("ElementalWindBolt", wind_bolt), lifetime_class, 3.0)
    prefab("FxWindHit", effect("ElementalWindHit", wind_hit), lifetime_class, 1.2)
    prefab("FxSquall", effect("ElementalSquall", squall), lifetime_class, 1.6)
    prefab("FxCyclone", effect("ElementalCyclone", cyclone), lifetime_class, 1.6)
    prefab("FxStarHit", effect("GlimmerStarHit", star_hit), lifetime_class, 1.0)
    prefab("FxBlessing", effect("GlimmerBlessing", blessing_fx), lifetime_class, 1.6)
    prefab("FxStarfall", effect("GlimmerStarfall", starfall_fx), lifetime_class, 1.6, raised=2.6,
           then=effect("GlimmerStarfallLand", starfall_land))
    prefab("FxHaste", effect("GlimmerHaste", haste_fx), lifetime_class, 1.0)
    prefab("FxSpookHit", effect("WispSpookHit", spook_hit), lifetime_class, 1.2)
    prefab("FxMend", effect("WispMend", mend_fx), lifetime_class, 1.8)
    prefab("FxPurify", effect("WispPurify", purify_fx), lifetime_class, 1.6)
    prefab("FxMendingTick", effect("WispMendingTick", mending_tick), lifetime_class, 1.2)
    prefab("FxRollHit", effect("ThistleRollHit", roll_hit), lifetime_class, 1.2)
    prefab("FxCurl", effect("ThistleCurl", curl_fx), lifetime_class, 1.2)
    prefab("FxQuillBurst", effect("ThistleQuillBurst", quill_burst_fx), lifetime_class, 1.4)
    prefab("FxBonkHit", effect("PuffcapBonkHit", bonk_hit), lifetime_class, 1.2)
    prefab("FxSnoozeSpores", effect("PuffcapSnoozeSpores", snooze_spores), lifetime_class, 1.6)
    prefab("FxSporeCloud", effect("PuffcapSporeCloud", spore_cloud), lifetime_class, 1.8)
    prefab("FxSnooze", effect("Snooze", snooze), lifetime_class, 1.4)
    looping_prefab("FxAsleep", effect("Asleep", asleep))
    prefab("FxWaterBall", effect("RippleWaterBall", goo_blob(WATER, WATER_DARK)), lifetime_class, 3.0)
    prefab("FxWaterSplash", effect("RippleWaterSplash", goo_splat(WATER, WATER_DARK)), lifetime_class, 1.2)
    prefab("FxSoak", effect("RippleSoak", soak), lifetime_class, 1.8)
    prefab("FxTidalWave", effect("RippleTidalWave", tidal_wave), lifetime_class, 1.4)
    prefab("FxScreech", effect("BatScreech", screech), lifetime_class, 1.2)
    prefab("FxDrain", effect("BatDrain", drain), lifetime_class, 1.4)
    fist = [a["guid"] for a in assets() if a["type"].endswith("PrefabDocument") and a.get("group") == "Models/GolemFist/GolemFist"]
    if fist:
        fist_prefab("FxGolemFist", fist[0], effect("GolemFistTrail", fist_trail), lifetime_class, 3.0, 2.6)
    else:
        print("no GolemFist model yet (units.py import GolemFist): FxGolemFist skipped")
    print(mcp("asset_cook", {}))


if __name__ == "__main__":
    main()
