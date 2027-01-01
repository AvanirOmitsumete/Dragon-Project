"""Natural pearl skin. Reads base_color, base_normal and sheet.npz (all from tex.py) and the finished shape (tex.blend).
Writes color, normal, orm (green = roughness, blue = metallic), film (red = rainbow strength, green = film thickness, 0..800 nm, blue = light that comes through from behind), glow (eyes only).
The painted scales are told apart once, on the clean sheet; each one becomes its own raised, polished plate. Args: folder"""
import bpy, math, bmesh, sys, os, json, time, zlib, numpy as np
D = sys.argv[-1] + "/"; sys.path.insert(0, D); import geo, headgeo as hg
A = 4096; B = 2048; R = json.load(open(D + "rect.json")); f4 = np.float32; FILM = 400.; t0 = time.time()
st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
v3 = lambda *a: np.array(a, f4); mix = lambda a, b, w: a + (b - a) * w[..., None]
def box(a, r, ax):
    r = int(r); p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge").cumsum(ax, dtype=np.float64); n = a.shape[ax]
    return ((np.take(p, np.arange(2 * r + 1, 2 * r + 1 + n), ax) - np.take(p, np.arange(0, n), ax)) / (2 * r + 1)).astype(f4)
def blur(a, r):
    r = max(1, round(r * .6))
    for _ in range(3): a = box(box(a, r, 0), r, 1)
    return a
def load(n): i = bpy.data.images.load(D + n + ".png"); i.colorspace_settings.name = "Non-Color"; w, h = i.size; p = np.empty(w * h * 4, f4); i.pixels.foreach_get(p); bpy.data.images.remove(i); return (p.reshape(h, w, 4)[::-1, :, :3] * 255 + .5).astype(np.uint8)
def save(n, a): i = bpy.data.images.new(n, a.shape[1], a.shape[0]); i.colorspace_settings.name = "Non-Color"; p = np.ones((*a.shape[:2], 4), f4); p[..., :3] = a[::-1] / f4(255); i.pixels.foreach_set(p.ravel()); i.filepath_raw = D + n + ".png"; i.file_format = "PNG"; i.save(); bpy.data.images.remove(i)
# ---------------------------------------------------------------- where each point of the skin picture sits on the body (kept in bake.npz until the shape changes)
def bake():
    bpy.ops.wm.open_mainfile(filepath=D + "tex.blend"); sc = bpy.context.scene; o = bpy.data.objects["PearlDragon"]; me = o.data
    uv = np.empty(len(me.loops) * 2, f4); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); ls = np.array([p.loop_start for p in me.polygons]); lt = np.array([p.loop_total for p in me.polygons]); c = np.add.reduceat(uv, ls) / lt[:, None]; c[:, 1] = 1 - c[:, 1]
    mi = np.empty(len(ls), int); me.polygons.foreach_get("material_index", mi); flat = mi > 0
    for k in ("feather", "covert", "white", "throat"):
        if k in R: x, y, w, h = R[k]; flat |= (c[:, 0] >= x) & (c[:, 0] <= x + w) & (c[:, 1] >= y) & (c[:, 1] <= y + h)
    pt = np.empty(len(me.vertices), "i"); me.attributes["part"].data.foreach_get("value", pt); nm = json.loads(o["parts"])      # the inner and outer half of a leg share one picture: measure the outer one, the inner one lies hidden in the body at the top
    for i, n in enumerate(nm):
        if n.split(".")[0] in ("fleg", "hleg"): first = int(np.flatnonzero(pt == i)[0]); flat |= np.array([pt[p.vertices[0]] == i and any((v - first) % 20 > 10 for v in p.vertices) for p in me.polygons])
    ar = np.empty(len(ls), f4); me.polygons.foreach_get("area", ar); key = np.array([(~flat).sum(), round(float(ar[~flat].sum()), 3)])
    if os.path.exists(D + "bake.npz"):
        Z = np.load(D + "bake.npz")
        if np.allclose(Z["key"], key): return Z["pos"], Z["nor"]
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.where(flat)[0]], context="FACES"); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new("bake"); m.use_nodes = True; me.materials.clear(); me.materials.append(m); nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; out = N("ShaderNodeOutputMaterial"); em = N("ShaderNodeEmission"); nt.links.new(em.outputs[0], out.inputs[0]); ge = N("ShaderNodeNewGeometry"); ti = N("ShaderNodeTexImage"); nt.nodes.active = ti
    sc.render.engine = "CYCLES"; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
    for x in q.devices: x.use = x.type == "OPTIX"
    sc.cycles.device = "GPU"; sc.cycles.samples = 1; bpy.context.view_layer.objects.active = o; o.select_set(True); r = []
    for s in ("Position", "Normal"): i = bpy.data.images.new("b", B, B, float_buffer=True); i.colorspace_settings.name = "Non-Color"; ti.image = i; nt.links.new(ge.outputs[s], em.inputs[0]); bpy.ops.object.bake(type="EMIT", margin=16, use_clear=True); p = np.empty(B * B * 4, f4); i.pixels.foreach_get(p); bpy.data.images.remove(i); r.append(p.reshape(B, B, 4)[::-1, :, :3].astype(np.float16))
    np.savez(D + "bake.npz", key=key, pos=r[0], nor=r[1]); return r
# ---------------------------------------------------------------- one number for every painted scale
N8 = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
def shift(a, dy, dx, fill): b = np.full_like(a, fill); H, W = a.shape; b[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = a[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]; return b
def dist(mask, n=6):
    """distance to the nearest marked pixel, by jump flooding"""
    H, W = mask.shape; yy, xx = np.mgrid[:H, :W].astype(f4); by = np.where(mask, yy, 1e6).astype(f4); bx = np.where(mask, xx, 1e6).astype(f4); bd = (by - yy) ** 2 + (bx - xx) ** 2
    for k in [2 ** i for i in range(n, -1, -1)] + [1]:
        for dy, dx in N8:
            cy, cx = shift(by, dy * k, dx * k, 1e6), shift(bx, dy * k, dx * k, 1e6); d = (cy - yy) ** 2 + (cx - xx) ** 2; m = d < bd; bd[m] = d[m]; by[m] = cy[m]; bx[m] = cx[m]
    return np.sqrt(bd)
def climb(F):
    """every pixel walks uphill to its peak"""
    H, W = F.shape; best = F.copy(); idx = np.arange(H * W, dtype=np.int64).reshape(H, W); to = idx.copy()
    for dy, dx in N8: g = shift(F, dy, dx, -1e9); m = g > best; best[m] = g[m]; to[m] = shift(idx, dy, dx, 0)[m]
    to = to.ravel()
    while True:
        n = to[to]
        if (n == to).all(): return to.reshape(H, W)
        to = n
def merge(F, lab, keep):
    """joins neighbours when the dip between them is shallow"""
    u, l = np.unique(lab, return_inverse=True); l = l.reshape(F.shape); pk = F.ravel()[u].copy(); E = {}; par = list(range(len(u)))
    for a, b, fa, fb in ((l[:, 1:], l[:, :-1], F[:, 1:], F[:, :-1]), (l[1:], l[:-1], F[1:], F[:-1])):
        m = a != b; s = np.minimum(fa[m], fb[m]); k = np.minimum(a[m], b[m]).astype(np.int64) * len(u) + np.maximum(a[m], b[m]); o = np.lexsort((-s, k)); k, s = k[o], s[o]; f = np.r_[True, k[1:] != k[:-1]]
        for kk, ss in zip(k[f].tolist(), s[f].tolist()): E[kk] = max(E.get(kk, -1e9), ss)
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for kk, ss in sorted(E.items(), key=lambda t: -t[1]):
        a, b = find(kk // len(u)), find(kk % len(u))
        if a != b:
            if pk[a] < pk[b]: a, b = b, a
            if ss > keep * pk[b]: par[b] = a
    r = np.array([find(i) for i in range(len(u))]); return np.unique(r[l], return_inverse=True)[1].reshape(F.shape)
def gapfield(L, k=1.):
    """high inside a scale, low on the dark lines; k = scale size against the sheet"""
    f = blur(L, 2.5 * k); d = f - blur(f, 18 * k); n = d / (np.sqrt(blur(d * d, 70 * k)) + .006); F = np.minimum(dist(blur(st(-n, .35, 1.6), 4 * k) > .45), 60 * k); F = blur(F, 7 * k) / k + 1.5 * blur(n, 7 * k); return F - F.min() + .01
UNIT = json.load(open(D + "unit.json", encoding="utf8")) if os.path.exists(D + "unit.json") else None      # one scale measured from the reference with tools/unit.py; without it the starter's own shield is used
LIFT, KEEL, DOME, RIM, DX, KX, KY, NX, VARY = .20, .33, 0., .022, 55, 1.13, 1.07, 40, 1.
BIG = UNIT.get("big", 1.) if UNIT else 1.      # how much larger the scales are laid on the body than the starter's
if UNIT:
    OL_, r_, l_ = np.array(UNIT["outline"], float), UNIT["relief"], UNIT["layout"]; i_ = int(OL_[:, 1].argmax()); tw, ww = OL_[i_]; half = 1 - tw; DX = round(104 * l_["along"] / (l_["across"] * 2 * ww)); KX, KY = half / l_["along"], 1 / l_["across"]; NX = 2 * round(1100 / DX); VARY = UNIT.get("vary", [.06])[0] / .06
    LIFT, KEEL, DOME, RIM = (2 * r_.get("lift", .05) + .1, r_.get("keel", 0) / half + .05, r_.get("dome", 0) / half, r_.get("rim", 0) / half); assert 25 <= DX <= 160, "the scale in unit.json is too long or too flat for a skin of scales"
    print("TEX one scale from unit.json: rows", DX, "px apart, lift %.2f ridge %.2f bulge %.2f rim %.3f" % (LIFT, KEEL, DOME, RIM))
def front(a):
    """half width of a scale toward its tip: a shield with gently curved sides, or the outline measured in unit.json"""
    return np.maximum(1 - np.maximum(a, 0) ** 1.28, 0) ** .86 if not UNIT else np.interp(tw + np.clip(a, 0, 1) * half, OL_[:, 0], OL_[:, 1] / ww)
def sheet():
    """one endless sheet of overlapping shields, tips toward the tail: staggered rows, every scale a little off in place, size and lean. Returns number, distance to the border (px), and middle x, y, length, half width"""
    rs = np.random.RandomState(11); nx, ny, dx, ry = NX, 14, DX, 52; W, H = nx * dx, ny * 2 * ry; wave = lambda n, q: sum(a * np.sin(2 * math.pi * (f * np.arange(n) / n + p)) for a, f, p in zip((.5, .35, .25), (1, 2, 3), rs.rand(3) + q)); S = []; wx, wy = wave(nx, 0), wave(ny, .3)
    for i in range(nx):
        for j in range(ny): S.append(((i + .10 * rs.normal() + .22 * wx[i]) * dx, (2 * j + i % 2 + .085 * rs.normal() + .14 * wy[j]) * ry, dx * KX * rs.uniform(1 - .07 * VARY, 1 + .10 * VARY), ry * KY * rs.uniform(1 - .05 * VARY, 1 + .07 * VARY), rs.normal(0, .07)))
    S = np.array(S, f4); ID = np.full((H, W), -1, np.int16); J = [(cx + u, cy + v, rx, r_, ln, k) for k, (cx, cy, rx, r_, ln) in enumerate(S) for u in (-W, 0, W) for v in (-H, 0, H)]
    for cx, cy, rx, r_, ln, k in sorted(J, key=lambda j: -j[0]):      # the scale in front lies on top of the one behind it
        x0, x1, y0, y1 = max(int(cx - 1.5 * rx), 0), min(int(cx + rx) + 2, W), max(int(cy - 1.3 * r_), 0), min(int(cy + 1.3 * r_) + 2, H)
        if x1 <= x0 or y1 <= y0: continue
        a = (np.arange(x0, x1)[None] - cx) / rx; b_ = np.abs(np.arange(y0, y1)[:, None] - cy - ln * r_ * np.maximum(a, 0)) / r_; ID[y0:y1, x0:x1][b_ < front(a) * np.minimum(1, 1.9 + a)] = k
    hole = ID < 0; print("TEX scales on the sheet", len(S), "uncovered", round(100 * hole.mean(), 2), "%")
    while (ID < 0).any():
        for dy, dx_ in N8: g = np.roll(ID, (dy, dx_), (0, 1)); m_ = ID < 0; ID[m_] = g[m_]
    e = (ID != np.roll(ID, 1, 1)) | (ID != np.roll(ID, 1, 0)); q = 40; return ID, np.minimum(dist(np.pad(e, q, mode="wrap"), 5)[q:-q, q:-q], 40).astype(np.float16), S
POS, NOR = bake(); Z = np.load(D + "sheet.npz"); PX = float(Z["px"]); ID, DB, SEED = sheet(); NS = len(SEED); HP, WP = ID.shape; rnd = np.random.RandomState(5).rand(9973, 4).astype(f4)
CI, NI = load("base_color"), load("base_normal"); ONLY = [k for k in os.environ.get("ONLY", "").split(",") if k]      # ONLY=skin,lid repaints just those pages
if ONLY: CO, NO, OR, FI, EM = (load(n) for n in ("color", "normal", "orm", "film", "glow"))
else: CO, NO, OR, FI, EM = CI.copy(), NI.copy(), np.zeros((A, A, 3), np.uint8) + np.uint8((255, 150, 0)), np.zeros((A, A, 3), np.uint8), np.zeros((A // 2, A // 2, 3), np.uint8)
pad = 12; rs = np.random.RandomState(4); print("TEX real: ready", round(time.time() - t0), "s")
def noise(P, f, seed=0, oct=3):
    """soft 3D noise, about -1..1, at the same place on the body in every page"""
    s = 0; amp = 1.; tot = 0
    for k in range(oct):
        q = P * f * 2 ** k + 31.7 * (seed + k); i = np.floor(q); t = (q - i).astype(f4); i = i.astype(np.int64); t = t * t * (3 - 2 * t); v = 0
        for a in (0, 1):
            for b in (0, 1):
                for c_ in (0, 1): h = np.sin((i[..., 0] + a) * 127.1 + (i[..., 1] + b) * 311.7 + (i[..., 2] + c_) * 74.7) * 43758.5453; v = v + (h - np.floor(h)).astype(f4) * (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c_ else 1 - t[..., 2])
        s = s + amp * (v * 2 - 1); tot += amp; amp *= .55
    return (s / tot * 1.6).astype(f4)
# ---------------------------------------------------------------- the plates: shape, order and gaps
def shields(U, V, s, off=0, kk=1., ahead=0):
    """scales of the sheet at these sheet points; s = metres along, kk = how many times smaller. Returns number, along, across -1..1, edge 0..1, gap 0..1, height (m), size"""
    kk = kk / BIG; U = np.broadcast_to(U, V.shape); ds = np.maximum(np.gradient(s), 1e-7); mu = (ds / np.maximum(np.gradient(U[0]), 1e-6))[None] / kk; U = (U + ahead / (mu * kk)) * kk; V = V * kk + 260 * (kk != 1 / BIG); x, y = np.mod(U, WP), np.mod(V, HP); iy, ix = np.minimum(y.astype(int), HP - 1), np.minimum(x.astype(int), WP - 1); k = ID[iy, ix].astype(int); cx, cy, rx, ry, ln = SEED[k].reshape(*k.shape, 5).transpose(2, 0, 1); a = (x - cx + WP / 2) % WP - WP / 2; b = (y - cy + HP / 2) % HP - HP / 2
    n = k + NS * (np.round((U - a - cx) / WP).astype(int) + 60 * np.round((V - b - cy) / HP).astype(int)) + off; a = a / rx; b = b / ry - ln * np.maximum(a, 0); d = DB[iy, ix].astype(f4); w = front(a); q = np.abs(b); e = 1 - np.clip(d / 26, 0, 1); sz = rx * mu
    tip = st(a, -.25, .9); rim = np.exp(-((d - 3.9) / 1.8) ** 2); keel = -np.sqrt(b * b + .0035) * (KEEL + .10 * (1 - tip) * (not UNIT)) - DOME * b * b; h = sz * ((.62 if UNIT else 1) * LIFT * a + keel + RIM * rim - .030 * np.exp(-d / 1.8)); return dict(n=n, a=a, b=b, e=e, gap=np.exp(-d / 1.15), h=h, sz=sz * np.ones_like(d), rim=rim, face=np.tanh(b * 7))
def plates(s, al, wide, pitch, chev, g, off, k=1., ahead=0):
    """broad belly or shin plates: al = degrees from the middle line, wide = where they end, pitch = length (m), chev = how far the middle points back"""
    Q = np.r_[0, np.cumsum(np.diff(s) / pitch[1:])][None] + ahead / pitch[None] + chev * (al / wide) ** 1.35; i = np.floor(Q); f = Q - i; b = al / wide; end = 1 - .13 * np.abs(2 * f - 1) ** 3 - .05 * rnd[(i * 7 + 11).astype(int) % 9973, 0]; q = np.broadcast_to(pitch[None], Q.shape); side = (end - b) * np.radians(wide) * g[None] / 3.1416
    e = np.maximum(f ** 1.0, 0); rim = np.maximum(st(f, .80, 1.), st(-side, -.018, 0)); gap = np.exp(-f * q / .0034); h = k * q * (.20 * f - .11 * rim ** 2 - .05 * b ** 2) + .010 * k * (b < end) ; return dict(n=(i + off).astype(int), a=2 * f - 1, b=b, e=np.maximum(e, rim * .98), gap=gap * (1 - rim * (f > .5)), h=h.astype(f4), sz=q * .6, rim=np.exp(-((1 - f) * q / .006 - 1.6) ** 2), face=0 * f), b < end, np.maximum(-side, 0)
def over(A_, B_, m): return {k: np.where(m, B_[k], A_[k]) for k in A_}
def pebbles(P, size, seed):
    """small rounded uneven scales for the face: cells round scattered points in space, cut by the skin. Returns their number and the distance to the border (0 .. about 1)"""
    q = P / size; b = np.floor(q).astype(np.int32); f1 = np.full(q.shape[:2], 9., f4); f2 = f1.copy(); n = np.zeros(q.shape[:2], np.int64)
    for i in range(27):
        c = b + np.array((i % 3 - 1, i // 3 % 3 - 1, i // 9 - 1), np.int32); h = (c[..., 0] * 73856093 ^ c[..., 1] * 19349663 ^ c[..., 2] * 83492791 ^ seed * 2654435) & 0x7fffffff; d = sum((c[..., a] + .5 + .84 * (((h >> s_) % 1021) / f4(1021) - .5) - q[..., a]) ** 2 for a, s_ in ((0, 0), (1, 8), (2, 16))).astype(f4); m = d < f1; f2 = np.where(m, f1, np.minimum(f2, d)); f1 = np.where(m, d, f1); n[m] = h[m]
    return n, np.sqrt(f2) - np.sqrt(f1)
def tree(parts):
    from mathutils.bvhtree import BVHTree; o = bpy.data.objects["PearlDragon"]; me = o.data; nm = json.loads(o["parts"]); pt = np.empty(len(me.vertices), "i"); me.attributes["part"].data.foreach_get("value", pt); return BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons if nm[pt[p.vertices[0]]].split(".")[0] in parts and p.center.x > 0])
LIMBS, TRUNK = ("fleg", "hleg", "arm"), ("body",); TREE = {p: tree(p) for p in (LIMBS, TRUNK)}
def near(P, parts):
    """distance (m) of every point of a page to the other body parts, up to .2"""
    from mathutils import Vector as V; T = TREE[parts]; Q = P[::2, ::2] * (1, 1, 1); Q[..., 0] = np.abs(Q[..., 0]); d = np.full(Q.shape[:2], .2, f4)
    for i, j in zip(*np.nonzero(np.isfinite(Q).all(-1))): d[i, j] = T.find_nearest(V(Q[i, j].tolist()), .2)[3] or .2
    return d
def granules(P, S_, parts, small):
    """where a limb leaves the body the scales shrink step by step and end in small round ones in the fold; each step keeps whole scales, and the small round ones sit in space, so both sides match"""
    H, W = S_["n"].shape; up = lambda z, k=2: blur(z[np.ix_(np.minimum(np.arange(H) // k, len(z) - 1), np.minimum(np.arange(W) // k, z.shape[1] - 1))], .75 * k); mean = lambda n, z: (lambda q: (np.bincount(q, z.ravel()) / np.bincount(q))[q].reshape(H, W))(np.unique(n, return_inverse=True)[1].ravel()); d = up(near(P, parts), 4)
    P3 = np.dstack([up(P[..., i]) for i in range(3)])
    near_ = 1. if parts == LIMBS else .72      # the limbs keep their large scales nearer to the body
    for j, (kk, r) in enumerate(((1.5, .125 * near_), (2.4, .070 * near_), (3.8, .028 * near_))):
        G = small(kk, (20 + j) * 10 ** 6); G["wide"] = 0; free = (S_["n"] < 8 * 10 ** 6) | (S_["n"] >= 2 * 10 ** 7); big_in = mean(S_["n"], d) >= r; new_in = mean(G["n"], d) < r + .9 * G["sz"]
        on = np.where(big_in & new_in, G["a"] > S_["a"], ~big_in)      # both sizes reach here: the one whose tip is nearer lies on top, as in a row of roof tiles, so no scale is cut in half
        for A_, mine in ((S_["n"], ~on), (G["n"], on)):      # hardly anything left of a scale: the other size covers it
            _, q = np.unique(A_, return_inverse=True); q = q.ravel(); share = np.bincount(q, mine.ravel()) / np.bincount(q); on = np.where(mine & (share[q].reshape(H, W) < .30), ~mine if A_ is G["n"] else True, on)
        on = on & free; S_ = over(S_, {**G, **{k: 0 * G["h"] for k in S_ if k not in G}}, on)
    n1, e1 = pebbles(P3, .0085, 11); n2, e2 = pebbles(P3, .0125, 12); fine = mean(n1, d) < .007; n, e, z = np.where(fine, n1, n2 + 2 ** 32), np.where(fine, e1, e2), np.where(fine, .0085, .0125).astype(f4); on = (mean(n, d) < .0045) & ((S_["n"] < 8 * 10 ** 6) | (S_["n"] >= 2 * 10 ** 7))      # never across the broad belly plates
    G = dict(S_, n=n + 10 ** 10, a=0 * e, b=0 * e, e=.9 * (1 - np.clip(e / .8, 0, 1)), gap=.45 * (1 - st(e, .03, .20)), h=z * .15 * (1 - (1 - np.clip(e / .5, 0, 1)) ** 2), sz=z, rim=0 * e, face=0 * e); S_ = over(S_, G, on)
    n = S_["n"]; cut = np.zeros(n.shape, f4)
    for ax in (0, 1): c_ = np.diff(n, axis=ax) != 0; cut[tuple(slice(0, -1) if i == ax else slice(None) for i in (0, 1))] += c_; cut[tuple(slice(1, None) if i == ax else slice(None) for i in (0, 1))] += c_
    S_["gap"] = np.maximum(S_["gap"], .8 * np.clip(blur(np.minimum(cut, 1), .7) * 1.3, 0, 1)); return S_      # the same thin seam where two sizes meet
def slant(P, s, H, W):
    """the rings of the body do not stand square to its length; returns how far (m) each point of the page sits ahead of the point on the belly line in the same column, and that slope per pixel"""
    f = lambda a, n: blur(np.where(np.isfinite(a), a, 0), n); Tu, Tv = (np.dstack([f(g, 6) for g in np.moveaxis(np.gradient(P, axis=a), -1, 0)]) for a in (1, 0)); k = (Tu * Tv).sum(-1) / np.maximum((Tu * Tu).sum(-1), 1e-9); k = blur(np.clip(k, -3, 3), 12); k = k[np.ix_(np.minimum(np.arange(H) // 2, len(k) - 1), np.minimum(np.arange(W) // 2, k.shape[1] - 1))]; k = blur(k, 3); m = k * np.gradient(s)[None]; c = np.cumsum(m, 0); return (c - c[-1:]).astype(f4), k
def scaly(k, c, P, nz):
    """number, height and gap of every scale on a page, in true metres"""
    H, W = c.shape[:2]; rows = (np.arange(H) + .5) / H * 180.
    if k == "spine":
        s, g, v1 = Z["tail_s"], Z["tail_g"], Z["front_v"] / 1.75; X = np.arange(W); S_ = None; U_ = []; ah, sl_ = slant(P, s, H, W)
        for j, (kk, x1) in enumerate(((2.25, 900), (1.95, 1060), (1.66, 1230), (1.38, 9999))):      # smaller scales on the neck, larger ones toward the tail, whole scales where they meet
            u = np.r_[0, np.cumsum(np.diff(s) / np.maximum(g / (.5 * kk) , .16)[1:])] * PX; q = shields(u, v1 * kk, s, 10 ** 6 * j, 1., ah); U_.append((u, v1 * kk))
            if S_ is None: S_ = q
            else: S_ = over(q, S_, hold)
            if x1 < 9000: _, inv = np.unique(S_["n"], return_inverse=True); inv = inv.reshape(H, W); m = np.bincount(inv.ravel(), np.broadcast_to(X, (H, W)).ravel()) / np.bincount(inv.ravel()); hold = m[inv] < x1
        sb = Z["spine_belly"] / 100; al = 180 - rows[:, None]; pl, m, out = plates(sb, al, 50., np.clip(.17 * g, .028, .15), .62, g, 8 * 10 ** 6, 1., ah); S_["gap"] = np.maximum(S_["gap"], np.exp(-out / .006) * ~m); S_ = over(S_, pl, m); u, v_ = U_[-1]; small = lambda kk, off: shields(u, v_, s, off, kk, ah)
    else:
        s, g = Z[k + "_s"], Z[k + "_g"]; S_ = shields(Z[k + "_u"], Z[k + "_v"], s); small = lambda kk, off: shields(Z[k + "_u"], Z[k + "_v"], s, off, kk)
        if k in ("fleg", "hleg"):
            t = np.linspace(0, 1, W); t0_ = .66 if k == "fleg" else .76; on = rnd[np.arange(W) // 7 % 9973, 1] * 0; pl, m, out = plates(s, rows[:, None], 44., np.clip(.22 * g, .030, .062), .50, g, 8 * 10 ** 6, .8); i = pl["n"]; first = np.searchsorted(t, t0_); m = m & (i > i[0, first]) ; S_["gap"] = np.maximum(S_["gap"], np.exp(-out / .005) * ~m * (t > t0_ + .02)); S_ = over(S_, pl, m)
    dy = (np.pi * 0 + g / H)[None]; ds = np.gradient(s)[None]
    S_ = granules(P, S_, LIMBS if k == "spine" else TRUNK, small)
    return S_, ds, dy, (sl_ if k == "spine" else 0)
SCALY = ("spine", "fleg", "hleg", "arm"); PAINT = ("skin", "lid"); RAIN = {"spine": 1, "fleg": 1, "hleg": 1, "arm": 1, "skin": .7, "palm": .55, "toe": .55, "horn": 1., "spike": .16, "claw": .30, "feather": .42, "covert": .46, "membrane": .22, "fin": .45, "white": .5, "lid": .06}      # how strongly each part shines in rainbow colours
THRU = {"feather": .46, "covert": .28, "membrane": .40, "fin": .60, "ear": .30, "claw": .40, "spike": .16, "horn": .38}      # how much light comes through from behind
WET = {"palate": .22, "mfloor": .20, "cheek": .22, "tongue": .24, "throat": .3}
hexa = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], f4); PEARL, ICE, GLOW = (hexa(h) for h in ("F3F2EE", "C7D5E0", "E8D5B5")); SEAM = v3(.70, .655, .665)      # the owner's colours; seams thin and light, mist gray with a little rose as in the scale close-up, never brown
def finish(C, S_, r, big, mid, fine, nz, vary=1.):
    """colour, roughness, metal and film of pearl plates; C = painted colour (only its light and dark is used), r = four random numbers per plate, vary = how far neighbours differ in film thickness"""
    e, gap, a = S_["e"], S_["gap"], S_["a"]; L = C.mean(-1); L = (np.clip(L / np.median(L), .7, 1.25) ** .22)[..., None]; C = PEARL * L * (1 + .05 * (r[..., 0] - .6) + .02 * big + .015 * mid)[..., None]
    cool = np.clip(.55 * st(nz + .25 * big, .15, .95) + .30 * st(mid + r[..., 1] - .5, .2, 1.1), 0, .75); C = mix(C, ICE * L, cool); C = mix(C, GLOW * 1.04 * L, .22 * st(big + .7 * (r[..., 3] - .5), .05, .9) * (1 - cool)); b_ = np.abs(S_.get("b", a)); side = S_.get("face", 0) * (1 - S_.get("wide", 0)); C = mix(C, ICE * .97 * L, (.42 * st(side, .2, .95) + .10 * st(-side, .2, .95)) * st(b_, .06, .45) * np.ones_like(e)); C = mix(C, np.minimum(PEARL * 1.03, 1) * L, .55 * (1 - st(b_, .03, .16)) * (1 - S_.get("wide", 0)) * (e < .9)); C = mix(C, GLOW * 1.03 * L, .50 * S_.get("rim", 0) * (1 - gap) * st(a, -.3, .5))      # ridge pearl white, the lower facet ice, the free edge champagne
    C = mix(C, SEAM * L, .88 * gap)
    ro = .215 + .05 * (r[..., 1] - .4) + .02 * mid + .012 * fine; ro = ro + (.72 - ro) * gap; me = .05 * (1 - gap); T = 228 + 26 * big + 74 * vary * (r[..., 2] - .5) + 20 * S_.get("face", 0) * vary + 34 * vary * (e - .4) + 44 * mid + 16 * fine; wide = S_.get("wide", 0); T = T + wide * (14 * np.sin(2.6 * S_["b"] + 2.2 * big + 6 * r[..., 0])) if np.ndim(wide) else T; return C, ro + .05 * wide, me, np.clip(T, 118, 300)
def page(k):
    x, y, w, h = R[k]; rs = np.random.RandomState(zlib.crc32(k.encode())); x, y, w, h = (round(z * A) for z in (x, y, w, h)); c = CI[y:y + h, x:x + w].astype(f4) / 255; n = NI[y:y + h, x:x + w].astype(f4) / 127.5 - 1; H, W = h, w; lum = c.mean(-1); u = np.linspace(0, 1, W, dtype=f4)[None] * np.ones((H, 1), f4); v = np.linspace(0, 1, H, dtype=f4)[:, None] * np.ones((1, W), f4); grain = blur(rs.randn(H, W).astype(f4), 1.2); grain /= grain.std() + 1e-6; T = np.zeros((H, W), f4); me = np.zeros((H, W), f4); see = np.ones((H, W), f4)
    up = lambda Z_: Z_[np.ix_((np.arange(H) + y) // 2, (np.arange(W) + x) // 2)]; lo = lambda Z_: Z_[y // 2:(y + H + 1) // 2 + 1, x // 2:(x + W + 1) // 2 + 1].astype(f4); big_ = lambda Z_: blur(Z_[np.ix_((np.arange(H) + y) // 2 - y // 2, (np.arange(W) + x) // 2 - x // 2)], 2)
    if k in SCALY + PAINT:
        P = lo(POS); P[..., 0] = abs(P[..., 0]); z = big_(P[..., 2]); nz = big_(blur(lo(NOR)[..., 2], 3)); big, mid, fine = big_(noise(P, 1.5, 1)), big_(noise(P, 6, 5, 2)), big_(noise(P, 34, 9, 2))
    if k in SCALY:
        S_, ds, dy, sl_ = scaly(k, c, P, nz); _, inv = np.unique(S_["n"], return_inverse=True); inv = inv.reshape(H, W); cnt = np.bincount(inv.ravel()); tint = np.stack([np.bincount(inv.ravel(), c[..., i].ravel()) / cnt for i in range(3)], -1).astype(f4)[inv]; r = rnd[(inv * 37 + 5) % 9973]; r = np.where((S_["n"] >= 10 ** 10)[..., None], .5 + .4 * (r - .5), r); S_["wide"] = ((S_["n"] >= 8 * 10 ** 6) & (S_["n"] < 10 ** 10)).astype(f4)
        b1 = np.abs(S_["b"]); face = (S_["n"] < 8 * 10 ** 6) | ((S_["n"] >= 2 * 10 ** 7) & (S_["n"] < 10 ** 10)); rho = np.hypot(S_["a"] + .15 + .05 * mid, b1 - 1.02); grow = np.sin(rho * 34 + 2.5 * mid + 5 * r[..., 0]) * face * st(.95 - S_["e"], 0, .25) * st(b1, .10, .30) * st(S_["sz"], .018, .045) * (.35 + .65 * st(big_(noise(P, 11, 15, 2)) + r[..., 3] - .5, -.3, .5))      # fine growth lines round the shoulder of each scale
        C, ro, me, T = finish(tint + (blur(lum, 5) - blur(lum, 30))[..., None] * .25, S_, r, big, mid, fine, nz); nac = 1.25 * big_(noise(P, 5.5, 21, 2)) + .55 * r[..., 1] + .22 * np.sign(S_["b"]) * np.minimum(b1 * 5, 1) * face + .10 * grow; see_ = (1 - S_["gap"]) * (1 - .75 * S_["rim"] * face) * (.45 + .55 * st(b1, .05, .3)) * (1 - .72 * S_["wide"])
        for c_, h_ in (((.995, .945, .83), 0), ((.985, .87, .915), .22), ((.865, .85, .975), .45), ((.80, .92, .955), .70)): C = mix(C, C * v3(*c_), .62 * see_ * st(np.cos(2 * math.pi * (nac - h_)), .30, 1.))      # mother-of-pearl: butter, rose, lilac and aqua run through every scale
        C = C * (1 + .028 * grow)[..., None]; C = mix(C, np.minimum(PEARL * 1.02, 1) * .6 + GLOW * .4, .42 * S_["wide"] * (1 - S_["gap"]) * st(S_["a"], -.9, .9)); T = np.clip(T + 16 * np.sin(2 * math.pi * nac) * (1 - S_["gap"]) * (1 - S_["wide"]), 118, 300)
        ht = S_["h"] + S_["sz"] * (.0052 * grow + .007 * fine + .0032 * np.sin(S_["e"] * 17 + 5 * mid + 2 * fine) * (1 - S_["gap"])); gy, gx = np.gradient(blur(ht.astype(f4), .65)); gy = gy - sl_ * gx; gx, gy = gx / ds, gy / np.maximum(dy, 1e-5); q_ = np.hypot(gx, gy) + 1e-6; q_ = .85 * np.tanh(q_ / .85) / q_; ro = ro + .055 * (1 - S_["wide"] * .5); nn = np.dstack((-gx * q_ * 1.1 + .10 * (r[..., 2] - .5), gy * q_ * 1.1 + .10 * (r[..., 3] - .5), np.ones_like(ht))).astype(f4)
    elif k == "skin":      # the face: fine pebbled scales over the painted folds and colours; the painted eye makes room for the real one
        X_, Y_, L_ = hg.head_grid(); vv = np.r_[np.linspace(0, .62, hg.NU), np.linspace(.625, 1, hg.NL)]; iu = u[0] * (len(X_) - 1); X_, Y_ = (np.stack([np.interp(v[:, 0], vv, np.array([np.interp(t, np.arange(len(Z_)), Z_[:, j]) for j in range(Z_.shape[1])])) for t in iu], 1) for Z_ in (X_, Y_))
        ey = np.hypot(((X_ - 602) * .961 - (Y_ - 209) * .276) / 31, ((X_ - 602) * .276 + (Y_ - 209) * .961) / 20).astype(f4); c = mix(c, np.median(c[(ey > 1.2) & (ey < 1.8)], 0) * np.ones_like(c), 1 - st(ey, .85, 1.25)); lum = c.mean(-1); red = blur(np.clip((c[..., 0] - c[..., 1:].mean(-1) - .10) / .10, 0, 1), 4); wet = np.clip(red * ((u > .36) & (v > .28)) * (ey > 1.3), 0, 1)
        P3 = np.dstack([big_(P[..., i]) for i in range(3)]); zone = lambda m: blur(m.astype(f4), 14) + .10 * mid > .5; fi, mi = zone((ey < 1.5) | (wet > .3) | (np.hypot((X_ - 512) / 20, (Y_ - 260) / 15) < 1)), zone((v > .27 + .05 * st(X_, 560, 640)) | (ey < 1.9)); pick = lambda *a: np.where(fi, a[0], np.where(mi, a[1], a[2])); q_ = [pebbles(P3, z_, i_) for i_, z_ in enumerate((.0072, .0135, .0265), 1)]; ed_ = pick(*(q[1] for q in q_)); size = pick(.0072, .0135, .0265).astype(f4); flat = pick(.55, .42, .28)      # finest round eye, lips and nostrils, broad plates on brow, bridge and cheeks
        _, inv = np.unique(pick(*(q[0] + i_ * 2 ** 32 for i_, q in enumerate(q_))), return_inverse=True); inv = inv.reshape(H, W); r = rnd[(inv * 37 + 5) % 9973]; cnt = np.bincount(inv.ravel()); tint = np.stack([np.bincount(inv.ravel(), c[..., i].ravel()) / cnt for i in range(3)], -1).astype(f4)[inv]
        soft = 1 - .85 * wet; gap = (1 - st(ed_, .03, .20)) * soft; S_ = dict(e=.95 * (1 - np.clip(ed_ / .8, 0, 1)), gap=gap * .55, a=np.zeros_like(lum)); S_["gap"] = gap * .8; C, ro, me, T = finish(np.dstack([blur(c[..., i], 8) for i in range(3)]), S_, r, big, mid, fine, nz, .8); ro = ro + pick(.12, .08, .04); me = me * pick(.3, .5, .8); C = mix(C, c * v3(.82, .68, .66), wet * .8); T = T * (wet < .25); me = me * (1 - wet); ro = ro * (1 - wet) + .20 * wet; C = C * (1 - v3(.08, .12, .11) * (1 - st(ey, .9, 1.6))[..., None])
        fold = np.tanh((blur(lum, 9) - blur(lum, 42)) / .055); ht = size * pick(.19, .135, .13) * (1 - (1 - np.clip(ed_ / flat, 0, 1)) ** 2) * soft + .0011 * fold + .00012 * fine; mx_, my_ = (np.maximum(blur(np.linalg.norm(np.gradient(P3, axis=a), axis=-1), 8), 1.5e-4) for a in (1, 0)); gy, gx = np.gradient(blur(ht.astype(f4), .8)); nn = np.dstack((-gx / mx_ + .07 * (r[..., 2] - .5) * soft, gy / my_ + .07 * (r[..., 3] - .5) * soft, np.ones_like(ht))).astype(f4)
    elif k == "lid":      # v = from the wet edge up: a smooth dark rim, then the small scales of the face
        P3 = np.dstack([big_(P[..., i]) for i in range(3)]); n1, e1 = pebbles(P3, .0062, 5); _, inv = np.unique(n1, return_inverse=True); inv = inv.reshape(H, W); r = rnd[(inv * 37 + 5) % 9973]; far = st(v, .05, .14); gap = (1 - st(e1, .03, .22)) * far; C = mix(mix(v3(.20, .12, .11), v3(.70, .58, .55), st(v, .02, .11)), v3(.92, .89, .875), st(v, .11, .36)) * (1 - .45 * gap + .10 * (r[..., 0] - .5) * far + .05 * mid)[..., None]; ro = .50 + .06 * far + .1 * gap; T = 0 * big; wr = np.sin(v * 95 + 2.2 * mid + 1.2 * np.sin(u * 9)) * st(v, .10, .18) * (1 - st(v, .40, .60)); C = C * (1 + .10 * wr)[..., None]      # thin folds that follow the lid
        ht = .0062 * .30 * (1 - (1 - np.clip(e1 / .62, 0, 1)) ** 2) * far + .0009 * wr; mx_, my_ = (np.maximum(blur(np.linalg.norm(np.gradient(P3, axis=a), axis=-1), 8), 1.5e-4) for a in (1, 0)); gy, gx = np.gradient(blur(ht.astype(f4), .8)); nn = np.dstack((-gx / mx_, gy / my_, np.ones_like(ht))).astype(f4)
    elif k in ("toe", "palm"):      # broad plates on top, small scales down the sides, soft pink pads underneath; all in true size, the same for every toe
        Lx, Ly = (.25, .125) if k == "toe" else (.31, .21); s_, g_ = u[0] * Lx, np.full(W, Ly, f4); an = v * math.pi; Q = np.dstack((Ly / math.pi * np.sin(an), Ly / math.pi * np.cos(an), u * Lx)).astype(f4) + .3; big, mid, fine = noise(Q, 1.5, 1), noise(Q, 9, 5, 2), noise(Q, 60, 9, 2); q_ = [pebbles(Q, z_, i_) for i_, z_ in enumerate((.0062, .0100, .0150), 31)]; vs = v + .03 * mid; fi, mi = vs > (.66 if k == "toe" else .72), vs > (.44 if k == "toe" else .40); pick = lambda *a: np.where(fi, a[0], np.where(mi, a[1], a[2])); ed_ = pick(*(q[1] for q in q_)); size = pick(.0062, .0100, .0150).astype(f4)
        gap = 1 - st(ed_, .03, .22); z0 = np.zeros_like(u); S_ = dict(n=pick(*(q[0] + i_ * 2 ** 32 for i_, q in enumerate(q_))), a=z0, b=z0, e=.9 * (1 - np.clip(ed_ / .8, 0, 1)), gap=gap * .6, h=(size * .20 * (1 - (1 - np.clip(ed_ / .5, 0, 1)) ** 2)).astype(f4), sz=size, rim=z0, face=z0); pl, m, out = plates(s_, v * 180, 52. if k == "toe" else 34., np.full(W, .0205 if k == "toe" else .030, f4), .30, g_, 8 * 10 ** 10, .9); pl["sz"] = np.broadcast_to(pl["sz"], u.shape); pl["n"] = pl["n"] + 8 * 10 ** 10; S_["gap"] = np.maximum(S_["gap"], np.exp(-out / .002) * ~m * .8); S_ = over(S_, pl, m)
        _, inv = np.unique(S_["n"], return_inverse=True); inv = inv.reshape(H, W); r = rnd[(inv * 37 + 5) % 9973]; C, ro, me, T = finish(np.ones((H, W, 3), f4), S_, r, big, mid, fine, .15 - .3 * v, .7); pad_ = st(v + .04 * mid, .60, .82); joint = (sum(np.exp(-((u - a_) / .020) ** 2) for a_ in ((.30, .60) if k == "toe" else (.25, .5, .72)))) * st(v, .45, .8)
        C = mix(C, mix(v3(.875, .825, .785), v3(.70, .735, .775), np.clip(.55 * joint + .45 * gap, 0, 1)) * (1 + .04 * mid)[..., None], pad_ * .85); ro = ro + .16 * pad_; me = me * (1 - pad_); T = T * (1 - .25 * pad_); ht = S_["h"] * (1 - .45 * pad_) - .0011 * joint + .00010 * fine + .0005 * pad_ * np.sin(u * 90 + 6 * mid) * joint; gy, gx = np.gradient(blur(ht.astype(f4), .9)); gx, gy = gx / (Lx / W), gy / (Ly / H); q_ = np.hypot(gx, gy) + 1e-6; q_ = np.tanh(q_ / 1.1) * 1.1 / q_; nn = np.dstack((-gx * q_ + .06 * (r[..., 2] - .5), gy * q_ + .06 * (r[..., 3] - .5), np.ones_like(ht))).astype(f4)
    elif k in PAINT:
        F = gapfield(lum, .42); inv = merge(F, climb(F), .82); r = rnd[(inv * 37 + 5) % 9973]; cnt = np.bincount(inv.ravel()); d = blur(lum, 1.2) - blur(lum, 12); s = np.sqrt(blur(d * d, 40)) + .012; g = np.clip(d / s, -3, 2); gap = st(-g, .7, 2.3)
        tint = np.stack([np.bincount(inv.ravel(), c[..., i].ravel()) / cnt for i in range(3)], -1).astype(f4)[inv]; tint = np.dstack([blur(tint[..., i], 2) for i in range(3)]); S_ = dict(e=.55 - .25 * np.tanh(g), gap=gap * .75, a=np.zeros_like(lum)); C, ro, me, T = finish(tint * .5 + c * .5, S_, r, big, mid, fine, nz, .6); ro = ro + .05
        dirt = st(.16 - z + .05 * mid, 0, .16) * (.35 + .65 * gap); C = mix(C, v3(.42, .36, .30), dirt * .35); ro = ro + .25 * dirt; me = me * (1 - .5 * dirt); d2 = blur(lum, 1) - blur(lum, 5); ht = -1.1 * gap + .55 * np.tanh(g) + .7 * np.tanh(d2 / (np.sqrt(blur(d2 * d2, 30)) + .006)) + .10 * fine + .04 * grain; gy, gx = np.gradient(blur(ht.astype(f4), 1)); nn = np.dstack((n[..., 0] - gx * .7 + .10 * (r[..., 2] - .5), n[..., 1] + gy * .7 + .10 * (r[..., 3] - .5), n[..., 2]))
    else:
        C = c.copy(); nn = n.copy(); ro = np.full((H, W), .5, f4); streak = blur(np.repeat(rs.randn(H, 1), W, 1).astype(f4), 1); streak /= streak.std() + 1e-6; q3 = np.dstack((u * 9 * W / 700, v * 3, u * 0)); n1, n2 = noise(q3, .8, 3, 2), noise(q3, 3.1, 8, 2); rel = lum / lum.mean()
        if k in WET: C = c * v3(.84, .70, .68) * (1 + .05 * grain)[..., None]; ro[:] = WET[k]; nn[..., :2] *= 1.6
        elif k in ("horn", "spike", "claw"):      # polished nacre: blue and lilac at the root, cream at the tip, colour bands that wander along it
            groove = np.sin(v * 58 + 1.6 * n1 + .8 * streak) * .5 + .5 * n2; ring = np.sin(u * W / 6.5 + 2.2 * n2) * st(-u, -.55, -.05); K = {"horn": ((.85, .88, .925), (.935, .92, .925), (.965, .915, .82)), "spike": ((.915, .915, .93), (.965, .955, .945), (.97, .945, .895)), "claw": ((.945, .94, .925), (.955, .925, .865), (.94, .88, .79))}[k]
            C = mix(mix(v3(*K[0]), v3(*K[1]), st(u, .02, .5)), v3(*K[2]), st(u, .45, .98)); ring = ring * (k == "horn"); C = C * (1 + .04 * n1 + (.045 if k == "horn" else .02) * groove + .08 * ring + .015 * grain)[..., None] * (rel ** .5)[..., None]; T = (150 if k == "horn" else 196 if k == "spike" else 224) + (46 if k == "horn" else 10) * st(u, .0, .45) + 15 * n1 + 8 * groove + 8 * ring; T = np.clip(T, 118, 290); me[:] = {"horn": .12, "spike": .08, "claw": .04}[k]; ro = {"horn": .13, "spike": .25, "claw": .15}[k] + .05 * n2 + .03 * groove; nn[..., 0] += .15 * ring * (k != "claw"); nn[..., 1] += (.20 if k == "horn" else .07) * np.cos(v * 58 + 1.6 * n1 + .8 * streak); see = see * (.25 + .75 * st(u, .25, .95)) if k == "claw" else see * (.30 + .70 * st(u, .30, 1.)) if k == "horn" else see
            if k == "horn":      # mother-of-pearl like the scales, in long bands that wind up the horn: aqua, lilac and rose below, butter above
                nac = .9 * n1 + 1.5 * u + .55 * v + .07 * streak
                for c_, h_ in (((.995, .935, .80), .05), ((.98, .84, .905), .28), ((.83, .82, .985), .50), ((.72, .92, .965), .74)): C = mix(C, C * v3(*c_), .50 * (1 - .65 * st(u, .45, .95)) * st(np.cos(2 * math.pi * (nac - h_)), .25, 1.))
                T = np.clip(T + 12 * np.sin(2 * math.pi * nac), 118, 300)
        elif k == "tooth": C = mix(v3(.70, .60, .46), v3(.88, .84, .74), st(u, .02, .8)) * (1 + .06 * n1)[..., None]; ro[:] = .22
        elif k in ("feather", "covert"):
            C = c * ((lum / np.maximum(blur(lum, 9), .1)) ** .5)[..., None]; C = (C / np.maximum(blur(C.mean(-1), 9), .1)[..., None]) ** .8 * mix(mix(ICE * .92, PEARL, st(u + .05 * n1, .05, .55)), PEARL * .74 + GLOW * .26, st(u + .06 * n1, .55, 1.)) * (1 - .15 * st(np.abs((v * 4) % 1 - .5) * 2, .70, .98))[..., None]; nn[..., :2] *= 1.3; ro[:] = .42; me[:] = .05
            hw = H / 8; s_ = np.abs((v * 4) % 1 - .5) * 2; side = np.sign((v * 4) % 1 - .5); run = u * W - s_ * hw * 1.25 + 1200 * (v * 4).astype(int) + 600 * (side > 0) + 2.5 * n1; pit = 5. if k == "feather" else 4.; fl = noise(np.dstack((u * 2.2 * W / 700 + .9 * (v * 4).astype(int), run / W * 6, u * 0 + side)), 1., 21, 2); hue = 1.3 * fl + .30 * u + .31 * (v * 4).astype(int); z1, z2 = rs.randn(4096).astype(f4), rs.rand(1024).astype(f4); b_ = run / pit; g_ = run / (pit * 9); gi = g_.astype(int); slit = st(z2[gi % 1024], .74, .80) * np.exp(-((g_ - gi - .5) * pit * 9 / (1.6 * st(s_, .35, 1.) + .01)) ** 2) * st(s_, .42, .80)      # barbs run out and toward the tip; here and there they part
            C = np.clip(C, 0, 1) ** .62 ;
            for c_, h_ in (((.985, .925, .93), 0), ((.84, .935, .965), .36), ((.90, .885, .985), .68)): C = mix(C, C * v3(*c_) * 1.04, .62 * st(u, .03, .25) * st(np.cos(2 * math.pi * (hue - h_)), .25, 1.))
            C = np.clip(C, 0, 1);      # wandering pastel streaks, as on the painted wings
            quill = np.exp(-(s_ / .05) ** 2) * (1 - .6 * u); C = mix(C, PEARL * .99, .8 * quill); nn[..., 1] += side * np.exp(-((s_ - .05) / .035) ** 2) * .55 * (1 - .6 * u)      # the shaft
            C = C * (1 + .018 * np.sin(2 * math.pi * b_) + .022 * z1[b_.astype(int) % 4096] - .42 * slit)[..., None]; bar = .55 * np.sin(2 * math.pi * b_) + .5 * z1[b_.astype(int) % 4096] - 1.6 * slit; gy, gx = np.gradient(blur(bar.astype(f4), .6)); nn[..., 0] -= gx * .30; nn[..., 1] += gy * .30; T = np.clip(238 + 42 * fl, 118, 300); see = see * (.30 + .70 * st(u, .15, .9)) * (1 - .7 * quill)
        elif k == "ear": C = 1 - .62 * (1 - C); ro[:] = .5
        elif k == "membrane":      # the skin in front of and behind the wing arm: soft small scales that run out along the wing, over long folds
            s_ = u[0] * 1.39; U2, V2 = np.broadcast_to(s_ * 1050, (H, W)).astype(f4), (v * .75 * 1050).astype(f4); S_ = shields(U2, V2, s_, 0, BIG); _, inv = np.unique(S_["n"], return_inverse=True); r = rnd[(inv.reshape(H, W) * 37 + 5) % 9973]; C, ro, _, T = finish(np.ones((H, W, 3), f4), S_, r, n1, n2, n2, u * 0 + .2, .5); fold = np.sin(v * 24 + 5 * u + 1.5 * n1); C = C * (1 + .03 * fold)[..., None]; ht = S_["h"] * .6 + .006 * fold; gy, gx = np.gradient(blur(ht.astype(f4), .7)); nn = np.dstack((-np.tanh(gx / (1.39 / W)) * .9, np.tanh(gy / (.75 / H)) * .9, np.ones_like(ht))).astype(f4)
        elif k == "white": C[:] = PEARL; ro[:] = .25; T[:] = 150
        elif k == "eye":      # degrees from the middle of the pupil; upright slit, gold fibres, dark rim
            th = np.hypot(u - .5, v - .5) * 2 * 88; an = np.arctan2(u - .5, .5 - v); xx, yy = th * np.sin(an), th * np.cos(an); z = rs.randn(4096).astype(f4); fb = sum(a_ * (lambda s_: s_ / s_.std())(np.convolve(np.r_[z[-b_:], z, z[:b_]], np.ones(b_) / b_, "same")[b_:-b_])[((an / 6.2832 + .004 * np.sin(th * .55 + q_)) * 4096 + 700 * q_).astype(int) % 4096] for a_, b_, q_ in ((.6, 9, 0), (.5, 26, 1), (.5, 70, 2)))
            K_ = np.array([(4, .99, .88, .46), (10, .98, .77, .24), (19, .88, .58, .11), (28, .55, .27, .045), (34, .20, .085, .03)]); C = np.dstack([np.interp(th, K_[:, 0], K_[:, i]) for i in (1, 2, 3)]) * (1 + .20 * fb * st(th, 4, 12))[..., None]; C = mix(C, v3(.20, .115, .095) * (1 - .55 * st(th, 40, 70))[..., None], st(th, 33.5, 37)); wd = np.where(abs(yy) < 21, 4.6 * np.maximum(1 - (yy / 21) ** 2, 0) ** .8, -3); pu = 1 - st(abs(xx) - wd, -.7, .7); C = mix(C, v3(.012, .010, .012), pu) * (1 - .45 * st(yy, 7, 25))[..., None]; ro[:] = .045; nn = np.zeros((H, W, 3), f4) + v3(0, 0, 1)
            E_ = (np.clip(C * (.10 * (1 - pu) * (th < 34))[..., None], 0, 1) * 255).astype(np.uint8)[::2, ::2]; EM[y // 2:y // 2 + E_.shape[0], x // 2:x // 2 + E_.shape[1]] = E_
        elif k == "fin":      # three fins side by side: v runs from the back to the tip, rays meet in the tip, the front ray is the spine
            q = (u * 3) % 1; j = (u * 3).astype(int); ray = np.zeros_like(q)
            for i_ in range(3):
                for c0, w0, a0 in [(.055, .030, 1.3)] + [(.16 + .092 * z + rs.uniform(-.02, .02), rs.uniform(.010, .017), rs.uniform(.6, 1.)) for z in range(9)]: ray = np.maximum(ray, a0 * np.exp(-((q - c0 - .012 * np.sin(v * 5 + 9 * c0)) / w0) ** 2) * (j == i_))
            web = 1 - np.clip(ray, 0, 1); hi = st(v, .22, .72); C = mix(v3(.90, .915, .945), v3(.965, .935, .875), hi) * (1 + .10 * ray - .10 * web * (1 - hi) + .06 * n1 + .03 * n2 + .012 * grain)[..., None]; C = mix(C, v3(.95, .915, .87), st(q, .86, .98) * hi * .8); T = 158 + 60 * v + 30 * n1 + 16 * ray; ro[:] = .38 - .08 * np.clip(ray, 0, 1); me[:] = .06
            gx = np.gradient(blur(ray, 1.5), axis=1); nn = np.dstack((-gx * 5., .10 * n2, np.ones_like(gx))).astype(f4); see = web * (.35 + .65 * hi)
        else: C = c * v3(.97, .95, .93) * ((lum / np.maximum(blur(lum, 10), .1)) ** .4)[..., None]; nn[..., :2] *= 1.3; ro[:] = .36; me[:] = .35; T = np.clip(190 + 40 * n1 + 20 * n2 + 40 * (v - .5), 118, 285)
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True); y0, x0, y1, x1 = max(y - pad, 0), max(x - pad, 0), min(y + H + pad, A), min(x + W + pad, A); ix = np.ix_(np.clip(np.arange(y0, y1) - y, 0, H - 1), np.clip(np.arange(x0, x1) - x, 0, W - 1)); sl = (slice(y0, y1), slice(x0, x1)); b8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    CO[sl] = b8(np.clip(C, .015, .965))[ix]; NO[sl] = b8(nn * .5 + .5)[ix]; OR[sl][..., 1] = b8(np.clip(ro, .04, .97))[ix]; OR[sl][..., 2] = b8(me * np.ones((H, W)))[ix]; FI[sl][..., 1] = b8(T / FILM)[ix]; FI[sl][..., 2] = b8(THRU.get(k, 0) * see)[ix]; FI[sl][..., 0] = b8(RAIN.get(k, 0) * (T > 0))[ix]
    if k in SCALY + PAINT: print("TEX", k, "scales", int(inv.max()) + 1, round(time.time() - t0), "s")
o_ = bpy.data.objects["PearlDragon"]; USED = [k for k in R if k in {p for p in json.loads(o_["pages"])}]      # a body without wings or front legs leaves those pages empty
from concurrent.futures import ThreadPoolExecutor      # three pages at a time, the biggest first
with ThreadPoolExecutor(3) as pool: list(pool.map(page, sorted(ONLY or USED, key=lambda k: -R[k][2] * R[k][3])))
save("color", CO); save("normal", NO); save("orm", OR); save("film", FI); save("glow", EM); save("color_small", CO[::3, ::3]); print("TEX real: pearl skin written for", len(ONLY or USED), "pages,", round(time.time() - t0), "s")
