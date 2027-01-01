"""Hair from thin see-through cards. Every lock of headgeo.py and the tuft round the tail tip becomes a bundle of cards that wraps its path; the mean path of each group becomes a chain of hair bones."""
import numpy as np, math, zlib
K = 12; COLS = 8          # points along a card; pictures of strands side by side in hair_color.png (0-3 full, 4-5 loose, 6-7 a few single hairs)
BONES = {"crown": 3, "manC": 3, "manL": 3, "manR": 3, "cheekL": 2, "cheekR": 2, "chopL": 2, "chopR": 2, "beard": 2, **{f"nk{k}{s}": 3 for k in range(4) for s in "LR"}, **{f"tuft{k}": 3 for k in range(5)}}
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def at(C, s):
    """points of the path C at shares s of its length; beyond the end it runs straight on"""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; x = np.asarray(s) * d[-1]; p = np.stack([np.interp(x, d, C[:, k]) for k in range(3)], 1); return p + np.maximum(x - d[-1], 0)[:, None] * unit(C[-1] - C[-2])
def smooth(C, n=25):
    from geo import spline; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; return spline(np.c_[d, 0 * d, C], n)[:, 2:]
def bundle(M, name, C, w, chain, out, cards=6, jw=None, loose=.06):
    """C path in metres (its left, forward, up), w half width of the lock, chain = {bone chain: share}, out = direction away from the body"""
    rs = np.random.RandomState(zlib.crc32(name.encode())); C = smooth(np.asarray(C, float)); T = unit(np.gradient(C, axis=0)); N = np.empty_like(T); N[0] = unit(np.asarray(out, float) - T[0] * (T[0] @ out))
    for i in range(1, len(C)): N[i] = unit(N[i - 1] - T[i] * (T[i] @ N[i - 1]))
    S_ = np.cross(T, N); t = np.linspace(0, 1, K) ** .92; L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum(); V, F, UV, NR, HT = [], [], [], [], []; a0 = rs.uniform(0, 6.28); g = np.linspace(0, 1, len(C)); pick = lambda A, s: unit(np.stack([np.interp(np.minimum(s, 1), g, A[:, k]) for k in range(3)], 1))
    for i in range(cards):
        free = i >= 2 and rs.rand() < loose; ln = 1.02 if i == 0 else rs.uniform(.70, 1.08) if free or name.startswith("beard") else rs.uniform(.88, 1.03); s = t * ln; q = at(C, s); n_, s_, t_ = pick(N, s), pick(S_, s), pick(T, s); a = a0 + 6.283 * (i + rs.uniform(-.3, .3)) / cards; far = rs.uniform(.5, 1.) if cards > 1 else 0; r = w * np.interp(t, (0, .14, .36, .6, .82, 1), (.62, 1, .92, .58, .25, .04) if name.startswith("beard") else (.62, 1, 1, .76, .40, .05)); ca, sa = math.cos(a), math.sin(a)
        c = q + (r * far * .80)[:, None] * (s_ * ca + n_ * sa * .8) + (L * (.045 if free else .010) * t ** 1.3 * np.sin(2 * math.pi * rs.uniform(.6, 1.5) * t + rs.uniform(0, 6.28)))[:, None] * (s_ * rs.normal() + n_ * rs.normal() * .6) + ((t ** 1.6 * L * rs.uniform(.03, .13)) if free else 0 * t)[:, None] * (s_ * ca + n_ * sa)
        rd = unit(s_ * ca + n_ * (sa + .25)); tw = rs.normal(0, .30) + rs.normal(0, .25) * t; W = unit(np.cross(t_, rd)); W = W * np.cos(tw)[:, None] + np.cross(t_, W) * np.sin(tw)[:, None]; hw = r * (.50 if free else .66) + .0042 * np.interp(t, (0, .2, .7, 1), (.6, 1, .9, .25)); k = len(V) and sum(len(v) for v in V)
        V.append(np.stack((c - W * hw[:, None], c + W * hw[:, None]), 1).reshape(-1, 3)); nn = np.cross(W, t_); nn = unit(nn * np.sign((nn * rd).sum(1))[:, None] * .55 + rd * .45 + unit(np.asarray(out, float)) * .30); NR.append(unit(np.stack((nn - W * .55, nn + W * .55), 1)).reshape(-1, 3)); F += [(k + 2 * j, k + 2 * j + 2, k + 2 * j + 3, k + 2 * j + 1) for j in range(K - 1)]
        u = (rs.choice((6, 7)) if free else rs.choice((0, 1, 2, 3)) if i < cards * .6 else rs.choice((2, 3, 4, 5))); f = rs.rand() < .5; x0, x1 = (u + .02) / COLS, (u + .98) / COLS; UV.append(np.stack(np.broadcast_arrays(np.array((x1, x0) if f else (x0, x1))[None], t[:, None]), -1).reshape(-1, 2)); HT.append(np.repeat(np.minimum(s, 1), 2))
    M.add(name, np.concatenate(V), F, np.concatenate(UV), "hair", mirror=False); M.parts[-1].update(nrm=np.concatenate(NR), ht=np.concatenate(HT), chain=chain, hjaw=jw, root=C[0])
    for c, x in chain.items(): M.paths.setdefault(c, []).append((x * w * L, at(C, np.linspace(0, 1, BONES[c] + 1))))
def chains(M): return {c: (sum(x * p for x, p in q) / sum(x for x, _ in q)) for c, q in M.paths.items()}
def vane(M, name, C, w, chain, out, n=10, vid=0):
    """one feather of the tail plume along the path C: two thin curved sheets, thick along the shaft and sharp at the edges; it swings with the same bones as the hair round it"""
    C = at(smooth(np.asarray(C, float)), 1 - (1 - np.linspace(0, 1, n)) ** 1.25); T = unit(np.gradient(C, axis=0)); N = unit(out - T * (T @ np.asarray(out, float))[:, None]); S = np.cross(T, N); t = np.linspace(0, 1, n); r = w * np.interp(t, (0, .12, .35, .6, .85, 1), (.30, .70, 1., .92, .46, .02)); th = .0075 * (1 - t) + .0012
    P = np.stack((C - S * r[:, None] - N * (r * .16)[:, None], C + N * th[:, None], C + S * r[:, None] - N * (r * .16)[:, None]), 1); Q = P.copy(); Q[:, 1] = C - N * (th * .6)[:, None]; up = np.stack([unit(N - S * .30), N, unit(N + S * .30)], 1); V = np.concatenate((P, Q[:, ::-1]), 1); nr = np.concatenate((up, -up[:, ::-1]), 1); v = np.array((0, .5, 1, 1, .5, 0))
    F = [f for f in __import__("geo").grid(n, 6) if f[0] % 6 != 2]; uv = np.stack(np.broadcast_arrays(t[:, None] * .996 + .002, (v[None] * .92 + .04 + vid) / 4), -1); o = nr.reshape(-1, 3); M.add("hair" + name, V, F, uv, "feather", mirror=False, out=np.stack((-o[:, 1], -o[:, 2], o[:, 0]), 1)); L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum()
    M.parts[-1].update(nrm=o, ht=np.repeat(t, 6), chain=chain, hjaw=None, root=C[0])
    for c, x in chain.items(): M.paths.setdefault(c, []).append((x * w * L, at(C, np.linspace(0, 1, BONES[c] + 1))))
def tuft(M):
    """long pointed wisps all round the last part of the tail, like a flame: short ones in front, the longest at the very tip"""
    from geo import A3; rs = np.random.RandomState(24); k = 0
    X = np.array([(548, 666.5, 7.4), (560, 665, 6.5), (585, 663.5, 5.0), (612, 671.5, 3.0), (628, 679.5, 1.0)]); axis = lambda x: (np.interp(x, X[:, 0], X[:, 1]), np.interp(x, X[:, 0], X[:, 2]))
    for i, (x, n, ln, flare) in enumerate([(552, 4, .30, 58), (567, 5, .36, 56), (582, 5, .44, 52), (596, 5, .52, 46), (608, 4, .60, 40), (618, 4, .68, 30), (625, 3, .78, 17), (627, 2, .92, 4)]):
        for j in range(n):
            a = 2 * math.pi * (j + .5 * (i % 2) + rs.uniform(-.22, .22)) / n; y, r = axis(x); up, side = math.cos(a), math.sin(a); R0 = unit(np.array((side * .62, 0, up + .12))); B = unit(np.array((0, -1., -.10))); p = A3(x, y, 0) + R0 * r * .0078; L = ln * rs.uniform(.82, 1.18); m = 12; s = np.linspace(0, 1, m); f0 = math.radians(flare * rs.uniform(.8, 1.25) * (1 - .75 * max(0, -up))); w_ = rs.uniform(.8, 1.15); ph = rs.uniform(-.35, .35); sg = 1
            ang = f0 * (1 - s) ** 1.6 + -math.radians(26) * np.sin(math.pi * np.minimum(s * 1.25, 1)) * s ** .5 + math.radians(70) * np.clip((s - .42) / .58, 0, 1) ** 1.4 * (.75 + .35 * up); sw = math.radians(12) * np.sin(2 * math.pi * (.7 * s + rs.rand())) * s; d = B * np.cos(ang)[:, None] + R0 * np.sin(ang)[:, None] + np.cross(B, R0) * np.sin(sw)[:, None]; d = unit(d); d[:, 2] += .10 * s * (up > 0) ; C = p + np.r_[[(0, 0, 0)], np.cumsum((d[1:] + d[:-1]) / 2, axis=0)] * L * 1.15 / (m - 1)
            q = (a / (2 * math.pi) * 5) % 5; k0, u = int(q), q % 1; ch = {f"tuft{k0}": 1 - u, f"tuft{(k0 + 1) % 5}": u}; w = .062 * rs.uniform(.85, 1.15) * (.80 + .35 * ln); vane(M, f"plume{k}", C, .026 + .022 * ln, ch, R0, vid=k % 4)      # feathers all round, large ones at the very tip
            bundle(M, f"hair_tuft{k}", C + R0 * .010, w * .62, ch, R0, 3, loose=.0)
            for e in range(1 if k % 2 else 0): f_ = rs.uniform(.72, 1.05); D_ = C - C[0]; tt = s ** 1.2 * L; E_ = C[0] + D_ * f_ + np.outer(tt * rs.normal(0, .10), np.cross(B, R0)) + np.outer(tt * rs.normal(.03, .09), R0) + np.outer(L * .035 * np.sin(2 * math.pi * (1.1 * s + rs.rand())) * s, R0); bundle(M, f"hair_tuft{k}s{e}", E_, w * rs.uniform(.38, .6), ch, R0, 3, loose=.2)
            k += 1
