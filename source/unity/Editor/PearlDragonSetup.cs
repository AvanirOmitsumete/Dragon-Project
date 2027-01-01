// Sets up the pearl dragon by itself: import settings, material, animator and a ready prefab.
// Runs once after the folder is added. To run it again: Tools > PearlDragon > Set Up.
using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;

public class PearlDragonSetup : AssetPostprocessor
{
    const string ModelFile = "PearlDragon.fbx";
    static readonly string[] Loops = { "Idle", "Walk", "Fly", "Climb", "Dive", "Bank", "Gallop", "Dash" };
    static readonly string[] Pictures = { "Color", "Normal", "Glow", "Film", "Surface", "HairColor", "HairNormal" };

    public override uint GetVersion() { return 2; }

    void OnPreprocessTexture()
    {
        string file = Path.GetFileName(assetPath);
        if (!file.StartsWith("PearlDragon_")) return;
        var t = (TextureImporter)assetImporter;
        t.maxTextureSize = 4096;
        if (file.Contains("Normal")) t.textureType = TextureImporterType.NormalMap;
        if (file.StartsWith("PearlDragon_Film") || file.StartsWith("PearlDragon_Surface")) t.sRGBTexture = false; // numbers, not colours
        if (file.StartsWith("PearlDragon_HairColor")) { t.alphaIsTransparency = true; t.mipMapsPreserveCoverage = true; t.alphaTestReferenceValue = HairCut; } // keeps the hair full from far away
    }

    void OnPreprocessModel()
    {
        if (Path.GetFileName(assetPath) != ModelFile) return;
        var m = (ModelImporter)assetImporter;
        m.animationType = ModelImporterAnimationType.Generic;
        m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
        m.animationCompression = ModelImporterAnimationCompression.Off; // keeps the feet exactly on the ground
        m.importNormals = ModelImporterNormals.Import;                  // keeps the smooth shoulder and hip joins
        m.importTangents = ModelImporterTangents.CalculateMikk;
        m.importCameras = false;
        m.importLights = false;
        m.preserveHierarchy = true;
    }

    void OnPreprocessAnimation()
    {
        if (Path.GetFileName(assetPath) != ModelFile) return;
        var m = (ModelImporter)assetImporter;
        ModelImporterClipAnimation[] clips = m.defaultClipAnimations;
        foreach (ModelImporterClipAnimation c in clips)
        {
            c.name = c.takeName.Substring(c.takeName.LastIndexOf('|') + 1);
            c.loopTime = System.Array.IndexOf(Loops, c.name) >= 0;
        }
        m.clipAnimations = clips;
    }

    [InitializeOnLoadMethod]
    static void AfterLoad()
    {
        EditorApplication.delayCall += delegate
        {
            string dir = FindFolder();
            if (dir != null && AssetDatabase.LoadAssetAtPath<GameObject>(dir + "/PearlDragon.prefab") == null) SetUp();
        };
    }

    static string FindFolder()
    {
        foreach (string id in AssetDatabase.FindAssets("PearlDragon t:Model"))
        {
            string p = AssetDatabase.GUIDToAssetPath(id);
            if (Path.GetFileName(p) == ModelFile) return Path.GetDirectoryName(p).Replace('\\', '/');
        }
        return null;
    }

    [MenuItem("Tools/PearlDragon/Set Up")]
    static void SetUp()
    {
        string dir = FindFolder();
        if (dir == null) { Debug.LogError("PearlDragon: PearlDragon.fbx was not found in this project."); return; }
        foreach (string f in System.Array.ConvertAll(Pictures, p => "PearlDragon_" + p + ".png"))
            AssetDatabase.ImportAsset(dir + "/" + f, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
        AssetDatabase.ImportAsset(dir + "/" + ModelFile, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);

        Material mat = MakeMaterial(dir), hair = MakeHair(dir);
        if (mat == null || hair == null) return;
        string fbx = dir + "/" + ModelFile;
        var importer = (ModelImporter)AssetImporter.GetAtPath(fbx);
        importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "PearlDragon"), mat);
        importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "PearlHair"), hair);
        importer.SaveAndReimport();

        AnimatorController ctl = MakeAnimator(dir, fbx);
        if (ctl == null) return;
        MakePrefab(dir, fbx, ctl);
        AssetDatabase.SaveAssets();
        Debug.Log("PearlDragon is ready: drag " + dir + "/PearlDragon.prefab into your scene.");
    }

    // Picks the shader of the project's render pipeline. Run Set Up again after changing pipeline.
    static Material MakeMaterial(string dir)
    {
        RenderPipelineAsset rp = GraphicsSettings.currentRenderPipeline;
        string kind = rp == null ? "" : rp.GetType().Name;
        bool hd = kind.StartsWith("HD"), urp = kind.StartsWith("Universal");
        if (urp) return MakePearl(dir);
        Shader shader = Shader.Find(hd ? "HDRP/Lit" : urp ? "Universal Render Pipeline/Lit" : "Standard");
        if (shader == null) { Debug.LogError("PearlDragon: no suitable shader found for " + kind + "."); return null; }

        string path = dir + "/PearlDragon.mat";
        Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (mat == null) { mat = new Material(shader); AssetDatabase.CreateAsset(mat, path); }
        mat.shader = shader;
        var color = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/PearlDragon_Color.png");
        var normal = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/PearlDragon_Normal.png");
        var glow = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/PearlDragon_Glow.png");

        mat.SetTexture(hd ? "_BaseColorMap" : urp ? "_BaseMap" : "_MainTex", color);
        mat.SetColor(hd || urp ? "_BaseColor" : "_Color", Color.white);
        mat.SetTexture(hd ? "_NormalMap" : "_BumpMap", normal);
        mat.EnableKeyword("_NORMALMAP");
        mat.SetFloat("_Metallic", 0f);
        mat.SetFloat(hd || urp ? "_Smoothness" : "_Glossiness", 0.45f);
        // URP switches the eye glow off without this
#if UNITY_6000_7_OR_NEWER
        mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeDirectEmission;
#else
        mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
#endif
        if (hd)
        {
            mat.EnableKeyword("_NORMALMAP_TANGENT_SPACE");
            mat.SetTexture("_EmissiveColorMap", glow);
            mat.SetColor("_EmissiveColor", Color.white);
            mat.SetFloat("_EmissiveExposureWeight", 0f);
            mat.EnableKeyword("_EMISSIVE_COLOR_MAP");
        }
        else
        {
            mat.SetTexture("_EmissionMap", glow);
            mat.SetColor("_EmissionColor", Color.white);
            mat.EnableKeyword("_EMISSION");
        }
        EditorUtility.SetDirty(mat);
        return mat;
    }

    static Texture2D Picture(string dir, string name) { return AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/PearlDragon_" + name + ".png"); }

    // URP: the rainbow moves over the scales when the dragon or the camera moves
    static Material MakePearl(string dir)
    {
        string path = dir + "/PearlDragon.mat";
        Shader shader = AssetDatabase.LoadAssetAtPath<Shader>(dir + "/PearlDragon_Pearl.shader");
        Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (mat == null) { mat = new Material(shader); AssetDatabase.CreateAsset(mat, path); }
        mat.shader = shader;
        mat.SetTexture("_BaseMap", Picture(dir, "Color")); mat.SetTexture("_BumpMap", Picture(dir, "Normal")); mat.SetTexture("_EmissionMap", Picture(dir, "Glow"));
        mat.SetTexture("_FilmMap", Picture(dir, "Film")); mat.SetTexture("_SurfaceMap", Picture(dir, "Surface"));
        EditorUtility.SetDirty(mat);
        return mat;
    }

    const float HairCut = .35f;
    // Mane, beard and tail plume: strand pictures on thin sheets, cut out with a hard edge. Built-in shows the sheets from one side only.
    static Material MakeHair(string dir)
    {
        RenderPipelineAsset rp = GraphicsSettings.currentRenderPipeline;
        string kind = rp == null ? "" : rp.GetType().Name;
        bool hd = kind.StartsWith("HD"), urp = kind.StartsWith("Universal");
        Shader shader = Shader.Find(hd ? "HDRP/Lit" : urp ? "Universal Render Pipeline/Lit" : "Standard");
        if (shader == null) return null;
        string path = dir + "/PearlHair.mat";
        Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (mat == null) { mat = new Material(shader); AssetDatabase.CreateAsset(mat, path); }
        mat.shader = shader;
        Texture2D color = Picture(dir, "HairColor");
        mat.SetTexture(hd ? "_BaseColorMap" : urp ? "_BaseMap" : "_MainTex", color);
        mat.SetTexture(hd ? "_NormalMap" : "_BumpMap", Picture(dir, "HairNormal"));
        mat.EnableKeyword("_NORMALMAP"); mat.EnableKeyword("_ALPHATEST_ON"); mat.SetOverrideTag("RenderType", "TransparentCutout");
        mat.SetFloat("_Metallic", 0f); mat.SetFloat(hd || urp ? "_Smoothness" : "_Glossiness", .38f);
        mat.SetFloat(hd ? "_AlphaCutoff" : "_Cutoff", HairCut);
        if (hd) { mat.SetFloat("_AlphaCutoffEnable", 1); mat.SetFloat("_DoubleSidedEnable", 1); mat.SetFloat("_CullMode", 0); mat.EnableKeyword("_NORMALMAP_TANGENT_SPACE"); mat.EnableKeyword("_DOUBLESIDED_ON"); }
        else
        {
            if (urp) { mat.SetFloat("_AlphaClip", 1); mat.SetFloat("_Cull", 0); mat.SetFloat("_AlphaToMask", 1); } else mat.SetFloat("_Mode", 1);
            // light passes through real hair; a faint glow of its own colour keeps the shaded side from going black
            mat.SetTexture("_EmissionMap", color); mat.SetColor("_EmissionColor", Color.white * .2f); mat.EnableKeyword("_EMISSION"); mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeDirectEmission;
        }
        mat.renderQueue = (int)RenderQueue.AlphaTest;
        EditorUtility.SetDirty(mat);
        return mat;
    }

    static AnimationClip Clip(string fbx, string name)
    {
        foreach (Object o in AssetDatabase.LoadAllAssetsAtPath(fbx))
            if (o is AnimationClip && o.name == name) return (AnimationClip)o;
        return null;
    }

    static AnimatorController MakeAnimator(string dir, string fbx)
    {
        string path = dir + "/PearlDragon.controller";
        var old = AssetDatabase.LoadAssetAtPath<AnimatorController>(path);
        if (old != null) return old; // never replaces your own changes
        string[] names = { "Idle", "Walk", "Fly", "Bite", "Breath", "Hit", "Roar", "Flap", "Faint", "TakeOff", "Land", "Climb", "Dive", "Bank", "Gallop", "Dash", "Scratch", "TailWhip" };
        var clips = new AnimationClip[names.Length];
        for (int i = 0; i < names.Length; i++)
        {
            clips[i] = Clip(fbx, names[i]);
            if (clips[i] == null) { Debug.LogError("PearlDragon: the move " + names[i] + " is missing from " + fbx); return null; }
        }

        AnimatorController c = AnimatorController.CreateAnimatorControllerAtPath(path);
        foreach (int i in new[] { 1, 2, 11, 12, 13, 14, 15, 3, 4, 5, 6, 7, 8, 16, 17 }) // TakeOff and Land play by themselves when Fly is switched on and off
            c.AddParameter(names[i], i < 3 || i > 10 && i < 16 ? AnimatorControllerParameterType.Bool : AnimatorControllerParameterType.Trigger);
        AnimatorStateMachine sm = c.layers[0].stateMachine;
        var s = new AnimatorState[names.Length];
        for (int i = 0; i < names.Length; i++) { s[i] = sm.AddState(names[i]); s[i].motion = clips[i]; }
        c.AddParameter(new AnimatorControllerParameter { name = "WalkSpeed", type = AnimatorControllerParameterType.Float, defaultFloat = 1 });
        AnimatorState idle = s[0], walk = s[1], fly = s[2], takeOff = s[9], land = s[10];
        c.AddParameter(new AnimatorControllerParameter { name = "BreathSpeed", type = AnimatorControllerParameterType.Float, defaultFloat = 1 }); s[4].speedParameter = "BreathSpeed"; s[4].speedParameterActive = true; // DragonBreath slows the move while it charges
        walk.speedParameter = "WalkSpeed"; walk.speedParameterActive = true; // 1 = 0.84 m/s, below 0 walks backwards
        sm.defaultState = idle;
        AnimatorState gallop = s[14]; c.AddParameter(new AnimatorControllerParameter { name = "GallopSpeed", type = AnimatorControllerParameterType.Float, defaultFloat = 1 }); gallop.speedParameter = "GallopSpeed"; gallop.speedParameterActive = true; // 1 = 6.05 m/s
        Go(idle.AddTransition(gallop), "Gallop", true, .2f); Go(walk.AddTransition(gallop), "Gallop", true, .2f); Go(gallop.AddTransition(takeOff), "Fly", true, .15f); AnimatorStateTransition slow = gallop.AddTransition(walk); Go(slow, "Gallop", false, .25f); slow.AddCondition(AnimatorConditionMode.If, 0, "Walk"); AnimatorStateTransition halt = gallop.AddTransition(idle); Go(halt, "Gallop", false, .25f); halt.AddCondition(AnimatorConditionMode.IfNot, 0, "Walk");

        Go(idle.AddTransition(walk), "Walk", true, 0.2f);
        Go(walk.AddTransition(idle), "Walk", false, 0.2f);
        Go(idle.AddTransition(takeOff), "Fly", true, 0.15f);
        Go(walk.AddTransition(takeOff), "Fly", true, 0.2f);
        AnimatorStateTransition up = takeOff.AddTransition(fly); // last pose of TakeOff = first pose of Fly
        up.hasExitTime = true; up.exitTime = 1f; up.hasFixedDuration = true; up.duration = 0f;
        Go(fly.AddTransition(land), "Fly", false, 0.15f);
        AnimatorStateTransition down = land.AddTransition(idle); // last pose of Land = first pose of Idle
        down.hasExitTime = true; down.exitTime = 1f; down.hasFixedDuration = true; down.duration = 0.05f;
        foreach (int i in new[] { 11, 12, 13, 15 }) // Climb, Dive, Bank and Dash are ways to fly
        {
            Go(fly.AddTransition(s[i]), names[i], true, 0.35f);
            Go(s[i].AddTransition(fly), names[i], false, 0.35f);
            Go(s[i].AddTransition(fly), "Fly", false, 0.2f);
        }
        foreach (int i in new[] { 3, 4, 5, 6, 7, 16, 17 }) // Bite, Breath, Hit, Roar, Flap, Scratch and TailWhip are ground moves that return to Idle
        {
            Go(idle.AddTransition(s[i]), names[i], true, 0.08f);
            Go(walk.AddTransition(s[i]), names[i], true, 0.08f); Go(gallop.AddTransition(s[i]), names[i], true, 0.12f);
            AnimatorStateTransition back = s[i].AddTransition(idle);
            back.hasExitTime = true; back.exitTime = 0.92f; back.duration = 0.1f;
        }
        Go(s[3].AddTransition(s[5]), "Hit", true, 0.08f);
        Go(s[4].AddTransition(s[5]), "Hit", true, 0.08f);
        AnimatorStateTransition ko = sm.AddAnyStateTransition(s[8]); // Faint holds its last pose
        Go(ko, "Faint", true, 0.15f);
        ko.canTransitionToSelf = false;

        // RoarAir: only the face roars, so the dragon can fly on meanwhile
        c.AddParameter("RoarAir", AnimatorControllerParameterType.Trigger);
        var mask = new AvatarMask { name = "Face" };
        mask.AddTransformPath(AssetDatabase.LoadAssetAtPath<GameObject>(fbx).transform, true);
        for (int i = 0; i < mask.transformCount; i++)
        {
            string bone = mask.GetTransformPath(i); bone = bone.Substring(bone.LastIndexOf('/') + 1).Split('.')[0];
            mask.SetTransformActive(i, System.Array.IndexOf(new[] { "jaw", "lip", "nose", "brow" }, bone) >= 0);
        }
        AssetDatabase.AddObjectToAsset(mask, path);
        var face = new AnimatorStateMachine { name = "Face", hideFlags = HideFlags.HideInHierarchy }; AssetDatabase.AddObjectToAsset(face, path);
        c.AddLayer(new AnimatorControllerLayer { name = "Face", defaultWeight = 1, avatarMask = mask, stateMachine = face });
        AnimatorState quiet = face.AddState("Quiet"), cry = face.AddState("RoarAir"); face.defaultState = quiet; cry.motion = clips[6];
        AnimatorStateTransition open = quiet.AddTransition(cry); Go(open, "RoarAir", true, .15f); open.offset = .2f;
        AnimatorStateTransition shut = cry.AddTransition(quiet); shut.hasExitTime = true; shut.exitTime = .9f; shut.duration = .1f;
        c.AddParameter("BreathAir", AnimatorControllerParameterType.Trigger); AnimatorState spit = face.AddState("BreathAir"); spit.motion = clips[4]; spit.speedParameter = "BreathSpeed"; spit.speedParameterActive = true;
        Go(quiet.AddTransition(spit), "BreathAir", true, .1f); AnimatorStateTransition done = spit.AddTransition(quiet); done.hasExitTime = true; done.exitTime = .9f; done.duration = .1f;
        return c;
    }

    static void Go(AnimatorStateTransition t, string parameter, bool on, float seconds)
    {
        t.hasExitTime = false; t.hasFixedDuration = true; t.duration = seconds;
        t.AddCondition(on ? AnimatorConditionMode.If : AnimatorConditionMode.IfNot, 0f, parameter);
    }

    static void MakePrefab(string dir, string fbx, AnimatorController ctl)
    {
        string path = dir + "/PearlDragon.prefab";
        if (AssetDatabase.LoadAssetAtPath<GameObject>(path) != null) return; // never replaces your own changes
        var root = new GameObject("PearlDragon"); // clean parent: move and turn this one in the game
        try
        {
            var body = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(fbx));
            body.transform.SetParent(root.transform, false);
            Animator a = body.GetComponent<Animator>();
            if (a == null) a = body.AddComponent<Animator>();
            a.runtimeAnimatorController = ctl;
            a.applyRootMotion = false;
            foreach (SkinnedMeshRenderer r in body.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                r.updateWhenOffscreen = true; // stops wings vanishing at the screen edge
            }
            PrefabUtility.SaveAsPrefabAsset(root, path);
        }
        finally { Object.DestroyImmediate(root); }
    }
}
