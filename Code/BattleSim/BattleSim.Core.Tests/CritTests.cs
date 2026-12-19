using System.Linq;
using Xunit;

public class CritTests
{
    private static Damaged FirstHit(Card hitter, Card target, ulong seed)
    {
        Battle b = new Battle([(0, 0, hitter), (1, 0, target)], seed);
        b.BeginTurn();
        return b.Apply(new TurnCommand(0, 0, 1)).OfType<Damaged>().Single();
    }

    [Fact]
    public void AnAttacksHitIsSometimesCriticalForHalfAgainBeforeDefense()
    {
        Card hitter = TestBattles.Make("Hitter", 100, 50, 0, 50, TestBattles.Hit(2.0f));
        Card target = TestBattles.Make("Target", 900, 1, 20, 1, TestBattles.Hit(1));
        const int Tries = 2000;
        int crits = 0;
        for (ulong seed = 1; seed <= Tries; seed++)
        {
            Damaged d = FirstHit(hitter, target, seed);
            Assert.Equal(d.Crit ? 130 : 80, d.Amount); // 100 (150 critical) less 20
            crits += d.Crit ? 1 : 0;
        }

        float share = (float)crits / Tries;
        Assert.InRange(share, BattleGlobals.CritChance - 0.03f, BattleGlobals.CritChance + 0.03f);
    }

    [Fact]
    public void AHitByAShareOfMaxHpIsNeverCritical()
    {
        Skill share = new Skill("Share", "", SkillTarget.SingleEnemy,
            [new SkillAction(ActionKind.Damage, ActionTarget.Aimed, 0.2f, ActionScale.TargetMaxHp)], 0);
        Card hitter = TestBattles.Make("Hitter", 100, 50, 0, 50, share);
        Card target = TestBattles.Make("Target", 500, 1, 0, 1, TestBattles.Hit(1));
        for (ulong seed = 1; seed <= 300; seed++)
        {
            Damaged d = FirstHit(hitter, target, seed);
            Assert.False(d.Crit);
            Assert.Equal(100, d.Amount);
        }
    }

    [Fact]
    public void TheSameSeedCritsTheSameHits()
    {
        var a = TestBattles.Play(TestBattles.Scene, 777);
        var b = TestBattles.Play(TestBattles.Scene, 777);
        Assert.Equal(a.Log, b.Log);
        Assert.Equal(a.Battle.Fingerprint(), b.Battle.Fingerprint());
    }
}
