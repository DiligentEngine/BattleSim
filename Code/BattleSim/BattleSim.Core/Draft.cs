using System;
using System.Collections.Generic;
using System.Linq;

/// A step of the draft: who acts and how. A ban is both sides' at once (Side -1): each bans one of
/// the other's picks, unseen by the other until both have.
public readonly record struct DraftStep(int Side, DraftKind Kind);

public enum DraftKind
{
    Pick,
    Ban,
}

/// An online match's pick and ban, before the battle. The side that picks first takes one unit,
/// then the sides take two each in turn (1, 2, 2, 2, 1: four each), no unit on both teams; then
/// each side bans one of the other's four, both at once. A team is its picks less the one banned,
/// in the order picked (front row first), TeamSize of them.
///
/// The server keeps the draft and says each step to both games; a game only shows it. Check says
/// why an action is refused (null when it is not), Apply plays one Check passed.
public sealed class Draft
{
    /// Each side's picks.
    public const int Picks = 4;

    /// A team once its ban is taken out: Picks less one.
    public const int TeamSize = Picks - 1;

    private readonly List<string>[] m_picks = [[], []];
    private readonly string?[] m_bans = [null, null];
    private readonly IReadOnlyList<DraftStep> m_steps;

    /// `firstSide` picks first; `roster` the cards to draft from (Card.Roster's names by default).
    public Draft(int firstSide, IEnumerable<string>? roster = null)
    {
        if ((firstSide < 0) || (firstSide > 1))
        {
            throw new ArgumentOutOfRangeException(nameof(firstSide));
        }

        FirstSide = firstSide;
        Roster = (roster ?? Card.Roster.Select(c => c.Name)).ToList();
        int a = firstSide;
        int b = 1 - firstSide;
        m_steps =
        [
            new DraftStep(a, DraftKind.Pick),
            new DraftStep(b, DraftKind.Pick), new DraftStep(b, DraftKind.Pick),
            new DraftStep(a, DraftKind.Pick), new DraftStep(a, DraftKind.Pick),
            new DraftStep(b, DraftKind.Pick), new DraftStep(b, DraftKind.Pick),
            new DraftStep(a, DraftKind.Pick),
            new DraftStep(-1, DraftKind.Ban),
        ];
    }

    public int FirstSide { get; }

    public IReadOnlyList<string> Roster { get; }

    /// The steps in order; Step indexes them, and equals their count once the draft is done.
    public IReadOnlyList<DraftStep> Steps => m_steps;

    public int Step { get; private set; }

    public bool IsDone => Step >= m_steps.Count;

    public DraftStep Current => IsDone ? new DraftStep(-1, DraftKind.Ban) : m_steps[Step];

    /// The cards `side` picked, in order.
    public IReadOnlyList<string> PicksOf(int side) => m_picks[side];

    /// The card `side` banned (one of the other side's picks), null until it has.
    public string? BanBy(int side) => m_bans[side];

    /// Whether `side` acts at this step (both do at the ban, until each has banned).
    public bool Waits(int side) => !IsDone
        && ((Current.Kind == DraftKind.Pick) ? (Current.Side == side) : (m_bans[side] == null));

    /// What `side`'s team is once the draft is done: its picks less the one the other side banned.
    public IReadOnlyList<string> TeamOf(int side)
    {
        string? banned = m_bans[1 - side];
        List<string> team = [.. m_picks[side]];
        if (banned != null)
        {
            team.Remove(banned);
        }

        return team;
    }

    /// The cards no side has picked.
    public IEnumerable<string> Free => Roster.Where(c => !m_picks[0].Contains(c) && !m_picks[1].Contains(c));

    /// Why `side` may not take `kind` on `card` now, or null when it may.
    public string? Check(int side, DraftKind kind, string card)
    {
        if (IsDone)
        {
            return "the draft is over";
        }

        if (!Waits(side))
        {
            return "not your turn to draft";
        }

        if (kind != Current.Kind)
        {
            return (Current.Kind == DraftKind.Pick) ? "it is a pick now" : "it is a ban now";
        }

        if (kind == DraftKind.Pick)
        {
            if (!Roster.Contains(card))
            {
                return "no such unit";
            }

            return Free.Contains(card) ? null : "that unit is taken";
        }

        return m_picks[1 - side].Contains(card) ? null : "ban one of your opponent's picks";
    }

    /// Plays an action Check passed.
    public void Apply(int side, DraftKind kind, string card)
    {
        string? wrong = Check(side, kind, card);
        if (wrong != null)
        {
            throw new InvalidOperationException("Draft.Apply: " + wrong);
        }

        if (kind == DraftKind.Pick)
        {
            m_picks[side].Add(card);
            Step++;
            return;
        }

        m_bans[side] = card;
        if ((m_bans[0] != null) && (m_bans[1] != null))
        {
            Step++;
        }
    }
}

/// The AI's draft (a server's bot, and a player's pick when their time runs out): it picks the
/// strongest card left for what its team lacks (a healer, then a guard), one of the best few at
/// random so drafts differ; it bans the strongest of the other side's picks.
public static class DraftAi
{
    public static string Choose(Draft draft, int side, BattleRng rng)
    {
        if (draft.Current.Kind == DraftKind.Ban)
        {
            return draft.PicksOf(1 - side).OrderByDescending(c => Power(Card.Named(c))).First();
        }

        List<Card> mine = draft.PicksOf(side).Select(Card.Named).ToList();
        List<(string Name, float Score)> scored = draft.Free
            .Select(name =>
            {
                Card card = Card.Named(name);
                float score = Power(card);
                if (Heals(card) && !mine.Any(Heals))
                {
                    score *= 1.25f;
                }

                if (Guards(card) && !mine.Any(Guards))
                {
                    score *= 1.15f;
                }

                return (name, score);
            })
            .OrderByDescending(s => s.score).ToList();
        int few = Math.Min(3, scored.Count);
        return scored[rng.Next(few)].Name;
    }

    /// A card's rough worth: how long it lasts times how hard and how often it hits.
    public static float Power(Card card) =>
        card.Hp * (1.0f + (card.Defense / 100.0f)) * card.Attack * card.Speed / 100000.0f;

    private static bool Heals(Card card) =>
        card.Skills.Any(s => s.Actions.Any(a => a.Kind == ActionKind.Heal));

    private static bool Guards(Card card) =>
        card.Skills.Any(s => s.Actions.Any(a => a.Effect is { } e && (((e.Stat == Stat.Defense) && (e.Amount > 0)) || (e.Stat == Stat.Taunt))));
}
