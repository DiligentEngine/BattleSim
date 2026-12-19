using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;

/// The messages between a player's game and the battle server (BattleSim.Server): JSON, one message to a binary WebSocket frame,
/// told apart by "type". Unit ids are a Battle's (side, then row place).
///
/// Player to server:
///   register { name }                              a new profile; answered with profile (token
///                                                  included: the only time it is told). Before join.
///   join     { profileId, token, vsAi }            once, after any register: playing as that
///                                                  profile (a team, which older games sent, is
///                                                  ignored: the draft makes the teams)
///   pick     { card }                              at the draft, on the player's pick
///   ban      { card }                              at the draft's ban: one of the opponent's picks
///   ready    { actor }                         the player's game has shown all so far and the
///                                                  player is choosing actor's turn: its clock starts
///   command  { actor, skill, target }              on the player's turn: actor must be the one
///                                                  whose turn it is (a late command for a turn the
///                                                  server already played is refused, not misapplied)
///
/// Server to player:
///   profile  { profile: { id, name, wins, losses, token } }  the profile register made
///   waiting  {}                                    joined, no opponent yet
///   draft    { side, step, turn, kind, picks, bans, seconds, opponent, profile }  the draft as it
///                                                  stands (Draft: 1-2-2-2-1 picks, then both ban):
///                                                  picks each side's so far, bans each side's ban
///                                                  (the opponent's hidden until both have banned),
///                                                  turn the side to act (-1: both, at the ban),
///                                                  kind "pick", "ban" or "done", seconds the time
///                                                  to act. Done comes once, bans shown, before start
///   start    { side, seed, units, opponent, turnSeconds, profile }   the battle (profile: the
///                                                  player's own, its record so far): build it from units and
///                                                  seed (Battle(units, seed)) and replay what follows
///   turn     { actor, seconds }                    whose turn it is; the player's own when actor is
///                                                  on its side, with seconds to choose from its ready
///                                                  (or from ShowLimit, if it sends none)
///   played   { actor, skill, target, timedOut, fingerprint }  a command played: Apply it to the
///                                                  copy after BeginTurn; its Fingerprint must match
///   over     { winner, reason, profile }           winner a side, -1 for none; reason "won" or
///                                                  "opponent left"; profile: the player's record
///                                                  with this match counted
///   error    { text }                              the last message was refused; nothing changed
public sealed class NetMessage
{
    public string Type { get; set; } = "";

    // register
    public string? Name { get; set; }

    // join
    public string? ProfileId { get; set; }
    public string? Token { get; set; }
    public List<string>? Team { get; set; }
    public bool VsAi { get; set; }

    // draft
    public int Step { get; set; }
    public int Turn { get; set; }
    public string? Kind { get; set; }
    public List<List<string>>? Picks { get; set; }
    public List<string?>? Bans { get; set; }

    // pick, ban
    public string? Card { get; set; }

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

    // profile, start, over
    public NetProfile? Profile { get; set; }

    // error
    public string? Text { get; set; }

    public byte[] ToBytes() => JsonSerializer.SerializeToUtf8Bytes(this, NetJson.Default.NetMessage);

    /// The message in `bytes`, or null when they are not one.
    public static NetMessage? Parse(System.ReadOnlySpan<byte> bytes)
    {
        try
        {
            NetMessage? m = JsonSerializer.Deserialize(bytes, NetJson.Default.NetMessage);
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

/// A player's profile on the server: its id, name and record. Token only in register's answer.
public sealed record NetProfile(string Id, string Name, int Wins, int Losses, string? Token = null)
{
    public const int MaxName = 20;

    /// `name` as a profile keeps it: no control characters, trimmed, at most MaxName long; empty
    /// when nothing is left (and then it is no name).
    public static string CleanName(string? name)
    {
        string clean = new string((name ?? "").Where(c => !char.IsControl(c)).ToArray()).Trim();
        return (clean.Length > MaxName) ? clean[..MaxName].TrimEnd() : clean;
    }
}

/// The messages' JSON, written at compile time: the web build (trimmed, its reflection-based JSON
/// turned off) has no other way to read or write them.
[JsonSourceGenerationOptions(PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase,
    DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingDefault)]
[JsonSerializable(typeof(NetMessage))]
internal sealed partial class NetJson : JsonSerializerContext
{
}
