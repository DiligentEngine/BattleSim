using System.Linq;
using Xunit;

public class AiAndReplayTests
{
    [Fact]
    public void TheAiPlaysOnlyCommandsTheBattleAccepts()
    {
        for (ulong seed = 1; seed <= 200; seed++)
        {
            Battle b = new Battle(TestBattles.Scene, seed);
            BattleRng ai = new BattleRng(seed);
            while (!b.IsOver)
            {
                b.BeginTurn();
                if (b.IsOver)
                {
                    break;
                }

                TurnCommand c = BattleAi.Choose(b, ai);
                Assert.Null(b.Check(c));
                b.Apply(c);
            }
        }
    }

    [Fact]
    public void TheAiDoesNotGuardWhenAlreadyGuarded()
    {
        Card dummy = TestBattles.Make("Dummy", 300, 1, 0, 1, TestBattles.Hit(1));
        for (ulong seed = 1; seed <= 100; seed++)
        {
            Battle b = new Battle([(0, 0, Card.Golem), (1, 0, dummy)], seed);
            b.BeginTurn();
            b.Apply(new TurnCommand(0, 2, 0));
            TestBattles.TurnOf(b, 0, x => new TurnCommand(x.Actor, 0, 0));
            Assert.True(b.Unit(0).Has("hardened"));
            Assert.NotEqual(2, BattleAi.Choose(b, new BattleRng(seed)).Skill);
        }
    }

    [Fact]
    public void AForcedSkillIsUsedAndAimedRightly()
    {
        Card slow = TestBattles.Make("Slow", 100, 10, 0, 1, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, Card.Golem), (1, 0, slow)], 1);
        b.BeginTurn();
        Assert.Equal(0, b.Actor);
        TurnCommand c = BattleAi.Choose(b, new BattleRng(1), forcedSkill: 2);
        Assert.Equal(new TurnCommand(0, 2, 0), c);
    }

    [Fact]
    public void EveryBattleEndsAndReplaysExactlyFromItsSeedAndCommands()
    {
        for (ulong seed = 1; seed <= 500; seed++)
        {
            var (battle, log) = TestBattles.Play(TestBattles.Scene, seed);
            Assert.True(battle.IsOver);
            Assert.Equal(battle.Turns, battle.Commands.Count);

            var (again, log2) = TestBattles.Play(TestBattles.Scene, seed, battle.Commands);
            Assert.Equal(log, log2);
            Assert.Equal(battle.Winner, again.Winner);
            Assert.Equal(battle.Units.Select(u => u.Hp), again.Units.Select(u => u.Hp));
        }
    }

    [Fact]
    public void DifferentSeedsGiveDifferentBattles()
    {
        int distinct = Enumerable.Range(1, 30)
            .Select(s => string.Join("|", TestBattles.Play(TestBattles.Scene, (ulong)s).Log))
            .Distinct().Count();
        Assert.True(distinct > 20);
    }

    [Fact]
    public void ABattlesOutcomeIsPinnedForItsSeed()
    {
        // A change to the rules, the cards or the generator changes this: update it on purpose.
        var (battle, log) = TestBattles.Play(TestBattles.Scene, 12345);
        Assert.Equal(0, battle.Winner);
        Assert.Equal(PinnedTurns, battle.Turns);
        Assert.Equal(PinnedEvents, log.Count);
    }

    private const int PinnedTurns = 40;
    private const int PinnedEvents = 165;
}
