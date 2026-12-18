using System.Collections.Generic;
using System.Linq;

/// Lineups and helpers the suites share.
internal static class TestBattles
{
    /// The battle scene's lineup: Pip, Fennel and Bramble against the Golem, the Bat and a Slime.
    public static readonly (int, int, Card)[] Scene =
    [
        (0, 0, Card.Pip), (0, 1, Card.Fennel), (0, 2, Card.Bramble),
        (1, 0, Card.Golem), (1, 1, Card.Bat), (1, 2, Card.Slime),
    ];

    /// A card of the given stats and skills (Hp clamped as the battle clamps it).
    public static Card Make(string name, int hp, int attack, int defense, int speed, params Skill[] skills) =>
        new Card(name, hp, attack, defense, speed, skills);

    public static Skill Hit(float modifier) =>
        new Skill("Hit", "", SkillTarget.SingleEnemy, modifier, 0);

    /// Plays a battle to its end with the AI on both sides (its generator seeded from `seed`), or
    /// with `replay`'s commands: every event, in order, as text.
    public static (Battle Battle, List<string> Log) Play(IEnumerable<(int, int, Card)> lineup, ulong seed,
        IReadOnlyList<TurnCommand>? replay = null, int maxTurns = 500)
    {
        Battle b = new Battle(lineup, seed);
        BattleRng ai = new BattleRng(seed ^ 0xA1A1A1A1UL);
        List<string> log = [];
        int i = 0;
        while (!b.IsOver && (b.Turns < maxTurns))
        {
            log.AddRange(b.BeginTurn().Select(Text));
            if (b.IsOver)
            {
                break; // burned down as a turn began
            }

            TurnCommand c = (replay != null) ? replay[i++] : BattleAi.Choose(b, ai);
            log.AddRange(b.Apply(c).Select(Text));
        }

        return (b, log);
    }

    /// An event as text (a record's own text, but a list's items spelled out).
    public static string Text(BattleEvent e) => e is SkillUsed s
        ? $"SkillUsed {s.Actor} {s.Skill} {s.Target} [{string.Join(",", s.Targets)}]"
        : e.ToString()!;

    /// Begins turns, playing `filler` for each actor but `wanted`, until it is `wanted`'s turn.
    public static void TurnOf(Battle b, int wanted, System.Func<Battle, TurnCommand> filler)
    {
        for (int guard = 0; guard < 100; guard++)
        {
            b.BeginTurn();
            if (b.Actor == wanted)
            {
                return;
            }

            b.Apply(filler(b));
        }

        throw new System.InvalidOperationException("never its turn");
    }
}
