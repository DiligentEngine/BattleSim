using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Diligent.Behavior;
using Diligent.Core;
using Diligent.Engine.Behavior;
using Diligent.Engine.GUI;
using Diligent.Engine.Input;
using Diligent.Engine.Render;
using Diligent.GUI;
using Diligent.Scenes;
using Action = System.Action;
using Random = System.Random;

/// BattleManager: the battle scene's behaviour (its Level), the original's BattleManager, its
/// player and AI controllers and its BattleScript, over the scene's six Fighters. The rules are
/// BattleSim.Core's Battle: this asks it for each turn, hands it each turn's command, and plays
/// the events it returns on the Fighters (the attack's move, then the hits where it lands).
///
/// - Turns: at every turn's end each living fighter's turn bar grows by twice its speed, and the
///   fighter with the fullest bar acts (on a tie, the player's team first, then by row), its bar
///   back to nought when its turn ends.
/// - The player's fighter: the marker over it, its four skills on the HUD (the first chosen, as
///   the original chose it), the living enemies ringed; a click on a skill chooses it, a click (or
///   a touch) on a ringed enemy uses it: the ray under the pointer (ScenePicking) meets the
///   enemy's model or ring, and the enemy under it has its plate lit. A skill for all enemies
///   rings them all and hits them all.
/// - The enemy's: after a second (of scene time) a random one of its skills on a random living
///   fighter of the player's, chosen as its turn starts and marked while it waits.
/// - Who decides a turn is its side's controller (the original's BattleCardController): the
///   player's (the HUD and the pointer) or the AI's. Auto on the HUD gives the player's side the
///   AI's too; the speed button plays the battle at 1x, 2x or 3x (the scene's time scale). Both
///   are kept from one battle to the next.
/// - A hit deals the attacker's attack times the skill's modifier, less the target's defense,
///   within BattleGlobals' least and most; the attacker lunges and the hit lands at the far end.
/// - A team all dead ends the battle: "BattleOver" (1 won, 0 lost) once the last death has
///   played, which the run (BattleSimGame) answers with its result screen.
///
/// It pushes the HUD (Hud) as the battle starts and fills it, and turns on the battle's arena (one
/// of those under the scene's Arenas: the one `arena` names, or a random one).
public sealed partial class BattleManager : SceneBehavior
{
    /// UI/Hud: the turn line, the hint, and the skill buttons.
    private const string HudDoc = "{d443bfbd-b42f-4ccd-bc17-bc9aebb46cf9}";

    /// The AI's pause before it acts (the original's WaitTime).
    [BehaviorProperty]
    private float m_aiWait = 1.0f;

    /// The pause before the first turn, and after the last death before the result.
    [BehaviorProperty]
    private float m_intro = 1.0f;

    /// What a fighter's plate does while it walks out to strike and back: 0 stays over its spot,
    /// 1 hides, 2 follows it.
    [BehaviorProperty]
    private int m_plateAway = 1;

    /// How long the entrances take (the longest Arrive clip, 1.53 s, and a breath after).
    private const float ArriveTime = 1.9f;

    /// How long the player has to choose, in real seconds, before the AI plays the turn for them
    /// (Battle.TurnSeconds unless a playtest sets it; 0 is no limit). The Test scene has none.
    [BehaviorProperty]
    private float m_turnSeconds = Battle.TurnSeconds;

    /// The countdown shows in the turn line for the turn's last this many seconds.
    private const float CountdownFrom = 10.0f;

    [BehaviorProperty]
    private float m_outro = 0.8f;

    /// The phase, for a playtest to watch: 0 starting, 1 the player choosing, 2 the AI waiting,
    /// 3 a skill playing, 4 over.
    [BehaviorProperty]
    private int m_phaseNumber;

    /// Turns taken so far.
    [BehaviorProperty]
    private int m_turns;

    /// The arena to fight in, by name (an entity under the scene's Arenas: RuneRuins, StumpGlade,
    /// SkyIsland); empty for a random one each battle.
    [BehaviorProperty]
    private string m_arena = "";

    /// The skill (by index) every enemy uses on its turn, for a playtest; -1 (the default) a random one.
    [BehaviorProperty]
    private int m_aiSkill = -1;

    /// The arena this battle is fought in, for a playtest.
    [BehaviorProperty]
    private string m_arenaShown = "";

    /// Who acts now (its side, card and row place, "Ally Pip1"), for a playtest.
    [BehaviorProperty]
    private string m_actorName = "";

    /// The battle's seed (0, the default: a new one each battle), and the one it used, for a
    /// playtest to replay. With the commands, a battle's seed is the whole battle.
    [BehaviorProperty]
    private int m_seed;

    [BehaviorProperty]
    private int m_seedUsed;

    /// The hit points of the player's team and the enemy's, for a playtest.
    [BehaviorProperty]
    private int m_playerHp;

    [BehaviorProperty]
    private int m_enemyHp;

    private enum Phase
    {
        Starting,
        Choosing,
        AiWait,
        Acting,
        Over,
    }

    private const int ExpectedFighters = 6;

    // The fighters in the battle's unit order (side, then row): a fighter's index is its unit's id.
    private readonly List<Fighter> m_fighters = [];
    private readonly Random m_random = new Random();
    private Battle? m_battle;
    private BattleRng m_aiRng = new BattleRng(1);
    private Phase m_phase = Phase.Starting;
    private float m_wait;
    private Fighter? m_actor;

    // The skill tooltip: shown while a tile is pointed at, and for a while after a click or after
    // the pointer leaves (real time, whatever the battle's speed), then hidden.
    private const long TipAfterClick = 3000;
    private const long TipAfterLeave = 1200;
    private bool m_tipHovered;
    private long m_tipUntil;
    private int m_skill = -1;
    private Screen? m_hud;
    private bool m_won;

    private Fighter? m_hovered;

    // Who decides each side's turns, and the one deciding now.
    private PlayerController? m_playerControl;
    private AiController? m_aiControl;
    private ITurnController? m_control;

    // The HUD's options, kept for the run's next battles.
    /// The run's options, or this scene's own when the run is not the game's (a scene played alone).
    private GameOptions Options =>
        (FindService<Diligent.Engine.Run.ApplicationRun>()?.Behavior as BattleSimGame)?.Options ?? m_ownOptions;

    private readonly GameOptions m_ownOptions = new GameOptions();
    private const int MaxSpeed = 3;

    private RunGui? Gui => FindService<RunGui>();

    private RunInput? Input => FindService<RunInput>();

    public override void OnStop()
    {
        StopOnline();
        if (Scene is Scene stopping)
        {
            m_camera.Stop(stopping);
        }

        if ((m_hud != null) && ReferenceEquals(Gui?.Screens?.Top, m_hud))
        {
            _ = Gui?.Screens?.Pop();
        }
    }

    public override void OnUpdate(float deltaTime)
    {
        if (Scene is Scene here)
        {
            foreach (Fighter f in Fighter.In(here))
            {
                f.Camera = m_camera;
                f.PlateAway = m_plateAway; // live, to try each in the inspector
            }

            m_camera.Update(here, deltaTime);
        }

        if (!m_tipHovered && (m_tipUntil > 0) && (Environment.TickCount64 >= m_tipUntil))
        {
            ShowTip(-1);
        }

        Scene? scene = Scene;
        if (scene == null)
        {
            return;
        }

        if (m_online)
        {
            PumpLink(deltaTime);
        }

        switch (m_phase)
        {
            case Phase.Starting:
                if (m_fighters.Count == 0)
                {
                    if (m_test)
                    {
                        if (!GatherTest(scene))
                        {
                            return;
                        }
                    }
                    else if (m_online)
                    {
                        if (!StartOnline(scene))
                        {
                            return; // connecting, or waiting for an opponent (the HUD is up)
                        }
                    }
                    else
                    {
                        Gather(scene);
                        if (m_fighters.Count < ExpectedFighters)
                        {
                            m_fighters.Clear();
                            return;
                        }
                    }

                    if (!m_online)
                    {
                        StartBattle();
                    }

                    PickArena(scene);
                    if (!m_online)
                    {
                        ShowHud();
                    }

                    // The fighters make their entrances, then the first turn: the intro waits for the
                    // longest of them.
                    float entrance = 0.0f;
                    foreach (Fighter f in m_fighters)
                    {
                        if (f.Arrive())
                        {
                            entrance = ArriveTime;
                        }
                    }

                    m_wait = System.Math.Max(m_intro, entrance);
                }

                m_wait -= deltaTime;
                if (m_wait <= 0.0f)
                {
                    NextTurn();
                }

                break;

            case Phase.AiWait:
            case Phase.Choosing:
                if (m_restart)
                {
                    RestartTest(scene);
                    break;
                }

                if (m_online && PlayFromServer())
                {
                    break; // the server's move playing, or the battle gone
                }

                if (m_actor != null)
                {
                    m_control?.TurnUpdate(scene, m_actor, deltaTime);
                }

                break;

            case Phase.Acting:
                if (m_fighters.Any(f => f.Busy))
                {
                    break;
                }

                EndTurn();
                break;

            case Phase.Over:
                if (m_wait > 0.0f)
                {
                    m_wait -= deltaTime;
                    if ((m_wait <= 0.0f) && !m_fighters.Any(f => f.Busy))
                    {
                        scene.GetSystem<BehaviorSystem>()?.Emit("BattleOver",
                            BehaviorValue.FromInt(m_won ? 1 : 0));
                    }
                    else if (m_wait <= 0.0f)
                    {
                        m_wait = 0.1f; // a death still playing
                    }
                }

                break;
        }

        Tally();
    }

    // ---- turns ----

    private void Gather(Scene scene)
    {
        m_fighters.AddRange(Fighter.In(scene)
            .OrderBy(f => f.Team)
            .ThenBy(f => f.Slot));
    }

    /// The battle over the gathered fighters, seeded by `seed` or afresh.
    private void StartBattle()
    {
        int seed = (m_seed != 0) ? m_seed : (Environment.TickCount & int.MaxValue) | 1;
        m_seedUsed = seed;
        m_battle = new Battle(m_fighters.Select(f => (f.Team, f.Slot, f.Card)), (ulong)seed, practice: m_test);
        m_aiRng = new BattleRng((ulong)seed ^ 0xA1A1A1A1UL);
        for (int i = 0; i < m_fighters.Count; i++)
        {
            m_fighters[i].UnitId = i; // the battle sorts its units as m_fighters is sorted
        }
    }

    private BattleUnit UnitOf(Fighter f) => m_battle!.Unit(f.UnitId);

    /// This scene's camera: its shots and its shake.
    private readonly BattleCamera m_camera = new BattleCamera();

    /// A moment of what just landed, framed: a fighter going down, else a critical hit, else a
    /// move that struck a whole team.
    private void FrameMoment(List<BattleEvent> events)
    {
        if (Scene is not Scene scene)
        {
            return;
        }

        if (events.OfType<Died>().FirstOrDefault() is Died died)
        {
            _ = m_camera.Play(scene, BattleCamera.Shot.Knockout, scene.GetWorldPosition(m_fighters[died.Unit].Entity));
            return;
        }

        if (events.OfType<Damaged>().Where(d => d.Crit).OrderByDescending(d => d.Amount).FirstOrDefault() is Damaged crit)
        {
            _ = m_camera.Play(scene, BattleCamera.Shot.Impact, scene.GetWorldPosition(m_fighters[crit.Unit].Entity));
            return;
        }

        if ((events.OfType<SkillUsed>().FirstOrDefault() is SkillUsed used) && (used.Targets.Count >= 2)
            && events.OfType<Damaged>().Any())
        {
            Float3 middle = default;
            foreach (int id in used.Targets)
            {
                middle += scene.GetWorldPosition(m_fighters[id].Entity);
            }

            _ = m_camera.Play(scene, BattleCamera.Shot.Sweep, middle * (1.0f / used.Targets.Count));
        }
    }

    private IEnumerable<Fighter> Living(int team) =>
        m_fighters.Where(f => (f.Team == team) && !UnitOf(f).IsDead);

    private void NextTurn()
    {
        Battle battle = m_battle!;
        List<BattleEvent> begun = battle.BeginTurn();
        Show(begun);
        foreach (Damaged burned in begun.OfType<Damaged>())
        {
            m_fighters[burned.Unit].SpawnAt(Moveset.FxBurnTick); // a burn taking its share
        }

        foreach (Healed mended in begun.OfType<Healed>())
        {
            m_fighters[mended.Unit].SpawnAt(Moveset.FxMendingTick); // a heal over time
        }

        if (battle.IsOver)
        {
            ShowOver(); // the last of a side burned down as its turn began
            return;
        }

        SyncPracticeHp();

        Fighter actor = m_fighters[battle.Actor];
        float most = MathF.Max(1.0f, UnitOf(actor).TurnBar);
        foreach (Fighter f in m_fighters)
        {
            BattleUnit u = UnitOf(f);
            f.ShowTurnShare(u.IsDead ? 0.0f : u.TurnBar / most);
            if (!u.IsDead)
            {
                f.ShowEffects(u.Effects); // the turns they have left, counted down
            }
        }

        m_actor = actor;
        m_actorName = (actor.IsPlayer ? "Ally " : "Enemy ") + actor.Name
            + (actor.Slot + 1).ToString(CultureInfo.InvariantCulture);
        actor.SetTurn(true);
        SetText("turn-label", (actor.IsPlayer ? "Your turn: " : "Enemy turn: ") + actor.Name);
        m_control = ControllerFor(actor);
        m_control.TurnStarted(actor);
        ReadyOnline(actor);
    }

    /// Who decides `actor`'s turn: the AI for an enemy (the server, online), and for the player's
    /// side while Auto is on.
    private ITurnController ControllerFor(Fighter actor) =>
        (m_online && !actor.IsPlayer)
            ? (m_remoteControl ??= new RemoteController(this))
            : (actor.IsPlayer && !Options.Auto)
                ? (m_playerControl ??= new PlayerController(this))
                : (m_aiControl ??= new AiController(this));

    private void EndTurn()
    {
        Fighter? actor = m_actor;
        if (actor != null)
        {
            m_control?.TurnEnded(actor);
            m_control = null;
            actor.SetTurn(false);
        }

        m_actor = null;
        m_turns = m_battle!.Turns;
        if (m_restart && (Scene is Scene scene))
        {
            RestartTest(scene); // a new pick waited for the move to end
            return;
        }

        if (m_battle.IsOver)
        {
            ShowOver();
            return;
        }

        NextTurn();
    }

    /// The battle won or lost: the result up, the winners celebrating, the outro to wait out.
    private void ShowOver()
    {
        m_won = m_opponentLeft || (m_battle!.Winner == MySide);
        SetPhase(Phase.Over);
        HideSkills();
        SetText("turn-label", m_won ? "Victory!" : "Defeat...");
        foreach (Fighter f in Living(m_won ? 0 : 1))
        {
            f.Celebrate();
        }

        SetText("hint", "");
        m_wait = m_outro;
    }

    /// Plays `command` (from whichever controller decided it): the battle works out what happens,
    /// the actor's move plays toward its target, and what happened shows where the move lands.
    private void Submit(TurnCommand command)
    {
        if (SendOnline(command))
        {
            return; // online: it plays when the server sends it back
        }

        Battle battle = m_battle!;
        if (battle.Check(command) != null)
        {
            return;
        }

        List<BattleEvent> events = battle.Apply(command);
        Fighter actor = m_fighters[command.Actor];
        Fighter target = m_fighters[command.Target];
        Skill skill = actor.Card.Skills[command.Skill];
        List<Fighter> reached = events.OfType<SkillUsed>().First().Targets.Select(id => m_fighters[id]).ToList();
        foreach (Fighter f in m_fighters)
        {
            f.SetTargetable(false);
        }

        HideSkills();
        SetPhase(Phase.Acting);
        SetText("hint", actor.Name + " uses " + skill.Name + "!");
        actor.Attack(command.Skill, target, reached, () => Show(events));
    }

    /// The battle's events on the fighters: hits, heals, effects (deaths are hits to nought).
    private void Show(List<BattleEvent> events)
    {
        FrameMoment(events);
        foreach (BattleEvent e in events)
        {
            switch (e)
            {
                case Damaged d:
                    m_fighters[d.Unit].ShowHit(d.Amount, d.HpAfter, d.Crit);
                    if (d.Crit)
                    {
                        SetText("hint", "Critical hit on " + m_fighters[d.Unit].Name + "!");
                    }

                    break;

                case Healed h:
                    m_fighters[h.Unit].ShowHeal(h.Amount, h.HpAfter);
                    break;

                case EffectApplied a:
                    m_fighters[a.Unit].ShowEffects(UnitOf(m_fighters[a.Unit]).Effects);
                    break;

                case EffectDropped d:
                    m_fighters[d.Unit].ShowEffects(UnitOf(m_fighters[d.Unit]).Effects);
                    break;

                case TurnSkipped skipped:
                    m_fighters[skipped.Unit].SpawnAtHead(Moveset.FxSnooze);
                    SetText("hint", m_fighters[skipped.Unit].Name + " is fast asleep!");
                    break;

                case TurnBarRaised r:
                    m_fighters[r.Unit].SpawnAt(Moveset.FxHaste);
                    break;
            }
        }
    }

    // ---- the player's choice ----

    private void Choose(int index)
    {
        Fighter? actor = m_actor;
        if ((m_phase != Phase.Choosing) || (actor == null) || (index < 0)
            || (index >= actor.Card.Skills.Length))
        {
            return;
        }

        if (!UnitOf(actor).IsReady(index))
        {
            return; // cooling down: its button shows how long
        }

        m_skill = index;
        Skill skill = actor.Card.Skills[index];
        for (int i = 0; i < 4; i++)
        {
            UIWidget? button = Hud(SkillId(i)) as UIWidget;
            if (button == null)
            {
                continue;
            }

            if (i == index)
            {
                button.AddClass("chosen");
            }
            else
            {
                button.RemoveClass("chosen");
            }
        }

        foreach (Fighter f in m_fighters)
        {
            f.SetTargetable(CanTarget(actor, skill, f));
        }

        SetText("hint", skill.Target switch
        {
            SkillTarget.AllEnemies => "Click an enemy: " + skill.Name + " hits them all",
            SkillTarget.Self => "Click " + actor.Name + " to use " + skill.Name,
            _ => "Click an enemy to use " + skill.Name,
        });
    }

    /// The arena turned on (the one named, or a random one) and the others off.
    private void PickArena(Scene scene)
    {
        EntityHandle holder = scene.FindEntityByName("Arenas");
        if (!holder.IsAssigned)
        {
            return; // the primitive stage
        }

        List<EntityHandle> arenas = [];
        for (EntityHandle e = scene.GetFirstChild(holder); e.IsAssigned; e = scene.GetNextSibling(e))
        {
            arenas.Add(e);
        }

        if (arenas.Count == 0)
        {
            return;
        }

        EntityHandle chosen = arenas.FirstOrDefault(e => scene.GetEntityName(e) == m_arena, EntityHandle.Invalid);
        if (!chosen.IsAssigned)
        {
            chosen = arenas[m_random.Next(arenas.Count)];
        }

        foreach (EntityHandle e in arenas)
        {
            scene.SetActive(e, e == chosen);
        }

        m_arenaShown = scene.GetEntityName(chosen);
    }

    // ---- the pointer ----

    /// On the player's turn: the enemy under the pointer lit, and used on when Pick is pressed.
    private void Point(Scene scene)
    {
        RunInput? input = Input;
        Fighter? over = null;
        if ((input != null) && input.HasPointer() && (m_actor != null))
        {
            SurfaceHit hit = ScenePicking.Pick(scene, input.Pointer());
            if (hit.Hit)
            {
                Skill? skill = (m_skill >= 0) ? m_actor.Card.Skills[m_skill] : null;
                over = m_fighters.FirstOrDefault(f => (skill != null) && CanTarget(m_actor, skill, f)
                    && f.Owns(hit.Entity));
            }
        }

        Hover(over);
        if ((over != null) && (input != null) && input.WasPressed("Pick"))
        {
            OnPicked(over);
        }
    }

    /// Whether `actor`'s `skill` can be aimed at `f`: a living enemy, or itself for a skill on its user.
    private bool CanTarget(Fighter actor, Skill skill, Fighter f) =>
        m_battle!.CanAim(UnitOf(actor), skill, UnitOf(f));

    private void Hover(Fighter? over)
    {
        if (ReferenceEquals(over, m_hovered))
        {
            return;
        }

        m_hovered?.SetHovered(false);
        m_hovered = over;
        m_hovered?.SetHovered(true);
    }

    private void OnPicked(Fighter picked)
    {
        Fighter? actor = m_actor;
        if ((m_phase != Phase.Choosing) || (actor == null) || (m_skill < 0)
            || !ReferenceEquals(picked.Scene, Scene)
            || !CanTarget(actor, actor.Card.Skills[m_skill], picked))
        {
            return;
        }

        Submit(new TurnCommand(actor.UnitId, m_skill, picked.UnitId));
    }

    // ---- the HUD ----

    private void ShowHud()
    {
        ScreenStack? screens = Gui?.Screens;
        if (screens == null)
        {
            return;
        }

        m_hud = screens.PushDocument(HudDoc);
        for (int i = 0; i < 4; i++)
        {
            int index = i;
            Node? tile = Hud(SkillId(i));
            _ = tile?.AddEventListener(EventType.MouseClick, _ =>
            {
                Choose(index);
                ShowTip(index);
                m_tipUntil = Environment.TickCount64 + TipAfterClick;
            });
            _ = tile?.AddEventListener(EventType.MouseEnter, _ =>
            {
                m_tipHovered = true;
                ShowTip(index);
            });
            _ = tile?.AddEventListener(EventType.MouseLeave, _ =>
            {
                m_tipHovered = false;
                m_tipUntil = System.Math.Max(m_tipUntil, Environment.TickCount64 + TipAfterLeave);
            });
        }

        _ = Hud("auto")?.AddEventListener(EventType.MouseClick, _ => ToggleAuto());
        _ = Hud("back")?.AddEventListener(EventType.MouseClick, _ =>
            Scene?.GetSystem<BehaviorSystem>()?.Emit("BackToTitle", BehaviorValue.FromInt(1)));
        if (Hud("back") is Button backButton)
        {
            backButton.Icon = Icons.IconBack;
        }

        ShowTestPanel();
        _ = Hud("speed")?.AddEventListener(EventType.MouseClick, _ => NextSpeed());
        if (Hud("auto") is Button autoButton)
        {
            autoButton.Icon = Icons.IconAuto;
        }

        ShowOptions();
        HideSkills();
        HideDraft();
        SetText("turn-label", "Battle start!");
        SetText("hint", "");
    }

    /// Auto on or off: a player's turn being decided now changes hands at once.
    private void ToggleAuto()
    {
        Options.Auto = !Options.Auto;
        ShowOptions();
        Fighter? actor = m_actor;
        if ((actor != null) && actor.IsPlayer && ((m_phase == Phase.Choosing) || (m_phase == Phase.AiWait)))
        {
            m_control?.TurnEnded(actor);
            m_control = ControllerFor(actor);
            m_control.TurnStarted(actor);
        }
    }

    private void NextSpeed()
    {
        Options.Speed = (Options.Speed % MaxSpeed) + 1;
        ShowOptions();
    }

    /// The HUD's options as they stand, and the battle's pace with them.
    private void ShowOptions()
    {
        if (Scene is Scene scene)
        {
            scene.TimeScale = Options.Speed;
        }

        if (Hud("speed") is Button speed)
        {
            speed.Text = Options.Speed.ToString(CultureInfo.InvariantCulture) + "x";
        }

        if (Hud("auto") is UIWidget auto)
        {
            if (Options.Auto)
            {
                auto.AddClass("on");
            }
            else
            {
                auto.RemoveClass("on");
            }
        }
    }

    private void ShowSkills(Fighter actor)
    {
        if (Hud("skills") is Node panel)
        {
            panel.Displayed = true;
        }

        for (int i = 0; i < 4; i++)
        {
            string n = i.ToString(CultureInfo.InvariantCulture);
            if (Hud(SkillId(i)) is not UIWidget tile)
            {
                continue;
            }

            bool has = i < actor.Card.Skills.Length;
            tile.Displayed = has;
            if (!has)
            {
                continue;
            }

            // A skill cooling down: dimmed, the turns until it is ready on it.
            int left = UnitOf(actor).CooldownLeft(i);
            if (Hud("skill-icon-" + n) is Image icon)
            {
                icon.Source = Icons.ForSkill(actor.Card.Skills[i].Name);
            }

            SetText("skill-cd-" + n, (left > 0) ? left.ToString(CultureInfo.InvariantCulture) : "");
            if (left > 0)
            {
                tile.AddClass("cooling");
            }
            else
            {
                tile.RemoveClass("cooling");
            }
        }
    }

    /// The tooltip over the skills: skill `index` of the acting fighter's (its name, what it does,
    /// its terms), or hidden for -1.
    private void ShowTip(int index)
    {
        Fighter? actor = m_actor;
        bool shown = (index >= 0) && (actor != null) && (index < actor.Card.Skills.Length)
            && (m_phase == Phase.Choosing);
        if (Hud("skill-tip") is UIWidget tip)
        {
            tip.Visible = shown;
        }

        if (!shown)
        {
            m_tipUntil = 0;
            return;
        }

        Skill skill = actor!.Card.Skills[index];
        SetText("tip-name", skill.Name);
        SetText("tip-desc", skill.Description);
        SetText("tip-terms", Terms(skill));
    }

    /// A skill's terms, as the tooltip gives them: each of its actions (damage, heals, effects) and
    /// on whom, then how often it is ready. "x1.9 damage to one enemy · heals itself 50% of the
    /// damage · ready every 3 turns".
    private static string Terms(Skill skill)
    {
        var parts = new List<string>();
        foreach (SkillAction action in skill.Actions)
        {
            string whom = Whom(action.Target, skill.Target);
            string value = action.Value.ToString("0.##", CultureInfo.InvariantCulture);
            switch (action.Kind)
            {
                case ActionKind.Damage:
                    parts.Add("x" + value + " damage to " + whom);
                    break;

                case ActionKind.Heal:
                    parts.Add("heals " + whom + " " + (action.Scale switch
                    {
                        ActionScale.DamageDealt => (action.Value * 100.0f).ToString("0", CultureInfo.InvariantCulture) + "% of the damage",
                        ActionScale.CasterMaxHp => (action.Value * 100.0f).ToString("0", CultureInfo.InvariantCulture) + "% of its max HP",
                        ActionScale.TargetMaxHp => (action.Value * 100.0f).ToString("0", CultureInfo.InvariantCulture) + "% of their max HP",
                        ActionScale.Flat => value + " HP",
                        _ => "x" + value + " attack",
                    }));
                    break;

                case ActionKind.Cleanse:
                    parts.Add("takes debuffs off " + whom);
                    break;

                case ActionKind.Hasten:
                    parts.Add(whom + " act sooner (" + (action.Value * 100.0f).ToString("0", CultureInfo.InvariantCulture)
                        + "% of a round)");
                    break;

                case ActionKind.ApplyEffect when action.Effect is StatusEffect effect:
                    string turns = effect.Turns.ToString(CultureInfo.InvariantCulture) + " turns";
                    string pct = System.Math.Abs(effect.Amount).ToString(CultureInfo.InvariantCulture) + "% of max HP";
                    string chance = (action.Chance < 1.0f)
                        ? (action.Chance * 100.0f).ToString("0", CultureInfo.InvariantCulture) + "% chance: "
                        : "";
                    if (effect.Stat == Stat.Stun)
                    {
                        parts.Add(chance + "puts " + whom + " to sleep: it loses its next turn");
                        break;
                    }

                    if (effect.Stat == Stat.Taunt)
                    {
                        parts.Add("enemies must aim single attacks at " + whom + " for " + turns);
                        break;
                    }

                    parts.Add(chance + ((effect.Stat == Stat.Hp)
                        ? ((effect.Amount < 0) ? "burns " + whom + " " + pct : "heals " + whom + " " + pct)
                            + " a turn for " + turns
                        : effect.Stat.ToString().ToLowerInvariant() + " " + ((effect.Amount >= 0) ? "+" : "")
                            + effect.Amount.ToString(CultureInfo.InvariantCulture) + " on " + whom + " for " + turns));
                    break;
            }
        }

        if (!skill.IsBasic)
        {
            parts.Add("ready every " + skill.Cooldown.ToString(CultureInfo.InvariantCulture) + " turns");
        }

        return string.Join("  ·  ", parts);
    }

    private static string Whom(ActionTarget target, SkillTarget aim) => target switch
    {
        ActionTarget.Aimed => aim switch
        {
            SkillTarget.AllEnemies => "all enemies",
            SkillTarget.Self => "itself",
            _ => "one enemy",
        },
        ActionTarget.AllEnemies => "all enemies",
        ActionTarget.Caster => "itself",
        ActionTarget.AllAllies => "all allies",
        ActionTarget.RandomEnemy => "a random enemy",
        ActionTarget.OtherAllies => "the other allies",
        ActionTarget.WeakestAlly => "the most hurt ally",
        _ => "its target",
    };

    /// The first of `actor`'s skills that is ready (its basic attack at the latest).
    private int FirstReady(Fighter actor) =>
        Enumerable.Range(0, actor.Card.Skills.Length).First(i => UnitOf(actor).IsReady(i));

    private void HideSkills()
    {
        if (Hud("skills") is Node panel)
        {
            panel.Displayed = false;
        }

        ShowTip(-1);
    }

    private Node? Hud(string id) => m_hud?.FindElement(id);

    private static string SkillId(int index) =>
        "skill-" + index.ToString(CultureInfo.InvariantCulture);

    private void SetText(string id, string text)
    {
        if (Hud(id) is Label label)
        {
            label.Text = text;
        }
    }

    private void SetPhase(Phase phase)
    {
        if (phase != Phase.Choosing)
        {
            Hover(null);
        }

        m_phase = phase;
        m_phaseNumber = (int)phase;
    }

    private void Tally()
    {
        if (m_battle != null)
        {
            m_playerHp = m_battle.Units.Where(u => u.Team == MySide).Sum(u => u.Hp);
            m_enemyHp = m_battle.Units.Where(u => u.Team != MySide).Sum(u => u.Hp);
        }
    }
}
