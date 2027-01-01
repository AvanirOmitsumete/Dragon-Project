// Pearl skin for URP: normal lit surface whose colours shift with the view and flash where a scale catches the sun.
// Film picture: red = how strong, green x 400 = film thickness in nm, blue = light that shines through thin parts.
Shader "PearlDragon/Pearl"
{
    Properties
    {
        [MainTexture] _BaseMap("Colour", 2D) = "white" {}
        [MainColor] _BaseColor("Tint", Color) = (1,1,1,1)
        [Normal] _BumpMap("Normal", 2D) = "bump" {}
        _SurfaceMap("Surface (green rough, blue metal)", 2D) = "white" {}
        _FilmMap("Film", 2D) = "black" {}
        _EmissionMap("Glow", 2D) = "black" {}
        _Rainbow("Rainbow everywhere", Range(0, .5)) = .11
        _Flash("Rainbow in the sun", Range(0, 1)) = .25
        _Cutoff("unused", Float) = .5
    }
    SubShader
    {
        PackageRequirements { "com.unity.render-pipelines.universal" : "14.0" }
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap); TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap); TEXTURE2D(_SurfaceMap); TEXTURE2D(_FilmMap); TEXTURE2D(_EmissionMap);
            CBUFFER_START(UnityPerMaterial)
                float4 _BaseMap_ST; half4 _BaseColor; half _Rainbow, _Flash, _Cutoff;
            CBUFFER_END
            struct A { float4 p : POSITION; float3 n : NORMAL; float4 t : TANGENT; float2 uv : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; float3 w : TEXCOORD1; float3 n : TEXCOORD2; float4 t : TEXCOORD3; half fog : TEXCOORD4; };
            V Vert(A i)
            {
                V o; VertexPositionInputs p = GetVertexPositionInputs(i.p.xyz); VertexNormalInputs n = GetVertexNormalInputs(i.n, i.t);
                o.p = p.positionCS; o.w = p.positionWS; o.n = n.normalWS; o.t = float4(n.tangentWS, i.t.w * GetOddNegativeScale()); o.uv = i.uv; o.fog = ComputeFogFactor(p.positionCS.z); return o;
            }
            half4 Frag(V i) : SV_Target
            {
                half3 nt = UnpackNormal(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv));
                float3 n = normalize(mul(nt, float3x3(i.t.xyz, cross(i.n, i.t.xyz) * i.t.w, i.n))), v = GetWorldSpaceNormalizeViewDir(i.w);
                half3 film = SAMPLE_TEXTURE2D(_FilmMap, sampler_BaseMap, i.uv).rgb; half4 surf = SAMPLE_TEXTURE2D(_SurfaceMap, sampler_BaseMap, i.uv);
                float4 sc = TransformWorldToShadowCoord(i.w); Light sun = GetMainLight(sc);
                // light crosses the film twice: path = 2 n T cos(t); each colour wave adds up or cancels out
                float c = saturate(dot(n, v)), path = 2 * 1.65 * film.g * 400 * sqrt(1 - (1 - c * c) / (1.65 * 1.65));
                float3 wave = cos(6.2832 * path / float3(630, 532, 465)); wave -= dot(wave, 1. / 3);
                half shine = pow(saturate(dot(n, normalize(v + sun.direction))), 9) * sun.shadowAttenuation;
                half3 col = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb * _BaseColor.rgb * (1 + saturate(film.r * 1.5) * (_Rainbow + _Flash * shine) * wave);

                SurfaceData s = (SurfaceData)0; s.albedo = saturate(col); s.metallic = surf.b * .35; s.smoothness = 1 - surf.g; s.occlusion = 1; s.alpha = 1;
                s.emission = SAMPLE_TEXTURE2D(_EmissionMap, sampler_BaseMap, i.uv).rgb + col * sun.color * film.b * (.10 + .5 * saturate(-dot(n, sun.direction))) * sun.shadowAttenuation;
                InputData d = (InputData)0; d.positionWS = i.w; d.normalWS = n; d.viewDirectionWS = v; d.shadowCoord = sc; d.fogCoord = i.fog; d.bakedGI = SampleSH(n); d.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.p); d.shadowMask = 1;
                half4 o = UniversalFragmentPBR(d, s); o.rgb = MixFog(o.rgb, i.fog); return half4(o.rgb, 1);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
        UsePass "Universal Render Pipeline/Lit/DepthNormals"
    }
    FallBack "Standard"
}
