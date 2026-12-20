using System;
using System.Collections.Generic;
using System.Globalization;
using Diligent.Behavior;
using Diligent.Engine.GUI;
using Diligent.Engine.Run;
using Diligent.GUI;
using Action = System.Action;

/// BattleSimGame: the run, the project's run behaviour. The original opened straight into its
/// battle and stopped when it ended; this adds the screens around it.
///
/// - Title: the Title scene (the stage, the fighters idling) under the title screen: Fight! loads
///   the Battle scene, Test the Test scene, Online the profile screen, Quit leaves.
/// - Profiles: who to play online as (a profile kept for the server, or a new one by name), then
///   the Online scene.
/// - Battle: the Battle scene, whose BattleManager runs the battle and its HUD; "BattleOver"
///   (1 won, 0 lost) ends it.
/// - Test: the Test scene, a practice battle over any unit and target (BattleManager's test mode).
/// - Online: the Online scene, a battle on the battle server (BattleManager's online mode); it
///   ends as a battle does, and Play again goes online again.
/// - Back on the HUD of either ("BackToTitle") loads the Title scene and its screen again.
/// - Result: the Win or Lose screen over the battle's last frame: Play again loads the Battle
///   scene afresh (or goes online again), Title goes back to the title screen.
public sealed class BattleSimGame : RunBehavior
{
    /// The screens, on the engine GUI's screen stack: their documents by asset id.
    private const string TitleDoc = "{252267bd-d2b2-4194-a031-684cbeaa6f3b}";

    private const string WinDoc = "{07bdd08f-f81b-4480-8837-cd865b5932d6}";

    private const string LoseDoc = "{fb37c835-0b36-4b08-98b6-45edc8a96fa0}";

    /// The profile screen, between Online and the Online scene.
    private const string ProfilesDoc = "{ff5751a0-b293-4960-b1cb-60641a0ae5de}";

    /// The most kept profiles the profile screen lists (its profile-N buttons).
    private const int ProfileSlots = 5;

    private static readonly Guid BattleScene = new Guid("6905da78-9e1f-4443-bb64-c3b2b2cdacc5");

    private static readonly Guid TitleScene = new Guid("2a283ad0-7eec-4f6a-bc4c-7b5d0cd1e1c4");

    private static readonly Guid TestScene = new Guid("ac4f8b75-280d-41aa-acac-400a94136898");

    private static readonly Guid OnlineScene = new Guid("58ecc6b1-a2e4-4301-bc5c-592b0091d1d0");

    private enum Phase
    {
        Title,
        Battle,
        Result,
        Test,
        Profiles,
    }

    private Phase m_phase = Phase.Title;

    /// 0 the title, 1 the battle, 2 a result, 3 the test scene, 4 the profile screen, for a playtest.
    [BehaviorProperty]
    private int m_phaseNumber;

    /// The last battle's outcome: 1 won, 0 lost, -1 none yet.
    [BehaviorProperty]
    private int m_result = -1;

    /// Battles won and lost this run.
    [BehaviorProperty]
    private int m_wins;

    [BehaviorProperty]
    private int m_losses;

    /// The battle ended this frame: the result screen comes at the run's next update, out of the
    /// scene's own tick.
    private int m_ended = -1;

    /// Back was clicked: the title comes at the run's next update.
    private bool m_back;

    /// The battle under way, or just over, is an online one (Play again goes online again).
    private bool m_wasOnline;

    /// This run's options, which its scenes' battle managers share.
    public GameOptions Options { get; } = new GameOptions();

    public BattleSimGame()
    {
        Messages.Subscribe("BattleOver", value => m_ended = (int)value.AsInt());
        Messages.Subscribe("BackToTitle", _ => m_back = true);
    }

    private RunGui? Gui => FindService<RunGui>();

    private ApplicationRun? Run => FindService<ApplicationRun>();

    private ScreenStack? Screens => Gui?.Screens;

    public override void OnStart() => ShowTitle();

    public override void OnUpdate(float deltaTime)
    {
        if (m_back)
        {
            m_back = false;
            m_ended = -1;
            _ = Run?.LoadScene(TitleScene);
            ShowTitle();
            return;
        }

        if ((m_phase == Phase.Battle) && (m_ended >= 0))
        {
            ShowResult(m_ended == 1);
        }

        m_ended = -1;
    }

    public override void OnStop() => Screens?.Clear();

    private void ShowTitle()
    {
        LocalProfiles.Use(FindService<RunSaves>(), null); // local play saves outside any profile
        SetPhase(Phase.Title);
        Screens?.Clear();
        Screen? screen = Screens?.PushDocument(TitleDoc);
        Wire(screen, "fight-btn", StartBattle);
        Wire(screen, "test-btn", StartTest);
        Wire(screen, "online-btn", ShowProfiles);
        Wire(screen, "quit-btn", Quit);
    }

    private void StartTest()
    {
        SetPhase(Phase.Test);
        Screens?.Clear();
        _ = Run?.LoadScene(TestScene); // its BattleManager (test on) pushes the HUD as it starts
    }

    /// Who to play online as: a kept profile for the server, or a new one by name.
    private void ShowProfiles()
    {
        SetPhase(Phase.Profiles);
        Options.Server = OnlineLink.ResolveServer(OnlineLink.DefaultServer);
        List<LocalProfile> kept = LocalProfiles.For(FindService<RunSaves>(), Options.Server);
        Screens?.Clear();
        Screen? screen = Screens?.PushDocument(ProfilesDoc);
        if (screen == null)
        {
            return;
        }

        for (int i = 0; i < ProfileSlots; i++)
        {
            if (screen.FindElement("profile-" + i.ToString(CultureInfo.InvariantCulture)) is Button button)
            {
                bool has = i < kept.Count;
                button.Displayed = has;
                if (has)
                {
                    LocalProfile profile = kept[i];
                    button.Text = $"{profile.Name}   {profile.Wins}-{profile.Losses}";
                    _ = button.AddEventListener(EventType.MouseClick, _ => PlayAs(profile));
                }
            }
        }

        bool none = kept.Count == 0;
        Show(screen, "profile-list", !none);
        Show(screen, "name-panel", none);
        Show(screen, "new-btn", !none);
        SetLabel(screen, "profiles-lead", none ? "Pick a name to play online" : "Play as");
        SetLabel(screen, "profiles-help", "Server: " + Options.Server);
        if ((screen.FindElement("name-field") is TextField field)
            && (Environment.GetEnvironmentVariable("BATTLESIM_NAME") is { Length: > 0 } suggested))
        {
            field.Text = NetProfile.CleanName(suggested); // a playtest's, or a second game's
        }

        Wire(screen, "back-btn", ShowTitle);
        Wire(screen, "new-btn", () =>
        {
            Show(screen, "name-panel", true);
            Show(screen, "new-btn", false);
            SetLabel(screen, "profiles-lead", "A new profile's name");
        });
        Wire(screen, "create-btn", () =>
        {
            string name = NetProfile.CleanName((screen.FindElement("name-field") as TextField)?.Text);
            if (name.Length == 0)
            {
                SetLabel(screen, "profiles-help", "Type a name first");
                return;
            }

            Options.Profile = null;
            Options.NewName = name;
            StartOnline();
        });
    }

    private void PlayAs(LocalProfile profile)
    {
        Options.Profile = profile;
        Options.NewName = null;
        StartOnline();
    }

    private static void Show(Screen screen, string id, bool shown)
    {
        if (screen.FindElement(id) is UIWidget widget)
        {
            widget.Displayed = shown;
        }
    }

    private static void SetLabel(Screen screen, string id, string text)
    {
        if (screen.FindElement(id) is Label label)
        {
            label.Text = text;
        }
    }

    /// The Online scene, as Options says (a profile chosen or a name to make one).
    private void StartOnline()
    {
        m_wasOnline = true;
        SetPhase(Phase.Battle);
        m_ended = -1;
        Screens?.Clear();
        _ = Run?.LoadScene(OnlineScene); // its BattleManager (online on) pushes the HUD as it starts
    }

    private void StartBattle()
    {
        m_wasOnline = false;
        SetPhase(Phase.Battle);
        m_ended = -1;
        Screens?.Clear();
        _ = Run?.LoadScene(BattleScene); // its BattleManager pushes the HUD as it starts
    }

    private void ShowResult(bool won)
    {
        SetPhase(Phase.Result);
        m_result = won ? 1 : 0;
        if (won)
        {
            m_wins++;
        }
        else
        {
            m_losses++;
        }

        Screens?.Clear();
        Screen? screen = Screens?.PushDocument(won ? WinDoc : LoseDoc);
        Wire(screen, "again-btn", m_wasOnline ? StartOnline : StartBattle);
        Wire(screen, "title-btn", BackToTitle);
    }

    /// The Title scene and its screen again, at the next update (as the HUD's Back does).
    private void BackToTitle() => m_back = true;

    private void Quit() => Run?.RequestExit(0);

    private static void Wire(Screen? screen, string id, Action handler) =>
        _ = screen?.FindElement(id)?.AddEventListener(EventType.MouseClick, _ => handler());

    private void SetPhase(Phase phase)
    {
        m_phase = phase;
        m_phaseNumber = (int)phase;
    }
}
