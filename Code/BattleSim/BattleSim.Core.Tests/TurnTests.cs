using System.Linq;
using Xunit;

public class TurnTests
{
    [Fact]
    public void UnitsAreNumberedBySideThenRow()
    {
        Battle b = new Battle(TestBattles.Scene.Reverse(), 1);
        Assert.Equal(new[] { 0, 0, 0, 1, 1, 1 }, b.Units.Select(u => u.Team));
        Assert.Equal(new[] { 0, 1, 2, 0, 1, 2 }, b.Units.Select(u => u.Slot));
        Assert.Equal(new[] { 0, 1, 2, 3, 4, 5 }, b.Units.Select(u => u.Id));
        Assert.Equal("Golem", b.Unit(3).Card.Name);
    }

    [Fact]
    public void TheFullestBarActsAndTiesGoToTheFirstId()
    {
        // Speeds 10, 30, 30: the 30s tie on the first turn and the first of them (id 1) acts.
        Card slow = TestBattles.Make("Slow", 100, 10, 0, 10, TestBattles.Hit(1));
        Card fast = TestBattles.Make("Fast", 100, 10, 0, 30, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, slow), (0, 1, fast), (1, 0, fast)], 1);
        Assert.Contains(new TurnStarted(1), b.BeginTurn());
        Assert.Equal(1, b.Actor);
        Assert.Equal(60, b.Unit(1).TurnBar);
        Assert.Equal(20, b.Unit(0).TurnBar);

        b.Apply(new TurnCommand(1, 0, 2));
        Assert.Equal(0, b.Unit(1).TurnBar);
        Assert.Equal(-1, b.Actor);

        b.BeginTurn();
        Assert.Equal(2, b.Actor); // 120 against the acted one's 60
    }

    [Fact]
    public void BeginTurnTwiceWithoutACommandDoesNothing()
    {
        Battle b = new Battle(TestBattles.Scene, 1);
        b.BeginTurn();
        int actor = b.Actor;
        int bar = b.Unit(actor).TurnBar;
        Assert.Empty(b.BeginTurn());
        Assert.Equal(actor, b.Actor);
        Assert.Equal(bar, b.Unit(actor).TurnBar);
    }

    [Fact]
    public void TheDeadGainNoBarAndNeverAct()
    {
        Card strong = TestBattles.Make("Strong", 100, 200, 0, 50, TestBattles.Hit(1));
        Card weak = TestBattles.Make("Weak", 10, 1, 0, 40, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, strong), (1, 0, weak), (1, 1, weak)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 0, 1));
        Assert.True(b.Unit(1).IsDead);
        int bar = b.Unit(1).TurnBar;
        for (int i = 0; i < 6 && !b.IsOver; i++)
        {
            b.BeginTurn();
            Assert.NotEqual(1, b.Actor);
            b.Apply(new TurnCommand(b.Actor, 0, (b.Actor == 0) ? 2 : 0));
        }

        Assert.Equal(bar, b.Unit(1).TurnBar);
    }
}
