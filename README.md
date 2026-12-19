# BattleSim

A remake of TurnBasedBattleSim, a turn-based battle demo first made in 2020 with the Stride
(Xenko) engine ([jayrulez/TurnBasedBattleSim](https://github.com/jayrulez/TurnBasedBattleSim)),
in 3D rather than with the original's 2D sprite cards, its art placeholders generated from the
engine's primitives. It was built through the engine editor's MCP tools as the other samples are.
Its gameplay is two behaviour classes and a run behaviour, C# in `Code/BattleSim/BattleSim.Engine/`.

## The game

A title screen over the arena (Fight! or Quit), then the battle: the player's team (Pip, Fennel
and Bramble) on the left of an arena faces the enemy's (the Golem, the Bat and a Slime) on the right.
The cards began as the original's (Thor, its fifth, is dropped) and are balanced with the simulator.

The roster is being rebuilt on animated models made in Blender, one at a time: Pip, a little
dragon, takes Julius's place (his numbers; Slash, Bite and Dragon Beam), and the Slime (Bounce and
Goo Spit, the enemy's green) its own. A fighter with an animated model walks up to strike in melee,
fires its beam from where it stands or spits a blob that arcs over, plays its hit, death and
celebration clips, and its effects come from its clips' events (Moves.cs, FighterClips.cs); the
others keep their placeholders and the original's lunge.

- The arena: one of three, picked at random as each battle starts (BattleManager's `arena` names
  one instead): Rune Ruins, a ring of flagstones among broken, mossy pillars with a rune circle at
  its heart; Stump Glade, the top of a giant tree stump in a forest glade; Sky Island, a floating
  island over the clouds. Modelled in Blender (Tools/arenas.py).
- Turns: at each turn's end every living fighter's turn bar grows by twice its speed, and the one
  with the fullest bar acts, its bar then back to nought (on a tie, the player's team first).
- The player's fighter: a gold mark on the ground under it and its plate lit; its four skills
  along the foot of the screen, the first chosen (as the original chose it), the chosen one's
  description above them; the living enemies are marked in red. Click a skill to choose it, then
  click (or touch) an enemy's body: the enemy under the pointer has its mark grow and brighten and
  its plate lit.
- The enemy's: after a second it uses a random one of its skills on a random living fighter of
  the player's, which is marked in red while it thinks.
- A hit: the attacker lunges at its target and back; at the far end each target flashes red and
  shakes, its damage rises over it and its hit point bar runs down. The damage is the attacker's
  attack times the skill's modifier, less the target's defense, kept within 5 and 200.
- A fighter at no hit points sinks and fades away.
- One team all down: Victory! or Defeat, with Play again (a new battle) and Quit.

Each fighter's plate (a GUI billboard over it) shows its name, its hit points (bar and number) and
its turn bar (its share of the fullest bar, as the original showed it). A click picks a fighter by
the ray under the pointer (the engine's ScenePicking): what is drawn there, its model's meshes.

The numbers are the original's (Cards/*.cs): Julius 150 hp, 50 attack, 50 defense, 50 speed, four
Crush (x2), now Pip's with Slash (x2), Bite (x2.2) and Dragon Beam (x3); Thor 140/55/55/55, Ragnarok (x3, all enemies) and three Crush; Slime 100/35/35/35,
Lick (x1.5) and three Crush, now Bounce (x1.5) and Goo Spit (x2); Golem 120/45/50/25, Rock edge (x1.3) and three Crush. The Bat
(100/40/25/40, Bite x1.1) is a card the original had but never fielded; it is in the code and its
model flies over the title, but it does not fight. With these numbers the player's team is much the
stronger (Ragnarok alone fells both slimes), as it was in the original once its skills count.

## Building

The game builds against a checkout of the [Diligent engine](https://github.com/DiligentEngine/DiligentEngine)'s
source. Inside one (as `Data/SampleProjects/BattleSim`) it finds it by itself; anywhere else, name it:

```
set DiligentRoot=C:\path\to\DiligentEngine
dotnet build BattleSim.slnx -c Release
```

or `-p:DiligentRoot=...` on the command line. Open the project in the engine's editor
(`Diligent.Tools.Editor <this folder>`) to play it, and run the battle server with
`dotnet run --project Code/BattleSim/BattleSim.Server -c Release`.

## Licence

BattleSim is free software under the GNU General Public License, version 3 (`LICENSE`); the
fonts keep their own licences (`CREDITS.md`, `Licenses/`).

## Bugs of the original, fixed

- `BattleCard.GetBaseStat` returned the attack for the defense, so a fighter defended with its
  attack. Here the defense is the card's defense.
- A skill's modifier and target were ignored: every skill dealt the bare attack to the one target
  clicked. Here a skill deals the attack times its modifier (rounded), and Thor's Ragnarok
  (AllEnemies) hits every living enemy.
- The AI's wait compared `GameTime.Total.Seconds`, the seconds part of the run's clock, which wraps
  every minute (the wait was clamped to 59 and could stall at the turn of a minute). Here it sums
  the scene's elapsed time.

## Other changes from the original

- 3D: the fighters are toon-shaded animated models made in Blender (Pip, the Slime, the Rune Golem,
  the Bat, Bramble, Fennel; Tools/blender), standing in two facing rows of three on an
  arena; the original's fourth stand point on each side, always empty, is left out.
- The original drew the player's slime and the enemy's from different frames; here the player's
  is blue and the enemy's green.
- The skill buttons show the skills' names (the original showed an icon from its skill sheet; the
  icon ids are kept in the code).
- A title screen, and a Victory or Defeat screen with Play again and Quit (the original's battle
  just stopped). A hit point number on each plate, a damage number, and the lunge, flash, shake and
  death fade are new; so are the ground marks (decals) and the lit plate that mark the target and
  the actor, and marking the enemy's target before it strikes.
- An all-enemies skill can be used by clicking any living enemy.

## Project layout

- `Project.xml`: the start scene (Title), the run behaviour (BattleSimGame), the GUI sheet and font,
  and the render target (1280x720, letterboxed).
- `Code/BattleSim/`: the game's plugin package.
  - `BattleSim.Core/`: the battle's rules with no engine in them: cards, skills as lists of
    actions, status effects, `Battle` (turns, commands checked and applied, events out), its seeded
    generator (`BattleRng`) and the AI (`BattleAi`). From a seed and its commands a battle replays
    exactly. A server (a plain console project) or tests reference this alone.
  - `BattleSim.Core.Tests/`: its tests (xunit v3, no engine): turns, commands, damage, effects,
    skill actions, the generator, the AI, and 500 whole battles replayed from their seeds. Run
    `dotnet test` there. One battle's outcome is pinned: a change to the rules, cards or generator
    moves it, and the test is updated on purpose.
  - `BattleSim.Engine/`: the Engine part, which references the core and shows it: the behaviours
    (`Fighter`, `BattleManager` and its turn controllers, `BattleSimGame`), moves, clips and icons.
- `Sources/`, `Content/`: the imported sources and the asset envelopes: the primitive meshes, the
  materials, the models (prefabs), the environment profile, the two scenes, the screens.
- `Tools/`: the authoring scripts (see `Tools/README.md`).
- `export_presets.xml`: the Windows Desktop export.

- `CREDITS.md` and `Licenses/`: the UI font, Roboto (Apache 2.0).

All the art is generated by the scripts in `Tools/`; nothing comes from the original project.
