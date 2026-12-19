using System;
using System.Collections.Generic;
using System.Linq;
using Diligent.Behavior;
using Diligent.Scenes;

/// The online scene's side of the BattleManager (`online` on): the battle is the battle server's
/// (BattleSim.Server). The scene holds every card of the roster at each of the three places on
/// each side, all off until the server's start says which six fight; your side always stands on
/// the left (side 0 here), whichever side you are on the server. The battle keeps the server's
/// numbering (its sides, its unit ids), so its copy plays out alike and the fingerprints agree.
///
/// Every command goes to the server, yours (or Auto's) included, and a move plays only once the
/// server sends it back as played: an opponent's when they choose, yours at once, the AI's way
/// when someone's time ran out. Your game says ready as your turn begins (once the moves before it
/// have played), which starts the server's clock for it.
public sealed partial class BattleManager
{
    /// The online scene: a battle played on the battle server.
    [BehaviorProperty]
    private bool m_online;

    /// The server: "host", "host:port" or "ws://host:port/path"; BATTLESIM_SERVER overrides it.
    [BehaviorProperty]
    private string m_server = "localhost:7420";

    /// Your team, front row first, by card name.
    [BehaviorProperty]
    private string m_onlineTeam = "Pip,Fennel,Bramble";

    /// Against the server's AI rather than the next player to join (for a playtest).
    [BehaviorProperty]
    private bool m_vsAi;

    private OnlineLink? m_link;
    private NetMessage? m_start;
    private readonly Queue<NetMessage> m_played = new Queue<NetMessage>();
    private int m_mySide;
    private bool m_onlineHud;
    private bool m_fromServer;
    private bool m_sent;
    private bool m_opponentLeft;
    private bool m_overReceived;
    private string? m_lost;
    private RemoteController? m_remoteControl;

    /// Your side in the battle's numbering: 0 offline.
    private int MySide => m_online ? m_mySide : 0;

    /// A fighter's side in the battle's numbering (it stands on the left when it is yours).
    private int SideOf(Fighter f) => (f.Team == 0) ? MySide : 1 - MySide;

    /// The opponent's turns online: nothing to do but wait for the server's played.
    private sealed class RemoteController(BattleManager battle) : ITurnController
    {
        public void TurnStarted(Fighter actor)
        {
            battle.SetPhase(Phase.AiWait);
            battle.HideSkills();
            battle.SetText("hint", actor.Name + " is thinking...");
        }

        public void TurnUpdate(Scene scene, Fighter actor, float deltaTime)
        {
        }

        public void TurnEnded(Fighter actor) => battle.Release();
    }

    /// The line's news, every frame online: what arrived, and whether the line is gone.
    private void PumpLink()
    {
        OnlineLink? link = m_link;
        if (link == null)
        {
            return;
        }

        foreach (NetMessage m in link.Poll())
        {
            switch (m.Type)
            {
                case "waiting":
                    SetText("hint", "Waiting for an opponent...");
                    break;
                case "start":
                    m_start = m;
                    break;
                case "played":
                    m_played.Enqueue(m);
                    break;
                case "over":
                    m_overReceived = true;
                    m_opponentLeft = m.Reason == "opponent left";
                    break;
                case "error":
                    SetText("hint", "Server: " + m.Text);
                    break;
            }
        }

        if (!link.IsOpen && !m_overReceived && (m_lost == null))
        {
            Lose(link.Failure.Length > 0 ? link.Failure : "the server closed the connection");
        }
    }

    /// The battle can go no further: said on the HUD, and Back is the way out.
    private void Lose(string why)
    {
        m_lost = why;
        SetText("turn-label", "Disconnected");
        SetText("hint", why);
        HideSkills();
    }

    /// Connects, joins and waits for the server's start; then the six fighters it names, and the
    /// battle: false until then.
    private bool StartOnline(Scene scene)
    {
        List<Fighter> all = Fighter.In(scene).ToList();
        if (all.Count < 6 * Card.Roster.Length)
        {
            return false; // the scene's fighters are still starting
        }

        if (!m_onlineHud)
        {
            m_onlineHud = true;
            foreach (Fighter f in all)
            {
                scene.SetActive(f.Entity, false);
            }

            ShowHud();
            string address = Environment.GetEnvironmentVariable("BATTLESIM_SERVER") is { Length: > 0 } set ? set : m_server;
            SetText("turn-label", "Online");
            SetText("hint", "Connecting to " + address + "...");
            m_link = new OnlineLink(address);
            m_link.Send(new NetMessage
            {
                Type = "join",
                Name = Environment.GetEnvironmentVariable("BATTLESIM_NAME") is { Length: > 0 } name ? name : "Player",
                Team = [.. m_onlineTeam.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries)],
                VsAi = m_vsAi || (Environment.GetEnvironmentVariable("BATTLESIM_ONLINE_AI") == "1"),
            });
        }

        NetMessage? start = m_start;
        if ((start == null) || (m_lost != null))
        {
            return false;
        }

        m_mySide = start.Side;
        foreach (NetUnit u in start.Units ?? [])
        {
            int team = (u.Team == m_mySide) ? 0 : 1;
            Fighter? f = all.FirstOrDefault(f => (f.Team == team) && (f.Slot == u.Slot) && (f.Card.Name == u.Card));
            if (f == null)
            {
                m_fighters.Clear();
                Lose("this game has no " + u.Card + " to play");
                return false;
            }

            scene.SetActive(f.Entity, true);
            m_fighters.Add(f); // in the server's unit order: its side, then its row place
        }

        m_battle = new Battle(start.Units!.Select(u => (u.Team, u.Slot, Card.Named(u.Card))), start.Seed);
        m_aiRng = new BattleRng(start.Seed ^ 0xA1A1A1A1UL ^ (ulong)(m_mySide + 1));
        m_seedUsed = (int)(start.Seed & int.MaxValue);
        m_turnSeconds = start.TurnSeconds;
        for (int i = 0; i < m_fighters.Count; i++)
        {
            m_fighters[i].UnitId = i;
        }

        SetText("turn-label", "Battle start!");
        SetText("hint", "Against " + start.Opponent);
        return true;
    }

    /// Your turn has begun on your side (the moves before it shown): the server's clock starts.
    private void ReadyOnline(Fighter actor)
    {
        m_sent = false;
        if (m_online && actor.IsPlayer)
        {
            m_link?.Send(new NetMessage { Type = "ready", Actor = actor.UnitId });
        }
    }

    /// A command decided here, online: to the server, to come back as played. False offline (play
    /// it here).
    private bool SendOnline(TurnCommand command)
    {
        if (!m_online || m_fromServer)
        {
            return false;
        }

        if (!m_sent && (m_lost == null))
        {
            m_sent = true;
            m_link?.Send(new NetMessage { Type = "command", Actor = command.Actor, Skill = command.Skill, Target = command.Target });
            foreach (Fighter f in m_fighters)
            {
                f.SetTargetable(false);
            }

            HideSkills();
            SetPhase(Phase.AiWait);
        }

        return true;
    }

    /// The server's word on the turn under way, while it is decided: the move it played, or the
    /// opponent gone. True when the turn has moved on.
    private bool PlayFromServer()
    {
        Fighter? actor = m_actor;
        if ((actor == null) || (m_lost != null))
        {
            return m_lost != null;
        }

        if (m_played.Count == 0)
        {
            if (m_opponentLeft)
            {
                m_control?.TurnEnded(actor);
                m_control = null;
                actor.SetTurn(false);
                ShowOver();
                SetText("hint", "Your opponent left");
                return true;
            }

            return false;
        }

        NetMessage m = m_played.Dequeue();
        TurnCommand command = new TurnCommand(m.Actor, m.Skill, m.Target);
        if ((m.Actor != actor.UnitId) || (m_battle!.Check(command) != null))
        {
            Lose("out of step with the server (its move is not one this battle can play)");
            return true;
        }

        m_fromServer = true;
        Submit(command);
        m_fromServer = false;
        m_sent = false;
        if (m_battle.Fingerprint() != m.Fingerprint)
        {
            Lose("out of step with the server (the battles differ)");
            return true;
        }

        if (m.TimedOut)
        {
            SetText("turn-label", "Time's up!");
        }

        return true;
    }

    private void StopOnline()
    {
        m_link?.Dispose();
        m_link = null;
    }
}
