// BattleSim's toon shading (made for Pip, after Blender's look for it: Pip.blend, Pip2_SkinTex and the flat toon
// materials): two flat tones, lit and shade, cut where the light crosses `Threshold`, written as
// they are (as Blender's emission does) so the look does not move with the light's strength.
// A textured material (UseTexture 1) takes its lit tone from the map and its shade from the map
// times a palette tint that runs from the green skin's (TintLow) to the cream belly's (TintHigh) by
// the map's red; only skin is shaded, so the mouth, blush, brows and nostrils painted on stay flat.
// A flat one (UseTexture 0) is LitColor and ShadeColor. After PaperKid's Toon.hlsl (the engine's
// vertex stage, lights, shadows and deferred targets).

// variants(vertex): SKINNED INSTANCED
// variants(fragment): ALPHA_TEST GBUFFER DITHER
// preserve-interface (the pixel stage keeps VSOutput's fade input when DITHER is off)

#define FORWARD_VS_ENTRY VSMain
#include "forward_vs.hlsli"

#include "lighting.hlsli"
#include "forward_ps.hlsli"

properties
{
    Color   BaseColor   = (1, 1, 1, 1);
    float3  LitColor    = (1, 1, 1);              // a flat material's lit tone (linear)
    float3  ShadeColor  = (0.5, 0.5, 0.5);        // a flat material's shade tone (linear)
    float3  TintLow     = (0.31, 0.59, 0.55);     // the skin's shade over lit, the map's red low
    float3  TintHigh    = (0.89, 0.73, 0.59);     // the belly's, the map's red high
    float   UseTexture  = 0    [0, 1];
    float   Threshold   = 0.22 [0, 1];            // where the light turns to shade
    float   Softness    = 0.01 [0, 0.2];          // 0 cuts hard
    float   AlphaCutoff = 0.5  [0, 1];
    Texture AlbedoMap;
    Sampler MainSampler;
}

// How lit a surface is, 0 or 1 (a narrow ramp between): the most a light reaches it, its shadow a
// hard step of its own.
float ToonLit(float3 worldPos, float3 N, float2 clipXY, float viewDepth) {
    float lit = 0.0;
    LightList lights = LightsAt(clipXY, viewDepth);
    for (uint i = 0; i < lights.count; ++i) {
        GpuLight L = LightAt(lights, i);
        float atten;
        float3 dir = LightDirection(L, worldPos, atten);
        float shadow = smoothstep(0.4, 0.6, ShadowOf(L, worldPos, N, viewDepth));
        float s = max(Softness, 0.0005);
        lit = max(lit, smoothstep(Threshold - s, Threshold + s, saturate(dot(N, dir)) * saturate(atten)) * shadow);
    }
    return lit;
}

#ifdef GBUFFER
GBufferOutput PSMain(VSOutput input) {
#else
float4 PSMain(VSOutput input) : SV_Target0 {
#endif
#ifdef DITHER
    ScreenDoorFade(input.clip.xy, input.fade);
#endif
    float4 tex = AlbedoMap.Sample(MainSampler, input.uv);
    float  alpha = saturate(input.color.a * BaseColor.a * lerp(1.0, tex.a, UseTexture));
#ifdef ALPHA_TEST
    if (alpha < AlphaCutoff) { discard; }
#endif
    float3 N = normalize(input.normalWS);
    float  viewDepth = -mul(float4(input.worldPos, 1.0), View).z;
    float  lit = ToonLit(input.worldPos, N, input.clip.xy, viewDepth);

    float3 litTone = LitColor;
    float3 shadeTone = ShadeColor;
    if (UseTexture > 0.5) {
        float3 c = tex.rgb;
        float  t = saturate((c.r - 0.16) / (1.0 - 0.16));
        litTone = c;
        shadeTone = c * lerp(TintLow, TintHigh, t);
        // Skin only: green that leads its red, not white (Blender's mask, the same thresholds).
        float skin = step(0.3, c.g) * step(0.45, c.g / max(c.r, 0.001)) * step(c.b, 0.9);
        lit = max(lit, 1.0 - skin);
    }
    float3 color = lerp(shadeTone, litTone, lit) * BaseColor.rgb * input.color.rgb;

#ifdef GBUFFER
    GBufferOutput o;
    o.color    = float4(color, alpha);
    o.normal   = OctEncode(normalize(mul(float4(N, 0.0), View).xyz));
    o.velocity = MotionVector(input.curClip, input.prevClip);
    o.material = float2(1.0, 0.0);
    o.albedo   = float4(color, 1.0);
    return o;
#else
    return float4(color, alpha);
#endif
}
