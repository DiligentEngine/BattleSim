using System.Collections.Generic;
using System;

/// How an attack reaches its target.
public enum MoveKind
{
    /// Walks up to the target, plays the clip, and lands at its "hit" event; walks back.
    Melee,

    /// From where it stands: Pip's beam, charged from "charge_start", landing at "fire_start"
    /// and firing until "fire_stop" (the BeamSocket's BeamCharge and BeamFire effects).
    Beam,

    /// From where it stands: at "projectile" a blob leaves the CastSocket and lands on the target.
    Projectile,

    /// From where it stands: lands at its "hit" on every target, its effect on each (the Golem's
    /// Ground Slam).
    Slam,

    /// Where it stands: lands at its "shell" (a guard taking hold, a heal), its effect on each it
    /// reached (the Golem's Harden on itself; Bramble's Guard and Fennel's Heal on every ally).
    Guard,
}

/// One skill's attack: its clip, how it reaches, and the one-shot effect (an Fx prefab) where it
/// lands: on the target for a melee hit, the blob in flight for a projectile.
/// Shake is how hard a Slam shakes the camera (1 the Golem's quake, 0 none).
public sealed record Move(Guid Clip, MoveKind Kind, Guid Effect, Guid Splat = default, float Shake = 1.0f);

/// An animated model's clips: its idle, its hit, its death and its celebration, its walk, and an
/// attack for each of its card's skills (by index; a card with more skills than moves repeats the
/// last). A fighter whose card has none keeps the placeholder's procedural lunge, shake and sink.
/// HitHeight is where a hit lands over its feet and BodyRadius how far its body's surface is from
/// that point (the beam stops there), HeadHeight the top of its head over its feet and
/// HeadForward how far its head is out in front of its middle (where a sleeper's Zzz rise), all
/// in the model's own units.
public sealed record Moveset(Guid Idle, Guid TakeHit, Guid Die, Guid Celebrate, Guid Walk,
    Move[] Skills, float HitHeight, float BodyRadius, Guid DeathEffect = default, float HeadHeight = 0.0f,
    float HeadForward = 0.0f, Guid Arrive = default)
{
    // The ids are the project's assets: codeids.py writes them (clips by model, the effects by
    // name); nothing here is typed by hand.
    private static readonly Guid PipIdle = new Guid("3d6f4c9f-e7ea-4e25-89ac-f7f16973ddb2");
    private static readonly Guid PipTakeHit = new Guid("9d96147d-8a7d-4d37-8988-122f3a1883bd");
    private static readonly Guid PipDie = new Guid("5dbda849-5b1e-44b7-8e94-1a4c272cc2a9");
    private static readonly Guid PipCelebrate = new Guid("2d56c9a3-236e-43c7-b259-43a33df9eb42");
    private static readonly Guid PipArrive = new Guid("2ec74973-d031-4a4d-a09f-718686135a9f");
    private static readonly Guid PipWalk = new Guid("a270d2b6-e3d5-4d8c-b0e8-c5a8e8c64515");
    private static readonly Guid PipSlash = new Guid("360106d3-d154-4762-ab82-c329bd9c404a");
    private static readonly Guid PipBite = new Guid("997e9cea-61b5-4ce1-b38d-318bce952a07");
    private static readonly Guid PipDragonBeam = new Guid("3d9dd57d-a088-4773-8294-66b485ab0821");

    private static readonly Guid SlimeIdle = new Guid("2874e1c8-63f1-4eb9-81ca-80f4b4547fbf");
    private static readonly Guid SlimeTakeHit = new Guid("ef36eb1f-a164-4043-9f82-fab99c3ea296");
    private static readonly Guid SlimeDie = new Guid("b953f35e-c519-4bde-886b-5afc907e43f3");
    private static readonly Guid SlimeCelebrate = new Guid("bf6b965b-423f-415c-8c3b-e41ee4f02f93");
    private static readonly Guid SlimeArrive = new Guid("f04ca8d3-7f15-497c-bdb6-e4159ef69721");
    private static readonly Guid SlimeWalk = new Guid("bb1107a3-c878-4755-81ca-bd69e7d65457");
    private static readonly Guid SlimeBounce = new Guid("fcf0b0ec-185d-435c-8bf0-ddc1a41de2ba");
    private static readonly Guid SlimeGooSpit = new Guid("4cd39d8a-7988-42ea-b4b5-29c5425d532a");

    private static readonly Guid GolemIdle = new Guid("bbda4b7d-045c-41d8-85e0-dbeed9e94439");
    private static readonly Guid GolemTakeHit = new Guid("0bd84c8c-13c8-4da6-83bd-a665060f894f");
    private static readonly Guid GolemDie = new Guid("eba03aa6-f634-4e6e-8151-f4b23d234b6f");
    private static readonly Guid GolemCelebrate = new Guid("f1a13551-77a2-4e9e-9cb4-39e23714f0a1");
    private static readonly Guid GolemArrive = new Guid("477f67cc-af41-47e4-86ac-3d1a75f16c41");
    private static readonly Guid GolemWalk = new Guid("13362c3d-c5a2-41b5-bcfa-3e389370cdd3");
    private static readonly Guid GolemGroundSlam = new Guid("71a34b5c-f0dd-4426-ab91-b281b2760169");
    private static readonly Guid GolemRockThrow = new Guid("7cc81a46-7c03-4a42-9bf1-c2f4e8e59981");
    private static readonly Guid GolemHarden = new Guid("74f1c500-f1c5-4a5b-a49a-ce28c5b2793e");

    private static readonly Guid BatIdle = new Guid("65cf672b-33a3-4df2-a36c-d4d4db08ab2b");
    private static readonly Guid BatTakeHit = new Guid("c07f4f38-3379-48d2-9410-efc7d08e8f7f");
    private static readonly Guid BatDie = new Guid("2095abcf-61cd-4f9e-bee0-8ed99075fc14");
    private static readonly Guid BatCelebrate = new Guid("2c9bef7b-dffd-4205-9a0c-11672a35cae5");
    private static readonly Guid BatArrive = new Guid("c41c3017-4596-4611-8d91-63b38d1b4536");
    private static readonly Guid BatWalk = new Guid("943f07ca-5327-4e21-88a3-25745b450cf5");
    private static readonly Guid BatSwoop = new Guid("9d601b5f-077d-401f-8516-68263a285ae4");
    private static readonly Guid BatScreech = new Guid("8577b557-d6a1-4c8f-9210-dd06b007b915");
    private static readonly Guid BatDrain = new Guid("c24fe202-d7cf-4f6b-8932-1113bc4a3394");
    private static readonly Guid BrambleIdle = new Guid("34f7c87f-3d0a-4d75-99e2-dedb8da93626");
    private static readonly Guid BrambleTakeHit = new Guid("03bc8c93-b779-47a0-a013-b0b6ff789678");
    private static readonly Guid BrambleDie = new Guid("3e79cfdd-ad84-494f-90bf-af0c843a984c");
    private static readonly Guid BrambleCelebrate = new Guid("a30982d6-2923-440d-b6f9-4fa311ad1b04");
    private static readonly Guid BrambleArrive = new Guid("c971d898-89a3-4401-944c-13926797138d");
    private static readonly Guid BrambleWalk = new Guid("4e562265-aeab-4338-9679-692bcbcfcec2");
    private static readonly Guid BrambleShellBash = new Guid("c1b5f6c8-1fa4-4d89-91a4-2588f388aba9");
    private static readonly Guid BrambleGuard = new Guid("7fdc4ede-c6bd-4b60-8a9e-fe5fc25e27ad");
    private static readonly Guid BrambleSpinAttack = new Guid("8610e479-5cf3-480a-96d8-0246cc57c2f3");
    private static readonly Guid FennelIdle = new Guid("75961eb3-9f5c-479a-a469-8ed4ac1ca0ab");
    private static readonly Guid FennelTakeHit = new Guid("6f3c113f-35f3-4b46-863f-2cf1fcb670fc");
    private static readonly Guid FennelDie = new Guid("e902a54d-4c66-4e63-8580-a92965f7e1b1");
    private static readonly Guid FennelCelebrate = new Guid("2acc41a4-044f-4709-901a-92b513ac7c7b");
    private static readonly Guid FennelArrive = new Guid("21e19f1b-7e0c-4de6-9f04-422076e37a43");
    private static readonly Guid FennelWalk = new Guid("95bc8e32-a4dd-45d6-a8a6-6810524ff3c4");
    private static readonly Guid FennelLeafSwipe = new Guid("9ccb5a83-0d14-4a26-a48d-c27898de1657");
    private static readonly Guid FennelHeal = new Guid("1c333309-da13-4653-ae41-0115c84a65cc");
    private static readonly Guid FennelPollenPuff = new Guid("75dc7294-6852-4e70-bafa-2fc23adaf851");
    private static readonly Guid RippleIdle = new Guid("0914304c-1d5c-4d9b-a878-5c48c80131c9");
    private static readonly Guid RippleTakeHit = new Guid("71803159-d025-4ab2-a8ea-6a52afeaa12f");
    private static readonly Guid RippleDie = new Guid("04c1a96e-9806-4f1b-a30b-871bb0e734fb");
    private static readonly Guid RippleCelebrate = new Guid("de77b19e-da6b-4101-a8c8-de1217a4895b");
    private static readonly Guid RippleArrive = new Guid("87f42466-af9d-44bb-b14c-aaa131807c28");
    private static readonly Guid RippleWalk = new Guid("100502eb-89c3-4463-9b2a-85b394e11252");
    private static readonly Guid RippleSplash = new Guid("f9579dc1-63b2-4842-b64a-c4a7f1f79f3c");
    private static readonly Guid RippleSoak = new Guid("e2bf51e6-13c2-4899-b702-99b52e18758c");
    private static readonly Guid RippleTidalWave = new Guid("f9005978-f078-4107-a955-e8bb162684b3");
    private static readonly Guid FxWaterBall = new Guid("e7c1e160-4c4e-4983-8164-a2d512495f65");
    private static readonly Guid FxWaterSplash = new Guid("fcc13250-5299-4b67-829a-46b2f4f16f32");
    private static readonly Guid FxSoak = new Guid("5f285489-6f28-43e0-88d4-2e208ccc7695");
    private static readonly Guid FxTidalWave = new Guid("dd9d55c9-7d16-4f71-922d-b0745c83cc66");
    private static readonly Guid EmberIdle = new Guid("9b0355a2-4903-400c-9b9e-0a4e662c8337");
    private static readonly Guid EmberTakeHit = new Guid("e6ed8fe6-e781-48ea-8c07-840794f90d1f");
    private static readonly Guid EmberDie = new Guid("c2beea84-8648-4a1d-abe8-c4368ed5070e");
    private static readonly Guid EmberCelebrate = new Guid("3448fd75-c1b8-4e86-88d4-dd361f689c60");
    private static readonly Guid EmberArrive = new Guid("d4e13247-88c0-4a1d-a6f1-c26352289f63");
    private static readonly Guid EmberWalk = new Guid("05d613d2-47c5-4c82-ad96-ae01c562d3fb");
    private static readonly Guid EmberFlick = new Guid("8282ba48-d62b-496d-9424-523c73f97086");
    private static readonly Guid EmberFireSpit = new Guid("8e89bc0f-0c6d-4052-895e-c782f49cfbb2");
    private static readonly Guid EmberFlare = new Guid("b8417956-6e17-4fce-a80e-c4539caf9901");
    private static readonly Guid SalamiteIdle = new Guid("f14ce582-37cc-44c0-877d-8b6652b42ec9");
    private static readonly Guid SalamiteTakeHit = new Guid("b10cf8b3-e1a1-451c-91ca-28220e60042f");
    private static readonly Guid SalamiteDie = new Guid("5cc2acf4-c8d2-4831-adc9-68061c231fba");
    private static readonly Guid SalamiteCelebrate = new Guid("b2c433d9-99ed-4f52-a348-cf4b937e2b66");
    private static readonly Guid SalamiteArrive = new Guid("820980df-e6da-4da2-88ab-8f897e31e790");
    private static readonly Guid SalamiteWalk = new Guid("8a72f9b2-fb8d-4de2-9eb2-fd175868e755");
    private static readonly Guid SalamiteNip = new Guid("9b969283-fbe6-47fb-a880-d942b51ceaf8");
    private static readonly Guid SalamiteFlameSpit = new Guid("eb71761d-bd22-4524-a06e-62601512ac21");
    private static readonly Guid SalamiteTailFlare = new Guid("ecda8575-0170-4205-ba7a-7e8e93988cc8");
    private static readonly Guid AxolittleIdle = new Guid("cb3d68c8-32df-427d-a510-e02b6d2be894");
    private static readonly Guid AxolittleTakeHit = new Guid("3a1b9417-1fb7-4a7a-8877-6e3d849773d4");
    private static readonly Guid AxolittleDie = new Guid("792e2a75-3709-430a-afd6-df025dc6ca3a");
    private static readonly Guid AxolittleCelebrate = new Guid("c904fee5-c639-45aa-a00d-f28cab4cefcb");
    private static readonly Guid AxolittleArrive = new Guid("0d60be7a-58de-42a7-9a9a-3c47fd30ebaf");
    private static readonly Guid AxolittleWalk = new Guid("4213b215-0c02-4669-9266-d168cc6960e2");
    private static readonly Guid AxolittleTailSlap = new Guid("d8f71d19-571d-4e69-95fe-e72942e00d6d");
    private static readonly Guid AxolittleBubbleShot = new Guid("35c78669-5067-4f69-89c6-530e8592176f");
    private static readonly Guid AxolittleHealingMist = new Guid("e66c4712-c087-4398-abd6-f55c19e2292f");
    private static readonly Guid SerpibloomIdle = new Guid("6dc2f6f0-1f75-4d06-8c96-81e6613f77f9");
    private static readonly Guid SerpibloomTakeHit = new Guid("00171668-c6a1-45de-939d-58aeb86e0fc4");
    private static readonly Guid SerpibloomDie = new Guid("e9cb0a7d-739c-4d38-b7c3-282382aefbd3");
    private static readonly Guid SerpibloomCelebrate = new Guid("af64cc0f-e38e-4ace-a0b0-7f97235e6169");
    private static readonly Guid SerpibloomArrive = new Guid("cdc5e453-a348-4846-91bc-fdb2f4c83b18");
    private static readonly Guid SerpibloomWalk = new Guid("d9122f76-f169-49b1-b4b0-f9d0cc0c3717");
    private static readonly Guid SerpibloomVineSnap = new Guid("05e962d8-45bd-4e84-8f7e-8edc7b43ce14");
    private static readonly Guid SerpibloomEntangle = new Guid("415fa93d-37e9-43af-805c-0d0ff22b09df");
    private static readonly Guid SerpibloomPollenBurst = new Guid("867170bb-6b07-4172-90db-9f1cdafea106");
    private static readonly Guid FxEmberBolt = new Guid("cf84bf45-63c7-4945-9d78-6e8fac4e5436");
    private static readonly Guid FxFireball = new Guid("cc2188fe-9946-46ad-8771-f4a99f8d19e4");
    private static readonly Guid FxFireHit = new Guid("e7c2460b-6be3-4587-9664-45880ff043d8");
    private static readonly Guid FxFlare = new Guid("10216cf2-6831-4cb1-84be-1b0a8a51d777");
    private static readonly Guid FxHeal = new Guid("c958fa6b-3ed2-49fe-8ad7-b07a4af7e567");
    private static readonly Guid FxPollen = new Guid("7c554330-5263-4f38-a11b-d26660f23470");
    private static readonly Guid FxLeafBurst = new Guid("48b1b99f-311d-4cb0-a443-ab2e62d91b7c");
    private static readonly Guid FxScreech = new Guid("4f063c57-2a46-438d-90b3-6db2038d69bb");
    private static readonly Guid FxDrain = new Guid("7f672ab3-cac0-4738-b227-96929d31210e");

    private static readonly Guid FxSlam = new Guid("86900949-64e7-482b-95ac-d7a2eb8edc15");
    private static readonly Guid FxRockHit = new Guid("04d8761e-7629-480a-babb-3b46d65774f9");
    private static readonly Guid FxGolemFist = new Guid("140bf3e2-7af2-4174-a0e5-bd4d4c3ef66a");
    private static readonly Guid FxHarden = new Guid("bbff8ef5-ca6b-4122-8ed5-90fa86916b6a");
    private static readonly Guid FxCrumble = new Guid("19cdcc24-11bf-46ae-9ae8-eb453ba93b6d");

    /// The glow round a guarded fighter, for as long as its guard lasts (a looping effect).
    /// A burn's tick on its holder as its turn begins (BattleManager spawns it).
    public static readonly Guid FxBurnTick = new Guid("6774fa49-cd10-4f41-9df4-0267f1d4461f");
    public static readonly Guid FxGuardAura = new Guid("95b43b96-6cc2-4846-bde9-aaa7bd0bc38e");
    private static readonly Guid FxClaw = new Guid("442e7fd0-d111-482c-9eff-2a38b176491d");
    private static readonly Guid FxBite = new Guid("11d5f6e3-e590-4df6-93ad-4207bf6ae0e6");
    private static readonly Guid FxGooBlobBlue = new Guid("df6824bf-5a05-488f-a4f1-9e152fcc21c2");
    private static readonly Guid FxGooBlobGreen = new Guid("30acf1e9-74e7-4d33-a6a9-355d1b58ffea");
    private static readonly Guid FxGooSplatBlue = new Guid("0df50683-cf95-44e2-bed0-014a7ac9c2c3");
    private static readonly Guid FxGooSplatGreen = new Guid("5205fccb-710e-4214-ae15-8a42c862af3a");

    /// Where Pip's beam lands: FxBeamImpact, for as long as it fires.
    public static readonly Guid FxBeamImpact = new Guid("9cbe93ad-1522-46fa-a1f4-867eb815db51");

    private static Moveset? s_pip;
    private static Moveset? s_slimeBlue;
    private static Moveset? s_slimeGreen;
    private static Moveset? s_golem;
    private static Moveset? s_bat;
    private static Moveset? s_bramble;
    private static Moveset? s_fennel;
    private static Moveset? s_ripple;
    private static Moveset? s_ember;
    private static Moveset? s_salamite;
    private static Moveset? s_axolittle;
    private static Moveset? s_serpibloom;
    private static Moveset? s_glimmer;
    private static Moveset? s_wisp;
    private static Moveset? s_thistle;
    private static Moveset? s_puffcap;

    private static readonly Guid PuffcapIdle = new Guid("d9705632-64bf-4073-84ca-b11fa2360513");
    private static readonly Guid PuffcapTakeHit = new Guid("8d2021b4-37b9-4a40-b1ec-c83609f56846");
    private static readonly Guid PuffcapDie = new Guid("2192198b-b9a3-4dc8-8399-4f6b313f6def");
    private static readonly Guid PuffcapCelebrate = new Guid("6350ec55-49d3-4234-ad02-31bb529479c4");
    private static readonly Guid PuffcapArrive = new Guid("752c9cd2-eeef-4a3c-a0cd-8cf003e44781");
    private static readonly Guid PuffcapWalk = new Guid("386a59c6-09fb-45ac-9c96-271a1329f690");
    private static readonly Guid PuffcapBonk = new Guid("5ab60973-a5e8-493d-ae24-b4321df161e7");
    private static readonly Guid PuffcapSnoozeSpores = new Guid("3e1342e7-bd26-4ad2-822a-6bebb9332e39");
    private static readonly Guid PuffcapSporeCloud = new Guid("a74a7d6a-88b4-443f-a3e6-ace4694ef180");
    private static readonly Guid FxBonkHit = new Guid("0584a7e6-ad6b-4acb-8ba4-875a72b1cc20");
    private static readonly Guid FxSnoozeSpores = new Guid("0197105c-eca0-4e14-961b-6567df1e022d");
    private static readonly Guid FxSporeCloud = new Guid("b3b52878-b85a-464c-a14c-2db0d0bd9a0d");

    /// Over a sleeper's head for as long as its stun lasts (looping): Zs drifting up.
    public static readonly Guid FxAsleep = new Guid("459c54e0-ad56-4f62-8e41-e6a8dccff9f7");

    /// Over a sleeper's head as its turn passes: a puff of Zs.
    public static readonly Guid FxSnooze = new Guid("3be4f721-6056-4a75-a18a-c1ac13cef99b");

    private static readonly Guid ThistleIdle = new Guid("35ed9b13-c767-435e-93c2-255b8a63e9bd");
    private static readonly Guid ThistleTakeHit = new Guid("5fa8642f-9325-4537-b65c-846b095fee40");
    private static readonly Guid ThistleDie = new Guid("ffe13c8f-c179-4e8f-a7cb-daa2c9c4994e");
    private static readonly Guid ThistleCelebrate = new Guid("fe55c9e3-6d37-4d61-8a89-3e2f4ab2d702");
    private static readonly Guid ThistleArrive = new Guid("48d7bc15-1dd9-491d-b995-bb9cc51b95a2");
    private static readonly Guid ThistleWalk = new Guid("c9d8e15b-19a2-4f67-8f0a-adf2536b23c0");
    private static readonly Guid ThistleRoll = new Guid("08c35830-b44d-49b1-9ece-a31e2ddf9a32");
    private static readonly Guid ThistleCurlUp = new Guid("0be1b1f9-7c3d-486d-89a0-bbf59a3e0195");
    private static readonly Guid ThistleQuillBurst = new Guid("12f3a30a-ae09-4915-8a01-ffca1fbb6ff4");
    private static readonly Guid FxRollHit = new Guid("496e66ed-f495-4143-85c8-df72010d22a5");
    private static readonly Guid FxCurl = new Guid("94a21f20-26ba-4b0e-b40e-a7e1dda116e4");
    private static readonly Guid FxQuillBurst = new Guid("7640f098-6fa1-4041-83f9-a1bf3456667e");

    private static readonly Guid WispIdle = new Guid("9b266205-b10c-444b-986b-7d45527a807d");
    private static readonly Guid WispTakeHit = new Guid("09d9ef53-dac0-4dbd-9711-a29499bc9fe1");
    private static readonly Guid WispDie = new Guid("3a6ecd4f-a290-4ce6-8789-6a0f3d929ca0");
    private static readonly Guid WispCelebrate = new Guid("3daf255b-4951-4192-83c0-f17149e946e3");
    private static readonly Guid WispArrive = new Guid("770e608a-d03f-4f0d-95bd-1b38a88c900e");
    private static readonly Guid WispWalk = new Guid("a6445fac-559f-4d9b-bb32-090ec622d267");
    private static readonly Guid WispSpook = new Guid("058e7269-541d-4e9f-8461-17a9d088c12d");
    private static readonly Guid WispMend = new Guid("2e361c5c-6bc4-4892-8bc0-ce3e45fc14eb");
    private static readonly Guid WispPurify = new Guid("f8cdfaed-5fcd-44c4-b4da-a5225fbed108");
    private static readonly Guid FxSpookHit = new Guid("62814ecd-e01b-4ef1-9e2c-21584e2f5cf0");
    private static readonly Guid FxMend = new Guid("327a156a-1a52-4042-8789-c469fd104ce7");
    private static readonly Guid FxPurify = new Guid("ebb94b06-4aee-44e1-920d-78a535d7a737");

    /// Mending's heal as a turn begins: a small warm glow.
    public static readonly Guid FxMendingTick = new Guid("a2d6b878-9462-441b-a7a7-a77005e11b09");

    private static readonly Guid GlimmerIdle = new Guid("99711567-8e59-47ba-ab8b-79b94ef67842");
    private static readonly Guid GlimmerTakeHit = new Guid("5adb7606-1777-4af4-ab84-6acc00e7cf90");
    private static readonly Guid GlimmerDie = new Guid("c013b9b2-b2e6-4820-a9dd-2b9ec989e02a");
    private static readonly Guid GlimmerCelebrate = new Guid("1bb5cb14-3700-4c88-8c7a-11fd55ca0335");
    private static readonly Guid GlimmerArrive = new Guid("339ef269-db3b-4dba-8d15-b743e99587ce");
    private static readonly Guid GlimmerWalk = new Guid("457a8c87-3bfd-44c1-b906-ebe73383219d");
    private static readonly Guid GlimmerStarKick = new Guid("4a070b2f-7cb4-43cd-8736-f9e51b390196");
    private static readonly Guid GlimmerBlessing = new Guid("33be8cf0-e4c4-406c-8d5a-055d843e37f8");
    private static readonly Guid GlimmerStarfall = new Guid("07b435c3-365b-4d78-81e2-2218fe73c9e5");
    private static readonly Guid FxStarHit = new Guid("3d4c074c-0770-4d41-aa58-3b2d92aa3f97");
    private static readonly Guid FxBlessing = new Guid("f9af858d-2203-41d7-8d8b-a75fd23cb928");
    private static readonly Guid FxStarfall = new Guid("7f0ec98b-b195-4110-a64d-767d503a44a3");

    /// Haste taking hold on an ally (Starfall's turn bars): blue streaks rushing past it.
    public static readonly Guid FxHaste = new Guid("7722625c-3b93-4382-95f0-d78620e5863f");
    private static readonly Dictionary<string, Moveset> s_elementals = [];

    private static readonly Guid ElementalIdle = new Guid("5728b9d2-6082-4bb9-abcb-7f044cad27df");
    private static readonly Guid ElementalTakeHit = new Guid("99a9715e-112f-45f1-b77c-8305bd900961");
    private static readonly Guid ElementalDie = new Guid("9f8a93f9-d12c-49e2-9708-756ea44a783a");
    private static readonly Guid ElementalCelebrate = new Guid("4b3947af-b35f-46b9-9a93-df4643011e33");
    private static readonly Guid ElementalArrive = new Guid("2665eee6-afca-45aa-ba85-d114078a0ee5");
    private static readonly Guid ElementalWalk = new Guid("66e9e2ce-0e23-4b3a-8331-9908671aed3c");
    private static readonly Guid ElementalBolt = new Guid("aa1114e1-9a35-4cc8-a7df-3252df2e7405");
    private static readonly Guid ElementalImbue = new Guid("4a698e13-7fc5-4513-bbc5-55b48a3b2af5");
    private static readonly Guid ElementalSurge = new Guid("b567d201-97c5-4867-a6e9-ec5b81f2fd41");
    private static readonly Guid FxEmberSpark = new Guid("018783d8-f2fe-461b-bc2b-225237f8e51e");
    private static readonly Guid FxSparkHit = new Guid("aa2a3589-1b0e-4ba8-acdd-c4db708eed17");
    private static readonly Guid FxBigFireball = new Guid("994e2278-8e8e-489c-ab80-75608471abe0");
    private static readonly Guid FxFireBurst = new Guid("5fc8f163-16b2-4480-ac85-245be2d1cf42");
    private static readonly Guid FxStoneBolt = new Guid("af65a74e-c090-4413-902e-9dade30973ec");
    private static readonly Guid FxRockfall = new Guid("7ea787f0-7250-4aa3-a6a4-e756f6b4e63d");
    private static readonly Guid FxWindBolt = new Guid("57ff8945-3f12-4a85-82ac-8e3acbf75ecb");
    private static readonly Guid FxWindHit = new Guid("95312e97-b339-47f5-b916-de7f82ac0dbb");
    private static readonly Guid FxSquall = new Guid("653f3425-15d5-44ed-a56a-abec4493bb84");
    private static readonly Guid FxCyclone = new Guid("85890cca-2d0f-4d15-9abe-5266ee0e2a53");

    /// The moveset of a card's model (its variant for the Slime: "Green" the enemy's), or none.
    public static Moveset? For(string card, string variant)
    {
        switch (card)
        {
            case "Pip":
                return Ready(PipIdle) ? (s_pip ??= new Moveset(PipIdle, PipTakeHit, PipDie,
                    PipCelebrate, PipWalk,
                    [
                        new Move(PipSlash, MoveKind.Melee, FxClaw),
                        new Move(PipBite, MoveKind.Melee, FxBite),
                        new Move(PipDragonBeam, MoveKind.Beam, FxBeamImpact),
                    ], 0.42f, 0.2f, HeadHeight: 0.98f, Arrive: PipArrive)) : null;

            case "Slime":
                if (!Ready(SlimeIdle))
                {
                    return null;
                }

                bool green = variant == "Green";
                Guid blob = green ? FxGooBlobGreen : FxGooBlobBlue;
                Guid splat = green ? FxGooSplatGreen : FxGooSplatBlue;
                Moveset Make() => new Moveset(SlimeIdle, SlimeTakeHit, SlimeDie, SlimeCelebrate,
                    SlimeWalk,
                    [
                        new Move(SlimeBounce, MoveKind.Melee, splat),
                        new Move(SlimeGooSpit, MoveKind.Projectile, blob, splat),
                    ], 0.2f, 0.24f, HeadHeight: 0.42f, Arrive: SlimeArrive);
                return green ? (s_slimeGreen ??= Make()) : (s_slimeBlue ??= Make());

            case "Golem":
                return Ready(GolemIdle) ? (s_golem ??= new Moveset(GolemIdle, GolemTakeHit, GolemDie,
                    GolemCelebrate, GolemWalk,
                    [
                        new Move(GolemGroundSlam, MoveKind.Slam, FxSlam),
                        new Move(GolemRockThrow, MoveKind.Projectile, FxGolemFist, FxRockHit),
                        new Move(GolemHarden, MoveKind.Guard, FxHarden),
                    ], 0.45f, 0.3f, FxCrumble, HeadHeight: 1.02f, Arrive: GolemArrive)) : null; // in its own units: HitHeight, BodyRadius

            case "Bat":
                return Ready(BatIdle) ? (s_bat ??= new Moveset(BatIdle, BatTakeHit, BatDie,
                    BatCelebrate, BatWalk,
                    [
                        new Move(BatSwoop, MoveKind.Melee, FxClaw),
                        new Move(BatScreech, MoveKind.Slam, FxScreech, Shake: 0.3f),
                        new Move(BatDrain, MoveKind.Melee, FxDrain),
                    ], 0.62f, 0.25f, HeadHeight: 0.88f, Arrive: BatArrive)) : null;

            case "Bramble":
                return Ready(BrambleIdle) ? (s_bramble ??= new Moveset(BrambleIdle, BrambleTakeHit, BrambleDie,
                    BrambleCelebrate, BrambleWalk,
                    [
                        new Move(BrambleShellBash, MoveKind.Melee, FxLeafBurst),
                        new Move(BrambleGuard, MoveKind.Guard, FxHarden),
                        new Move(BrambleSpinAttack, MoveKind.Slam, FxLeafBurst, Shake: 0.5f),
                    ], 0.4f, 0.42f, HeadHeight: 0.6f, HeadForward: 0.55f, Arrive: BrambleArrive)) : null;

            case "Fennel":
                return Ready(FennelIdle) ? (s_fennel ??= new Moveset(FennelIdle, FennelTakeHit, FennelDie,
                    FennelCelebrate, FennelWalk,
                    [
                        new Move(FennelLeafSwipe, MoveKind.Melee, FxLeafBurst),
                        new Move(FennelHeal, MoveKind.Guard, FxHeal),
                        new Move(FennelPollenPuff, MoveKind.Slam, FxPollen, Shake: 0.0f),
                    ], 0.45f, 0.22f, HeadHeight: 0.8f, Arrive: FennelArrive)) : null;

            case "Ripple":
                return Ready(RippleIdle) ? (s_ripple ??= new Moveset(RippleIdle, RippleTakeHit, RippleDie,
                    RippleCelebrate, RippleWalk,
                    [
                        new Move(RippleSplash, MoveKind.Projectile, FxWaterBall, FxWaterSplash),
                        new Move(RippleSoak, MoveKind.Slam, FxSoak, Shake: 0.0f),
                        new Move(RippleTidalWave, MoveKind.Slam, FxTidalWave, Shake: 0.4f),
                    ], 0.42f, 0.22f, HeadHeight: 0.78f, Arrive: RippleArrive)) : null;

            case "Ember":
                return Ready(EmberIdle) ? (s_ember ??= new Moveset(EmberIdle, EmberTakeHit, EmberDie,
                    EmberCelebrate, EmberWalk,
                    [
                        new Move(EmberFlick, MoveKind.Projectile, FxEmberSpark, FxSparkHit),
                        new Move(EmberFireSpit, MoveKind.Projectile, FxBigFireball, FxFireBurst),
                        new Move(EmberFlare, MoveKind.Slam, FxFlare, Shake: 0.4f),
                    ], 0.42f, 0.22f, HeadHeight: 0.78f, Arrive: EmberArrive)) : null;

            case "Salamite":
                return Ready(SalamiteIdle) ? (s_salamite ??= new Moveset(SalamiteIdle, SalamiteTakeHit, SalamiteDie,
                    SalamiteCelebrate, SalamiteWalk,
                    [
                        new Move(SalamiteNip, MoveKind.Melee, FxBite),
                        new Move(SalamiteFlameSpit, MoveKind.Projectile, FxBigFireball, FxFireBurst),
                        new Move(SalamiteTailFlare, MoveKind.Slam, FxFlare, Shake: 0.3f),
                    ], 0.30f, 0.22f, HeadHeight: 0.74f, HeadForward: 0.35f, Arrive: SalamiteArrive)) : null;

            case "Axolittle":
                return Ready(AxolittleIdle) ? (s_axolittle ??= new Moveset(AxolittleIdle, AxolittleTakeHit, AxolittleDie,
                    AxolittleCelebrate, AxolittleWalk,
                    [
                        new Move(AxolittleTailSlap, MoveKind.Melee, FxWaterSplash),
                        new Move(AxolittleBubbleShot, MoveKind.Projectile, FxWaterBall, FxWaterSplash),
                        new Move(AxolittleHealingMist, MoveKind.Guard, FxMend),
                    ], 0.30f, 0.22f, HeadHeight: 0.74f, HeadForward: 0.35f, Arrive: AxolittleArrive)) : null;

            case "Serpibloom":
                return Ready(SerpibloomIdle) ? (s_serpibloom ??= new Moveset(SerpibloomIdle, SerpibloomTakeHit, SerpibloomDie,
                    SerpibloomCelebrate, SerpibloomWalk,
                    [
                        new Move(SerpibloomVineSnap, MoveKind.Melee, FxLeafBurst),
                        new Move(SerpibloomEntangle, MoveKind.Slam, FxLeafBurst, Shake: 0.0f),
                        new Move(SerpibloomPollenBurst, MoveKind.Slam, FxPollen, Shake: 0.15f),
                    ], 0.32f, 0.20f, HeadHeight: 0.72f, HeadForward: 0.25f, Arrive: SerpibloomArrive)) : null;

            case "Glimmer":
                return Ready(GlimmerIdle) ? (s_glimmer ??= new Moveset(GlimmerIdle, GlimmerTakeHit, GlimmerDie,
                    GlimmerCelebrate, GlimmerWalk,
                    [
                        new Move(GlimmerStarKick, MoveKind.Melee, FxStarHit),
                        new Move(GlimmerBlessing, MoveKind.Guard, FxBlessing),
                        new Move(GlimmerStarfall, MoveKind.Slam, FxStarfall, Shake: 0.3f),
                    ], 0.4f, 0.2f, HeadHeight: 0.76f, HeadForward: 0.19f, Arrive: GlimmerArrive)) : null;

            case "Puffcap":
                return Ready(PuffcapIdle) ? (s_puffcap ??= new Moveset(PuffcapIdle, PuffcapTakeHit, PuffcapDie,
                    PuffcapCelebrate, PuffcapWalk,
                    [
                        new Move(PuffcapBonk, MoveKind.Melee, FxBonkHit),
                        new Move(PuffcapSnoozeSpores, MoveKind.Slam, FxSnoozeSpores, Shake: 0.0f),
                        new Move(PuffcapSporeCloud, MoveKind.Slam, FxSporeCloud, Shake: 0.15f),
                    ], 0.3f, 0.2f, HeadHeight: 0.66f, Arrive: PuffcapArrive)) : null;

            case "Thistle":
                return Ready(ThistleIdle) ? (s_thistle ??= new Moveset(ThistleIdle, ThistleTakeHit, ThistleDie,
                    ThistleCelebrate, ThistleWalk,
                    [
                        new Move(ThistleRoll, MoveKind.Melee, FxRollHit),
                        new Move(ThistleCurlUp, MoveKind.Guard, FxCurl),
                        new Move(ThistleQuillBurst, MoveKind.Slam, FxQuillBurst, Shake: 0.25f),
                    ], 0.45f, 0.3f, HeadHeight: 0.62f, Arrive: ThistleArrive)) : null;

            case "Wisp":
                return Ready(WispIdle) ? (s_wisp ??= new Moveset(WispIdle, WispTakeHit, WispDie,
                    WispCelebrate, WispWalk,
                    [
                        new Move(WispSpook, MoveKind.Melee, FxSpookHit),
                        new Move(WispMend, MoveKind.Guard, FxMend),
                        new Move(WispPurify, MoveKind.Guard, FxPurify),
                    ], 0.5f, 0.24f, HeadHeight: 0.8f, Arrive: WispArrive)) : null;

            case "Fire Elemental":
                return Elemental(card,
                    new Move(ElementalBolt, MoveKind.Projectile, FxEmberBolt, FxFireHit),
                    new Move(ElementalImbue, MoveKind.Projectile, FxBigFireball, FxFireBurst),
                    new Move(ElementalSurge, MoveKind.Slam, FxFlare, Shake: 0.4f));

            case "Water Elemental":
                return Elemental(card,
                    new Move(ElementalBolt, MoveKind.Projectile, FxWaterBall, FxWaterSplash),
                    new Move(ElementalImbue, MoveKind.Slam, FxSoak, Shake: 0.0f),
                    new Move(ElementalSurge, MoveKind.Slam, FxTidalWave, Shake: 0.4f));

            case "Earth Elemental":
                return Elemental(card,
                    new Move(ElementalBolt, MoveKind.Projectile, FxStoneBolt, FxRockHit),
                    new Move(ElementalImbue, MoveKind.Slam, FxRockfall, Shake: 0.3f),
                    new Move(ElementalSurge, MoveKind.Slam, FxSlam, Shake: 0.6f));

            case "Air Elemental":
                return Elemental(card,
                    new Move(ElementalBolt, MoveKind.Projectile, FxWindBolt, FxWindHit),
                    new Move(ElementalImbue, MoveKind.Slam, FxSquall, Shake: 0.0f),
                    new Move(ElementalSurge, MoveKind.Slam, FxCyclone, Shake: 0.3f));

            default:
                return null;
        }
    }

    /// The Elementals: one model's clips for all four, each element with its own effects.
    private static Moveset? Elemental(string card, Move bolt, Move imbue, Move surge)
    {
        if (!Ready(ElementalIdle))
        {
            return null;
        }

        if (!s_elementals.TryGetValue(card, out Moveset? moves))
        {
            moves = new Moveset(ElementalIdle, ElementalTakeHit, ElementalDie, ElementalCelebrate, ElementalWalk,
                [bolt, imbue, surge], 0.55f, 0.24f, HeadHeight: 0.85f, Arrive: ElementalArrive);
            s_elementals[card] = moves;
        }

        return moves;
    }

    private static bool Ready(Guid id) => id != Guid.Empty;
}
