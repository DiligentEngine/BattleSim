using System.Linq;
using Xunit;

/// Wisp's rules: Mend heals the ally with the least of its max HP left and puts a heal-over-time
/// on it; Purify takes every ally's debuffs off (buffs stay) and heals them a little.
public class WispTests
{
    // Wisp (0) and Pip (1) against an Air Elemental (2), the fastest: it acts first, using
    // `enemySkill` on Pip; the turns run until Wisp's.
    private static Battle UntilWisp(int enemySkill)
    {
        Battle b = new Battle([(0, 0, Card.Wisp), (0, 1, Card.Pip), (1, 0, Card.AirElemental)], 1);
        for (int guard = 0; guard < 10; guard++)
        {
            b.BeginTurn();
            if (b.Actor == 0)
            {
                return b;
            }

            b.Apply((b.Actor == 2) ? new TurnCommand(2, enemySkill, 1) : new TurnCommand(b.Actor, 0, 2));
        }

        throw new System.InvalidOperationException("Wisp never acted");
    }

    [Fact]
    public void MendHealsTheMostHurtAllyAndKeepsHealingIt()
    {
        Battle b = UntilWisp(0);
        BattleUnit pip = b.Unit(1);
        int before = pip.Hp;
        Assert.True(before < pip.MaxHp);
        Assert.Equal(b.Unit(0).MaxHp, b.Unit(0).Hp);

        var events = b.Apply(new TurnCommand(0, 1, 0));
        int mended = System.Math.Min(pip.MaxHp - before, (int)System.MathF.Round(pip.MaxHp * 0.4f, System.MidpointRounding.AwayFromZero));
        Assert.Equal(before + mended, pip.Hp);
        Assert.True(pip.Has("mending"));
        Assert.False(b.Unit(0).Has("mending"));
        Assert.Contains(events, e => e is EffectApplied a && a.Unit == 1 && a.Effect.Id == "mending");
    }

    [Fact]
    public void PurifyTakesDebuffsOffAndHeals()
    {
        Battle b = UntilWisp(1);
        BattleUnit pip = b.Unit(1);
        Assert.True(pip.Has("slowed"));
        int before = pip.Hp;

        var events = b.Apply(new TurnCommand(0, 2, 0));
        Assert.False(pip.Has("slowed"));
        Assert.Contains(events, e => e is EffectDropped d && d.Unit == 1 && d.Effect.Id == "slowed");
        Assert.True(pip.Hp > before);
    }

    [Fact]
    public void PurifyLeavesBuffs()
    {
        Battle b = new Battle([(0, 0, Card.Wisp), (0, 1, Card.Glimmer), (1, 0, Card.Golem)], 1);
        for (int guard = 0; guard < 10; guard++)
        {
            b.BeginTurn();
            if (b.Actor == 1)
            {
                b.Apply(new TurnCommand(1, 1, 1));       // Blessing on both
            }
            else if (b.Actor == 0)
            {
                break;
            }
            else
            {
                b.Apply(new TurnCommand(b.Actor, 0, 0));
            }
        }

        Assert.Equal(0, b.Actor);
        Assert.True(b.Unit(0).Has("blessed"));
        b.Apply(new TurnCommand(0, 2, 0));
        Assert.True(b.Unit(0).Has("blessed"));
        Assert.True(b.Unit(1).Has("blessed"));
    }
}
