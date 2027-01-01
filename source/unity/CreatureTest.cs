// Checks the pearl dragon in this test project, in Built-in and URP. Menu: Tools > PearlDragon > Test. Results go to TestResults.
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class CreatureTest
{
    const string Dir = "Assets/PearlDragon/";
    static StringBuilder log; static bool ok;
    static void Check(bool good, string text) { ok &= good; log.AppendLine((good ? "PASS " : "FAIL ") + text); }

    [MenuItem("Tools/PearlDragon/Test")]
    public static void Run()
    {
        log = new StringBuilder(); ok = true;
        try
        {
            PlayerSettings.colorSpace = ColorSpace.Linear; // new Unity projects use Linear; Gamma looks washed out
            ShaderUtil.allowAsyncCompilation = false;
            GraphicsSettings.defaultRenderPipeline = null; QualitySettings.renderPipeline = null;
            Test("Builtin", "Standard");
            const string rp = "Assets/TestURP.asset", rd = "Assets/TestURP_Renderer.asset";
            var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(rp);
            if (asset == null)
            {
                var data = ScriptableObject.CreateInstance<UniversalRendererData>(); AssetDatabase.CreateAsset(data, rd);
                asset = UniversalRenderPipelineAsset.Create(data); AssetDatabase.CreateAsset(asset, rp);
            }
            GraphicsSettings.defaultRenderPipeline = asset;
            Test("URP", "PearlDragon/Pearl");
        }
        catch (System.Exception e) { Check(false, e.ToString()); }
        log.AppendLine(ok ? "RESULT PASS" : "RESULT FAIL");
        Directory.CreateDirectory("TestResults"); File.WriteAllText("TestResults/result.txt", log.ToString());
        if (Application.isBatchMode) EditorApplication.Exit(ok ? 0 : 1);
    }

    static void Test(string label, string shader)
    {
        string outDir = "TestResults/" + label + "/"; Directory.CreateDirectory(outDir); log.AppendLine("== " + label + " colour space " + PlayerSettings.colorSpace);
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        foreach (string f in new[] { "PearlDragon.prefab", "PearlDragon.controller", "PearlDragon.mat", "PearlHair.mat" }) AssetDatabase.DeleteAsset(Dir + f); // like a first install
        EditorApplication.ExecuteMenuItem("Tools/PearlDragon/Set Up");
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Dir + "PearlDragon.prefab");
        Check(prefab != null, "prefab made"); if (prefab == null) return;
        var clips = AssetDatabase.LoadAllAssetsAtPath(Dir + "PearlDragon.fbx").OfType<AnimationClip>().Where(c => !c.name.StartsWith("__")).ToArray();
        Check(clips.Length == 18, "18 moves: " + string.Join(", ", clips.Select(c => c.name + " loop=" + c.isLooping)));
        var go = Object.Instantiate(prefab);
        var anim = go.GetComponentInChildren<Animator>(); var skin = go.GetComponentInChildren<SkinnedMeshRenderer>();
        Check(skin.sharedMaterial != null && skin.sharedMaterial.shader.name == shader && skin.sharedMaterial.shader.isSupported, "material shader " + skin.sharedMaterial.shader.name);
        AssetDatabase.SaveAssets(); Check(skin.sharedMaterial.GetTexture("_EmissionMap") != null && skin.sharedMaterial.GetTexture("_BumpMap") != null, "eye glow and surface detail are on"); Check(skin.sharedMaterials.Length == 2 && skin.sharedMaterials[1].name == "PearlHair" && skin.sharedMaterials[1].IsKeywordEnabled("_ALPHATEST_ON"), "hair has its own cut-out material");
        int[] want = File.ReadAllText("expected.txt").Split(' ').Select(int.Parse).ToArray(); // written by fbx.py: triangles, bones
        Check(skin.bones.Length == want[1] && skin.bones.All(b => b != null), skin.bones.Length + " bones"); Check(skin.sharedMesh.triangles.Length / 3 == want[0], skin.sharedMesh.triangles.Length / 3 + " triangles");
        States(anim);

        var light = new GameObject("light").AddComponent<Light>(); light.type = LightType.Directional; light.intensity = 1f; light.transform.rotation = Quaternion.Euler(45, 150, 0);
        RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = new Color(.4f, .41f, .45f);
        var cam = new GameObject("cam").AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.3f, .32f, .36f); cam.fieldOfView = 35;
        var statue = new GameObject("statue"); statue.AddComponent<MeshRenderer>().sharedMaterials = skin.sharedMaterials; var mf = statue.AddComponent<MeshFilter>();
        skin.enabled = false; // the pictures use a frozen copy, because a skinned mesh only updates once per frame
        var hair = new HashSet<int>(skin.sharedMesh.GetTriangles(1)); // hair, and what hangs on the plume and whisker bones
        var bw = skin.sharedMesh.boneWeights; for (int k = 0; k < bw.Length; k++) { string n = skin.bones[bw[k].boneIndex0].name; if (n.StartsWith("tuft") || n.StartsWith("whisker") || n == "tail6") hair.Add(k); } bool warm = false;
        foreach (AnimationClip c in clips)
        {
            float worst = 0, rest = 0, dip = 0;
            for (int i = 0; i <= 20; i++)
            {
                c.SampleAnimation(anim.gameObject, c.length * i / 20f);
                var baked = new Mesh(); skin.BakeMesh(baked, true); mf.sharedMesh = baked;
                statue.transform.SetPositionAndRotation(skin.transform.position, skin.transform.rotation); statue.transform.localScale = skin.transform.lossyScale;
                float[] y = baked.vertices.Select(p => skin.transform.TransformPoint(p).y).ToArray(); float low = y.Where((_, k) => !hair.Contains(k)).Min(); dip = Mathf.Min(dip, y.Where((_, k) => hair.Contains(k)).Min()); worst = Mathf.Min(worst, low); rest = Mathf.Max(rest, low);
                Bounds b = statue.GetComponent<MeshRenderer>().bounds;
                if (!warm) { warm = true; Shot(cam, b, new Vector3(-.75f, .3f, 1f), outDir + "0warmup"); } // the first picture after a material is made can come out black
                if (i == (c.name == "Faint" ? 20 : c.name == "Fly" ? 0 : 10)) Shot(cam, b, new Vector3(-.75f, .3f, 1f), outDir + c.name);
                if (c.name == "Idle" && i == 0) { Shot(cam, b, Vector3.forward, outDir + "1front"); Shot(cam, b, Vector3.left, outDir + "2side"); Shot(cam, b, Vector3.back, outDir + "3back"); Transform h = skin.bones.First(x => x.name == "head"); Shot(cam, new Bounds(h.position + Vector3.forward * .35f, Vector3.one), new Vector3(-.75f, .15f, 1f), outDir + "4face"); }
                Object.DestroyImmediate(baked);
            }
            Check(worst > -.02f && (new[] { "Fly", "TakeOff", "Land", "Climb", "Dive", "Bank", "Dash", "Gallop" }.Contains(c.name) || rest < .02f), c.name + " lowest point over 21 poses: " + worst.ToString("F3") + " to " + rest.ToString("F3")); Check(dip > -.35f, c.name + " hair at worst " + dip.ToString("F3")); // same limits as meas.py: single strands may dip in
        }
    }

    // Plays the real animator the way the game will.
    static void States(Animator a)
    {
        a.cullingMode = AnimatorCullingMode.AlwaysAnimate; a.Rebind();
        void Wait(float s) { for (float t = 0; t < s; t += 1 / 30f) a.Update(1 / 30f); }
        void Is(string n, string why) { Check(a.GetCurrentAnimatorStateInfo(0).IsName(n) && !a.IsInTransition(0), why); }
        Wait(.2f); Is("Idle", "starts in Idle");
        a.SetBool("Walk", true); Wait(.5f); Is("Walk", "Walk turns on"); a.SetBool("Gallop", true); Wait(.5f); Is("Gallop", "Walk runs into Gallop"); a.SetBool("Gallop", false); Wait(.5f); Is("Walk", "and back"); a.SetBool("Walk", false); Wait(.5f); Is("Idle", "Walk turns off");
        a.SetBool("Fly", true); Wait(.5f); Is("TakeOff", "Fly starts with TakeOff"); Wait(2.2f); Is("Fly", "TakeOff runs into Fly"); foreach (string n in new[] { "Climb", "Dive", "Bank", "Dash" }) { a.SetBool(n, true); Wait(.6f); Is(n, n + " plays"); a.SetBool(n, false); Wait(.6f); Is("Fly", n + " returns to Fly"); }
        a.SetBool("Fly", false); Wait(.5f); Is("Land", "Fly ends with Land"); Wait(2.6f); Is("Idle", "Land runs into Idle");
        foreach (string n in new[] { "Bite", "Breath", "Hit", "Roar", "Flap", "Scratch", "TailWhip" }) { a.SetTrigger(n); Wait(.3f); Is(n, n + " plays"); Wait(3f); Is("Idle", n + " returns to Idle"); }
        a.SetTrigger("Faint"); Wait(.4f); Is("Faint", "Faint plays"); Wait(3f); Is("Faint", "Faint stays down");
        a.Play("Idle"); Wait(.3f); Is("Idle", "stands up again");
    }

    static void Shot(Camera cam, Bounds b, Vector3 from, string name)
    {
        cam.transform.position = b.center + from.normalized * b.extents.magnitude * 2.1f; cam.transform.LookAt(b.center);
        var rt = new RenderTexture(1280, 800, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
        cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
        var tex = new Texture2D(1280, 800, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 1280, 800), 0, 0); tex.Apply();
        File.WriteAllBytes(name + ".png", tex.EncodeToPNG());
        cam.targetTexture = null; RenderTexture.active = null; Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
    }
}
