#!/usr/bin/env python3
"""codeids.py [project]: writes the asset ids the game's code names into
<project>/Code/BattleSim/BattleSim.Engine/*.cs (the project this folder sits in by default).

A project built again from nothing mints new ids for every asset, so the ids the game's code names
are written from what the project now holds. Each constant below names its asset the way an author
does, by type and name; nothing here is a guid. (HeroWars' codeids.py, with BattleSim's table.)

Run it last, after the screens are imported and the scenes and prefabs exist, then code_reload. It
is safe to run again: it only replaces the value inside each constant it knows, and it says so when
a constant or an asset is missing rather than writing a nil.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mcp import call

# <file>: {<constant>: (<asset type>, <asset name>)}. The screens are string constants
# ("{guid}"); the rest are `new Guid("...")`. Both are rewritten in place.
IDS = {
    "BattleSimGame.cs": {
        "TitleDoc": ("GuiDocumentAsset", "Title"),
        "WinDoc": ("GuiDocumentAsset", "Win"),
        "LoseDoc": ("GuiDocumentAsset", "Lose"),
        "ProfilesDoc": ("GuiDocumentAsset", "Profiles"),
        "BattleScene": ("SceneDocument", "Battle"),
        "TitleScene": ("SceneDocument", "Title"),
        "TestScene": ("SceneDocument", "Test"),
        "OnlineScene": ("SceneDocument", "Online"),
    },
    "BattleManager.cs": {
        "HudDoc": ("GuiDocumentAsset", "Hud"),
    },
    # The battle camera's shots (shots.py).
    "BattleCamera.cs": {
        "ShotImpact": ("SequenceAsset", "ShotImpact"),
        "ShotKnockout": ("SequenceAsset", "ShotKnockout"),
        "ShotSweep": ("SequenceAsset", "ShotSweep"),
    },
    # The animated fighters' clips (units.py imports them, one group per model) and the attack
    # effects' prefabs (effects.py).
    # The skill and status icons (icons.py), as the GUI's Image and Button take a texture: "{id}".
    "Icons.cs": {"Icon" + n: ("TextureAsset", "Icon" + n) for n in (
        "Slash", "Bite", "DragonBeam", "Bounce", "GooSpit", "GroundSlam", "RockThrow",
        "Harden", "Swoop", "Screech", "Drain", "ShellBash", "Guard", "SpinAttack", "LeafSwipe", "Heal", "PollenPuff", "Splash", "Soak", "TidalWave", "Flick", "FireSpit", "Flare", "StatusBurn", "StatusSpeedDown", "StatusDefenseDown", "RoleDamage", "RoleTank", "RoleHealer", "RoleSupport", "Auto", "Back", "FlameBolt", "Scorch", "Inferno", "WaterBolt", "Drench", "Torrent", "StoneBolt", "Crush", "Quake", "Gust", "Squall", "Cyclone", "StarKick", "Blessing", "Starfall", "StatusAttackUp", "Spook", "Mend", "Purify", "StatusRegen", "Roll", "CurlUp", "QuillBurst", "StatusTaunt", "Bonk", "SnoozeSpores", "SporeCloud", "StatusSleep", "StatusDefenseUp", "StatusAttackDown")},
    "Moves.cs": dict(
        [("Pip" + const, ("AnimationClipAsset", clip, "Models/Pip/Pip")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Slash", "Slash"), ("Bite", "Bite"), ("DragonBeam", "DragonBeam"))]
        + [("Slime" + const, ("AnimationClipAsset", clip, "Models/Slime/Slime")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Bounce", "Bounce"), ("GooSpit", "GooSpit"))]
        + [("Golem" + const, ("AnimationClipAsset", clip, "Models/Golem/Golem")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("GroundSlam", "GroundSlam"), ("RockThrow", "RockThrow"), ("Harden", "Harden"))]
        + [("Bat" + const, ("AnimationClipAsset", clip, "Models/Bat/Bat")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Swoop", "Swoop"), ("Screech", "Screech"), ("Drain", "Drain"))]
        + [("Bramble" + const, ("AnimationClipAsset", clip, "Models/Bramble/Bramble")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("ShellBash", "ShellBash"), ("Guard", "Guard"), ("SpinAttack", "SpinAttack"))]
        + [("Fennel" + const, ("AnimationClipAsset", clip, "Models/Fennel/Fennel")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("LeafSwipe", "LeafSwipe"), ("Heal", "Heal"), ("PollenPuff", "PollenPuff"))]
        + [("Ripple" + const, ("AnimationClipAsset", clip, "Models/Ripple/Ripple")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Splash", "Splash"), ("Soak", "Soak"), ("TidalWave", "TidalWave"))]
        + [("Ember" + const, ("AnimationClipAsset", clip, "Models/Ember/Ember")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Flick", "Flick"), ("FireSpit", "FireSpit"), ("Flare", "Flare"))]
        + [("Puffcap" + const, ("AnimationClipAsset", clip, "Models/Puffcap/Puffcap")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Bonk", "Bonk"), ("SnoozeSpores", "SnoozeSpores"), ("SporeCloud", "SporeCloud"))]
        + [("Salamite" + const, ("AnimationClipAsset", clip, "Models/Salamite/Salamite")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Nip", "Nip"), ("FlameSpit", "FlameSpit"), ("TailFlare", "TailFlare"))]
        + [("Axolittle" + const, ("AnimationClipAsset", clip, "Models/Axolittle/Axolittle")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("TailSlap", "TailSlap"), ("BubbleShot", "BubbleShot"), ("HealingMist", "HealingMist"))]
        + [("Serpibloom" + const, ("AnimationClipAsset", clip, "Models/Serpibloom/Serpibloom")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("VineSnap", "VineSnap"), ("Entangle", "Entangle"), ("PollenBurst", "PollenBurst"))]
        + [("Thistle" + const, ("AnimationClipAsset", clip, "Models/Thistle/Thistle")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Roll", "Roll"), ("CurlUp", "CurlUp"), ("QuillBurst", "QuillBurst"))]
        + [("Wisp" + const, ("AnimationClipAsset", clip, "Models/Wisp/Wisp")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Spook", "Spook"), ("Mend", "Mend"), ("Purify", "Purify"))]
        + [("Glimmer" + const, ("AnimationClipAsset", clip, "Models/Glimmer/Glimmer")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("StarKick", "StarKick"), ("Blessing", "Blessing"), ("Starfall", "Starfall"))]
        + [("Elemental" + const, ("AnimationClipAsset", clip, "Models/Elemental/Elemental")) for const, clip in (
            ("Idle", "Idle"), ("TakeHit", "TakeHit"), ("Die", "Die"), ("Celebrate", "Celebrate"), ("Arrive", "Arrive"),
            ("Walk", "MoveForward"), ("Bolt", "Bolt"), ("Imbue", "Imbue"), ("Surge", "Surge"))]
        + [(fx, ("PrefabDocument", fx, "Effects")) for fx in (
            "FxBonkHit", "FxSnoozeSpores", "FxSporeCloud", "FxAsleep", "FxSnooze", "FxRollHit", "FxCurl", "FxQuillBurst", "FxSpookHit", "FxMend", "FxPurify", "FxMendingTick", "FxStarHit", "FxBlessing", "FxStarfall", "FxHaste", "FxEmberSpark", "FxSparkHit", "FxBigFireball", "FxFireBurst", "FxStoneBolt", "FxRockfall", "FxWindBolt", "FxWindHit", "FxSquall", "FxCyclone",
            "FxEmberBolt", "FxFireball", "FxFireHit", "FxFlare", "FxBurnTick", "FxWaterBall", "FxWaterSplash", "FxSoak", "FxTidalWave", "FxHeal", "FxPollen", "FxLeafBurst", "FxScreech", "FxDrain", "FxSlam", "FxRockHit", "FxGolemFist", "FxHarden", "FxGuardAura", "FxCrumble", "FxClaw", "FxBite", "FxBeamImpact", "FxGooBlobBlue", "FxGooBlobGreen", "FxGooSplatBlue", "FxGooSplatGreen")]),
}

# The unit portraits (portraits.py), one a card: Portrait<card name without spaces>, in Icons.cs.
IDS["Icons.cs"].update({"Portrait" + n: ("TextureAsset", "Portrait" + n) for n in (
    "Pip", "Slime", "Golem", "Bat", "Bramble", "Fennel", "Ripple", "Ember", "FireElemental", "WaterElemental",
    "EarthElemental", "AirElemental", "Glimmer", "Wisp", "Thistle", "Puffcap", "Salamite", "Axolittle", "Serpibloom")})

# An entry is (type, name) where the name is the project's alone, or (type, name, group) where it
# is not. A name that matches more than one asset is NEVER guessed at: it is reported and left
# alone, because the wrong guid of the right type is the fault this script exists to prevent and
# nothing downstream would report it.
GUID_FORM = r'(%s\s*=\s*new Guid\(")[0-9a-fA-F-]+("\);)'
TEXT_FORM = r'((?:private|public) const string %s = ")\{[0-9a-fA-F-]+\}(";)'


def main():
    found = {}
    for a in call("asset_list", {})["assets"]:
        kind = a["type"].rsplit(".", 1)[-1]
        found.setdefault(kind, {}).setdefault(a["name"], []).append((a.get("group", ""), a["guid"]))

    project = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..")
    written, missing = 0, []
    for name, table in IDS.items():
        path = os.path.join(project, "Code", "BattleSim", "BattleSim.Engine", name)
        text = open(path, encoding="utf-8").read()
        for constant, entry in table.items():
            kind, asset, group = (entry + (None,))[:3]
            hits = found.get(kind, {}).get(asset, [])
            if group is not None:
                hits = [h for h in hits if h[0] == group]
            if not hits:
                missing.append("%s: no %s named %s%s"
                               % (constant, kind, asset,
                                  "" if group is None else " in " + group))
                continue
            if len(hits) > 1:
                missing.append("%s: %d assets are a %s named %s (%s): name the group"
                               % (constant, len(hits), kind, asset,
                                  ", ".join(h[0] for h in hits)))
                continue
            guid = hits[0][1]
            text, count = re.subn(GUID_FORM % re.escape(constant),
                                  r"\g<1>%s\g<2>" % guid, text)
            if count == 0:
                text, count = re.subn(TEXT_FORM % re.escape(constant),
                                      r"\g<1>{%s}\g<2>" % guid, text)
            if count == 0:
                missing.append("%s: no such constant in %s" % (constant, name))
                continue
            written += count

        open(path, "w", encoding="utf-8", newline="\n").write(text)

    print("wrote %d id(s) into Code/BattleSim/BattleSim.Engine/" % written)
    for line in missing:
        print("  left alone:", line)
    if missing:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
