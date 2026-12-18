using Diligent.Behavior;
using Diligent.Engine.Animation;
using Diligent.Scenes;

/// ClipRelay: on an animated model's root (a prefab instance under a fighter's Model; the scene
/// adds it to the instance), passes the clip events its animation fires ("hit", "recovered", ...)
/// up to the topmost entity above it, the fighter, as "clip" messages. A clip's events go to the
/// entity that plays it, and the fighter's behaviour sits higher up.
public sealed class ClipRelay : EntityBehavior
{
    public override void OnConfigure() =>
        Messages.Subscribe(AnimationEntityEvents.ClipEvent, payload =>
        {
            Scene? scene = Scene;
            if (scene == null)
            {
                return;
            }

            EntityHandle top = Entity;
            for (EntityHandle e = scene.GetParent(Entity); e.IsAssigned && scene.IsValid(e);
                e = scene.GetParent(e))
            {
                top = e;
            }

            if (top != Entity)
            {
                Send(top, "clip", payload);
            }
        });
}
