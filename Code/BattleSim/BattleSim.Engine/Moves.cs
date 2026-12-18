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
}

/// One skill's attack: its clip, how it reaches, and the one-shot effect (an Fx prefab) where it
/// lands: on the target for a melee hit, the blob in flight for a projectile.
public sealed record Move(Guid Clip, MoveKind Kind, Guid Effect, Guid Splat = default);

/// An animated model's clips: its idle, its hit, its death and its celebration, its walk, and an
/// attack for each of its card's skills (by index; a card with more skills than moves repeats the
/// last). A fighter whose card has none keeps the placeholder's procedural lunge, shake and sink.
/// HitHeight is where a hit lands over its feet and BodyRadius how far its body's surface is from
/// that point (the beam stops there), both in the model's own units.
public sealed record Moveset(Guid Idle, Guid TakeHit, Guid Die, Guid Celebrate, Guid Walk,
    Move[] Skills, float HitHeight, float BodyRadius)
{
    // The ids are the project's assets: codeids.py writes them (clips by model, the effects by
    // name); nothing here is typed by hand.
    private static readonly Guid PipIdle = new Guid("3d6f4c9f-e7ea-4e25-89ac-f7f16973ddb2");
    private static readonly Guid PipTakeHit = new Guid("9d96147d-8a7d-4d37-8988-122f3a1883bd");
    private static readonly Guid PipDie = new Guid("5dbda849-5b1e-44b7-8e94-1a4c272cc2a9");
    private static readonly Guid PipCelebrate = new Guid("2d56c9a3-236e-43c7-b259-43a33df9eb42");
    private static readonly Guid PipWalk = new Guid("a270d2b6-e3d5-4d8c-b0e8-c5a8e8c64515");
    private static readonly Guid PipSlash = new Guid("360106d3-d154-4762-ab82-c329bd9c404a");
    private static readonly Guid PipBite = new Guid("997e9cea-61b5-4ce1-b38d-318bce952a07");
    private static readonly Guid PipDragonBeam = new Guid("3d9dd57d-a088-4773-8294-66b485ab0821");

    private static readonly Guid SlimeIdle = new Guid("2874e1c8-63f1-4eb9-81ca-80f4b4547fbf");
    private static readonly Guid SlimeTakeHit = new Guid("ef36eb1f-a164-4043-9f82-fab99c3ea296");
    private static readonly Guid SlimeDie = new Guid("b953f35e-c519-4bde-886b-5afc907e43f3");
    private static readonly Guid SlimeCelebrate = new Guid("bf6b965b-423f-415c-8c3b-e41ee4f02f93");
    private static readonly Guid SlimeWalk = new Guid("bb1107a3-c878-4755-81ca-bd69e7d65457");
    private static readonly Guid SlimeBounce = new Guid("fcf0b0ec-185d-435c-8bf0-ddc1a41de2ba");
    private static readonly Guid SlimeGooSpit = new Guid("4cd39d8a-7988-42ea-b4b5-29c5425d532a");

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
                    ], 0.42f, 0.2f)) : null;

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
                    ], 0.2f, 0.24f);
                return green ? (s_slimeGreen ??= Make()) : (s_slimeBlue ??= Make());

            default:
                return null;
        }
    }

    private static bool Ready(Guid id) => id != Guid.Empty;
}
