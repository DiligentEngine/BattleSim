using Diligent.Scenes;

public sealed partial class BattleManager
{
    /// Who decides a fighter's turn (the original's BattleCardController, with its player and AI
    /// controllers): told as the turn starts, each frame while it is deciding, and as the turn ends
    /// or is handed to the other (Auto switched mid-turn). Deciding ends in Use.
    private interface ITurnController
    {
        void TurnStarted(Fighter actor);

        void TurnUpdate(Scene scene, Fighter actor, float deltaTime);

        void TurnEnded(Fighter actor);
    }

    /// The player's hand: the actor's skills on the HUD (the first chosen, as the original chose
    /// it), a click on a skill choosing it and a click on a target using it.
    private sealed class PlayerController(BattleManager battle) : ITurnController
    {
        public void TurnStarted(Fighter actor)
        {
            battle.SetPhase(Phase.Choosing);
            battle.ShowSkills(actor);
            battle.Choose(0);
        }

        public void TurnUpdate(Scene scene, Fighter actor, float deltaTime) => battle.Point(scene);

        public void TurnEnded(Fighter actor) => battle.Release();
    }

    /// The AI: a skill and a target chosen as the turn starts and the target marked while it
    /// thinks, so the player sees what is coming (a guard on itself marks nothing), then used after
    /// `aiWait` of scene time (the original compared the clock's seconds, which wrap every minute,
    /// and stalled at the turn of one).
    private sealed class AiController(BattleManager battle) : ITurnController
    {
        private float m_wait;
        private int m_choice;
        private Fighter? m_target;

        public void TurnStarted(Fighter actor)
        {
            battle.SetPhase(Phase.AiWait);
            battle.HideSkills();
            battle.SetText("hint", actor.Name + " is thinking...");
            m_wait = battle.m_aiWait;
            m_choice = battle.AiSkill(actor);
            m_target = (actor.Card.Skills[m_choice].Target == SkillTarget.Self) ? actor : battle.AiTarget(actor);
            if (!ReferenceEquals(m_target, actor))
            {
                m_target?.SetTargetable(true);
            }
        }

        public void TurnUpdate(Scene scene, Fighter actor, float deltaTime)
        {
            m_wait -= deltaTime;
            if (m_wait > 0.0f)
            {
                return;
            }

            Fighter? target = ((m_target != null) && !m_target.IsDead) ? m_target : battle.AiTarget(actor);
            m_target = null;
            if (target != null)
            {
                battle.Use(actor, m_choice, target);
            }
        }

        public void TurnEnded(Fighter actor)
        {
            m_target = null;
            battle.Release();
        }
    }

    /// A turn let go of: nothing marked or lit, the skills put away.
    private void Release()
    {
        foreach (Fighter f in m_fighters)
        {
            f.SetTargetable(false);
        }

        Hover(null);
        HideSkills();
    }
}
