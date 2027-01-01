"""Paints every side of the dragon from the reference sheets into one 4096 atlas (colour, normal, glow)."""
import bpy, sys, math, numpy as np; S = sys.argv[-1]; sys.path.insert(0, S); import geo
D = S + "/"; IM = {}
def img(n):
    if n not in IM: i = bpy.data.images.load(D + "refs/" + {"paint": "paint.png", "full": "full.png"}.get(n, n + ".jpg")); w, h = i.size; a = np.empty(w * h * 4, "f"); i.pixels.foreach_get(a); IM[n] = a.reshape(h, w, 4)[::-1].astype("d")
    return IM[n]
def smp(I, x, y):
    h, w = I.shape[:2]; x = np.clip(x - .5, 0, w - 1.001); y = np.clip(y - .5, 0, h - 1.001); j, i = x.astype(int), y.astype(int); a, b = (y - i)[..., None], (x - j)[..., None]; return (I[i, j] * (1 - b) + I[i, j + 1] * b) * (1 - a) + (I[i + 1, j] * (1 - b) + I[i + 1, j + 1] * b) * a
def box(a, r, ax):
    p = [(0, 0)] * a.ndim; p[ax] = (r + 1, r); c = np.cumsum(np.pad(a, p, mode="edge"), axis=ax); n = a.shape[ax]; return (np.take(c, np.arange(n) + 2 * r + 1, ax) - np.take(c, np.arange(n), ax)) / (2 * r + 1)
def blur(a, r):
    for ax in (0, 1):
        for _ in range(2): a = box(a, max(1, int(r)), ax)
    return a
def fill(C, m):
    """spread known colours into the unknown"""
    C = C.copy(); m = m.copy()
    for r in (2, 4, 9, 20, 45, 100, 300):
        if m.all(): break
        w = blur(m.astype("d"), r); c = blur(C * m[..., None], r); k = ~m & (w > .02); C[k] = c[k] / w[k][:, None]; m |= k
    return C
def mirror_fill(C, ok):
    """hidden stretches along the length: copy the visible skin next to them, mirrored, from both ends"""
    C = C.copy(); n = C.shape[1]
    for r in range(C.shape[0]):
        k = ok[r]
        if k.all() or not k.any(): continue
        e = np.flatnonzero(np.diff(np.r_[0, (~k).astype(int), 0]))
        for a, b in zip(e[::2], e[1::2]):
            L = b - a; la = 0; 
            while a - la - 1 >= 0 and k[a - la - 1] and la < L: la += 1
            lb = 0
            while b + lb < n and k[b + lb] and lb < L: lb += 1
            t = np.arange(L); tri = lambda q, m: np.abs((q % (2 * m)) - m + .5).astype(int) if m else q * 0
            A = C[r, a - 1 - (la - 1 - np.minimum(tri(t, la), la - 1))] if la else None; Bk = C[r, b + (lb - 1 - np.minimum(tri(L - 1 - t, lb), lb - 1))] if lb else None
            w = np.clip((t / max(L - 1, 1) - .5) * 3 + .5, 0, 1)[:, None]; C[r, a:b] = A if Bk is None else Bk if A is None else A * (1 - w) + Bk * w
    return C
st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def pin(x, y, P, g=0): p = np.stack((x.ravel(), y.ravel()), 1); r = geo.inside(p, P); r = r | (geo.edge_dist(p, P) < g) if g > 0 else r & (geo.edge_dist(p, P) > -g) if g else r; return r.reshape(x.shape)
def tone(C, sat=1., con=1., gain=(1, 1, 1)): m = C.mean(-1, keepdims=True); C = m + (C - m) * sat; return np.clip((C - .72) * con + .72, 0, 1) * np.array(gain)
def match(C, T, w):
    """lift C so its broad colour equals T where they meet (weight w), carried along the length"""
    a = (C * w[..., None]).sum(0); b = (T * w[..., None]).sum(0); s = w.sum(0)[:, None]; r = 60; a, b, s = [box(np.r_[q], r, 0) for q in (a, b, s)]; return np.clip(C * np.clip(b / np.maximum(a, 1e-6), .6, 1.6)[None], 0, 1)
PG = {}
def foldang(a, lo, hi):
    """past the outline, turn back over skin that is seen square-on instead of smearing the edge"""
    return lo + (hi - lo) - np.abs((a - lo) % (2 * (hi - lo)) - (hi - lo))
# ---- body: side view for the flanks, view from above for the back, front view for the chest plates
W, H = 3000, 620; R = geo.spine(W); th = (np.arange(H) + .5) / H * math.pi; x, y, l = [a.T for a in geo.ring(R, np.clip(th, math.radians(14), math.radians(166)))]; bx, by = geo.A2B(x, y); inB = np.clip(np.minimum((bx - 690) / 40, np.minimum((1338 - bx) / 25, (by - 384) / 14)), 0, 1)[..., None]
side = smp(img("ref7"), x, y)[..., :3] * (1 - inB) + smp(img("ref7"), bx, by)[..., :3] * inB
legs = [[(a, b) for a, b, *_ in K] + [(k[2], k[3]) for k in K[::-1]] for K in (geo.FL[1:], geo.HL[1:])]; hid = np.zeros((H, W), bool)
for P, g in ((legs[0], -7), (legs[1], -7), (geo.SPN, 5), ([(872,455),(900,560),(912,572),(935,545),(948,512),(965,500),(1010,485),(1000,455),(930,440)], 3), ([(1035,556),(1105,515),(1105,600),(1070,562)], 2)): hid |= pin(bx, by, P, g)

wl = [(60,545),(100,548),(118,558),(140,567),(160,566),(180,556),(195,553),(207,558),(214,566)]
for a, b in zip(np.array(wl, float), np.array(wl[1:], float)): e = b - a; t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / (e @ e), 0, 1); hid |= np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1]) < 2.4
hid |= (x < 178) & (y < 548) & (y < 512 + (178 - x) * .9 + 14); hid |= (x > 552)  # hair at the nape, tail inside the plume
hid |= (y > 590) & (y < 606) & (x > 228) & (x < 325) & (th[:, None] < math.radians(38)); side = mirror_fill(side, ~hid)
ax = (R[:, 0] + R[:, 2]) / 2; ar = np.r_[0, np.cumsum(np.hypot(np.diff(R[:, 0]), np.diff(R[:, 1])))]; i0 = np.argmin(abs(R[:, 0] - 235)); gx = 860 + 2.2 * (ar - ar[i0]); lo, hi = 700, 1338; gx = lo + np.abs(((gx - lo) % (2 * (hi - lo))) - 0); gx = np.where(gx > hi, 2 * hi - gx, gx); gy = 188.5 - np.maximum(R[:, 4][None] * 2.0 * np.sin(np.minimum(th, 1.1))[:, None], .5) * 1.0
top = smp(img("ref7"), np.broadcast_to(gx, (H, W)), gy)[..., :3]; td = np.degrees(th)[:, None] * np.ones((1, W)); band = np.exp(-((td - 34) / 12) ** 2); top = match(top, side, band); wt = 1 - st(td, 24, 44)
vb = np.r_[0, np.cumsum(np.hypot(np.diff(R[:, 2]), np.diff(R[:, 3])))]; j0 = np.argmin(abs(R[:, 3] - 578) + 100 * (np.arange(W) > W // 2)); q = 380 + (vb - vb[j0]) * 4.15; q = np.where(q > 700, 581 + (q - 700) % 105 , q); q = np.where(q < 397, 397 + (q - 397) % 78, q); al = np.degrees(math.pi - th)[:, None]; ex = 224 - np.minimum(al / 46 * 76, 90) * np.where(q < 640, .55 + .45 * (q - 380) / 260, 1)[None]; bel = smp(img("ref6"), ex, np.broadcast_to(q, (H, W)))[..., :3]; bel = np.clip(bel * 1.06, 0, 1); bel = match(bel, side, np.exp(-((al - 52) / 10) ** 2) * np.ones((1, W))); wb = 1 - st(al, 34, 54)
C = side * (1 - wt)[..., None] + top * wt[..., None]; C = C * (1 - wb)[..., None] + bel * wb[..., None]; sh = 1 - .08 * st(np.degrees(th), 120, 180)[:, None, None]; pale = np.exp(-(np.degrees(th) / 3.2) ** 2)[:, None, None]; C = C * (1 - pale) + np.array((.90, .87, .83)) * pale; BASE = tone(C, 1.0, 1.1, (1.07, 1.05, 1.05)) * sh
import scales as sc; HG = {}; r5 = np.random.RandomState(12)
def lowres(C, r): return np.dstack([blur(C[..., k], r) for k in range(3)])
def big(C, h, w): y, x = np.meshgrid((np.arange(h) + .5) / h * C.shape[0], (np.arange(w) + .5) / w * C.shape[1], indexing="ij"); return smp(C, x, y)
def drift(h, w, n, k): z = r5.randn(n, max(2, int(n * w / h))); z = big(np.repeat(z[..., None], 3, -1), h, w)[..., 0]; return k * blur(z, h // n)
def metric(P):
    """points (around, along, 3): distance along the middle, share of the half girth, half girth"""
    q = np.r_[np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), 0)]; m = P.mean(0); return np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=-1))], q / q[-1], q[-1]
# ---- painted scales: the cleanest stretch of the painted flank, grown into one endless sheet, repairs what the pictures smear or hide
def grown(E, h, w, b=150, o=54, tries=80):
    """image quilting: patches of E that fit their neighbours, joined along the least visible line; keeps scale direction, never mirrors"""
    r = np.random.RandomState(7); st_ = b - o; O = np.zeros((h + b, w + b, 3))
    def cut(e):          # cheapest path from top to bottom through the overlap
        d = e.copy()
        for i in range(1, len(d)): p = np.pad(d[i - 1], 1, constant_values=1e9); d[i] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
        j = int(d[-1].argmin()); m = np.zeros_like(e)
        for i in range(len(d) - 1, -1, -1):
            m[i, j:] = 1
            if i: lo = max(j - 1, 0); j = lo + int(d[i - 1, lo:j + 2].argmin())
        return m
    for y in range(0, h, st_):
        for x in range(0, w, st_):
            old = O[y:y + b, x:x + b]; best = None
            for _ in range(tries):
                i, j = r.randint(E.shape[0] - b + 1), r.randint(E.shape[1] - b + 1); q = E[i:i + b, j:j + b]; e = (((q - old) ** 2).sum(-1)); s = (e[:, :o].sum() if x else 0) + (e[:o].sum() if y else 0)
                if best is None or s < best[0]: best = (s, q, e)
                if not x and not y: break
            _, q, e = best; m = np.ones((b, b))
            if x: m[:, :o] = np.minimum(m[:, :o], cut(e[:, :o]))
            if y: m[:o] = np.minimum(m[:o], cut(e[:o].T).T)
            f = blur(m, 1); f = f if (x or y) else m; f[m.astype(bool) & (f > .99)] = 1; old[...] = old * (1 - f[..., None]) + q * f[..., None]
    return O[:h, :w]
import scales as sc; HG = {}; r5 = np.random.RandomState(12)
def lowres(C, r): return np.dstack([blur(C[..., k], r) for k in range(3)])
def big(C, h, w): y, x = np.meshgrid((np.arange(h) + .5) / h * C.shape[0], (np.arange(w) + .5) / w * C.shape[1], indexing="ij"); return smp(C, x, y)
def drift(h, w, n, k): z = r5.randn(n, max(2, int(n * w / h))); z = big(np.repeat(z[..., None], 3, -1), h, w)[..., 0]; return k * blur(z, h // n)
def metric(P):
    """points (around, along, 3): distance along the middle, share of the half girth, half girth"""
    q = np.r_[np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), 0)]; m = P.mean(0); return np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=-1))], q / q[-1], q[-1]
s1, qn, g_ = metric(geo.A3(*geo.ring(R, th)).transpose(1, 0, 2)); PX = 260.      # sheet pixels per metre
i0, i1, j0_, j1_ = 24, 274, 1622, 2045; ew, eh = (s1[j1_] - s1[j0_]) * PX, (qn[i1] - qn[i0])[j0_:j1_].mean() * g_[j0_:j1_].mean() * PX; print("TEX clean patch", round(ew / PX, 2), "x", round(eh / PX, 2), "m, half girth there", round(g_[j0_:j1_].mean(), 2))
PX *= 840 / ew; EX = big(BASE[i0:i1, j0_:j1_], int(eh * 840 / ew), 840); EX = EX / (lowres(EX, 60) * .85 + blur(EX.mean(-1), 60)[..., None] * .15) * .80; EX = .80 + (EX - .80) * 1.12; G0 = g_[j0_:j1_].mean()
SH = grown(EX, 1260, 3600)
LAID, WHERE = {}, {}      # where each page pixel lies on the sheet, for real.py
def keep(k): WHERE.update({k + "_" + a: b.copy() for a, b in LAID.items()})
def lay(s, q, g, size, y0=0., su=None):
    """the sheet at true size: s along (m), q share of the half girth, g half girth (m), size = scale size against the tail root"""
    u = np.r_[0, np.cumsum(np.diff(s) / (size if su is None else su)[1:])] * PX; v = (q * g[None] / size[None] + y0) * PX; n, m = SH.shape[:2]; LAID.update(u=u.astype("f"), v=np.clip(v, 0, n - 2).astype("f"), s=s.astype("f"), g=g.astype("f")); return smp(SH, np.broadcast_to(u, v.shape) % (m - 2), np.clip(v, 0, n - 2))
def layk(s, q, g, k, y0=0.):
    """same, but scales grow with the girth, so rows never bend: k = girth in tail-root girths"""
    return lay(s, q * (G0 / np.maximum(g, 1e-3))[None] * k, g, np.ones_like(g), y0, np.maximum(g / (G0 * k), .16))
def skinlike(D, C, k=1.): return np.clip(D / .80 * C * k, 0, 1)
size = np.clip(g_ / G0, .34, 1.15); gs = box(g_, 40, 0); Df = layk(s1, qn, gs, 1.75); keep("front"); Dt = layk(s1, qn, gs, 1.); keep("tail"); WHERE["spine_belly"] = vb.astype("f"); X_, Y_ = np.meshgrid(np.arange(W), np.arange(H)); soft = lambda x0, x1, y0, y1, e=26: st(np.minimum(np.minimum(X_ - x0, x1 - X_), np.minimum(Y_ - y0, y1 - Y_)), 0, e)
LB = lowres(BASE, 48); LB = LB * (np.maximum(LB.mean(-1), .70) / LB.mean(-1))[..., None]; C = BASE
for D_, M_ in ((Df, np.maximum(soft(60, 285, 60, 345), soft(448, 925, 60, 440))), (Dt, np.maximum(soft(1120, 1650, 105, 400), soft(1985, 3040, -40, 425, 60)))): C = C * (1 - M_[..., None]) + skinlike(D_, LB) * M_[..., None]
PG["spine"] = C; BT = BASE[130:400, 950:1120].reshape(-1, 3).mean(0); BT = BT / BT.mean() * (.975, .988, 1.045)      # the flank's own tint, shared by legs and arms
# ---- legs, arm
for nm, K, w, h in (("fleg", geo.FL, 1000, 640), ("hleg", geo.HL, 1100, 680)):
    a = (np.arange(h) + .5) / h * math.pi; x, y, l, _, p = geo.limb(K, w, a); s1, qn, g_ = metric(geo.A3(x, y, l).transpose(1, 0, 2)); g_ = box(g_, 40, 0); aa = foldang(a, math.radians(42), math.radians(136)); q = geo.limb(K, w, aa)[4].transpose(1, 0, 2); C = smp(img("ref7"), q[..., 0], q[..., 1])[..., :3]; bad = (C.max(-1) - C.min(-1) < .055) & (C.mean(-1) > .73); C = lowres(fill(C, ~bad), 40); m = C.mean(-1, keepdims=True); C = (m + (C - m) * .80) * (.80 / m) ** .55 * (.72 + .28 * sc.pearl(drift(h, w, 4, .55) + .2) / .86); C = C * BT / (C.reshape(-1, 3).mean(0) / C.mean())
    C = skinlike(lay(s1, qn, g_, box(np.clip(g_ / G0 * 1.05, .46, .86), 40, 0)), C); keep(nm); aa = np.degrees(a)[:, None]
    # shin plates from the foreleg close-up, wrapped round the front of the lower leg
    cen = p.mean(1)[:, 1]; y0, y1 = (640, 722) if nm == "fleg" else (664, 722); i0, i1 = np.argmax(cen > y0), (np.argmax(cen > y1) or w); n_ = i1 - i0; L = geo.spline(np.array([(1047, 532, 17), (1041, 562, 19), (1029, 595, 18), (1015, 622, 15), (1010, 646, 14)], float), n_); T = np.gradient(L[:, :2], axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N_ = np.c_[-T[:, 1], T[:, 0]]; off = np.clip(aa / 78, 0, 1); pp = L[None, :, :2] + N_[None] * (L[None, :, 2:] * off[:, :, None]); sp = smp(img("ref6"), pp[..., 0], pp[..., 1])[..., :3]; sp = sp * (C[:, i0:i1].mean() / sp.mean()) ** .8; k_ = np.arange(n_) / n_; wz = ((1 - st(aa, 46, 64)) * st(k_, 0, .14)[None] * (1 - st(k_, .92, 1))[None])[..., None]; C[:, i0:i1] = C[:, i0:i1] * (1 - wz) + sp * wz
    PG[nm] = tone(C, 1.05, 1.08)
Q_ = geo.spline(np.array(geo.WARM, float), 400); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(geo.WQ(Q_[:, 0], Q_[:, 1], Q_[:, 3]), axis=0), axis=1))]; h, w = 420, 2720; tt = np.linspace(0, 1, w); ga = np.interp(tt, np.linspace(0, 1, 400), Q_[:, 2] / 100 * math.pi); sa = np.interp(tt, np.linspace(0, 1, 400), np.r_[0, np.cumsum(np.hypot(np.diff(L_), np.diff(Q_[:, 2] / 100)))])      # over the round end of the shoulder too
PG["arm"] = skinlike(layk(sa, ((np.arange(h) + .5) / h)[:, None] * np.ones((1, w)), ga, 1.45, .1), .83 * BT * (.72 + .28 * sc.pearl(drift(h, w, 3, .6) + .2) / .86)); keep("arm"); np.savez(D + "sheet.npz", sheet=SH.astype("f"), px=PX, **WHERE)
def strip(I, line, hw, w, h): L = geo.spline(np.c_[np.array(line, float), hw], w); T = np.gradient(L[:, :2], axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]; u = (np.arange(h) + .5) / h * .86; p = L[None, :, :2] + N[None] * (L[None, :, 2:] * u[:, None, None]); return smp(I, p[..., 0], p[..., 1])[..., :3]
# ---- foot: broad plates on top, pebbles on the sides, soft wrinkled pads below (colours read from refs/feet.jpg)
def footskin(h, w, plate, across, soft, su, sv, pads=None):
    """plate = plate count along the top, across = share of the girth they cover, soft = where the pads begin, su sv = pebble size in pixels, pads = centres of the soft pads (u, v, size)"""
    U, V_ = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); grow = 1 - .35 * st(V_, across, soft); e, r = sc.pebbles(U * w / su, V_ * h / sv); dr = drift(h, w, 3, .5); C0 = np.array((.83, .775, .785)) * (1 - st(V_, across + .02, soft)[..., None] * (.03, .07, .05)) * (.95 + .10 * r)[..., None]; C0 = C0 * .80 + sc.pearl(dr + r * .5) * .8 * .20; m_ = st(e, .0, .10); C0 = C0 * (.85 + .15 * m_ + .05 * st(e, .12, .4))[..., None]
    lq = V_ / across; x = U * plate - .42 * np.minimum(lq, 1.1) ** 2.2; f = x - np.floor(x); k = np.floor(x); C1 = np.array((.83, .815, .805)) * .62 + sc.pearl(U * .9 + .35 * sc.rnd(k, k * 0) + .35 * lq + dr) * .33; rim = np.maximum(st(f, .90, .98), st(lq, .90, .99)); C1 = C1 * (.92 + .13 * st(f, .1, .8) - .16 * np.exp(-f / .06))[..., None] + (.06 * np.exp(-((f - .84) / .035) ** 2) * (lq < .9))[..., None]; C1 = C1 * (1 - .5 * rim[..., None]) + np.array((.50, .41, .40)) * .5 * rim[..., None]; h1 = .9 * np.minimum(f * 3, 1) * (1 - rim) + .3 * (1 - lq ** 2)
    if pads: e2, r2_ = sc.pebbles(U * w / 52, V_ * h / 40, 7); n2 = st(e2, 0, .08); C1 = (np.array((.83, .815, .805)) * .62 + sc.pearl(dr + U + .3 * r2_) * .33) * (.80 + .20 * n2 + .08 * st(e2, .1, .4))[..., None]; h1 = .7 * st(e2, 0, .3); lq = V_ / (.40 + .06 * np.sin(U * 21))
    b = st(V_, soft, soft + .12)[..., None]; wr = np.exp(-(drift(h, w, 13, 1.) / .07) ** 2)
    if pads is None: fold = np.exp(-(((U - .46) / .018) ** 2)) + np.exp(-(((U - .69) / .018) ** 2)) + np.exp(-(((U - .12) / .02) ** 2)); D = np.zeros_like(U)
    else: ds = np.sort(np.stack([np.hypot((U - a) * 1.0, (V_ - c) * 1.15) / s for a, c, s in pads]), 0); fold = np.exp(-((ds[1] - ds[0]) / .10) ** 2) + .4 * st(ds[0], 1., 1.5); D = 1 - np.clip(ds[0], 0, 1.2) ** 2
    cp = np.array((.80, .705, .675)) + .035 * D[..., None] - (.035 * wr)[..., None] - (.17 * np.clip(fold, 0, 1))[..., None] * (.9, 1.1, 1.); C = np.where((lq < 1)[..., None], C1, C0) * (1 - b) + cp * b; return C, np.where(lq < 1, h1 * 6 + 1.5, m_ * 2.2) * (1 - b[..., 0]) + (3 * D - 3 * np.clip(fold, 0, 1) - .7 * wr) * b[..., 0]
FT = img("feet"); yy, xx = np.mgrid[0:460, 0:520]; e_, r_ = sc.pebbles(xx / 25., yy / 23.); e_ = blur(e_, 2); d_ = drift(460, 520, 5, .5)
PB = np.array((.835, .80, .80)) * .70 + sc.pearl(d_ + r_ * .45) * .30; PB = PB * (.81 + .13 * st(e_, .02, .16) + .10 * st(e_, .12, .42) + .07 * (r_ - .5) + .10 * drift(460, 520, 60, 1.))[..., None]; PB = np.clip(PB * (1 - .10 * (1 - st(e_, .02, .16)))[..., None] + (.03 * (1 - st(e_, .02, .16)))[..., None] * (1, .4, .2), 0, 1)      # rounded pebbles, soft gaps
def foot(old, h, w, top, across, soft_):
    V_ = ((np.arange(h) + .5) / h)[:, None] * np.ones((1, w)); a = st(V_, across - .03, across + .03)[..., None]; b = st(V_, soft_, soft_ + .14)[..., None]; return (top * (1 - a) + PB[:h, :w] * a) * (1 - b) + old * b
PG["toe"], HG["toe"] = footskin(300, 460, 9, .30, .68, 27, 24); PG["palm"], HG["palm"] = footskin(460, 520, 7, .20, .76, 26, 24, [(.20, .90, .15), (.42, .93, .13), (.60, .84, .12), (.66, .97, .11), (.86, .82, .11), (.88, .97, .11)])
n_ = 104; tp = strip(FT, [(733, 155), (727, 178), (723, 200), (718, 223), (710, 247), (698, 275)], [15, 15, 14.5, 14, 13.5, 13], 460, n_)[..., :3]; tp = np.clip(tp / np.maximum(blur(tp.mean(-1), 60), .1)[..., None] * .83, 0, 1); top = np.zeros((300, 460, 3)) + tp[-1:]; top[:n_] = tp; PG["toe"] = foot(PG["toe"], 300, 460, top, .31, .70)
yy, xx = np.mgrid[0:460, 0:520]; top = smp(SH, 40 + xx * 1.15, 30 + yy * 1.15) * 1.03 * BT; PG["palm"] = foot(PG["palm"], 460, 520, top, .36, .76)
for k, e_ in (("palm", 1 - st(np.arange(520.), 25, 85)), ("toe", st(np.arange(460.), 435, 455))): z = PG[k]; PG[k] = z * (1 - e_[None, :, None]) + np.dstack([blur(z[..., i], 34) for i in range(3)]) * e_[None, :, None]      # the closed ends: plain skin, no lines running to a point
del HG["toe"], HG["palm"]
uC, vC = np.meshgrid((np.arange(260) + .5) / 260, (np.arange(90) + .5) / 90); PG["claw"] = np.stack([np.interp(uC, (0, .16, .42, .75, 1), z) for z in ((.60, .70, .83, .90, .93), (.48, .58, .75, .845, .885), (.53, .61, .68, .765, .82))], -1) * (1 + .035 * np.sin(vC * 42 + 2 * np.sin(uC * 3)) * (1 - uC))[..., None] * (1 - .10 * vC)[..., None]; PG["white"] = np.zeros((32, 32, 3)) + (.965, .935, .90)
# ---- head skin: refs/mouth1.jpg, front and side view on one grid, so every detail (two nostrils!) lands once
import headgeo as hg
M1 = img("mouth1"); side_ = lambda x, y: smp(M1, 362 + (x - 486) / 1.055, 187 + (y - 209) / 1.055)[..., :3]; front_ = lambda l, y: smp(M1, 168 - l / 1.055, 185 + (y - 209) / 1.055)[..., :3]
w, h = 1100, 1100; X, Y, L = hg.head_grid(); vv = np.r_[np.linspace(0, .62, hg.NU), np.linspace(.625, 1, hg.NL)]
def up(Z):
    v = (np.arange(h) + .5) / h; a = np.stack([np.interp(v, vv, z) for z in Z]); u = (np.arange(w) + .5) / w * (len(Z) - 1); i = np.clip(u.astype(int), 0, len(Z) - 2); f = (u - i)[:, None]; return (a[i] * (1 - f) + a[i + 1] * f).T
X, Y, L = map(up, (X, Y, L)); Q = np.stack((X, Y, L), -1); N = np.cross(np.gradient(Q, axis=1), np.gradient(Q, axis=0)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; N *= np.where(N[h // 3:h // 2, :, 2].mean() < 0, -1, 1); N = np.dstack([blur(N[..., k], 9) for k in range(3)])
wf = st(np.maximum(-N[..., 0], -N[..., 1]) - 1.15 * np.abs(N[..., 2]), -.05, .25) * (1 - st(X, 600, 640)); wf *= 1 - st(X, 522, 531) * (Y > 238); wf = blur(wf, 5); low = (np.arange(h) + .5)[:, None] / h > .622
nos = np.clip(1.25 - np.hypot((X - 508) / 21, (Y - 259) / 24), 0, .2) / .2; wf = np.maximum(wf, st(nos, 0, 1)); eye = np.exp(-((X - 602) / 24) ** 2 - ((Y - 209) / 14) ** 2); wf *= 1 - np.clip(eye * 2.2, 0, 1)
def clean(c, m): return fill(c, ~m)
sg = lambda x, y, K, r: np.minimum.reduce([(lambda e, t: np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1]))(np.subtract(b, a), np.clip(((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), 0, 1)) for a, b in zip(K, K[1:])]) < r
gx, gy = np.meshgrid(np.arange(478, 760, .5), np.arange(90, 345, .5)); SI = side_(gx, gy); bad = sg(gx, gy, [(534, 267), (560, 268), (577, 276), (592, 291), (612, 312)], 7.5) | ((gx > 655) & (gy < 212)) | (gy < 205 - (gx - 545) * .75); bad |= (SI[..., 2] - SI[..., 0] > .012) & (SI.max(-1) - SI.min(-1) < .05) & (SI.mean(-1) > .80) & ((gy < 262 - (gx - 480) * .5) | (gy > 296) | (gx < 490)); bad |= gy > 299 + 14 * st(gx, 500, 530) - 16 * st(gx, 545, 600) ; SI = clean(SI, bad)
fx, fy = np.meshgrid(np.arange(0, 100, .5), np.arange(90, 345, .5)); FI = front_(fx, fy); FI = clean(FI, sg(fx, fy, [(35, 263), (52, 262), (66, 272), (80, 290), (92, 305)], 5.5) | (fy > 303) | ((fx > 34) & (fy > 232)))
sd = smp(SI, (X - 478) * 2, (Y - 90) * 2); fr = smp(FI, np.minimum(L, np.where(X < 545, 34, 99)) * 2, (Y - 90) * 2); lowf = lambda c: np.dstack([blur(c[..., k], 70) for k in range(3)]); fr = np.clip(fr * np.clip(lowf(sd) / lowf(fr), .85, 1.18), 0, 1); C = sd * (1 - wf[..., None]) + fr * wf[..., None]
yy, xx = np.mgrid[0:h, 0:w]; dq = np.linalg.norm(np.diff(Q, axis=0), axis=-1); dq = np.stack([blur(np.repeat(z[None], 3, 0), 40)[1] for z in dq]); ar = np.r_[np.cumsum(dq[::-1], 0)[::-1], np.zeros((1, w))]; JC = smp(SH, (X - 478) * 6.2 + 300, np.minimum(np.where(yy < 684, ar - ar[684:685], ar), 190) * 6.2 + 20) * 1.02 * BT      # at true size: length from the front, girth from the middle line below
print('TEX jaw half girth', ar[684].min(), ar[684].max()); und = low * st(N[..., 1] - .55 * np.abs(N[..., 2]), .0, .35); und = np.maximum(blur(und.astype("d"), 10) * low, 0); back = st(X, 660, 700) * (Y < 262); mix = np.clip(np.maximum(und, back), 0, 1)[..., None]; C = C * (1 - mix) + JC * mix; lv = (np.arange(h)[:, None] + .5) / h; rimw = (low * (1 - st(lv, .63, .675)) * (1 - st(X, 600, 660)))[..., None] * .85; C = C * (1 - rimw) + np.array((.80, .66, .66)) * rimw; PG["skin"] = tone(C, 1.25, 1.06, (1.0, 1.0, 1.0))
# ---- inside of the mouth, teeth, tongue: colours measured from the open-mouth views; u runs from the throat to the lips' front
gr = lambda *K: (lambda t: np.stack([np.interp(t, [k[0] for k in K], [k[1][c] for k in K]) for c in range(3)], -1)); mU, mV = np.meshgrid((np.arange(500) + .5) / 500, (np.arange(260) + .5) / 260); r0 = np.random.RandomState(8); mot = lambda h_, w_, r, k: (lambda z: k * z / z.std())(blur(r0.randn(h_, w_), r))[..., None]
lipc = [(0, (.60, .53, .55)), (.12, (.74, .60, .60)), (.24, (.78, .56, .56)), (.36, (.72, .46, .47)), (.5, (.70, .42, .42))]
C = gr(*lipc, (.68, (.60, .34, .34)), (1, (.55, .30, .30)))(mV); rib = np.sin((mU * 34 + 1.6 * (1 - mV) ** 2 * 3) * 2) ; C *= (1 + .13 * rib * st(mV, .5, .72))[..., None]; C *= (.62 + .38 * st(mU, .0, .32))[..., None]; PG["palate"] = np.clip(C + mot(260, 500, 5, .012), 0, 1)
C = gr(*lipc, (.7, (.52, .28, .29)), (1, (.50, .27, .28)))(mV); C *= (.35 + .65 * st(mU, .02, .5))[..., None]; PG["mfloor"] = np.clip(C + mot(260, 500, 5, .012), 0, 1)
C = gr((0, (.45, .24, .25)), (.45, (.66, .45, .46)), (1, (.80, .62, .60)))(mU) * (1 + .07 * np.sin(mV * 40 + 3 * np.sin(mU * 5)) * (.4 + mU))[..., None]; PG["cheek"] = np.clip(C + mot(260, 500, 4, .012), 0, 1); PG["throat"] = np.zeros((32, 32, 3)) + (.27, .115, .125)
C = gr((0, (.42, .20, .21)), (.3, (.64, .37, .38)), (.8, (.80, .53, .53)), (1, (.84, .60, .59)))(mU) * (1 - .22 * np.exp(-(mV / .06) ** 2))[..., None] * (1 - .30 * st(mV, .55, .95))[..., None]; PG["tongue"] = np.clip(C + mot(260, 500, 1, .018) + mot(260, 500, 9, .012), 0, 1)
C = gr((0, (.80, .66, .56)), (.18, (.90, .82, .72)), (.6, (.955, .92, .85)), (1, (.97, .95, .91)))(mU[:60, :160] * 500 / 160) * (1 + .03 * np.sin(mV[:60, :160] * 260 / 60 * 25))[..., None]; PG["tooth"] = np.clip(C, 0, 1)
# ---- flat pages
PG["ear"] = tone(fill(side_(*np.meshgrid(np.arange(640, 800, .3), np.arange(100, 210, .3))), geo.inside(np.stack([g.ravel() for g in np.meshgrid(np.arange(640, 800, .3), np.arange(100, 210, .3))], 1), hg.EAR).reshape(367, -1)), 1.15)
# ---- feathers, hair and horn, painted from the sheets' colours
rs = np.random.RandomState(4)
def noise(h, w, ry, rx): H_, W_ = h, w; h, w = h + 6 * ry, w + 6 * rx; z = rs.randn(h, w); z = box(box(z, ry, 0), rx, 1); z = box(box(z, ry, 0), rx, 1); z = z[3 * ry:3 * ry + H_, 3 * rx:3 * rx + W_]; return np.clip(z / (z.std() + 1e-9), -1.8, 1.8)
def pearl(h, w, ry, rx, k): a, b = noise(h, w, ry, rx), noise(h, w, ry, rx); return k * np.stack((a, -.12 * a + .30 * b, .85 * b), -1)      # soft pink / mint / lilac / gold drift
fh, fw = 200, 1200; F = []
for q in range(4):
    v = (np.arange(fh) + .5) / fh * 2 - 1; u = (np.arange(fw) + .5) / fw; U, V_ = np.meshgrid(u, v); s_ = np.abs(V_); base = np.array((.945, .915, .89)) * (1 - U[..., None]) + np.array((.955, .935, .915)) * U[..., None]
    barb = (U * fw - s_ * 95) ; line = noise(1, 4000, 0, 2)[0][(barb + 1200 + 700 * (V_ > 0)).astype(int) % 4000]; C = base + pearl(fh, fw, 24, 90, .014) * np.array((1, .9, 1.15))* (.5 + .9 * U[..., None]) + (line * .017 * (.35 + s_))[..., None]
    C *= (1 - .22 * (1 - st(U, .10, .62)) - .06 * s_ ** 2)[..., None] * np.array((1, .985, .975)); C += (.10 * np.exp(-((s_ - .93) / .045) ** 2))[..., None]; C *= (1 - .42 * np.exp(-((s_ - 1.0) / .040) ** 2) - .14 * np.exp(-((V_ - .07) / .025) ** 2) * (1 - U * .7))[..., None]; C += (.12 * np.exp(-(V_ / .028) ** 2))[..., None] * np.array((1, .95, .85)); C *= (1 - .22 * st(U, .985, 1))[..., None]; F.append(C)
F = [f * (sc.pearl(.13 * noise(fh, fw, 50, 160) + .75 * np.linspace(0, 1, fw)[None] + .23 * q) / .90 * (1.015, .995, .985)) ** (.10 + .15 * st(np.linspace(0, 1, fw), .45, .8))[None, :, None] for q, f in enumerate(F)]; PG["feather"] = np.concatenate(F) * .92; Uc = np.linspace(0, 1, fw)[None, :, None]; PG["covert"] = np.concatenate([f * (np.array((.91, .905, .95)) * (1 - st(Uc, .1, .9)) + np.array((.985, .98, .995)) * st(Uc, .1, .9)) * (1 - .15 * np.clip((np.abs(np.linspace(-1, 1, f.shape[0])) - .62) / .30, 0, 1) ** 2)[:, None, None] * (1 - .13 * st(Uc, .84, .98)) * (1 - .05 * (1 - st(Uc, .25, .7))) for f in F])[::2, ::2] * 1.0      # shaded rim, so the rows stay apart
U, V_ = np.meshgrid((np.arange(700) + .5) / 700, (np.arange(200) + .5) / 200); s_ = np.abs(V_ * 2 - 1); C = gr((0, (.72, .71, .77)), (.18, (.87, .86, .90)), (.45, (.945, .93, .915)), (1, (1.0, .975, .92)))(U) + (noise(200, 700, 1, 90) * .030)[..., None] + pearl(200, 700, 14, 60, .035) * (1.2 - U)[..., None]; C += (.06 * np.exp(-(s_ / .10) ** 2) * (1 - U))[..., None]; C *= (1 - .16 * st(s_, .80, 1.) * (1 - .5 * U))[..., None]; C *= (.70 + .30 * st(U, .0, .16))[..., None]; PG["spike"] = C
C = (np.array((.72, .73, .84)) * (1 - st(U, 0, .45))[..., None] + np.array((.95, .92, .86)) * st(U, 0, .45)[..., None]) + pearl(200, 700, 16, 40, .014) + (noise(200, 700, 3, 90) * .035)[..., None]; PG["horn"] = C
U, V_ = np.meshgrid((np.arange(500) + .5) / 500, (np.arange(270) + .5) / 270); fr_ = np.interp(U, (0, .24, .47, .66, .85, 1), (.70, .65, .56, .32, .11, .04)); e_ = np.clip((V_ - fr_) / .30, 0, 1)[..., None]; PG["membrane"] = np.array((.95, .90, .82)) * (1 - e_) + np.array((.80, .73, .71)) * e_ + pearl(270, 500, 30, 40, .018) + (noise(270, 500, 2, 60) * .010)[..., None]      # golden front edge, rosy shade by the arm
PG["fin"] = np.full((330, 900, 3), .85)      # back and elbow fins: painted in real.py
PG["eye"] = np.zeros((420, 420, 3)) + .5; PG["lid"] = np.zeros((130, 320, 3)) + .7      # painted in real.py
z = PG["skin"]; k = 1.4; yy, xx = np.mgrid[0:int(z.shape[0] * k), 0:int(z.shape[1] * k)]; PG["skin"] = smp(z, (xx + .5) / k - .5, (yy + .5) / k - .5)      # room for fine scales on the face
# ---- pack
A = 4096; AT = np.zeros((A, A, 3)) + .8; NM = np.zeros((A, A, 3)) + (.5, .5, 1); EM = np.zeros((A, A, 3)); RECT = {}; cx = cy = rowh = 0; pad = 12
for k in sorted(PG, key=lambda k: -PG[k].shape[0]):
    c = np.clip(PG[k], 0, 1); hh, ww = c.shape[:2]
    if cx + ww + 2 * pad > A: cx, cy, rowh = 0, cy + rowh, 0
    assert cy + hh + 2 * pad <= A, (k, cy, hh); lum = c.mean(-1); hgt = blur(lum, 2) - blur(lum, 14); amp = {"spine": 9, "fleg": 12, "hleg": 12, "skin": 7, "arm": 9, "toe": 6, "palm": 6, "feather": 6, "covert": 6, "spike": 7, "palate": 6, "tongue": 5, "horn": 6}.get(k, 4); gyy, gxx = np.gradient(hgt); gyy, gxx = np.gradient(blur(HG[k], 1)) if k in HG else (gyy, gxx); amp = 1.1 if k in HG else amp; nn = np.dstack((-gxx * amp, gyy * amp, np.ones_like(hgt))); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); e = c * {"spike": .22, "palate": .62, "mfloor": .15, "cheek": .02, "throat": .0, "tongue": .03, "tooth": .08, "feather": .28, "covert": .26, "membrane": .16, "toe": .24, "palm": .24, "horn": .20, "claw": .10, "white": .2, "fin": .2}.get(k, .16)
    P2 = lambda z: np.pad(z, ((pad, pad), (pad, pad), (0, 0)), mode="edge"); sl = (slice(cy, cy + hh + 2 * pad), slice(cx, cx + ww + 2 * pad)); AT[sl] = P2(c); NM[sl] = P2(nn * .5 + .5); EM[sl] = P2(e); RECT[k] = ((cx + pad) / A, (cy + pad) / A, ww / A, hh / A); cx += ww + 2 * pad; rowh = max(rowh, hh + 2 * pad)
def save(n, a): h, w = a.shape[:2]; i = bpy.data.images.new(n, w, h); i.colorspace_settings.name = "sRGB" if n != "base_normal" else "Non-Color"; i.pixels.foreach_set(np.dstack((a, np.ones((h, w))))[::-1].astype("f").ravel()); i.filepath_raw = D + n + ".png"; i.file_format = "PNG"; i.save()
save("base_color", AT); save("base_normal", NM); import json; json.dump(RECT, open(D + "rect.json", "w")); print("TEX pages", {k: PG[k].shape[:2] for k in PG}, "used rows", cy + rowh)
