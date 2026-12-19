using System.Linq;
using Xunit;

public class DraftTests
{
    /// Plays the whole draft with the AI on both sides.
    private static Draft Drafted(int first, ulong seed)
    {
        Draft d = new Draft(first);
        BattleRng rng = new BattleRng(seed);
        while (!d.IsDone)
        {
            for (int side = 0; side < 2; side++)
            {
                if (d.Waits(side))
                {
                    d.Apply(side, d.Current.Kind, DraftAi.Choose(d, side, rng));
                }
            }
        }

        return d;
    }

    [Theory]
    [InlineData(0)]
    [InlineData(1)]
    public void PicksSnakeOneTwoTwoTwoOneThenBothBan(int first)
    {
        Draft d = new Draft(first);
        int a = first;
        int b = 1 - first;
        Assert.Equal([a, b, b, a, a, b, b, a, -1], d.Steps.Select(s => s.Side));
        Assert.All(d.Steps.Take(8), s => Assert.Equal(DraftKind.Pick, s.Kind));
        Assert.Equal(DraftKind.Ban, d.Steps[8].Kind);
    }

    [Fact]
    public void OnlyTheSideWhoseTurnItIsPicksAndNoUnitTwice()
    {
        Draft d = new Draft(0);
        Assert.Equal("not your turn to draft", d.Check(1, DraftKind.Pick, "Pip"));
        Assert.Equal("it is a pick now", d.Check(0, DraftKind.Ban, "Pip"));
        Assert.Equal("no such unit", d.Check(0, DraftKind.Pick, "Dragon"));
        d.Apply(0, DraftKind.Pick, "Pip");
        Assert.Equal("that unit is taken", d.Check(1, DraftKind.Pick, "Pip"));
        Assert.Null(d.Check(1, DraftKind.Pick, "Golem"));
    }

    [Fact]
    public void EachBansOneOfTheOthersPicksAndTheTeamIsTheRestInPickOrder()
    {
        Draft d = new Draft(0);
        string[] order = ["Pip", "Golem", "Bat", "Slime", "Fennel", "Bramble", "Ripple", "Ember"];
        for (int i = 0; i < order.Length; i++)
        {
            d.Apply(d.Current.Side, DraftKind.Pick, order[i]);
        }

        Assert.Equal(["Pip", "Slime", "Fennel", "Ember"], d.PicksOf(0));
        Assert.Equal(["Golem", "Bat", "Bramble", "Ripple"], d.PicksOf(1));
        Assert.True(d.Waits(0) && d.Waits(1));
        Assert.Equal("ban one of your opponent's picks", d.Check(0, DraftKind.Ban, "Pip"));
        d.Apply(1, DraftKind.Ban, "Slime");
        Assert.False(d.Waits(1));
        Assert.Equal("not your turn to draft", d.Check(1, DraftKind.Ban, "Pip"));
        Assert.False(d.IsDone); // a ban is hidden until both have banned
        d.Apply(0, DraftKind.Ban, "Golem");
        Assert.True(d.IsDone);
        Assert.Equal(["Pip", "Fennel", "Ember"], d.TeamOf(0));
        Assert.Equal(["Bat", "Bramble", "Ripple"], d.TeamOf(1));
    }

    [Fact]
    public void TheAiDraftsALegalTeamOfThreeEachTime()
    {
        for (ulong seed = 1; seed <= 200; seed++)
        {
            Draft d = Drafted((int)(seed % 2), seed);
            Assert.Equal(Draft.TeamSize, d.TeamOf(0).Count);
            Assert.Equal(Draft.TeamSize, d.TeamOf(1).Count);
            Assert.Empty(d.PicksOf(0).Intersect(d.PicksOf(1)));
            Assert.Contains(d.BanBy(0), d.PicksOf(1));
            Assert.Contains(d.BanBy(1), d.PicksOf(0));
        }
    }

    [Fact]
    public void TheAiDraftsDifferAndADraftedTeamPlaysABattle()
    {
        int distinct = Enumerable.Range(1, 40).Select(s => string.Join(",", Drafted(0, (ulong)s).TeamOf(0))).Distinct().Count();
        Assert.True(distinct > 5);
        Draft d = Drafted(1, 99);
        var lineup = Enumerable.Range(0, 2).SelectMany(side => d.TeamOf(side).Select((c, slot) => (side, slot, Card.Named(c))));
        var (battle, _) = TestBattles.Play(lineup, 5);
        Assert.True(battle.IsOver);
    }
}
