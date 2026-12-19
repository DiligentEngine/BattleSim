using System.Linq;
using Xunit;

/// Glimmer's rules: Hasten fills the turn bars of the caster's other allies (by a share of a
/// round's growth, so the faster gain more) and they act sooner; Blessing raises every ally's
/// attack, the caster's too.
public class HasteTests
{
    private static Skill Haste(float share) => new Skill("Haste", "", SkillTarget.Self,
        [new SkillAction(ActionKind.Hasten, ActionTarget.OtherAllies, share, ActionScale.Flat)], 0);

    [Fact]
    public void HasteFillsTheOtherAlliesBarsNotTheCasters()
    {
        Card caster = TestBattles.Make("Caster", 200, 10, 0, 90, Haste(0.5f));
        Card friend = TestBattles.Make("Friend", 200, 10, 0, 40, TestBattles.Hit(0.0f));
        Card foe = TestBattles.Make("Foe", 200, 10, 0, 50, TestBattles.Hit(0.0f));
        Battle b = new Battle([(0, 0, caster), (0, 1, friend), (1, 0, foe)], 1);
        b.BeginTurn();
        Assert.Equal(0, b.Actor);
        int before = b.Unit(1).TurnBar;
        var events = b.Apply(new TurnCommand(0, 0, 0));
        TurnBarRaised raised = events.OfType<TurnBarRaised>().Single();
        Assert.Equal(1, raised.Unit);
        Assert.Equal(40, raised.Amount);              // half of 2 x 40
        Assert.Equal(before + 40, b.Unit(1).TurnBar);
        Assert.Equal(0, b.Unit(0).TurnBar);           // the caster's own empties as its turn ends
    }

    [Fact]
    public void AHastenedAllyActsBeforeTheFoeItWouldHaveFollowed()
    {
        // Without haste the foe (speed 50) acts before the friend (speed 40) after the caster.
        Card caster = TestBattles.Make("Caster", 200, 10, 0, 90, Haste(1.0f), TestBattles.Hit(0.0f));
        Card friend = TestBattles.Make("Friend", 200, 10, 0, 40, TestBattles.Hit(0.0f));
        Card foe = TestBattles.Make("Foe", 200, 10, 0, 50, TestBattles.Hit(0.0f));
        int NextAfterCaster(int skill)
        {
            Battle b = new Battle([(0, 0, caster), (0, 1, friend), (1, 0, foe)], 1);
            b.BeginTurn();
            b.Apply(new TurnCommand(0, skill, skill == 0 ? 0 : 2));
            b.BeginTurn();
            return b.Actor;
        }

        Assert.Equal(2, NextAfterCaster(1));
        Assert.Equal(1, NextAfterCaster(0));
    }

    [Fact]
    public void BlessingRaisesEveryAllysAttack()
    {
        Battle b = new Battle([(0, 0, Card.Glimmer), (0, 1, Card.Pip), (1, 0, Card.Golem)], 1);
        for (int guard = 0; (guard < 10) && (b.Actor != 0); guard++)
        {
            b.BeginTurn();
            if (b.Actor != 0)
            {
                b.Apply(new TurnCommand(b.Actor, 0, b.Actor == 2 ? 0 : 2));
            }
        }

        b.Apply(new TurnCommand(0, 1, 0));
        Assert.Equal(Card.Glimmer.Attack + 13, b.Unit(0).Attack);
        Assert.Equal(Card.Pip.Attack + 13, b.Unit(1).Attack);
        Assert.Equal(Card.Golem.Attack, b.Unit(2).Attack);
    }
}
