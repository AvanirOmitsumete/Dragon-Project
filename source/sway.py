"""Tail, hair and whiskers: chains of bones that lag behind the body, feel wind and weight, and are pushed out of it. Runs at 6 steps per frame; loops are run until they repeat."""
import math, numpy as np
SUB = 6; I3 = np.eye(3)
def exp(v):
    a = np.linalg.norm(v, axis=-1)[..., None, None]; k = v / (a[..., 0] + 1e-12); x = np.zeros(v.shape[:-1] + (3, 3)); x[..., 0, 1], x[..., 0, 2], x[..., 1, 0], x[..., 1, 2], x[..., 2, 0], x[..., 2, 1] = -k[..., 2], k[..., 1], k[..., 2], -k[..., 0], -k[..., 1], k[..., 0]
    return I3 + np.sin(a) * x + (1 - np.cos(a)) * (x @ x)
def log(R): a = np.arccos(np.clip((np.trace(R, axis1=-2, axis2=-1) - 1) / 2, -1, 1))[..., None]; w = np.stack((R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]), -1); return w * np.where(a < 1e-5, .5, a / (2 * np.sin(np.maximum(a, 1e-5))))
def between(a, b):
    """smallest turn that takes direction a to b"""
    v = np.cross(a, b); s = np.linalg.norm(v, axis=-1, keepdims=True); return exp(v / (s + 1e-12) * np.arctan2(s, (a * b).sum(-1, keepdims=True)))
def wind(p, t, T, w):
    """steady wind plus gusts that travel backwards along the dragon and repeat after T seconds"""
    y = p[:, 1] + .35 * p[:, 2]; x = p[:, 0]; g = np.zeros_like(p); g[:] = (w[0], w[1], 0)
    for hz, k, ph, d in ((.18, .25, 0., (.35, .9, .1)), (.42, .5, 1.7, (-.6, .5, .15)), (.95, .8, 4.1, (.7, .25, .35)), (1.6, 1.1, 2.6, (-.45, .2, .45)), (2.6, 1.5, 5.2, (.4, .1, -.3))): g += np.sin(2 * math.pi * (max(1, round(hz * T)) * t / T - k * y + .3 * x) + ph)[:, None] * np.array(d) * w[2]
    return g
def run(A, soft, MOVES, WIND, fk, ix, P, H, E, bumps, FPS):
    bone, prv, lvl, om, ze, air, sag, rr, lim, root, rest = [[] for _ in range(11)]; ch = []
    for nm, c in soft.items():
        b = [ix[n] for n in c["bones"]]; k0 = len(rest); rest.append(H[b[0]]); root.append(k0); n = len(b); ch.append((nm, b, k0))
        for lst in (bone, prv, lvl): lst.append(b[0] if lst is bone else k0 if lst is prv else 0)
        for lst in (om, ze, air, sag, rr, lim): lst.append(0.)
        for j, i in enumerate(b):
            u = j / max(n - 1, 1); rest.append(E[i]); bone.append(i); prv.append(k0 + j); lvl.append(j + 1); om.append(c["stiff"][0] * (c["stiff"][1] / c["stiff"][0]) ** u); ze.append(c["damp"]); air.append(c["air"]); sag.append(c["sag"]); rr.append(c["r"][j] if isinstance(c.get("r"), tuple) else c.get("r", .02)); lim.append(math.radians(c.get("bend", 55)))
    bone, prv, lvl, root = map(np.array, (bone, prv, lvl, root)); om, ze, air, sag, rr, lim = [np.array(v)[:, None] for v in (om, ze, air, sag, rr, lim)]; rest = np.array(rest); free = lvl > 0; Ln = np.linalg.norm(rest - rest[prv], axis=1)[:, None]; levels = [np.flatnonzero(lvl == l) for l in range(1, lvl.max() + 1)]; par = np.array([P[bone[r]] for r in root])[np.searchsorted(root, np.arange(len(rest)), side="right") - 1]
    if bumps: cb = np.array([ix[b[0]] for b in bumps]); ca, cz = [np.array([b[i] for b in bumps], float) for i in (1, 2)]; cr = np.array([b[3] for b in bumps])
    def near(p, a, z): d = z - a; u = np.clip(((p[:, None] - a) * d).sum(-1) / ((d * d).sum(-1) + 1e-12), 0, 1); v = p[:, None] - a - u[..., None] * d; return v, np.linalg.norm(v, axis=-1)
    if bumps: need = np.minimum(cr + rr, near(rest, ca, cz)[1] * .97); need[~free] = 0        # what already lies closer in the rest pose may stay there
    at = lambda D, i, p: (lambda d: np.einsum("fkab,kb->fka", d[..., :3, :3], p) + d[..., :3, 3])(D[:, i])
    first = {}
    for name, N, _, loop in MOVES:
        T, loc, rib = A[name]; D = fk(T, loc); G = at(D, bone, rest); up = D[:, par][..., :3, 2]; w0 = WIND[name]
        if bumps: CA, CZ = at(D, cb, ca), at(D, cb, cz)
        sec = (N - 1) / FPS; per = sec if loop else 6.; dt = 1 / FPS / SUB; cyc = max(2, math.ceil(6 / sec) + 1) if loop else 1; X = np.empty((N,) + rest.shape)
        if loop: p = G[0].copy(); v = np.zeros_like(p)
        else: p, v = [q.copy() for q in first["Fly" if name == "Land" else "Idle"][1:3]]
        def settle(q, g):
            for l in levels:
                d = q[l] - q[prv[l]]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12; e = g[l] - g[prv[l]]; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-12; c = (d * e).sum(1)[:, None]; s = d - c * e; s /= np.linalg.norm(s, axis=1)[:, None] + 1e-12; m = lim[l]; d = np.where(c < np.cos(m), e * np.cos(m) + s * np.sin(m), d); q[l] = q[prv[l]] + d * Ln[l]
            return q
        for c in range(cyc):
            for f in range(N):
                X[f] = p
                if f == N - 1: break
                w = [w0[i] + (WIND["Fly"][i] - w0[i]) * np.clip((f - 24) / 40, 0, 1) ** 2 for i in range(3)] if name == "TakeOff" else [WIND["Fly"][i] + (w0[i] - WIND["Fly"][i]) * np.clip(f / 45, 0, 1) for i in range(3)] if name == "Land" else w0; vg = (G[f + 1] - G[f]) * FPS
                for s in range(SUB):
                    u = (s + 1) / SUB; g = G[f] + (G[f + 1] - G[f]) * u; z = up[f] + (up[f + 1] - up[f]) * u; k = 2 * ze * om
                    v = (v + dt * (om ** 2 * (g - p) + air * wind(p, (f + u) / FPS, per, w) + sag * 9.8 * (z - (0, 0, 1)) + k * vg)) / (1 + dt * (k + air)); q = p + v * dt; q[root] = g[root]; q = settle(q, g)
                    if bumps:
                        a, b = CA[f] + (CA[f + 1] - CA[f]) * u, CZ[f] + (CZ[f + 1] - CZ[f]) * u; d, r = near(q, a, b); q = q + (d * (np.maximum(need - r, 0) / (r + 1e-9))[..., None]).sum(1)
                    q[:, 2] = np.where(free, np.maximum(q[:, 2], np.minimum(rr[:, 0], g[:, 2] + .5)), q[:, 2]); q = settle(q, g); v = (q - p) / dt; p = q
        first.setdefault(name, None)
        new = {}; worst = 0.
        for nm, b, k0 in ch:
            R = D[:, P[b[0]], :3, :3]
            for j, i in enumerate(b):
                B = R @ T[:, i]; x = X[:, k0 + j + 1] - X[:, k0 + j]; x /= np.linalg.norm(x, axis=1)[:, None]; d0 = (E[i] - H[i]) / np.linalg.norm(E[i] - H[i]); C = between(B @ d0, x) @ B; new[i] = np.swapaxes(R, 1, 2) @ C; R = C
        if loop:
            for i, Q in new.items(): g_ = log(Q[0] @ Q[-1].T); worst = max(worst, math.degrees(np.linalg.norm(g_))); new[i] = exp(np.linspace(0, 1, N)[:, None] * g_) @ Q
        elif name != "Faint":
            goal = first["Fly" if name == "TakeOff" else "Idle"][0]; n = 18; u = np.clip((np.arange(N) - (N - 1 - n)) / n, 0, 1); u = u * u * (3 - 2 * u)
            for i, Q in new.items(): new[i] = exp(u[:, None] * log(goal[i] @ np.swapaxes(Q, 1, 2))) @ Q
        first[name] = ({i: Q[0] for i, Q in new.items()}, X[0].copy(), (X[1] - X[0]) * FPS)
        for i, Q in new.items(): T[:, i] = Q
        print("RIG sway", name, "chains", len(ch), "leftover %.2f deg" % worst if loop else "")
