using System;
using System.Collections.Generic;
using Diligent.Behavior;
using Diligent.Core;
using Diligent.Engine.Animation;
using Diligent.Engine.Render;
using Diligent.Scenes;
using Diligent.Scenes.Resource;
using Particles;
using Action = System.Action;
using Math = System.Math;

/// Fighter's animated side, for a card whose model has a moveset (Moves.cs). Under the fighter's
/// Model the scene puts the model's prefab instance (whose root plays the clips, and whose
/// ClipRelay passes their events up here as "clip" messages), and under that root the sockets its
/// moves need (bone attachments, which follow the animator above them):
/// - BeamSocket (on the beam bone), BeamCharge and BeamFire under it: Pip's Dragon Beam.
/// - CastSocket (on the fx_cast bone): where the Slime's Goo Spit leaves its mouth.
///
/// An attack: a melee move turns to the target and walks up to it, plays its clip, lands at the
/// clip's "hit" (its effect spawned on the target) and walks back after "recovered"; a beam lands
/// at "fire_start" and fires until "fire_stop", aimed at the target, an impact effect where it
/// meets it; a projectile leaves at "projectile" and lands when it arrives. A hit taken plays
/// TakeHit (back to Idle at its "recovered"), a death Die, the body fading out (a dither) once it
/// has "settled", then gone with its plate.
/// Each stage also ends on a timeout, so a clip whose events are missing cannot stall the battle.
public sealed partial class Fighter
{
    /// The model's variant: "Green" the angry Slime, whose goo is green (its look is ModelVariant's).
    [BehaviorProperty]
    private string m_variant = "";

    private const float WalkUp = 0.35f;
    private const float WalkBack = 0.4f;
    private const float MeleeReach = 1.1f;
    private const float BlobFlight = 0.45f;
    private const float BlobArc = 0.35f;
    private const float StrikeTimeout = 3.0f;
    private const float HitTimeout = 1.2f;
    private const float DieTimeout = 2.5f;

    /// The longest an entrance may take before the fighter idles anyway (its "arrived" missed).
    private const float ArriveTimeout = 2.2f;

    /// How hard a fighter landing on its entrance shakes the camera.
    private const float ArriveShake = 0.12f;

    /// After Die settles: a moment down, then the body dithers away.
    private const float FadeOutDelay = 0.3f;
    private const float FadeOutTime = 0.8f;

    // A one-shot effect on a target is brought out of its body toward the camera (its body's radius,
    // a little more for a boxy one, and this beyond), so the body hides none of the billboard.
    private const float TowardCamera = 0.15f;
    private const float BodyClearance = 1.2f;

    // Where the beam meets the target: a little in from its surface, then out toward the camera.
    private const float ImpactInset = 0.05f;

    // BeamFire's streaks (effects.py's fire()): their particles end their speed (17) by their
    // life (0.18) plus the spawn box's half-length (0.16) out; a streak is centred on its
    // particle, half its widest (0.3) long and stretched by its speed times the stretch (0.1).
    private const float BeamTravel = (17.0f * 0.18f) + 0.16f;
    private const float BeamHalfStreak = 0.15f;
    private const float BeamStretch = 17.0f * 0.1f;
    private const float BeamTipShown = 0.5f;
    private const float ImpactTowardCamera = 0.1f;

    private enum Stage
    {
        None,
        WalkUp,
        Strike,
        WalkBack,
    }

    private Moveset? m_moves;
    private EntityHandle m_anim;
    private EntityHandle m_beamSocket;
    private EntityHandle m_castSocket;

    private Stage m_stage;
    private float m_stageTime;
    private Move? m_move;
    private Fighter? m_target;
    private List<Fighter> m_targets = [];
    private Action? m_land;
    private Float3 m_reachTo;
    private Float3 m_reachFrom;
    private float m_turnTo;

    private bool m_charging;
    private bool m_firing;
    private bool m_attacked;
    private EntityHandle m_impactFx = EntityHandle.Invalid;

    private EntityHandle m_blob = EntityHandle.Invalid;
    private float m_blobTime = -1.0f;
    private Float3 m_blobFrom;

    private float m_hitClip = -1.0f;
    private float m_dieClip = -1.0f;
    private float m_arriveClip = -1.0f;

    /// Seconds into the fade after Die settles, or -1.
    private float m_fadeOut = -1.0f;

    private bool ClipBusy =>
        (m_stage != Stage.None) || (m_blobTime >= 0.0f) || (m_hitClip >= 0.0f) || (m_dieClip >= 0.0f)
        || (m_fadeOut >= 0.0f) || (m_arriveClip >= 0.0f);

    /// Where a hit lands on this fighter: over its feet at its body's middle (the model's height
    /// for it, as the scene scales the model).
    public Float3 HitPoint
    {
        get
        {
            Scene? scene = Scene;
            if (scene == null)
            {
                return default;
            }

            float height = (m_moves != null) && m_anim.IsAssigned
                ? m_moves.HitHeight * scene.GetWorldScale(m_anim).Y
                : 0.9f;
            return scene.GetWorldPosition(Entity) + new Float3(0.0f, height, 0.0f);
        }
    }

    /// The top of this fighter's head (its moveset's HeadHeight and HeadForward, as the scene
    /// scales and turns the model); for a model without them, or a placeholder, twice HitPoint's
    /// height.
    public Float3 HeadPoint
    {
        get
        {
            Scene? scene = Scene;
            if (scene == null)
            {
                return default;
            }

            Float3 feet = scene.GetWorldPosition(Entity);
            if ((m_moves == null) || !m_anim.IsAssigned || (m_moves.HeadHeight <= 0.0f))
            {
                return feet + ((HitPoint - feet) * 2.0f);
            }

            float scale = scene.GetWorldScale(m_anim).Y;
            Float3 facing = Diligent.Core.Math.RotateVector(scene.GetWorldRotation(m_anim), Float3.UnitZ);
            return feet + new Float3(0.0f, m_moves.HeadHeight * scale, 0.0f) + (facing * (m_moves.HeadForward * scale));
        }
    }

    /// How far this fighter's body reaches out from HitPoint: the model's, as the scene scales it,
    /// or a placeholder's by its size class.
    public float BodyRadius
    {
        get
        {
            Scene? scene = Scene;
            if ((scene != null) && (m_moves != null) && m_anim.IsAssigned)
            {
                return m_moves.BodyRadius * scene.GetWorldScale(m_anim).X;
            }

            return (m_size == "large") ? 0.5f : 0.3f;
        }
    }

    public override void OnConfigure() => Messages.Subscribe("clip", payload => OnClip(payload.AsText()));

    private void StartClips(Scene scene)
    {
        m_moves = Moveset.For(Card.Name, m_variant);
        if ((m_moves == null) || !m_model.IsAssigned)
        {
            m_moves = null;
            return;
        }

        m_anim = scene.GetFirstChild(m_model);
        m_beamSocket = scene.FindChildByName(m_anim, "BeamSocket");
        m_castSocket = scene.FindChildByName(m_anim, "CastSocket");
    }

    // ---- what the battle asks of it ----

    /// Uses skill `index` on `target`: `impact` is called where it lands (for a skill for all,
    /// it hits them all; the effect shows on `target`).
    public void Attack(int index, Fighter target, IReadOnlyList<Fighter> targets, Action impact)
    {
        Scene? scene = Scene;
        if ((m_moves == null) || (scene == null))
        {
            Lunge(scene != null ? scene.GetWorldPosition(target.Entity) : default, impact);
            return;
        }

        m_move = m_moves.Skills[Math.Min(index, m_moves.Skills.Length - 1)];
        m_target = target;
        m_targets = [.. targets];
        m_land = impact;
        m_stageTime = 0.0f;
        m_attacked = true;

        // Turn to face it: the yaw from the way the model faces to the target, on the ground.
        Float3 self = scene.GetWorldPosition(Entity);
        Float3 to = scene.GetWorldPosition(target.Entity) - self;
        Float3 facing = Diligent.Core.Math.RotateVector(scene.GetWorldRotation(m_anim), Float3.UnitZ);
        float cross = (facing.Z * to.X) - (facing.X * to.Z);
        float dot = (facing.X * to.X) + (facing.Z * to.Z);
        m_turnTo = MathF.Atan2(cross, dot);

        if (m_move.Kind == MoveKind.Melee)
        {
            float length = MathF.Sqrt((to.X * to.X) + (to.Z * to.Z));
            float go = MathF.Max(0.0f, length - MeleeReach);
            m_reachTo = (length > 0.001f) ? new Float3(to.X, 0.0f, to.Z) * (go / length) : default;
            m_stage = Stage.WalkUp;
            PlayClip(m_moves.Walk, 0.15f, true);
        }
        else
        {
            m_reachTo = default;
            m_stage = Stage.Strike;
            PlayClip(m_move.Clip, 0.15f, true);
        }
    }

    /// The battle is being set: the fighter's entrance onto the field (its Arrive clip), then Idle.
    /// False when its model has none (it simply stands there).
    public bool Arrive()
    {
        if ((m_moves == null) || (m_moves.Arrive == Guid.Empty) || IsDead)
        {
            return false;
        }

        m_arriveClip = 0.0f;
        m_plateIn = 0.0f; // its plate shows once it has settled
        m_plateRising = false;
        PlayClip(m_moves.Arrive, 0.0f, true);
        return true;
    }

    /// The battle is won: celebrate (the living).
    public void Celebrate()
    {
        if ((m_moves != null) && !IsDead)
        {
            PlayClip(m_moves.Celebrate, 0.2f, true);
        }
    }

    private void ClipHit(bool dead)
    {
        if (m_moves == null)
        {
            return;
        }

        if (dead)
        {
            m_hitClip = -1.0f;
            m_dieClip = 0.0f;
            PlayClip(m_moves.Die, 0.05f, true);
        }
        else
        {
            m_hitClip = 0.0f;
            PlayClip(m_moves.TakeHit, 0.05f, true);
        }
    }

    // ---- the clip's events ----

    private void OnClip(string name)
    {
        Scene? scene = Scene;
        if ((m_moves == null) || (scene == null))
        {
            return;
        }

        switch (name)
        {
            case "hit":
                if ((m_stage == Stage.Strike) && (m_move?.Kind == MoveKind.Melee))
                {
                    Land();
                    SpawnOn(scene, m_move.Effect, m_target);
                }
                else if ((m_stage == Stage.Strike) && (m_move?.Kind == MoveKind.Slam))
                {
                    Land();
                    foreach (Fighter t in m_targets)
                    {
                        SpawnOn(scene, m_move.Effect, t);
                    }

                    if (m_move.Shake > 0.0f)
                    {
                        Camera?.Shake(scene, SlamShake * m_move.Shake);
                    }
                }

                break;

            case "shell":
                if ((m_stage == Stage.Strike) && (m_move?.Kind == MoveKind.Guard))
                {
                    Land();
                    // On each one it reached: itself (Harden), or every ally (Guard, Heal).
                    if (m_targets.Count == 0)
                    {
                        _ = Spawn(scene, m_move.Effect, HitPoint);
                    }

                    foreach (Fighter t in m_targets)
                    {
                        SpawnOn(scene, m_move.Effect, t);
                    }
                }

                break;

            case "charge_start":
                m_charging = true;
                Effects()?.Restart(Socket("BeamCharge"));
                break;

            case "fire_start":
                m_charging = false;
                m_firing = true;
                Effects()?.Stop(Socket("BeamCharge"));
                m_impactFx = Spawn(scene, Moveset.FxBeamImpact, default);
                AimBeam(scene);
                Effects()?.Restart(Socket("BeamFire"));
                Land();
                break;

            case "fire_stop":
                StopBeam();
                break;

            case "projectile":
                if ((m_stage == Stage.Strike) && (m_move?.Kind == MoveKind.Projectile))
                {
                    m_blobFrom = m_castSocket.IsAssigned
                        ? scene.GetWorldPosition(m_castSocket)
                        : scene.GetWorldPosition(Entity) + new Float3(0.0f, m_moves.HitHeight, 0.0f);
                    m_blob = Spawn(scene, m_move.Effect, m_blobFrom);
                    m_blobTime = 0.0f;
                    if (m_blob.IsAssigned && (m_target != null))
                    {
                        // Turned to face where it flies (its model faces +Z): a fist knuckles-first.
                        Float3 d = m_target.HitPoint - m_blobFrom;
                        scene.SetLocalRotation(m_blob, Quaternion.FromAxisAngle(Float3.UnitY, MathF.Atan2(d.X, d.Z)));
                    }
                }

                break;

            case "land" when m_arriveClip >= 0.0f:
                Camera?.Shake(scene, ArriveShake); // it touches down
                break;

            case "arrived":
                if (m_arriveClip >= 0.0f)
                {
                    m_arriveClip = -1.0f;
                    m_plateRising = true;
                    PlayClip(m_moves.Idle, 0.1f, true); // its entrance ends on Idle's first pose
                }

                break;

            case "recovered":
                if (m_stage == Stage.Strike)
                {
                    EndStrike();
                }
                else if (m_hitClip >= 0.0f)
                {
                    m_hitClip = -1.0f;
                    if (!IsDead)
                    {
                        PlayClip(m_moves.Idle, 0.25f, false);
                    }
                }

                break;

            case "hit_ground":
                // A death's own effect where it falls (the Golem's rubble and dust).
                if ((m_dieClip >= 0.0f) && (m_moves.DeathEffect != Guid.Empty))
                {
                    _ = Spawn(scene, m_moves.DeathEffect, scene.GetWorldPosition(Entity) + new Float3(0.0f, 0.3f, 0.0f));
                }

                break;

            case "settled":
                if (m_dieClip >= 0.0f)
                {
                    m_dieClip = -1.0f;
                    m_fadeOut = 0.0f;
                }

                break;
        }
    }

    // The attack lands: once.
    private void Land()
    {
        Action? land = m_land;
        m_land = null;
        land?.Invoke();
    }

    private void EndStrike()
    {
        StopBeam();
        if (m_blobTime < 0.0f)
        {
            Land(); // a clip that never said where it landed still lands (a blob, when it does)
        }
        if (m_move?.Kind == MoveKind.Melee)
        {
            m_stage = Stage.WalkBack;
            m_stageTime = 0.0f;
            m_reachFrom = m_reachTo;
        }
        else
        {
            m_stage = Stage.None;
        }

        if (m_moves != null)
        {
            PlayClip(m_moves.Idle, 0.25f, false);
        }
    }

    private void StopBeam()
    {
        if (!m_firing)
        {
            return;
        }

        m_firing = false;
        Effects()?.Stop(Socket("BeamFire"));
        if (m_impactFx.IsAssigned)
        {
            Effects()?.Stop(m_impactFx);
            m_impactFx = EntityHandle.Invalid;
        }
    }

    // ---- each frame ----

    private void AnimateClips(Scene scene, float deltaTime)
    {
        KeepStopped("BeamCharge", m_charging);
        KeepStopped("BeamFire", m_firing);
        if (m_firing)
        {
            AimBeam(scene);
        }

        m_stageTime += deltaTime;
        float turn = 0.0f;
        Float3 offset = default;
        switch (m_stage)
        {
            case Stage.WalkUp:
            {
                float t = Smooth(m_stageTime / WalkUp);
                offset = m_reachTo * t;
                turn = m_turnTo * t;
                if (m_stageTime >= WalkUp)
                {
                    m_stage = Stage.Strike;
                    m_stageTime = 0.0f;
                    PlayClip(m_move!.Clip, 0.1f, true);
                }

                break;
            }

            case Stage.Strike:
                offset = m_reachTo;
                turn = m_turnTo;
                if (m_stageTime >= StrikeTimeout)
                {
                    EndStrike();
                }

                break;

            case Stage.WalkBack:
            {
                float t = Smooth(m_stageTime / WalkBack);
                offset = m_reachFrom * (1.0f - t);
                turn = m_turnTo * (1.0f - t);
                if (m_stageTime >= WalkBack)
                {
                    m_stage = Stage.None;
                    offset = default;
                    turn = 0.0f;
                }

                break;
            }
        }

        if (m_plate.IsAssigned)
        {
            // Following the fighter out to its target and back, or over its spot.
            scene.SetLocalPosition(m_plate, m_plateHome + ((PlateAway == 2) ? offset : default));
        }

        if (m_model.IsAssigned)
        {
            scene.SetLocalPosition(m_model, offset);
            scene.SetLocalRotation(m_model, Quaternion.FromAxisAngle(Float3.UnitY, turn));
        }

        Fly(scene, deltaTime);

        if (m_hitClip >= 0.0f)
        {
            m_hitClip += deltaTime;
            if (m_hitClip >= HitTimeout)
            {
                OnClip("recovered");
            }
        }

        if (m_arriveClip >= 0.0f)
        {
            m_arriveClip += deltaTime;
            if (m_arriveClip >= ArriveTimeout)
            {
                OnClip("arrived");
            }
        }

        if (m_dieClip >= 0.0f)
        {
            m_dieClip += deltaTime;
            if (m_dieClip >= DieTimeout)
            {
                OnClip("settled");
            }
        }

        if (m_fadeOut >= 0.0f)
        {
            m_fadeOut += deltaTime;
            float fade = Math.Clamp((m_fadeOut - FadeOutDelay) / FadeOutTime, 0.0f, 1.0f);
            Fade(scene, m_model, fade);
            if (fade >= 1.0f)
            {
                m_fadeOut = -1.0f;
                Gone(scene);
            }
        }
    }

    // The projectile: an arc from the mouth to the target's hit point; where it lands, the splat
    // and the hit, the blob's emission stopped (its FxLifetime removes it).
    private void Fly(Scene scene, float deltaTime)
    {
        if (m_blobTime < 0.0f)
        {
            return;
        }

        m_blobTime += deltaTime;
        Float3 to = m_target?.HitPoint ?? m_blobFrom;
        float t = Math.Clamp(m_blobTime / BlobFlight, 0.0f, 1.0f);
        Float3 at = m_blobFrom + ((to - m_blobFrom) * t) + new Float3(0.0f, BlobArc * MathF.Sin(t * MathF.PI), 0.0f);
        if (m_blob.IsAssigned && scene.IsValid(m_blob))
        {
            scene.SetLocalPosition(m_blob, at);
        }

        if (t < 1.0f)
        {
            return;
        }

        m_blobTime = -1.0f;
        if (m_blob.IsAssigned && scene.IsValid(m_blob))
        {
            Effects()?.Stop(m_blob);
            EntityHandle body = scene.FindChildByName(m_blob, "Body"); // a solid projectile's model
            if (body.IsAssigned)
            {
                scene.SetActive(body, false);
            }
        }

        m_blob = EntityHandle.Invalid;
        SpawnOn(scene, m_move?.Splat ?? default, m_target);
        Land();
    }

    // ---- camera shake ----

    // A heavy landing shakes the camera: a jolt that dies away (its strength in metres), the
    // camera put back where it was at the end.
    private const float SlamShake = 0.16f;

    // ---- the beam ----

    // The beam streams out along BeamFire's +Y: turn that (under the socket, which rides the beam
    // bone) toward the target, whatever the head does, and stretch it along +Y so its farthest
    // streak's tip ends on the target's surface (a locally simulated effect's particles, and its
    // streaks, take their entity's scale); the impact there.
    private void AimBeam(Scene scene)
    {
        EntityHandle beam = Socket("BeamFire");
        if (!beam.IsAssigned || !m_beamSocket.IsAssigned || (m_target == null))
        {
            return;
        }

        Float3 from = scene.GetWorldPosition(beam);
        Float3 to = m_target.HitPoint - from;
        float distance = Diligent.Core.Math.Length(to);
        if (distance < 1e-3f)
        {
            return;
        }

        float reach = Math.Max(distance - m_target.BodyRadius, 0.1f);
        Float3 surface = from + (to * (reach / distance));
        if (m_impactFx.IsAssigned && scene.IsValid(m_impactFx))
        {
            Float3 p = from + (to * ((reach + ImpactInset) / distance));
            scene.SetLocalPosition(m_impactFx, TowardTheCamera(scene, p, ImpactTowardCamera));
        }

        Quaternion socket = scene.GetWorldRotation(m_beamSocket);
        Float3 dir = Diligent.Core.Math.Normalized(
            Diligent.Core.Math.RotateVector(Diligent.Core.Math.Inverse(socket), to));
        Float3 up = Float3.UnitY;
        Float3 axis = Diligent.Core.Math.Cross(up, dir);
        float sin = Diligent.Core.Math.Length(axis);
        float cos = Diligent.Core.Math.Dot(up, dir);
        scene.SetLocalRotation(beam, sin < 1e-5f
            ? Quaternion.Identity
            : Quaternion.FromAxisAngle(axis * (1.0f / sin), MathF.Atan2(sin, cos)));

        // At a world scale `w` along the beam a streak's particle ends BeamTravel * w out, and the
        // streak reaches half its length past it, BeamHalfStreak * (1 + BeamStretch * w) (its
        // width not scaled, its length growing with its scaled speed), of which the soft dot shows
        // about half.
        float tip = BeamTipShown * BeamHalfStreak;
        float w = Math.Max((reach - tip) / (BeamTravel + (tip * BeamStretch)), 0.02f);
        float socketScale = Math.Max(scene.GetWorldScale(m_beamSocket).Y, 1e-3f);
        scene.SetLocalScale(beam, new Float3(1.0f, w / socketScale, 1.0f));
    }

    // An effect plays as it loads: until the first attack, one that did is emptied, not just
    // stopped (a stop lets its live particles run out, which would show as a glow at idle).
    private void KeepStopped(string name, bool on)
    {
        ParticleEffectComponentManager? effects = Effects();
        EntityHandle effect = Socket(name);
        if (on || (effects == null) || !effect.IsAssigned || !effects.IsPlaying(effect))
        {
            return;
        }

        if (!m_attacked)
        {
            effects.Restart(effect);
        }

        effects.Stop(effect);
    }

    private EntityHandle Socket(string name)
    {
        Scene? scene = Scene;
        return ((scene != null) && m_beamSocket.IsAssigned)
            ? scene.FindChildByName(m_beamSocket, name)
            : EntityHandle.Invalid;
    }

    // ---- helpers ----

    private void PlayClip(Guid clip, float blend, bool fromStart)
    {
        SkeletalAnimationComponentManager? animation = Scene?.GetSystem<SkeletalAnimationComponentManager>();
        if ((animation == null) || !m_anim.IsAssigned || (clip == Guid.Empty))
        {
            return;
        }

        animation.SetClip(m_anim, clip, blend);
        if (fromStart)
        {
            animation.SetTime(m_anim, 0.0f);
            animation.Play(m_anim);
        }
    }

    private ParticleEffectComponentManager? Effects() =>
        Scene?.GetSystem<ParticleEffectComponentManager>();

    private static EntityHandle Spawn(Scene scene, Guid prefab, Float3 at) =>
        (prefab == Guid.Empty)
            ? EntityHandle.Invalid
            : scene.GetSystem<PrefabSpawnSystem>()?.Spawn(prefab, at) ?? EntityHandle.Invalid;

    private static void SpawnOn(Scene scene, Guid prefab, Fighter? target)
    {
        if (target != null)
        {
            _ = Spawn(scene, prefab, TowardTheCamera(scene, target.HitPoint,
                (target.BodyRadius * BodyClearance) + TowardCamera));
        }
    }

    private static Float3 TowardTheCamera(Scene scene, Float3 at, float distance)
    {
        EntityHandle camera = scene.FindEntityByName("Camera");
        if (!camera.IsAssigned)
        {
            return at;
        }

        Float3 d = scene.GetWorldPosition(camera) - at;
        return (Diligent.Core.Math.LengthSquared(d) > 1e-6f)
            ? at + (Diligent.Core.Math.Normalized(d) * distance)
            : at;
    }
}
