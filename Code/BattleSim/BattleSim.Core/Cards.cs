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

    /// Every living ally but the caster (whose own bar empties as its turn ends).
    OtherAllies,

    /// The living ally (the caster too) with the least of its max HP left; on a tie, the first
    /// in the row.
    WeakestAlly,
}

public enum ActionKind
{
    Damage,
    Heal,

    /// Puts a status effect (Effect) on.
    ApplyEffect,

    /// Fills the target's turn bar by Value of what a round of its speed fills (0.5: half a
    /// round's): it acts sooner.
    Hasten,

    /// Takes every debuff (a status effect with a negative amount) off.
    Cleanse,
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
///
/// Cooldown: it is ready every Cooldown of its user's own turns (used on one turn, ready again
/// Cooldown turns later); 0 is a basic attack, always ready. Every card has one, so a unit always
/// has something to do.
public sealed record Skill(string Name, string Description, SkillTarget Target, SkillAction[] Actions, int IconId,
    int Cooldown = 0)
{
    /// A skill of one hit of `modifier` times the attack (the original's every skill).
    public Skill(string name, string description, SkillTarget target, float modifier, int iconId, int cooldown = 0)
        : this(name, description, target,
            [SkillAction.Hit(modifier, (target == SkillTarget.AllEnemies) ? ActionTarget.AllEnemies : ActionTarget.Aimed)],
            iconId, cooldown)
    {
    }

    public bool IsBasic => Cooldown == 0;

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

    /// Hit points over time: as each of its holder's turns begins, Amount per cent of its max HP
    /// (a burn when negative, regeneration when positive), defense ignored.
    Hp,

    /// Taunting (Amount unused): while its holder lives, its enemies' single-target skills can be
    /// aimed only at it (or another taunting unit).
    Taunt,

    /// Stunned (Amount unused): when its holder's turn comes, it does nothing (the stun counts as
    /// a debuff, though its Amount is 0).
    Stun,
}

/// A buff or debuff (the old games' StatusEffectType rows): it moves Stat by Amount until Turns of
/// its holder's own turns have begun. One of the same Id put on again renews it (they do not
/// stack). The game shows it by its Id (an icon on the holder's card: Icons.ForEffect).
public sealed record StatusEffect(string Id, string Name, Stat Stat, int Amount, int Turns)
{
    public bool IsDebuff => (Amount < 0) || (Stat == Stat.Stun);
}

/// The effects the skills put on.
public static class Effects
{
    public static readonly StatusEffect Hardened =
        new StatusEffect("hardened", "Hardened", Stat.Defense, 30, 2);

    public static readonly StatusEffect Weakened =
        new StatusEffect("weakened", "Weakened", Stat.Attack, -10, 2);

    public static readonly StatusEffect Shielded =
        new StatusEffect("shielded", "Shielded", Stat.Defense, 20, 2);

    public static readonly StatusEffect Slowed =
        new StatusEffect("slowed", "Slowed", Stat.Speed, -15, 2);
    public static readonly StatusEffect Burned =
        new StatusEffect("burned", "Burned", Stat.Hp, -8, 2);
    public static readonly StatusEffect Blessed =
        new StatusEffect("blessed", "Blessed", Stat.Attack, 13, 2);

    /// Thistle's Curl Up: its quills out, defense up.
    public static readonly StatusEffect Curled =
        new StatusEffect("curled", "Curled up", Stat.Defense, 20, 2);

    /// Thistle's Curl Up: enemies must aim their single-target skills at it.
    public static readonly StatusEffect Taunting =
        new StatusEffect("taunting", "Taunting", Stat.Taunt, 0, 2);

    /// Puffcap's Snooze Spores: fast asleep, its next turn lost.
    public static readonly StatusEffect Asleep =
        new StatusEffect("asleep", "Asleep", Stat.Stun, 0, 1);

    /// Wisp's Mend: lantern light that heals a share of max HP at the start of each turn.
    public static readonly StatusEffect Mending =
        new StatusEffect("mending", "Mending", Stat.Hp, 8, 2);
    public static readonly StatusEffect Soaked =
        new StatusEffect("soaked", "Soaked", Stat.Defense, -15, 2);
}

/// A fighter's card (the original's Card and its five subclasses in Cards/): base stats and up to
/// four skills, its basic attack (cooldown 0) among them. The numbers began as the original's and
/// are tuned with the battle simulator (BattleSim.Core.Tests' BalanceTests): in random 3-against-3
/// battles of the roster with the AI on both sides, no card should win much more than half.
public sealed record Card(string Name, int Hp, int Attack, int Defense, int Speed, Skill[] Skills)
{
    /// Pip, the little dragon, in Julius's place (a quick striker): Slash its basic attack, Bite
    /// every other turn, the Dragon Beam its big one.
    public static readonly Card Pip = new Card("Pip", 160, 50, 30, 50,
    [
        new Skill("Slash", "Rakes the enemy with its claws.", SkillTarget.SingleEnemy, 1.6f, 3),
        new Skill("Bite", "Bites the enemy.", SkillTarget.SingleEnemy, 2.0f, 7, cooldown: 2),
        new Skill("Dragon Beam", "Charges a beam of fire and lets it loose on the enemy.",
            SkillTarget.SingleEnemy, 2.8f, 8, cooldown: 3),
    ]);

    /// The Slime: the original's Lick became Bounce (its modifier kept), and its three Crushes one
    /// Goo Spit.
    public static readonly Card Slime = new Card("Slime", 195, 48, 36, 46,
    [
        new Skill("Bounce", "Bounces into the enemy.", SkillTarget.SingleEnemy, 1.7f, 4),
        new Skill("Goo Spit", "Spits a glob of goo at the enemy.", SkillTarget.SingleEnemy, 2.3f, 10, cooldown: 2),
    ]);

    /// The Rune Golem: Ground Slam shakes every enemy, Rock Throw (its basic attack) flings a fist at
    /// one, Harden guards it: defense up for its next two turns.
    public static readonly Card Golem = new Card("Golem", 220, 48, 52, 34,
    [
        new Skill("Ground Slam", "Hammers the ground: a quake under every enemy.", SkillTarget.AllEnemies, 1.2f, 5,
            cooldown: 3),
        new Skill("Rock Throw", "Flings a stone fist at the enemy.", SkillTarget.SingleEnemy, 1.8f, 16),
        new Skill("Harden", "Hardens its stone: defense up for two turns.", SkillTarget.Self,
            [SkillAction.Apply(Effects.Hardened)], 17, Cooldown: 3),
    ]);

    /// The Bat (fast and fragile): Swoop its basic attack, Screech weakens every enemy's attack,
    /// Drain bites one and heals it by half the damage dealt.
    public static readonly Card Bat = new Card("Bat", 150, 52, 24, 60,
    [
        new Skill("Swoop", "Dives on the enemy, claws first.", SkillTarget.SingleEnemy, 1.6f, 2),
        new Skill("Screech", "Screeches at every enemy: their attack down for two turns.", SkillTarget.AllEnemies,
            [SkillAction.Hit(0.8f), SkillAction.Apply(Effects.Weakened, ActionTarget.AllEnemies)], 20, Cooldown: 4),
        new Skill("Drain", "Bites the enemy and drinks: heals by half the damage dealt.", SkillTarget.SingleEnemy,
            [SkillAction.Hit(1.9f), new SkillAction(ActionKind.Heal, ActionTarget.Caster, 0.5f, ActionScale.DamageDealt)],
            21, Cooldown: 3),
    ]);

    /// Bramble, the mossy turtle (the tank): Shell Bash its basic attack, Guard shields every ally,
    /// Spin Attack whirls into every enemy.
    public static readonly Card Bramble = new Card("Bramble", 230, 46, 44, 38,
    [
        new Skill("Shell Bash", "Rams the enemy with its shell.", SkillTarget.SingleEnemy, 1.8f, 22),
        new Skill("Guard", "Braces its shell: every ally's defense up for two turns.", SkillTarget.Self,
            [SkillAction.Apply(Effects.Shielded, ActionTarget.AllAllies)], 23, Cooldown: 4),
        new Skill("Spin Attack", "Spins in its shell into every enemy.", SkillTarget.AllEnemies, 1.3f, 24, cooldown: 3),
    ]);

    /// Fennel, the leaf-tailed fox kit (the healer): Leaf Swipe its basic attack, Heal mends every
    /// ally, Pollen Puff slows every enemy.
    public static readonly Card Fennel = new Card("Fennel", 170, 46, 32, 52,
    [
        new Skill("Leaf Swipe", "Whips the enemy with its leaf tail.", SkillTarget.SingleEnemy, 1.7f, 25),
        new Skill("Heal", "Sweeps its leaf over its friends: heals every ally.", SkillTarget.Self,
            [new SkillAction(ActionKind.Heal, ActionTarget.AllAllies, 0.7f)], 26, Cooldown: 3),
        new Skill("Pollen Puff", "Shakes a cloud of pollen over every enemy: their speed down for two turns.",
            SkillTarget.AllEnemies, [SkillAction.Hit(0.7f), SkillAction.Apply(Effects.Slowed, ActionTarget.AllEnemies)], 27,
            Cooldown: 4),
    ]);

    /// The cards the roster has, for the simulator.
    /// Ripple, the axolotl water mage (area damage): Splash its basic attack, Soak drenches one
    /// enemy (its defense down), Tidal Wave hits every enemy.
    public static readonly Card Ripple = new Card("Ripple", 175, 52, 32, 48,
    [
        new Skill("Splash", "Flings a ball of water at the enemy.", SkillTarget.SingleEnemy, 1.7f, 28),
        new Skill("Soak", "Drenches the enemy: its defense down for two turns.", SkillTarget.SingleEnemy,
            [SkillAction.Hit(1.7f), SkillAction.Apply(Effects.Soaked, ActionTarget.Aimed)], 29, Cooldown: 3),
        new Skill("Tidal Wave", "Calls a wave over every enemy.", SkillTarget.AllEnemies, 1.4f, 30, cooldown: 4),
    ]);

    /// Ember, the fire salamander (damage over time): Flick its basic attack, Fire Spit sets one
    /// enemy burning, Flare scorches every enemy and may set them burning.
    public static readonly Card Ember = new Card("Ember", 170, 52, 32, 50,
    [
        new Skill("Flick", "Flicks a glowing ember at the enemy.", SkillTarget.SingleEnemy, 1.7f, 31),
        new Skill("Fire Spit", "Spits fire at the enemy: it burns for two turns.", SkillTarget.SingleEnemy,
            [SkillAction.Hit(1.5f), SkillAction.Apply(Effects.Burned, ActionTarget.Aimed)], 32, Cooldown: 3),
        new Skill("Flare", "Flares up, scorching every enemy: each may catch fire.", SkillTarget.AllEnemies,
            [SkillAction.Hit(1.0f), new SkillAction(ActionKind.ApplyEffect, ActionTarget.AllEnemies, 0.0f, ActionScale.Flat, 0.5f, Effects.Burned)],
            33, Cooldown: 4),
    ]);

    /// Salamite, the little salamander with a fiery tail (a quick striker, frail): Nip its basic
    /// attack, Flame Spit sets one enemy burning, Tail Flare sweeps its flame over every enemy.
    public static readonly Card Salamite = new Card("Salamite", 145, 54, 27, 58,
    [
        new Skill("Nip", "Darts in and nips the enemy.", SkillTarget.SingleEnemy, 1.6f, 7),
        new Skill("Flame Spit", "Spits a flame at the enemy: it burns for two turns.", SkillTarget.SingleEnemy,
            [SkillAction.Hit(1.5f), SkillAction.Apply(Effects.Burned, ActionTarget.Aimed)], 32, Cooldown: 3),
        new Skill("Tail Flare", "Rears up and sweeps its tail's flame over every enemy.", SkillTarget.AllEnemies, 1.2f, 33,
            cooldown: 4),
    ]);

    /// Axolittle, the little axolotl dragon (a light support): Tail Slap its basic attack, Bubble Shot
    /// slows one enemy, Healing Mist mends every ally a little and keeps mending them.
    public static readonly Card Axolittle = new Card("Axolittle", 168, 49, 31, 53,
    [
        new Skill("Tail Slap", "Slaps the enemy with its finned tail.", SkillTarget.SingleEnemy, 1.6f, 28),
        new Skill("Bubble Shot", "Blows a bubble at the enemy: its speed down for two turns.", SkillTarget.SingleEnemy,
            [SkillAction.Hit(1.6f), SkillAction.Apply(Effects.Slowed, ActionTarget.Aimed)], 29, Cooldown: 3),
        new Skill("Healing Mist", "Breathes a mist over its friends: heals every ally a little, and keeps healing them for two turns.",
            SkillTarget.Self,
            [new SkillAction(ActionKind.Heal, ActionTarget.AllAllies, 0.11f, ActionScale.TargetMaxHp),
             SkillAction.Apply(Effects.Mending, ActionTarget.AllAllies)], 50, Cooldown: 4),
    ]);

    /// Serpibloom, the gentle serpent with a budding bloom (a controller): Vine Snap its basic
    /// attack, Entangle weakens one enemy, Pollen Burst hits every enemy and may weaken each.
    public static readonly Card Serpibloom = new Card("Serpibloom", 168, 51, 31, 52,
    [
        new Skill("Vine Snap", "Strikes the enemy like a whip.", SkillTarget.SingleEnemy, 1.7f, 25),
        new Skill("Entangle", "Tangles the enemy in vines: its attack down for two turns.", SkillTarget.SingleEnemy,
            [SkillAction.Hit(1.5f), SkillAction.Apply(Effects.Weakened, ActionTarget.Aimed)], 26, Cooldown: 3),
        new Skill("Pollen Burst", "Its bud bursts with pollen over every enemy: each may be weakened.", SkillTarget.AllEnemies,
            [SkillAction.Hit(1.15f), new SkillAction(ActionKind.ApplyEffect, ActionTarget.AllEnemies, 0.0f, ActionScale.Flat, 0.5f, Effects.Weakened)],
            27, Cooldown: 4),
    ]);

    /// Glimmer, the star fawn (support): Star Kick its basic attack, Blessing raises every ally's
    /// attack, Starfall rains stars on every enemy and hastens the rest of its team.
    public static readonly Card Glimmer = new Card("Glimmer", 170, 47, 33, 54,
    [
        new Skill("Star Kick", "Kicks the enemy with starlit hooves.", SkillTarget.SingleEnemy, 1.7f, 46),
        new Skill("Blessing", "Blesses every ally: their attack up for two turns.", SkillTarget.Self,
            [SkillAction.Apply(Effects.Blessed, ActionTarget.AllAllies)], 47, Cooldown: 3),
        new Skill("Starfall", "Rains stars on every enemy; the rest of the team acts sooner.", SkillTarget.AllEnemies,
            [SkillAction.Hit(1.1f, ActionTarget.AllEnemies), new SkillAction(ActionKind.Hasten, ActionTarget.OtherAllies, 0.5f, ActionScale.Flat)],
            48, Cooldown: 4),
    ]);

    /// Thistle, the hedgehog (the taunt tank): Roll its basic attack, Curl Up raises its defense
    /// and draws every enemy's single-target attacks onto it, Quill Burst hits every enemy.
    public static readonly Card Thistle = new Card("Thistle", 210, 46, 44, 40,
    [
        new Skill("Roll", "Rolls into the enemy in a prickly ball.", SkillTarget.SingleEnemy, 1.7f, 52),
        new Skill("Curl Up", "Curls up, quills out: its defense up, and enemies must aim their attacks at it, for two turns.",
            SkillTarget.Self, [SkillAction.Apply(Effects.Curled), SkillAction.Apply(Effects.Taunting)], 53, Cooldown: 4),
        new Skill("Quill Burst", "Bursts its quills over every enemy.", SkillTarget.AllEnemies, 1.2f, 54, cooldown: 3),
    ]);

    /// Puffcap, the sleepy mushroom sprite (control): Bonk its basic attack, Snooze Spores puts one
    /// enemy to sleep (its next turn lost), Spore Cloud hits every enemy.
    public static readonly Card Puffcap = new Card("Puffcap", 179, 50, 35, 48,
    [
        new Skill("Bonk", "Bonks the enemy with its cap.", SkillTarget.SingleEnemy, 1.7f, 55),
        new Skill("Snooze Spores", "Puffs sleepy spores at the enemy: it falls asleep and loses its next turn.", SkillTarget.SingleEnemy,
            [SkillAction.Hit(1.3f), SkillAction.Apply(Effects.Asleep, ActionTarget.Aimed)], 56, Cooldown: 3),
        new Skill("Spore Cloud", "Shakes a cloud of spores over every enemy.", SkillTarget.AllEnemies, 1.2f, 57, cooldown: 3),
    ]);

    /// Wisp, the lantern spirit (healer and cleanser): Spook its basic attack, Mend heals the
    /// most hurt ally and keeps healing it, Purify takes every debuff off the team.
    public static readonly Card Wisp = new Card("Wisp", 170, 47, 32, 52,
    [
        new Skill("Spook", "Spooks the enemy with a ghostly fright.", SkillTarget.SingleEnemy, 1.7f, 49),
        new Skill("Mend", "Mends the most hurt ally, and its lantern light keeps healing it for two turns.", SkillTarget.Self,
            [new SkillAction(ActionKind.Heal, ActionTarget.WeakestAlly, 0.4f, ActionScale.TargetMaxHp),
             SkillAction.Apply(Effects.Mending, ActionTarget.WeakestAlly)], 50, Cooldown: 3),
        new Skill("Purify", "Purifies every ally: takes their debuffs off and heals them a little.", SkillTarget.Self,
            [new SkillAction(ActionKind.Cleanse, ActionTarget.AllAllies, 0.0f, ActionScale.Flat),
             new SkillAction(ActionKind.Heal, ActionTarget.AllAllies, 0.2f, ActionScale.TargetMaxHp)], 51, Cooldown: 4),
    ]);

    /// The Elementals: one creature in four elements, each a card of its own on the same three
    /// skills (a bolt, a charged shot that leaves the element's mark, a surge over every enemy),
    /// its stats leaning its element's way: fire hits hardest, water steadiest, earth sturdiest,
    /// air fastest. Fire burns, water soaks (defense down), earth crushes (attack down), air
    /// slows.
    public static readonly Card FireElemental = Elemental("Fire", 165, 54, 30, 50,
        ("Flame Bolt", "Hurls a bolt of flame at the enemy."),
        ("Scorch", "Scorches the enemy: it burns for two turns.", 1.5f, Effects.Burned),
        ("Inferno", "Engulfs every enemy in flame."), 1.3f, 34);

    public static readonly Card WaterElemental = Elemental("Water", 180, 50, 34, 48,
        ("Water Bolt", "Hurls a bolt of water at the enemy."),
        ("Drench", "Drenches the enemy: its defense down for two turns.", 1.7f, Effects.Soaked),
        ("Torrent", "Pours a torrent over every enemy."), 1.4f, 37);

    public static readonly Card EarthElemental = Elemental("Earth", 200, 48, 42, 40,
        ("Stone Bolt", "Hurls a chunk of stone at the enemy."),
        ("Crush", "Crushes the enemy under stone: its attack down for two turns.", 1.8f, Effects.Weakened),
        ("Quake", "Shakes the ground under every enemy."), 1.4f, 40);

    public static readonly Card AirElemental = Elemental("Air", 160, 50, 28, 58,
        ("Gust", "Hurls a blast of wind at the enemy."),
        ("Squall", "Buffets the enemy with a squall: its speed down for two turns.", 1.4f, Effects.Slowed),
        ("Cyclone", "Whirls a cyclone through every enemy."), 1.2f, 43);

    private static Card Elemental(string element, int hp, int attack, int defense, int speed,
        (string Name, string Text) bolt, (string Name, string Text, float Modifier, StatusEffect Mark) imbue,
        (string Name, string Text) surge, float surgeModifier, int firstId) =>
        new Card(element + " Elemental", hp, attack, defense, speed,
        [
            new Skill(bolt.Name, bolt.Text, SkillTarget.SingleEnemy, 1.7f, firstId),
            new Skill(imbue.Name, imbue.Text, SkillTarget.SingleEnemy,
                [SkillAction.Hit(imbue.Modifier), SkillAction.Apply(imbue.Mark, ActionTarget.Aimed)], firstId + 1, Cooldown: 3),
            new Skill(surge.Name, surge.Text, SkillTarget.AllEnemies, surgeModifier, firstId + 2, cooldown: 4),
        ]);

    public static readonly Card[] Roster = [Pip, Slime, Golem, Bat, Bramble, Fennel, Ripple, Ember,
        FireElemental, WaterElemental, EarthElemental, AirElemental, Glimmer, Wisp, Thistle, Puffcap, Salamite, Axolittle, Serpibloom];

    /// A card by its name (a Fighter's `card` property); Slime for a name it does not know.
    public static Card Named(string name) => name switch
    {
        "Pip" or "Julius" => Pip,
        "Golem" => Golem,
        "Bat" => Bat,
        "Bramble" => Bramble,
        "Fennel" => Fennel,
        "Ripple" => Ripple,
        "Ember" => Ember,
        "Fire Elemental" => FireElemental,
        "Water Elemental" => WaterElemental,
        "Earth Elemental" => EarthElemental,
        "Air Elemental" => AirElemental,
        "Glimmer" => Glimmer,
        "Wisp" => Wisp,
        "Thistle" => Thistle,
        "Puffcap" => Puffcap,
        "Salamite" => Salamite,
        "Axolittle" => Axolittle,
        "Serpibloom" => Serpibloom,
        _ => Slime,
    };
}

/// The original's BattleGlobals.
public static class BattleGlobals
{
    public const int MinDamage = 5;
    public const int MaxDamage = 200;
    public const int MaxHp = 999;

    /// A hit's chance to be critical: a skill's damage from the caster's attack (not a share of
    /// max HP, not a burn), rolled for each target it reaches.
    public const float CritChance = 0.1f;

    /// A critical hit's damage before the target's defense, times its usual.
    public const float CritMultiplier = 1.5f;

    /// What a hit of `damage` takes from a target of `defense` (the original's GetDamageReceived).
    public static int DamageReceived(int damage, int defense) =>
        Math.Clamp(damage - defense, MinDamage, MaxDamage);

    /// What `attack` with a skill of `modifier` deals before the target's defense. The original
    /// dealt the bare attack whatever the skill; here the skill's modifier counts.
    public static int DamageDealt(int attack, float modifier) =>
        (int)MathF.Round(attack * modifier, MidpointRounding.AwayFromZero);
}
