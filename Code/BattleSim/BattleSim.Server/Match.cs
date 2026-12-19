using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Channels;
using System.Threading.Tasks;

namespace BattleSim.Server;

/// One side of a match: a player's connection and profile, or the server's AI (neither).
public sealed class Seat(string name, Connection? connection, NetProfile? profile)
{
    /// The profile as it joined: its record before this match.
    public NetProfile? Profile { get; } = profile;

    public string Name { get; } = name;

    /// Its team once the draft made it.
    public IReadOnlyList<Card> Team { get; set; } = [];

    public Connection? Connection { get; } = connection;

    public bool IsAi => Connection == null;
}

/// One battle between two seats, played by the server: side 0 is the first seat.
///
/// First the draft (Draft): the side the seed's coin names picks first, and at each step both
/// players are told the draft as it stands. A player has draftSeconds to act; the AI acts at once,
/// and acts for a player whose time runs out. Once both have banned, both are told the draft done
/// (the bans shown), and after draftPause the battle starts with the teams it made.
///
/// Each turn the server says whose it is. The AI's turns it plays at once; a player's it waits
/// for: their game says ready once it has shown everything so far, and from then the player has
/// the turn's seconds, after which the server plays the turn the AI's way. A game that never says
/// ready gets showLimit seconds before the clock starts anyway. A command that Battle.Check refuses is
/// answered with an error and the wait goes on. Every command played goes to both players with
/// the battle's fingerprint after it. A player who leaves loses.
public sealed class Match
{
    private readonly Seat[] m_seats;
    private readonly ulong m_seed;
    private readonly BattleRng m_aiRng;
    private readonly float m_turnSeconds;
    private readonly float m_draftSeconds;
    private readonly float m_draftPause;
    private Battle m_battle = null!; // made once the draft is done
    private readonly float m_showLimit;
    private readonly Action<string> m_log;
    private readonly Func<Seat, bool, NetProfile?>? m_record;

    // What the players say, as (side, message); a null message is that side's connection closing.
    private readonly Channel<(int Side, NetMessage? NetMessage)> m_said = Channel.CreateUnbounded<(int, NetMessage?)>();

    /// `record` counts a finished match for a seat with a profile (won or not): its record after.
    public Match(Seat first, Seat second, ulong seed, float turnSeconds, float showLimit, Action<string> log,
        Func<Seat, bool, NetProfile?>? record = null, float draftSeconds = Battle.TurnSeconds, float draftPause = 2.5f)
    {
        m_record = record;
        m_seats = [first, second];
        m_seed = seed;
        m_turnSeconds = turnSeconds;
        m_showLimit = showLimit;
        m_draftSeconds = draftSeconds;
        m_draftPause = draftPause;
        m_log = log;
        m_aiRng = new BattleRng(seed ^ 0xA1A1A1A1UL);
        Draft = new Draft((int)((seed >> 7) & 1));
    }

    public Draft Draft { get; }

    /// The battle's fighters, once the draft is done.
    public IReadOnlyList<NetUnit> Units { get; private set; } = [];

    public Battle Battle => m_battle;

    /// Plays the battle out: the side that won, -1 when it was abandoned with nobody left.
    public async Task<int> RunAsync(CancellationToken cancel)
    {
        for (int side = 0; side < 2; side++)
        {
            if (m_seats[side].Connection is Connection c)
            {
                _ = ForwardAsync(side, c);
            }
        }

        int leftAtDraft = await DraftAsync(cancel);
        if (leftAtDraft >= 0)
        {
            int winner = 1 - leftAtDraft;
            await EndAsync(winner, "opponent left");
            return m_seats[winner].IsAi ? -1 : winner;
        }

        for (int side = 0; side < 2; side++)
        {
            m_seats[side].Team = Draft.TeamOf(side).Select(Card.Named).ToList();
        }

        Units = m_seats.SelectMany((seat, side) => seat.Team.Select((card, slot) => new NetUnit(side, slot, card.Name))).ToList();
        m_battle = new Battle(Units.Select(u => (u.Team, u.Slot, Card.Named(u.Card))), m_seed);
        for (int side = 0; side < 2; side++)
        {
            if (m_seats[side].Connection is Connection c)
            {
                await c.SendAsync(new NetMessage
                {
                    Type = "start", Side = side, Seed = m_battle.Seed, Units = [.. Units],
                    Opponent = m_seats[1 - side].Name, TurnSeconds = m_turnSeconds, Profile = m_seats[side].Profile,
                });
            }
        }

        m_log($"match {m_seats[0].Name} ({string.Join(", ", m_seats[0].Team.Select(c => c.Name))}) vs "
            + $"{m_seats[1].Name} ({string.Join(", ", m_seats[1].Team.Select(c => c.Name))}), seed {m_battle.Seed}");
        while (!cancel.IsCancellationRequested)
        {
            _ = m_battle.BeginTurn();
            if (m_battle.IsOver)
            {
                await EndAsync(m_battle.Winner, "won");
                return m_battle.Winner;
            }

            int actor = m_battle.Actor;
            int side = m_battle.Unit(actor).Team;
            await SendAllAsync(new NetMessage { Type = "turn", Actor = actor, Seconds = m_seats[side].IsAi ? 0.0f : m_turnSeconds });
            (TurnCommand command, bool timedOut, int left) = m_seats[side].IsAi
                ? (BattleAi.Choose(m_battle, m_aiRng), false, -1)
                : await AwaitCommandAsync(side, actor, cancel);
            if (left >= 0)
            {
                // A player left: the other side wins (or, against the AI, nobody is left to tell).
                int winner = 1 - left;
                await EndAsync(winner, "opponent left");
                return m_seats[winner].IsAi ? -1 : winner;
            }

            _ = m_battle.Apply(command);
            await SendAllAsync(new NetMessage
            {
                Type = "played", Actor = command.Actor, Skill = command.Skill, Target = command.Target,
                TimedOut = timedOut, Fingerprint = m_battle.Fingerprint(),
            });
        }

        return -1;
    }

    /// The command for `actor`'s turn from side `side`'s player: theirs, the AI's when their time
    /// runs out, or the side that left (Left >= 0).
    private async Task<(TurnCommand Command, bool TimedOut, int Left)> AwaitCommandAsync(int side, int actor, CancellationToken cancel)
    {
        // Until the player's game says ready, the clock waits (up to the show limit).
        bool ready = false;
        DateTime deadline = DateTime.UtcNow + TimeSpan.FromSeconds(m_showLimit);
        while (true)
        {
            TimeSpan left = deadline - DateTime.UtcNow;
            (int Side, NetMessage? NetMessage) said;
            using (CancellationTokenSource wait = CancellationTokenSource.CreateLinkedTokenSource(cancel))
            {
                wait.CancelAfter(left > TimeSpan.Zero ? left : TimeSpan.Zero);
                try
                {
                    said = await m_said.Reader.ReadAsync(wait.Token);
                }
                catch (OperationCanceledException) when (!cancel.IsCancellationRequested)
                {
                    if (!ready)
                    {
                        ready = true; // shown or not, the player's time starts now
                        deadline = DateTime.UtcNow + TimeSpan.FromSeconds(m_turnSeconds);
                        continue;
                    }

                    return (BattleAi.Choose(m_battle, m_aiRng), true, -1);
                }
            }

            if (said.NetMessage == null)
            {
                return (default, false, said.Side);
            }

            NetMessage m = said.NetMessage;
            Connection from = m_seats[said.Side].Connection!;
            if (m.Type == "ready")
            {
                if ((said.Side == side) && (m.Actor == actor) && !ready)
                {
                    ready = true;
                    deadline = DateTime.UtcNow + TimeSpan.FromSeconds(m_turnSeconds);
                }

                continue; // a late ready, for a turn gone, means nothing
            }

            if (m.Type != "command")
            {
                await from.SendAsync(new NetMessage { Type = "error", Text = "a battle takes commands only" });
                continue;
            }

            if (said.Side != side)
            {
                await from.SendAsync(new NetMessage { Type = "error", Text = "not your turn" });
                continue;
            }

            if (m.Actor != actor)
            {
                await from.SendAsync(new NetMessage { Type = "error", Text = "not that unit's turn" });
                continue;
            }

            TurnCommand command = new TurnCommand(actor, m.Skill, m.Target);
            string? wrong = m_battle.Check(command);
            if (wrong != null)
            {
                await from.SendAsync(new NetMessage { Type = "error", Text = wrong });
                continue;
            }

            return (command, false, -1);
        }
    }

    /// Plays the draft out: -1 once it is done, or the side that left during it.
    private async Task<int> DraftAsync(CancellationToken cancel)
    {
        while (!Draft.IsDone && !cancel.IsCancellationRequested)
        {
            int step = Draft.Step;
            await SendDraftAsync();

            // The AI acts at once; then each player the step waits for, until their time is up.
            for (int side = 0; side < 2; side++)
            {
                if (m_seats[side].IsAi && Draft.Waits(side))
                {
                    Draft.Apply(side, Draft.Current.Kind, DraftAi.Choose(Draft, side, m_aiRng));
                }
            }

            DateTime deadline = DateTime.UtcNow + TimeSpan.FromSeconds(m_draftSeconds);
            while ((Draft.Step == step) && !Draft.IsDone)
            {
                TimeSpan left = deadline - DateTime.UtcNow;
                (int Side, NetMessage? NetMessage) said;
                using (CancellationTokenSource wait = CancellationTokenSource.CreateLinkedTokenSource(cancel))
                {
                    wait.CancelAfter(left > TimeSpan.Zero ? left : TimeSpan.Zero);
                    try
                    {
                        said = await m_said.Reader.ReadAsync(wait.Token);
                    }
                    catch (OperationCanceledException) when (!cancel.IsCancellationRequested)
                    {
                        // Time is up: the AI acts for each player still to act.
                        for (int side = 0; side < 2; side++)
                        {
                            if (Draft.Waits(side))
                            {
                                Draft.Apply(side, Draft.Current.Kind, DraftAi.Choose(Draft, side, m_aiRng));
                            }
                        }

                        break;
                    }
                }

                if (said.NetMessage == null)
                {
                    return said.Side;
                }

                NetMessage m = said.NetMessage;
                Connection from = m_seats[said.Side].Connection!;
                DraftKind? kind = m.Type switch { "pick" => DraftKind.Pick, "ban" => DraftKind.Ban, _ => null };
                if (kind == null)
                {
                    await from.SendAsync(new NetMessage { Type = "error", Text = "the draft takes picks and bans only" });
                    continue;
                }

                string? wrong = Draft.Check(said.Side, kind.Value, m.Card ?? "");
                if (wrong != null)
                {
                    await from.SendAsync(new NetMessage { Type = "error", Text = wrong });
                    continue;
                }

                Draft.Apply(said.Side, kind.Value, m.Card!);
                if (!Draft.IsDone && (Draft.Step == step))
                {
                    await SendDraftAsync(); // one side banned: it sees its own ban, the other waits on
                }
            }
        }

        await SendDraftAsync();
        if (m_draftPause > 0.0f)
        {
            await Task.Delay(TimeSpan.FromSeconds(m_draftPause), cancel); // the bans, seen
        }

        return -1;
    }

    /// The draft as it stands, to each player (the other's ban hidden until both have banned).
    private async Task SendDraftAsync()
    {
        DraftStep current = Draft.Current;
        string kind = Draft.IsDone ? "done" : (current.Kind == DraftKind.Pick) ? "pick" : "ban";
        for (int side = 0; side < 2; side++)
        {
            if (m_seats[side].Connection is not Connection c)
            {
                continue;
            }

            await c.SendAsync(new NetMessage
            {
                Type = "draft", Side = side, Step = Draft.Step, Turn = Draft.IsDone ? -1 : current.Side, Kind = kind,
                Picks = [[.. Draft.PicksOf(0)], [.. Draft.PicksOf(1)]],
                Bans = [Draft.IsDone || (side == 0) ? Draft.BanBy(0) : null, Draft.IsDone || (side == 1) ? Draft.BanBy(1) : null],
                Seconds = Draft.Waits(side) ? m_draftSeconds : 0.0f,
                Opponent = m_seats[1 - side].Name, Profile = m_seats[side].Profile,
            });
        }
    }

    private async Task ForwardAsync(int side, Connection connection)
    {
        await foreach (NetMessage m in connection.Inbox.ReadAllAsync())
        {
            await m_said.Writer.WriteAsync((side, m));
        }

        await m_said.Writer.WriteAsync((side, null));
    }

    private async Task SendAllAsync(NetMessage message)
    {
        foreach (Seat seat in m_seats)
        {
            if (seat.Connection is Connection c)
            {
                await c.SendAsync(message);
            }
        }
    }

    private async Task EndAsync(int winner, string reason)
    {
        m_log($"match {m_seats[0].Name} vs {m_seats[1].Name}: side {winner} {reason} after {m_battle?.Turns ?? 0} turns");
        for (int side = 0; side < 2; side++)
        {
            // Every profile's result counts, a leaver's too; only those still here are told.
            Seat seat = m_seats[side];
            NetProfile? after = ((seat.Profile != null) && (winner >= 0) && (m_record != null))
                ? m_record(seat, side == winner)
                : null;
            if (seat.Connection is Connection c)
            {
                await c.SendAsync(new NetMessage { Type = "over", Winner = winner, Reason = reason, Profile = after });
            }
        }
    }
}
