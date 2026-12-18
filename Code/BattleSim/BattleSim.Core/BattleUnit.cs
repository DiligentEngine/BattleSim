using System;
using System.Collections.Generic;
using System.Linq;

/// An effect on a unit: what it is, who put it on, and how many more of the holder's turns begin
/// before it drops.
public sealed class ActiveEffect(StatusEffect effect, int source, int turnsLeft)
{
    public StatusEffect Effect { get; } = effect;

    public int Source { get; } = source;

    public int TurnsLeft { get; internal set; } = turnsLeft;
}

/// One fighter in a Battle: its card, its hit points, its turn bar and its effects. Its stats are
/// worked out (card plus effects), never stored, so an effect dropping undoes itself.
public sealed class BattleUnit
{
    private readonly List<ActiveEffect> m_effects = [];

    internal BattleUnit(int id, int team, int slot, Card card)
    {
        Id = id;
        Team = team;
        Slot = slot;
        Card = card;
        MaxHp = Math.Clamp(card.Hp, 1, BattleGlobals.MaxHp);
        Hp = MaxHp;
    }

    /// Its place in the battle's units, the id commands and events name it by.
    public int Id { get; }

    /// 0 the first side (the player's, in a battle against the AI), 1 the other.
    public int Team { get; }

    /// Its place in its side's row, 0 first: the order turns are settled in on a tie.
    public int Slot { get; }

    public Card Card { get; }

    public int MaxHp { get; }

    public int Hp { get; internal set; }

    public int TurnBar { get; internal set; }

    public bool IsDead => Hp <= 0;

    public IReadOnlyList<ActiveEffect> Effects => m_effects;

    public int Attack => Card.Attack + Bonus(Stat.Attack);

    public int Defense => Math.Max(0, Card.Defense + Bonus(Stat.Defense));

    public int Speed => Math.Max(1, Card.Speed + Bonus(Stat.Speed));

    public bool Has(string effectId) => m_effects.Any(e => e.Effect.Id == effectId);

    private int Bonus(Stat stat) => m_effects.Where(e => e.Effect.Stat == stat).Sum(e => e.Effect.Amount);

    /// Puts `effect` on (renewing one of the same id).
    internal void Apply(StatusEffect effect, int source)
    {
        _ = m_effects.RemoveAll(e => e.Effect.Id == effect.Id);
        m_effects.Add(new ActiveEffect(effect, source, effect.Turns));
    }

    /// One of its turns begins: each effect counts down; those that run out drop and are returned.
    internal List<StatusEffect> CountDown()
    {
        List<StatusEffect> dropped = [];
        foreach (ActiveEffect e in m_effects)
        {
            e.TurnsLeft--;
            if (e.TurnsLeft <= 0)
            {
                dropped.Add(e.Effect);
            }
        }

        _ = m_effects.RemoveAll(e => e.TurnsLeft <= 0);
        return dropped;
    }

    internal void ClearEffects() => m_effects.Clear();
}
