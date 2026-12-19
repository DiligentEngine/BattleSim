using System;
using Diligent.Core;
using Diligent.Engine.Sequencing;
using Diligent.Scenes;
using Diligent.Sequencing;
using Math = System.Math;
using SequencePlay = Diligent.Sequencing.SequencePlay;

/// The battle's camera, one a scene (its BattleManager's): the rig scenes.py builds (CameraRig, the
/// pivot in the middle of the arena, turned to the slant; CameraShot under it, the identity at rest;
/// the Camera under that) and what moves it for a moment of the battle.
///
/// A shot is a sequence asset (shots.py) played on CameraShot and the Camera's lens, finishing with
/// "restore", while the rig slides part of the way toward the shot's focus and back, so the push
/// lands on who was hit. A shake (a slam's quake) moves the Camera itself, about where it rests.
/// Shots keep a little apart, so a battle is not all cuts; a knockout always gets its own.
public sealed class BattleCamera
{
    public enum Shot
    {
        Impact,
        Knockout,
        Sweep,
    }

    // The shots' sequences (codeids.py writes these).
    private static readonly Guid ShotImpact = new Guid("1d0fe152-20fb-4624-ab65-ce8c91ba65c1");
    private static readonly Guid ShotKnockout = new Guid("8d2b8264-5974-4ac8-b38d-9e6fafb73c6c");
    private static readonly Guid ShotSweep = new Guid("8ffe1d7c-25e2-48b1-9d2c-3bdcf86e6470");

    /// Seconds after a shot before the next (a knockout's aside).
    private const float ShotGap = 2.5f;
    private const float ShakeTime = 0.45f;
    private const float ShakeRate = 38.0f;

    private EntityHandle m_rig = EntityHandle.Invalid;
    private EntityHandle m_shot = EntityHandle.Invalid;
    private EntityHandle m_camera = EntityHandle.Invalid;
    private Float3 m_rigHome;
    private Float3 m_cameraHome;

    private uint m_play;
    private Float3 m_focus;
    private float m_pull;
    private float m_time = -1.0f;
    private float m_length;
    private float m_sinceShot = ShotGap;

    private float m_shakeTime = -1.0f;
    private float m_shakeStrength;

    /// Shots on (the shake is the move's, and stays).
    public bool ShotsOn { get; set; } = true;

    /// Whether a shot is playing.
    public bool Busy => m_time >= 0.0f;

    /// Frames `shot` on `focus` (a point in the arena). False when it does not play: shots off, too
    /// soon after the last, or no rig.
    public bool Play(Scene scene, Shot shot, Float3 focus)
    {
        if (!ShotsOn || !Find(scene) || ((shot != Shot.Knockout) && (m_sinceShot < ShotGap)))
        {
            return false;
        }

        SequenceSystem? sequences = scene.GetSystem<SequenceSystem>();
        if (sequences == null)
        {
            return false;
        }

        Stop(scene);
        (Guid sequence, float pull) = shot switch
        {
            Shot.Knockout => (ShotKnockout, 0.55f),
            Shot.Sweep => (ShotSweep, 0.25f),
            _ => (ShotImpact, 0.45f),
        };
        uint id = sequences.Make(sequence, SequenceFinish.Restore);
        SequencePlay? play = sequences.Find(id);
        if (play == null)
        {
            return false;
        }

        _ = play.Bind("Shot", m_shot);
        _ = play.Bind("Lens", m_camera);
        _ = sequences.Start(id);
        m_play = id;
        m_length = MathF.Max(play.Duration, 0.1f);
        m_focus = focus;
        m_pull = pull;
        m_time = 0.0f;
        m_sinceShot = 0.0f;
        return true;
    }

    /// A quake of `strength` metres at its start, dying away.
    public void Shake(Scene scene, float strength)
    {
        if (Find(scene))
        {
            m_shakeTime = 0.0f;
            m_shakeStrength = strength;
        }
    }

    /// Steps the shot's slide and the shake (each frame, in the scene's time).
    public void Update(Scene scene, float deltaTime)
    {
        m_sinceShot += deltaTime;
        if (!m_rig.IsAssigned || !scene.IsValid(m_rig))
        {
            return;
        }

        if (m_time >= 0.0f)
        {
            m_time += deltaTime;
            if (m_time >= m_length)
            {
                m_time = -1.0f;
                m_play = 0; // ended: the sequence has put its own back
                scene.SetLocalPosition(m_rig, m_rigHome);
            }
            else
            {
                float k = m_pull * Envelope(m_time / m_length);
                Float3 to = m_rigHome + ((m_focus - m_rigHome) * k);
                scene.SetLocalPosition(m_rig, new Float3(to.X, m_rigHome.Y, to.Z));
            }
        }

        if (m_shakeTime >= 0.0f)
        {
            m_shakeTime += deltaTime;
            if (m_shakeTime >= ShakeTime)
            {
                m_shakeTime = -1.0f;
                scene.SetLocalPosition(m_camera, m_cameraHome);
            }
            else
            {
                // Decaying, mostly vertical (a ground quake), two unrelated rates so it does not
                // read as a wobble.
                float fall = 1.0f - (m_shakeTime / ShakeTime);
                float a = m_shakeStrength * fall * fall;
                float x = MathF.Sin(m_shakeTime * ShakeRate * 1.3f) * 0.5f;
                float y = MathF.Sin((m_shakeTime * ShakeRate) + 1.7f);
                scene.SetLocalPosition(m_camera, m_cameraHome + new Float3(x * a, y * a, 0.0f));
            }
        }
    }

    /// Everything back where it rests: a shot stopped (its sequence restores), the rig home.
    public void Stop(Scene scene)
    {
        if (m_play != 0)
        {
            scene.GetSystem<SequenceSystem>()?.Stop(m_play);
            m_play = 0;
        }

        if (m_rig.IsAssigned && scene.IsValid(m_rig))
        {
            scene.SetLocalPosition(m_rig, m_rigHome);
        }

        m_time = -1.0f;
    }

    /// In fast, held, out slower: 0 to 1 and back over a shot's length (t from 0 to 1).
    private static float Envelope(float t)
    {
        const float In = 0.15f;
        const float Out = 0.45f;
        if (t < In)
        {
            return Smooth(t / In);
        }

        return (t > 1.0f - Out) ? Smooth((1.0f - t) / Out) : 1.0f;
    }

    private static float Smooth(float x)
    {
        x = Math.Clamp(x, 0.0f, 1.0f);
        return x * x * (3.0f - (2.0f * x));
    }

    /// The rig's three entities and where they rest, found once.
    private bool Find(Scene scene)
    {
        if (m_rig.IsAssigned && scene.IsValid(m_rig))
        {
            return true;
        }

        m_rig = scene.FindEntityByName("CameraRig");
        m_shot = scene.FindEntityByName("CameraShot");
        m_camera = scene.FindEntityByName("Camera");
        if (!m_rig.IsAssigned || !m_shot.IsAssigned || !m_camera.IsAssigned)
        {
            m_rig = EntityHandle.Invalid;
            return false;
        }

        m_rigHome = scene.GetLocalTransform(m_rig).Position;
        m_cameraHome = scene.GetLocalTransform(m_camera).Position;
        return true;
    }
}
