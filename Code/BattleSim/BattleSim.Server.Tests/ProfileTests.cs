using System;
using System.IO;
using System.Threading.Tasks;
using BattleSim.Server;
using Xunit;

namespace BattleSim.Server.Tests;

public sealed class ProfileTests
{
    private static async Task<BattleServer> StartAsync(ProfileStore? profiles = null)
    {
        BattleServer server = new BattleServer(0, profiles: profiles, draftSeconds: 2.0f, draftPause: 0.0f);
        server.Start();
        await Task.Yield();
        return server;
    }

    [Fact]
    public async Task ARegisteredProfilePlaysAndItsResultIsCounted()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient me = await TestClient.ConnectAsync(server.Port);
        NetProfile made = await me.RegisterAsync("  Robin\t ");
        Assert.Equal("Robin", made.Name);
        Assert.Equal(32, made.Id.Length);
        Assert.False(string.IsNullOrEmpty(made.Token));
        Assert.Equal((0, 0), (made.Wins, made.Losses));

        await me.JoinAsync("unused", true, "Pip", "Fennel", "Bramble");
        NetMessage start = await me.ExpectAsync("start");
        Assert.Equal(made.Id, start.Profile!.Id);
        Assert.Null(start.Profile.Token); // told once, at register
        me.Follow(start);
        NetMessage over = await me.PlayOutAsync();
        bool won = over.Winner == me.Side;
        Assert.Equal(won ? (1, 0) : (0, 1), (over.Profile!.Wins, over.Profile.Losses));
    }

    [Fact]
    public async Task AProfileIsRefusedWithoutItsTokenOrAName()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient me = await TestClient.ConnectAsync(server.Port);
        await me.SendAsync(new NetMessage { Type = "register", Name = " \n " });
        Assert.Equal("a profile needs a name", (await me.ExpectAsync("error")).Text);

        NetProfile made = await me.RegisterAsync("Robin");
        // A token one digit off (the first changed, whatever it was).
        me.Profile = made with { Token = ((made.Token![0] == '0') ? "1" : "0") + made.Token[1..] };
        await me.JoinAsync("Robin", true, "Pip", "Fennel", "Bramble");
        Assert.Equal("no such profile", (await me.ExpectAsync("error")).Text);
        me.Profile = made with { Id = Guid.NewGuid().ToString("N") };
        await me.JoinAsync("Robin", true, "Pip", "Fennel", "Bramble");
        Assert.Equal("no such profile", (await me.ExpectAsync("error")).Text);
    }

    [Fact]
    public async Task AProfilePlaysOneMatchAtATime()
    {
        await using BattleServer server = await StartAsync();
        TestClient first = await TestClient.ConnectAsync(server.Port);
        await first.JoinAsync("Twin", false, "Pip", "Fennel", "Bramble");
        _ = await first.ExpectAsync("waiting");

        await using TestClient second = await TestClient.ConnectAsync(server.Port);
        second.Profile = first.Profile;
        await second.JoinAsync("Twin", false, "Pip", "Fennel", "Bramble");
        Assert.Equal("that profile is already playing", (await second.ExpectAsync("error")).Text);

        // Gone while it waited: the profile is free again.
        await first.DisposeAsync();
        await Task.Delay(200);
        await second.JoinAsync("Twin", true, "Pip", "Fennel", "Bramble");
        _ = await second.ExpectAsync("start");
    }

    [Fact]
    public async Task APlayerWhoLeavesHasTheLossCounted()
    {
        await using BattleServer server = await StartAsync();
        await using TestClient a = await TestClient.ConnectAsync(server.Port);
        TestClient b = await TestClient.ConnectAsync(server.Port);
        await a.JoinAsync("Stays", false, "Pip", "Fennel", "Bramble");
        _ = await a.ExpectAsync("waiting");
        await b.JoinAsync("Goes", false, "Pip", "Fennel", "Bramble");
        NetProfile goes = b.Profile!;
        Task<NetMessage> startingA = a.ExpectAsync("start");
        Task<NetMessage> startingB = b.ExpectAsync("start");
        a.Follow(await startingA);
        _ = await startingB;
        await b.DisposeAsync();

        while (true)
        {
            NetMessage m = (await a.ReceiveAsync())!;
            if (m.Type == "over")
            {
                Assert.Equal((1, 0), (m.Profile!.Wins, m.Profile.Losses));
                break;
            }

            a.Follow(m);
            if (a.IsMine(m))
            {
                await a.SendAsync(a.Choose());
            }
        }

        NetProfile? after = server.Profiles.SignIn(goes.Id, goes.Token);
        Assert.Equal((0, 1), (after!.Wins, after.Losses));
    }

    [Fact]
    public void ProfilesOutliveTheServerAndTheFileKeepsNoToken()
    {
        string folder = Path.Combine(Path.GetTempPath(), "battlesim-profiles-" + Guid.NewGuid().ToString("N"));
        string file = Path.Combine(folder, "profiles.json");
        try
        {
            NetProfile made = ProfileStore.Open(file).Register("Robin");
            _ = ProfileStore.Open(file).Record(made.Id, true);

            ProfileStore again = ProfileStore.Open(file);
            Assert.Equal(1, again.Count);
            NetProfile? signedIn = again.SignIn(made.Id, made.Token);
            Assert.Equal(("Robin", 1, 0), (signedIn!.Name, signedIn.Wins, signedIn.Losses));
            Assert.DoesNotContain(made.Token!, File.ReadAllText(file));
        }
        finally
        {
            if (Directory.Exists(folder))
            {
                Directory.Delete(folder, true);
            }
        }
    }
}
