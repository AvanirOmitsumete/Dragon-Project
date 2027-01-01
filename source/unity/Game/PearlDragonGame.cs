// Makes the scene in which you play the dragon, and the Windows game. Menu: Tools > PearlDragon > Make Playable Scene / Build Game.
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class PearlDragonGame
{
    const string Dir = "Assets/PearlDragon/", Game = "Assets/Game/", ScenePath = Game + "DragonPlay.unity";

    public static void Batch() // from the command line: scene and game in one go
    {
        try { MakeScene(); EditorApplication.Exit(BuildGame() ? 0 : 1); }
        catch (System.Exception e) { Debug.LogError("GAME " + e); EditorApplication.Exit(1); }
    }

    public static void Phone() // the same for an Android phone; needs Unity's Android Build Support
    {
        try { MakeScene(); EditorApplication.Exit(BuildPhone() ? 0 : 1); }
        catch (System.Exception e) { Debug.LogError("GAME " + e); EditorApplication.Exit(1); }
    }

    [MenuItem("Tools/PearlDragon/Make Playable Scene")]
    public static void MakeScene()
    {
        if (!AssetDatabase.IsValidFolder("Assets/Game")) AssetDatabase.CreateFolder("Assets", "Game");
        PlayerSettings.colorSpace = ColorSpace.Linear;
        var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Game + "GameURP.asset");
        if (rp == null)
        {
            var data = ScriptableObject.CreateInstance<UniversalRendererData>(); AssetDatabase.CreateAsset(data, Game + "GameURP_Renderer.asset");
            rp = UniversalRenderPipelineAsset.Create(data); AssetDatabase.CreateAsset(rp, Game + "GameURP.asset");
        }
        rp.msaaSampleCount = 4; rp.shadowDistance = 70; rp.mainLightShadowmapResolution = 4096; rp.shadowCascadeCount = 3; EditorUtility.SetDirty(rp);
        GraphicsSettings.defaultRenderPipeline = rp; QualitySettings.renderPipeline = rp;
        EditorApplication.ExecuteMenuItem("Tools/PearlDragon/Set Up");

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.05f; sun.color = new Color(1, .96f, .88f); sun.shadows = LightShadows.Soft; sun.transform.rotation = Quaternion.Euler(42, 145, 0);
        Material sky = Save(new Material(Shader.Find("Skybox/Procedural")), "Sky"); sky.SetFloat("_AtmosphereThickness", .8f); sky.SetFloat("_Exposure", 1.15f); sky.SetColor("_GroundColor", new Color(.55f, .58f, .6f));
        RenderSettings.skybox = sky; RenderSettings.sun = sun; RenderSettings.ambientMode = AmbientMode.Trilight; RenderSettings.ambientSkyColor = new Color(.48f, .52f, .60f); RenderSettings.ambientEquatorColor = new Color(.42f, .43f, .46f); RenderSettings.ambientGroundColor = new Color(.30f, .30f, .28f);
        RenderSettings.fog = true; RenderSettings.fogMode = FogMode.Linear; RenderSettings.fogStartDistance = 90; RenderSettings.fogEndDistance = 420; RenderSettings.fogColor = new Color(.72f, .79f, .86f);
        var probe = new GameObject("Sky reflection").AddComponent<ReflectionProbe>(); probe.mode = ReflectionProbeMode.Realtime; probe.refreshMode = ReflectionProbeRefreshMode.OnAwake; probe.size = Vector3.one * 2000; probe.resolution = 128; probe.cullingMask = 0;

        Shader lit = Shader.Find("Universal Render Pipeline/Lit");
        Material grass = Save(new Material(lit), "Ground"); grass.SetTexture("_BaseMap", Patches()); grass.SetTextureScale("_BaseMap", Vector2.one * 22); grass.SetFloat("_Smoothness", .05f);
        var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.name = "Ground"; ground.transform.localScale = Vector3.one * 120; ground.GetComponent<MeshRenderer>().sharedMaterial = grass; Object.DestroyImmediate(ground.GetComponent<Collider>()); var floor = ground.AddComponent<BoxCollider>(); floor.center = Vector3.down * .05f; floor.size = new Vector3(10, .1f, 10); // for the rubble; the dragon keeps its own height
        Material stone = Save(new Material(lit), "Stone"); stone.SetColor("_BaseColor", new Color(.56f, .55f, .53f)); stone.SetFloat("_Smoothness", .15f);
        var rnd = new System.Random(4); var stones = new GameObject("Stones").transform; // landmarks, so you can see how fast you go
        for (int i = 0; i < 70; i++)
        {
            float a = i * 2.4f, r = 16 + 21 * Mathf.Sqrt(i), h = 2 + 11 * (float)rnd.NextDouble();
            var s = GameObject.CreatePrimitive(PrimitiveType.Cube); s.transform.SetParent(stones); s.GetComponent<MeshRenderer>().sharedMaterial = stone;
            s.transform.localScale = new Vector3(1.4f + (float)rnd.NextDouble() * 2, h, 1.2f + (float)rnd.NextDouble() * 2); s.transform.SetPositionAndRotation(new Vector3(Mathf.Cos(a) * r, h * .45f, Mathf.Sin(a) * r), Quaternion.Euler((float)rnd.NextDouble() * 10 - 5, (float)rnd.NextDouble() * 180, (float)rnd.NextDouble() * 10 - 5)); s.AddComponent<DragonTarget>();
        }
        Material bark = Save(new Material(lit), "Bark"), leaf = Save(new Material(lit), "Needles"); bark.SetColor("_BaseColor", new Color(.34f, .25f, .18f)); bark.SetFloat("_Smoothness", .05f); leaf.SetColor("_BaseColor", new Color(.17f, .31f, .17f)); leaf.SetFloat("_Smoothness", .08f); leaf.SetFloat("_Cull", 0);
        Mesh pine = Pine(); var trees = new GameObject("Trees").transform;
        for (int i = 0, tries = 0; i < 60 && tries < 2000; tries++)
        {
            float a = (float)rnd.NextDouble() * 6.2832f, r = 15 + 150 * (float)rnd.NextDouble(); var at = new Vector3(Mathf.Cos(a) * r, 0, Mathf.Sin(a) * r);
            if (stones.Cast<Transform>().Concat(trees.Cast<Transform>()).Any(o => new Vector2(o.position.x - at.x, o.position.z - at.z).magnitude < 5)) continue;
            var t = new GameObject("Tree"); t.transform.SetParent(trees); t.transform.SetPositionAndRotation(at, Quaternion.Euler(0, (float)rnd.NextDouble() * 360, 0)); t.transform.localScale = Vector3.one * (.75f + .5f * (float)rnd.NextDouble());
            t.AddComponent<MeshFilter>().sharedMesh = pine; t.AddComponent<MeshRenderer>().sharedMaterials = new[] { bark, leaf }; var trunk = t.AddComponent<CapsuleCollider>(); trunk.radius = .4f; trunk.height = 8; trunk.center = Vector3.up * 4; t.AddComponent<DragonTarget>().burns = true; i++;
        }
        var cam = new GameObject("Camera").AddComponent<Camera>(); cam.tag = "MainCamera"; cam.gameObject.AddComponent<AudioListener>(); cam.fieldOfView = 48; cam.nearClipPlane = .15f; cam.farClipPlane = 900; cam.transform.position = new Vector3(3, 4, -11);
        var dragon = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Dir + "PearlDragon.prefab")); dragon.AddComponent<DragonPlayer>().field = 260;
        EditorSceneManager.SaveScene(scene, ScenePath); EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) }; AssetDatabase.SaveAssets();
        Debug.Log("GAME scene ready: " + ScenePath + ", press Play.");
    }

    static T Save<T>(T o, string name) where T : Object { AssetDatabase.CreateAsset(o, Game + name + (o is Material ? ".mat" : ".asset")); return o; }

    static Mesh Pine() // a trunk and seven ragged skirts of needles, 9 m tall
    {
        var v = new System.Collections.Generic.List<Vector3>(); var bark = new System.Collections.Generic.List<int>(); var leaf = new System.Collections.Generic.List<int>(); var rnd = new System.Random(6);
        System.Action<System.Collections.Generic.List<int>, Vector3, Vector3, Vector3> tri = (l, a, b, c) => { l.Add(v.Count); v.Add(a); l.Add(v.Count); v.Add(b); l.Add(v.Count); v.Add(c); };
        System.Func<float, float, float, Vector3> at = (ang, rad, y) => new Vector3(Mathf.Cos(ang) * rad, y, Mathf.Sin(ang) * rad);
        for (int i = 0; i < 8; i++) { float a = i * .7854f, b = a + .7854f; tri(bark, at(a, .34f, 0), new Vector3(0, 8.4f, 0), at(b, .34f, 0)); }
        for (int k = 0; k < 7; k++)
        {
            float y = 1.9f + k * .98f, r = 2.15f * Mathf.Pow(1 - k / 7.6f, .85f), top = y + 2.1f - k * .09f; const int n = 22; var rim = new Vector3[n];
            for (int i = 0; i < n; i++) rim[i] = at((i + .5f * (k % 2)) * 6.2832f / n, r * (i % 2 == 0 ? 1.05f : .70f) * (.86f + .28f * (float)rnd.NextDouble()), y - (i % 2 == 0 ? .22f : -.12f) + .2f * (float)rnd.NextDouble());
            for (int i = 0; i < n; i++) { tri(leaf, rim[i], new Vector3(0, top, 0), rim[(i + 1) % n]); tri(leaf, rim[(i + 1) % n], new Vector3(0, y + .35f, 0), rim[i]); }
        }
        var m = new Mesh { name = "Pine" }; m.SetVertices(v); m.subMeshCount = 2; m.SetTriangles(bark, 0); m.SetTriangles(leaf, 1); m.RecalculateNormals(); m.RecalculateBounds(); return Save(m, "Pine");
    }

    static Texture2D Patches() // soft green and earth patches that repeat without an edge
    {
        const int n = 512; var t = new Texture2D(n, n, TextureFormat.RGB24, true) { wrapMode = TextureWrapMode.Repeat, anisoLevel = 8 }; var rnd = new System.Random(2); var w = new Vector4[40];
        for (int i = 0; i < w.Length; i++) w[i] = new Vector4(rnd.Next(-9, 10) * (1 + i / 10), rnd.Next(-9, 10) * (1 + i / 10), (float)rnd.NextDouble() * 6.28f, 1f / (1 + i / 10));
        for (int y = 0; y < n; y++) for (int x = 0; x < n; x++)
        {
            float v = 0; foreach (Vector4 k in w) v += k.w * Mathf.Sin(6.2832f * (k.x * x + k.y * y) / n + k.z);
            t.SetPixel(x, y, Color.Lerp(new Color(.33f, .40f, .24f), new Color(.46f, .47f, .33f), .5f + v * .10f) * (.94f + .12f * (float)rnd.NextDouble()));
        }
        t.Apply(); return Save(t, "GroundPicture");
    }

    [MenuItem("Tools/PearlDragon/Build Game")]
    public static bool BuildGame()
    {
        PlayerSettings.productName = "PearlDragon"; PlayerSettings.runInBackground = true; PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow; PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
        BuildReport r = BuildPipeline.BuildPlayer(new[] { ScenePath }, "Build/PearlDragon.exe", BuildTarget.StandaloneWindows64, BuildOptions.None);
        Debug.Log("GAME build " + r.summary.result + ", " + r.summary.totalSize / 1000000 + " MB"); return r.summary.result == BuildResult.Succeeded;
    }

    [MenuItem("Tools/PearlDragon/Build Android App")]
    public static bool BuildPhone() // lighter shadows, edges and pictures than on a PC; a PC build needs Make Playable Scene again
    {
        var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Game + "GameURP.asset"); rp.msaaSampleCount = 2; rp.shadowDistance = 40; rp.mainLightShadowmapResolution = 2048; rp.shadowCascadeCount = 2; rp.renderScale = .85f; EditorUtility.SetDirty(rp); AssetDatabase.SaveAssets();
        foreach (string id in AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/PearlDragon" }))
        {
            var t = AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(id)) as TextureImporter; if (t == null) continue;
            t.SetPlatformTextureSettings(new TextureImporterPlatformSettings { name = "Android", overridden = true, maxTextureSize = 2048, format = TextureImporterFormat.ASTC_5x5 }); t.SaveAndReimport();
        }
        var phone = UnityEditor.Build.NamedBuildTarget.Android; PlayerSettings.productName = "Pearl Dragon"; PlayerSettings.SetApplicationIdentifier(phone, "com.battlemonsters." + "PearlDragon".ToLowerInvariant()); PlayerSettings.bundleVersion = "31"; PlayerSettings.Android.bundleVersionCode = 31;
        PlayerSettings.SetScriptingBackend(phone, ScriptingImplementation.IL2CPP); PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64; PlayerSettings.gpuSkinning = true; PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
        PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false; PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true; EditorUserBuildSettings.buildAppBundle = false; PlayerSettings.Android.useCustomKeystore = false; // signed for testing; a shop needs your own key
        System.IO.Directory.CreateDirectory("Phone"); BuildReport r = BuildPipeline.BuildPlayer(new[] { ScenePath }, "Phone/PearlDragon.apk", BuildTarget.Android, BuildOptions.None);
        Debug.Log("GAME phone build " + r.summary.result + ", " + r.summary.totalSize / 1000000 + " MB"); return r.summary.result == BuildResult.Succeeded;
    }
}
