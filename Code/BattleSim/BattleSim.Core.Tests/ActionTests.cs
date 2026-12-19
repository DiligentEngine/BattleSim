using System.Linq;
using Xunit;

/// Skills as lists of actions: the rows a skill is written as.
public class ActionTests
{
    private static readonly Card Target = TestBattles.Make("Target", 300, 1, 0, 1, TestBattles.Hit(1));

    private static Battle With(Skill skill, out int enemy, int targets = 1)
    {
        Card user = TestBattles.Make("User", 200, 50, 0, 50, skill);
        var lineup = new (int, int, Card)[targets + 1];
        lineup[0] = (0, 0, user);
        for (int i = 0; i < targets; i++)
        {
            lineup[i + 1] = (1, i, Target);
        }

        Battle b = new Battle(lineup, 11);
        b.BeginTurn();
        enemy = 1;
        return b;
    }

    [Fact]
    public void ABiteThatHealsATenthOfWhatItDealt()
    {
        // The old GameOfCards' Bite: a hit, then a heal on the caster scaled by the damage dealt.
        Skill bite = new Skill("Bite", "", SkillTarget.SingleEnemy,
            [SkillAction.Hit(2.0f), new SkillAction(ActionKind.Heal, ActionTarget.Caster, 0.1f, ActionScale.DamageDealt)], 0);
        Card user = TestBattles.Make("User", 200, 50, 0, 50, bite);
        Card hitter = TestBattles.Make("Hitter", 300, 60, 0, 60, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, user), (1, 0, hitter)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(1, 0, 0)); // the user 60 down
        b.BeginTurn();
        var events = b.Apply(new TurnCommand(0, 0, 1));
        Assert.Equal(100, events.OfType<Damaged>().Single().Amount);
        Healed h = events.OfType<Healed>().Single();
        Assert.Equal(0, h.Unit);
        Assert.Equal(10, h.Amount);
        Assert.Equal(150, h.HpAfter);
    }

    [Fact]
    public void AHealOnAFullUnitHealsNothing()
    {
        Skill bite = new Skill("Bite", "", SkillTarget.SingleEnemy,
            [SkillAction.Hit(2.0f), new SkillAction(ActionKind.Heal, ActionTarget.Caster, 0.1f, ActionScale.DamageDealt)], 0);
        Battle b = With(bite, out int enemy);
        Assert.Equal(0, b.Apply(new TurnCommand(0, 0, enemy)).OfType<Healed>().Single().Amount);
    }

    [Fact]
    public void AHealNeverPassesMaxHp()
    {
        Skill mend = new Skill("Mend", "", SkillTarget.Self,
            [new SkillAction(ActionKind.Heal, ActionTarget.Caster, 0.5f, ActionScale.CasterMaxHp)], 0);
        Card hitter = TestBattles.Make("Hitter", 300, 60, 0, 60, TestBattles.Hit(1));
        Card user = TestBattles.Make("User", 200, 50, 0, 50, mend);
        Battle b = new Battle([(0, 0, user), (1, 0, hitter)], 1);
        b.BeginTurn();
        Assert.Equal(1, b.Actor);
        b.Apply(new TurnCommand(1, 0, 0)); // 60 off
        b.BeginTurn();
        Assert.Equal(0, b.Actor);
        Healed h = b.Apply(new TurnCommand(0, 0, 0)).OfType<Healed>().Single();
        Assert.Equal(60, h.Amount);
        Assert.Equal(200, h.HpAfter);
    }

    [Fact]
    public void AHitWithNoChanceNeverLandsAndTheSkillStillCounts()
    {
        Skill miss = new Skill("Miss", "", SkillTarget.SingleEnemy,
            [new SkillAction(ActionKind.Damage, ActionTarget.Aimed, 1.0f, Chance: 0.0f)], 0);
        Battle b = With(miss, out int enemy);
        var events = b.Apply(new TurnCommand(0, 0, enemy));
        Assert.Empty(events.OfType<Damaged>());
        Assert.Empty(events.OfType<SkillUsed>().Single().Targets);
        Assert.Equal(1, b.Turns);
    }

    [Fact]
    public void TwoToFiveHitsFromRowsOfChances()
    {
        SkillAction always = SkillAction.Hit(0.5f);
        SkillAction maybe = new SkillAction(ActionKind.Damage, ActionTarget.Aimed, 0.5f, Chance: 0.3f);
        Skill swipes = new Skill("Fury Swipes", "", SkillTarget.SingleEnemy, [always, always, maybe, maybe, maybe], 0);
        int[] counts = new int[6];
        for (ulong seed = 1; seed <= 300; seed++)
        {
            Card user = TestBattles.Make("User", 200, 50, 0, 50, swipes);
            Battle b = new Battle([(0, 0, user), (1, 0, Target)], seed);
            b.BeginTurn();
            counts[b.Apply(new TurnCommand(0, 0, 1)).OfType<Damaged>().Count()]++;
        }

        Assert.Equal(0, counts[0] + counts[1]);
        Assert.True(counts[2] > 0 && counts[3] > 0 && counts[4] > 0);
    }

    [Fact]
    public void ARandomEnemyIsALivingEnemyAndTheSameForTheSameSeed()
    {
        Skill pot = new Skill("Pot Shot", "", SkillTarget.SingleEnemy, [SkillAction.Hit(1.0f, ActionTarget.RandomEnemy)], 0);
        int First(ulong seed)
        {
            Card user = TestBattles.Make("User", 200, 50, 0, 50, pot);
            Battle b = new Battle([(0, 0, user), (1, 0, Target), (1, 1, Target), (1, 2, Target)], seed);
            b.BeginTurn();
            return b.Apply(new TurnCommand(0, 0, 1)).OfType<Damaged>().Single().Unit;
        }

        Assert.Equal(First(77), First(77));
        Assert.True(Enumerable.Range(1, 40).Select(s => First((ulong)s)).Distinct().Count() == 3);
    }

    [Fact]
    public void AnEffectOnAllAlliesReachesEachLivingAlly()
    {
        StatusEffect rally = new StatusEffect("rally", "Rally", Stat.Attack, 10, 1);
        Skill shout = new Skill("Shout", "", SkillTarget.Self, [SkillAction.Apply(rally, ActionTarget.AllAllies)], 0);
        Card user = TestBattles.Make("User", 200, 50, 0, 50, shout);
        Card ally = TestBattles.Make("Ally", 100, 30, 0, 1, TestBattles.Hit(1));
        Battle b = new Battle([(0, 0, user), (0, 1, ally), (1, 0, Target)], 1);
        b.BeginTurn();
        var events = b.Apply(new TurnCommand(0, 0, 0));
        Assert.Equal(new[] { 0, 1 }, events.OfType<EffectApplied>().Select(e => e.Unit));
        Assert.Equal(40, b.Unit(1).Attack);
    }

    [Fact]
    public void ADebuffLowersAStatButNotBelowItsFloor()
    {
        StatusEffect crack = new StatusEffect("crack", "Cracked", Stat.Defense, -100, 2);
        Skill shatter = new Skill("Shatter", "", SkillTarget.SingleEnemy, [SkillAction.Apply(crack, ActionTarget.Aimed)], 0);
        Card armoured = TestBattles.Make("Armoured", 100, 1, 40, 1, TestBattles.Hit(1));
        Card user = TestBattles.Make("User", 200, 50, 0, 50, shatter);
        Battle b = new Battle([(0, 0, user), (1, 0, armoured)], 1);
        b.BeginTurn();
        b.Apply(new TurnCommand(0, 0, 1));
        Assert.True(crack.IsDebuff);
        Assert.Equal(0, b.Unit(1).Defense);
    }
}
