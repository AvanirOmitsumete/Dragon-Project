# Pearl Dragon

A pearl dragon you can steer: walk, gallop, fly, roar, and smash stones and trees with a lightning breath. Made with Blender and Unity for a "battle monsters" game. It is a playable test of the dragon: there are no enemies, health or levels yet.

![The pearl dragon](images/dragon.png)

## Download and play

**Free to play:** no account, no ads, no payments.

### Android phone

**[Download Pearl Dragon for Android (APK, 67 MB)](https://github.com/AvanirOmitsumete/Dragon-Project/raw/main/app/PearlDragon_Phone_v31.apk)**

| Spec | |
|---|---|
| System | Android 8.0 or newer |
| Processor | 64-bit ARM (arm64-v8a) |
| Download | 67 MB |
| Screen | landscape, touch controls |
| Version | 31 |
| Tested on | a real Android phone, and an Android 16 emulator with 2 GB of memory |
| Not for | iPhone, iPad, 32-bit phones |

1. Open this page on the phone and tap the download link above.
2. Open the downloaded file and allow installs from that app if the phone asks. Play Protect may warn, because the app is signed for testing and is not from a store.
3. Open **Pearl Dragon** and hold the phone sideways.

![Start screen on the phone](images/phone_start.png)

### Windows PC

**[Download Pearl Dragon for Windows (ZIP, 87 MB)](https://github.com/AvanirOmitsumete/Dragon-Project/raw/main/app/PearlDragon_Windows_v30.zip)**

| Spec | |
|---|---|
| System | Windows 10 or 11, 64-bit |
| Download | 87 MB, 224 MB unpacked |
| Controls | keyboard and mouse, or a gamepad |
| Version | 30 (the same dragon and moves as the phone app) |
| Tested on | Windows 11 with an NVIDIA RTX 3050 Laptop graphics card and 8 GB of memory |

1. Right-click the downloaded ZIP and choose **Extract All**. The game does not start from inside the ZIP.
2. Open the `PearlDragon` folder and double-click **PearlDragon.exe**. Keep all the files together.
3. Windows may show "Windows protected your PC", because the game is not signed by a known publisher. **More info** then **Run anyway** starts it.
4. Press Esc to quit.

## Controls

| | Phone | Keyboard and mouse | Gamepad |
|---|---|---|---|
| Walk, steer | MOVE | W A S D | left stick |
| Gallop, very fast flight | push MOVE far up | Shift + W | left trigger |
| Take off, fly up | FLY / UP | Space | A |
| Down, land | DOWN | Ctrl or C | B |
| Lightning breath (hold, then let go) | BREATH | B | right trigger |
| Bite | BITE | X | press right stick |
| Scratch | SCRATCH | Z | D-pad left |
| Tail whip | TAIL | V | D-pad right |
| Roar | ROAR | R | Y |
| Flap wings | FLAP | F | X |
| Look left, right | LOOK < > | Q, E | LB, RB |
| Camera | drag on the right side | right mouse, wheel | right stick |

## Pictures

Gallop, very fast flight, scratch, tail whip, breath and burning trees:

![Moves in the game](images/moves.png)

The breath at touching distance:

![Close hits](images/close_hits.png)

On an Android emulator:

![Moves on the phone](images/phone_moves.png)

## What is used

| Tool | Version | For |
|---|---|---|
| Blender | 5.3 | shape, skin, skeleton and moves, all made by Python scripts |
| Unity | 6.7 (6000.7.1f1, free Personal license) | the game |
| Universal Render Pipeline | 17.7 | light, shadows and the moving rainbow on the scales |
| Unity Input System | 6.7 | keyboard, gamepad and touch |
| Unity Android Build Support | with OpenJDK, SDK & NDK Tools | the phone app |
| ffmpeg, Git Bash | | picture sheets, and running `make.sh` on Windows |

The dragon has about 134,000 triangles, 200 bones and 18 moves. The game's sounds are made by code, so there are no sound files.

## Files

```
app/                     the Android app and the Windows game
images/                  pictures for this page
source/make.sh           runs every step; the comment at the top lists them
source/*.py              Blender scripts
  geo.py, headgeo.py, feetgeo.py, hairgeo.py    the shape
  tex.py, scales.py, real.py, pearl.py          the skin
  rig.py, motion.py, sway.py                    skeleton, moves, hair and tail motion
  meas.py, sides.py, uvcheck.py                 checks
  final.py, glb.py, fbx.py                      export
source/refs/README.txt   which reference pictures the Blender scripts expect
source/unity/Runtime/    the game code
  DragonPlayer.cs        controls, flight, camera, touch buttons
  DragonBreath.cs        lightning and comet
  DragonTarget.cs        stones that shatter, trees that burn and fall
  DragonSounds.cs        the sounds
  *.shader               pearl shine, and the light of the breath
source/unity/Editor/     sets up the dragon when it is added to a Unity project
source/unity/Game/       builds the meadow, the Windows game and the Android app; self-test
```

**Not included:** the finished dragon model, its skin pictures and the reference art. This means the game cannot be rebuilt from this repository alone. You can play the app and the Windows game, read and change the code, and use it with your own creature.

## Change it or use it with your own creature

**Game code in your own Unity project** (Unity 6 with URP and the Input System)

1. Copy `source/unity/Runtime` into your `Assets` folder.
2. To make something breakable, add `DragonTarget` to an object with a collider. Tick *burns* for trees.
3. `DragonPlayer` goes on a creature with an Animator. It looks for bones by name (`neck1`, `neck2`, `neck3`, `head`, `pelvis`, `tail3` to `tail7`, `wing3.L` and others) and for Animator settings such as `Walk`, `Fly` and `Breath`. Use the same names, or change them in `DragonPlayer.cs` and `DragonBreath.cs`. `source/unity/README.txt` lists the moves.

**The Blender scripts with your own pictures**

1. Put your reference pictures in `source/refs/` under the names in `source/refs/README.txt`. The scripts are measured from the original pictures, so the numbers in `geo.py` and `headgeo.py` must be changed to fit yours.
2. In Git Bash, in the `source` folder:

```
bash make.sh shape      # shape, skin and skeleton
bash make.sh check      # all checks
bash make.sh export     # final files and the Unity package
bash make.sh game       # Windows game, which then plays itself as a test
bash make.sh phone      # Android app, after game
```

To start a new creature, the [Blender-X-Unity-Skill](https://github.com/AvanirOmitsumete/Blender-X-Unity-Skill) repository has a starter and a guide.

## Tested

- **Windows:** the game passed its self-test (moves, attacks, sounds, touch buttons).
- **Android:** played on a real phone. On an emulator, walk, gallop, roar, scratch, breath, take-off and very fast flight work by touch.

## License

The code in `source/` is under the [MIT License](LICENSE): you may use, change and share it, also in paid projects, if you keep the copyright notice. The app and the Windows game are free to download and play. The license does not cover the pictures in `images/`, or the dragon model and skin inside the app and the Windows game.
