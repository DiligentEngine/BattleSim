using System.Linq;
using Xunit;

public class DamageAndEffectTests
{
    private static readonly Card Dummy = TestBattles.Make("Dummy", 300, 1, 20, 1, TestBattles.Hit(1));

    [Theory]
    [InlineData(50, 2.0f, 20, 80)]    // 100 - 20
    [InlineData(10, 1.0f, 20, 5)]     // below the least: 5
    [InlineData(150, 3.0f, 20, 200)]  // above the most: 200
    [InlineData(45, 1.1f, 0, 50)]     // 49.5 rounds away from nought
    public void AHitIsAttackTimesModifierLessDefenseWithinTheLimits(int attack, float modifier, int defense, int expected)
    {
        Card hitter = TestBattles.Make("Hitter", 100, attack, 0, 50, TestBattles.Hit(modifier));
        Card target = TestBattles.Make("Target", 300, 1, defense, 1, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, hitter), (1, 0, target)], 1);
        b.BeginTurn();
        Damaged d = b.Apply(new TurnCommand(0, 0, 1)).OfType<Damaged>().Single();
        Assert.Equal(expected, d.Amount);
        Assert.Equal(300 - expected, d.HpAfter);
    }

    [Fact]
    public void HpStopsAtNoughtAndADeathIsToldOnce()
    {
        Card hitter = TestBattles.Make("Hitter", 100, 200, 0, 50, TestBattles.Hit(1));
        Card target = TestBattles.Make("Target", 30, 1, 0, 1, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, hitter), (1, 0, target), (1, 1, target)], 1);
        b.BeginTurn();
        var events = b.Apply(new TurnCommand(0, 0, 1));
        Damaged d = events.OfType<Damaged>().Single();
        Assert.Equal(30, d.Amount); // what it had, not the 200 dealt
        Assert.Equal(0, b.Unit(1).Hp);
        Assert.Single(events.OfType<Died>());
    }

    [Fact]
    public void ASkillOnAllEnemiesHitsEachLivingEnemyOnce()
    {
        Battle b = new Battle(TestBattles.Scene, 1);
        TestBattles.TurnOf(b, 1, x => BattleAi.Choose(x, new BattleRng(9)));
        if (b.IsOver)
        {
            return;
        }

        var events = b.Apply(new TurnCommand(1, 0, b.Enemies(b.Unit(1)).First().Id)); // Ragnarok
        int[] living = events.OfType<SkillUsed>().Single().Targets.ToArray();
        Assert.Equal(living.OrderBy(i => i), events.OfType<Damaged>().Select(d => d.Unit).OrderBy(i => i));
        Assert.All(living, id => Assert.Equal(1, b.Unit(id).Team));
    }

    [Fact]
    public void HardenRaisesDefenseAndWearsOffAfterTwoOfItsOwnTurns()
    {
        Battle b = new Battle([(0, 0, Card.Golem), (1, 0, Dummy)], 1);
        b.BeginTurn();
        Assert.Equal(0, b.Actor);
        var events = b.Apply(new TurnCommand(0, 2, 0));
        Assert.Contains(events, e => e is EffectApplied { Unit: 0 } a && (a.Effect == Effects.Hardened));
        Assert.Equal(Card.Golem.Defense + 30, b.Unit(0).Defense);

        // Its next turn: one left. The one after: gone, said before the turn starts.
        TestBattles.TurnOf(b, 0, x => new TurnCommand(x.Actor, 0, 0));
        Assert.True(b.Unit(0).Has("hardened"));
        b.Apply(new TurnCommand(0, 1, 1));
        b.BeginTurn();
        while (b.Actor != 0)
        {
            b.Apply(new TurnCommand(b.Actor, 0, 0));
            events = b.BeginTurn();
        }

        Assert.False(b.Unit(0).Has("hardened"));
        Assert.Equal(Card.Golem.Defense, b.Unit(0).Defense);
    }

    [Fact]
    public void ADroppedEffectIsToldBeforeTheTurnStarts()
    {
        Battle b = new Battle([(0, 0, Card.Golem), (1, 0, Dummy)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 2, 0));
        for (int turn = 0; turn < 20; turn++)
        {
            var events = b.BeginTurn();
            int dropped = events.FindIndex(e => e is EffectDropped);
            if (dropped >= 0)
            {
                Assert.True(dropped < events.FindIndex(e => e is TurnStarted));
                return;
            }

            b.Apply(new TurnCommand(b.Actor, 0, 1 - b.Actor));
        }

        Assert.Fail("Harden never wore off");
    }

    [Fact]
    public void HardenAgainRenewsItAndDoesNotStack()
    {
        Battle b = new Battle([(0, 0, Card.Golem), (1, 0, Dummy)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 2, 0));
        TestBattles.TurnOf(b, 0, x => new TurnCommand(x.Actor, 0, 0));
        b.Apply(new TurnCommand(0, 2, 0));
        Assert.Single(b.Unit(0).Effects);
        Assert.Equal(2, b.Unit(0).Effects[0].TurnsLeft);
        Assert.Equal(Card.Golem.Defense + 30, b.Unit(0).Defense);
    }

    [Fact]
    public void HardenTakesTheEdgeOffAHit()
    {
        Card hitter = TestBattles.Make("Hitter", 100, 100, 0, 1, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, Card.Golem), (1, 0, hitter)], 1);
        TestBattles.TurnOf(b, 1, x => new TurnCommand(x.Actor, 2, 0));
        Assert.True(b.Unit(0).Has("hardened"));
        Damaged d = b.Apply(new TurnCommand(1, 0, 0)).OfType<Damaged>().Single();
        Assert.Equal(100 - (Card.Golem.Defense + 30), d.Amount);
    }

    [Fact]
    public void ADeathDropsItsEffects()
    {
        Card hitter = TestBattles.Make("Hitter", 100, 200, 0, 1, TestBattles.Hit(5));
        Battle b = new Battle([(0, 0, Card.Golem), (1, 0, hitter)], 1);
        TestBattles.TurnOf(b, 1, x => new TurnCommand(x.Actor, 2, 0));
        var events = b.Apply(new TurnCommand(1, 0, 0));
        int dropped = events.FindIndex(e => e is EffectDropped { Unit: 0 });
        Assert.True(dropped >= 0);
        Assert.True(dropped < events.FindIndex(e => e is Died));
        Assert.Empty(b.Unit(0).Effects);
    }
}
