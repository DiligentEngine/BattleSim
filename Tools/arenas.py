#!/usr/bin/env python3
"""arenas.py: BattleSim's arenas, modelled in Blender (C:/DEV/Blender/Arena: rune_ruins.py,
stump_glade.py, sky_island.py build them in a background Blender and export the glTF), imported
into Models/Arenas/<Name>, each a prefab the Battle scene instances (scenes.py).

- RuneRuins: an old ring of flagstones among broken, mossy pillars, a rune circle at its heart.
- StumpGlade: the top of a giant tree stump in a forest glade.
- SkyIsland: a floating island over the clouds, a stone ring set in its grass.

Each keeps the fight's floor: an oval of 13 by 9 m, its top at y = 0, the scenery behind and to
the sides. Usage: python arenas.py [Name ...] (all three by default). The glTF comes from
C:/DEV/Blender/Arena/<Name>/<Name>.glb, or BATTLESIM_ARENA_ART's <Name>/<Name>.glb.
"""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp import call as mcp

ART = os.environ.get("BATTLESIM_ARENA_ART", "C:/DEV/Blender/Arena")
ARENAS = ["RuneRuins", "StumpGlade", "SkyIsland"]


def import_arena(name):
    src = os.path.join(ART, name, name + ".glb")
    tmp = os.path.join(tempfile.gettempdir(), "battlesim-arenas", name + ".glb")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    shutil.copyfile(src, tmp)
    r = mcp("asset_import", {"source": tmp, "group": "Models/Arenas/" + name})
    print("imported %s: %s" % (name, r.get("guid")))


def main():
    names = sys.argv[1:] or ARENAS
    for name in names:
        import_arena(name)
    print(mcp("asset_cook", {}))


if __name__ == "__main__":
    main()
