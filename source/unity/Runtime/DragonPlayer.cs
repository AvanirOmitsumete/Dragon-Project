#if ENABLE_INPUT_SYSTEM
// Lets you play the pearl dragon with keyboard and mouse, a gamepad, or fingers on a touch screen. Put it on the PearlDragon prefab in a scene.
// shortcut: the ground is flat at height 0; use a downward raycast for y when the game gets real terrain.
using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(CharacterController))]
public class DragonPlayer : MonoBehaviour
{
    public float walkSpeed = 1.35f, gallopSpeed = 6.5f, glideSpeed = 4f, flySpeed = 11f, dashSpeed = 30f, ceiling = 60f, field = 0; // field: metres from the middle where it is turned back, 0 = no limit
    [System.NonSerialized] public float camYaw, camWait, zoom = 7.5f;
    public enum Mode { Ground, Rising, Air, Landing }
    public Mode State { get; private set; }
    public float Height { get { return transform.position.y; } }
    public float LookAngle { get; private set; }

    const float ClipWalkSpeed = .84f, ClipGallopSpeed = 6.05f, FlyLift = 2f; // metres per second of the Walk move; how far the Fly move lifts the body by itself
    struct Keys { public Vector2 move, orbit; public float look; public bool up, down, flap, roar, hurry, bite, breath, scratch, whip; }
    Keys now, before;
    CharacterController body; DragonBreath breathing; Transform[] solid, lash; Vector3 lashWas; readonly Collider[] near = new Collider[8]; Animator anim; AudioSource voice, air; Transform tipL; float tipWas, beatWait; bool raised; Camera cam; Transform visual; Transform[] neck;
    float speed, climb, yaw, roll, sight, camPitch = 9; bool touch, help = true;

    void Start()
    {
        body = GetComponent<CharacterController>(); body.radius = 1.1f; body.height = 2.4f; body.stepOffset = 0;
        anim = GetComponentInChildren<Animator>(); visual = anim.transform; yaw = transform.eulerAngles.y; camYaw = yaw + 145; // first you see its face; the camera goes behind it when it moves
        neck = System.Array.ConvertAll(new[] { "neck1", "neck2", "neck3", "head" }, n => Find(visual, n));
        lash = System.Array.ConvertAll(new[] { "tail3", "tail4", "tail5", "tail6", "tail7" }, n => Find(visual, n));
        solid = System.Array.ConvertAll(new[] { "head", "neck2", "pelvis" }, n => Find(visual, n)); gameObject.layer = 2; // Ignore Raycast: the comet and the checks below do not find the dragon itself
        breathing = GetComponent<DragonBreath>(); if (breathing == null) breathing = gameObject.AddComponent<DragonBreath>();
        voice = gameObject.AddComponent<AudioSource>(); voice.clip = RoarSound(); voice.spatialBlend = .3f; voice.minDistance = 15;
        air = gameObject.AddComponent<AudioSource>(); air.clip = DragonSounds.Get(DragonSounds.Kind.Wing); air.spatialBlend = .3f; air.minDistance = 15; tipL = Find(visual, "wing3.L"); foreach (DragonSounds.Kind k in System.Enum.GetValues(typeof(DragonSounds.Kind))) DragonSounds.Get(k); // made now, so nothing stutters later
        cam = Camera.main; if (cam != null) cam.transform.position = transform.position + Quaternion.Euler(camPitch, camYaw, 0) * Vector3.back * zoom + Vector3.up * 1.9f; touch = Application.isMobilePlatform; if (touch) { Application.targetFrameRate = 60; Screen.sleepTimeout = SleepTimeout.NeverSleep; }
    }

    static Transform Find(Transform t, string name)
    {
        if (t.name == name) return t;
        foreach (Transform c in t) { Transform f = Find(c, name); if (f != null) return f; }
        return null;
    }

    bool In(string s) { return anim.GetCurrentAnimatorStateInfo(0).IsName(s); }

    // free to start something new on the ground
    static bool Calm(AnimatorStateInfo s) { return s.IsName("Idle") || s.IsName("Walk") || s.IsName("Gallop"); }

    // The body is a solid capsule; head, neck and hips stick out of it. This gives the way out when one of them is inside a stone.
    static readonly float[] Thick = { .75f, .55f, .9f };
    Vector3 PushOut()
    {
        Vector3 push = Vector3.zero;
        for (int i = 0; i < solid.Length; i++)
        {
            Vector3 p = solid[i].position + (i == 0 ? transform.forward * .45f : Vector3.zero); int n = Physics.OverlapSphereNonAlloc(p, Thick[i], near, DragonTarget.Solid, QueryTriggerInteraction.Ignore);
            for (int k = 0; k < n; k++)
            {
                Vector3 gap = p - near[k].ClosestPoint(p); float d = gap.magnitude; if (d < .001f) gap = transform.position - near[k].bounds.center; // shortcut: ClosestPoint needs box, ball, capsule or convex shapes; use ray checks for open terrain meshes
                gap.y = 0; push += gap.normalized * (Thick[i] - d);
            }
        }
        return Vector3.ClampMagnitude(push, .25f);
    }

    void Update()
    {
        float dt = Time.deltaTime; before = now; now = Read();
        bool roar = now.roar && !before.roar, flap = now.flap && !before.flap, up = now.up && !before.up, bite = now.bite && !before.bite, breath = now.breath && !before.breath, scratch = now.scratch && !before.scratch, whip = now.whip && !before.whip, run = false;
        float want = 0, turn = 0, lift = 0, lean = 0;
        switch (State)
        {
            case Mode.Ground:
                bool busy = !Calm(anim.GetCurrentAnimatorStateInfo(0)) || anim.IsInTransition(0) && !Calm(anim.GetNextAnimatorStateInfo(0));
                if (!busy)
                {
                    run = now.hurry && now.move.y > .3f; want = run ? gallopSpeed : now.move.y > 0 ? now.move.y * walkSpeed : now.move.y * walkSpeed * .6f; turn = now.move.x * (run ? 85 : 65);
                    if (up) { anim.SetBool("Fly", true); State = Mode.Rising; }
                    else if (roar) { anim.SetTrigger("Roar"); voice.PlayDelayed(.6f); }
                    else if (flap) anim.SetTrigger("Flap");
                    else if (bite) anim.SetTrigger("Bite");
                    else if (breath) anim.SetTrigger("Breath");
                    else if (scratch) anim.SetTrigger("Scratch");
                    else if (whip) anim.SetTrigger("TailWhip");
                }
                bool walking = State == Mode.Ground && !busy && (Mathf.Abs(want) > .05f || Mathf.Abs(turn) > 8);
                bool gallop = State == Mode.Ground && !busy && (run || speed > 3); anim.SetBool("Gallop", gallop); anim.SetFloat("GallopSpeed", Mathf.Clamp(speed / ClipGallopSpeed, .7f, 1.2f));
                anim.SetBool("Walk", walking || gallop); Strike();
                float pace = speed / ClipWalkSpeed; anim.SetFloat("WalkSpeed", Mathf.Abs(pace) > .5f ? pace : want < 0 ? -.8f : .8f);
                break;
            case Mode.Rising:
                want = In("TakeOff") && anim.GetCurrentAnimatorStateInfo(0).normalizedTime > .35f ? glideSpeed : 0; turn = now.move.x * 20;
                if (In("Fly") && !anim.IsInTransition(0)) State = Mode.Air;
                break;
            case Mode.Air:
                bool dash = now.hurry && now.move.y > .3f && !now.down; anim.SetBool("Dash", dash);
                want = dash ? dashSpeed : now.move.y >= 0 ? Mathf.Lerp(glideSpeed, flySpeed, now.move.y) : Mathf.Lerp(glideSpeed, 1, -now.move.y);
                turn = now.move.x * 60; lean = -now.move.x * (dash ? 50 : 30);
                bool beat = (now.up || now.flap) && !dash, dive = now.down && !beat && Height > 4;
                lift = now.up ? dash ? 9 : 4 : now.flap ? 2 : now.down ? -Mathf.Clamp(Height * 1.5f, 1.2f, 8) : 0;
                anim.SetBool("Climb", beat); anim.SetBool("Dive", dive);
                if (anim.GetCurrentAnimatorStateInfo(1).IsName("Quiet") && !anim.IsInTransition(1))
                {
                    if (roar) { anim.SetTrigger("RoarAir"); voice.PlayDelayed(.15f); }
                    else if (breath) anim.SetTrigger("BreathAir");
                }
                if (now.down && !beat && Height < .05f && In("Fly") && !anim.IsInTransition(0)) { anim.SetBool("Fly", false); State = Mode.Landing; }
                break;
            case Mode.Landing:
                want = In("Land") && anim.GetCurrentAnimatorStateInfo(0).normalizedTime < .5f ? 1.5f : In("Land") ? 0 : speed;
                if (In("Idle") && !anim.IsInTransition(0)) State = Mode.Ground;
                break;
        }
        if (State != Mode.Ground) anim.SetBool("Gallop", false); if (State != Mode.Air) anim.SetBool("Dash", false);
        float home = Vector3.SignedAngle(transform.forward, new Vector3(-transform.position.x, 0, -transform.position.z), Vector3.up);
        if (field > 0 && want > 0 && new Vector2(transform.position.x, transform.position.z).magnitude > field && Mathf.Abs(home) > 60) { turn = Mathf.Sign(home) * 75; lean = State == Mode.Air ? -Mathf.Sign(home) * 45 : 0; }
        speed = Mathf.MoveTowards(speed, want, (State == Mode.Ground ? speed > want && speed > 2 ? 11 : 6 : Mathf.Max(speed, want) > flySpeed + .1f ? 22 : 6) * dt); climb = Mathf.Lerp(climb, lift, 1 - Mathf.Exp(-3 * dt)); roll = Mathf.Lerp(roll, lean, 1 - Mathf.Exp(-3 * dt));
        yaw += turn * dt; transform.rotation = Quaternion.Euler(0, yaw, 0); visual.localRotation = Quaternion.Euler(0, 0, roll);
        visual.localPosition = Vector3.up * FlyLift - visual.localRotation * Vector3.up * FlyLift; // lean round the body, not round the ground
        bool high = State == Mode.Air || State == Mode.Rising && In("TakeOff") && anim.GetCurrentAnimatorStateInfo(0).normalizedTime > .6f;
        body.center = Vector3.up * Mathf.MoveTowards(body.center.y, high ? 1.4f + FlyLift : 1.4f, 2 * dt);
        body.Move((transform.forward * speed + Vector3.up * climb) * dt + PushOut());
        Vector3 p = transform.position; p.y = State == Mode.Air ? Mathf.Clamp(p.y, 0, ceiling) : 0; transform.position = p;
        LookAngle = Mathf.Lerp(LookAngle, now.look * 75, 1 - Mathf.Exp(-5 * dt)); breathing.aimAngle = LookAngle; breathing.aimDown = State == Mode.Air && now.down ? 28 : 0; // from the air you can hit what stands on the ground
    }

    // claws and tail fell a tree they touch; stones are too strong for them
    void Strike()
    {
        AnimatorStateInfo s = anim.GetCurrentAnimatorStateInfo(0); float t = s.normalizedTime; Vector3 end = lash[lash.Length - 1].position, tip = end + (end - lash[lash.Length - 2].position).normalized; // the hair reaches 1 m past the last bone
        if (s.IsName("Scratch") && (t > .24f && t < .36f || t > .43f && t < .55f)) Fell(breathing.Mouth - Vector3.up * .8f + transform.forward * .4f, 1.5f, transform.forward + transform.right * (t < .4f ? -.6f : .6f));
        if (s.IsName("TailWhip") && t > .36f && t < .60f) { Vector3 go = (tip - lashWas).sqrMagnitude > .001f ? tip - lashWas : transform.forward; foreach (Transform b in lash) Fell(b.position, .7f, go); Fell(tip, .7f, go); Fell((tip + lashWas) / 2, .7f, go); }
        lashWas = tip;
    }
    void Fell(Vector3 at, float reach, Vector3 dir)
    {
        int n = Physics.OverlapSphereNonAlloc(at, reach, near, DragonTarget.Solid, QueryTriggerInteraction.Ignore);
        for (int k = 0; k < n; k++) { var t = near[k].GetComponentInParent<DragonTarget>(); if (t != null && t.burns) t.Hit(at, dir, false); }
    }

    // one push of air each time the wings swing down (4 m/s: flight and flapping, not gallop or bite), louder for a harder beat
    public int Beats { get; private set; }
    void WingSound()
    {
        float y = visual.InverseTransformPoint(tipL.position).y, v = (y - tipWas) / Mathf.Max(Time.deltaTime, .001f); tipWas = y; beatWait -= Time.deltaTime;
        if (v > .5f) raised = true;
        if (v < -4 && raised && beatWait <= 0) { raised = false; beatWait = .25f; Beats++; air.pitch = Random.Range(.88f, 1.05f) + (speed > flySpeed + 2 ? .25f : 0); air.PlayOneShot(air.clip, Mathf.Clamp(-v / 8, .45f, .9f)); }
    }

    void LateUpdate() // after the move has posed the skeleton
    {
        WingSound();
        for (int i = 0; i < neck.Length; i++) neck[i].rotation = Quaternion.AngleAxis(LookAngle * (.19f + .04f * i), visual.up) * neck[i].rotation;
        if (cam == null) return;
        float dt = Time.deltaTime; bool air = State == Mode.Air || State == Mode.Rising;
        if (now.orbit.sqrMagnitude > .0001f) { camYaw += now.orbit.x; camPitch = Mathf.Clamp(camPitch - now.orbit.y, -8, 65); camWait = 2.5f; }
        else if ((camWait -= dt) < 0 && (breathing.Charge > 0 || breathing.Flying)) camYaw = Mathf.LerpAngle(camYaw, yaw + 42, 1 - Mathf.Exp(-3 * dt)); // steps aside, so the body does not hide the lightning
        else if (camWait < 0 && Mathf.Abs(speed) > .1f) camYaw = Mathf.LerpAngle(camYaw, yaw, 1 - Mathf.Exp(-2 * dt));
        Vector3 aim = transform.position + Vector3.up * (air ? 3.4f : 1.9f); Quaternion q = Quaternion.Euler(camPitch + (air ? 9 : 0), camYaw, 0);
        Vector3 to = aim - q * Vector3.forward * (zoom + (air ? 2 : 0)); to.y = Mathf.Max(to.y, .4f);
        cam.transform.position = Vector3.Lerp(cam.transform.position, to, 1 - Mathf.Exp(-(speed > flySpeed ? 12 : 6) * dt)); cam.transform.rotation = Quaternion.LookRotation(aim - cam.transform.position); if (sight == 0) sight = cam.fieldOfView;
        cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, sight + (speed > flySpeed + 2 ? 20 : State == Mode.Ground && speed > 3 ? 7 : 0), 1 - Mathf.Exp(-4 * dt)); // a wider view feels faster
    }

    // ---- what the player presses
    static readonly string[] Names = { "FLY / UP", "DOWN", "FLAP", "ROAR", "LOOK <", "LOOK >", "BREATH", "BITE", "SCRATCH", "TAIL" };
    static Vector3 Spot(int i) // a round button: centre from the bottom right corner and radius, in parts of the screen height
    {
        switch (i) { case 0: return new Vector3(.17f, .42f, .085f); case 1: return new Vector3(.17f, .19f, .085f); case 2: return new Vector3(.37f, .31f, .075f); case 3: return new Vector3(.37f, .12f, .085f); case 4: return new Vector3(.40f, .86f, .065f); case 6: return new Vector3(.58f, .12f, .085f); case 7: return new Vector3(.57f, .32f, .075f); case 8: return new Vector3(.78f, .12f, .080f); case 9: return new Vector3(.76f, .32f, .075f); default: return new Vector3(.17f, .86f, .065f); }
    }
    static Vector2 Centre(int i) { float h = Screen.height; return new Vector2(Screen.safeArea.xMax - Spot(i).x * h, Spot(i).y * h); } // clear of a camera hole

    Keys Read()
    {
        var k = new Keys(); Keyboard b = Keyboard.current; Mouse m = Mouse.current; Gamepad g = Gamepad.current; Touchscreen t = Touchscreen.current; float left = 0, right = 0;
        if (b != null)
        {
            k.move.x = (b.dKey.isPressed || b.rightArrowKey.isPressed ? 1 : 0) - (b.aKey.isPressed || b.leftArrowKey.isPressed ? 1 : 0);
            k.move.y = (b.wKey.isPressed || b.upArrowKey.isPressed ? 1 : 0) - (b.sKey.isPressed || b.downArrowKey.isPressed ? 1 : 0);
            k.up = b.spaceKey.isPressed; k.down = b.leftCtrlKey.isPressed || b.cKey.isPressed; k.flap = b.fKey.isPressed; k.roar = b.rKey.isPressed; k.hurry = b.leftShiftKey.isPressed; k.breath = b.bKey.isPressed; k.bite = b.xKey.isPressed; k.scratch = b.zKey.isPressed; k.whip = b.vKey.isPressed;
            left += b.qKey.isPressed ? 1 : 0; right += b.eKey.isPressed ? 1 : 0;
            if (b.hKey.wasPressedThisFrame) help = !help;
            if (b.escapeKey.wasPressedThisFrame) Application.Quit();
        }
        if (g != null)
        {
            k.move += g.leftStick.ReadValue(); k.orbit += g.rightStick.ReadValue() * 130 * Time.deltaTime;
            k.up |= g.buttonSouth.isPressed; k.down |= g.buttonEast.isPressed; k.flap |= g.buttonWest.isPressed; k.roar |= g.buttonNorth.isPressed; k.hurry |= g.leftTrigger.isPressed; k.breath |= g.rightTrigger.isPressed; k.bite |= g.rightStickButton.isPressed; k.scratch |= g.dpad.left.isPressed; k.whip |= g.dpad.right.isPressed;
            left += g.leftShoulder.isPressed ? 1 : 0; right += g.rightShoulder.isPressed ? 1 : 0;
        }
        if (m != null)
        {
            if (m.rightButton.isPressed) k.orbit += m.delta.ReadValue() * .15f;
            zoom = Mathf.Clamp(zoom - Mathf.Clamp(m.scroll.ReadValue().y, -1, 1) * .8f, 3.5f, 22);
        }
        if (t != null)
            foreach (var f in t.touches)
            {
                if (!f.press.isPressed) continue;
                touch = true; Vector2 at = f.position.ReadValue(), from = f.startPosition.ReadValue(); int hit = -1;
                for (int i = 0; i < Names.Length; i++) if ((from - Centre(i)).magnitude < Spot(i).z * 1.15f * Screen.height) hit = i;
                if (hit == 0) k.up = true; else if (hit == 1) k.down = true; else if (hit == 2) k.flap = true; else if (hit == 3) k.roar = true; else if (hit == 4) left = 1; else if (hit == 5) right = 1; else if (hit == 6) k.breath = true; else if (hit == 7) k.bite = true; else if (hit == 8) k.scratch = true; else if (hit == 9) k.whip = true;
                else if (from.x < Screen.width * .4f) { k.hurry |= at.y - from.y > Screen.height * .19f; k.move += Vector2.ClampMagnitude((at - from) / (Screen.height * .11f), 1); } // pushed far up: gallop or fast flight; the left side is a stick that starts where the thumb lands
                else k.orbit += f.delta.ReadValue() * 180f / Screen.height;
            }
        k.move = Vector2.ClampMagnitude(k.move, 1); k.look = Mathf.Clamp(right, 0, 1) - Mathf.Clamp(left, 0, 1); return k;
    }

    // ---- help text and touch buttons
    Texture2D disc; GUIStyle text, label;
    void OnGUI()
    {
        if (Event.current.type != EventType.Repaint) return;
        float h = Screen.height;
        if (disc == null)
        {
            disc = new Texture2D(128, 128, TextureFormat.RGBA32, false);
            for (int y = 0; y < 128; y++) for (int x = 0; x < 128; x++) { float r = new Vector2(x - 63.5f, y - 63.5f).magnitude; disc.SetPixel(x, y, new Color(1, 1, 1, Mathf.Clamp01(63 - r) * (r > 58 ? .75f : .28f))); }
            disc.Apply(); text = new GUIStyle(GUI.skin.label) { richText = true }; label = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontStyle = FontStyle.Bold };
        }
        text.fontSize = Mathf.RoundToInt(h * .021f); label.fontSize = Mathf.RoundToInt(h * .027f);
        if (touch)
        {
            for (int i = 0; i < Names.Length; i++)
            {
                Vector2 c = Centre(i); float r = Spot(i).z * h; var box = new Rect(c.x - r, h - c.y - r, 2 * r, 2 * r); GUI.color = new Color(.12f, .14f, .2f, 1); GUI.DrawTexture(box, disc); GUI.color = Color.white; GUI.Label(box, Names[i], label);
            }
            var stick = new Rect(Screen.safeArea.xMin + .10f * h, h * .62f, .28f * h, .28f * h); GUI.color = new Color(.12f, .14f, .2f, 1); GUI.DrawTexture(stick, disc); GUI.color = Color.white; GUI.Label(stick, "MOVE\npush far\nto run", label);
        }
        else if (help)
        {
            string s = "W A S D  walk, steer      SHIFT + W  gallop, in the air: very fast flight\nSPACE  take off, fly up      CTRL or C  down, land\nF  flap wings      Q / E  look left, right      R  roar\nB  lightning breath (Q / E aim it, CTRL aims down in the air)\nX  bite      Z  scratch      V  tail whip\nright mouse  turn the camera      wheel  zoom      H  hide this      ESC  quit";
            var box = new Rect(h * .03f, h * .80f, h * 1.2f, h * .19f); GUI.color = new Color(0, 0, 0, .6f); GUI.Label(new Rect(box.x + 1.5f, box.y + 1.5f, box.width, box.height), s, text); GUI.color = Color.white; GUI.Label(box, s, text);
        }
    }

    // ---- a roar made from numbers: falling growl, breath noise, rattle
    static AudioClip RoarSound()
    {
        const int rate = 32000; int n = (int)(rate * 2.1f); var d = new float[n]; var rnd = new System.Random(5); double ph = 0; float lo = 0, mid = 0, peak = 0;
        for (int i = 0; i < n; i++)
        {
            float t = i / (float)rate, u = t / 2.1f, env = Mathf.SmoothStep(0, 1, u / .12f) * Mathf.SmoothStep(0, 1, (1 - u) / .45f);
            float hz = Mathf.Lerp(118, 52, Mathf.Sqrt(u)) * (1 + .05f * Mathf.Sin(t * 41) + .03f * Mathf.Sin(t * 97)); ph += hz / rate; float saw = (float)(ph % 1) * 2 - 1, sub = (float)(ph * .5 % 1) * 2 - 1;
            float noise = (float)rnd.NextDouble() * 2 - 1; lo += (noise - lo) * .10f; mid += (noise - mid) * .35f; float rattle = .6f + .4f * Mathf.Sin(t * 6.283f * 27);
            float x = (saw * .5f + sub * .6f) * rattle + lo * 2.2f + (mid - lo) * .5f * (1 - u); d[i] = (float)System.Math.Tanh(x * 1.6f) * env;
        }
        for (int i = 1; i < n; i++) { d[i] = d[i - 1] + (d[i] - d[i - 1]) * .28f; peak = Mathf.Max(peak, Mathf.Abs(d[i])); } // takes the harsh top off
        for (int i = 0; i < n; i++) d[i] *= .9f / peak;
        AudioClip c = AudioClip.Create("roar", n, 1, rate, false); c.SetData(d, 0); return c;
    }
}
#endif
