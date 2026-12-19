using System.Linq;
using Xunit;

/// Hit points over time (Stat.Hp effects): a burn takes its share of its holder's max HP as each of
/// its turns begins, ignoring defense, for as many turns as it lasts; it can kill, and then the
/// turn passes on, or the battle ends there.
public class BurnTests
{
    private static readonly StatusEffect Burn = new StatusEffect("burned", "Burned", Stat.Hp, -10, 2);
    private static readonly StatusEffect Regen = new StatusEffect("regen", "Regen", Stat.Hp, 10, 2);

    private static Skill Igniter(StatusEffect effect) => new Skill("Ignite", "", SkillTarget.SingleEnemy,
        [SkillAction.Apply(effect, ActionTarget.Aimed)], 0);

    [Fact]
    public void ABurnTakesItsShareAsEachOfItsHoldersTurnsBeginsIgnoringDefenseThenDrops()
    {
        Card burner = TestBattles.Make("Burner", 500, 10, 0, 60, Igniter(Burn), TestBattles.Hit(0.0f));
        Card armoured = TestBattles.Make("Armoured", 200, 10, 900, 50, TestBattles.Hit(0.0f));
        Battle b = new Battle([(0, 0, burner), (1, 0, armoured)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 0, 1));

        // The target's next three turn starts: what each burned off it.
        var ticks = new System.Collections.Generic.List<int>();
        for (int guard = 0; (guard < 20) && (ticks.Count < 3); guard++)
        {
            var events = b.BeginTurn();
            if (b.Actor == 1)
            {
                ticks.Add(events.OfType<Damaged>().Where(d => d.Unit == 1).Sum(d => d.Amount));
                b.Apply(new TurnCommand(1, 0, 0));
            }
            else
            {
                b.Apply(new TurnCommand(0, 1, 1)); // the burner only hits (for the least)
            }
        }

        Assert.Equal(new[] { 20, 20, 0 }, ticks.ToArray()); // 10% of 200, twice, through 900 defense
        Assert.False(b.Unit(1).Has("burned"));
    }

    [Fact]
    public void ARegenerationEffectHealsItsShareAsItsHoldersTurnsBegin()
    {
        Card hitter = TestBattles.Make("Hitter", 500, 100, 0, 60, TestBattles.Hit(1.0f));
        Card self = TestBattles.Make("Self", 300, 10, 0, 50, new Skill("Mend", "", SkillTarget.Self,
            [SkillAction.Apply(Regen, ActionTarget.Caster)], 0));
        Battle b = new Battle([(0, 0, hitter), (1, 0, self)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 0, 1)); // 100 off
        TestBattles.TurnOf(b, 1, x => new TurnCommand(x.Actor, 0, 1));
        b.Apply(new TurnCommand(1, 0, 1)); // regenerating
        int before = b.Unit(1).Hp;
        var events = new System.Collections.Generic.List<BattleEvent>();
        for (int guard = 0; guard < 10 && b.Actor != 1; guard++)
        {
            events = b.BeginTurn();
            if (b.Actor != 1)
            {
                b.Apply(new TurnCommand(b.Actor, 0, 1));
                before = b.Unit(1).Hp;
            }
        }

        Assert.Equal(30, events.OfType<Healed>().Single().Amount);
        Assert.Equal(before + 30, b.Unit(1).Hp);
    }

    [Fact]
    public void ABurnThatKillsPassesTheTurnOnOrEndsTheBattle()
    {
        Card burner = TestBattles.Make("Burner", 500, 10, 0, 60, Igniter(new StatusEffect("burned", "Burned", Stat.Hp, -100, 2)));
        Card victim = TestBattles.Make("Victim", 100, 10, 0, 59, TestBattles.Hit(1.0f));
        Card other = TestBattles.Make("Other", 100, 10, 0, 1, TestBattles.Hit(1.0f));

        // With another of its side alive: it dies, and someone else takes the turn.
        Battle b = new Battle([(0, 0, burner), (1, 0, victim), (1, 1, other)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 0, 1));
        var events = b.BeginTurn();
        Assert.Contains(events, e => e is Died d && d.Unit == 1);
        Assert.False(b.IsOver);
        Assert.NotEqual(1, b.Actor);
        Assert.True(b.Actor >= 0);
        Assert.Contains(events, e => e is TurnStarted t && t.Actor == b.Actor);

        // Its side's last: the battle is over as the turn begins, with no one to act.
        Battle last = new Battle([(0, 0, burner), (1, 0, victim)], 1);
        last.BeginTurn();
        last.Apply(new TurnCommand(0, 0, 1));
        events = last.BeginTurn();
        Assert.True(last.IsOver);
        Assert.Equal(0, last.Winner);
        Assert.Equal(-1, last.Actor);
        Assert.IsType<BattleOver>(events.Last());
    }
}
