using System;
using System.Collections.Generic;
using System.Linq;

/// A battle's rules and state, with nothing of the engine in it: the same code decides a battle
/// against the AI on this machine and, later, a battle between players on a server or in lockstep.
/// It is driven by turns:
///
/// - BeginTurn: every living unit's turn bar grows by twice its speed and the fullest acts (on a
///   tie, the first in id order: side 0 first, then by row; the original's rule). As its turn
///   begins its skills' cooldowns count down, its burns (Hp effects) take their share of its HP,
///   and its effects count down. One burned down there loses its turn to the next fullest bar,
///   and if it was its side's last the battle is over there, with no one to act (Actor -1).
/// - Apply(command): the actor's skill, checked (Check: its turn, a ready skill, a fit target),
///   its actions resolved in order on the seeded generator; the skill's cooldown started; the
///   actor's bar back to nought; the battle over when a side is all dead.
///
/// Each returns what it decided as events (BattleEvents.cs) for the game to show. From its seed and
/// its commands (Commands) a battle replays exactly.
public sealed class Battle
{
    /// How long a player has to choose a turn, in real seconds; then the AI plays it for them.
    /// The client counts it down, and a server holds its players to the same.
    public const float TurnSeconds = 20.0f;

    private readonly List<BattleUnit> m_units = [];
    private readonly List<TurnCommand> m_commands = [];

    /// `units`: each fighter's side, row place and card; their ids are their order once sorted by
    /// side, then row place.
    public Battle(IEnumerable<(int Team, int Slot, Card Card)> units, ulong seed, bool practice = false)
    {
        Practice = practice;
        int id = 0;
        foreach ((int team, int slot, Card card) in units.OrderBy(u => u.Team).ThenBy(u => u.Slot))
        {
            m_units.Add(new BattleUnit(id++, team, slot, card));
        }

        Seed = seed;
        Rng = new BattleRng(seed);
    }

    public ulong Seed { get; }

    /// A practice battle (the game's test scene): side 0 acts every turn, side 1's turns pass
    /// without it acting (its burns ticking, its effects counting down), no skill cools down,
    /// nobody dies (a hit leaves at least 1 HP) and everyone is back to full as each turn begins.
    /// It never ends.
    public bool Practice { get; }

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

    /// A digest of the battle's state (turns, the generator, every unit's HP, turn bar, cooldowns
    /// and effects): two copies of a battle that agree on it have played out alike. A server sends
    /// it with each command so a client can tell its copy has drifted.
    public ulong Fingerprint()
    {
        ulong h = 14695981039346656037UL;
        void Mix(long v)
        {
            h = (h ^ (ulong)v) * 1099511628211UL;
        }

        Mix(Turns);
        Mix((long)Rng.State);
        Mix(Actor);
        foreach (BattleUnit u in m_units)
        {
            Mix(u.Hp);
            Mix(u.TurnBar);
            for (int i = 0; i < u.Card.Skills.Length; i++)
            {
                Mix(u.IsReady(i) ? 1 : 0);
            }

            foreach (ActiveEffect e in u.Effects)
            {
                foreach (char c in e.Effect.Id)
                {
                    Mix(c); // not string.GetHashCode: that differs from process to process
                }

                Mix(e.TurnsLeft);
            }
        }

        return h;
    }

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

        if (Practice)
        {
            return BeginPracticeTurn(events);
        }

        List<BattleUnit> living = m_units.Where(u => !u.IsDead).ToList();
        foreach (BattleUnit u in living)
        {
            u.TurnBar += u.Speed * 2;
        }

        while (living.Count > 0)
        {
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
            OverTime(actor, events);
            if (actor.IsDead)
            {
                // Burned down as its turn began: the turn passes to the next fullest bar, or the
                // battle is over.
                Actor = -1;
                actor.TurnBar = 0;
                if (CheckOver(events))
                {
                    return events;
                }

                _ = living.Remove(actor);
                continue;
            }

            bool stunned = actor.Stunned;
            foreach (StatusEffect dropped in actor.CountDown())
            {
                events.Add(new EffectDropped(actor.Id, dropped));
            }

            if (stunned)
            {
                // Asleep: its turn passes to the next fullest bar.
                events.Add(new TurnSkipped(actor.Id));
                Actor = -1;
                actor.TurnBar = 0;
                _ = living.Remove(actor);
                continue;
            }

            events.Add(new TurnStarted(actor.Id));
            return events;
        }

        // Every living unit slept through this round (each stun is gone now): the next round.
        if (!IsOver && (Actor < 0) && events.OfType<TurnSkipped>().Any())
        {
            events.AddRange(BeginTurn());
        }

        return events;
    }

    // A practice turn: everyone back to full, side 1's turn passing, then side 0's first acting.
    private List<BattleEvent> BeginPracticeTurn(List<BattleEvent> events)
    {
        foreach (BattleUnit u in m_units)
        {
            u.Hp = u.MaxHp;
        }

        foreach (BattleUnit target in m_units.Where(u => u.Team == 1))
        {
            OverTime(target, events, practice: true);
            foreach (StatusEffect dropped in target.CountDown())
            {
                events.Add(new EffectDropped(target.Id, dropped));
            }
        }

        BattleUnit actor = m_units.First(u => u.Team == 0);
        Actor = actor.Id;
        OverTime(actor, events, practice: true);
        foreach (StatusEffect dropped in actor.CountDown())
        {
            events.Add(new EffectDropped(actor.Id, dropped));
        }

        events.Add(new TurnStarted(actor.Id));
        return events;
    }

    /// Its hit points over time as its turn begins: each Hp effect's share of its max HP, burned
    /// off (defense ignored) or regained.
    private static void OverTime(BattleUnit unit, List<BattleEvent> events, bool practice = false)
    {
        foreach (ActiveEffect e in unit.Effects.Where(e => e.Effect.Stat == Stat.Hp).ToList())
        {
            if (unit.IsDead)
            {
                return;
            }

            int amount = (int)MathF.Round(unit.MaxHp * Math.Abs(e.Effect.Amount) / 100.0f, MidpointRounding.AwayFromZero);
            if (e.Effect.Amount < 0)
            {
                Hurt(unit, amount, events, practice);
            }
            else
            {
                int healed = Math.Min(unit.MaxHp - unit.Hp, amount);
                unit.Hp += healed;
                events.Add(new Healed(unit.Id, healed, unit.Hp));
            }
        }
    }

    /// `amount` off `target` (no more than it has), and its death if that was the last of it.
    /// In practice it leaves at least 1 HP, though the event tells the whole amount.
    private static int Hurt(BattleUnit target, int amount, List<BattleEvent> events, bool practice = false, bool crit = false)
    {
        if (practice)
        {
            target.Hp = Math.Max(1, target.Hp - amount);
            events.Add(new Damaged(target.Id, amount, target.Hp, crit));
            return amount;
        }

        int taken = Math.Min(target.Hp, amount);
        target.Hp -= taken;
        events.Add(new Damaged(target.Id, taken, target.Hp, crit));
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
    }

    /// Whether a side is all dead: the battle over, and its BattleOver event, if so.
    private bool CheckOver(List<BattleEvent> events)
    {
        for (int team = 0; team < 2; team++)
        {
            if (!Living(team).Any())
            {
                IsOver = true;
                Winner = 1 - team;
                events.Add(new BattleOver(Winner));
                return true;
            }
        }

        return false;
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
    public bool CanAim(BattleUnit actor, Skill skill, BattleUnit target)
    {
        if (target.IsDead)
        {
            return false;
        }

        if (skill.Target == SkillTarget.Self)
        {
            return target.Id == actor.Id;
        }

        if (target.Team == actor.Team)
        {
            return false;
        }

        // A single-target skill must go to a taunting enemy while one lives.
        return (skill.Target != SkillTarget.SingleEnemy) || target.Taunts
            || !Enemies(actor).Any(u => u.Taunts);
    }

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
        // The weakest ally is found once, as the skill begins: Mend's heal-over-time goes on the
        // one its heal reached, though the heal may have left another lower.
        BattleUnit? weakest = Living(actor.Team).OrderBy(u => (float)u.Hp / u.MaxHp).ThenBy(u => u.Slot).FirstOrDefault();
        foreach (SkillAction action in skill.Actions)
        {
            if (!Rng.Roll(action.Chance))
            {
                continue;
            }

            foreach (BattleUnit target in Targets(actor, skill, aimed, action.Target, weakest))
            {
                if (!reached.Contains(target.Id))
                {
                    reached.Add(target.Id);
                }

                dealt += Act(actor, target, action, dealt, events, Practice, Rng);
            }
        }

        events.Insert(0, new SkillUsed(actor.Id, command.Skill, aimed.Id, reached));
        if (!Practice)
        {
            actor.StartCooldown(command.Skill);
        }

        actor.TurnBar = 0;
        Actor = -1;
        Turns++;
        _ = CheckOver(events);
        return events;
    }

    private List<BattleUnit> Targets(BattleUnit actor, Skill skill, BattleUnit aimed, ActionTarget target, BattleUnit? weakest)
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

            case ActionTarget.OtherAllies:
                return Living(actor.Team).Where(u => u != actor).ToList();

            case ActionTarget.WeakestAlly:
                return ((weakest == null) || weakest.IsDead) ? [] : [weakest];

            case ActionTarget.RandomEnemy:
                List<BattleUnit> enemies = Enemies(actor).ToList();
                return (enemies.Count == 0) ? [] : [enemies[Rng.Next(enemies.Count)]];

            default:
                return [];
        }
    }

    // One action on one unit: the damage it dealt (for a later action scaled by it).
    private static int Act(BattleUnit actor, BattleUnit target, SkillAction action, int dealtBefore,
        List<BattleEvent> events, bool practice, BattleRng rng)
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
                // A hit from the caster's attack may be critical: more before the defense.
                bool crit = (action.Scale == ActionScale.CasterAttack) && rng.Roll(BattleGlobals.CritChance);
                if (crit)
                {
                    amount = (int)MathF.Round(amount * BattleGlobals.CritMultiplier, MidpointRounding.AwayFromZero);
                }

                return Hurt(target, BattleGlobals.DamageReceived(amount, target.Defense), events, practice, crit);

            case ActionKind.Heal:
                int healed = Math.Min(target.MaxHp - target.Hp, Math.Max(0, amount));
                target.Hp += healed;
                events.Add(new Healed(target.Id, healed, target.Hp));
                return 0;

            case ActionKind.Hasten:
                int raised = (int)MathF.Round(action.Value * target.Speed * 2, MidpointRounding.AwayFromZero);
                target.TurnBar += raised;
                events.Add(new TurnBarRaised(target.Id, raised, target.TurnBar));
                return 0;

            case ActionKind.Cleanse:
                foreach (StatusEffect taken in target.Cleanse())
                {
                    events.Add(new EffectDropped(target.Id, taken));
                }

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
