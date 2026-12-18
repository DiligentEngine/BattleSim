using System;
using System.Linq;

/// Who a skill is aimed at (the original's SkillTarget): what the player clicks, the AI picks
/// and the move plays toward. What it then does is its actions'.
public enum SkillTarget
{
    SingleEnemy,
    AllEnemies,

    /// Its user (a guard).
    Self,
}

/// Whom one of a skill's actions acts on.
public enum ActionTarget
{
    /// The one the skill is aimed at (for a skill on all enemies: every living enemy).
    Aimed,
    AllEnemies,
    Caster,
    AllAllies,
    RandomEnemy,
}

public enum ActionKind
{
    Damage,
    Heal,

    /// Puts a status effect (Effect) on.
    ApplyEffect,
}

/// What an action's Value is a share of.
public enum ActionScale
{
    CasterAttack,
    CasterMaxHp,
    TargetMaxHp,

    /// The damage the skill's actions before it dealt.
    DamageDealt,

    /// Value itself.
    Flat,
}

/// One step of a skill (the old GameOfCards' SkillAction): on whom, what, how much (Value times
/// its Scale), with what chance (rolled on the battle's seeded generator), and for ApplyEffect
/// the effect. "Bite, then heal for a tenth of the damage" or "two to five hits" are rows of these.
public sealed record SkillAction(ActionKind Kind, ActionTarget Target, float Value,
    ActionScale Scale = ActionScale.CasterAttack, float Chance = 1.0f, StatusEffect? Effect = null)
{
    public static SkillAction Hit(float modifier, ActionTarget target = ActionTarget.Aimed) =>
        new SkillAction(ActionKind.Damage, target, modifier);

    public static SkillAction Apply(StatusEffect effect, ActionTarget target = ActionTarget.Caster) =>
        new SkillAction(ActionKind.ApplyEffect, target, 0.0f, ActionScale.Flat, 1.0f, effect);
}

/// A skill (the original's Skill): its name, its description, whom it is aimed at, and its
/// actions in order. The icon id is the original's frame in its skill sheet, kept for the record.
public sealed record Skill(string Name, string Description, SkillTarget Target, SkillAction[] Actions, int IconId)
{
    /// A skill of one hit of `modifier` times the attack (the original's every skill).
    public Skill(string name, string description, SkillTarget target, float modifier, int iconId)
        : this(name, description, target,
            [SkillAction.Hit(modifier, (target == SkillTarget.AllEnemies) ? ActionTarget.AllEnemies : ActionTarget.Aimed)],
            iconId)
    {
    }

    /// Its first hit's modifier, for its description (0 for a skill that deals nothing).
    public float Modifier => Actions.FirstOrDefault(a => a.Kind == ActionKind.Damage)?.Value ?? 0.0f;

    /// The first effect it puts on, if it puts one on.
    public StatusEffect? Effect => Actions.FirstOrDefault(a => a.Kind == ActionKind.ApplyEffect)?.Effect;
}

/// A stat an effect moves.
public enum Stat
{
    Attack,
    Defense,
    Speed,
}

/// A buff or debuff (the old games' StatusEffectType rows): it moves Stat by Amount until Turns of
/// its holder's own turns have begun. One of the same Id put on again renews it (they do not
/// stack). The game shows it by its Id (an icon on the holder's card: Icons.ForEffect).
public sealed record StatusEffect(string Id, string Name, Stat Stat, int Amount, int Turns)
{
    public bool IsDebuff => Amount < 0;
}

/// The effects the skills put on.
public static class Effects
{
    public static readonly StatusEffect Hardened =
        new StatusEffect("hardened", "Hardened", Stat.Defense, 30, 2);
}

/// A fighter's card (the original's Card and its five subclasses in Cards/): base stats and four
/// skills, with the original's numbers, names and modifiers.
public sealed record Card(string Name, int Hp, int Attack, int Defense, int Speed, Skill[] Skills)
{
    private const string CrushText = "Deals a heavy blow to the target.";

    private static Skill Crush(int icon) =>
        new Skill("Crush", CrushText, SkillTarget.SingleEnemy, 2.0f, icon);

    /// Pip, the little dragon, in Julius's place (Julius's numbers): the first of the roster the
    /// new models bring, which replace the original's cards one by one as they are made.
    public static readonly Card Pip = new Card("Pip", 150, 50, 50, 50,
    [
        new Skill("Slash", "Rakes the enemy with its claws.", SkillTarget.SingleEnemy, 2.0f, 3),
        new Skill("Bite", "Bites the enemy.", SkillTarget.SingleEnemy, 2.2f, 7),
        new Skill("Dragon Beam", "Charges a beam of fire and lets it loose on the enemy.",
            SkillTarget.SingleEnemy, 3.0f, 8),
    ]);

    public static readonly Card Thor = new Card("Thor", 140, 55, 55, 55,
    [
        new Skill("Ragnarok", "Attacks all enemies with brimstone and fire.",
            SkillTarget.AllEnemies, 3.0f, 6),
        Crush(13), Crush(14), Crush(15),
    ]);

    /// The Slime, now animated: the original's Lick became Bounce (its modifier kept), and its
    /// three Crushes one Goo Spit.
    public static readonly Card Slime = new Card("Slime", 100, 35, 35, 35,
    [
        new Skill("Bounce", "Bounces into the enemy.", SkillTarget.SingleEnemy, 1.5f, 4),
        new Skill("Goo Spit", "Spits a glob of goo at the enemy.", SkillTarget.SingleEnemy, 2.0f, 10),
    ]);

    /// The Rune Golem, now animated: Ground Slam shakes every enemy, Rock Throw flings a fist at one.
    /// Harden guards it: defense up for its next two turns.
    public static readonly Card Golem = new Card("Golem", 120, 45, 50, 25,
    [
        new Skill("Ground Slam", "Hammers the ground: a quake under every enemy.", SkillTarget.AllEnemies, 1.5f, 5),
        new Skill("Rock Throw", "Flings a stone fist at the enemy.", SkillTarget.SingleEnemy, 2.2f, 16),
        new Skill("Harden", "Hardens its stone: defense up for two turns.", SkillTarget.Self,
            [SkillAction.Apply(Effects.Hardened)], 17),
    ]);

    public static readonly Card Bat = new Card("Bat", 100, 40, 25, 40,
    [
        new Skill("Bite", "Bites the enemy to inflict damage.", SkillTarget.SingleEnemy, 1.1f, 2),
        Crush(19), Crush(20), Crush(21),
    ]);

    /// A card by its name (a Fighter's `card` property); Slime for a name it does not know.
    public static Card Named(string name) => name switch
    {
        "Pip" or "Julius" => Pip,
        "Thor" => Thor,
        "Golem" => Golem,
        "Bat" => Bat,
        _ => Slime,
    };
}

/// The original's BattleGlobals.
public static class BattleGlobals
{
    public const int MinDamage = 5;
    public const int MaxDamage = 200;
    public const int MaxHp = 300;

    /// What a hit of `damage` takes from a target of `defense` (the original's GetDamageReceived).
    public static int DamageReceived(int damage, int defense) =>
        Math.Clamp(damage - defense, MinDamage, MaxDamage);

    /// What `attack` with a skill of `modifier` deals before the target's defense. The original
    /// dealt the bare attack whatever the skill; here the skill's modifier counts.
    public static int DamageDealt(int attack, float modifier) =>
        (int)MathF.Round(attack * modifier, MidpointRounding.AwayFromZero);
}
