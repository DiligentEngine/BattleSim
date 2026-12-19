#!/usr/bin/env python3
"""shots.py: the battle camera's shots, as sequence assets (group Shots) the BattleCamera plays.

Each shot has two parts the game fills when it plays: Shot, the CameraShot entity under the
CameraRig (at rest it is the identity, so its keys are offsets: a position moves the camera with it,
a rotation's y swings it round the middle of the arena), and Lens, the Camera (its field of view,
keyed from the scene's FOV and back). The game slides the rig toward the moment's target as the
shot plays and plays it with the finish "restore", so everything goes back where it was.

  ShotImpact     a critical hit: a quick push in and a lens punch, then ease back
  ShotKnockout   a fighter going down: a slower push, lower and swung round, held
  ShotSweep      a move that hits a whole team: a pull back and up to take it in

A re-run rebuilds each one in place (same asset, same id). Run codeids.py after the first run.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mcp import call

FOV = math.radians(46.0)  # scenes.py's FOV: the Lens keys start and end on it

# name: (seconds, {channel: [(time, value)]}). Position in metres along the rig (z toward the
# camera, so negative pushes in), Rotation's swing about y in degrees, the lens's fov in radians.
SHOTS = {
    "ShotImpact": (1.1, {
        ("Shot", "Position", "z"): [(0.0, 0.0), (0.12, -1.6), (0.6, -1.8), (1.1, 0.0)],
        ("Shot", "Rotation", "y"): [(0.0, 0.0), (0.12, 4.0), (0.6, 4.5), (1.1, 0.0)],
        ("Lens", "FovYRadians", "value"): [(0.0, FOV), (0.12, FOV * 0.84), (0.6, FOV * 0.82), (1.1, FOV)],
    }),
    "ShotKnockout": (1.7, {
        ("Shot", "Position", "z"): [(0.0, 0.0), (0.35, -2.4), (1.1, -2.7), (1.7, 0.0)],
        ("Shot", "Position", "y"): [(0.0, 0.0), (0.35, -0.6), (1.1, -0.7), (1.7, 0.0)],
        ("Shot", "Rotation", "y"): [(0.0, 0.0), (0.35, -8.0), (1.1, -10.0), (1.7, 0.0)],
        ("Lens", "FovYRadians", "value"): [(0.0, FOV), (0.35, FOV * 0.78), (1.1, FOV * 0.76), (1.7, FOV)],
    }),
    "ShotSweep": (1.3, {
        ("Shot", "Position", "z"): [(0.0, 0.0), (0.2, 1.2), (0.8, 1.3), (1.3, 0.0)],
        ("Shot", "Position", "y"): [(0.0, 0.0), (0.2, 0.8), (0.8, 0.9), (1.3, 0.0)],
        ("Lens", "FovYRadians", "value"): [(0.0, FOV), (0.2, FOV * 1.1), (0.8, FOV * 1.1), (1.3, FOV)],
    }),
}
# The fields as the game finds them (their C# names: the sequencer matches them exactly).
TARGETS = {"Position": ("Transform", None), "Rotation": ("Transform", None), "FovYRadians": ("CameraComponent", "Float")}


def asset(name):
    for a in call("asset_list", {}).get("assets", []):
        if a.get("name") == name and a.get("type", "").endswith("SequenceAsset"):
            return a["guid"]
    return call("asset_create", {"creator": "Sequence", "name": name, "group": "Shots"})["guid"]


for name, (seconds, keys) in SHOTS.items():
    guid = asset(name)
    old = call("sequence_read", {"guid": guid})
    edits = [{"op": "remove_track", "track": t["index"]} for t in sorted(old["tracks"], key=lambda t: -t["index"])]
    edits += [{"op": "remove_part", "name": p} for p in old["parts"]]
    edits += [{"op": "add_part", "name": "Shot"}, {"op": "add_part", "name": "Lens"}, {"op": "length", "seconds": seconds}]
    tracks = {}
    for (part, prop, _channel) in keys:
        if (part, prop) not in tracks:
            target, kind = TARGETS[prop]
            add = {"op": "add_track", "kind": "Property", "part": part, "target": target, "property": prop}
            if kind:
                add["valueKind"] = kind
            tracks[(part, prop)] = len(tracks)
            edits.append(add)
    for (part, prop, channel), points in keys.items():
        for t, v in points:
            if prop == "Rotation":
                # One quaternion channel: the swing about y, in degrees here, as [x, y, z, w].
                h = math.radians(v) / 2.0
                edits.append({"op": "key", "track": tracks[(part, prop)], "channel": "rotation", "time": t,
                              "value": [0.0, math.sin(h), 0.0, math.cos(h)]})
                continue
            edits.append({"op": "key", "track": tracks[(part, prop)], "channel": channel, "time": t, "value": v,
                          "interpolation": "Cubic", "tangent": "Flat"})
    r = call("sequence_edit", {"guid": guid, "edits": edits})
    print("Shots/%s %s %.2fs, %d tracks" % (name, guid, r["length"], len(r["tracks"])))
print(call("asset_cook", {}))
