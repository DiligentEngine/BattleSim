using System.Linq;
using Xunit;

public class CooldownTests
{
    private static readonly Card Dummy = TestBattles.Make("Dummy", 300, 1, 0, 1, TestBattles.Hit(1));

    private static Card User(int cooldown) => TestBattles.Make("User", 100, 10, 0, 50,
        TestBattles.Hit(1), new Skill("Big", "", SkillTarget.SingleEnemy, 3.0f, 0, cooldown));

    [Fact]
    public void EveryCardHasABasicAttack()
    {
        Assert.All(Card.Roster, c => Assert.Contains(c.Skills, s => s.IsBasic && (s.Target != SkillTarget.Self)));
    }

    [Fact]
    public void EverySkillStartsReady()
    {
        Battle b = new Battle(TestBattles.Scene, 1);
        Assert.All(b.Units, u => Assert.All(Enumerable.Range(0, u.Card.Skills.Length), i => Assert.True(u.IsReady(i))));
    }

    [Theory]
    [InlineData(1)]
    [InlineData(2)]
    [InlineData(3)]
    [InlineData(4)]
    public void ASkillIsReadyEveryCooldownOfItsUsersTurns(int cooldown)
    {
        Battle b = new Battle([(0, 0, User(cooldown)), (1, 0, Dummy)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 1, 1));
        for (int turn = 1; turn <= cooldown; turn++)
        {
            TestBattles.TurnOf(b, 0, x => new TurnCommand(x.Actor, 0, 0));
            bool ready = turn == cooldown;
            Assert.Equal(ready, b.Unit(0).IsReady(1));
            Assert.Equal(ready, b.Check(new TurnCommand(0, 1, 1)) == null);
            b.Apply(new TurnCommand(0, 0, 1));
        }
    }

    [Fact]
    public void ABasicAttackIsAlwaysReady()
    {
        Battle b = new Battle([(0, 0, User(3)), (1, 0, Dummy)], 1);
        for (int i = 0; i < 5; i++)
        {
            TestBattles.TurnOf(b, 0, x => new TurnCommand(x.Actor, 0, 0));
            Assert.Null(b.Check(new TurnCommand(0, 0, 1)));
            b.Apply(new TurnCommand(0, 0, 1));
        }
    }

    [Fact]
    public void OnlyItsUsersTurnsCountItDown()
    {
        Card fastDummy = TestBattles.Make("Dummy", 300, 1, 0, 200, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, User(2)), (1, 0, fastDummy)], 1);
        TestBattles.TurnOf(b, 0, x => new TurnCommand(x.Actor, 0, 0));
        b.Apply(new TurnCommand(0, 1, 1));
        for (int i = 0; i < 3; i++)
        {
            b.BeginTurn();
            if (b.Actor == 0)
            {
                break;
            }

            Assert.Equal(2, b.Unit(0).CooldownLeft(1)); // the enemy's turns go by
            b.Apply(new TurnCommand(b.Actor, 0, 0));
        }
    }

    [Fact]
    public void TheAiUsesOnlyReadySkillsAndFallsBackOnTheBasicAttack()
    {
        for (ulong seed = 1; seed <= 50; seed++)
        {
            Battle b = new Battle([(0, 0, User(3)), (1, 0, Dummy)], seed);
            BattleRng ai = new BattleRng(seed);
            b.BeginTurn();
            b.Apply(new TurnCommand(0, 1, 1));
            TestBattles.TurnOf(b, 0, x => new TurnCommand(x.Actor, 0, 0));
            Assert.Equal(0, BattleAi.Choose(b, ai).Skill);
            Assert.Equal(0, BattleAi.Choose(b, ai, forcedSkill: 1).Skill); // forced, but cooling down
        }
    }
}
