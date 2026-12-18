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
/// player and AI controllers and its BattleScript, over the scene's six Fighters.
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

    private readonly List<Fighter> m_fighters = [];
    private readonly Random m_random = new Random();
    private Phase m_phase = Phase.Starting;
    private float m_wait;
    private Fighter? m_actor;
    private int m_skill = -1;
    private Screen? m_hud;
    private bool m_won;

    private Fighter? m_hovered;

    // Who decides each side's turns, and the one deciding now.
    private PlayerController? m_playerControl;
    private AiController? m_aiControl;
    private ITurnController? m_control;

    // The HUD's options, kept for the run's next battles.
    private static bool s_auto;
    private static int s_speed = 1;
    private const int MaxSpeed = 3;

    private RunGui? Gui => FindService<RunGui>();

    private RunInput? Input => FindService<RunInput>();

    public override void OnStop()
    {
        if ((m_hud != null) && ReferenceEquals(Gui?.Screens?.Top, m_hud))
        {
            _ = Gui?.Screens?.Pop();
        }
    }

    public override void OnUpdate(float deltaTime)
    {
        Scene? scene = Scene;
        if (scene == null)
        {
            return;
        }

        switch (m_phase)
        {
            case Phase.Starting:
                if (m_fighters.Count == 0)
                {
                    Gather(scene);
                    if (m_fighters.Count < ExpectedFighters)
                    {
                        m_fighters.Clear();
                        return;
                    }

                    PickArena(scene);
                    ShowHud();
                    m_wait = m_intro;
                }

                m_wait -= deltaTime;
                if (m_wait <= 0.0f)
                {
                    NextTurn();
                }

                break;

            case Phase.AiWait:
            case Phase.Choosing:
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

    private IEnumerable<Fighter> Living(int team) =>
        m_fighters.Where(f => (f.Team == team) && !f.IsDead);

    private void NextTurn()
    {
        // The original's UpdateTurnBars, then its GetCurrentTurnBattleCard: the fullest bar acts,
        // the first in the list on a tie.
        List<Fighter> living = m_fighters.Where(f => !f.IsDead).ToList();
        foreach (Fighter f in living)
        {
            f.TurnBar += f.Card.Speed * 2;
        }

        Fighter actor = living.OrderByDescending(f => f.TurnBar).First();
        float most = MathF.Max(1.0f, actor.TurnBar);
        foreach (Fighter f in m_fighters)
        {
            f.ShowTurnShare(f.IsDead ? 0.0f : f.TurnBar / most);
        }

        actor.BeginTurn(); // a guard counts down as its turn begins
        m_actor = actor;
        m_actorName = (actor.IsPlayer ? "Ally " : "Enemy ") + actor.Name
            + (actor.Slot + 1).ToString(CultureInfo.InvariantCulture);
        actor.SetTurn(true);
        SetText("turn-label", (actor.IsPlayer ? "Your turn: " : "Enemy turn: ") + actor.Name);
        m_control = ControllerFor(actor);
        m_control.TurnStarted(actor);
    }

    /// Who decides `actor`'s turn: the AI for an enemy, and for the player's side while Auto is on.
    private ITurnController ControllerFor(Fighter actor) =>
        (actor.IsPlayer && !s_auto)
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
            actor.TurnBar = 0;
        }

        m_actor = null;
        m_turns++;
        bool playerAlive = Living(0).Any();
        bool enemyAlive = Living(1).Any();
        if (!playerAlive || !enemyAlive)
        {
            m_won = playerAlive;
            SetPhase(Phase.Over);
            HideSkills();
            SetText("turn-label", m_won ? "Victory!" : "Defeat...");
            foreach (Fighter f in Living(m_won ? 0 : 1))
            {
                f.Celebrate();
            }

            SetText("hint", "");
            m_wait = m_outro;
            return;
        }

        NextTurn();
    }

    /// `actor` uses its skill `index` on `target` (and, for a skill for all, on every living
    /// enemy): its attack (Fighter.Attack: a placeholder's lunge, an animated model's move), the
    /// hits landing where it lands.
    private void Use(Fighter actor, int index, Fighter target)
    {
        Skill skill = actor.Card.Skills[index];
        if (skill.Target == SkillTarget.Self)
        {
            Guard(actor, index, skill);
            return;
        }

        List<Fighter> targets = (skill.Target == SkillTarget.AllEnemies)
            ? Living(target.Team).ToList()
            : [target];
        foreach (Fighter f in m_fighters)
        {
            f.SetTargetable(false);
        }

        HideSkills();
        SetPhase(Phase.Acting);
        SetText("hint", actor.Name + " uses " + skill.Name + "!");
        int damage = BattleGlobals.DamageDealt(actor.Card.Attack, skill.Modifier);
        actor.Attack(index, target, targets, () =>
        {
            foreach (Fighter t in targets)
            {
                _ = t.TakeDamage(damage);
            }
        });
    }

    // A skill on its user: its move on itself, the guard taking hold where it lands.
    private void Guard(Fighter actor, int index, Skill skill)
    {
        foreach (Fighter f in m_fighters)
        {
            f.SetTargetable(false);
        }

        HideSkills();
        SetPhase(Phase.Acting);
        SetText("hint", actor.Name + " uses " + skill.Name + "!");
        actor.Attack(index, actor, [actor], () => actor.Guard(skill.DefenseUp, skill.Turns));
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

        string terms = (skill.Target == SkillTarget.Self)
            ? "defense +" + skill.DefenseUp.ToString(CultureInfo.InvariantCulture) + ", "
                + skill.Turns.ToString(CultureInfo.InvariantCulture) + " turns"
            : "x" + skill.Modifier.ToString("0.#", CultureInfo.InvariantCulture)
                + ((skill.Target == SkillTarget.AllEnemies) ? ", all enemies" : ", one enemy");
        SetText("skill-desc", skill.Name + ": " + skill.Description + "  (" + terms + ")");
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

    /// The skill an enemy uses (the original always used its first): any of them, an animated
    /// model's moves being worth seeing, but not a guard it already has; `aiSkill` when set.
    private int AiSkill(Fighter actor)
    {
        Skill[] skills = actor.Card.Skills;
        if (!actor.IsPlayer && (m_aiSkill >= 0) && (m_aiSkill < skills.Length))
        {
            return m_aiSkill;
        }

        List<int> usable = Enumerable.Range(0, skills.Length)
            .Where(i => (skills[i].Target != SkillTarget.Self) || (actor.GuardTurns == 0)).ToList();
        return usable[m_random.Next(usable.Count)];
    }

    /// A random living fighter of the other side's, or null.
    private Fighter? AiTarget(Fighter actor)
    {
        List<Fighter> targets = Living(actor.Team == 0 ? 1 : 0).ToList();
        return (targets.Count > 0) ? targets[m_random.Next(targets.Count)] : null;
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
    private static bool CanTarget(Fighter actor, Skill skill, Fighter f) =>
        !f.IsDead && ((skill.Target == SkillTarget.Self) ? ReferenceEquals(f, actor) : (f.Team != actor.Team));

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

        Use(actor, m_skill, picked);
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
            _ = Hud(SkillId(i))
                ?.AddEventListener(EventType.MouseClick, _ => Choose(index));
        }

        _ = Hud("auto")?.AddEventListener(EventType.MouseClick, _ => ToggleAuto());
        _ = Hud("speed")?.AddEventListener(EventType.MouseClick, _ => NextSpeed());
        ShowOptions();
        HideSkills();
        SetText("turn-label", "Battle start!");
        SetText("hint", "");
    }

    /// Auto on or off: a player's turn being decided now changes hands at once.
    private void ToggleAuto()
    {
        s_auto = !s_auto;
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
        s_speed = (s_speed % MaxSpeed) + 1;
        ShowOptions();
    }

    /// The HUD's options as they stand, and the battle's pace with them.
    private void ShowOptions()
    {
        if (Scene is Scene scene)
        {
            scene.TimeScale = s_speed;
        }

        if (Hud("speed") is Button speed)
        {
            speed.Text = s_speed.ToString(CultureInfo.InvariantCulture) + "x";
        }

        if (Hud("auto") is UIWidget auto)
        {
            if (s_auto)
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
            Node? button = Hud(SkillId(i));
            if (button is Button b)
            {
                bool has = i < actor.Card.Skills.Length;
                b.Displayed = has;
                if (has)
                {
                    b.Text = actor.Card.Skills[i].Name;
                    b.Icon = Icons.ForSkill(actor.Card.Skills[i].Name);
                }
            }
        }
    }

    private void HideSkills()
    {
        if (Hud("skills") is Node panel)
        {
            panel.Displayed = false;
        }

        SetText("skill-desc", "");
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
        m_playerHp = m_fighters.Where(f => f.Team == 0).Sum(f => f.Hp);
        m_enemyHp = m_fighters.Where(f => f.Team == 1).Sum(f => f.Hp);
    }
}
