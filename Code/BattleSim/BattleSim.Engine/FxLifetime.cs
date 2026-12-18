using Diligent.Behavior;

/// FxLifetime: a one-shot effect's entity (an Fx prefab, spawned where a hit lands) removes itself
/// `lifetime` seconds after it starts, once its particles have played out.
public sealed class FxLifetime : EntityBehavior
{
    [BehaviorProperty]
    private float m_lifetime = 1.0f;

    private float m_age;

    public override void OnUpdate(float deltaTime)
    {
        m_age += deltaTime;
        if (m_age >= m_lifetime)
        {
            Scene?.DestroyEntity(Entity);
        }
    }
}
