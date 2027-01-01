// Light made of soft shapes (lightning, glow, comet). uv.xy = place in the shape, -1 to 1; uv.z = how white the middle is. Works in URP and Built-in.
Shader "PearlDragon/Energy"
{
    Properties { _Particles("Drawn by a particle system", Float) = 0 }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent+50" "IgnoreProjector" = "True" }
        Blend One OneMinusSrcAlpha
        ZWrite Off
        Cull Off
        Pass
        {
            CGPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "UnityCG.cginc"
            struct A { float4 p : POSITION; float3 uv : TEXCOORD0; half4 c : COLOR; };
            struct V { float4 p : SV_POSITION; float3 uv : TEXCOORD0; half4 c : COLOR; };
            float _Particles;
            V Vert(A i) { V o; o.p = UnityObjectToClipPos(i.p); o.uv = _Particles > .5 ? float3(i.uv.xy * 2 - 1, 0) : i.uv; o.c = i.c; return o; }
            half4 Frag(V i) : SV_Target
            {
                half f = saturate(1 - dot(i.uv.xy, i.uv.xy)), glow = f * f * i.c.a;
                half3 c = lerp(i.c.rgb, half3(1, 1, 1), smoothstep(.45, .95, f) * i.uv.z);
                return half4(c * glow * 1.35, glow * .75); // covers a little as well as adding, so violet stays violet against a bright sky
            }
            ENDCG
        }
    }
}
