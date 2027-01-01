// Something the lightning breath can destroy. A stone shatters; a thing that burns catches fire, falls over and leaves a charred stump; claws and tail fell it without fire.
// Put it on any object with a collider; tick "burns" for trees.
using System.Collections;
using UnityEngine;
using Kind = DragonSounds.Kind;

public class DragonTarget : MonoBehaviour
{
    public bool burns;
    public bool Struck { get; private set; }
    public const int Solid = ~(1 << 1 | 1 << 2); // what stops the comet and the dragon: everything except rubble (layer 1) and the dragon itself (layer 2)

    public void Hit(Vector3 at, Vector3 dir, bool fire = true) // fire: false for claws and tail
    {
        if (Struck) return;
        Struck = true; Physics.IgnoreLayerCollision(1, 2, true); StartCoroutine(!burns ? Shatter(at, dir) : fire ? Burn(dir) : Fall(dir));
    }

    IEnumerator Shatter(Vector3 at, Vector3 dir)
    {
        Vector3 size = transform.lossyScale; int nx = Cut(size.x), ny = Mathf.Min(Cut(size.y), 12), nz = Cut(size.z); var cell = new Vector3(1f / nx, 1f / ny, 1f / nz); var look = GetComponent<MeshRenderer>();
        var bits = new Transform[nx * ny * nz]; var full = new Vector3[bits.Length]; int n = 0;
        for (int x = 0; x < nx; x++) for (int y = 0; y < ny; y++) for (int z = 0; z < nz; z++)
        {
            GameObject g = GameObject.CreatePrimitive(PrimitiveType.Cube); g.layer = 1; g.GetComponent<MeshRenderer>().sharedMaterial = look.sharedMaterial;
            g.transform.SetPositionAndRotation(transform.TransformPoint(new Vector3((x + .5f) * cell.x - .5f, (y + .5f) * cell.y - .5f, (z + .5f) * cell.z - .5f)), transform.rotation * Quaternion.Euler(Random.insideUnitSphere * 9));
            full[n] = Vector3.Scale(Vector3.Scale(size, cell), new Vector3(Random.Range(.6f, .98f), Random.Range(.6f, .98f), Random.Range(.6f, .98f))); g.transform.localScale = full[n]; bits[n++] = g.transform;
            var body = g.AddComponent<Rigidbody>(); float near = 1 / (1 + .25f * (g.transform.position - at).sqrMagnitude); // the pieces near the hit fly, the rest comes down
            body.linearVelocity = (dir * 9 + Random.insideUnitSphere * 7 + Vector3.up * 4) * (.12f + near); body.angularVelocity = Random.insideUnitSphere * 7;
        }
        look.enabled = false; GetComponent<Collider>().enabled = false; DragonSounds.Play(gameObject, Kind.Stone, 1);
        ParticleSystem dust = Puffs("Dust", new Color(.50f, .47f, .43f, .5f), new Color(.45f, .43f, .40f, 0), 1.4f, 2.6f, 1.6f, 3.2f, .5f, size); dust.Emit(45);
        yield return new WaitForSeconds(5);
        for (float t = 0; t < 1; t += Time.deltaTime) { for (int i = 0; i < n; i++) bits[i].localScale = full[i] * (1 - t); yield return null; }
        for (int i = 0; i < n; i++) Destroy(bits[i].gameObject);
        Destroy(gameObject);
    }
    static int Cut(float length) { return Mathf.Clamp(Mathf.RoundToInt(length / 1.05f), 1, 12); }

    IEnumerator Burn(Vector3 dir)
    {
        Material[] mats = GetComponent<MeshRenderer>().materials; var fresh = System.Array.ConvertAll(mats, m => m.color); float tall = GetComponent<MeshFilter>().sharedMesh.bounds.size.y; var box = new Vector3(tall * .30f, tall * .85f, tall * .30f);
        ParticleSystem fire = Puffs("Fire", new Color(1, .74f, .22f, .9f), new Color(.85f, .09f, .01f, 0), .35f, .85f, .35f, .95f, 4.2f, box), smoke = Puffs("Smoke", new Color(.10f, .09f, .09f, .35f), new Color(.16f, .15f, .15f, 0), 2f, 3.6f, 1.6f, 3.4f, 2.6f, box), embers = Puffs("Embers", new Color(1, .75f, .25f, 1), new Color(1, .25f, .02f, 0), .8f, 1.9f, .08f, .18f, 4.2f, box);
        var skin = fire.shape; skin.shapeType = ParticleSystemShapeType.Mesh; skin.meshShapeType = ParticleSystemMeshShapeType.Triangle; skin.mesh = GetComponent<MeshFilter>().sharedMesh; skin.scale = Vector3.one; // flames lick over the branches, tall and narrow
        var fm = fire.main; fm.maxParticles = 900; fm.startSize3D = true; fm.startSizeX = new ParticleSystem.MinMaxCurve(.45f, 1.0f); fm.startSizeY = new ParticleSystem.MinMaxCurve(1.1f, 2.5f); fm.startSizeZ = 1;
        foreach (ParticleSystem p in new[] { smoke, embers }) p.transform.localPosition = Vector3.up * tall * .5f;
        AudioSource roar = DragonSounds.Play(gameObject, Kind.Fire, 0, true); bool down = false;
        var lamp = new GameObject("Fire light").AddComponent<Light>(); lamp.transform.SetParent(transform, false); lamp.transform.localPosition = Vector3.up * tall * .45f; lamp.type = LightType.Point; lamp.range = 20; lamp.color = new Color(1, .5f, .16f);
        dir.y = 0; Vector3 axis = Vector3.Cross(Vector3.up, dir.normalized); Quaternion stand = transform.rotation; Vector3 whole = transform.localScale; bool broken = false; const float Snap = 2.4f, Down = 3.7f, Out = 7.5f, End = 9f;
        for (float t = 0; t < End; t += Time.deltaTime)
        {
            float grow = Mathf.Clamp01(t / 1.2f) * Mathf.Clamp01((End - .8f - t) / 1.6f); Rate(fire, 520 * grow); Rate(smoke, 16 * grow); Rate(embers, 32 * grow); roar.volume = .9f * grow; lamp.intensity = 30 * grow * (.75f + .5f * Mathf.PerlinNoise(t * 9, 3));
            for (int i = 0; i < mats.Length; i++) mats[i].color = Color.Lerp(fresh[i], new Color(.035f, .030f, .028f), Mathf.Clamp01((t - .4f) / 3.4f));
            if (t > Snap && !broken) // the trunk breaks: a stump stays behind
            {
                broken = true; GetComponent<Collider>().enabled = false; DragonSounds.Play(gameObject, Kind.Crack, .9f); Stump(new Material(mats[0]) { color = new Color(.05f, .04f, .035f) });
            }
            float fall = Mathf.Clamp01((t - Snap) / (Down - Snap)); if (fall >= 1 && !down) { down = true; DragonSounds.Play(gameObject, Kind.Thud, 1); } transform.rotation = Quaternion.AngleAxis(84 * fall * fall, axis) * stand;
            transform.localScale = whole * (1 - .97f * Mathf.Clamp01((t - Out) / (End - Out))); yield return null;
        }
        foreach (Material m in mats) Destroy(m);
        Destroy(gameObject);
    }

    // felled without fire: it cracks at once, needles fly, the green tree lies there for a moment
    IEnumerator Fall(Vector3 dir)
    {
        float tall = GetComponent<MeshFilter>().sharedMesh.bounds.size.y; GetComponent<Collider>().enabled = false; DragonSounds.Play(gameObject, Kind.Crack, .9f); Stump(GetComponent<MeshRenderer>().sharedMaterials[0]);
        ParticleSystem bits = Puffs("Needles", new Color(.20f, .36f, .18f, .9f), new Color(.16f, .28f, .14f, 0), .8f, 1.8f, .10f, .28f, 1.2f, new Vector3(tall * .35f, tall * .8f, tall * .35f)), dust = Puffs("Dust", new Color(.42f, .36f, .28f, .45f), new Color(.40f, .36f, .30f, 0), .8f, 1.6f, .8f, 1.6f, .6f, new Vector3(1.2f, .8f, 1.2f)); bits.transform.localPosition = Vector3.up * tall * .5f; bits.Emit(140); dust.Emit(18);
        dir.y = 0; Vector3 axis = Vector3.Cross(Vector3.up, dir.normalized); Quaternion stand = transform.rotation; Vector3 whole = transform.localScale; bool down = false;
        for (float t = 0; t < 5; t += Time.deltaTime)
        {
            float fall = Mathf.Clamp01(t / 1.15f), spring = down ? 3 * Mathf.Exp(-(t - 1.15f) * 6) * Mathf.Abs(Mathf.Sin((t - 1.15f) * 12)) : 0; transform.rotation = Quaternion.AngleAxis(84 * fall * fall - spring, axis) * stand;
            if (fall >= 1 && !down) { down = true; bits.Emit(120); DragonSounds.Play(gameObject, Kind.Thud, 1); }
            transform.localScale = whole * (1 - .97f * Mathf.Clamp01((t - 4) / 1)); yield return null;
        }
        Destroy(gameObject);
    }
    void Stump(Material m)
    {
        GameObject g = GameObject.CreatePrimitive(PrimitiveType.Cylinder); Destroy(g.GetComponent<Collider>()); g.name = "Stump"; g.transform.SetParent(transform.parent); g.transform.position = transform.position + Vector3.up * .3f; g.transform.localScale = new Vector3(.62f, .32f, .62f) * transform.localScale.x; g.GetComponent<MeshRenderer>().sharedMaterial = m;
    }

    static void Rate(ParticleSystem p, float perSecond) { var e = p.emission; e.rateOverTime = perSecond; }
    static Material soft;
    // soft round puffs that rise and change colour
    ParticleSystem Puffs(string name, Color young, Color old, float lifeA, float lifeB, float sizeA, float sizeB, float rise, Vector3 box)
    {
        if (soft == null) { soft = new Material(Resources.Load<Shader>("PearlDragon_Energy")); soft.SetFloat("_Particles", 1); }
        var g = new GameObject(name); g.transform.SetParent(transform, false); if (!burns) g.transform.localScale = Vector3.one; var p = g.AddComponent<ParticleSystem>();
        var main = p.main; main.simulationSpace = ParticleSystemSimulationSpace.World; main.scalingMode = ParticleSystemScalingMode.Shape; main.startLifetime = new ParticleSystem.MinMaxCurve(lifeA, lifeB); main.startSize = new ParticleSystem.MinMaxCurve(sizeA, sizeB); main.startSpeed = .3f; main.startRotation = 0; main.maxParticles = 600;
        var shape = p.shape; shape.shapeType = ParticleSystemShapeType.Box; shape.scale = burns ? box : Vector3.one; var e = p.emission; e.rateOverTime = 0;
        var v = p.velocityOverLifetime; v.enabled = true; v.space = ParticleSystemSimulationSpace.World; v.x = new ParticleSystem.MinMaxCurve(-.5f, .5f); v.y = new ParticleSystem.MinMaxCurve(rise * .5f, rise); v.z = new ParticleSystem.MinMaxCurve(-.5f, .5f);
        var c = p.colorOverLifetime; c.enabled = true; var grad = new Gradient(); grad.SetKeys(new[] { new GradientColorKey(young, 0), new GradientColorKey(Color.Lerp(young, old, .45f), .45f), new GradientColorKey(old, 1) }, new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(young.a, .12f), new GradientAlphaKey(young.a * .6f, .6f), new GradientAlphaKey(0, 1) }); c.color = grad;
        var s = p.sizeOverLifetime; s.enabled = true; s.size = new ParticleSystem.MinMaxCurve(1, name == "Fire" || name == "Embers" ? AnimationCurve.Linear(0, 1, 1, .25f) : AnimationCurve.Linear(0, .5f, 1, 1));
        var r = g.GetComponent<ParticleSystemRenderer>(); r.sharedMaterial = soft; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; if (name == "Smoke") r.sortingOrder = -1; return p;
    }
}
