# BattleSim's authoring tools

BattleSim is built through the engine editor's MCP tools (open the project with
`Diligent.Tools.Editor <this project> --mcp`, which listens on 7405). These scripts drive them;
none of this is game content. To build the project again, in this order:

1. Build the code (Project > Build and Reload Code, or `code_reload`), then `behaviors.py`: a
   behaviour class asset per class the game's code registers (Fighter, BattleManager,
   BattleSimGame, ClipRelay, FxLifetime, ModelVariant).
2a. `markers.py`: the ground markers' textures (Markers: TurnMark, TargetMark), drawn into
   `marker_textures/`; the scenes press them onto the arena as decals.
2b. `effects.py`: the attack effects (Effects): the particle effects (BeamCharge, BeamFire,
   BeamImpact, ClawSlash, BiteSnap, GooBlob and GooSplat in blue and green) and the prefabs a move spawns
   (FxBeamImpact, FxClaw, FxBite, FxGooBlobBlue/Green, FxGooSplatBlue/Green, each with FxLifetime), their
   textures drawn into `fx_textures/`. Needs the Particles plugin (enabled in the project).
2c. `units.py import`: the animated fighters' models, made in Blender (Pip, Slime; the glTF from
   `C:/DEV/Blender/<Name>/<Name>.glb`, or `BATTLESIM_ART`), imported into Models/<Name>; then
   their materials put on the Toon shader (`Sources/Shaders/Toon.hlsl`) and their clips' events
   and loop flags written, which an import does not bring and resets. Run it (without `import`
   to skip the import) after every import. A model not imported yet is fought as its placeholder.
2f. The Golem: `blender/golem/golem_model.py` then `golem_anim.py` (run in a background Blender:
   `blender -b -P golem_model.py`, then `blender -b Golem.blend -P golem_anim.py`) build it, its
   clips and Rock Throw's flying fist (GolemFist.glb); `units.py import Golem GolemFist` imports
   them, and effects.py makes FxSlam, FxRockHit and FxGolemFist from them.
2e. `arenas.py`: the arenas (RuneRuins, StumpGlade, SkyIsland), modelled in Blender
   (`Tools/blender`: `rune_ruins.py`, `stump_glade.py` and `sky_island.py`, run as
   `blender -b -P <script>`, build each in a background Blender, its parts joined by material, and export the glTF), imported into
   Models/Arenas/<Name> (from BATTLESIM_ARENA_ART, by default C:/DEV/Blender/Arena). Without them the scenes fall back to the primitive stage.
   For a playtest, scenes.py reads BATTLESIM_AI_SKILL (the skill every enemy uses) and
   BATTLESIM_ARENA (the arena) from the environment.
2d. `controls.py`: the input map (Controls, made the project's default): Pick, a left click or a
   touch, which the battle reads with the pointer to pick a target by the ray under it.
2. `importui.py`: the screens (`ui/Title.xml`, `Hud.xml`, `Win.xml`, `Lose.xml`), the fighters'
   plate (`ui/FighterPlate.xml`, a billboard's document) and their sheet
   (`ui/BattleSimSheet.css`), each checked with `gui_validate`; the sheet made the project's.
3. `scenes.py`: everything 3D, in one go, from the running editor's `component_schema`
   (`bsgen.py`):
   - `art.py`: the primitive meshes (Meshes) and the material palette (Materials);
   - `models.py`: the placeholder models, a prefab each (Models: Julius, Thor, SlimeBlue,
     SlimeGreen, Golem, Bat), built from the primitives; an animated model replaces its
     placeholder in the scenes once `units.py` has imported it (Pip for Julius, the Slime for
     both slimes, the enemy's in its green variant), with ClipRelay and ModelVariant on its root and its sockets;
   - `look.py`: the environment profile (Profiles/BattleSim Environment) and the post settings;
   - the two scenes, Title and Battle (Scenes), the stage and the six fighters: the Battle scene
     holds every arena under Arenas (BattleManager turns one on per battle), the Title Rune Ruins.
   Each of the first three also runs alone.
4. `fonts.py`: the UI font (Roboto, from the engine's fonts), then `settings.py`: the start
   scene, the run behaviour, the UI font and the render size.
5. `codeids.py`: the asset ids the C# names (the screens, the Battle scene, the animated models'
   clips and the effect prefabs), written into
   `Code/BattleSim/BattleSim.Engine/*.cs`; then `code_reload` again.

Every script is safe to run again: it writes over what it made, keeping the ids.

`mcp.py` is the MCP client the others use (`python3 mcp.py http <tool> '<json args>'`).

A playtest drives the Battle scene's tunables through `pie_run` probes: the BattleManager scene
behaviour's `phaseNumber` (0 starting, 1 the player choosing, 2 the AI waiting, 3 a skill playing,
4 over), `actorName`, `turns`, `playerHp` and `enemyHp`, and the run behaviour's `phaseNumber`
(0 title, 1 battle, 2 result), `result`, `wins` and `losses`. At 1280x720 the title's Fight! is
at (506, 413), a result screen's Play again at (506, 449), the skill buttons at y 672 (x 318, 533,
746, 961) and the enemies' bodies at (818, 291), (1033, 400) and (906, 492).
