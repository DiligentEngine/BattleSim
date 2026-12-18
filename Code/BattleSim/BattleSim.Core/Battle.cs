using System;
using System.Collections.Generic;
using System.Linq;

/// A battle's rules and state, with nothing of the engine in it: the same code decides a battle
/// against the AI on this machine and, later, a battle between players on a server or in lockstep.
/// It is driven by turns:
///
/// - BeginTurn: every living unit's turn bar grows by twice its speed and the fullest acts (on a
///   tie, the first in id order: side 0 first, then by row; the original's rule). The actor's
///   skills' cooldowns and its effects count down as its turn begins.
/// - Apply(command): the actor's skill, checked (Check: its turn, a ready skill, a fit target),
///   its actions resolved in order on the seeded generator; the skill's cooldown started; the
///   actor's bar back to nought; the battle over when a side is all dead.
///
/// Each returns what it decided as events (BattleEvents.cs) for the game to show. From its seed and
/// its commands (Commands) a battle replays exactly.
public sealed class Battle
{
    private readonly List<BattleUnit> m_units = [];
    private readonly List<TurnCommand> m_commands = [];

    /// `units`: each fighter's side, row place and card; their ids are their order once sorted by
    /// side, then row place.
    public Battle(IEnumerable<(int Team, int Slot, Card Card)> units, ulong seed)
    {
        int id = 0;
        foreach ((int team, int slot, Card card) in units.OrderBy(u => u.Team).ThenBy(u => u.Slot))
        {
            m_units.Add(new BattleUnit(id++, team, slot, card));
        }

        Seed = seed;
        Rng = new BattleRng(seed);
    }

    public ulong Seed { get; }

    public BattleRng Rng { get; }

    public IReadOnlyList<BattleUnit> Units => m_units;

    /// The commands played so far, in order: with Seed, the whole battle.
    public IReadOnlyList<TurnCommand> Commands => m_commands;

    /// Whose turn it is (a unit's id), -1 between turns.
    public int Actor { get; private set; } = -1;

    public int Turns { get; private set; }

    public bool IsOver { get; private set; }

    /// The side that won, -1 while it goes on.
    public int Winner { get; private set; } = -1;

    public BattleUnit Unit(int id) => m_units[id];

    public IEnumerable<BattleUnit> Living(int team) => m_units.Where(u => (u.Team == team) && !u.IsDead);

    public IEnumerable<BattleUnit> Enemies(BattleUnit of) => Living(1 - of.Team);

    /// The next turn: who acts, and the effects that dropped as its turn began.
    public List<BattleEvent> BeginTurn()
    {
        List<BattleEvent> events = [];
        if (IsOver || (Actor >= 0))
        {
            return events;
        }

        List<BattleUnit> living = m_units.Where(u => !u.IsDead).ToList();
        foreach (BattleUnit u in living)
        {
            u.TurnBar += u.Speed * 2;
        }

        BattleUnit actor = living[0];
        foreach (BattleUnit u in living)
        {
            if (u.TurnBar > actor.TurnBar)
            {
                actor = u;
            }
        }

        Actor = actor.Id;
        actor.CoolDown();
        foreach (StatusEffect dropped in actor.CountDown())
        {
            events.Add(new EffectDropped(actor.Id, dropped));
        }

        events.Add(new TurnStarted(actor.Id));
        return events;
    }

    /// Why `command` may not be played now; null when it may.
    public string? Check(TurnCommand command)
    {
        if (IsOver)
        {
            return "the battle is over";
        }

        if ((Actor < 0) || (command.Actor != Actor))
        {
            return "not that unit's turn";
        }

        BattleUnit actor = m_units[Actor];
        if ((command.Skill < 0) || (command.Skill >= actor.Card.Skills.Length))
        {
            return "no such skill";
        }

        if (!actor.IsReady(command.Skill))
        {
            return "that skill is cooling down";
        }

        if ((command.Target < 0) || (command.Target >= m_units.Count))
        {
            return "no such target";
        }

        return CanAim(actor, actor.Card.Skills[command.Skill], m_units[command.Target]) ? null : "not a target for that skill";
    }

    /// Whether `skill` of `actor`'s may be aimed at `target`: itself for a skill on its user, else a
    /// living enemy.
    public static bool CanAim(BattleUnit actor, Skill skill, BattleUnit target) =>
        !target.IsDead && ((skill.Target == SkillTarget.Self) ? (target.Id == actor.Id) : (target.Team != actor.Team));

    /// Plays `command` (which Check must pass): what happened, the skill's use first.
    public List<BattleEvent> Apply(TurnCommand command)
    {
        string? wrong = Check(command);
        if (wrong != null)
        {
            throw new InvalidOperationException("Battle.Apply: " + wrong);
        }

        m_commands.Add(command);
        BattleUnit actor = m_units[command.Actor];
        Skill skill = actor.Card.Skills[command.Skill];
        BattleUnit aimed = m_units[command.Target];
        List<BattleEvent> events = [];
        List<int> reached = [];
        int dealt = 0;
        foreach (SkillAction action in skill.Actions)
        {
            if (!Rng.Roll(action.Chance))
            {
                continue;
            }

            foreach (BattleUnit target in Targets(actor, skill, aimed, action.Target))
            {
                if (!reached.Contains(target.Id))
                {
                    reached.Add(target.Id);
                }

                dealt += Act(actor, target, action, dealt, events);
            }
        }

        events.Insert(0, new SkillUsed(actor.Id, command.Skill, aimed.Id, reached));
        actor.StartCooldown(command.Skill);
        actor.TurnBar = 0;
        Actor = -1;
        Turns++;
        for (int team = 0; team < 2; team++)
        {
            if (!Living(team).Any())
            {
                IsOver = true;
                Winner = 1 - team;
                events.Add(new BattleOver(Winner));
                break;
            }
        }

        return events;
    }

    private List<BattleUnit> Targets(BattleUnit actor, Skill skill, BattleUnit aimed, ActionTarget target)
    {
        switch (target)
        {
            case ActionTarget.Aimed:
                if (skill.Target == SkillTarget.AllEnemies)
                {
                    return Enemies(actor).ToList();
                }

                return aimed.IsDead ? [] : [aimed];

            case ActionTarget.AllEnemies:
                return Enemies(actor).ToList();

            case ActionTarget.Caster:
                return actor.IsDead ? [] : [actor];

            case ActionTarget.AllAllies:
                return Living(actor.Team).ToList();

            case ActionTarget.RandomEnemy:
                List<BattleUnit> enemies = Enemies(actor).ToList();
                return (enemies.Count == 0) ? [] : [enemies[Rng.Next(enemies.Count)]];

            default:
                return [];
        }
    }

    // One action on one unit: the damage it dealt (for a later action scaled by it).
    private static int Act(BattleUnit actor, BattleUnit target, SkillAction action, int dealtBefore,
        List<BattleEvent> events)
    {
        float basis = action.Scale switch
        {
            ActionScale.CasterAttack => actor.Attack,
            ActionScale.CasterMaxHp => actor.MaxHp,
            ActionScale.TargetMaxHp => target.MaxHp,
            ActionScale.DamageDealt => dealtBefore,
            _ => 1.0f,
        };
        int amount = (int)MathF.Round(basis * action.Value, MidpointRounding.AwayFromZero);
        switch (action.Kind)
        {
            case ActionKind.Damage:
                int taken = Math.Min(target.Hp, BattleGlobals.DamageReceived(amount, target.Defense));
                target.Hp -= taken;
                events.Add(new Damaged(target.Id, taken, target.Hp));
                if (target.IsDead)
                {
                    foreach (ActiveEffect e in target.Effects)
                    {
                        events.Add(new EffectDropped(target.Id, e.Effect));
                    }

                    target.ClearEffects();
                    events.Add(new Died(target.Id));
                }

                return taken;

            case ActionKind.Heal:
                int healed = Math.Min(target.MaxHp - target.Hp, Math.Max(0, amount));
                target.Hp += healed;
                events.Add(new Healed(target.Id, healed, target.Hp));
                return 0;

            case ActionKind.ApplyEffect when action.Effect != null:
                target.Apply(action.Effect, actor.Id);
                events.Add(new EffectApplied(target.Id, action.Effect));
                return 0;

            default:
                return 0;
        }
    }
}
