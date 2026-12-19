using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.WebSockets;
using System.Threading;
using System.Threading.Tasks;
using BattleSim.Server;
using Xunit;

namespace BattleSim.Server.Tests;

/// A player as a game would be: it joins, drafts (the team it joined wanting, as far as the other
/// side leaves it, while it waits for anything but a draft message), keeps its own copy of the
/// battle from start, begins each turn and applies each command played on it, and checks the
/// server's fingerprint against its own.
public sealed class TestClient : IAsyncDisposable
{
    private readonly ClientWebSocket m_socket = new ClientWebSocket();
    private BattleRng m_rng = new BattleRng(7);

    public Battle? Battle { get; private set; }

    public int Side { get; private set; } = -1;

    public string? Opponent { get; private set; }

    /// The cards it picks first at the draft (the team it joined with).
    public string[] Wanted { get; set; } = [];

    /// The last draft message it saw.
    public NetMessage? LastDraft { get; private set; }

    public static async Task<TestClient> ConnectAsync(int port)
    {
        TestClient client = new TestClient();
        await client.m_socket.ConnectAsync(new Uri($"ws://localhost:{port}/"), Timeout(10));
        return client;
    }

    private static CancellationToken Timeout(double seconds) => new CancellationTokenSource(TimeSpan.FromSeconds(seconds)).Token;

    public Task SendAsync(NetMessage message) =>
        m_socket.SendAsync(message.ToBytes(), WebSocketMessageType.Binary, true, Timeout(10));

    /// The profile this client plays as, once registered (its token included).
    public NetProfile? Profile { get; set; }

    /// Registers a profile named `name`: the server's answer, which this client then plays as.
    public async Task<NetProfile> RegisterAsync(string name)
    {
        await SendAsync(new NetMessage { Type = "register", Name = name });
        NetProfile made = (await ExpectAsync("profile")).Profile!;
        Profile = made;
        return made;
    }

    /// Joins as this client's profile, registering one named `name` first when it has none.
    public async Task JoinAsync(string name, bool vsAi, params string[] team)
    {
        if (Profile == null)
        {
            _ = await RegisterAsync(name);
        }

        Wanted = team;

        await SendAsync(new NetMessage
        {
            Type = "join", ProfileId = Profile!.Id, Token = Profile.Token, VsAi = vsAi, Team = [.. team],
        });
    }

    /// The next message, or null when the server closes the socket.
    public async Task<NetMessage?> ReceiveAsync(double seconds = 10)
    {
        byte[] buffer = new byte[65536];
        int used = 0;
        ValueWebSocketReceiveResult result;
        do
        {
            result = await m_socket.ReceiveAsync(buffer.AsMemory(used), Timeout(seconds));
            used += result.Count;
        }
        while (!result.EndOfMessage);

        if (result.MessageType == WebSocketMessageType.Close)
        {
            return null;
        }

        NetMessage? m = NetMessage.Parse(buffer.AsSpan(0, used));
        Assert.NotNull(m);
        return m;
    }

    /// The next message, which must be of `type`; draft messages before it are answered (Drafts).
    public async Task<NetMessage> ExpectAsync(string type, double seconds = 10)
    {
        while (true)
        {
            NetMessage? m = await ReceiveAsync(seconds);
            Assert.NotNull(m);
            if ((m.Type == "draft") && (type != "draft"))
            {
                await DraftAsync(m);
                continue;
            }

            Assert.True(m.Type == type, $"expected {type}, got {m.Type} ({m.Text})");
            return m;
        }
    }

    /// Answers a draft message: on its pick, the first wanted card still free (else the first
    /// free); at the ban, its first ban the other side's first pick.
    public async Task DraftAsync(NetMessage m)
    {
        LastDraft = m;
        if (m.Seconds <= 0.0f)
        {
            return; // nothing for this side to do now
        }

        List<string> taken = [.. m.Picks![0], .. m.Picks[1]];
        if (m.Kind == "pick")
        {
            string card = Wanted.Concat(Card.Roster.Select(c => c.Name)).First(c => !taken.Contains(c));
            await SendAsync(new NetMessage { Type = "pick", Card = card });
        }
        else if (m.Kind == "ban")
        {
            await SendAsync(new NetMessage { Type = "ban", Card = m.Picks[1 - m.Side][0] });
        }
    }

    /// Follows one message on its copy of the battle: start builds it, turn begins the turn (whose
    /// it is must agree), played applies the command (the fingerprints must agree).
    public void Follow(NetMessage m)
    {
        switch (m.Type)
        {
            case "start":
                Side = m.Side;
                Opponent = m.Opponent;
                Battle = new Battle(m.Units!.Select(u => (u.Team, u.Slot, Card.Named(u.Card))), m.Seed);
                m_rng = new BattleRng(m.Seed + (ulong)m.Side + 99);
                break;
            case "turn":
                _ = Battle!.BeginTurn();
                Assert.Equal(m.Actor, Battle.Actor);
                break;
            case "played":
                _ = Battle!.Apply(new TurnCommand(m.Actor, m.Skill, m.Target));
                Assert.Equal(m.Fingerprint, Battle.Fingerprint());
                break;
        }
    }

    /// Whether the turn `m` announces is this player's.
    public bool IsMine(NetMessage m) => (m.Type == "turn") && (Battle!.Unit(m.Actor).Team == Side);

    /// A command for its turn, as the AI would choose (from the player's own generator).
    public NetMessage Choose()
    {
        TurnCommand c = BattleAi.Choose(Battle!, m_rng);
        return new NetMessage { Type = "command", Actor = c.Actor, Skill = c.Skill, Target = c.Target };
    }

    /// Plays to the end: ready and a choice on its own turns (or nothing, when `idle`). The over.
    public async Task<NetMessage> PlayOutAsync(bool idle = false)
    {
        while (true)
        {
            NetMessage? m = await ReceiveAsync(30);
            Assert.NotNull(m);
            Follow(m);
            if (m.Type == "over")
            {
                return m;
            }

            if (IsMine(m))
            {
                await SendAsync(new NetMessage { Type = "ready", Actor = m.Actor });
                if (!idle)
                {
                    await SendAsync(Choose());
                }
            }
        }
    }

    public async ValueTask DisposeAsync()
    {
        try
        {
            if (m_socket.State == WebSocketState.Open)
            {
                await m_socket.CloseOutputAsync(WebSocketCloseStatus.NormalClosure, "", Timeout(2));
            }
        }
        catch (Exception e) when (e is WebSocketException or OperationCanceledException)
        {
        }

        m_socket.Dispose();
    }
}
