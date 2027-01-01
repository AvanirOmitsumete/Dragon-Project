// The lightning breath: violet lightning gathers and pulses at the mouth, then a white and violet comet flies straight ahead.
// DragonPlayer adds this by itself. In your own script: add it to the dragon, then animator.SetTrigger("Breath") on the ground or "BreathAir" in flight.
using System.Collections.Generic;
using UnityEngine;

[DefaultExecutionOrder(100)] // after the head has been turned
public class DragonBreath : MonoBehaviour
{
    public float cometSpeed = 45, range = 110;
    [System.NonSerialized] public float aimAngle, aimDown; // degrees left or right, and below, straight ahead
    public float Charge { get; private set; }     // 0 to 1 while the lightning gathers
    public bool Flying { get; private set; }
    public Vector3 Comet { get; private set; }
    public Vector3 Mouth { get; private set; }
    public Collider LastHit { get; private set; }

    const float Long = 15, Release = 25f / 68, Slow = .5f; // the frame of the Breath move where the head is thrown forward; speed of the move while charging
    static readonly Color Violet = new Color(.50f, .13f, 1f), Lilac = new Color(.76f, .50f, 1f);
    struct Spark { public Vector3 p, v; public float age, life, size; }
    readonly List<Spark> sparks = new List<Spark>();
    readonly List<Vector3> verts = new List<Vector3>(), uvs = new List<Vector3>(); readonly List<Color> cols = new List<Color>(); readonly List<int> tris = new List<int>();
    readonly List<Transform> lips = new List<Transform>(); readonly List<Transform> conductors = new List<Transform>();
    Animator anim; Mesh mesh; GameObject holder; Light lamp; AudioSource sound; AudioClip hum, shot; Vector3 dir, from, burst, eye; Transform view; float gone, tail, boom = 9, due; bool fired; System.Random rnd = new System.Random(3);

    void Start()
    {
        anim = GetComponentInChildren<Animator>();
        foreach (Transform t in anim.GetComponentsInChildren<Transform>())
        {
            if (t.name.StartsWith("nose") || t.name.StartsWith("lip")) lips.Add(t);
            if (t.name == "head" || t.name == "neck2" || t.name == "neck3" || t.name.StartsWith("brow")) conductors.Add(t);
        }
        holder = new GameObject("Dragon breath"); mesh = new Mesh(); mesh.MarkDynamic(); holder.AddComponent<MeshFilter>().sharedMesh = mesh;
        var r = holder.AddComponent<MeshRenderer>(); r.sharedMaterial = new Material(Resources.Load<Shader>("PearlDragon_Energy")); r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
        lamp = new GameObject("Breath light").AddComponent<Light>(); lamp.transform.SetParent(holder.transform); lamp.type = LightType.Point; lamp.range = 16; lamp.color = new Color(.62f, .32f, 1f); lamp.enabled = false;
        sound = gameObject.AddComponent<AudioSource>(); sound.spatialBlend = .3f; sound.minDistance = 15; hum = Sound(true); shot = Sound(false);
    }
    void OnDestroy() { if (holder != null) { Destroy(holder.GetComponent<MeshRenderer>().sharedMaterial); Destroy(holder); Destroy(mesh); Destroy(hum); Destroy(shot); } }

    // where the Breath move is, 0 to 1, or below 0 when it does not play
    float Phase()
    {
        for (int layer = 0; layer < anim.layerCount; layer++)
        {
            AnimatorStateInfo s = anim.GetCurrentAnimatorStateInfo(layer); if (anim.IsInTransition(layer)) { AnimatorStateInfo n = anim.GetNextAnimatorStateInfo(layer); if (n.IsName("Breath") || n.IsName("BreathAir")) s = n; }
            if (s.IsName("Breath") || s.IsName("BreathAir")) return s.normalizedTime;
        }
        return -1;
    }

    void LateUpdate()
    {
        float dt = Time.deltaTime, phase = Phase(); Vector3 ahead = Quaternion.AngleAxis(aimAngle, Vector3.up) * Quaternion.AngleAxis(aimDown, transform.right) * transform.forward; Vector3 m = Vector3.zero; foreach (Transform t in lips) m += t.position; Mouth = m / lips.Count + ahead * .42f - Vector3.up * .10f;
        if (phase < 0) { fired = false; if (Charge > 0) { Charge = 0; if (sound.clip == hum) sound.Stop(); } }
        else if (!fired)
        {
            if (Charge == 0) { sound.clip = hum; sound.Play(); }
            Charge = Mathf.Clamp(phase / Release, .001f, 1);
            if (phase >= Release) { fired = true; Charge = 0; Flying = true; dir = ahead; from = Comet = Mouth; gone = tail = 0; LastHit = null; sound.clip = shot; sound.Play(); Spray(Mouth, 26, 7, .5f); Close(); }
        }
        anim.SetFloat("BreathSpeed", phase >= 0 && phase < Release ? Slow : 1);

        if (Flying)
        {
            float step = Mathf.Min(cometSpeed * dt, range - gone); RaycastHit hit;
            float drop = aimDown > 0 ? 0 : Mathf.Clamp(from.y - transform.position.y - 1, 0, 1.2f); // reaches down, or it flies over low stones
            bool struck = Physics.CapsuleCast(Comet, Comet + Vector3.down * drop, .6f, dir, out hit, step, DragonTarget.Solid, QueryTriggerInteraction.Ignore);
            if (struck) { step = hit.distance; LastHit = hit.collider; var target = hit.collider.GetComponentInParent<DragonTarget>(); if (target != null) target.Hit(hit.point, dir); }
            Comet += dir * step; gone += step; tail = Mathf.Min(tail + step, Long);
            for (due += dt * 110; due > 1; due--) Add(Comet - dir * (float)rnd.NextDouble() * 2, dir * cometSpeed * .25f + Any() * 2.2f, .55f, .10f);
            if (struck || gone >= range) { Flying = false; boom = 0; burst = Comet; Spray(burst - dir * .3f, struck ? 70 : 20, 9, .8f); }
        }
        else tail = Mathf.Max(0, tail - cometSpeed * dt);
        boom += dt;
        if (Charge > 0) for (due += dt * (30 + 90 * Charge); due > 1; due--) { Vector3 o = Any() * 1.5f; Add(Mouth + o, -o / .38f, .38f, .07f); }

        float pulse = Charge > 0 ? .5f + .5f * Mathf.Cos(6.283f * 7 * Charge * Charge) : 0; // beats faster and faster
        lamp.enabled = Charge > 0 || Flying || boom < .6f; lamp.transform.position = Flying ? Comet : boom < .6f ? burst - dir * .8f : Mouth + ahead * .3f; lamp.intensity = Flying ? 26 : boom < .6f ? 60 * (1 - boom / .6f) : Charge * (5 + 9 * pulse);
        Draw(pulse, dt, ahead);
    }

    // What already touches the face: a cast that starts inside a thing does not find it, so everything from the chest to 1.5 m before the mouth is looked up here
    void Close()
    {
        Vector3 flat = new Vector3(dir.x, 0, dir.z).normalized; float deep = Vector3.Dot(Mouth - transform.position, flat) + 1.5f, high = Mouth.y + 1 - transform.position.y, best = float.MaxValue;
        foreach (Collider c in Physics.OverlapBox(transform.position + flat * deep / 2 + Vector3.up * high / 2, new Vector3(1.1f, high / 2, deep / 2), Quaternion.LookRotation(flat), DragonTarget.Solid, QueryTriggerInteraction.Ignore))
        {
            var t = c.GetComponentInParent<DragonTarget>(); if (t == null || t.Struck) continue;
            Vector3 p = c.ClosestPoint(Mouth); float far = (p - Mouth).sqrMagnitude; if (far < best) { best = far; burst = p; LastHit = c; }
            t.Hit(p, dir);
        }
        if (best < float.MaxValue) { Flying = false; boom = 0; Spray(burst - dir * .3f, 70, 9, .8f); }
    }

    Vector3 Any() { Vector3 v; do v = new Vector3((float)rnd.NextDouble() * 2 - 1, (float)rnd.NextDouble() * 2 - 1, (float)rnd.NextDouble() * 2 - 1); while (v.sqrMagnitude > 1 || v.sqrMagnitude < .01f); return v.normalized; }
    void Add(Vector3 p, Vector3 v, float life, float size) { sparks.Add(new Spark { p = p, v = v, life = life * (.6f + .6f * (float)rnd.NextDouble()), size = size * (.6f + .8f * (float)rnd.NextDouble()) }); }
    void Spray(Vector3 p, int n, float speed, float life) { for (int i = 0; i < n; i++) Add(p, Any() * speed * (.3f + .7f * (float)rnd.NextDouble()), life, .085f); }

    // ---- drawing: everything is rebuilt each picture from flat shapes that face the camera
    void Draw(float pulse, float dt, Vector3 ahead)
    {
        verts.Clear(); uvs.Clear(); cols.Clear(); tris.Clear();
        if (view == null && Camera.main != null) view = Camera.main.transform;
        if (view == null) return;
        eye = view.position; int flick = (int)(Time.time * 22);
        if (Charge > 0)
        {
            float q = Charge, size = (.16f + .34f * q) * (1 + .30f * pulse);
            Ball(Mouth, size * 3.4f, Fade(Violet, .55f * q + .25f * pulse), 0); Ball(Mouth, size * 1.5f, Fade(Lilac, .95f), .9f); Ball(Mouth, size * .8f, Color.white, 1);
            float ring = Mathf.Repeat(7 * q * q, 1); Ring(Mouth, Mathf.Lerp(1.9f, .2f, ring), .13f, Fade(Violet, ring * 1f * Mathf.Min(1, q * 3)));
            var r = new System.Random(flick);
            for (int i = 0; i < 4 + (int)(7 * q); i++) { var o = new Vector3((float)r.NextDouble() - .5f, (float)r.NextDouble() - .5f, (float)r.NextDouble() - .5f).normalized * (.55f + .95f * q) * (.6f + .6f * (float)r.NextDouble()); Bolt(Mouth + o, Mouth, .020f + .012f * q, .22f, r); }
            for (int i = 0; i < 1 + (int)(3 * q); i++) Bolt(conductors[r.Next(conductors.Count)].position + Vector3.up * .25f, Mouth, .018f, .30f, r); // runs over the neck and face into the mouth
        }
        if (Flying || tail > .1f)
        {
            float live = Flying ? 1 : tail / Long; var r = new System.Random(flick);
            for (int i = 34; i > 0; i--) { float u = i / 34f, k = 1 - u; Ball(Comet - dir * tail * u, 1.5f * Mathf.Sqrt(k) + .15f, Fade(Violet, .42f * k * live), 0); } // the tail: glows that overlap, violet outside, white inside
            for (int i = 44; i > 0; i--) { float u = i / 44f, k = 1 - u; Ball(Comet - dir * tail * .72f * u, .62f * k + .08f, Fade(Lilac, .60f * k * live), .9f * k); }
            if (Flying)
            {
                Vector3 a = Vector3.Cross(dir, Vector3.up).normalized, b = Vector3.Cross(a, dir);
                for (int s = 0; s < 2; s++) { Vector3 last = Comet; for (int i = 1; i <= 9; i++) { float u = i / 9f, w = u * 7 + Time.time * 26 + s * 3.14f; Vector3 p = Comet - dir * tail * .75f * u + (a * Mathf.Cos(w) + b * Mathf.Sin(w)) * (.55f - .25f * u); Bolt(last, p, .026f * (1.2f - u), .14f, r); last = p; } } // two bolts wound round the tail
                float beat = 1 + .12f * Mathf.Sin(Time.time * 55); Ball(Comet, 2.1f * beat, Fade(Violet, .8f), 0); Ball(Comet, 1.05f * beat, Fade(Lilac, 1), .9f); Ball(Comet, .58f, Color.white, 1);
            }
        }
        if (boom < .7f)
        {
            float u = boom / .7f, k = 1 - u; var r = new System.Random(flick + 9); Vector3 c = burst - dir * .25f;
            Ball(c, 1.5f + 3.2f * Mathf.Sqrt(u), Fade(Violet, .9f * k), 0); Ball(c, 1.1f + 1.2f * u, Fade(Lilac, k * k), 1); Ring(c, .5f + 4.2f * Mathf.Sqrt(u), .22f * k + .03f, Fade(Lilac, k));
            for (int i = 0; i < (int)(11 * k); i++) { Vector3 o = new Vector3((float)r.NextDouble() - .5f, (float)r.NextDouble() - .5f, (float)r.NextDouble() - .5f).normalized; if (Vector3.Dot(o, dir) > 0) o = Vector3.Reflect(o, dir); Bolt(c, c + o * (1.3f + 2.2f * u), .035f * k + .01f, .25f, r); }
        }
        for (int i = sparks.Count - 1; i >= 0; i--)
        {
            Spark s = sparks[i]; s.age += dt; if (s.age >= s.life) { sparks.RemoveAt(i); continue; }
            s.p += s.v * dt; s.v *= 1 - Mathf.Min(1, 1.5f * dt); sparks[i] = s; float k = 1 - s.age / s.life; Ball(s.p, s.size * (.4f + .6f * k), Fade(Color.Lerp(Violet, Lilac, k), k), .6f * k);
        }
        mesh.Clear(); if (verts.Count == 0) return;
        mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32; mesh.SetVertices(verts); mesh.SetUVs(0, uvs); mesh.SetColors(cols); mesh.SetTriangles(tris, 0); mesh.RecalculateBounds();
    }
    static Color Fade(Color c, float a) { c.a = Mathf.Clamp01(a); return c; }
    void Point(Vector3 p, float x, float y, float white, Color c) { verts.Add(p); uvs.Add(new Vector3(x, y, white)); cols.Add(c); }
    void Quad() { int n = verts.Count; tris.Add(n - 4); tris.Add(n - 3); tris.Add(n - 2); tris.Add(n - 3); tris.Add(n - 1); tris.Add(n - 2); }
    void Ball(Vector3 p, float r, Color c, float white)
    {
        Vector3 x = view.right * r, y = view.up * r; Point(p - x - y, -1, -1, white, c); Point(p + x - y, 1, -1, white, c); Point(p - x + y, -1, 1, white, c); Point(p + x + y, 1, 1, white, c); Quad();
    }
    void Strip(Vector3 a, Vector3 b, Vector3 sa, Vector3 sb, Color ca, Color cb, float white) { Point(a - sa, -1, 0, white, ca); Point(a + sa, 1, 0, white, ca); Point(b - sb, -1, 0, white, cb); Point(b + sb, 1, 0, white, cb); Quad(); }
    Vector3 Side(Vector3 along, Vector3 at) { return Vector3.Cross(along, eye - at).normalized; }
    void Ring(Vector3 p, float r, float w, Color c) // a violet band that pulls in or bursts out
    {
        for (int i = 0; i < 40; i++) { float a = i * .15708f, b = a + .15708f; Vector3 u = view.right * Mathf.Cos(a) + view.up * Mathf.Sin(a), v = view.right * Mathf.Cos(b) + view.up * Mathf.Sin(b); Strip(p + u * r, p + v * r, u * w, v * w, c, c, .25f); }
    }
    readonly Vector3[] path = new Vector3[10];
    void Bolt(Vector3 a, Vector3 b, float w, float jag, System.Random r)
    {
        int n = path.Length - 1; float len = (b - a).magnitude;
        for (int i = 0; i <= n; i++) { float u = i / (float)n; path[i] = Vector3.Lerp(a, b, u) + new Vector3((float)r.NextDouble() - .5f, (float)r.NextDouble() - .5f, (float)r.NextDouble() - .5f) * (jag * len * Mathf.Sin(u * Mathf.PI)); }
        for (int pass = 0; pass < 2; pass++) // a wide violet glow, then a thin white core
            for (int i = 0; i < n; i++) { Vector3 s0 = Side(path[i + 1] - path[Mathf.Max(0, i - 1)], path[i]), s1 = Side(path[Mathf.Min(n, i + 2)] - path[i], path[i + 1]); float k = pass == 0 ? w * 4.5f : w; Color c = pass == 0 ? Fade(Violet, .6f) : Fade(Lilac, 1); Strip(path[i], path[i + 1], s0 * k, s1 * k, c, c, pass); }
    }

    // ---- sounds made from numbers: a rising, crackling hum, and a shot that whistles away
    static AudioClip Sound(bool charge)
    {
        const int rate = 32000; float length = charge ? 1.75f : 1.3f; int n = (int)(rate * length); var d = new float[n]; var r = new System.Random(charge ? 7 : 8); double ph = 0; float lo = 0, crack = 0, peak = 0;
        for (int i = 0; i < n; i++)
        {
            float u = i / (float)n, t = i / (float)rate, noise = (float)r.NextDouble() * 2 - 1;
            if (charge)
            {
                ph += Mathf.Lerp(65, 330, u * u) / rate; if (r.NextDouble() < (10 + 45 * u) / rate) crack = 1; crack *= .9982f;
                float beat = .6f + .4f * Mathf.Cos(6.283f * 7 * u * u); d[i] = ((float)System.Math.Sin(ph * 6.283) * .5f + ((float)(ph * 2 % 1) - .5f) * .35f) * beat * u + noise * crack * crack * .7f; d[i] *= Mathf.Clamp01((1 - u) * 40);
            }
            else
            {
                ph += Mathf.Lerp(900, 90, Mathf.Sqrt(u)) / rate; lo += (noise - lo) * Mathf.Lerp(.5f, .04f, u); float fade = (1 - u) * (1 - u) * Mathf.Clamp01(u * 200);
                d[i] = ((float)System.Math.Sin(ph * 6.283) * .35f + lo * 1.5f + Mathf.Sin(6.283f * 48 * t) * Mathf.Exp(-t * 7) * 1.4f) * fade;
            }
            peak = Mathf.Max(peak, Mathf.Abs(d[i]));
        }
        for (int i = 0; i < n; i++) d[i] *= .75f / peak;
        AudioClip c = AudioClip.Create(charge ? "charge" : "shot", n, 1, rate, false); c.SetData(d, 0); return c;
    }
}
