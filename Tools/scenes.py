#!/usr/bin/env python3
"""scenes.py: BattleSim's two scenes (group Scenes), written through the editor's MCP (bsgen.py
builds the XML from the running editor's component_schema), each checked with scene_validate.

The stage, the same in both: a flagstone arena (an oval of 13 by 9 m) in a meadow, ringed by a low
rim, with pillars, banners (the player's blue on the left, the enemy's red on the right) and two
braziers along its back, rocks and trees beyond it, a late afternoon sun (look.py's environment
profile), and the camera at the arena's front, raised, looking down at both teams.

The two teams face each other across it, as the original's two rows did (its Ally1-3 and
Enemy1-3 stand points; its fourth of each stood empty and is left out): the player's Pip, Fennel
and Bramble on the left, the enemy's Golem, Bat and Slime on the right.

The animated models (units.py imports them) replace the placeholders one by one as they are made:
Pip (in Julius's place) and the Slime so far, scaled to the stage. Each is its prefab instance
under the fighter's Model, ClipRelay and ModelVariant added to the instance's root (its clip events
to the Fighter; its look for its variant, in the title too), and under that root the sockets its
moves need: Pip's BeamSocket (on the beam bone) with BeamCharge and BeamFire (idle until the
Fighter plays them), the Slime's CastSocket (on fx_cast). The enemy's Slimes are its green variant
(ModelVariant's and the Fighter's `variant`: the look, and the goo's colour). A model not imported
yet is its placeholder.
- Battle: each fighter an entity with the Fighter behaviour (its card, team and row slot), its
  model under Model, its plate (a GUI billboard of FighterPlate) under Plate, and its ground
  markers (decals of markers.py's textures): its target mark under Ring and its turn mark (gold)
  under Marker; the scene's behaviour is BattleManager.
- Title: the stage and the models alone (no Fighter, no plates), and the bat (the original's
  fifth card, which it never fielded) over the arena; the title screen covers it.

Run after art.py, models.py, look.py, importui.py, effects.py and markers.py. A re-run writes over the same
scenes, keeping their ids.
"""
import math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bsgen import NIL, Doc, add_op, assets, behaviors_value, mcp, yaw, pitch
import art, look, models

# (card, model, row slot, position, plate size class, ring radius, variant). The model is an
# animated one's name (ANIMATED) or a placeholder prefab's (models.py).
PLAYER = [
    ("Pip", "Pip", 0, (-2.8, 0.0, -2.2), "medium", 0.62, ""),
    ("Fennel", "Fennel", 1, (-4.8, 0.0, 0.2), "medium", 0.66, ""),
    ("Bramble", "Bramble", 2, (-2.6, 0.0, 2.4), "medium", 0.8, ""),
]
ENEMY = [
    ("Golem", "Golem", 0, (2.8, 0.0, -2.2), "large", 0.9, ""),
    ("Bat", "Bat", 1, (4.8, 0.0, 0.2), "small", 0.62, ""),
    ("Slime", "Slime", 2, (2.6, 0.0, 2.4), "small", 0.62, "Green"),
]

# The Test scene: every card of the roster on each side, at one stand point a side (the test
# turns on the two picked): (card, model, plate size class, ring radius, variant a side).
TEST_UNITS = [
    ("Pip", "Pip", "medium", 0.62, ("", "")),
    ("Slime", "Slime", "small", 0.62, ("", "Green")),
    ("Golem", "Golem", "large", 0.9, ("", "")),
    ("Bat", "Bat", "small", 0.62, ("", "")),
    ("Bramble", "Bramble", "medium", 0.8, ("", "")),
    ("Fennel", "Fennel", "medium", 0.66, ("", "")),
    ("Ripple", "Ripple", "medium", 0.66, ("", "")),
    ("Ember", "Ember", "medium", 0.66, ("", "")),
    ("Fire Elemental", "Elemental", "medium", 0.66, ("Fire", "Fire")),
    ("Water Elemental", "Elemental", "medium", 0.66, ("Water", "Water")),
    ("Earth Elemental", "Elemental", "medium", 0.66, ("Earth", "Earth")),
    ("Air Elemental", "Elemental", "medium", 0.66, ("Air", "Air")),
    ("Glimmer", "Glimmer", "medium", 0.66, ("", "")),
    ("Wisp", "Wisp", "medium", 0.66, ("", "")),
    ("Thistle", "Thistle", "medium", 0.66, ("", "")),
    ("Puffcap", "Puffcap", "medium", 0.66, ("", "")),
    ("Salamite", "Salamite", "small", 0.66, ("", "")),
    ("Axolittle", "Axolittle", "small", 0.66, ("", "")),
    ("Serpibloom", "Serpibloom", "small", 0.62, ("", "")),
]
TEST_AT = ((-2.4, 0.0, 0.6), (2.4, 0.0, 0.6))

# Where each fighter's plate hangs: just over its head (or its ears, gills or wings), in metres.
PLATE_HEIGHT = {"Salamite": 1.4, "Axolittle": 1.4, "Serpibloom": 1.35, "Pip": 1.55, "Fennel": 1.6, "Bramble": 1.25, "Golem": 2.9, "Bat": 1.95, "Slime": 1.3, "Ripple": 1.5, "Ember": 1.45, "Elemental": 2.05, "Glimmer": 1.75, "Wisp": 1.65, "Thistle": 1.55, "Puffcap": 1.4}

# The animated models: their scale on the stage, their sockets, and the placeholder each stands in
# for until it is imported (by variant).
ANIMATED = {
    "Pip": {"scale": 1.5, "socket": "beam", "placeholder": {"": "Julius"}},
    "Slime": {"scale": 2.0, "socket": "cast", "placeholder": {"": "SlimeBlue", "Green": "SlimeGreen"}},
    "Golem": {"scale": 2.6, "socket": "cast", "placeholder": {"": "Golem"}},
    "Bat": {"scale": 1.4, "socket": "cast", "placeholder": {"": "Bat"}},
    "Bramble": {"scale": 1.6, "socket": "cast", "placeholder": {"": "SlimeBlue"}},
    "Fennel": {"scale": 1.5, "socket": "cast", "placeholder": {"": "Julius"}},
    "Ripple": {"scale": 1.5, "socket": "cast", "placeholder": {"": "SlimeBlue"}},
    "Ember": {"scale": 1.5, "socket": "cast", "placeholder": {"": "SlimeGreen"}},
    "Salamite": {"scale": 1.5, "socket": "cast", "placeholder": {"": "SlimeGreen"}},
    "Axolittle": {"scale": 1.5, "socket": "cast", "placeholder": {"": "SlimeBlue"}},
    "Serpibloom": {"scale": 1.5, "socket": "cast", "placeholder": {"": "SlimeGreen"}},
    "Puffcap": {"scale": 1.6, "socket": "cast", "placeholder": {"": "SlimeBlue"}},
    "Thistle": {"scale": 1.6, "socket": "cast", "placeholder": {"": "SlimeBlue"}},
    "Wisp": {"scale": 1.5, "socket": "cast", "placeholder": {"": "SlimeBlue"}},
    "Glimmer": {"scale": 1.5, "socket": "cast", "placeholder": {"": "SlimeBlue"}},
    "Elemental": {"scale": 1.6, "socket": "cast",
                  "placeholder": {"Fire": "SlimeGreen", "Water": "SlimeBlue", "Earth": "SlimeGreen", "Air": "SlimeBlue"}},
}
# The teams face each other square: yours +X, the enemy's -X (the camera's slant does the rest).
FACING = {0: float(os.environ.get("BATTLESIM_FACE_PLAYER", "90")), 1: float(os.environ.get("BATTLESIM_FACE_ENEMY", "-90"))}
# The rows zigzag (the middle fighter wider out), so a front fighter's plate does not hide the one
# behind it.

CAMERA_POS = (0.0, 4.6, 9.6)
CAMERA_LOOK = (0.0, 0.9, 0.2)
FOV = math.radians(46.0)
# The camera turned about the arena's middle toward your side (negative: from behind your left), so
# the field runs away from you on a slant, the teams squared off across it, rather than straight
# across the screen. BATTLESIM_CAMERA_YAW for a try.
CAMERA_YAW = float(os.environ.get("BATTLESIM_CAMERA_YAW", "-40"))
DIRECTIONAL, POINT = 0, 1
RIM_STONES = 36
# The arenas arenas.py imports (Blender models; see its docstring), in the order they are listed,
# and the lights each brings: its fires and lanterns, as (position, colour, intensity, range).
FIRE = {"r": 1.0, "g": 0.6, "b": 0.25, "a": 1.0}
LANTERN = {"r": 1.0, "g": 0.8, "b": 0.45, "a": 1.0}
CRYSTAL = {"r": 0.55, "g": 0.85, "b": 1.0, "a": 1.0}
ARENA_LIGHTS = {
    "RuneRuins": [((-7.2, 2.4, -2.6), FIRE, 6.0, 7.0), ((7.2, 2.4, -2.6), FIRE, 6.0, 7.0)],
    "StumpGlade": [((-4.4, 2.4, -3.9), LANTERN, 5.0, 7.0), ((4.4, 2.4, -3.9), LANTERN, 5.0, 7.0)],
    "SkyIsland": [((-5.6, 1.5, -4.6), CRYSTAL, 4.0, 6.0), ((5.8, 1.5, -4.4), CRYSTAL, 4.0, 6.0)],
}
TITLE_ARENA = "RuneRuins"
# The markers' colours (the Fighter's own, which it changes at run time, start from these).
TARGET_RED = (1.0, 0.25, 0.18, 0.8)
TURN_GOLD = (1.0, 0.8, 0.3, 0.95)


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


class Stage:
    def __init__(self, doc, meshes, mats):
        self.d, self.meshes, self.mats = doc, meshes, mats

    def mesh(self, name, mesh, mat, pos, scale, rot=(0, 0, 0, 1), parent=None):
        e = self.d.entity(name, pos, rot, scale, parent=parent)
        self.d.add(e, "mesh", mesh=self.meshes[mesh], materials=["<string>%s</string>" % self.mats[mat]])
        return e

    def build(self, arenas=None, shown=None):
        """The camera and the sun, then the arenas (each an instance under Arenas, `shown` the one
        left on; the battle picks its own at its start), or the primitive stage when none is
        imported."""
        d = self.d
        # The camera on a rig: CameraRig at the middle of the arena, turned CAMERA_YAW, and the
        # camera under it, back and up, pitched down at the rig. Turning or moving the rig (or the
        # camera under it) frames a moment of the battle; the battle's camera puts it back.
        dy = CAMERA_POS[1] - CAMERA_LOOK[1]
        dz = CAMERA_POS[2] - CAMERA_LOOK[2]
        # CameraShot between them, the identity at rest, is what a shot's sequence moves (shots.py).
        rig = d.entity("CameraRig", CAMERA_LOOK, yaw(CAMERA_YAW))
        shot = d.entity("CameraShot", parent=rig)
        cam = d.entity("Camera", (0.0, dy, dz), pitch(-math.degrees(math.atan2(dy, dz))), parent=shot)
        d.add(cam, "camera", fovYRadians=FOV, aspect=16.0 / 9.0, nearZ=0.1, farZ=200.0)
        # The sun: from the front left, low enough for long shadows.
        sun = d.entity("Sun", (0.0, 10.0, 0.0), qmul(yaw(-140.0), pitch(-48.0)))
        d.add(sun, "light", type=DIRECTIONAL, color={"r": 1.0, "g": 0.93, "b": 0.82, "a": 1.0},
              intensity=4.0, castsShadows=True)

        if arenas:
            holder = d.entity("Arenas")
            for name, prefab in arenas.items():
                e = d.entity(name, parent=holder)
                d.instance(prefab, parent=e)
                for (x, y, z), colour, intensity, reach in ARENA_LIGHTS.get(name, ()):
                    light = d.entity("Light", (x, y, z), parent=e)
                    d.add(light, "light", type=POINT, color=colour, intensity=intensity, range=reach)
                if name != shown:
                    d.set_active(e, False)
            return

        # The primitive stage (no arena imported yet). The ground and the arena.
        self.mesh("Meadow", "Plane", "Grass", (0.0, -0.06, 0.0), (90.0, 1.0, 90.0))
        self.mesh("Arena", "Cylinder", "Flagstone", (0.0, -0.1, 0.0), (13.0, 0.2, 9.0))
        # The rim: a ring of low kerb stones around the oval, each turned along it.
        for i in range(RIM_STONES):
            a = 2.0 * math.pi * i / RIM_STONES
            x, z = 6.5 * math.cos(a), 4.5 * math.sin(a)
            tangent = math.degrees(math.atan2(-6.5 * math.sin(a), 4.5 * math.cos(a)))
            self.mesh("Kerb%d" % (i + 1), "Cube", "RimStone", (x, 0.08, z), (0.18, 0.2, 1.25),
                      yaw(tangent))
        self.mesh("Midline", "Cube", "RimStone", (0.0, 0.004, 0.0), (0.12, 0.01, 7.6))

        # Pillars along the back, a banner on each of the middle two.
        for i, (x, z) in enumerate([(-6.2, -3.2), (-2.4, -4.9), (2.4, -4.9), (6.2, -3.2)]):
            self.mesh("Pillar%d" % (i + 1), "Cylinder", "Flagstone", (x, 1.6, z), (0.6, 3.2, 0.6))
            self.mesh("PillarBase%d" % (i + 1), "Cube", "RimStone", (x, 0.12, z), (0.85, 0.24, 0.85))
            self.mesh("PillarCap%d" % (i + 1), "Cube", "RimStone", (x, 3.26, z), (0.85, 0.2, 0.85))
        for x, colour in ((-2.4, "RoyalBlue"), (2.4, "Crimson")):
            self.mesh("Banner" + colour, "Cube", colour, (x, 2.1, -4.55), (0.9, 1.7, 0.04))
            self.mesh("BannerTrim" + colour, "Cube", "Gold", (x, 2.98, -4.55), (1.0, 0.08, 0.06))

        # Two braziers, lit.
        for i, x in enumerate((-4.6, 4.6)):
            self.mesh("Brazier%d" % (i + 1), "Cylinder", "DarkSteel", (x, 0.45, -4.3), (0.16, 0.9, 0.16))
            self.mesh("BrazierBowl%d" % (i + 1), "Cone", "DarkSteel", (x, 0.98, -4.3), (0.6, 0.3, 0.6),
                      (1.0, 0.0, 0.0, 0.0))
            self.mesh("BrazierFire%d" % (i + 1), "Sphere", "Flame", (x, 1.12, -4.3), (0.38, 0.28, 0.38))
            fire = d.entity("BrazierLight%d" % (i + 1), (x, 1.5, -4.3))
            d.add(fire, "light", type=POINT, color={"r": 1.0, "g": 0.6, "b": 0.25, "a": 1.0},
                  intensity=6.0, range=6.0)

        # Rocks and trees beyond the rim.
        for i, (x, z, s) in enumerate([(-8.5, -1.0, 0.9), (8.8, 0.8, 1.1), (-7.6, 4.6, 0.7),
                                       (9.4, -4.4, 1.3), (-9.6, -5.2, 1.2), (7.4, 5.4, 0.6)]):
            self.mesh("Rock%d" % (i + 1), "Sphere", "RimStone", (x, 0.2 * s, z), (1.4 * s, 0.8 * s, 1.1 * s),
                      yaw(i * 47.0))
        for i, (x, z, s) in enumerate([(-11.0, -8.0, 1.2), (-6.5, -9.5, 1.0), (0.5, -11.0, 1.3),
                                       (7.0, -9.0, 1.1), (12.0, -6.5, 1.25), (-14.0, -2.0, 1.0),
                                       (14.0, 1.5, 0.9)]):
            self.mesh("Trunk%d" % (i + 1), "Cylinder", "Bark", (x, 0.9 * s, z), (0.35 * s, 1.8 * s, 0.35 * s))
            self.mesh("Crown%d" % (i + 1), "Cone", "Foliage", (x, 2.9 * s, z), (2.0 * s, 3.0 * s, 2.0 * s))
            self.mesh("CrownTop%d" % (i + 1), "Cone", "Foliage", (x, 4.1 * s, z), (1.4 * s, 2.0 * s, 1.4 * s))


def animated_models():
    """The imported animated models: name -> (prefab guid, its root's id in the prefab)."""
    out = {}
    for a in assets():
        if a["type"].endswith("PrefabDocument") and a["name"] == "Prefab":
            group = a.get("group", "")
            for name in ANIMATED:
                if group == "Models/%s/%s" % (name, name):
                    xml = mcp("prefab_read", {"guid": a["guid"]})["xml"]
                    root = re.search(r'<string name="id">([^<]+)</string>\s*<string name="name">[^<]*</string>\s*'
                                     r'<u8 name="active">\d</u8>\s*<string name="parent">%s</string>' % NIL, xml)
                    out[name] = (a["guid"], root.group(1))
    return out


def arena_assets():
    """The imported arenas: name -> its prefab (arenas.py's), in ARENA_LIGHTS' order."""
    found = {}
    for a in assets():
        group = a.get("group", "")
        if a["type"].endswith("PrefabDocument") and group.startswith("Models/Arenas/"):
            found[group.split("/")[2]] = a["guid"]
    return {name: found[name] for name in ARENA_LIGHTS if name in found}


def effect_assets():
    return {a["name"]: a["guid"] for a in assets() if a["type"].endswith("ParticleEffectAsset")}


def model(d, body, prefabs, animated, effects, team, name, variant):
    """The fighter's model under `body`: the animated one with its relay and sockets, or the
    placeholder."""
    if name not in animated:
        d.instance(prefabs[ANIMATED[name]["placeholder"][variant] if name in ANIMATED else name],
                   rot=yaw(FACING[team]), parent=body)
        return
    spec = ANIMATED[name]
    prefab, root = animated[name]
    s = spec["scale"]
    live = d.instance(prefab, rot=yaw(FACING[team]), scale=(s, s, s), parent=body, root=root,
                      ops=[add_op(root, "behavior", behaviors=behaviors_value(
                          ("ClipRelay", {}), ("ModelVariant", {"variant": variant})))])
    if spec["socket"] == "beam":
        sock = d.entity("BeamSocket", parent=live)
        d.add(sock, "bone_attachment", bone="beam")
        charge = d.entity("BeamCharge", (0.0, 0.09, 0.0), parent=sock)
        d.add(charge, "particle_effect", effect=effects["BeamCharge"], autoPlay=False)
        fire = d.entity("BeamFire", (0.0, 0.03, 0.0), parent=sock)
        d.add(fire, "particle_effect", effect=effects["BeamFire"], autoPlay=False)
    elif spec["socket"] == "cast":
        sock = d.entity("CastSocket", parent=live)
        d.add(sock, "bone_attachment", bone="fx_cast")


def fighter(d, stage, prefabs, animated, effects, plate, team, entry, battle, name=None):
    card, name_of_model, slot, pos, size, ring, variant = entry
    name = name or ("Ally" if team == 0 else "Enemy") + str(slot + 1)
    root = d.entity(name, pos)
    body = d.entity("Model", (0.0, 0.0, 0.0), parent=root)
    model(d, body, prefabs, animated, effects, team, name_of_model, variant)
    if not battle:
        return
    d.script(root, ("Fighter", {"card": card, "team": team, "slot": slot, "size": size,
                                     "variant": variant}))
    p = d.entity("Plate", (0.0, 0.0, 0.0), parent=root)
    # The plate: a compact bar the same size at any distance, hung by its foot just over the head.
    d.add(p, "gui.Billboard", document=plate, offset={"x": 0.0, "y": PLATE_HEIGHT.get(name_of_model, 1.8), "z": 0.0},
          orientation=1, scaleMode=0, scalerMode=1, referenceResolution={"x": 1280.0, "y": 720.0})
    # The ground markers: decals pressed onto the arena under the fighter. Ring and Marker stand
    # upright at its feet (the Fighter shows, pulses, spins and colours them); the Decal under each
    # is pitched to project +Z down, its box shallow enough to leave the bodies above unmarked.
    mark(d, root, "Ring", effects["TargetMark"], ring * 2.3, TARGET_RED)
    mark(d, root, "Marker", effects["TurnMark"], ring * 2.5, TURN_GOLD)


def mark(d, parent, name, texture, across, color):
    holder = d.entity(name, (0.0, 0.0, 0.0), parent=parent)
    decal = d.entity("Decal", (0.0, 0.0, 0.0), pitch(90), parent=holder)
    r, g, b, a = color
    d.add(decal, "decal", texture=texture, size={"x": across, "y": across, "z": 0.3},
          color={"r": r, "g": g, "b": b, "a": a})


def main():
    meshes, mats = art.build()
    prefabs = models.build(meshes, mats)
    environment = look.profile()
    listed = assets()
    by = {}
    for a in listed:
        by.setdefault(a["type"], {})[a["name"]] = a["guid"]
    plate = by["GuiDocumentAsset"]["FighterPlate"]
    animated = animated_models()
    effects = effect_assets()
    arenas = arena_assets()
    print("arenas:", ", ".join(arenas) or "none yet (the primitive stage)")
    for a in listed:
        if a["type"].endswith("TextureAsset") and a["group"] == "Markers":
            effects[a["name"]] = a["guid"]  # markers.py's decal textures
    print("animated:", ", ".join(sorted(animated)) or "none yet")

    for name, battle in (("Title", False), ("Battle", True), ("Test", True), ("Online", True)):
        guid = by.get("SceneDocument", {}).get(name)
        if guid is None:
            guid = mcp("asset_create", {"creator": "Scene", "name": name, "group": "Scenes"})["guid"]
        d = Doc(name)
        look.look(d, environment)
        stage = Stage(d, meshes, mats)
        stage.build(arenas if battle else {k: v for k, v in arenas.items() if k == TITLE_ARENA}, TITLE_ARENA)
        if name == "Test":
            for team in (0, 1):
                for card, mdl, size, ring, variants in TEST_UNITS:
                    entry = (card, mdl, 0, TEST_AT[team], size, ring, variants[team])
                    fighter(d, stage, prefabs, animated, effects, plate, team, entry, battle,
                            name=("Ally" if team == 0 else "Enemy") + card.replace(" ", ""))
        elif name == "Online":
            # Every card of the roster at each of the three places a side, all off until the
            # server's start says which six fight (BattleManager's online mode).
            for team, row in ((0, PLAYER), (1, ENEMY)):
                for _, _, slot, pos, _, _, _ in row:
                    for card, mdl, size, ring, variants in TEST_UNITS:
                        entry = (card, mdl, slot, pos, size, ring, variants[team])
                        fighter(d, stage, prefabs, animated, effects, plate, team, entry, battle,
                                name=("Ally" if team == 0 else "Enemy") + str(slot + 1) + card.replace(" ", ""))
        else:
            for team, row in ((0, PLAYER), (1, ENEMY)):
                for entry in row:
                    fighter(d, stage, prefabs, animated, effects, plate, team, entry, battle)
        if name == "Test":
            # Playtest settings, from the environment: BATTLESIM_TEST_UNIT and BATTLESIM_TEST_TARGET
            # (the first picks, by card name), BATTLESIM_AI_SKILL (the skill your unit uses on
            # Auto) and BATTLESIM_TEST_AUTO (Auto from the start).
            playtest = {}
            if os.environ.get("BATTLESIM_TEST_UNIT"):
                playtest["mine"] = os.environ["BATTLESIM_TEST_UNIT"]
            if os.environ.get("BATTLESIM_TEST_TARGET"):
                playtest["target"] = os.environ["BATTLESIM_TEST_TARGET"]
            if os.environ.get("BATTLESIM_AI_SKILL"):
                playtest["aiSkill"] = int(os.environ["BATTLESIM_AI_SKILL"])
            if os.environ.get("BATTLESIM_TEST_AUTO"):
                playtest["autoStart"] = True
            d.level_script("BattleManager", test=True, **playtest)
        elif battle:
            # Playtest settings, from the environment: BATTLESIM_AI_SKILL (the skill every enemy
            # uses), BATTLESIM_ARENA (the arena, by name) and BATTLESIM_TURN_SECONDS (the player's
            # time to choose; 0 is none). Unset, the battle picks.
            playtest = {}
            if os.environ.get("BATTLESIM_TURN_SECONDS"):
                playtest["turnSeconds"] = float(os.environ["BATTLESIM_TURN_SECONDS"])
            if os.environ.get("BATTLESIM_AI_SKILL"):
                playtest["aiSkill"] = int(os.environ["BATTLESIM_AI_SKILL"])
            if os.environ.get("BATTLESIM_ARENA"):
                playtest["arena"] = os.environ["BATTLESIM_ARENA"]
            if name == "Online":
                # The server and the AI-or-a-player choice are the game's at run time
                # (BATTLESIM_SERVER, BATTLESIM_ONLINE_AI): the scene only says it is online.
                playtest["online"] = True
                if os.environ.get("BATTLESIM_ONLINE_AI"):
                    playtest["vsAi"] = True  # a playtest's: against the server's AI
            d.level_script("BattleManager", **playtest)
        else:
            bat = d.entity("Bat", (0.0, 1.0, -1.4))
            d.instance(prefabs["Bat"], rot=yaw(0.0), parent=bat)
        d.write(guid)
        print("Scenes/%-8s %s" % (name, guid))
    print(mcp("asset_cook", {}))


if __name__ == "__main__":
    main()
