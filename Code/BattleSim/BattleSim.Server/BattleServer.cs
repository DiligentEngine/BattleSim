using System;
using System.Collections.Generic;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Threading.Tasks;

namespace BattleSim.Server;

/// Accepts players and pairs them: a player registers a profile if it has none, then joins as
/// one, with a team of three roster cards. A profile plays one match at a time. One asking for the AI plays it at once (its team three roster cards at random);
/// the others wait for the next to join. Each match runs on its own.
public sealed class BattleServer : IAsyncDisposable
{
    public const int TeamSize = 3;

    private readonly TcpListener m_listener;
    private readonly CancellationTokenSource m_stop = new CancellationTokenSource();
    private readonly Lock m_lock = new Lock();
    private readonly List<Task> m_running = [];
    private readonly Action<string> m_log;
    private readonly ProfileStore m_profiles;
    private readonly Dictionary<string, Seat> m_playing = new Dictionary<string, Seat>(StringComparer.Ordinal);
    private Seat? m_waiting;
    private Task? m_accepting;

    /// Listens on every address at `port` (0: any free one; Port says which).
    public BattleServer(int port, float turnSeconds = Battle.TurnSeconds, float showLimit = 30.0f, Action<string>? log = null,
        ProfileStore? profiles = null)
    {
        m_profiles = profiles ?? ProfileStore.Open(null);
        TurnSeconds = turnSeconds;
        ShowLimit = showLimit;
        m_log = log ?? (_ => { });
        m_listener = new TcpListener(IPAddress.IPv6Any, port);
        m_listener.Server.DualMode = true; // IPv4 too
    }

    public float TurnSeconds { get; }

    /// How long a player's game may take to say ready (to show the commands before its turn)
    /// before the player's TurnSeconds start anyway.
    public float ShowLimit { get; }

    public ProfileStore Profiles => m_profiles;

    public int Port => ((IPEndPoint)m_listener.LocalEndpoint).Port;

    /// Matches finished, by result: for the tests and the log.
    public int MatchesPlayed { get; private set; }

    public void Start()
    {
        m_listener.Start();
        m_accepting = Task.Run(AcceptLoopAsync);
        m_log($"listening on port {Port} (turns {TurnSeconds} s)");
    }

    private async Task AcceptLoopAsync()
    {
        while (!m_stop.IsCancellationRequested)
        {
            TcpClient tcp;
            try
            {
                tcp = await m_listener.AcceptTcpClientAsync(m_stop.Token);
            }
            catch (Exception e) when (e is OperationCanceledException or SocketException or ObjectDisposedException)
            {
                break;
            }

            Track(Task.Run(() => GreetAsync(tcp)));
        }
    }

    private void Track(Task task)
    {
        lock (m_lock)
        {
            m_running.RemoveAll(t => t.IsCompleted);
            m_running.Add(task);
        }
    }

    /// A new player: its upgrade and join, then a match or the wait for one.
    private async Task GreetAsync(TcpClient tcp)
    {
        string from = tcp.Client.RemoteEndPoint?.ToString() ?? "?";
        Connection? connection = await Connection.AcceptAsync(tcp, m_stop.Token);
        if (connection == null)
        {
            return;
        }

        Seat? seat = null;
        bool vsAi = false;
        try
        {
            while (seat == null)
            {
                NetMessage join;
                using (CancellationTokenSource wait = CancellationTokenSource.CreateLinkedTokenSource(m_stop.Token))
                {
                    wait.CancelAfter(TimeSpan.FromSeconds(30));
                    join = await connection.Inbox.ReadAsync(wait.Token);
                }

                if (join.Type == "register")
                {
                    string name = ProfileStore.CleanName(join.Name);
                    if (name.Length == 0)
                    {
                        await connection.SendAsync(new NetMessage { Type = "error", Text = "a profile needs a name" });
                        continue;
                    }

                    NetProfile made = m_profiles.Register(name);
                    m_log($"new profile {made.Name} ({made.Id}) from {from}");
                    await connection.SendAsync(new NetMessage { Type = "profile", Profile = made });
                    continue;
                }

                string? wrong = SeatFor(join, connection, out seat, out vsAi);
                if (wrong != null)
                {
                    await connection.SendAsync(new NetMessage { Type = "error", Text = wrong });
                }
            }
        }
        catch (Exception e) when (e is OperationCanceledException or System.Threading.Channels.ChannelClosedException)
        {
            await connection.DisposeAsync(); // never joined
            return;
        }

        m_log($"{seat.Name} joined from {from}: {string.Join(", ", seat.Team.Select(c => c.Name))}");
        Seat? opponent;
        if (vsAi)
        {
            await PlayAsync(seat, new Seat("AI", RandomTeam(), null, null)); // the player is side 0
            return;
        }
        else
        {
            lock (m_lock)
            {
                opponent = ((m_waiting != null) && m_waiting.Connection!.IsOpen) ? m_waiting : null;
                if ((opponent == null) && (m_waiting != null))
                {
                    Release(m_waiting); // it left while it waited
                }

                m_waiting = (opponent == null) ? seat : null;
            }

            if (opponent == null)
            {
                await connection.SendAsync(new NetMessage { Type = "waiting" });
                return; // the next player to join starts the match
            }
        }

        await PlayAsync(opponent, seat); // the one who waited is side 0
    }

    /// The seat a join makes and whether it asks for the AI, or why it makes none.
    private string? SeatFor(NetMessage join, Connection connection, out Seat? seat, out bool vsAi)
    {
        seat = null;
        vsAi = join.VsAi;
        if (join.Type != "join")
        {
            return "join first";
        }

        if ((join.Team == null) || (join.Team.Count != TeamSize))
        {
            return $"a team is {TeamSize} cards";
        }

        List<Card> team = [];
        foreach (string name in join.Team)
        {
            Card? card = Card.Roster.FirstOrDefault(c => c.Name == name);
            if (card == null)
            {
                return $"no card named '{name}'";
            }

            team.Add(card);
        }

        NetProfile? profile = m_profiles.SignIn(join.ProfileId, join.Token);
        if (profile == null)
        {
            return "no such profile";
        }

        Seat made = new Seat(profile.Name, team, connection, profile);
        lock (m_lock)
        {
            // A profile whose last connection is gone (left while it waited) is free again.
            if (m_playing.TryGetValue(profile.Id, out Seat? holder) && (holder.Connection?.IsOpen == true))
            {
                return "that profile is already playing";
            }

            m_playing[profile.Id] = made;
        }

        seat = made;
        return null;
    }

    /// Frees a seat's profile for its next match (unless a newer seat holds it).
    private void Release(Seat seat)
    {
        if ((seat.Profile != null) && m_playing.TryGetValue(seat.Profile.Id, out Seat? holder) && ReferenceEquals(holder, seat))
        {
            _ = m_playing.Remove(seat.Profile.Id);
        }
    }

    private static List<Card> RandomTeam() =>
        Card.Roster.OrderBy(_ => Random.Shared.Next()).Take(TeamSize).ToList();

    private async Task PlayAsync(Seat first, Seat second)
    {
        Match match = new Match(first, second, (ulong)Random.Shared.NextInt64(), TurnSeconds, ShowLimit, m_log,
            (seat, won) => m_profiles.Record(seat.Profile!.Id, won));
        try
        {
            _ = await match.RunAsync(m_stop.Token);
        }
        finally
        {
            lock (m_lock)
            {
                MatchesPlayed++;
                Release(first);
                Release(second);
            }

            foreach (Seat seat in new[] { first, second })
            {
                if (seat.Connection != null)
                {
                    await seat.Connection.DisposeAsync();
                }
            }
        }
    }

    public async ValueTask DisposeAsync()
    {
        m_stop.Cancel();
        m_listener.Stop();
        if (m_accepting != null)
        {
            await m_accepting;
        }

        Task[] running;
        lock (m_lock)
        {
            running = [.. m_running];
        }

        try
        {
            await Task.WhenAll(running).WaitAsync(TimeSpan.FromSeconds(5));
        }
        catch (Exception e) when (e is TimeoutException or OperationCanceledException)
        {
        }

        Seat? waiting = m_waiting;
        if (waiting?.Connection != null)
        {
            await waiting.Connection.DisposeAsync();
        }

        m_stop.Dispose();
    }
}
