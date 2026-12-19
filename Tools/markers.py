#!/usr/bin/env python3
"""markers.py: the battle's ground markers, decals projected onto the arena under the fighters
(group Markers), drawn here into marker_textures/ and imported. White, so a decal's colour tints
them; scenes.py places them and the Fighter colours, pulses and spins them.

- TurnMark: a broad soft ring with a faint glow inside it, under the fighter whose turn it is
  (gold).
- TargetMark: a thinner ring with four chevrons pointing in, under each fighter that can be
  targeted: the enemies on the player's turn (red, brighter and bigger under the pointer), and on
  the enemy's turn the player's fighter it is about to hit.

Generated, no third-party content. Run before scenes.py; a re-run re-imports over the same assets.
"""
import math, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp import call as mcp

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "marker_textures")
N = 256


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def band(r, inner, outer, soft):
    """1 inside [inner, outer] of the radius, soft edges."""
    return smooth(inner - soft, inner, r) * (1.0 - smooth(outer, outer + soft, r))


def turn_mark(r, a):
    ring = band(r, 0.72, 0.9, 0.03)
    glow = 0.22 * smooth(0.2, 0.72, r) * (1.0 - smooth(0.9, 0.98, r))
    return max(ring, glow)


def chevron(r, a, centre):
    """A chevron pointing in toward the middle, at angle `centre`: a V across the radius."""
    d = math.atan2(math.sin(a - centre), math.cos(a - centre))   # angle off its axis
    across = abs(d) * r                                          # distance off the axis
    tip = 0.5 + 0.9 * across                                     # the V opens outward
    if across > 0.13:
        return 0.0
    return band(r, tip, tip + 0.07, 0.02) * (1.0 - smooth(0.11, 0.13, across))


def target_mark(r, a):
    ring = band(r, 0.82, 0.92, 0.025)
    arrows = max(chevron(r, a, k * math.pi / 2) for k in range(4))
    return max(ring, arrows)


def draw(name, fn):
    img = Image.new("RGBA", (N, N))
    px = img.load()
    for y in range(N):
        for x in range(N):
            u, v = (x + 0.5) / N * 2 - 1, (y + 0.5) / N * 2 - 1
            alpha = fn(math.hypot(u, v), math.atan2(v, u))
            px[x, y] = (255, 255, 255, int(max(0.0, min(1.0, alpha)) * 255))
    path = os.path.join(OUT, name + ".png")
    img.save(path)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("TurnMark", turn_mark), ("TargetMark", target_mark)):
        path = draw(name, fn)
        guid = mcp("asset_import", {"source": path, "group": "Markers", "importer": "Texture",
                                     "onConflict": "replace"})["guid"]
        print(name, guid)
    print(mcp("asset_cook", {}))

main()
