using System.Collections.Generic;
using System.Text.Json;
using System.Text.Json.Serialization;

/// The messages between a player's game and the battle server (BattleSim.Server): JSON, one message to a binary WebSocket frame,
/// told apart by "type". Unit ids are a Battle's (side, then row place).
///
/// Player to server:
///   join     { name, team: [three card names, front row first], vsAi }  once, first
///   ready    { actor }                         the player's game has shown all so far and the
///                                                  player is choosing actor's turn: its clock starts
///   command  { actor, skill, target }              on the player's turn: actor must be the one
///                                                  whose turn it is (a late command for a turn the
///                                                  server already played is refused, not misapplied)
///
/// Server to player:
///   waiting  {}                                    joined, no opponent yet
///   start    { side, seed, units, opponent, turnSeconds }   the battle: build it from units and
///                                                  seed (Battle(units, seed)) and replay what follows
///   turn     { actor, seconds }                    whose turn it is; the player's own when actor is
///                                                  on its side, with seconds to choose from its ready
///                                                  (or from ShowLimit, if it sends none)
///   played   { actor, skill, target, timedOut, fingerprint }  a command played: Apply it to the
///                                                  copy after BeginTurn; its Fingerprint must match
///   over     { winner, reason }                    winner a side, -1 for none; reason "won" or
///                                                  "opponent left"
///   error    { text }                              the last message was refused; nothing changed
public sealed class NetMessage
{
    public string Type { get; set; } = "";

    // join
    public string? Name { get; set; }
    public List<string>? Team { get; set; }
    public bool VsAi { get; set; }

    // command, played
    public int Skill { get; set; }
    public int Target { get; set; }

    // start
    public int Side { get; set; }
    public ulong Seed { get; set; }
    public List<NetUnit>? Units { get; set; }
    public string? Opponent { get; set; }
    public float TurnSeconds { get; set; }

    // turn, played
    public int Actor { get; set; }
    public float Seconds { get; set; }
    public bool TimedOut { get; set; }
    public ulong Fingerprint { get; set; }

    // over
    public int Winner { get; set; }
    public string? Reason { get; set; }

    // error
    public string? Text { get; set; }

    private static readonly JsonSerializerOptions s_json = new JsonSerializerOptions
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingDefault,
    };

    public byte[] ToBytes() => JsonSerializer.SerializeToUtf8Bytes(this, s_json);

    /// The message in `bytes`, or null when they are not one.
    public static NetMessage? Parse(System.ReadOnlySpan<byte> bytes)
    {
        try
        {
            NetMessage? m = JsonSerializer.Deserialize<NetMessage>(bytes, s_json);
            return string.IsNullOrEmpty(m?.Type) ? null : m;
        }
        catch (JsonException)
        {
            return null;
        }
    }
}

/// One fighter of a battle as start gives it: its side, its row place and its card's name.
public sealed record NetUnit(int Team, int Slot, string Card);
