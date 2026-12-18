using System.Linq;
using Xunit;

/// A practice battle (the game's test scene): side 0 acts every turn, no skill cools down, nobody
/// dies, everyone is back to full as each turn begins, and side 1's turns still pass (its burns
/// ticking).
public class PracticeTests
{
    private static Battle Practice(Card mine, Card target) =>
        new Battle([(0, 0, mine), (1, 0, target)], 1, practice: true);

    [Fact]
    public void Side0ActsEveryTurnWithNoCooldownsAndNobodyDies()
    {
        Battle b = Practice(Card.Pip, TestBattles.Make("Dummy", 50, 10, 0, 99, TestBattles.Hit(1.0f)));
        for (int turn = 0; turn < 6; turn++)
        {
            b.BeginTurn();
            Assert.Equal(0, b.Actor);
            Assert.True(b.Unit(0).IsReady(2)); // Dragon Beam, cooldown 3, every turn
            var events = b.Apply(new TurnCommand(0, 2, 1));
            Damaged hit = events.OfType<Damaged>().Single();
            Assert.True(hit.Amount > 50);       // the whole hit told...
            Assert.Equal(1, b.Unit(1).Hp);       // ...but it leaves 1
            Assert.False(b.IsOver);
            Assert.DoesNotContain(events, e => e is Died);
        }
    }

    [Fact]
    public void EveryoneIsBackToFullAsATurnBegins()
    {
        Battle b = Practice(Card.Pip, Card.Golem);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 0, 1));
        Assert.True(b.Unit(1).Hp < b.Unit(1).MaxHp);
        b.BeginTurn();
        Assert.Equal(b.Unit(1).MaxHp, b.Unit(1).Hp);
    }

    [Fact]
    public void TheTargetsTurnsStillPassSoItsBurnTicks()
    {
        Battle b = Practice(Card.Ember, Card.Golem);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 1, 1)); // Fire Spit: burning for two turns
        Assert.True(b.Unit(1).Has("burned"));
        int ticked = 0;
        for (int turn = 0; turn < 3; turn++)
        {
            ticked += b.BeginTurn().OfType<Damaged>().Count(d => d.Unit == 1);
            b.Apply(new TurnCommand(0, 0, 1));
        }

        Assert.Equal(2, ticked);
        Assert.False(b.Unit(1).Has("burned"));
    }
}
