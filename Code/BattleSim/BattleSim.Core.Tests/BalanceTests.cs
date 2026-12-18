using System.Collections.Generic;
using System.Linq;
using Xunit;

/// The roster's balance, from the simulator: every 3-card team of the roster (repeats allowed)
/// against every other, the AI on both sides. A card's win rate is the share of its battles its
/// side won. These are the bounds the numbers in Cards.cs were tuned to; a change to a card that
/// breaks them is a balance change to make on purpose.
public class BalanceTests
{
    private static readonly (Dictionary<string, double> WinRate, double AverageTurns, double QuickShare) Result = Simulate();

    private static (Dictionary<string, double>, double, double) Simulate()
    {
        Card[] roster = Card.Roster;
        List<Card[]> teams = [];
        for (int a = 0; a < roster.Length; a++)
        {
            for (int b = a; b < roster.Length; b++)
            {
                for (int c = b; c < roster.Length; c++)
                {
                    teams.Add([roster[a], roster[b], roster[c]]);
                }
            }
        }

        Dictionary<string, double> wins = roster.ToDictionary(c => c.Name, _ => 0.0);
        Dictionary<string, double> games = roster.ToDictionary(c => c.Name, _ => 0.0);
        long turns = 0;
        int battles = 0;
        int quick = 0;
        ulong seed = 1;
        foreach (Card[] t0 in teams)
        {
            foreach (Card[] t1 in teams)
            {
                var lineup = t0.Select((c, i) => (0, i, c)).Concat(t1.Select((c, i) => (1, i, c)));
                (Battle b, _) = TestBattles.Play(lineup, seed++);
                turns += b.Turns;
                battles++;
                quick += (b.Turns <= 6) ? 1 : 0;
                foreach (BattleUnit u in b.Units)
                {
                    games[u.Card.Name]++;
                    wins[u.Card.Name] += (u.Team == b.Winner) ? 1 : 0;
                }
            }
        }

        return (roster.ToDictionary(c => c.Name, c => wins[c.Name] / games[c.Name]),
            (double)turns / battles, (double)quick / battles);
    }

    public static IEnumerable<object[]> Cards() => Card.Roster.Select(c => new object[] { c.Name });

    [Theory]
    [MemberData(nameof(Cards))]
    public void NoCardWinsMuchMoreOrLessThanHalf(string card)
    {
        Assert.InRange(Result.WinRate[card], 0.42, 0.58);
    }

    [Fact]
    public void BattlesLastLongEnoughToPlay()
    {
        // Long enough for cooldowns and guards to matter, short enough to play through. A tank and a
        // healer (Bramble, Fennel) stretch battles, so the ceiling is 36 (it was 32 before them).
        Assert.InRange(Result.AverageTurns, 15.0, 36.0);
        Assert.True(Result.QuickShare < 0.02, "battles over within six turns: " + Result.QuickShare);
    }
}
