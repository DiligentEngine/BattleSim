using System.Linq;
using System.Threading.Tasks;
using BattleSim.Server;
using Xunit;

namespace BattleSim.Server.Tests;

public sealed class DraftServerTests
{
    private static async Task<BattleServer> StartAsync(float draftSeconds = 5.0f)
    {
        BattleServer server = new BattleServer(0, draftSeconds: draftSeconds, draftPause: 0.0f);
        server.Start();
        await Task.Yield();
        return server;
    }

    /// The next draft message whose step is `step` and kind `kind` (skipping repeats).
    private static async Task<NetMessage> DraftAtAsync(TestClient c, int step, string kind)
    {
        while (true)
        {
            NetMessage m = await c.ExpectAsync("draft");
            if ((m.Step == step) && (m.Kind == kind))
            {
                return m;
            }
        }
    }

    [Fact]
    public async Task TwoPlayersDraftInTurnAndTheirBansShowOnlyOnceBothHaveBanned()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient a = await TestClient.ConnectAsync(server.Port);
        await using TestClient b = await TestClient.ConnectAsync(server.Port);
        await a.JoinAsync("Ann", false);
        _ = await a.ExpectAsync("waiting");
        await b.JoinAsync("Bea", false);

        NetMessage first = await a.ExpectAsync("draft");
        _ = await b.ExpectAsync("draft");
        Assert.Equal((0, "pick"), (first.Step, first.Kind));
        TestClient[] by = [a, b];
        string[] cards = ["Pip", "Golem", "Bat", "Slime", "Fennel", "Bramble", "Ripple", "Ember"];
        int[] sides = [first.Turn, 1 - first.Turn, 1 - first.Turn, first.Turn, first.Turn, 1 - first.Turn, 1 - first.Turn, first.Turn];
        for (int step = 0; step < 8; step++)
        {
            TestClient actor = by[sides[step]];
            TestClient other = by[1 - sides[step]];
            if (step > 0)
            {
                Assert.Equal(sides[step], (await DraftAtAsync(actor, step, "pick")).Turn);
                _ = await DraftAtAsync(other, step, "pick");
            }

            if (step == 1)
            {
                // Out of turn, and a unit already taken: refused, nothing changes.
                await other.SendAsync(new NetMessage { Type = "pick", Card = "Wisp" });
                Assert.Equal("not your turn to draft", (await other.ExpectAsync("error")).Text);
                await actor.SendAsync(new NetMessage { Type = "pick", Card = "Pip" });
                Assert.Equal("that unit is taken", (await actor.ExpectAsync("error")).Text);
            }

            await actor.SendAsync(new NetMessage { Type = "pick", Card = cards[step] });
        }

        NetMessage banA = await DraftAtAsync(a, 8, "ban");
        _ = await DraftAtAsync(b, 8, "ban");
        Assert.Equal(-1, banA.Turn);
        Assert.Equal(4, banA.Picks![0].Count);
        Assert.Equal(4, banA.Picks[1].Count);
        await a.SendAsync(new NetMessage { Type = "ban", Card = banA.Picks[1][0] });
        NetMessage seen = await a.ExpectAsync("draft");
        Assert.Equal(banA.Picks[1][0], seen.Bans![0]);
        NetMessage hidden = await b.ExpectAsync("draft");
        Assert.Null(hidden.Bans![0]); // A's ban is A's secret until B has banned
        await b.SendAsync(new NetMessage { Type = "ban", Card = banA.Picks[0][1] });

        NetMessage doneA = await DraftAtAsync(a, 9, "done");
        NetMessage doneB = await DraftAtAsync(b, 9, "done");
        Assert.Equal(doneA.Bans, doneB.Bans);
        Assert.Equal([banA.Picks[1][0], banA.Picks[0][1]], doneA.Bans!);

        NetMessage start = await a.ExpectAsync("start");
        _ = await b.ExpectAsync("start");
        Assert.Equal(banA.Picks[0].Where(c => c != banA.Picks[0][1]), start.Units!.Where(u => u.Team == 0).Select(u => u.Card));
        Assert.Equal(banA.Picks[1].Skip(1), start.Units!.Where(u => u.Team == 1).Select(u => u.Card));
    }

    [Fact]
    public async Task APlayerWhoseTimeRunsOutHasTheAiDraftForThem()
    {
        await using BattleServer server = await StartAsync(draftSeconds: 0.3f);
        await using TestClient me = await TestClient.ConnectAsync(server.Port);
        await me.JoinAsync("Idle", true);
        NetMessage m;
        do
        {
            m = await me.ExpectAsync("draft"); // never answered
        }
        while (m.Kind != "done");

        Assert.Equal(4, m.Picks![0].Count);
        Assert.Equal(4, m.Picks[1].Count);
        Assert.NotNull(m.Bans![0]);
        Assert.NotNull(m.Bans[1]);
        NetMessage start = await me.ExpectAsync("start");
        Assert.Equal(6, start.Units!.Count);
    }

    [Fact]
    public async Task APlayerWhoLeavesDuringTheDraftLoses()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient a = await TestClient.ConnectAsync(server.Port);
        TestClient b = await TestClient.ConnectAsync(server.Port);
        await a.JoinAsync("Stay", false);
        _ = await a.ExpectAsync("waiting");
        await b.JoinAsync("Go", false);
        _ = await a.ExpectAsync("draft");
        await b.DisposeAsync();
        NetMessage over;
        do
        {
            over = (await a.ReceiveAsync())!;
        }
        while (over.Type == "draft");

        Assert.Equal("over", over.Type);
        Assert.Equal(("opponent left", 0), (over.Reason, over.Winner));
    }
}
