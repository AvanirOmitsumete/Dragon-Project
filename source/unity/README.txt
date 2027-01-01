PEARL DRAGON FOR UNITY

1. Open your Unity project (Unity 6, URP gives the moving rainbow).
2. Drag this whole PearlDragon folder into the Assets area of the Project window.
3. Wait for the message "PearlDragon is ready" in the Console.
4. Drag PearlDragon.prefab into your scene.
5. To play it yourself: select it, Add Component > DragonPlayer. The scene needs a camera tagged MainCamera.

If the message does not appear, or you change render pipeline later:
menu Tools > PearlDragon > Set Up.
Coming from an older version: delete the old PearlDragon folder first.

CONTROLS (DragonPlayer)
                     keyboard, mouse        gamepad            touch screen
  walk, steer        W A S D or arrows      left stick         left side of the screen
  gallop, fast flight  Shift + W            left trigger       push the stick far up
  take off, fly up   Space                  A                  FLY / UP
  down, land         Ctrl or C              B                  DOWN
  flap wings         F                      X                  FLAP
  look left, right   Q, E                   LB, RB             LOOK < >
  roar               R                      Y                  ROAR
  lightning breath   B (Q, E, Ctrl aim)     right trigger      BREATH
  bite               X                      press right stick  BITE
  scratch            Z                      D-pad left         SCRATCH
  tail whip          V                      D-pad right        TAIL
  camera             right mouse, wheel     right stick        drag on the right side

MOVES FOR YOUR OWN SCRIPT
  Walk, Fly                        on/off switches:  animator.SetBool("Walk", true);
  WalkSpeed                        animator.SetFloat("WalkSpeed", 1); 1 = 0.84 m/s, below 0 walks backwards
  TakeOff, Land                    play by themselves when Fly is switched on and off
  Gallop                           on/off switch; GallopSpeed 1 = 6.05 m/s
  Climb, Dive, Bank, Dash          on/off switches while Fly is on
  Bite, Breath, Hit, Roar, Flap, Scratch, TailWhip
                                   one-shot moves:   animator.SetTrigger("Roar");
  RoarAir                          the face roars while the dragon flies on
  BreathAir                        the face breathes while the dragon flies on
  Faint                            one-shot, stays down:  animator.SetTrigger("Faint");
  Stand up again:                  animator.Play("Idle");
In your script: Animator animator = dragon.GetComponentInChildren<Animator>();

GOOD TO KNOW
  - One-shot moves start from the ground, not while Fly is on.
  - Moves play in place; your game (or DragonPlayer) moves the dragon.
  - Fly already lifts the dragon about 2 m.
  - DragonPlayer walks on flat ground at height 0.
  - DragonBreath makes the lightning and the comet; DragonPlayer adds it by itself. The comet
    stops at anything with a collider (DragonBreath.LastHit), but takes no health away yet.
    Everything breakable right in front of the face is destroyed at once.
  - DragonSounds makes the sounds by itself: stone, fire, wood, a falling tree, wing beats. To use
    your own sound, return your clip in DragonSounds.Get.
  - Add Component > DragonTarget makes an object breakable by the comet: a stone shatters; with
    "burns" ticked it catches fire, falls and leaves a stump (scratch and tail whip fell it too). Needs a collider and one mesh.
  - Bite works on the ground only. Head, neck, body and hips are solid; wings and tail are not.
