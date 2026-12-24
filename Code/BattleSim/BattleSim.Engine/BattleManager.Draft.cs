using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Diligent.Behavior;
using Diligent.GUI;

/// The online draft's side of the BattleManager: the HUD's draft panel while the server runs the
/// pick and ban (Draft, Match). Each draft message from the server is the draft as it stands; the
/// panel shows it (your picks left, the roster, your opponent's picks right) and, when the step is
/// yours, takes your click: a free unit of the roster on your pick, one of your opponent's picks
/// at the ban. The clock counts down the step's seconds here (the server keeps the real one, and
/// the AI picks for you when it runs out). The panel goes once the server's start comes.
public sealed partial class BattleManager
{
    private const int DraftUnits = 20;
    private NetMessage? m_draft;
    private float m_draftClock;
    private bool m_draftActed;
    private bool m_draftWired;

    /// A draft message: the panel brought up to date.
    private void OnDraft(NetMessage m)
    {
        m_draft = m;
        m_draftClock = m.Seconds;
        m_draftActed = false;
        WireDraft();
        ShowDraft();
    }

    /// The roster's and the opponent's buttons, wired once.
    private void WireDraft()
    {
        if (m_draftWired)
        {
            return;
        }

        m_draftWired = true;
        for (int i = 0; i < DraftUnits; i++)
        {
            int index = i;
            if (Hud(DraftId("draft-unit-", i)) is Button b)
            {
                b.Text = (i < Card.Roster.Length) ? Card.Roster[i].Name : "";
                b.Icon = (i < Card.Roster.Length) ? Icons.ForUnit(Card.Roster[i].Name) : "";
                b.Displayed = i < Card.Roster.Length;
                _ = b.AddEventListener(EventType.MouseClick, _ => DraftClick(DraftKind.Pick, Card.Roster[index].Name));
            }
        }

        for (int i = 0; i < Draft.Picks; i++)
        {
            int index = i;
            _ = Hud(DraftId("draft-theirs-", i))?.AddEventListener(EventType.MouseClick, _ =>
            {
                List<string>? theirs = m_draft?.Picks?[1 - m_draft.Side];
                if ((theirs != null) && (index < theirs.Count))
                {
                    DraftClick(DraftKind.Ban, theirs[index]);
                }
            });
        }
    }

    private bool MyDraftStep(DraftKind kind) =>
        (m_draft != null) && !m_draftActed && (m_draft.Seconds > 0.0f)
        && (m_draft.Kind == ((kind == DraftKind.Pick) ? "pick" : "ban"));

    private void DraftClick(DraftKind kind, string card)
    {
        NetMessage? d = m_draft;
        if ((d == null) || !MyDraftStep(kind))
        {
            return;
        }

        List<string> mine = d.Picks![d.Side];
        List<string> theirs = d.Picks[1 - d.Side];
        bool allowed = (kind == DraftKind.Pick) ? !mine.Contains(card) && !theirs.Contains(card) : theirs.Contains(card);
        if (!allowed)
        {
            return;
        }

        m_draftActed = true; // until the server's next draft message says how it stands
        m_link?.Send(new NetMessage { Type = (kind == DraftKind.Pick) ? "pick" : "ban", Card = card });
        SetText("draft-help", (kind == DraftKind.Pick) ? card + " picked" : card + " banned");
    }

    /// The panel as the last draft message has it.
    private void ShowDraft()
    {
        NetMessage? d = m_draft;
        if ((d == null) || (d.Picks == null))
        {
            return;
        }

        if (Hud("draft-panel") is UIWidget panel)
        {
            panel.Displayed = true;
        }

        int me = d.Side;
        List<string> mine = d.Picks[me];
        List<string> theirs = d.Picks[1 - me];
        string? myBan = d.Bans?[me];
        string? theirBan = d.Bans?[1 - me];
        string opponent = d.Opponent ?? "Opponent";
        SetText("draft-theirs-name", opponent);
        SetText("draft-mine-name", Options.Profile?.Name ?? "You");

        for (int i = 0; i < Card.Roster.Length && i < DraftUnits; i++)
        {
            if (Hud(DraftId("draft-unit-", i)) is UIWidget b)
            {
                string name = Card.Roster[i].Name;
                Mark(b, "mine", mine.Contains(name));
                Mark(b, "theirs", theirs.Contains(name));
                Mark(b, "taken", mine.Contains(name) || theirs.Contains(name));
            }
        }

        bool banning = (d.Kind == "ban") && (d.Seconds > 0.0f);
        FillPicks("draft-mine-", mine, theirBan, false);
        FillPicks("draft-theirs-", theirs, myBan, banning);

        string title;
        string help;
        switch (d.Kind)
        {
            case "pick" when d.Seconds > 0.0f:
                int left = PicksLeftInTurn(d);
                title = (left > 1) ? "Your pick (2 in a row)" : "Your pick";
                help = "Choose a unit from the roster";
                break;
            case "pick":
                title = opponent + " is picking";
                help = "";
                break;
            case "ban" when d.Seconds > 0.0f:
                title = "Ban one of " + opponent + "'s units";
                help = "Click one of their picks: it will not fight";
                break;
            case "ban":
                title = "Waiting for " + opponent + " to ban";
                help = (myBan != null) ? "You banned " + myBan : "";
                break;
            default:
                title = "The teams are set";
                help = "You banned " + (myBan ?? "?") + ", " + opponent + " banned " + (theirBan ?? "?");
                break;
        }

        SetText("draft-title", title);
        SetText("draft-help", help);
        SetText("turn-label", "Draft");
        SetText("hint", "");
        TickDraft(0.0f);
    }

    /// How many picks in a row the side whose turn it is has from this step (1 or 2).
    private static int PicksLeftInTurn(NetMessage d)
    {
        Draft order = new Draft((d.Step == 0) ? d.Turn : FirstFromStep(d));
        int count = 0;
        for (int s = d.Step; (s < order.Steps.Count) && (order.Steps[s].Side == d.Turn) && (order.Steps[s].Kind == DraftKind.Pick); s++)
        {
            count++;
        }

        return count;
    }

    /// The side that picked first, from a later step's turn (the order is fixed: a b b a a b b a).
    private static int FirstFromStep(NetMessage d)
    {
        int[] firstsTurn = [0, 1, 1, 0, 0, 1, 1, 0];
        return (d.Step < firstsTurn.Length) ? ((firstsTurn[d.Step] == 0) ? d.Turn : 1 - d.Turn) : 0;
    }

    private void FillPicks(string prefix, List<string> picks, string? banned, bool canBan)
    {
        for (int i = 0; i < Draft.Picks; i++)
        {
            if (Hud(DraftId(prefix, i)) is not Button b)
            {
                continue;
            }

            bool has = i < picks.Count;
            b.Text = has ? picks[i] : "";
            b.Icon = has ? Icons.ForUnit(picks[i]) : "";
            Mark(b, "filled", has);
            Mark(b, "banned", has && (picks[i] == banned));
            Mark(b, "can-ban", has && canBan && !m_draftActed);
        }
    }

    /// The step's seconds counted down (each frame while the draft is up).
    private void TickDraft(float deltaTime)
    {
        if ((m_draft == null) || (m_start != null))
        {
            return;
        }

        m_draftClock = MathF.Max(0.0f, m_draftClock - deltaTime);
        bool counting = (m_draft.Seconds > 0.0f) && !m_draftActed;
        SetText("draft-clock", counting ? MathF.Ceiling(m_draftClock).ToString(CultureInfo.InvariantCulture) : "");
    }

    /// The draft is over (the battle starts, or the match ended before it could): the panel goes.
    private void HideDraft()
    {
        if (Hud("draft-panel") is UIWidget panel)
        {
            panel.Displayed = false;
        }
    }

    private static string DraftId(string prefix, int i) => prefix + i.ToString(CultureInfo.InvariantCulture);

    private static void Mark(UIWidget widget, string name, bool on)
    {
        if (on)
        {
            widget.AddClass(name);
        }
        else
        {
            widget.RemoveClass(name);
        }
    }
}
