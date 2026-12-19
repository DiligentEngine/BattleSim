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

    /// The player's hand: the actor's skills on the HUD (the first ready one chosen, as the original
    /// chose its first), a click on a ready skill choosing it and a click on a target using it.
    private sealed class PlayerController(BattleManager battle) : ITurnController
    {
        public void TurnStarted(Fighter actor)
        {
            battle.SetPhase(Phase.Choosing);
            battle.ShowSkills(actor);
            battle.Choose(battle.FirstReady(actor));
        }

        public void TurnUpdate(Scene scene, Fighter actor, float deltaTime) => battle.Point(scene);

        public void TurnEnded(Fighter actor) => battle.Release();
    }

    /// The AI (BattleAi): its command chosen as the turn starts and its target marked while it
    /// thinks, so the player sees what is coming (a guard on itself marks nothing), then played
    /// after `aiWait` of scene time (the original compared the clock's seconds, which wrap every
    /// minute, and stalled at the turn of one). An enemy uses `aiSkill` when a playtest sets it.
    private sealed class AiController(BattleManager battle) : ITurnController
    {
        private float m_wait;
        private TurnCommand m_command;

        public void TurnStarted(Fighter actor)
        {
            battle.SetPhase(Phase.AiWait);
            battle.HideSkills();
            battle.SetText("hint", actor.Name + " is thinking...");
            m_wait = battle.m_aiWait;
            m_command = BattleAi.Choose(battle.m_battle!, battle.m_aiRng, (actor.IsPlayer && !battle.m_test) ? -1 : battle.m_aiSkill);
            if (m_command.Target != m_command.Actor)
            {
                battle.m_fighters[m_command.Target].SetTargetable(true);
            }
        }

        public void TurnUpdate(Scene scene, Fighter actor, float deltaTime)
        {
            m_wait -= deltaTime;
            if (m_wait > 0.0f)
            {
                return;
            }

            battle.Submit(m_command);
        }

        public void TurnEnded(Fighter actor) => battle.Release();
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
