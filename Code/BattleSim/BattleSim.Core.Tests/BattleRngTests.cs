using Xunit;

public class BattleRngTests
{
    [Fact]
    public void ItIsSplitMix64TheSameEverywhere()
    {
        // SplitMix64's published first outputs for seed 0: a change to the generator changes every
        // battle's replay, so it is pinned.
        BattleRng rng = new BattleRng(0);
        Assert.Equal(0xE220A8397B1DCDAFUL, rng.NextULong());
        Assert.Equal(0x6E789E6AA1B965F4UL, rng.NextULong());
    }

    [Fact]
    public void TheSameSeedGivesTheSameSequenceAndTheStateRestoresIt()
    {
        BattleRng a = new BattleRng(42);
        BattleRng b = new BattleRng(42);
        for (int i = 0; i < 100; i++)
        {
            Assert.Equal(a.Next(1000), b.Next(1000));
        }

        ulong saved = a.State;
        int next = a.Next(1000);
        a.State = saved;
        Assert.Equal(next, a.Next(1000));
    }

    [Fact]
    public void NextStaysInRangeAndReachesEveryValue()
    {
        BattleRng rng = new BattleRng(7);
        bool[] seen = new bool[6];
        for (int i = 0; i < 600; i++)
        {
            int v = rng.Next(6);
            Assert.InRange(v, 0, 5);
            seen[v] = true;
        }

        Assert.All(seen, Assert.True);
        Assert.Equal(0, rng.Next(1));
        Assert.Equal(0, rng.Next(0));
    }

    [Fact]
    public void CertainRollsTakeNoNumberAndImpossibleOnesNeverComeUp()
    {
        BattleRng rng = new BattleRng(3);
        ulong before = rng.State;
        Assert.True(rng.Roll(1.0f));
        Assert.Equal(before, rng.State);
        for (int i = 0; i < 200; i++)
        {
            Assert.False(rng.Roll(0.0f));
        }

        int hits = 0;
        for (int i = 0; i < 10000; i++)
        {
            hits += rng.Roll(0.3f) ? 1 : 0;
        }

        Assert.InRange(hits, 2700, 3300);
    }
}
