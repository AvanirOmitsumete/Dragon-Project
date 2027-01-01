"""Crisp pearl skin drawn scale by scale. u runs toward the scale tips, v across; both counted in scales. Colours are the pearl tones of refs/below.jpg."""
import numpy as np
st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
PEARL = np.array([(.70, .87, .92), (.90, .92, .93), (.97, .82, .90), (.80, .76, .96), (.92, .91, .95), (1.0, .93, .76), (.82, .92, .88), (.90, .92, .97)])
def pearl(ph): p = (ph % 1) * len(PEARL); i = p.astype(int) % len(PEARL); f = p - np.floor(p); f = (f * f * (3 - 2 * f))[..., None]; return PEARL[i] * (1 - f) + PEARL[(i + 1) % len(PEARL)] * f
def rnd(a, b, s=0): return np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233 + s * 37.7) * 43758.5453))[0]
def scales(u, v):
    """overlapping pointed scales -> dict: du along the scale 0..1, dv across, e distance to its edge, sh shadow from the scale above, r1 r2 random per scale"""
    W = lambda d: .575 * (1 - np.clip((d - .30) / .92, 0, 1) ** 1.8); r0 = np.floor(u / .5); du = np.zeros_like(u); dv = np.zeros_like(u); e = np.zeros_like(u); sh = np.zeros_like(u); a = np.zeros_like(u); b = np.zeros_like(u); left = np.ones(u.shape, bool)
    for k in (2, 1, 0):
        r = r0 - k; d = u - r * .5; o = .5 * (r % 2); c = np.round(v - o) + o; q = v - c; g = W(d) - np.abs(q); hit = left & ((g > 0) | (k == 0)); du[hit], dv[hit], e[hit], a[hit], b[hit] = d[hit], q[hit], g[hit], r[hit], c[hit]; left &= ~hit; near = left & (d < 1.3); sh[near] = np.maximum(sh[near], np.exp(np.minimum(g[near], 0) / .055))
    return dict(du=du / 1.22, dv=dv, e=np.maximum(e, 0), sh=sh, r1=rnd(a, b), r2=rnd(a, b, 3))
def skin(s, base, drift, sat=.43):
    """colour and height of scales; base = broad colour of the reference, drift = slow change of the pearl tone"""
    du, dv, e, sh = s["du"], s["dv"], s["e"], s["sh"]; C = pearl(drift * 1.5 + .17 * s["r1"] + .16 * du + .12 * dv); m = base.mean(-1, keepdims=True); C = (C / C.mean(-1, keepdims=True)) ** (sat * 1.6) * m * .55 + base * .45; rim = 1 - st(e, .0, .055); lip = np.exp(-((e - .095) / .04) ** 2)
    L = .93 + .11 * st(du, .30, .95) + .13 * (s["r2"] - .5) + .15 * np.exp(-((dv + .10 - .15 * du) / .10) ** 2) * st(du, .35, .7); C = C * L[..., None] + (.05 * lip * st(du, .4, .8))[..., None]; C *= (1 - .17 * sh)[..., None]; C = C * (1 - .42 * rim[..., None]) + np.array((.50, .42, .39)) * (.42 * rim[..., None]) * m / .8
    h = .55 * du + .30 * st(e, 0, .20) - .5 * dv ** 2; return np.clip(C, 0, 1), h
def plates(u, q, base, drift, sat=.40):
    """broad belly plates: u = position in plates (already bent into a V), q = 0 middle .. 1 edge"""
    i = np.floor(u); f = u - i; C = pearl(drift + .35 * rnd(i, i * 0) + .30 * f + .42 * np.abs(q)); m = base.mean(-1, keepdims=True); C = (C / C.mean(-1, keepdims=True)) ** (sat * 1.7) * m * .55 + base * .45; rim = np.maximum(st(f, .945, .985), 0); sh = np.exp(-f / .07); edge = st(np.abs(q), .93, .99); keel = np.exp(-(q / .035) ** 2)
    z = np.abs(q) * 5 - 3.2 * f + 7 * rnd(i, i * 0, 5); L = .90 + .14 * st(f, .2, .9) + .09 * np.maximum(np.sin(z * 1.3), 0) ** 8 + .08 * keel; C = C * L[..., None] + (.07 * np.exp(-((f - .90) / .025) ** 2))[..., None]; C *= (1 - .30 * sh)[..., None]; rim = np.maximum(rim, edge)[..., None] * .55; C = C * (1 - rim) + np.array((.46, .37, .36)) * rim * m / .8
    return np.clip(C, 0, 1), .8 * f + .12 * keel - .4 * q ** 4
def pebbles(u, v, seed=0):
    """small rounded scales that touch: edge distance 0..~.5 and a random number for each"""
    d1 = np.full(u.shape, 9.); d2 = d1.copy(); r = np.zeros_like(u); a, b = np.floor(u), np.floor(v)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            x, y = a + i, b + j; d = np.hypot(u - x - .5 - .62 * (rnd(x, y, seed) - .5) - .25 * (y % 2), v - y - .5 - .62 * (rnd(x, y, seed + 1) - .5)); n = d < d1; d2 = np.where(n, d1, np.minimum(d2, d)); r = np.where(n, rnd(x, y, seed + 2), r); d1 = np.where(n, d, d1)
    return (d2 - d1) / 2, r
