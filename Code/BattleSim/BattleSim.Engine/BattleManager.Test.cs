using System.Collections.Generic;
using System.Linq;
using Diligent.Behavior;
using Diligent.Engine.GUI;
using Diligent.GUI;
using Diligent.Scenes;

/// The test scene's side of the BattleManager (`test` on): the scene holds every card of the
/// roster on each side, and only the two picked are on: your unit (side 0) and its target
/// (side 1), in a practice battle (Battle.Practice: your unit acts every turn, no cooldowns, no
/// deaths, everyone back to full each turn, the target's turns passing so its burns tick). The
/// HUD's test panel picks them; a new pick starts the practice afresh, once any move playing has
/// finished. The picks are kept for the run's next visit.
public sealed partial class BattleManager
{
    /// The test scene: a practice battle over the two picked fighters.
    [BehaviorProperty]
    private bool m_test;

    /// The first visit's picks, for a playtest (empty: Pip on the Golem); the panel's picks are
    /// kept from then on. In the test scene the forced skill (`aiSkill`) is your unit's on Auto.
    [BehaviorProperty]
    private string m_mine = "";

    [BehaviorProperty]
    private string m_target = "";

    /// Auto from the start, for a playtest.
    [BehaviorProperty]
    private bool m_autoStart;

    private static string s_mine = "Pip";
    private static string s_target = "Golem";
    private static bool s_picked;
    private bool m_restart;

    private const int PickSlots = 16;

    /// Your unit and its target, the others turned off: false until every fighter has started.
    private bool GatherTest(Scene scene)
    {
        if (!s_picked)
        {
            s_mine = (m_mine.Length > 0) ? m_mine : s_mine;
            s_target = (m_target.Length > 0) ? m_target : s_target;
            s_auto |= m_autoStart;
        }

        List<Fighter> all = Fighter.In(scene).ToList();
        if (all.Count < 2 * Card.Roster.Length)
        {
            return false;
        }

        Fighter mine = all.FirstOrDefault(f => (f.Team == 0) && (f.Card.Name == s_mine))
            ?? all.First(f => f.Team == 0);
        Fighter target = all.FirstOrDefault(f => (f.Team == 1) && (f.Card.Name == s_target))
            ?? all.First(f => f.Team == 1);
        foreach (Fighter f in all)
        {
            scene.SetActive(f.Entity, (f == mine) || (f == target));
        }

        m_fighters.Clear();
        m_fighters.Add(mine);
        m_fighters.Add(target);
        return true;
    }

    /// The test panel: shown in the test scene only, its buttons named after the roster.
    private void ShowTestPanel()
    {
        if (Hud("test-panel") is UIWidget panel)
        {
            panel.Displayed = m_test;
        }

        if (!m_test)
        {
            return;
        }

        foreach ((string side, bool mine) in new[] { ("mine", true), ("target", false) })
        {
            for (int i = 0; i < PickSlots; i++)
            {
                if (Hud(side + "-" + i.ToString(System.Globalization.CultureInfo.InvariantCulture)) is not Button b)
                {
                    continue;
                }

                bool has = i < Card.Roster.Length;
                b.Displayed = has;
                if (has)
                {
                    string name = Card.Roster[i].Name;
                    b.Text = name;
                    _ = b.AddEventListener(EventType.MouseClick, _ => Pick(mine, name));
                }
            }
        }

        MarkPicks();
    }

    private void MarkPicks()
    {
        foreach ((string side, string picked) in new[] { ("mine", s_mine), ("target", s_target) })
        {
            for (int i = 0; i < System.Math.Min(PickSlots, Card.Roster.Length); i++)
            {
                if (Hud(side + "-" + i.ToString(System.Globalization.CultureInfo.InvariantCulture)) is UIWidget b)
                {
                    if (Card.Roster[i].Name == picked)
                    {
                        b.AddClass("on");
                    }
                    else
                    {
                        b.RemoveClass("on");
                    }
                }
            }
        }
    }

    private void Pick(bool mine, string name)
    {
        s_picked = true;
        if (mine)
        {
            s_mine = name;
        }
        else
        {
            s_target = name;
        }

        MarkPicks();
        m_restart = true; // at once while choosing, or once the move playing ends
    }

    /// A fresh practice over the new picks.
    private void RestartTest(Scene scene)
    {
        m_restart = false;
        Fighter? actor = m_actor;
        if (actor != null)
        {
            m_control?.TurnEnded(actor);
            actor.SetTurn(false);
        }

        m_control = null;
        m_actor = null;
        Hover(null);
        HideSkills();
        foreach (Fighter f in m_fighters)
        {
            f.SetTargetable(false);
            f.ShowEffects([]);
        }

        if (!GatherTest(scene))
        {
            return;
        }

        StartBattle();
        foreach (Fighter f in m_fighters)
        {
            f.ShowEffects([]);
            f.ResetHp(UnitOf(f).Hp);
        }

        SetPhase(Phase.Starting);
        m_wait = 0.3f;
    }

    /// In practice everyone is back to full as each turn begins: the plates told so.
    private void SyncPracticeHp()
    {
        if ((m_battle == null) || !m_battle.Practice)
        {
            return;
        }

        foreach (Fighter f in m_fighters)
        {
            f.ResetHp(UnitOf(f).Hp);
        }
    }
}
