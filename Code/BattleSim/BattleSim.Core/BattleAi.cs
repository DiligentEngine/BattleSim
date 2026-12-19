using System.Collections.Generic;
using System.Linq;

/// The AI's decision for a turn (the enemy's, and the player's side's under Auto; later a server's
/// for a player who lets the clock run out): any of its ready skills, the basic attack when nothing
/// else is ready, but not one whose effect it already has; aimed at itself for a skill on its user,
/// else at a random living enemy. Its own generator, so its choices do not move the battle's.
public static class BattleAi
{
    /// `forcedSkill` (a playtest's) is used whenever the actor has it.
    public static TurnCommand Choose(Battle battle, BattleRng rng, int forcedSkill = -1)
    {
        BattleUnit actor = battle.Unit(battle.Actor);
        Skill[] skills = actor.Card.Skills;
        int skill;
        if ((forcedSkill >= 0) && (forcedSkill < skills.Length) && actor.IsReady(forcedSkill))
        {
            skill = forcedSkill;
        }
        else
        {
            List<int> usable = Enumerable.Range(0, skills.Length)
                .Where(i => actor.IsReady(i) && !AlreadyOn(actor, skills[i]) && !NoOneToHeal(battle, actor, skills[i])).ToList();
            if (usable.Count == 0)
            {
                usable = Enumerable.Range(0, skills.Length).Where(i => skills[i].IsBasic).ToList();
            }
            skill = usable[rng.Next(usable.Count)];
        }

        if (skills[skill].Target == SkillTarget.Self)
        {
            return new TurnCommand(actor.Id, skill, actor.Id);
        }

        List<BattleUnit> enemies = battle.Enemies(actor).Where(u => battle.CanAim(actor, skills[skill], u)).ToList();
        return new TurnCommand(actor.Id, skill, enemies[rng.Next(enemies.Count)].Id);
    }

    // A skill that puts an effect on its user, which the user has already (Harden while hardened):
    // no use until it wears off.
    private static bool AlreadyOn(BattleUnit actor, Skill skill) =>
        (skill.Target == SkillTarget.Self) && (skill.Effect is StatusEffect e) && actor.Has(e.Id);

    // A skill that only mends (heals, heals over time, takes debuffs off), while every living ally
    // is at full health and, for one that takes debuffs off, none has one.
    private static bool NoOneToHeal(Battle battle, BattleUnit actor, Skill skill)
    {
        if (!skill.Actions.All(Mends))
        {
            return false;
        }

        bool cleanses = skill.Actions.Any(a => a.Kind == ActionKind.Cleanse);
        return battle.Living(actor.Team).All(u => (u.Hp >= u.MaxHp) && !(cleanses && u.Effects.Any(e => e.Effect.IsDebuff)));
    }

    private static bool Mends(SkillAction a) =>
        (a.Kind == ActionKind.Heal) || (a.Kind == ActionKind.Cleanse)
        || ((a.Kind == ActionKind.ApplyEffect) && (a.Effect is StatusEffect e) && (e.Stat == Stat.Hp) && (e.Amount > 0));
}
