// Sounds made from numbers, so there are no files to buy or download: stone breaking, fire, wood breaking, a tree landing, a wing beat.
using UnityEngine;

public static class DragonSounds
{
    public enum Kind { Stone, Fire, Crack, Thud, Wing }
    static readonly AudioClip[] made = new AudioClip[5];

    public static AudioClip Get(Kind k) { if (made[(int)k] == null) made[(int)k] = Make(k); return made[(int)k]; }

    // a sound that comes from an object and can be heard across the field
    public static AudioSource Play(GameObject on, Kind k, float volume, bool loop = false)
    {
        var s = on.AddComponent<AudioSource>(); s.clip = Get(k); s.volume = volume; s.loop = loop; s.spatialBlend = .8f; s.minDistance = 14; s.maxDistance = 250; s.dopplerLevel = 0; s.pitch = Random.Range(.92f, 1.08f); s.Play(); return s;
    }

    const int Rate = 32000;
    static System.Random r; static float[] d;
    static float Noise() { return (float)r.NextDouble() * 2 - 1; }
    static float Pick(float a, float b) { return a + (b - a) * (float)r.NextDouble(); }
    // one knock: a short ringing tone with some grit
    static void Knock(float at, float hz, float ring, float loud, float grit)
    {
        int from = (int)(at * Rate), n = Mathf.Min((int)(ring * 6 * Rate), d.Length - from); float low = 0;
        for (int i = 0; i < n; i++) { float t = i / (float)Rate; low += (Noise() - low) * .45f; d[from + i] += loud * Mathf.Exp(-t / ring) * Mathf.Clamp01(i / 12f) * (Mathf.Sin(6.283f * hz * t) * (1 - grit) + low * 1.6f * grit); }
    }
    // noise through a low and a high filter, shaped by a swell
    static void Rush(float at, float length, float low, float high, float loud, float peak, float fall)
    {
        int from = (int)(at * Rate), n = Mathf.Min((int)(length * Rate), d.Length - from); float a = 0, b = 0, c = 0, ka = 1 - Mathf.Exp(-6.283f * high / Rate), kc = 1 - Mathf.Exp(-6.283f * low / Rate);
        for (int i = 0; i < n; i++) { float u = i / (float)n; a += (Noise() - a) * ka; b += (a - b) * ka; c += (b - c) * kc; d[from + i] += (b - c) * loud * (u < peak ? Mathf.SmoothStep(0, 1, u / peak) : Mathf.Pow(1 - (u - peak) / (1 - peak), fall)); }
    }

    static AudioClip Make(Kind k)
    {
        r = new System.Random(20 + (int)k); d = new float[(int)(Rate * (k == Kind.Stone ? 2.8f : k == Kind.Fire ? 5f : k == Kind.Crack ? .9f : k == Kind.Thud ? 1.3f : .55f))]; int n = d.Length;
        switch (k)
        {
            case Kind.Stone: // one heavy break, then the pieces come down
                Rush(0, 1.8f, 90, 2400, 3.4f, .01f, 2.2f); Knock(0, 46, .16f, 1.6f, .1f); Knock(.01f, 140, .05f, 1, .6f);
                for (int i = 0; i < 90; i++) { float t = Mathf.Min(2.5f, .04f - Mathf.Log(1 - .98f * (float)r.NextDouble()) * .62f); Knock(t, Pick(170, 1100), Pick(.006f, .028f), Pick(.35f, 1.3f) * Mathf.Exp(-t * .35f), Pick(.35f, .8f)); }
                for (int i = 0; i < 9; i++) Knock(Pick(.45f, 1.3f), Pick(55, 100), .06f, Pick(.4f, .8f), .3f);
                break;
            case Kind.Fire: // a low roar with crackling twigs; the end runs into the beginning
                Rush(0, 5, 90, 700, 1.5f, .0001f, 0); float sway = 0; for (int i = 0; i < n; i++) { if (i % 2400 == 0) sway = Pick(.6f, 1); d[i] *= sway = Mathf.Lerp(sway, .8f, .0002f); }
                for (int i = 0; i < 130; i++) { float loud = Pick(.1f, 1); Knock(Pick(0, 4.9f), Pick(900, 3600), Pick(.0015f, .006f), loud * loud * 1.3f, .6f); }
                int join = Rate / 2; var f = new float[n - join]; for (int i = 0; i < f.Length; i++) { float u = Mathf.Clamp01(i / (float)join); f[i] = d[i] * Mathf.Sqrt(u) + (i < join ? d[f.Length + i] * Mathf.Sqrt(1 - u) : 0); } d = f; n = f.Length;
                break;
            case Kind.Crack: // wood splits
                for (int i = 0; i < 16; i++) { float t = i == 0 ? 0 : Pick(.02f, .6f); Knock(t, Pick(350, 1500), Pick(.004f, .016f), i == 0 ? 1.4f : Pick(.3f, .9f) * (1 - t), .5f); }
                Knock(0, 120, .05f, 1, .3f); Rush(0, .8f, 500, 3500, .8f, .05f, 2);
                break;
            case Kind.Thud: // the trunk lands, the branches rustle
                Knock(0, 52, .13f, 1.6f, .15f); Knock(.07f, 75, .07f, .6f, .3f); Rush(0, 1.2f, 1200, 5000, 1.4f, .04f, 2.5f); Rush(0, .5f, 40, 500, 2, .02f, 3);
                break;
            case Kind.Wing: // a big soft push of air
                Rush(0, .55f, 90, 700, 3, .34f, 1.6f); Rush(.05f, .45f, 600, 2600, 1, .40f, 2);
                break;
        }
        float peak = 0; foreach (float v in d) peak = Mathf.Max(peak, Mathf.Abs(v)); for (int i = 0; i < n; i++) d[i] *= .85f / peak;
        AudioClip c = AudioClip.Create("Dragon " + k, n, 1, Rate, false); c.SetData(d, 0); d = null; return c;
    }
}
