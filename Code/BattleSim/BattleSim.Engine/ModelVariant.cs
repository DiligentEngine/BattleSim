using Diligent.Behavior;
using Diligent.Core;
using Diligent.Engine.Render;
using Diligent.Scenes;

/// ModelVariant: on an animated model's root (the scene adds it to the instance, as it does
/// ClipRelay), sets the model's look for its variant when it starts, in the title as in the
/// battle. The Slime is made with both faces: "Green" is the angry one (its body and tip in green,
/// the Toon material's colours overridden on these meshes alone, its brows and frown shown and its
/// smile hidden); any other variant is the friendly one (the smile, no brows or frown). A part
/// named for a variant (<Model>_V<Variant>_..., the Elemental's crowns, hands and chunks for each
/// element) is shown only in that variant. A model without these parts is left as it is.
public sealed class ModelVariant : EntityBehavior
{
    /// "Green" the angry Slime; else as made.
    [BehaviorProperty]
    private string m_variant = "";

    // The green Slime's body colours (the Toon shader's lit and shade, linear): #9BE07A, #66B04E.
    private static readonly Float4 GreenLit = new Float4(0.328f, 0.745f, 0.195f, 1.0f);
    private static readonly Float4 GreenShade = new Float4(0.133f, 0.434f, 0.076f, 1.0f);

    public override void OnStart()
    {
        Scene? scene = Scene;
        if (scene != null)
        {
            Apply(scene, Entity, m_variant == "Green", m_variant);
        }
    }

    private static void Apply(Scene scene, EntityHandle root, bool angry, string variant)
    {
        MeshComponentManager? meshes = scene.GetSystem<MeshComponentManager>();
        for (EntityHandle child = scene.GetFirstChild(root); child.IsAssigned;
            child = scene.GetNextSibling(child))
        {
            string name = scene.GetEntityName(child);
            int mark = name.IndexOf("_V", System.StringComparison.Ordinal);
            if ((mark > 0) && (name.IndexOf('_', mark + 2) is int end and > 0))
            {
                scene.SetActive(child, string.CompareOrdinal(name, mark + 2, variant, 0, System.Math.Max(end - mark - 2, variant.Length)) == 0);
            }
            if (angry && ((name == "Slime_Body") || (name == "Slime_Tip")) && (meshes != null)
                && meshes.Has(child))
            {
                ref MeshComponent mesh = ref meshes.Edit(child);
                mesh.MaterialOverrides ??= [];
                mesh.SetMaterialProperty(0, "LitColor", GreenLit, 12);
                mesh.SetMaterialProperty(0, "ShadeColor", GreenShade, 12);
            }
            else if ((name == "Slime_Brow.L") || (name == "Slime_Brow.R") || (name == "Slime_Frown"))
            {
                scene.SetActive(child, angry);
            }
            else if (name == "Slime_Mouth")
            {
                scene.SetActive(child, !angry);
            }

            Apply(scene, child, angry, variant);
        }
    }
}
