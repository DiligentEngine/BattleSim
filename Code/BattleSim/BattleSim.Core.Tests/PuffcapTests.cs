using System.Linq;
using Xunit;

/// Puffcap's rules: Snooze Spores puts its target to sleep; when the sleeper's turn comes it does
/// nothing (the next fullest bar acts), the stun wears off, and it is a debuff Purify takes off.
public class PuffcapTests
{
    // Puffcap (0) against the Golem (1) and the Bat (2): the turns run until Puffcap's, the others
    // swatting Puffcap.
    // The actor's basic attack: Puffcap's on the Golem, the others' on Puffcap.
    private static TurnCommand Basic(Battle b) =>
        new TurnCommand(b.Actor, System.Array.FindIndex(b.Unit(b.Actor).Card.Skills, s => s.IsBasic), b.Actor == 0 ? 1 : 0);

    private static Battle UntilPuffcap()
    {
        Battle b = new Battle([(0, 0, Card.Puffcap), (1, 0, Card.Golem), (1, 1, Card.Bat)], 1);
        for (int guard = 0; guard < 20; guard++)
        {
            b.BeginTurn();
            if (b.Actor == 0)
            {
                return b;
            }

            b.Apply(new TurnCommand(b.Actor, b.Actor == 1 ? 1 : 0, 0));     // the Golem's Rock Throw, the Bat's Swoop
        }

        throw new System.InvalidOperationException("Puffcap never acted");
    }

    [Fact]
    public void ASleeperLosesItsNextTurn()
    {
        Battle b = UntilPuffcap();
        var used = b.Apply(new TurnCommand(0, 1, 2));                       // Snooze Spores on the Bat
        Assert.True(b.Unit(2).Stunned);
        Assert.Contains(used, e => e is EffectApplied a && a.Unit == 2 && a.Effect.Id == "asleep");

        bool skipped = false;
        for (int guard = 0; (guard < 10) && !skipped; guard++)
        {
            var begun = b.BeginTurn();
            skipped = begun.Any(e => e is TurnSkipped s && s.Unit == 2);
            Assert.NotEqual(2, b.Actor);                                     // it never acts while asleep
            if (skipped)
            {
                Assert.Contains(begun, e => e is EffectDropped d && d.Unit == 2 && d.Effect.Id == "asleep");
                Assert.False(b.Unit(2).Stunned);
                Assert.True(b.Actor >= 0);                                   // someone else acts at once
                break;
            }

            b.Apply(Basic(b));
        }

        Assert.True(skipped);
    }

    [Fact]
    public void TheBatActsAgainAfterItsSleep()
    {
        Battle b = UntilPuffcap();
        b.Apply(new TurnCommand(0, 1, 2));
        int batTurns = 0;
        for (int guard = 0; (guard < 12) && !b.IsOver; guard++)
        {
            b.BeginTurn();
            if (b.IsOver)
            {
                break;
            }

            if (b.Actor == 2)
            {
                batTurns++;
            }

            b.Apply(Basic(b));
        }

        Assert.True(batTurns > 0);
    }

    [Fact]
    public void SleepIsADebuffPurifyTakesOff()
    {
        Assert.True(Effects.Asleep.IsDebuff);
        Assert.Contains(Card.Wisp.Skills[2].Actions, a => a.Kind == ActionKind.Cleanse);
    }
}
