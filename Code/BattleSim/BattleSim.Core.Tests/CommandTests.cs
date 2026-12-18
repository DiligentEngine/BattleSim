using System;
using Xunit;

public class CommandTests
{
    private static Battle Started(out int actor)
    {
        Battle b = new Battle(TestBattles.Scene, 5);
        b.BeginTurn();
        actor = b.Actor;
        return b;
    }

    [Fact]
    public void OnlyTheActorMayPlay()
    {
        Battle b = Started(out int actor);
        int other = (actor + 1) % 6;
        Assert.NotNull(b.Check(new TurnCommand(other, 0, 3)));
        Assert.Throws<InvalidOperationException>(() => b.Apply(new TurnCommand(other, 0, 3)));
    }

    [Fact]
    public void NothingMayBePlayedBetweenTurns()
    {
        Battle b = new Battle(TestBattles.Scene, 5);
        Assert.NotNull(b.Check(new TurnCommand(0, 0, 3)));
    }

    [Fact]
    public void ASkillItHasNotIsRefused()
    {
        Battle b = Started(out int actor);
        int enemy = (actor < 3) ? 3 : 0;
        Assert.NotNull(b.Check(new TurnCommand(actor, -1, enemy)));
        Assert.NotNull(b.Check(new TurnCommand(actor, b.Unit(actor).Card.Skills.Length, enemy)));
        Assert.NotNull(b.Check(new TurnCommand(actor, 0, 99)));
    }

    [Fact]
    public void AnAttackMayNotBeAimedAtAnAllyOrItself()
    {
        Battle b = Started(out int actor);
        int ally = (actor < 3) ? ((actor + 1) % 3) : 3 + ((actor - 2) % 3);
        Assert.NotNull(b.Check(new TurnCommand(actor, 0, ally)));
        Assert.NotNull(b.Check(new TurnCommand(actor, 0, actor)));
        Assert.Null(b.Check(new TurnCommand(actor, 0, (actor < 3) ? 4 : 1)));
    }

    [Fact]
    public void AGuardIsAimedOnlyAtItsUser()
    {
        Card golem = Card.Golem;
        Card target = TestBattles.Make("Target", 100, 10, 0, 1, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, golem), (1, 0, target)], 1);
        b.BeginTurn();
        Assert.Equal(0, b.Actor);
        Assert.NotNull(b.Check(new TurnCommand(0, 2, 1)));
        Assert.Null(b.Check(new TurnCommand(0, 2, 0)));
    }

    [Fact]
    public void TheDeadCannotBeTargeted()
    {
        Card strong = TestBattles.Make("Strong", 100, 200, 0, 50, TestBattles.Hit(1));
        Card weak = TestBattles.Make("Weak", 10, 1, 0, 1, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, strong), (1, 0, weak), (1, 1, weak)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 0, 1));
        TestBattles.TurnOf(b, 0, x => new TurnCommand(x.Actor, 0, 0));
        Assert.NotNull(b.Check(new TurnCommand(0, 0, 1)));
    }

    [Fact]
    public void NothingIsPlayedOnceItIsOver()
    {
        Card strong = TestBattles.Make("Strong", 100, 200, 0, 50, TestBattles.Hit(1));
        Card weak = TestBattles.Make("Weak", 10, 1, 0, 1, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, strong), (1, 0, weak)], 1);
        b.BeginTurn();
        Assert.Contains(new BattleOver(0), b.Apply(new TurnCommand(0, 0, 1)));
        Assert.True(b.IsOver);
        Assert.Equal(0, b.Winner);
        Assert.Empty(b.BeginTurn());
        Assert.NotNull(b.Check(new TurnCommand(0, 0, 1)));
    }

    [Fact]
    public void ARefusedCommandChangesNothing()
    {
        Battle b = Started(out int actor);
        int hp = b.Unit(3).Hp;
        _ = Assert.Throws<InvalidOperationException>(() => b.Apply(new TurnCommand(actor, 0, actor)));
        Assert.Equal(hp, b.Unit(3).Hp);
        Assert.Empty(b.Commands);
        Assert.Equal(actor, b.Actor);
    }
}
