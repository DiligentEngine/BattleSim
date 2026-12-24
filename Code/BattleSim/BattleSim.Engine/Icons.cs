/// The skill and status icons (Tools/icons.py, group UI/Icons) and the unit portraits, as the GUI's Image and Button take a
/// texture: "{id}". codeids.py writes the ids; a skill's icon is named for the skill.
public static class Icons
{
    // The unit portraits (Tools/portraits.py, group UI/Portraits): a card's face, for a roster.
    public const string PortraitPip = "{c5d83642-a39d-4da6-a019-bed3f66d807c}";
    public const string PortraitSlime = "{6a62dc24-ea55-4fe1-a366-ed592de035cf}";
    public const string PortraitGolem = "{4f2da994-d9b5-4b49-abf6-b7563544056d}";
    public const string PortraitBat = "{8c033db1-9942-4313-aef9-a8ae7679a502}";
    public const string PortraitBramble = "{7bfcbb59-9ee8-41ea-9e4d-337e28c83340}";
    public const string PortraitFennel = "{a25d2521-7540-4afe-ba5c-0d4f85666936}";
    public const string PortraitRipple = "{2cacc7e4-6354-4d4b-8f56-68d4e6ace60c}";
    public const string PortraitEmber = "{66fc6281-bffc-471a-9989-392cd7d2396a}";
    public const string PortraitFireElemental = "{74cf456a-0ff4-47d2-863f-e0baffab1fe5}";
    public const string PortraitWaterElemental = "{363a09b6-a8ba-413b-92a4-3b7656c41563}";
    public const string PortraitEarthElemental = "{59f050a1-ae76-457e-bda7-8a9bae873c2d}";
    public const string PortraitAirElemental = "{08cff191-f842-4da8-bb1d-190e73b7d5f6}";
    public const string PortraitGlimmer = "{e588d435-20c0-4643-9e85-cf65abec60c2}";
    public const string PortraitWisp = "{25b0e7f0-8e0a-4e61-b534-99316243df35}";
    public const string PortraitThistle = "{371f0ec2-b4e4-49b0-b38a-e7e4c269ca88}";
    public const string PortraitAxolittle = "{34b27932-05ef-4273-a037-c9a48616208b}";
    public const string PortraitSerpibloom = "{a7a370a5-ee03-45fa-9438-fde8500a9b5e}";
    public const string PortraitSalamite = "{5764e960-99a0-4ab8-9671-0fb128a0d7eb}";
    public const string PortraitPuffcap = "{58ece1fc-b54e-4570-85db-8c36539ce498}";

    /// A card's portrait (its name without spaces), or empty for one without.
    public static string ForUnit(string card) => card.Replace(" ", "", System.StringComparison.Ordinal) switch
    {
        "Pip" => PortraitPip,
        "Slime" => PortraitSlime,
        "Golem" => PortraitGolem,
        "Bat" => PortraitBat,
        "Bramble" => PortraitBramble,
        "Fennel" => PortraitFennel,
        "Ripple" => PortraitRipple,
        "Ember" => PortraitEmber,
        "FireElemental" => PortraitFireElemental,
        "WaterElemental" => PortraitWaterElemental,
        "EarthElemental" => PortraitEarthElemental,
        "AirElemental" => PortraitAirElemental,
        "Glimmer" => PortraitGlimmer,
        "Wisp" => PortraitWisp,
        "Thistle" => PortraitThistle,
        "Salamite" => PortraitSalamite,
        "Axolittle" => PortraitAxolittle,
        "Serpibloom" => PortraitSerpibloom,
        "Puffcap" => PortraitPuffcap,
        _ => "",
    };

    public const string IconSlash = "{a5103626-b5aa-4162-8f1a-80b571bd5559}";
    public const string IconBite = "{4b8a1f72-10d5-414b-bc98-642d0cabc8bd}";
    public const string IconDragonBeam = "{478dfa1d-99ae-40e7-9540-dc20fe811ba6}";
    public const string IconBounce = "{7741240b-34f2-4dd8-ab29-013fb764a847}";
    public const string IconGooSpit = "{3720c068-90fe-467b-943b-d71935de96ac}";
    public const string IconGroundSlam = "{629a706f-1857-4e1e-8ca0-f066cb382fd2}";
    public const string IconRockThrow = "{b15d2da2-5317-4a09-a479-076992f8a73e}";
    public const string IconHarden = "{e1c15fda-3869-4420-a185-f6560ee74b39}";
    public const string IconSwoop = "{ad705ee5-c910-4ef2-9483-8274ad53eb83}";
    public const string IconScreech = "{949dbbd9-bd5b-42e2-ab7b-76a87600d7ea}";
    public const string IconDrain = "{493cd219-e63a-40fe-93c9-b73450d9a498}";
    public const string IconShellBash = "{83c206d4-d5fc-420f-8df2-24f75557ebea}";
    public const string IconGuard = "{3742a5c3-4799-4292-83d3-5e31e1afd426}";
    public const string IconSpinAttack = "{873453e6-f527-4b0f-95ea-ff52657720e9}";
    public const string IconLeafSwipe = "{7a2428c1-9c58-4f49-bd25-3191cb61afae}";
    public const string IconHeal = "{39f1f55e-6d8d-4532-a551-eeb44b5e770b}";
    public const string IconPollenPuff = "{97eaeb9c-bf26-4bd1-a476-a23b79679ca7}";
    public const string IconStatusSpeedDown = "{f5899a90-5ea9-436b-98f6-da82634edc07}";
    public const string IconStatusDefenseUp = "{d933a629-39c8-415e-b50c-cc5f4740a64d}";
    public const string IconSplash = "{e7824d76-b8a9-44bd-a683-07088f5b7af9}";
    public const string IconSoak = "{725e2cb3-8964-46ed-8595-abef959f0546}";
    public const string IconTidalWave = "{1b9d196d-3ada-4821-ad4c-c2055e082007}";
    public const string IconStatusDefenseDown = "{20417c26-5fc6-419a-a1ff-f5d8b8563c5d}";
    public const string IconRoleDamage = "{f0ff3700-71f6-4651-8dbd-6148062f9a73}";
    public const string IconRoleTank = "{ce38af5f-6652-4c02-af43-9886143bab75}";
    public const string IconRoleHealer = "{016c16d0-53bf-485a-8844-e7d960468622}";
    public const string IconRoleSupport = "{6d7396bf-a0da-4c5d-ad43-35f88aaa93aa}";
    public const string IconAuto = "{9d92c979-472a-44cd-8775-4efcc1f210c9}";
    public const string IconFlick = "{958bd779-7199-48d4-b1ed-ff506a998e6d}";
    public const string IconFireSpit = "{56ca7ba2-004c-4334-bd43-cef573ed72ab}";
    public const string IconFlare = "{8dc02d06-0a4f-483a-b76e-d53050e2ad56}";
    public const string IconStarKick = "{18908a19-7d16-45f7-b2e8-4834876bec4e}";
    public const string IconBlessing = "{7ea0ab33-9372-419d-bbcf-d20fe17146c8}";
    public const string IconStarfall = "{6ff9ebb4-b0cc-42f6-9dfd-d636502864cc}";
    public const string IconStatusAttackUp = "{a7d5d921-999a-4a4f-be27-ee96bbbbb454}";
    public const string IconSpook = "{f8bdea94-524b-4131-9bde-e196e6c174cf}";
    public const string IconMend = "{f8ef0093-6a3c-4bad-9d11-613bb4b99234}";
    public const string IconPurify = "{7c966ba4-921c-41da-9d3a-22cdb408974e}";
    public const string IconStatusRegen = "{afa0d2ca-6b30-43a6-99ce-7c0bd481a50e}";
    public const string IconRoll = "{2b6a75b5-7d7f-49fc-963d-297d5b4e7244}";
    public const string IconCurlUp = "{325bb1a3-2653-4bf5-bb1c-48ccf2988251}";
    public const string IconQuillBurst = "{6b4ebc9f-fb3c-4ebe-818f-7ba46bd8792c}";
    public const string IconStatusTaunt = "{ec2530d4-5bad-43a5-b5ba-4f120b3bcd43}";
    public const string IconBonk = "{c1e16d4a-0e51-4ae7-b45e-0eaec2ff5fff}";
    public const string IconSnoozeSpores = "{67c1c7a7-eed4-495b-8fd3-d7c7c511bb37}";
    public const string IconSporeCloud = "{efc4a773-bc9b-4d0c-9fbf-14ca29136c3b}";
    public const string IconStatusSleep = "{bdaef4f8-341b-49fe-9691-6152631dd280}";
    public const string IconFlameBolt = "{3a1472f1-b8d4-4d06-8069-a0b8feb05dc2}";
    public const string IconScorch = "{24e90f8d-1d38-4a6a-a605-461537aa126a}";
    public const string IconInferno = "{58a40008-e984-47d4-a717-cbbca046e980}";
    public const string IconWaterBolt = "{82b2d0b8-03c0-41d3-9805-6225d380e75a}";
    public const string IconDrench = "{4f3f867b-dc0c-4fdd-8d06-261f34e62f22}";
    public const string IconTorrent = "{ea74b8a2-b91f-4a7b-979d-1a289a2d22da}";
    public const string IconStoneBolt = "{5dede0d3-295a-4e6e-9689-097b4d770134}";
    public const string IconCrush = "{498e80fc-637a-4108-903c-645a9e98d4d7}";
    public const string IconQuake = "{eb0eb14b-ab1a-4c63-b242-711013224649}";
    public const string IconGust = "{96125da3-c339-4435-a242-69c4b3e5c9b5}";
    public const string IconSquall = "{fa9bcedc-3ede-458a-8dee-5fa96d102f74}";
    public const string IconCyclone = "{16ac56dc-e3e0-4098-8f17-eb5c667de331}";
    public const string IconStatusBurn = "{ea41a952-caa6-463d-a078-6c95abbd1ddf}";
    public const string IconBack = "{a0bdfa4c-1498-4219-b742-72e539d6988b}";
    public const string IconStatusAttackDown = "{a2479f7e-10fb-47af-972b-c2458f57fae1}";

    /// A skill's icon, by its name ("" for one it has none for).
    public static string ForSkill(string skill) => skill switch
    {
        "Slash" => IconSlash,
        "Bite" => IconBite,
        "Dragon Beam" => IconDragonBeam,
        "Bounce" => IconBounce,
        "Goo Spit" => IconGooSpit,
        "Ground Slam" => IconGroundSlam,
        "Rock Throw" => IconRockThrow,
        "Harden" => IconHarden,
        "Swoop" => IconSwoop,
        "Screech" => IconScreech,
        "Drain" => IconDrain,
        "Shell Bash" => IconShellBash,
        "Guard" => IconGuard,
        "Spin Attack" => IconSpinAttack,
        "Leaf Swipe" => IconLeafSwipe,
        "Heal" => IconHeal,
        "Pollen Puff" => IconPollenPuff,
        "Splash" => IconSplash,
        "Soak" => IconSoak,
        "Tidal Wave" => IconTidalWave,
        "Flick" => IconFlick,
        "Fire Spit" => IconFireSpit,
        "Flare" => IconFlare,
        "Star Kick" => IconStarKick,
        "Blessing" => IconBlessing,
        "Starfall" => IconStarfall,
        "Spook" => IconSpook,
        "Mend" => IconMend,
        "Purify" => IconPurify,
        "Roll" => IconRoll,
        "Curl Up" => IconCurlUp,
        "Quill Burst" => IconQuillBurst,
        "Bonk" => IconBonk,
        "Snooze Spores" => IconSnoozeSpores,
        "Spore Cloud" => IconSporeCloud,
        "Flame Bolt" => IconFlameBolt,
        "Scorch" => IconScorch,
        "Inferno" => IconInferno,
        "Water Bolt" => IconWaterBolt,
        "Drench" => IconDrench,
        "Torrent" => IconTorrent,
        "Stone Bolt" => IconStoneBolt,
        "Crush" => IconCrush,
        "Quake" => IconQuake,
        "Gust" => IconGust,
        "Squall" => IconSquall,
        "Cyclone" => IconCyclone,
        // The salamander, axolotl and serpent lines' first forms, on the nearest icons until they have their own.
        "Nip" => IconBite,
        "Flame Spit" => IconFireSpit,
        "Tail Flare" => IconFlare,
        "Tail Slap" => IconSplash,
        "Bubble Shot" => IconSoak,
        "Healing Mist" => IconMend,
        "Vine Snap" => IconBite,
        "Entangle" => IconLeafSwipe,
        "Pollen Burst" => IconPollenPuff,
        _ => "",
    };

    /// A card's role badge on its plate, by its name: damage, tank, healer or support.
    public static string ForRole(string card) => card switch
    {
        "Bramble" or "Golem" or "Thistle" => IconRoleTank,
        "Fennel" or "Wisp" => IconRoleHealer,
        "Glimmer" or "Puffcap" => IconRoleSupport,
        _ => IconRoleDamage,
    };

    /// A status effect's icon, by its id ("" for one it has none for).
    public static string ForEffect(StatusEffect effect) => effect.Id switch
    {
        "hardened" => IconStatusDefenseUp,
        "weakened" => IconStatusAttackDown,
        "shielded" => IconStatusDefenseUp,
        "slowed" => IconStatusSpeedDown,
        "soaked" => IconStatusDefenseDown,
        "burned" => IconStatusBurn,
        "blessed" => IconStatusAttackUp,
        "mending" => IconStatusRegen,
        "curled" => IconStatusDefenseUp,
        "taunting" => IconStatusTaunt,
        "asleep" => IconStatusSleep,
        _ => effect.IsDebuff ? IconStatusAttackDown : IconStatusDefenseUp,
    };
}
