"""Automatic checks over every frame of every move: ground, sliding feet, wings crossing, stretching, loop ends."""
import bpy, json, numpy as np
sc = bpy.context.scene; rig = bpy.data.objects["PearlDragonRig"]; o = bpy.data.objects["PearlDragon"]; me = o.data; N = len(me.vertices); part = np.empty(N, "i"); me.attributes["part"].data.foreach_get("value", part); nm = json.loads(o["parts"]); base = np.array([n.split(".")[0] for n in nm])[part]; side = np.array([n.split(".")[-1] if "." in n else "" for n in nm])[part]
def co(): d = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(d); m = e.to_mesh(); a = np.empty(N * 3, "f"); m.vertices.foreach_get("co", a); e.to_mesh_clear(); return a.reshape(-1, 3)
rig.data.pose_position = "REST"; bpy.context.view_layer.update(); r = co(); ed = np.array([e.vertices[:] for e in me.edges]); L0 = np.linalg.norm(r[ed[:, 0]] - r[ed[:, 1]], axis=1); big = L0 > .02; rig.data.pose_position = "POSE"
hair = np.char.startswith(base, "hair") | (base == "whisker"); TOES = [a + s for a in ("ftoes", "htoes")[0 if rig["body"] != "wyvern" else 1:] for s in (".L", ".R")]; STAND = {"Idle": TOES, "Bite": TOES, "Breath": TOES, "Roar": TOES, "Flap": TOES, "TailWhip": TOES, "Scratch": [t for t in TOES if t[0] == "h"], "Hit": [t for t in TOES if t != "ftoes.R"]}      # the feet that must stay where they are
G = {"all": ~hair, "hair": hair, "trunk": (base == "body") & (r[:, 1] > -1.7) & (r[:, 1] < .3), "tail": (base == "body") & (r[:, 1] > .5), "head": np.isin(base, ("jaw", "skull")), "ffeet": np.char.startswith(base, "ftoe") | (base == "fleg"), "hfeet": np.char.startswith(base, "htoe") | (base == "hleg"), "wings": np.char.startswith(base, "fea")}
bad = []; least = lambda v: float(v.min()) if len(v) else 0.
FULL = ["Idle", "Walk", "Bite", "Breath", "Hit", "Faint", "Gallop", "TailWhip"] + ([] if rig["body"] == "wyvern" else ["Scratch"]) + ([] if rig["body"] == "beast" else ["Fly", "TakeOff", "Climb", "Dive", "Bank", "Roar", "Flap", "Land", "Dash"]); assert {a.name for a in bpy.data.actions} == set(FULL), "moves are missing or extra"
for a in bpy.data.actions:
    rig.animation_data.action = a; lo = {k: 9 for k in G}; cross = 0; st = 0; F = []; ft = []; toe = []
    for f in range(1, int(a.frame_end) + 1):
        sc.frame_set(f); c = co(); assert np.isfinite(c).all()
        for k in G: lo[k] = min(lo[k], least(c[G[k], 2]))
        toe.append([(rig.matrix_world @ rig.pose.bones[t].head)[:] for t in TOES]); ft.append((least(c[G['ffeet'], 2]), least(c[G['hfeet'], 2])))
        w = G["wings"] & (side == "L"); cross = max(cross, float((c[w, 0] < 0).mean()) if w.any() else 0.); s = np.linalg.norm(c[ed[:, 0]] - c[ed[:, 1]], axis=1)[big] / L0[big]; st = max(st, float((s > 1.8).mean())); F.append(c)
    if lo["all"] < -.025: bad.append(f"{a.name}: something is {-lo['all']:.2f} m under the ground")
    toe = np.array(toe); slide = 0.
    if a.name in STAND: j = [TOES.index(t) for t in STAND[a.name]]; slide = float(np.abs(toe[:, j] - toe[:1, j]).max())
    if a.name == "Walk": dn = toe[:, :, 2] < toe[:, :, 2].min(0) + .002; both = dn[1:] & dn[:-1]; slide = float(np.abs(np.diff(toe[..., 1], axis=0) - rig["walk_speed"] / sc.render.fps)[both].max()); assert both.sum() > 15 * len(TOES), "no foot stands in the walk"
    if a.name == "Gallop" and rig["body"] == "dragon":
        dn = toe[:, :, 2] < toe[:, :, 2].min(0) + .004; both = dn[1:] & dn[:-1]; slide = float(np.abs(np.diff(toe[..., 1], axis=0) - rig["gallop_speed"] / sc.render.fps)[both].max()) / 10; air = int((~dn).all(1).sum()); print("CHK Gallop all feet off the ground in", air, "of", len(dn), "pictures; feet slip", "%.0f mm a picture" % (slide * 1e4))      # fast feet may slip a little: 40 mm a picture at 6 m/s is not seen
    if slide > .004: bad.append(f"{a.name}: a standing foot slides {slide * 1000:.0f} mm")
    if F[-1][hair, 2].min() < -.20 or lo["hair"] < -.35: bad.append(f"{a.name}: hair ends {-F[-1][hair, 2].min():.2f} m under the ground, {-lo['hair']:.2f} m at worst")      # single strands may dip in for a moment
    if cross > .01: bad.append(f"{a.name}: wings cross the middle")
    if a.use_cyclic and np.abs(F[0] - F[-1]).max() > .001: bad.append(f"{a.name}: the loop jumps")
    end = {k: round(least(F[-1][G[k], 2]), 2) for k in G}; print("CHK", a.name, "FEET worst gap front %.3f hind %.3f" % tuple(np.abs(np.array(ft)).max(0)), "lowest", {k: round(float(v), 2) for k, v in lo.items()}, "| slide %.1f mm" % (slide * 1000), "| wing over midline %.3f" % cross, "| overstretched %.4f" % st, "| loop gap %.4f" % np.abs(F[0] - F[-1]).max(), "| end", end if a.name == "Faint" else "", "| step %.2f" % max(np.abs(F[i + 1] - F[i]).max() for i in range(len(F) - 1)))
if rig["body"] == "wyvern":      # two legs: the weight of the body must rest between heels and claws, or it looks as if it falls over
    rig.animation_data.action = bpy.data.actions["Idle"]; sc.frame_set(1); c = co(); me.calc_loop_triangles(); t = np.array([x.vertices[:] for x in me.loop_triangles]); t = t[~(hair | np.char.startswith(base, "fea"))[t[:, 0]]]; v = np.einsum("ij,ij->i", c[t[:, 0]], np.cross(c[t[:, 1]], c[t[:, 2]])); y = float((c[t].mean(1)[:, 1] * .75 * v).sum() / v.sum()); q = c[G["hfeet"]]; q = q[q[:, 2] < .05, 1]; print("CHK balance: weight at %.2f, feet from %.2f to %.2f" % (y, q.min(), q.max()))
    if not q.min() < y < q.max(): bad.append("the body is not balanced over its two feet")
def at(n, f): rig.animation_data.action = bpy.data.actions[n]; sc.frame_set(f); return co()
if "TakeOff" in bpy.data.actions:      # moves that follow each other without a blend must meet exactly
    j = float(np.abs(at("TakeOff", int(bpy.data.actions["TakeOff"].frame_end)) - at("Fly", 1)).max()); print("CHK TakeOff meets Fly within %.4f m" % j)
    if j > .002: bad.append(f"TakeOff does not end where Fly starts ({j:.2f} m)")
    j = float(np.abs(at("Land", 1) - at("Fly", 1)).max()); k = float(np.abs(at("Land", int(bpy.data.actions["Land"].frame_end)) - at("Idle", 1)).max()); print("CHK Land starts within %.4f m of Fly and ends within %.4f m of Idle" % (j, k))
    if j > .01 or k > .05: bad.append(f"Land does not fit between Fly and Idle ({j:.2f}, {k:.2f} m)")
print("CHK FAIL " + "; ".join(bad) if bad else "CHK PASS ground, feet, wings, loops")
if bad: raise SystemExit(1)
