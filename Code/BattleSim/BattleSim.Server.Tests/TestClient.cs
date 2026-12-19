using System;
using System.Linq;
using System.Net.WebSockets;
using System.Threading;
using System.Threading.Tasks;
using BattleSim.Server;
using Xunit;

namespace BattleSim.Server.Tests;

/// A player as a game would be: it joins, keeps its own copy of the battle from start, begins each
/// turn and applies each command played on it, and checks the server's fingerprint against its own.
public sealed class TestClient : IAsyncDisposable
{
    private readonly ClientWebSocket m_socket = new ClientWebSocket();
    private BattleRng m_rng = new BattleRng(7);

    public Battle? Battle { get; private set; }

    public int Side { get; private set; } = -1;

    public string? Opponent { get; private set; }

    public static async Task<TestClient> ConnectAsync(int port)
    {
        TestClient client = new TestClient();
        await client.m_socket.ConnectAsync(new Uri($"ws://localhost:{port}/"), Timeout(10));
        return client;
    }

    private static CancellationToken Timeout(double seconds) => new CancellationTokenSource(TimeSpan.FromSeconds(seconds)).Token;

    public Task SendAsync(Message message) =>
        m_socket.SendAsync(message.ToBytes(), WebSocketMessageType.Binary, true, Timeout(10));

    public Task JoinAsync(string name, bool vsAi, params string[] team) =>
        SendAsync(new Message { Type = "join", Name = name, VsAi = vsAi, Team = [.. team] });

    /// The next message, or null when the server closes the socket.
    public async Task<Message?> ReceiveAsync(double seconds = 10)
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

        Message? m = Message.Parse(buffer.AsSpan(0, used));
        Assert.NotNull(m);
        return m;
    }

    /// The next message, which must be of `type`.
    public async Task<Message> ExpectAsync(string type, double seconds = 10)
    {
        Message? m = await ReceiveAsync(seconds);
        Assert.NotNull(m);
        Assert.True(m.Type == type, $"expected {type}, got {m.Type} ({m.Text})");
        return m;
    }

    /// Follows one message on its copy of the battle: start builds it, turn begins the turn (whose
    /// it is must agree), played applies the command (the fingerprints must agree).
    public void Follow(Message m)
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
    public bool IsMine(Message m) => (m.Type == "turn") && (Battle!.Unit(m.Actor).Team == Side);

    /// A command for its turn, as the AI would choose (from the player's own generator).
    public Message Choose()
    {
        TurnCommand c = BattleAi.Choose(Battle!, m_rng);
        return new Message { Type = "command", Skill = c.Skill, Target = c.Target };
    }

    /// Plays to the end: ready and a choice on its own turns (or nothing, when `idle`). The over.
    public async Task<Message> PlayOutAsync(bool idle = false)
    {
        while (true)
        {
            Message? m = await ReceiveAsync(30);
            Assert.NotNull(m);
            Follow(m);
            if (m.Type == "over")
            {
                return m;
            }

            if (IsMine(m))
            {
                await SendAsync(new Message { Type = "ready", Actor = m.Actor });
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
