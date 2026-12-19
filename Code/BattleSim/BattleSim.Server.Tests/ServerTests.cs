using System.Threading.Tasks;
using BattleSim.Server;
using Xunit;

namespace BattleSim.Server.Tests;

public sealed class ServerTests
{
    private static async Task<BattleServer> StartAsync(float turnSeconds = 20.0f, float showLimit = 30.0f)
    {
        BattleServer server = new BattleServer(0, turnSeconds, showLimit);
        server.Start();
        await Task.Yield();
        return server;
    }

    [Fact]
    public async Task APlayerPlaysAWholeBattleAgainstTheAi()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient me = await TestClient.ConnectAsync(server.Port);
        await me.JoinAsync("Robin", true, "Pip", "Fennel", "Bramble");
        NetMessage start = await me.ExpectAsync("start");
        Assert.Equal(0, start.Side);
        Assert.Equal("AI", start.Opponent);
        Assert.Equal(6, start.Units!.Count);
        Assert.Equal(["Pip", "Fennel", "Bramble"], start.Units.FindAll(u => u.Team == 0).ConvertAll(u => u.Card));
        me.Follow(start);

        NetMessage over = await me.PlayOutAsync();
        Assert.Equal("won", over.Reason);
        Assert.True(me.Battle!.IsOver);
        Assert.Equal(me.Battle.Winner, over.Winner);
    }

    [Fact]
    public async Task TwoPlayersAreMatchedAndSeeTheSameBattle()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient a = await TestClient.ConnectAsync(server.Port);
        await using TestClient b = await TestClient.ConnectAsync(server.Port);
        await a.JoinAsync("Ann", false, "Golem", "Wisp", "Ember");
        _ = await a.ExpectAsync("waiting");
        await b.JoinAsync("Bea", false, "Thistle", "Puffcap", "Glimmer");

        NetMessage startA = await a.ExpectAsync("start");
        NetMessage startB = await b.ExpectAsync("start");
        Assert.Equal((0, "Bea"), (startA.Side, startA.Opponent));
        Assert.Equal((1, "Ann"), (startB.Side, startB.Opponent));
        Assert.Equal(startA.Seed, startB.Seed);
        a.Follow(startA);
        b.Follow(startB);

        Task<NetMessage> overA = a.PlayOutAsync();
        Task<NetMessage> overB = b.PlayOutAsync();
        await Task.WhenAll(overA, overB);
        Assert.Equal(overA.Result.Winner, overB.Result.Winner);
        Assert.Equal(a.Battle!.Fingerprint(), b.Battle!.Fingerprint());
        Assert.Equal(a.Battle.Commands, b.Battle.Commands);
    }

    [Fact]
    public async Task AnIdlePlayersTurnsArePlayedForThemWhenTimeRunsOut()
    {
        await using BattleServer server = await StartAsync(turnSeconds: 0.05f);
        await using TestClient me = await TestClient.ConnectAsync(server.Port);
        await me.JoinAsync("Idle", true, "Slime", "Bat", "Ripple");
        int timedOut = 0;
        while (true)
        {
            NetMessage? m = await me.ReceiveAsync(30);
            Assert.NotNull(m);
            me.Follow(m);
            if (m.Type == "over")
            {
                break;
            }

            if (me.IsMine(m))
            {
                await me.SendAsync(new NetMessage { Type = "ready", Actor = m.Actor });
            }

            if ((m.Type == "played") && (me.Battle!.Unit(m.Actor).Team == me.Side))
            {
                Assert.True(m.TimedOut);
                timedOut++;
            }
        }

        Assert.True(timedOut > 0);
    }

    [Fact]
    public async Task WithoutReadyTheClockStartsAtTheShowLimit()
    {
        await using BattleServer server = await StartAsync(turnSeconds: 0.05f, showLimit: 0.05f);
        await using TestClient me = await TestClient.ConnectAsync(server.Port);
        await me.JoinAsync("Mute", true, "Pip", "Golem", "Bat");
        NetMessage over = await me.PlayOutAsync(idle: true);
        Assert.Equal("won", over.Reason);
    }

    [Fact]
    public async Task ACommandTheBattleRefusesIsAnsweredAndTheTurnWaits()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient me = await TestClient.ConnectAsync(server.Port);
        await me.JoinAsync("Oops", true, "Pip", "Fennel", "Bramble");
        while (true)
        {
            NetMessage m = (await me.ReceiveAsync())!;
            me.Follow(m);
            if (me.IsMine(m))
            {
                await me.SendAsync(new NetMessage { Type = "command", Actor = m.Actor + 1, Skill = 0, Target = 0 });
                Assert.Equal("not that unit's turn", (await me.ExpectAsync("error")).Text);
                await me.SendAsync(new NetMessage { Type = "command", Actor = m.Actor, Skill = 99, Target = 0 });
                NetMessage refused = await me.ExpectAsync("error");
                Assert.Equal("no such skill", refused.Text);
                await me.SendAsync(new NetMessage { Type = "command", Actor = m.Actor, Skill = 0, Target = m.Actor }); // its own side: not a target
                Assert.Equal("not a target for that skill", (await me.ExpectAsync("error")).Text);
                await me.SendAsync(me.Choose());
                NetMessage played = await me.ExpectAsync("played");
                Assert.False(played.TimedOut);
                me.Follow(played);
                return;
            }
        }
    }

    [Fact]
    public async Task APlayerWhoLeavesLoses()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient a = await TestClient.ConnectAsync(server.Port);
        TestClient b = await TestClient.ConnectAsync(server.Port);
        await a.JoinAsync("Stays", false, "Pip", "Fennel", "Bramble");
        _ = await a.ExpectAsync("waiting");
        await b.JoinAsync("Goes", false, "Pip", "Fennel", "Bramble");
        a.Follow(await a.ExpectAsync("start"));
        _ = await b.ExpectAsync("start");
        await b.DisposeAsync();

        while (true)
        {
            NetMessage m = (await a.ReceiveAsync())!;
            if (m.Type == "over")
            {
                Assert.Equal((0, "opponent left"), (m.Winner, m.Reason));
                return;
            }

            a.Follow(m);
            if (a.IsMine(m))
            {
                await a.SendAsync(a.Choose());
            }
        }
    }

    [Theory]
    [InlineData(new[] { "Pip", "Fennel" }, "a team is 3 cards")]
    [InlineData(new[] { "Pip", "Fennel", "Thor" }, "no card named 'Thor'")]
    public async Task AJoinWithABadTeamIsRefused(string[] team, string why)
    {
        await using BattleServer server = await StartAsync();
        await using TestClient me = await TestClient.ConnectAsync(server.Port);
        await me.SendAsync(new NetMessage { Type = "command" });
        Assert.Equal("join first", (await me.ExpectAsync("error")).Text);
        await me.JoinAsync("Bad", true, team);
        Assert.Equal(why, (await me.ExpectAsync("error")).Text);
        await me.JoinAsync("Good", true, "Pip", "Fennel", "Bramble");
        _ = await me.ExpectAsync("start");
    }
}
