#!/usr/bin/env python3
"""units.py [import] [Pip|Slime|Golem|GolemFist|Bat|Bramble|Fennel ...]: the animated fighters' models (made in Blender, exported as
glTF), imported into Models/<Name>, and what an import leaves to do:

- materials: the Toon shader (Sources/Shaders/Toon.hlsl, made here if missing) with each flat
  material's lit and shade colours, the textured skin's map, and the unlit ones (the ink outline
  shell, glints, blush, shine) as they are drawn in Blender;
- clips: their events (the Blender actions' pose markers, which the importer does not bring) and
  whether each loops (also given to the import as each clip's Loop).

A re-import keeps the clips' settings and events but puts the materials back on the importer's
default shader, so run this after every import: `units.py import Slime` imports the
Slime's glTF and sets it up; `units.py Slime` only sets it up. With no name, every model.

The glTF files are Blender's exports (C:/DEV/Blender/<Name>/<Name>.glb, Pip's Pip_v2.glb, or under BATTLESIM_ART);
the import copies one to the temp folder first, as the editor's MCP imports only from the folders it
allows. The event times are the Blender frames at 30 fps (<Name>_events.md beside each .blend).
"""
import os, re, shutil, struct, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mcp import call as mcp

ART = os.environ.get("BATTLESIM_ART", r"C:\DEV\Blender")
FPS = 30.0

# The Blender colours, linear: (lit, shade) for a flat Toon material; an unlit one's colour is as
# authored (sRGB, which a Color property reads).
MODELS = {
    "Pip": {
        "file": "Pip_v2.glb",
        "toon": {
            "Pip2_Green_glTF": ((0.159, 0.651, 0.352), (0.05, 0.386, 0.195)),
            "Pip2_DarkGreen_glTF": ((0.05, 0.386, 0.195), (0.027, 0.254, 0.122)),
            "Pip2_Horn_glTF": ((0.922, 0.791, 0.578), (0.694, 0.552, 0.332)),
            "Pip2_Wing_glTF": ((1.0, 0.347, 0.156), (0.815, 0.175, 0.068)),
            "Pip2_Eye_glTF": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
        },
        "textured": ["Pip2_SkinTex_glTF"],
        "unlit": {"Pip2_Outline_glTF": (0.11, 0.09, 0.13, 1.0), "Pip2_Glint_glTF": (1.0, 1.0, 1.0, 1.0)},
        # clip: (loops, [(event, frame)])
        "clips": {
            "Idle": (True, [("blink", 28)]),
            "Arrive": (False, [("land", 22), ("arrived", 39)]),
            "TakeHit": (False, [("recovered", 14)]),
            "Slash": (False, [("windup", 6), ("hit", 10), ("recovered", 20)]),
            "Bite": (False, [("lunge", 6), ("hit", 12), ("recovered", 20)]),
            "DragonBeam": (False, [("charge_start", 1), ("fire_start", 18), ("fire_stop", 46), ("recovered", 56)]),
            "Die": (False, [("hit_ground", 24), ("settled", 32)]),
            "Celebrate": (True, [("jump", 6), ("land", 24)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Slime": {
        "toon": {
            "Slime_Body": ((0.209, 0.578, 1.0), (0.072, 0.314, 0.745)),
            "Slime_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
            "Slime_Mouth": ((0.195, 0.027, 0.044), (0.112, 0.014, 0.03)),
        },
        "textured": [],
        "unlit": {"Slime_Blush": (1.0, 0.608, 0.69, 1.0), "Slime_Glint": (1.0, 1.0, 1.0, 1.0),
                  "Slime_Shine": (0.918, 0.969, 1.0, 1.0), "Slime_Outline": (0.11, 0.09, 0.13, 1.0)},
        "clips": {
            "Idle": (True, [("blink", 28)]),
            "Arrive": (False, [("land", 20), ("arrived", 41)]),
            "TakeHit": (False, [("recovered", 18)]),
            "Bounce": (False, [("windup", 6), ("hit", 10), ("recovered", 20)]),
            "GooSpit": (False, [("windup", 6), ("projectile", 14), ("recovered", 24)]),
            "Die": (False, [("hit_ground", 24), ("settled", 32)]),
            "Celebrate": (True, [("jump", 6), ("land", 24)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Golem": {
        "toon": {
            "Golem_Stone": ((0.509, 0.468, 0.604), (0.262, 0.235, 0.381)),
            "Golem_Dark": ((0.156, 0.138, 0.246), (0.084, 0.072, 0.144)),
            "Golem_Moss": ((0.238, 0.552, 0.147), (0.112, 0.323, 0.068)),
            "Golem_Crystal": ((0.342, 0.831, 1.0), (0.093, 0.485, 0.768)),
            "Golem_Petal": ((1.0, 1.0, 1.0), (0.716, 0.672, 0.791)),
            "Golem_FlowerMid": ((1.0, 0.658, 0.107), (0.745, 0.352, 0.03)),
        },
        "textured": [],
        "unlit": {"Golem_Glow": (0.486, 0.969, 0.894, 1.0), "Golem_Glint": (1.0, 1.0, 1.0, 1.0), "Golem_Ink": (0.11, 0.09, 0.13, 1.0), "Golem_Outline": (0.11, 0.09, 0.13, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 32), ("arrived", 45)]),
            "TakeHit": (False, [("recovered", 16)]),
            "GroundSlam": (False, [("windup", 8), ("hit", 20), ("recovered", 32)]),
            "RockThrow": (False, [("windup", 8), ("projectile", 14), ("catch", 30), ("recovered", 34)]),
            "Harden": (False, [("windup", 4), ("shell", 14), ("recovered", 30)]),
            "Die": (False, [("hit_ground", 22), ("settled", 42)]),
            "Celebrate": (True, [("jump", 6), ("land", 14)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Bat": {
        "toon": {
            "Bat_Fur": ((0.323, 0.238, 0.672), (0.156, 0.105, 0.434)),
            "Bat_FurDark": ((0.156, 0.105, 0.434), (0.076, 0.048, 0.27)),
            "Bat_Wing": ((0.565, 0.468, 0.871), (0.332, 0.246, 0.687)),
            "Bat_Belly": ((0.807, 0.73, 1.0), (0.584, 0.497, 0.871)),
            "Bat_EarIn": ((1.0, 0.451, 0.533), (0.807, 0.25, 0.332)),
            "Bat_Fang": ((1.0, 1.0, 1.0), (0.716, 0.672, 0.791)),
            "Bat_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
        },
        "textured": [],
        "unlit": {"Bat_Glint": (1.0, 1.0, 1.0, 1.0), "Bat_Blush": (1.0, 0.328, 0.434, 1.0), "Bat_Ink": (0.014, 0.01, 0.018, 1.0), "Bat_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 26), ("arrived", 41)]),
            "TakeHit": (False, [("recovered", 16)]),
            "Swoop": (False, [("windup", 6), ("hit", 12), ("recovered", 24)]),
            "Screech": (False, [("windup", 8), ("hit", 14), ("recovered", 30)]),
            "Drain": (False, [("windup", 6), ("hit", 12), ("recovered", 32)]),
            "Die": (False, [("hit_ground", 16), ("settled", 34)]),
            "Celebrate": (True, [("jump", 10), ("land", 28)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Bramble": {
        "toon": {
            "Bramble_Shell": ((0.275, 0.521, 0.144), (0.112, 0.296, 0.061)),
            "Bramble_Moss": ((0.078, 0.342, 0.042), (0.033, 0.156, 0.019)),
            "Bramble_Skin": ((0.905, 0.68, 0.323), (0.694, 0.423, 0.133)),
            "Bramble_Rim": ((0.761, 0.539, 0.212), (0.479, 0.287, 0.078)),
            "Bramble_Cap": ((0.807, 0.12, 0.076), (0.479, 0.051, 0.028)),
            "Bramble_Spot": ((1.0, 0.88, 0.672), (0.823, 0.694, 0.479)),
            "Bramble_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
        },
        "textured": [],
        "unlit": {"Bramble_Glint": (1.0, 1.0, 1.0, 1.0), "Bramble_Blush": (1.0, 0.328, 0.434, 1.0), "Bramble_Ink": (0.014, 0.01, 0.018, 1.0), "Bramble_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 24), ("arrived", 43)]),
            "TakeHit": (False, [("recovered", 18)]),
            "ShellBash": (False, [("windup", 7), ("hit", 13), ("recovered", 26)]),
            "Guard": (False, [("windup", 6), ("shell", 14), ("recovered", 30)]),
            "SpinAttack": (False, [("windup", 8), ("hit", 18), ("recovered", 36)]),
            "Die": (False, [("hit_ground", 18), ("settled", 40)]),
            "Celebrate": (True, [("jump", 4), ("land", 14)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Fennel": {
        "toon": {
            "Fennel_Fur": ((1.0, 0.361, 0.107), (0.745, 0.195, 0.042)),
            "Fennel_Cream": ((1.0, 0.88, 0.716), (0.871, 0.624, 0.371)),
            "Fennel_Leaf": ((0.202, 0.597, 0.147), (0.078, 0.342, 0.063)),
            "Fennel_Vein": ((0.048, 0.212, 0.04), (0.027, 0.122, 0.022)),
            "Fennel_EarIn": ((1.0, 0.451, 0.533), (0.807, 0.25, 0.332)),
            "Fennel_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
        },
        "textured": [],
        "unlit": {"Fennel_Glint": (1.0, 1.0, 1.0, 1.0), "Fennel_Blush": (1.0, 0.328, 0.434, 1.0), "Fennel_Ink": (0.014, 0.01, 0.018, 1.0), "Fennel_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 22), ("arrived", 39)]),
            "TakeHit": (False, [("recovered", 18)]),
            "LeafSwipe": (False, [("windup", 7), ("hit", 12), ("recovered", 22)]),
            "Heal": (False, [("windup", 8), ("shell", 16), ("recovered", 32)]),
            "PollenPuff": (False, [("windup", 8), ("hit", 14), ("recovered", 28)]),
            "Die": (False, [("hit_ground", 20), ("settled", 36)]),
            "Celebrate": (True, [("jump", 4), ("land", 16)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Ripple": {
        "toon": {
            "Ripple_Skin": ((1.0, 0.451, 0.638), (0.807, 0.227, 0.423)),
            "Ripple_Belly": ((1.0, 0.768, 0.855), (0.913, 0.539, 0.672)),
            "Ripple_Gill": ((1.0, 0.212, 0.434), (0.745, 0.091, 0.266)),
            "Ripple_Water": ((0.212, 0.687, 1.0), (0.06, 0.423, 0.745)),
            "Ripple_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
            "Ripple_Bead": ((1.0, 0.922, 0.745), (0.807, 0.644, 0.392)),
        },
        "textured": [],
        "unlit": {"Ripple_Glint": (1.0, 1.0, 1.0, 1.0), "Ripple_Blush": (1.0, 0.275, 0.434, 1.0), "Ripple_Ink": (0.014, 0.01, 0.018, 1.0), "Ripple_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 24), ("arrived", 41)]),
            "TakeHit": (False, [("recovered", 18)]),
            "Splash": (False, [("windup", 8), ("projectile", 12), ("recovered", 24)]),
            "Soak": (False, [("windup", 8), ("hit", 16), ("recovered", 26)]),
            "TidalWave": (False, [("windup", 8), ("hit", 18), ("recovered", 30)]),
            "Die": (False, [("hit_ground", 20), ("settled", 36)]),
            "Celebrate": (True, [("jump", 4), ("land", 16)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Ember": {
        "toon": {
            "Ember_Skin": ((0.07, 0.05, 0.084), (0.034, 0.023, 0.042)),
            "Ember_Belly": ((1.0, 0.347, 0.102), (0.745, 0.195, 0.042)),
            "Ember_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
        },
        "textured": [],
        "unlit": {"Ember_Spot": (1.0, 0.254, 0.023, 1.0), "Ember_SpotHi": (1.0, 0.651, 0.156, 1.0), "Ember_Glint": (1.0, 1.0, 1.0, 1.0), "Ember_Blush": (1.0, 0.195, 0.06, 1.0), "Ember_Mouth": (1.0, 0.651, 0.156, 1.0), "Ember_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 22), ("arrived", 39)]),
            "TakeHit": (False, [("recovered", 18)]),
            "Flick": (False, [("windup", 7), ("projectile", 12), ("recovered", 22)]),
            "FireSpit": (False, [("windup", 10), ("projectile", 14), ("recovered", 26)]),
            "Flare": (False, [("windup", 10), ("hit", 18), ("recovered", 30)]),
            "Die": (False, [("hit_ground", 20), ("settled", 36)]),
            "Celebrate": (True, [("jump", 4), ("land", 16)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    # Salamite (blender/salamite/salamite.py): one skinned mesh, its fins and flame unlit.
    "Salamite": {
        "toon": {
            "Salamite_Skin": ((0.07, 0.061, 0.159), (0.036, 0.03, 0.084)),
            "Salamite_Belly": ((0.88, 0.738, 0.521), (0.61, 0.468, 0.279)),
            "Salamite_Eye": ((0.009, 0.007, 0.023), (0.009, 0.007, 0.023)),
            "Salamite_Iris": ((0.15, 0.114, 0.423), (0.082, 0.061, 0.254)),
        },
        "textured": [],
        "unlit": {"Salamite_Ink": (0.165, 0.145, 0.259, 1.0), "Salamite_Fin": (0.961, 0.537, 0.227, 1.0), "Salamite_FinHi": (0.984, 0.694, 0.267, 1.0), "Salamite_Glint": (1.0, 1.0, 1.0, 1.0), "Salamite_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 14), ("arrived", 24)]),
            "TakeHit": (False, [("recovered", 15)]),
            "Nip": (False, [("windup", 6), ("hit", 11), ("recovered", 22)]),
            "FlameSpit": (False, [("windup", 8), ("projectile", 13), ("recovered", 24)]),
            "TailFlare": (False, [("windup", 10), ("hit", 18), ("recovered", 34)]),
            "Die": (False, [("hit_ground", 19), ("settled", 28)]),
            "Celebrate": (True, [("jump", 1), ("land", 20)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 10)]),
        },
    },
    # Axolittle (blender/axolittle/axolittle.py): one skinned mesh, its skin, gills and fins flat toon colours.
    "Axolittle": {
        "toon": {
            "Axolittle_Skin": ((0.896, 0.738, 0.807), (0.672, 0.503, 0.672)),
            "Axolittle_Belly": ((0.982, 0.905, 0.913), (0.776, 0.631, 0.716)),
            "Axolittle_Gill": ((0.791, 0.188, 0.456), (0.539, 0.08, 0.347)),
            "Axolittle_GillTip": ((0.539, 0.08, 0.347), (0.332, 0.045, 0.231)),
            "Axolittle_Fin": ((0.407, 0.216, 0.716), (0.231, 0.117, 0.527)),
            "Axolittle_FinTip": ((0.195, 0.107, 0.578), (0.107, 0.058, 0.371)),
            "Axolittle_Eye": ((0.018, 0.01, 0.04), (0.018, 0.01, 0.04)),
        },
        "textured": [],
        "unlit": {"Axolittle_Glint": (1.0, 1.0, 1.0, 1.0), "Axolittle_Ink": (0.604, 0.408, 0.565, 1.0), "Axolittle_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 14), ("arrived", 24)]),
            "TakeHit": (False, [("recovered", 15)]),
            "TailSlap": (False, [("windup", 6), ("hit", 11), ("recovered", 22)]),
            "BubbleShot": (False, [("windup", 8), ("projectile", 13), ("recovered", 24)]),
            "HealingMist": (False, [("windup", 10), ("shell", 18), ("recovered", 34)]),
            "Die": (False, [("hit_ground", 19), ("settled", 28)]),
            "Celebrate": (True, [("jump", 1), ("land", 20)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 10)]),
        },
    },
    # Serpibloom (blender/serpibloom/serpibloom.py): one skinned mesh, a serpent, no legs.
    "Serpibloom": {
        "toon": {
            "Serpibloom_Skin": ((0.292, 0.597, 0.138), (0.122, 0.366, 0.084)),
            "Serpibloom_Belly": ((0.896, 0.807, 0.578), (0.624, 0.527, 0.323)),
            "Serpibloom_Leaf": ((0.078, 0.323, 0.072), (0.041, 0.195, 0.045)),
            "Serpibloom_LeafHi": ((0.644, 0.761, 0.262), (0.397, 0.527, 0.144)),
            "Serpibloom_Petal": ((0.913, 0.279, 0.445), (0.687, 0.144, 0.296)),
            "Serpibloom_PetalDeep": ((0.745, 0.098, 0.262), (0.479, 0.058, 0.175)),
            "Serpibloom_Eye": ((0.009, 0.019, 0.01), (0.009, 0.019, 0.01)),
        },
        "textured": [],
        "unlit": {"Serpibloom_Glint": (1.0, 1.0, 1.0, 1.0), "Serpibloom_Ink": (0.184, 0.353, 0.204, 1.0), "Serpibloom_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 14), ("arrived", 24)]),
            "TakeHit": (False, [("recovered", 15)]),
            "VineSnap": (False, [("windup", 6), ("hit", 11), ("recovered", 22)]),
            "Entangle": (False, [("windup", 8), ("hit", 13), ("recovered", 24)]),
            "PollenBurst": (False, [("windup", 10), ("hit", 18), ("recovered", 34)]),
            "Die": (False, [("hit_ground", 19), ("settled", 28)]),
            "Celebrate": (True, [("jump", 1), ("land", 20)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 10)]),
        },
    },
    # The Elemental: one model in four elements (ModelVariant shows the variant's parts).
    "Elemental": {
        "toon": {
            "Elemental_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
            "Elemental_FireCore": ((1.0, 0.144, 0.042), (0.584, 0.051, 0.023)),
            "Elemental_WaterCore": ((0.112, 0.578, 0.888), (0.042, 0.275, 0.631)),
            "Elemental_WaterFoam": ((0.521, 0.88, 1.0), (0.212, 0.624, 0.871)),
            "Elemental_WaterDrop": ((0.212, 0.672, 1.0), (0.068, 0.381, 0.745)),
            "Elemental_EarthCore": ((0.434, 0.227, 0.091), (0.209, 0.102, 0.042)),
            "Elemental_EarthMoss": ((0.198, 0.521, 0.068), (0.076, 0.254, 0.027)),
            "Elemental_EarthCrystal": ((0.212, 0.768, 0.552), (0.058, 0.392, 0.262)),
            "Elemental_EarthRock": ((0.323, 0.254, 0.195), (0.15, 0.112, 0.084)),
            "Elemental_AirCore": ((0.791, 0.905, 1.0), (0.397, 0.571, 0.807)),
            "Elemental_AirPuff": ((1.0, 1.0, 1.0), (0.624, 0.768, 0.913)),
            "Elemental_AirWisp": ((0.672, 0.855, 1.0), (0.342, 0.546, 0.791)),
        },
        "textured": [],
        "unlit": {"Elemental_Glint": (1.0, 1.0, 1.0, 1.0), "Elemental_Blush": (1.0, 0.254, 0.254, 1.0), "Elemental_Mouth": (0.014, 0.01, 0.018, 1.0), "Elemental_FireFlame": (1.0, 0.352, 0.032, 1.0), "Elemental_FireGlow": (1.0, 0.871, 0.254, 1.0), "Elemental_FireChunk": (1.0, 0.434, 0.051, 1.0), "Elemental_WaterGlow": (0.791, 0.965, 1.0, 1.0), "Elemental_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 26), ("arrived", 43)]),
            "TakeHit": (False, [("recovered", 18)]),
            "Bolt": (False, [("windup", 7), ("projectile", 12), ("recovered", 22)]),
            "Imbue": (False, [("windup", 10), ("projectile", 14), ("hit", 14), ("recovered", 26)]),
            "Surge": (False, [("windup", 10), ("hit", 18), ("recovered", 30)]),
            "Die": (False, [("hit_ground", 20), ("settled", 36)]),
            "Celebrate": (True, [("jump", 4), ("land", 16)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Glimmer": {
        "toon": {
            "Glimmer_Coat": ((0.047, 0.056, 0.262), (0.022, 0.026, 0.133)),
            "Glimmer_Pale": ((0.61, 0.651, 1.0), (0.342, 0.381, 0.807)),
            "Glimmer_Gold": ((1.0, 0.658, 0.102), (0.745, 0.352, 0.03)),
            "Glimmer_Scarf": ((0.823, 0.117, 0.065), (0.479, 0.045, 0.025)),
            "Glimmer_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
            "Glimmer_Nose": ((0.019, 0.021, 0.078), (0.012, 0.012, 0.045)),
        },
        "textured": [],
        "unlit": {"Glimmer_Glint": (1.0, 1.0, 1.0, 1.0), "Glimmer_Blush": (0.913, 0.323, 0.434, 1.0), "Glimmer_Mouth": (0.014, 0.01, 0.018, 1.0), "Glimmer_Speck": (0.888, 0.905, 1.0, 1.0), "Glimmer_Star": (1.0, 0.791, 0.254, 1.0), "Glimmer_Moon": (1.0, 0.815, 0.392, 1.0), "Glimmer_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 24), ("arrived", 41)]),
            "TakeHit": (False, [("recovered", 18)]),
            "StarKick": (False, [("windup", 7), ("hit", 12), ("recovered", 22)]),
            "Blessing": (False, [("windup", 8), ("shell", 16), ("recovered", 30)]),
            "Starfall": (False, [("windup", 12), ("hit", 18), ("recovered", 30)]),
            "Die": (False, [("hit_ground", 20), ("settled", 36)]),
            "Celebrate": (True, [("jump", 4), ("land", 16)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Wisp": {
        "toon": {
            "Wisp_Ghost": ((0.738, 0.93, 0.888), (0.392, 0.745, 0.672)),
            "Wisp_Gold": ((0.807, 0.479, 0.068), (0.479, 0.238, 0.023)),
            "Wisp_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
        },
        "textured": [],
        "unlit": {"Wisp_Glint": (1.0, 1.0, 1.0, 1.0), "Wisp_Blush": (0.93, 0.381, 0.479, 1.0), "Wisp_Mouth": (0.014, 0.01, 0.018, 1.0), "Wisp_Glow": (1.0, 0.88, 0.552, 1.0), "Wisp_Flame": (1.0, 0.791, 0.352, 1.0), "Wisp_Core": (1.0, 0.571, 0.102, 1.0), "Wisp_Glass": (1.0, 0.905, 0.578, 1.0), "Wisp_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 34), ("arrived", 45)]),
            "TakeHit": (False, [("recovered", 18)]),
            "Spook": (False, [("windup", 7), ("hit", 12), ("recovered", 20)]),
            "Mend": (False, [("windup", 10), ("shell", 16), ("recovered", 30)]),
            "Purify": (False, [("windup", 10), ("shell", 18), ("recovered", 30)]),
            "Die": (False, [("hit_ground", 22), ("settled", 36)]),
            "Celebrate": (True, [("jump", 2), ("land", 16)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Thistle": {
        "toon": {
            "Thistle_Quill": ((0.254, 0.144, 0.084), (0.147, 0.078, 0.044)),
            "Thistle_Tip": ((0.694, 0.546, 0.376), (0.479, 0.342, 0.209)),
            "Thistle_Face": ((0.922, 0.723, 0.479), (0.768, 0.521, 0.27)),
            "Thistle_Flower": ((0.479, 0.254, 0.745), (0.27, 0.122, 0.521)),
            "Thistle_Leaf": ((0.202, 0.597, 0.147), (0.078, 0.342, 0.063)),
            "Thistle_Eye": ((0.014, 0.01, 0.018), (0.014, 0.01, 0.018)),
            "Thistle_Nose": ((0.023, 0.014, 0.021), (0.014, 0.01, 0.018)),
        },
        "textured": [],
        "unlit": {"Thistle_Glint": (1.0, 1.0, 1.0, 1.0), "Thistle_Blush": (0.913, 0.323, 0.392, 1.0), "Thistle_Mouth": (0.014, 0.01, 0.018, 1.0), "Thistle_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 26), ("arrived", 43)]),
            "TakeHit": (False, [("recovered", 18)]),
            "Roll": (False, [("windup", 6), ("hit", 14), ("recovered", 22)]),
            "CurlUp": (False, [("windup", 8), ("shell", 16), ("recovered", 30)]),
            "QuillBurst": (False, [("windup", 12), ("hit", 18), ("recovered", 30)]),
            "Die": (False, [("hit_ground", 20), ("settled", 36)]),
            "Celebrate": (True, [("jump", 4), ("land", 16)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    "Puffcap": {
        "toon": {
            "Puffcap_Cap": ((0.159, 0.392, 0.716), (0.068, 0.212, 0.479)),
            "Puffcap_Spot": ((0.905, 0.939, 1.0), (0.658, 0.73, 0.855)),
            "Puffcap_Body": ((1.0, 0.88, 0.716), (0.831, 0.624, 0.392)),
            "Puffcap_Gill": ((0.831, 0.624, 0.392), (0.584, 0.381, 0.195)),
            "Puffcap_Puff": ((0.799, 0.871, 1.0), (0.521, 0.631, 0.823)),
        },
        "textured": [],
        "unlit": {"Puffcap_Ink": (0.014, 0.01, 0.018, 1.0), "Puffcap_Blush": (0.913, 0.323, 0.434, 1.0), "Puffcap_Outline": (0.014, 0.01, 0.018, 1.0)},
        "clips": {
            "Idle": (True, []),
            "Arrive": (False, [("land", 14), ("arrived", 37)]),
            "TakeHit": (False, [("recovered", 18)]),
            "Bonk": (False, [("windup", 4), ("hit", 12), ("recovered", 20)]),
            "SnoozeSpores": (False, [("windup", 8), ("hit", 16), ("recovered", 30)]),
            "SporeCloud": (False, [("windup", 10), ("hit", 18), ("recovered", 30)]),
            "Die": (False, [("hit_ground", 20), ("settled", 36)]),
            "Celebrate": (True, [("jump", 4), ("land", 16)]),
            "MoveForward": (True, [("foot_left", 0), ("foot_right", 12)]),
            "MoveForwardRoot": (True, [("foot_left", 0), ("foot_right", 12)]),
        },
    },
    # Rock Throw's projectile: the Golem's right fist on its own (exported beside the Golem).
    "GolemFist": {
        "dir": "Golem",
        "toon": {k: v for k, v in [
            ("Golem_Stone", ((0.509, 0.468, 0.604), (0.262, 0.235, 0.381))),
            ("Golem_Dark", ((0.156, 0.138, 0.246), (0.084, 0.072, 0.144))),
            ("Golem_Moss", ((0.238, 0.552, 0.147), (0.112, 0.323, 0.068))),
            ("Golem_Crystal", ((0.342, 0.831, 1.0), (0.093, 0.485, 0.768))),
            ("Golem_Petal", ((1.0, 1.0, 1.0), (0.716, 0.672, 0.791))),
            ("Golem_FlowerMid", ((1.0, 0.658, 0.107), (0.745, 0.352, 0.03))),
        ] if k in ("Golem_Stone", "Golem_Dark")},
        "textured": [],
        "unlit": {"Golem_Outline": (0.11, 0.09, 0.13, 1.0)},
        "clips": {},
    },
}


def assets():
    return mcp("asset_list", {})["assets"]


def group_of(name):
    return "Models/%s/%s" % (name, name)


def toon_shader():
    for a in assets():
        if a["name"] == "Toon" and a["type"].endswith("ShaderAsset"):
            return a["guid"]
    guid = mcp("asset_create", {"creator": "Low-Level Shader", "name": "Toon", "group": "Shaders"})["guid"]
    print("made Shaders/Toon: put the Toon source in Sources/Shaders/Toon.hlsl")
    return guid


def import_model(name):
    src = os.path.join(ART, MODELS[name].get("dir", name), MODELS[name].get("file", name + ".glb"))
    tmp = os.path.join(tempfile.gettempdir(), "battlesim-units", name + ".glb")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    shutil.copyfile(src, tmp)
    # Each clip's Loop as the import takes it; a re-import keeps clip settings and events, but
    # not the materials' shaders and values (materials() puts those back).
    parts = {clip: {"Loop": loops} for clip, (loops, _) in MODELS[name]["clips"].items()}
    r = mcp("asset_import", {"source": tmp, "group": "Models/" + name, "parts": parts})
    print("imported %s: %s" % (name, r.get("guid")))


# ---- materials ----

def layout(x):
    names = re.findall(r"<string>([^<]+)</string>",
                       re.search(r'<array name="propertyNames".*?</array>', x, re.S).group(0))
    offs = [int(v) for v in re.findall(r"<u32>(\d+)</u32>",
                                       re.search(r'<array name="propertyOffsets".*?</array>', x, re.S).group(0))]
    return dict(zip(names, offs))


def set_uniforms(guid, values):
    """Writes property values into the material's uniform defaults (its block, as bytes)."""
    x = mcp("asset_data_read", {"guid": guid})["xml"]
    m = re.search(r'(<array name="uniformDefaults" count="(\d+)">)(.*?)(</array>)', x, re.S)
    data = bytearray(int(b) for b in re.findall(r"<u8>(\d+)</u8>", m.group(3)))
    off = layout(x)
    for k, v in values.items():
        v = v if isinstance(v, (list, tuple)) else [v]
        struct.pack_into("<%df" % len(v), data, off[k], *[float(f) for f in v])
    body = "".join("\n\t\t\t\t\t<u8>%d</u8>" % b for b in data) + "\n\t\t\t\t"
    mcp("asset_data_write", {"guid": guid, "xml": x[:m.start(3)] + body + x[m.end(3):]})


def materials(name, spec, shader):
    mats = {a["name"]: a["guid"] for a in assets()
            if a["type"].endswith("MaterialAsset") and a.get("group") == group_of(name)}
    for n, (lit, shade) in spec["toon"].items():
        mcp("material_set_shader", {"material": mats[n], "shader": shader})
        set_uniforms(mats[n], {"BaseColor": (1, 1, 1, 1), "LitColor": lit, "ShadeColor": shade, "UseTexture": 0.0})
    for n in spec["textured"]:
        mcp("material_set_shader", {"material": mats[n], "shader": shader})
        set_uniforms(mats[n], {"BaseColor": (1, 1, 1, 1), "UseTexture": 1.0})
    for n, colour in spec["unlit"].items():
        mcp("material_set_shader", {"material": mats[n], "shader": "unlit"})
        set_uniforms(mats[n], {"BaseColor": colour})
    print("%s: %d materials" % (name, len(spec["toon"]) + len(spec["textured"]) + len(spec["unlit"])))


# ---- clips ----

def array(field, kind, values):
    if not values:
        return '<array name="%s" count="0"/>' % field
    ind = "\n\t\t\t\t"
    body = "".join(ind + "\t<%s>%s</%s>" % (kind, v, kind) for v in values)
    return '<array name="%s" count="%d">%s%s</array>' % (field, len(values), body, ind)


def clips(name, spec):
    have = {a["name"]: a["guid"] for a in assets()
            if a["type"].endswith("AnimationClipAsset") and a.get("group") == group_of(name)}
    for clip, (loops, events) in spec["clips"].items():
        guid = have.get(clip)
        if guid is None:
            print("  %s has no clip %s" % (name, clip))
            continue
        x = mcp("asset_data_read", {"guid": guid})["xml"]
        x = re.sub(r'<bool name="isLooping">\w+</bool>', '<bool name="isLooping">%s</bool>' % str(loops).lower(), x, count=1)
        for field, kind, values in (("eventTime", "f32", ["%.5f" % (f / FPS) for _, f in events]),
                                    ("eventName", "string", [n for n, _ in events])):
            x, n = re.subn(r'<array name="%s"[^>]*?(/>|>.*?</array>)' % field,
                           lambda _: array(field, kind, values), x, count=1, flags=re.S)
            if n != 1:
                raise SystemExit("%s/%s: no %s array" % (name, clip, field))
        mcp("asset_data_write", {"guid": guid, "xml": x})
    print("%s: %d clips" % (name, len(spec["clips"])))


def main(argv):
    do_import = bool(argv) and argv[0] == "import"
    names = [a for a in argv if a != "import"] or list(MODELS)
    shader = toon_shader()
    for name in names:
        if do_import:
            import_model(name)
        materials(name, MODELS[name], shader)
        clips(name, MODELS[name])
    print(mcp("asset_cook", {}))


if __name__ == "__main__":
    main(sys.argv[1:])
