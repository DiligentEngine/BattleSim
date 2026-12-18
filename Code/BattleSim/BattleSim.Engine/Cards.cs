using System;

/// Who a skill hits (the original's SkillTarget; only the two the cards use are played).
public enum SkillTarget
{
    SingleEnemy,
    AllEnemies,

    /// Its user (a guard: DefenseUp for Turns of its own turns).
    Self,
}

/// A skill (the original's Skill): its name, its description, who it hits, and its modifier, the
/// attack's multiplier. The icon id is the original's frame in its skill sheet, kept for the
/// record: the buttons here show the skill's name. A skill on its user (Self) deals nothing: it
/// raises its user's defense by DefenseUp until Turns of its own turns have begun.
public sealed record Skill(string Name, string Description, SkillTarget Target, float Modifier,
    int IconId, int DefenseUp = 0, int Turns = 0);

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
        new Skill("Harden", "Hardens its stone: defense up for two turns.", SkillTarget.Self, 0.0f, 17,
            DefenseUp: 30, Turns: 2),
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
