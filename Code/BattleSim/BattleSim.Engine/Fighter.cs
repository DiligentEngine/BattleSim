using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using Diligent.Behavior;
using Diligent.Core;
using Diligent.Engine.GUI;
using Diligent.Engine.Render;
using Diligent.GUI;
using Diligent.Scenes;
using Diligent.Scenes.Resource;
using Action = System.Action;
using Math = System.Math;

/// Fighter: one fighter on the stage (the original's BattleCard and BattleCardScript): its card's
/// stats, its hit points and turn bar, and how it shows them. On the fighter's entity, whose
/// children the scene gives it:
/// - Model: the fighter's model (a prefab instance under it), which this moves: an idle bob, the
///   lunge of an attack, the shake of a hit, and the sink of a death.
/// - Plate: a GUI billboard (FighterPlate) over its head: its role badge, the hit point bar, the turn
///   bar, and a damage number over them; lit while the pointer is over a fighter that can be
///   targeted (the battle picks by the ray under the pointer, BattleManager).
/// - Ring: a target mark (a decal on the ground, red, its chevrons turning), shown while the
///   fighter can be targeted: brighter, bigger and quicker under the pointer.
/// - Marker: a gold turn mark (a decal), shown while it is this fighter's turn (its plate lit too).
///
/// A card whose model is animated (Moves.cs gives its moveset) plays clips instead: an attack walks
/// up (or stands and shoots) and lands at its clip's event, a hit plays TakeHit, a death Die (the
/// body stays down), a win Celebrate; FighterClips.cs. The placeholders keep the procedural moves.
///
/// The battle (BattleManager) reads and drives it; nothing here decides anything.
public sealed partial class Fighter : EntityBehavior
{
    /// The card it fights with: Pip, Slime, Golem, Bat, Bramble or Fennel.
    [BehaviorProperty]
    private string m_card = "Slime";

    /// 0 the player's team, 1 the enemy's.
    [BehaviorProperty]
    private int m_team;

    /// Its place in its team's row, 0 first: the order turns are settled in on a tie.
    [BehaviorProperty]
    private int m_slot;

    /// How far short of its target an attack's lunge stops (m).
    [BehaviorProperty]
    private float m_reach = 1.3f;

    /// The pick area's size class on the plate (FighterPlate's sheet): small, medium or large.
    [BehaviorProperty]
    private string m_size = "medium";

    /// Its hit points now, for a playtest to watch.
    [BehaviorProperty]
    private int m_hpNow;

    private const float LungeOut = 0.28f;
    private const float LungeBack = 0.32f;
    private const float HitTime = 0.4f;
    private const float DeathTime = 1.1f;
    private const float NumberTime = 1.1f;

    /// The fighters that have started, every scene's: the battle takes its scene's.
    private static readonly List<Fighter> s_all = [];

    private EntityHandle m_model;
    private EntityHandle m_plate;

    /// How far the plate has faded in (0 while the fighter makes its entrance), and whether it is
    /// fading in now (it has landed).
    private float m_plateIn = 1.0f;
    private bool m_plateRising;

    /// Seconds the plate takes to fade in once the fighter has landed.
    private const float PlateFadeIn = 0.3f;

    /// What the plate does while the fighter is away from its spot (walking up to strike and
    /// back): 0 stays over the spot, 1 hides, 2 follows the fighter. The BattleManager sets it.
    public int PlateAway { get; set; }

    /// The plate's own place over the fighter's spot, and how far it shows while away (0..1).
    private Float3 m_plateHome;
    private float m_plateAway = 1.0f;

    /// Seconds the plate takes to fade out or back in when it hides while away.
    private const float PlateFadeAway = 0.15f;
    private EntityHandle m_ring;
    private EntityHandle m_marker;
    private bool m_wired;
    private Float3 m_ringScale;
    private Float3 m_markerScale;
    private bool m_hovered;

    private float m_time;
    private float m_shownHp = 1.0f;
    private float m_turnShown;

    // The lunge: toward m_lungeTo and back, m_impact called at its far end.
    private float m_lunge = -1.0f;
    private Float3 m_lungeTo;
    private Action? m_impact;

    private float m_hit = -1.0f;
    private float m_death = -1.0f;
    private float m_number = -1.0f;
    private bool m_gone;

    public Card Card { get; private set; } = Card.Slime;

    public int Team => m_team;

    public int Slot => m_slot;

    public bool IsPlayer => m_team == 0;

    public int BaseHp { get; private set; }

    public int Hp
    {
        get => m_hpNow;
        private set => m_hpNow = value;
    }

    /// Its unit in the battle (Battle.Units), which decides everything it shows.
    public int UnitId { get; set; } = -1;

    /// The battle's camera, which a slam shakes (its BattleManager's; none on the title's stage).
    public BattleCamera? Camera { get; set; }

    public bool IsDead => Hp <= 0;

    /// An attack, a hit or a death still playing.
    public bool Busy => (m_lunge >= 0.0f) || (m_hit >= 0.0f) || (m_death >= 0.0f) || ClipBusy;

    public string Name => Card.Name;

    public static IEnumerable<Fighter> In(Scene scene)
    {
        foreach (Fighter f in s_all)
        {
            if (ReferenceEquals(f.Scene, scene))
            {
                yield return f;
            }
        }
    }

    public override void OnStart()
    {
        Scene? scene = Scene;
        if (scene == null)
        {
            return;
        }

        Card = Card.Named(m_card);
        BaseHp = Card.Hp;
        Hp = Math.Clamp(Card.Hp, 0, BattleGlobals.MaxHp);
        m_time = m_slot * 0.9f + m_team * 0.4f;
        m_model = scene.FindChildByName(Entity, "Model");
        m_plate = scene.FindChildByName(Entity, "Plate");
        if (m_plate.IsAssigned)
        {
            m_plateHome = scene.GetLocalTransform(m_plate).Position;
        }
        m_ring = scene.FindChildByName(Entity, "Ring");
        m_marker = scene.FindChildByName(Entity, "Marker");
        m_ringScale = m_ring.IsAssigned ? scene.GetLocalTransform(m_ring).Scale : default;
        m_markerScale = m_marker.IsAssigned ? scene.GetLocalTransform(m_marker).Scale : default;
        SetShown(m_ring, false);
        SetShown(m_marker, false);
        StartClips(scene);
        _ = s_all.RemoveAll(f => f.Scene == null); // a stopped scene's, should one not have said
        s_all.Add(this);
    }

    public override void OnDestroy() => s_all.Remove(this);

    public override void OnUpdate(float deltaTime)
    {
        Scene? scene = Scene;
        if ((scene == null) || m_gone)
        {
            return;
        }

        m_time += deltaTime;
        Wire();
        Animate(scene, deltaTime);
        ShowPlate(deltaTime);
    }

    // ---- what the battle asks of it ----

    /// Shows a hit the battle dealt: `taken` off, `hpAfter` left (nought: it dies).
    public void ShowHit(int taken, int hpAfter, bool crit = false)
    {
        Hp = Math.Clamp(hpAfter, 0, BattleGlobals.MaxHp);
        ShowNumber("-" + taken.ToString(CultureInfo.InvariantCulture) + (crit ? "!" : ""), false, crit);
        m_hit = 0.0f;
        if (IsDead)
        {
            ShowEffects([]);
        }

        if (m_moves != null)
        {
            m_hit = -1.0f;
            ClipHit(IsDead);
            return;
        }

        if (IsDead)
        {
            m_death = 0.0f;
        }
    }

    /// Its hit points set as they are, its bar there at once (a practice battle's refill, a new
    /// practice).
    public void ResetHp(int hp)
    {
        Hp = System.Math.Clamp(hp, 0, BattleGlobals.MaxHp);
        m_shownHp = (BaseHp > 0) ? (float)Hp / BaseHp : 0.0f;
    }

    /// An effect at its hit point, left where it was spawned (a burn's flames).
    public void SpawnAt(Guid prefab)
    {
        Scene? scene = Scene;
        if ((scene != null) && (prefab != Guid.Empty))
        {
            _ = scene.GetSystem<PrefabSpawnSystem>()?.Spawn(prefab, HitPoint);
        }
    }

    /// Shows a heal the battle gave: `amount` back, `hpAfter` now.
    public void ShowHeal(int amount, int hpAfter)
    {
        Hp = Math.Clamp(hpAfter, 0, BattleGlobals.MaxHp);
        ShowNumber("+" + amount.ToString(CultureInfo.InvariantCulture), true);
    }

    private void ShowNumber(string text, bool heal, bool crit = false)
    {
        m_number = 0.0f;
        if (Plate("dmg") is Label number)
        {
            number.Text = text;
            Mark(number, "heal", heal);
            Mark(number, "crit", crit); // a critical hit's: bigger, gold
        }
    }

    private static void Mark(Label label, string name, bool on)
    {
        if (on)
        {
            label.AddClass(name);
        }
        else
        {
            label.RemoveClass(name);
        }
    }

    /// Lunges at `target` (a point on the ground) and back; `impact` is called at the far end.
    public void Lunge(Float3 target, Action impact)
    {
        Scene? scene = Scene;
        if (scene == null)
        {
            impact();
            return;
        }

        Float3 from = scene.GetWorldPosition(Entity);
        Float3 to = new Float3(target.X - from.X, 0.0f, target.Z - from.Z);
        float length = MathF.Sqrt((to.X * to.X) + (to.Z * to.Z));
        float go = MathF.Max(0.0f, length - m_reach);
        m_lungeTo = (length > 0.001f) ? to * (go / length) : new Float3(0.0f, 0.0f, 0.0f);
        m_impact = impact;
        m_lunge = 0.0f;
    }

    public void SetTurn(bool on)
    {
        SetShown(m_marker, on && !IsDead);
        SetClass("acting", on && !IsDead);
    }

    public void SetTargetable(bool on)
    {
        SetShown(m_ring, on && !IsDead);
        SetClass("targetable", on && !IsDead);
    }

    /// The pointer is over this fighter while it can be targeted: its plate lit, its target mark
    /// brighter (Marks makes it bigger and quicker too).
    public void SetHovered(bool on)
    {
        m_hovered = on && !IsDead;
        SetClass("hovered", m_hovered);
        Scene? scene = Scene;
        DecalComponentManager? decals = scene?.GetSystem<DecalComponentManager>();
        EntityHandle decal = (m_ring.IsAssigned && (scene != null))
            ? scene.FindChildByName(m_ring, "Decal")
            : EntityHandle.Invalid;
        if ((decals != null) && decal.IsAssigned && decals.Has(decal))
        {
            decals.Edit(decal).Color = m_hovered ? HoverRed : TargetRed;
        }
    }

    private static readonly Color TargetRed = new Color(1.0f, 0.25f, 0.18f, 0.8f);
    private static readonly Color HoverRed = new Color(1.0f, 0.86f, 0.62f, 1.0f);

    /// Whether `entity` is this fighter or anything under it (its model's meshes, its rings).
    public bool Owns(EntityHandle entity)
    {
        Scene? scene = Scene;
        if (scene == null)
        {
            return false;
        }

        for (EntityHandle e = entity; e.IsAssigned && scene.IsValid(e); e = scene.GetParent(e))
        {
            if (e == Entity)
            {
                return true;
            }
        }

        return false;
    }

    // The HP bar's colour by the share left (the sheet's .hp-bar.<stage>::fill): green full,
    // through yellow and orange, red when critical.
    private string m_hpStage = "";

    private static string HpStage(float share) => share switch
    {
        > 0.75f => "hp-full",
        > 0.5f => "hp-high",
        > 0.3f => "hp-mid",
        > 0.15f => "hp-low",
        _ => "hp-critical",
    };

    // The status icons under its name (the plate's status-0..2 slots), and a buff's glow round it.
    private const int StatusSlots = 3;

    private EntityHandle m_aura = EntityHandle.Invalid;
    private EntityHandle m_sleep = EntityHandle.Invalid; // the Zzz over its head while it is asleep (a stun)

    /// Shows the effects it holds now: their icons on its card, the card's border while a buff
    /// holds, and the glow round it (Moveset.FxGuardAura) while one does.
    public void ShowEffects(IReadOnlyList<ActiveEffect> effects)
    {
        for (int i = 0; i < StatusSlots; i++)
        {
            string n = i.ToString(CultureInfo.InvariantCulture);
            bool shown = i < effects.Count;
            if (Plate("status-" + n) is UIWidget slot)
            {
                slot.Displayed = shown;
            }

            if (shown && (Plate("status-icon-" + n) is Image icon))
            {
                icon.Source = Icons.ForEffect(effects[i].Effect);
            }

            if (shown && (Plate("status-n-" + n) is Label turns))
            {
                turns.Text = effects[i].TurnsLeft.ToString(CultureInfo.InvariantCulture);
            }
        }

        // The guard bubble shows a defense buff (Harden, Guard); other buffs (Blessing's attack,
        // Mending's heal) show only on the plate.
        bool buffed = effects.Any(e => !e.Effect.IsDebuff && (e.Effect.Stat == Stat.Defense));
        SetClass("guarded", buffed);
        Scene? scene = Scene;
        if (scene == null)
        {
            return;
        }

        if (buffed && !m_aura.IsAssigned && (Moveset.FxGuardAura != Guid.Empty))
        {
            m_aura = scene.GetSystem<PrefabSpawnSystem>()?.Spawn(Moveset.FxGuardAura, HitPoint)
                ?? EntityHandle.Invalid;
            if (m_aura.IsAssigned)
            {
                scene.SetParent(m_aura, Entity, true); // it moves with the fighter
            }
        }
        else if (!buffed && m_aura.IsAssigned)
        {
            if (scene.IsValid(m_aura))
            {
                scene.DestroyEntity(m_aura);
            }

            m_aura = EntityHandle.Invalid;
        }

        bool asleep = effects.Any(e => e.Effect.Stat == Stat.Stun);
        if (asleep && !m_sleep.IsAssigned && (Moveset.FxAsleep != Guid.Empty))
        {
            m_sleep = scene.GetSystem<PrefabSpawnSystem>()?.Spawn(Moveset.FxAsleep, HeadPoint) ?? EntityHandle.Invalid;
            if (m_sleep.IsAssigned)
            {
                scene.SetParent(m_sleep, Entity, true); // it moves with the fighter
            }
        }
        else if (!asleep && m_sleep.IsAssigned)
        {
            if (scene.IsValid(m_sleep))
            {
                scene.DestroyEntity(m_sleep);
            }

            m_sleep = EntityHandle.Invalid;
        }
    }

    /// An effect over its head, left where it was spawned (a sleeper's Zzz as its turn passes).
    public void SpawnAtHead(Guid prefab)
    {
        Scene? scene = Scene;
        if ((scene != null) && (prefab != Guid.Empty))
        {
            _ = scene.GetSystem<PrefabSpawnSystem>()?.Spawn(prefab, HeadPoint);
        }
    }

    private void SetClass(string name, bool on)
    {
        if (PlateRoot() is not UIWidget root)
        {
            return;
        }

        if (on)
        {
            root.AddClass(name);
        }
        else
        {
            root.RemoveClass(name);
        }
    }

    /// The turn bar's share of the fullest bar (the original's turn bar percentage).
    public void ShowTurnShare(float share) => m_turnShown = Math.Clamp(share, 0.0f, 1.0f);

    // ---- showing it ----

    private void Animate(Scene scene, float deltaTime)
    {
        if (m_moves != null)
        {
            AnimateClips(scene, deltaTime);
            Marks(scene);
            return;
        }

        Float3 offset = new Float3(0.0f, 0.0f, 0.0f);
        float squash = 1.0f + (0.035f * MathF.Sin(m_time * 2.6f));

        if (m_lunge >= 0.0f)
        {
            m_lunge += deltaTime;
            float t;
            if (m_lunge < LungeOut)
            {
                t = Smooth(m_lunge / LungeOut);
            }
            else
            {
                if (m_impact != null)
                {
                    Action impact = m_impact;
                    m_impact = null;
                    impact();
                }

                t = 1.0f - Smooth((m_lunge - LungeOut) / LungeBack);
                if (m_lunge >= LungeOut + LungeBack)
                {
                    m_lunge = -1.0f;
                    t = 0.0f;
                }
            }

            // A hop on the way: up in the middle.
            offset = (m_lungeTo * t) + new Float3(0.0f, 0.35f * MathF.Sin(t * MathF.PI), 0.0f);
        }

        float tint = 1.0f;
        if (m_hit >= 0.0f)
        {
            m_hit += deltaTime;
            float k = 1.0f - Math.Clamp(m_hit / HitTime, 0.0f, 1.0f);
            offset += new Float3(MathF.Sin(m_hit * 70.0f) * 0.09f * k, 0.0f, 0.0f);
            tint = k;
            if (m_hit >= HitTime)
            {
                m_hit = -1.0f;
            }
        }

        float fade = 0.0f;
        if ((m_death >= 0.0f) && (m_hit < 0.0f))
        {
            m_death += deltaTime;
            float k = Math.Clamp(m_death / DeathTime, 0.0f, 1.0f);
            fade = k;
            offset += new Float3(0.0f, -0.9f * k * k, 0.0f);
            squash = 1.0f - (0.4f * k);
            if (m_death >= DeathTime)
            {
                m_death = -1.0f;
                Gone(scene);
                return;
            }
        }

        if (m_model.IsAssigned)
        {
            if ((m_lunge < 0.0f) && (m_death < 0.0f) && !IsDead)
            {
                offset += new Float3(0.0f, 0.03f + (0.03f * MathF.Sin(m_time * 2.6f)), 0.0f);
            }

            scene.SetLocalPosition(m_model, offset);
            float wide = 1.0f + ((1.0f - squash) * 0.5f);
            scene.SetLocalScale(m_model, new Float3(wide, squash, wide));
            if ((m_hit >= 0.0f) || (m_death >= 0.0f))
            {
                Tint(scene, m_model, new Color(1.0f, 1.0f - (0.75f * tint), 1.0f - (0.75f * tint),
                    1.0f), fade);
            }
        }

        Marks(scene);
    }

    /// A ground ring shown: its size (as the scene made it) breathing, turning at `spin`.
    /// The ground marks: the turn mark breathing under the actor wherever it is, the target mark's chevrons turning (bigger,
    /// quicker and brighter under the pointer).
    private void Marks(Scene scene)
    {
        // The turn mark goes with the actor as it walks up to strike and back.
        if (m_marker.IsAssigned && m_model.IsAssigned)
        {
            Float3 at = scene.GetLocalTransform(m_model).Position;
            scene.SetLocalPosition(m_marker, new Float3(at.X, 0.0f, at.Z));
        }

        Pulse(scene, m_marker, m_markerScale, 0.0f, 0.04f, 4.0f);
        Pulse(scene, m_ring, m_hovered ? m_ringScale * 1.3f : m_ringScale,
            m_hovered ? 1.6f : 0.5f, m_hovered ? 0.08f : 0.04f, m_hovered ? 10.0f : 5.0f);
    }

    private void Pulse(Scene scene, EntityHandle ring, Float3 scale, float spin, float amount,
        float rate)
    {
        if (!ring.IsAssigned || !scene.IsActive(ring))
        {
            return;
        }

        float s = 1.0f + (amount * MathF.Sin(m_time * rate));
        scene.SetLocalScale(ring, new Float3(scale.X * s, scale.Y, scale.Z * s));
        scene.SetLocalRotation(ring, Quaternion.FromAxisAngle(Float3.UnitY, m_time * spin));
    }

    /// The plate's bars: the hit points easing down to what they are (the original's MoveTowards),
    /// the turn bar as it stands, and the damage number popping up and fading.
    private void ShowPlate(float deltaTime)
    {
        UIWidget? root = PlateRoot() as UIWidget;
        if (root == null)
        {
            return;
        }

        if (m_plateRising)
        {
            m_plateIn = MathF.Min(1.0f, m_plateIn + (deltaTime / PlateFadeIn));
            m_plateRising = m_plateIn < 1.0f;
        }

        bool away = m_stage != Stage.None;
        float awayTarget = (away && (PlateAway == 1)) ? 0.0f : 1.0f;
        m_plateAway = MoveTowards(m_plateAway, awayTarget, deltaTime / PlateFadeAway);
        root.Opacity = m_plateIn * m_plateAway;

        float hp = (BaseHp > 0) ? (float)Hp / BaseHp : 0.0f;
        m_shownHp = MoveTowards(m_shownHp, hp, 0.6f * deltaTime);
        if (root.FindElement("hp") is ProgressBar hpBar)
        {
            hpBar.Value = m_shownHp;
            string stage = HpStage(m_shownHp);
            if (stage != m_hpStage)
            {
                if (m_hpStage.Length > 0)
                {
                    hpBar.RemoveClass(m_hpStage);
                }

                hpBar.AddClass(stage);
                m_hpStage = stage;
            }
        }

        if (root.FindElement("hp-text") is Label hpText)
        {
            hpText.Text = Hp.ToString(CultureInfo.InvariantCulture) + " / "
                + BaseHp.ToString(CultureInfo.InvariantCulture);
        }

        if (root.FindElement("turn") is ProgressBar turnBar)
        {
            turnBar.Value = m_turnShown;
        }

        if (root.FindElement("dmg") is Label number)
        {
            if (m_number >= 0.0f)
            {
                m_number += deltaTime;
                float k = Math.Clamp(m_number / NumberTime, 0.0f, 1.0f);
                number.Opacity = 1.0f - (k * k);
                float pop = 1.0f + (0.6f * MathF.Max(0.0f, 1.0f - (k * 6.0f)));
                number.Scale = new Float2(pop, pop);
                if (m_number >= NumberTime)
                {
                    m_number = -1.0f;
                }
            }
            else
            {
                number.Opacity = 0.0f;
            }
        }
    }

    /// The plate's tree, once its billboard has built it (the frame after the scene starts).
    private Node? PlateRoot()
    {
        Scene? scene = Scene;
        GuiBillboardComponentManager? boards = scene?.GetSystem<GuiBillboardComponentManager>();
        if ((boards == null) || !m_plate.IsAssigned || !boards.Has(m_plate))
        {
            return null;
        }

        return boards.Get(m_plate).Root;
    }

    private Node? Plate(string id) => PlateRoot()?.FindElement(id);

    /// The plate's name and its size class, once it is built.
    private void Wire()
    {
        if (m_wired)
        {
            return;
        }

        UIWidget? root = PlateRoot() as UIWidget;
        if (root == null)
        {
            return;
        }

        m_wired = true;
        root.AddClass(m_size);
        root.AddClass(IsPlayer ? "ally" : "enemy");
        ShowEffects([]); // none yet: the slots hidden
        if (root.FindElement("name") is Label name)
        {
            name.Text = Card.Name;
        }

        if (root.FindElement("badge") is Image badge)
        {
            badge.Source = Icons.ForRole(Card.Name);
        }
    }

    /// Dead and faded: the fighter, its plate and its marks hidden (the original disabled the
    /// entity).
    private void Gone(Scene scene)
    {
        m_gone = true;
        SetShown(m_ring, false);
        SetShown(m_marker, false);
        GuiBillboardComponentManager? boards = scene.GetSystem<GuiBillboardComponentManager>();
        if ((boards != null) && m_plate.IsAssigned && boards.Has(m_plate))
        {
            boards.Edit(m_plate).Visible = false;
        }

        if (m_model.IsAssigned)
        {
            scene.SetActive(m_model, false);
        }
    }

    /// Every mesh under `entity` dithered out by `fade` (0 solid, 1 gone), its tint untouched.
    private static void Fade(Scene scene, EntityHandle entity, float fade)
    {
        MeshComponentManager? meshes = scene.GetSystem<MeshComponentManager>();
        if (meshes != null)
        {
            FadeUnder(scene, meshes, entity, fade);
        }
    }

    private static void FadeUnder(Scene scene, MeshComponentManager meshes, EntityHandle entity,
        float fade)
    {
        if (meshes.Has(entity))
        {
            meshes.Edit(entity).Fade = fade;
        }

        for (EntityHandle child = scene.GetFirstChild(entity); child.IsAssigned;
            child = scene.GetNextSibling(child))
        {
            FadeUnder(scene, meshes, child, fade);
        }
    }

    private void SetShown(EntityHandle entity, bool shown)
    {
        Scene? scene = Scene;
        if ((scene != null) && entity.IsAssigned)
        {
            scene.SetActive(entity, shown);
        }
    }

    /// Every mesh under `entity` tinted and faded (through Edit, so the renderer sees it).
    private static void Tint(Scene scene, EntityHandle entity, Color color, float fade)
    {
        MeshComponentManager? meshes = scene.GetSystem<MeshComponentManager>();
        if (meshes == null)
        {
            return;
        }

        TintUnder(scene, meshes, entity, color, fade);
    }

    private static void TintUnder(Scene scene, MeshComponentManager meshes, EntityHandle entity,
        Color color, float fade)
    {
        if (meshes.Has(entity))
        {
            ref MeshComponent mesh = ref meshes.Edit(entity);
            mesh.Color = color;
            mesh.Fade = fade;
        }

        for (EntityHandle child = scene.GetFirstChild(entity); child.IsAssigned;
            child = scene.GetNextSibling(child))
        {
            TintUnder(scene, meshes, child, color, fade);
        }
    }

    private static float Smooth(float t)
    {
        t = Math.Clamp(t, 0.0f, 1.0f);
        return t * t * (3.0f - (2.0f * t));
    }

    private static float MoveTowards(float a, float b, float rate)
    {
        float diff = b - a;
        return (MathF.Abs(diff) <= rate) ? b : a + (MathF.Sign(diff) * rate);
    }
}
