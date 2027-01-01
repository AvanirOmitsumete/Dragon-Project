"""Skeleton, bone weights and battle moves for the dragon. Feet are pinned to the ground by leg IK; tail, hair and whiskers are simulated; both live in motion.py."""
import bpy, sys, math, json, numpy as np; from mathutils import Vector as V, Matrix as M, Quaternion as Q
S = sys.argv[-1]; D = S + "/"; sys.path.insert(0, D); import geo, headgeo as hg, feetgeo as fg
bpy.ops.wm.open_mainfile(filepath=D + "tex.blend"); sc = bpy.context.scene; sc.render.fps = 30; o = bpy.data.objects["PearlDragon"]; me = o.data
P = lambda x, y, l=0: V((l / 100, -(365 - x) / 100, (726 - y) / 100)); BP = lambda x, y, l: P(*geo.B2A(x, y), l); w = lambda p: V((geo.WQ(*p) * (1, -1, 1)).tolist())
B = [("root", None, P(318, 726), P(318, 700)), ("pelvis", "root", P(318, 621), P(350, 620)), ("spine", "pelvis", P(318, 621), P(283, 627)), ("chest", "spine", P(283, 627), P(205, 622)), ("ribs", "chest", P(262, 636), P(232, 636)), ("neck1", "chest", P(205, 622), P(180, 592)), ("neck2", "neck1", P(180, 592), P(177, 562)), ("neck3", "neck2", P(177, 562), P(160, 533)), ("head", "neck3", P(160, 533), P(80, 545)), ("jaw", "head", P(132, 539), P(85, 556)),
     ("tail1", "pelvis", P(350, 620), P(382, 633)), ("tail2", "tail1", P(382, 633), P(421, 653)), ("tail3", "tail2", P(421, 653), P(468, 675)), ("tail4", "tail3", P(468, 675), P(517, 677)), ("tail5", "tail4", P(517, 677), P(560, 665)), ("tail6", "tail5", P(560, 665), P(595, 667)), ("tail7", "tail6", P(595, 667), P(628, 679))]
hw = lambda x, y, l: V((geo.H3(x, y, l) * (1, -1, 1)).tolist())
for s, k in (("L", 1), ("R", -1)):
    m = lambda v: V((v.x * k, v.y, v.z)); add = lambda n, p, a, b: B.append((n + "." + s, p if p in ("chest", "pelvis", "head") else p + "." + s, m(a), m(b)))
    if geo.WINGS: add("wing1", "chest", w((60, 390)), w((300, 438))); add("wing2", "wing1", w((300, 438)), w((555, 212))); add("wing3", "wing2", w((555, 212)), w((690, 172)))
    for i, (r_, m_, t_) in enumerate(geo.fan() if geo.WINGS else []): v_ = lambda q: V((q * (1, -1, 1)).tolist()); add(f"fan{i}", "wing3", v_(r_), v_(m_)); add(f"fan{i}t", f"fan{i}", v_(m_), v_(t_))      # the flight feathers open and close like a fan
    if geo.ARMS: add("farm1", "chest", BP(868, 510, 18), BP(897, 610, 28)); add("farm2", "farm1", BP(897, 610, 28), BP(872, 708, 27)); add("ffoot", "farm2", BP(872, 708, 27), P(191, 722, 27.5)); add("ftoes", "ffoot", P(191, 722, 27.5), P(170, 724, 27.5))
    add("hleg1", "pelvis", BP(1140, 530, 18), BP(1148, 628, 25)); add("hleg2", "hleg1", BP(1148, 628, 25), BP(1205, 648, 25)); add("hleg3", "hleg2", BP(1205, 648, 25), BP(1196, 708, 26)); add("hfoot", "hleg3", BP(1196, 708, 26), P(368.5, 722, 27)); add("htoes", "hfoot", P(368.5, 722, 27), P(348, 724, 27))
    for q, ax, gz, f, l0_ in (("f", 203, 727, 1., 27.5), ("h", 380, 726, geo.HFOOT, 27))[0 if geo.ARMS else 1:]:      # every toe: two joints and its claw, under the bone that lifts the whole foot
        at = lambda s_, l_, z: P(ax - s_ * f, gz - z * f, l0_ + l_ * f)
        for i in range(4):
            L = fg.toe_line(i); J_ = [at(*map(float, L(t)), z) for t, z in zip(fg.JOINT, (5.6, 4.8, 6.0))] + [at(*map(float, L(1 + 11 / fg.TOES[i][3])), 1.)]
            for j, c in enumerate("abc"): add(f"{q}toes{i}{c}", f"{q}toes{i}{chr(ord(c) - 1)}" if j else f"{q}toes", J_[j], J_[j + 1])
        r_ = math.radians(fg.THUMB[2]); J_ = [at(fg.THUMB[0] + math.cos(r_) * t, fg.THUMB[1] + math.sin(r_) * t, z) for t, z in ((5, 12.3), (15, 9.), (23, 3.5))]; add(f"{q}toes9a", f"{q}foot", J_[0], J_[1]); add(f"{q}toes9c", f"{q}toes9a", J_[1], J_[2])
    add("brow", "head", hw(655, 182, 58), hw(590, 196, 46)); add("lip", "head", hw(578, 262, 42), hw(528, 284, 32)); add("nose", "head", hw(532, 258, 14), hw(512, 260, 24))
    add("ear", "head", hw(664, 192, 71), hw(786, 119, 118)); add("eye", "head", hw(*hg.E_C), hw(*(hg.E_C + hg.E_N * hg.EYE))); add("lid", "head", hw(*hg.E_C), hw(*(hg.E_C + hg.E_V * hg.EYE)))
# ---- chains for the soft parts: hair groups measured in hairgeo.py, whiskers along their own middle line
ce = np.empty(len(me.vertices) * 3, "f"); me.attributes["center"].data.foreach_get("vector", ce); ce = ce.reshape(-1, 3); part = np.empty(len(me.vertices), "i"); me.attributes["part"].data.foreach_get("value", part); names = json.loads(o["parts"]); CH = {}
on = lambda n: "jaw" if n == "beard" else "tail7" if n.startswith("tuft") else ("neck3", "neck2", "neck1", "chest")[int(n[2])] if n.startswith("nk") else "head"
def chain(n, pts, parent):
    CH[n] = [f"{n}_{i + 1}" for i in range(len(pts) - 1)]
    for i, b in enumerate(CH[n]): B.append((b, CH[n][i - 1] if i else parent, V(pts[i]), V(pts[i + 1])))
for n, pts in json.loads(o["chains"]).items(): chain(n, pts, on(n))
for s in "LR": q = ce[part == names.index("whisker." + s)][::6]; WJ = [0, 7, 15, 24, 33, len(q) - 1]; chain("whisk" + s, q[WJ].tolist(), "head")
ad = bpy.data.armatures.new("PearlDragonRig"); rig = bpy.data.objects.new("PearlDragonRig", ad); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
for n, p, a, b in B: e = ad.edit_bones.new(n); e.head, e.tail = a, b; e.parent = ad.edit_bones[p] if p else None; e.use_deform = n != "root"
bpy.ops.object.mode_set(mode="OBJECT"); ad.display_type = "STICK"; rig.show_in_front = True
# ---- weights: nearest bones among those allowed for each part; whole rings move together
N = len(me.vertices); seg = {n: (np.array(a), np.array(b)) for n, _, a, b in B}; order = [b[0] for b in B]; WG = np.zeros((N, len(order)))
co = np.empty(N * 3, "f"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
trunk = ["pelvis", "spine", "chest", "neck1", "neck2", "neck3"] + [f"tail{i}" for i in range(1, 8)]
def allowed(n):
    b, _, s = n.partition("."); f = lambda *a: [x + "." + s for x in a]
    if b in ("ear", "eye"): return f(b)
    if b.startswith("lid"): return f("lid") if b == "lidup" else ["head"]
    if b in ("skull", "jaw") or b.startswith(("spike", "antler", "fang", "jfang", "palate", "mfloor", "cheek", "throat", "tongue", "beard")): return ["head"]
    if b == "whisker": return CH["whisk" + s]
    if b == "arm": return ["chest"] + f("wing1", "wing2", "wing3")
    if b == "membrane": return ["chest"] + f("wing1", "wing2")
    if b.startswith("wclaw"): return f("wing3" if b.endswith("2") else "wing2")
    if b.startswith("feaS"): return f("wing1", "wing2")
    if b == "fleg": return ["chest"] + f("farm1", "farm2", "ffoot")
    if b == "elbowfin" or b.startswith("spurfleg"): return f("farm2")
    if b.startswith("spurhleg"): return f("hleg3")
    if b == "hleg": return ["pelvis"] + f("hleg1", "hleg2", "hleg3", "hfoot")
    if b[1:4] == "toe":
        q, t = b[0], b[4:]
        if t == "palm": return f(q + "foot")
        if t[0] == "w": return f(q + "foot", f"{q}toes{t[1]}a", f"{q}toes{int(t[1]) + 1}a")
        return f(f"{q}toes{t[0]}c") if t[1:] else f(q + "foot", *[f"{q}toes{t[0]}{c}" for c in ("a" if t[0] == "9" else "ab")])
    return trunk
LOCK = json.loads(o["locks"])
for k, n in enumerate(names):
    i = np.flatnonzero(part == k)
    if not len(i) or n in LOCK: continue
    if n.startswith("feaP"):      # a flight feather and the coverts on it: shared by the two nearest fan columns; the outer part bends
        b_, s_ = n.split("."); row_ = b_.rstrip("0123456789"); q = int(b_[len(row_):]) / max(int(z[len(row_):].split(".")[0]) for z in names if z.startswith(row_) and z[len(row_):].split(".")[0].isdigit()) * 4; c0 = min(int(q), 3); far = np.linalg.norm(ce[i] - ce[i[0]], axis=1); ln = np.linalg.norm(np.subtract(*seg[f"fan{c0}.{s_}"])); t = np.clip((far / ln - .55) / .9, 0, 1); t = t * t * (3 - 2 * t)
        for c, x in ((c0, 1 - (q - c0)), (c0 + 1, q - c0)): WG[i, order.index(f"fan{c}.{s_}")] = x * (1 - t); WG[i, order.index(f"fan{c}t.{s_}")] = x * t
        continue
    al = allowed(n); p = ce[i]; d = []
    for b in al: a, e = seg[b]; t = np.clip((p - a) @ (e - a) / ((e - a) @ (e - a)), 0, 1); q = np.linalg.norm(p - a - t[:, None] * (e - a), axis=1); d.append(np.maximum(q, .02) * (1.9 if b == "chest" and n.startswith(("arm", "membrane", "fleg")) or b == "pelvis" and n.startswith("hleg") else 1))
    W = np.array(d).T ** (-3.5 if n.startswith(("body", "fin")) else -5.); WG[np.ix_(i, [order.index(b) for b in al])] = W / W.sum(1, keepdims=True)
    if n.startswith("arm"): a, e = seg["wing1" + n[3:]]; t = np.clip(((p - a) @ (e - a) / np.linalg.norm(e - a) + .05) / .45, 0, 1); t = t * t * (3 - 2 * t); WG[i] *= t[:, None]; WG[i, order.index("chest")] += 1 - t      # the shoulder end stays in the body, the arm bends out of it
jv = np.empty(N, "f"); me.attributes["jaw"].data.foreach_get("value", jv); f = np.clip(jv, 0, 1); jv = jv > -.5   # head parts carry their own jaw pull
WG[jv] = 0; WG[jv, order.index("jaw")] = f[jv]; WG[jv, order.index("head")] = 1 - f[jv]; me.attributes.remove(me.attributes["jaw"])
base_ = np.array([n.split(".")[0] for n in names])[part]; skin_ = np.isin(base_, ("skull",)) | np.char.startswith(base_.astype(str), "spike")
for b, c, r_, top in (("brow", (604, 192, 50), 27, .95), ("lip", (532, 278, 32), 24, .85), ("nose", (512, 260, 24), 11, .95)):      # the face: each bone takes the skin round it from the head
    for s in "LR": c_ = np.array(hw(*c)) * (1 if s == "L" else -1, 1, 1); g = top * np.exp(-((co - c_) ** 2).sum(1) / (r_ / 360) ** 2) * skin_ * (co[:, 0] * (1 if s == "L" else -1) > -1e-4) * (1 if b != "lip" else np.clip((hw(0, 262, 0).z + .02 - co[:, 2]) / .03, 0, 1)); g = g * np.clip(np.abs(co[:, 0]) / .02, 0, 1); q = WG[:, order.index("head")] * g; WG[:, order.index(f"{b}.{s}")] += q; WG[:, order.index("head")] -= q
k = part == names.index("body.L"); k |= part == names.index("body.R"); q = WG[:, order.index("chest")] * k * .92 * np.exp(-((co[:, 1] + 1.13) / .33) ** 2); WG[:, order.index("ribs")] = q; WG[:, order.index("chest")] -= q      # the ribs swell when it breathes; same place as the chest otherwise
r4 = np.argsort(-WG, 1)[:, 4:]; np.put_along_axis(WG, r4, 0, 1); WG[WG < .01] = 0; WG /= WG.sum(1, keepdims=True); print("RIG bones", len(order), "most influences", int((WG > 0).sum(1).max()), "unweighted", int((WG.sum(1) < .99).sum()))
# hair: the root moves with the skin under it, then each strand hands over from bone to bone along the chains of its lock
ht = np.empty(N, "f"); me.attributes["ht"].data.foreach_get("value", ht); skin = np.flatnonzero(np.isin(part, [names.index(n) for n in ("body.L", "body.R", "skull.L", "skull.R")])); st_ = lambda x: x * x * (3 - 2 * x)
for s in "LR":      # whiskers bend in one smooth curve, not joint by joint
    i = np.flatnonzero(part == names.index("whisker." + s)); b = np.array([order.index(x) for x in CH["whisk" + s]]); u = np.clip(np.interp(np.arange(len(i)) // 6, WJ, np.arange(6)) - .5, 0, 4); j = np.minimum(u.astype(int), 3); WG[i] = 0; WG[i, b[j]] = 1 - st_(u - j); WG[i, b[j + 1]] = st_(u - j)
for k, n in enumerate(names):
    if n not in LOCK: continue
    ch, jw_, r0 = LOCK[n]; i = np.flatnonzero(part == k); WG[i] = 0; P0 = np.zeros(len(order))
    if jw_ is not None: P0[order.index("jaw")] = jw_; P0[order.index("head")] = 1 - jw_
    else: P0 = WG[skin[np.argmin(((co[skin] - r0) ** 2).sum(1))]].copy(); P0[np.argsort(-P0)[2:]] = 0; P0 /= P0.sum()
    for c, share in ch.items():
        b = [order.index(x) for x in CH[c]]; m = len(b); s = np.clip(ht[i], 0, 1) * m; a = st_(np.clip(s / .6, 0, 1)); WG[i] += share * ((1 - a)[:, None] * P0); u = np.clip(s - .5, 0, m - 1); j = np.minimum(u.astype(int), m - 2); f = st_(u - j)
        np.add.at(WG, (i, np.array(b)[j]), share * a * (1 - f)); np.add.at(WG, (i, np.array(b)[j + 1]), share * a * f)
r4 = np.argsort(-WG, 1)[:, 4:]; np.put_along_axis(WG, r4, 0, 1); WG[WG < .01] = 0; WG /= WG.sum(1, keepdims=True)
for k, n in enumerate(order):
    if n == "root": continue
    g = o.vertex_groups.new(name=n); i = np.flatnonzero(WG[:, k] > 0)
    for v, x in zip(i.tolist(), WG[i, k].tolist()): g.add([v], x, "REPLACE")
o.parent = rig; md = o.modifiers.new("Rig", "ARMATURE"); md.object = rig
# ---- moves: chains that swing on their own (stiffness in rad/s at the root and the tip, damping, air drag, how much their own weight pulls)
SOFT = {"tail": dict(bones=[f"tail{i}" for i in range(1, 8)], stiff=(40, 8.), damp=.5, air=.6, sag=.05, r=(.20, .17, .14, .12, .10, .07, .04), bend=32)}
KIND = {"crown": ((19, 12), .40, 2.2, .4, 38), "man": ((15, 8.), .38, 2.6, .5, 46), "nk": ((14, 7.5), .38, 2.6, .5, 46), "cheek": ((20, 13), .40, 2., .3, 30), "chop": ((20, 13), .40, 2., .3, 30), "beard": ((16, 9), .35, 2., .5, 40), "tuft": ((18, 9.5), .42, 2.6, .4, 34), "whisk": ((13, 6.5), .42, .8, .6, 30)}
for c, b in CH.items(): q = next(v for k, v in KIND.items() if c.startswith(k)); SOFT[c] = dict(bones=b, stiff=q[0], damp=q[1], air=q[2], sag=q[3], r=.012 if c[0] == "w" else .10 if c.startswith("tuft") else .03, bend=q[4], tier=1)
for s in "LR": SOFT["ear" + s] = dict(bones=["ear." + s], stiff=(24, 24), damp=.45, air=.6, sag=.1, bend=30, tier=1)
BUMPS = [("head", (0, -2.35, 1.95), (0, -2.65, 1.83), .15), ("neck3", (0, -1.88, 1.64), (0, -2.05, 1.90), .15), ("neck2", (0, -1.85, 1.34), (0, -1.88, 1.64), .16), ("neck1", (0, -1.60, 1.04), (0, -1.85, 1.34), .20), ("chest", (0, -.95, 1.0), (0, -1.45, .98), .29)]
import motion; motion.run(rig, o, order, {n: p for n, p, *_ in B}, seg, co, WG, SOFT, BUMPS)
def shoulder(side, rounds=24):
    """the wing is modelled spread out but stands folded most of the time, which crumples its root. Smooth the root in the folded pose (Idle, first frame) and carry that shape back to the spread one; it keeps its thickness, and its shading runs into the body"""
    from mathutils.bvhtree import BVHTree
    ix = np.flatnonzero(part == names.index("arm." + side)); loc = {int(v): j for j, v in enumerate(ix)}; F = [[loc[v] for v in p.vertices] for p in me.polygons if p.vertices[0] in loc]; nb = [set() for _ in ix]
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
    nb = [sorted(x) for x in nb]; a, e = seg["wing1." + side]; L = np.linalg.norm(e - a); x = (co[ix] - a) @ (e - a) / L; s = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1)); w = (s((x + .14) / .06) * (1 - s((x - .32) / .30)))[:, None]
    rig.animation_data.action = bpy.data.actions["Idle"]; sc.frame_set(1); K = np.array([np.array(rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted()) for n in order]); M = np.einsum("vb,bij->vij", WG[ix], K); h = lambda q: np.c_[q, np.ones(len(q))]; q = np.einsum("nij,nj->ni", M, h(co[ix]))[:, :3]
    for k in range(rounds * 2): q = q + w * (.55 if k % 2 == 0 else -.50) * (np.array([q[n].mean(0) for n in nb]) - q)
    n_ = np.zeros_like(q)
    for f in F: c = np.cross(q[f[2 % len(f)]] - q[f[0]], q[f[-1]] - q[f[1]]); n_[f] += c
    n_ /= np.linalg.norm(n_, axis=1)[:, None] + 1e-12; old = np.array([v.co[:] for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]); B = BVHTree.FromPolygons(old.tolist(), [p.vertices[:] for p in me.polygons if names[part[p.vertices[0]]].startswith("body")])
    for j, v in enumerate(q):
        c, m, _, _ = B.find_nearest(v.tolist()); t = float(s(1 - max(np.dot(v - np.array(c), np.array(m)), 0) / .07)); n_[j] = n_[j] * (1 - t) + np.array(m) * t
    new = np.einsum("nij,nj->ni", np.linalg.inv(M), h(q))[:, :3]; rn = np.einsum("nji,nj->ni", M[:, :3, :3], n_); rn /= np.linalg.norm(rn, axis=1)[:, None] + 1e-12; print("RIG wing root", side, "smoothed by up to %.3f m" % np.linalg.norm(new - co[ix], axis=1).max()); return ix, new, rn, w[:, 0]
vi = np.empty(len(me.loops), "i"); me.loops.foreach_get("vertex_index", vi); cn = np.empty(len(vi) * 3, "f"); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3); J = [shoulder(s) for s in "LR" if "arm." + s in names]
for ix, new, rn, w in J:
    for i, p in zip(ix.tolist(), new.tolist()): me.vertices[i].co = p
    z = np.full(N, -1); z[ix] = np.arange(len(ix)); on = z[vi] >= 0; k = z[vi][on]; cn[on] = cn[on] * (1 - w[k, None]) + rn[k] * w[k, None]
me.update(); me.normals_split_custom_set((cn / (np.linalg.norm(cn, axis=1)[:, None] + 1e-12)).tolist())
rig.animation_data.action = bpy.data.actions["Idle"]; sc.frame_start, sc.frame_end = 1, int(bpy.data.actions["Idle"].frame_end); sc.frame_set(1); me.attributes.remove(me.attributes["center"]); bpy.ops.wm.save_as_mainfile(filepath=D + "rig.blend")
