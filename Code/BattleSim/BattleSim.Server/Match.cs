using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Channels;
using System.Threading.Tasks;

namespace BattleSim.Server;

/// One side of a match: a player's connection and profile, or the server's AI (neither).
public sealed class Seat(string name, IReadOnlyList<Card> team, Connection? connection, NetProfile? profile)
{
    /// The profile as it joined: its record before this match.
    public NetProfile? Profile { get; } = profile;

    public string Name { get; } = name;

    public IReadOnlyList<Card> Team { get; } = team;

    public Connection? Connection { get; } = connection;

    public bool IsAi => Connection == null;
}

/// One battle between two seats, played by the server: side 0 is the first seat.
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
    private readonly Battle m_battle;
    private readonly BattleRng m_aiRng;
    private readonly float m_turnSeconds;
    private readonly float m_showLimit;
    private readonly Action<string> m_log;
    private readonly Func<Seat, bool, NetProfile?>? m_record;

    // What the players say, as (side, message); a null message is that side's connection closing.
    private readonly Channel<(int Side, NetMessage? NetMessage)> m_said = Channel.CreateUnbounded<(int, NetMessage?)>();

    /// `record` counts a finished match for a seat with a profile (won or not): its record after.
    public Match(Seat first, Seat second, ulong seed, float turnSeconds, float showLimit, Action<string> log,
        Func<Seat, bool, NetProfile?>? record = null)
    {
        m_record = record;
        m_seats = [first, second];
        m_turnSeconds = turnSeconds;
        m_showLimit = showLimit;
        m_log = log;
        Units = m_seats.SelectMany((seat, side) => seat.Team.Select((card, slot) => new NetUnit(side, slot, card.Name))).ToList();
        m_battle = new Battle(Units.Select(u => (u.Team, u.Slot, Card.Named(u.Card))), seed);
        m_aiRng = new BattleRng(seed ^ 0xA1A1A1A1UL);
    }

    public IReadOnlyList<NetUnit> Units { get; }

    public Battle Battle => m_battle;

    /// Plays the battle out: the side that won, -1 when it was abandoned with nobody left.
    public async Task<int> RunAsync(CancellationToken cancel)
    {
        for (int side = 0; side < 2; side++)
        {
            if (m_seats[side].Connection is Connection c)
            {
                _ = ForwardAsync(side, c);
                await c.SendAsync(new NetMessage
                {
                    Type = "start", Side = side, Seed = m_battle.Seed, Units = [.. Units],
                    Opponent = m_seats[1 - side].Name, TurnSeconds = m_turnSeconds, Profile = m_seats[side].Profile,
                });
            }
        }

        m_log($"match {m_seats[0].Name} vs {m_seats[1].Name}, seed {m_battle.Seed}");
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
        m_log($"match {m_seats[0].Name} vs {m_seats[1].Name}: side {winner} {reason} after {m_battle.Turns} turns");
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
