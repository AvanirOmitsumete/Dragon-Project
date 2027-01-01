"""The foot, measured from refs/feet.jpg (six views): flat palm with soft pads, four thick toes with a round end pad, a thumb at the back, long curved claws. Units: side px (1/100 m); s forward from the ankle, l outward, z height above the ground."""
import numpy as np, math
from geo import A3, grid, spline
PALM = [(-14.2,1.2,5.6,3.6),(-13.2,3.6,7.8,1.7),(-11,6.2,10.6,.5),(-7,8.7,14.3,0),(-2,9.8,16.5,0),(4,10.8,14.8,0),(9,11.4,11.4,0),(12.5,10.4,8.8,.2),(15,7,6,1.2),(16,2.5,4.4,2.4)]          # s, half width, top, bottom
TOES = [(4,-6.6,-33,18.5,.90),(8,-3.4,-14,25.5,1.),(8,3.4,14,25.5,1.),(4,7.2,43,20.5,.95)]   # start s, start l, direction in degrees, length to the end of the pad, size
TOE = [(0,4.5,10.0,.2),(.16,4.45,9.7,0),(.30,3.75,8.7,1.2),(.40,3.95,8.5,.3),(.50,4.25,8.5,0),(.60,3.6,7.6,1.5),(.70,3.9,7.8,.5),(.80,4.75,8.5,0),(.90,4.85,8.5,.1),(.965,4.1,7.6,.8),(1.,2.7,6.4,2.6)]      # share of the length, half width, height, how far the underside lifts off the ground between the round pads
CLAW = [(-4.2,5.0,2.5),(-1.4,6.1,2.75),(1.6,6.7,2.6),(4.8,6.3,2.15),(8.0,4.7,1.5),(10.4,2.4,.8),(11.7,.3,.06)]                                      # forward of the pad, height, radius
JOINT = (.28, .60, .95)      # where a toe bends: two joints and the root of the claw
def toe_line(i, k=1.): s0, l0, deg, L, f = TOES[i]; r = math.radians(deg); return lambda t: (s0 + math.cos(r) * L * np.asarray(t, float), l0 + math.sin(r) * L * np.asarray(t, float))      # s and l of a toe at share t
THUMB = (-6., -3., 208.)
def loft(M, name, C, S, U_, w, up, dn, uend, page, n=12, cap=True):
    """rings round the points C: S = sideways, U_ = up, half width w, reach up and down; v runs 0 on top to 1 underneath"""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); h = np.where(c[None] > 0, up[:, None], dn[:, None]) * np.sign(c) * np.abs(c) ** .85; s2 = np.sign(s) * np.abs(s) ** .85
    co = C[:, None] + S[:, None] * (w[:, None] * s2[None])[..., None] + U_[:, None] * h[..., None]; m = len(C); uv = np.stack(np.broadcast_arrays(np.linspace(uend[0], uend[1], m)[:, None], (np.minimum(a, 2 * math.pi - a) / math.pi)[None]), -1)
    M.add(name, co, grid(m, n, True) + ([tuple(range((m - 1) * n, m * n))] if cap else []) + [tuple(range(n))[::-1]], uv, page, np.repeat(C[:, None], n, 1))
def foot(M, nm, ax, al, gz, k=1.):
    at = lambda s, l, z: A3(ax - np.asarray(s, float) * k, gz - np.asarray(z, float) * k, al + np.asarray(l, float) * k); u = np.array((0, 0, .01 * k)); Z = np.array((0, 0, 1.))
    P = spline(np.c_[np.array(PALM)[:, 0], 0 * np.array(PALM)[:, 0], np.array(PALM)], 13)[:, 2:]; m = len(P); mid = P[:, 3] + (P[:, 2] - P[:, 3]) * .42; loft(M, nm + "palm", at(P[:, 0], 0, mid), np.tile((1., 0, 0), (m, 1)), np.tile(Z, (m, 1)), P[:, 1] * k / 100, (P[:, 2] - mid) * k / 100, (mid - P[:, 3]) * k / 100, (0, 1), "palm", 14)
    def claw(name, o, d, side, f, K=CLAW):
        q = spline(np.c_[np.array(K)[:, :1], 0 * np.array(K)[:, :1], np.array(K)], 11)[:, 2:] * (f, f, f); q[-1, 2] = .06; C = o + np.outer(q[:, 0] * k / 100, d) + np.outer(q[:, 1] * k / 100, Z); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S = np.tile(side, (len(q), 1)); U_ = np.cross(S, T); U_ *= np.where(U_[:, 2:] < 0, -1, 1); r = q[:, 2] * k / 100; loft(M, name + "claw", C, S, U_, r * .84, r * 1.06, r * .94, (0, 1), "claw", 10)
        i = np.array((1, 2, 3, 4, 4)); g = np.array((1.02, 1.30, 1.34, 1.22, .90)); c = C[i] + T[i] * (r[i] * (0, 0, 0, .10, -.05))[:, None]; loft(M, name + "sheath", c, S[i], U_[i], r[i] * .84 * g, r[i] * 1.06 * g, r[i] * .94 * g, (.86, .99), "toe", 12, False)      # the scaly rim the claw grows out of
    for i, (s0, l0, deg, L, f) in enumerate(TOES):
        r = math.radians(deg); d = np.array((math.sin(r), math.cos(r), 0)); side = np.array((math.cos(r), -math.sin(r), 0)); T = np.array(TOE); T = spline(np.c_[T[:, :1], 0 * T[:, :1], T], 21)[:, 2:]; t, w, h, lo = T[:, 0], T[:, 1] * f, T[:, 2] * f, np.maximum(T[:, 3], 0); C = at(s0, l0, 0) + np.outer(t * L * k / 100, d) + np.outer((lo + (h - lo) * .46) * k / 100, Z); n = len(t)
        loft(M, f"{nm}{i}", C, np.tile(side, (n, 1)), np.tile(Z, (n, 1)), w * k / 100, (h - lo) * .54 * k / 100, (h - lo) * .46 * k / 100, (0, 1), "toe", 14); claw(f"{nm}{i}", at(s0, l0, 0) + d * L * k / 100, d, side, f)
    for i in range(3):      # skin between the toes: a thin closed sheet with a hollow front edge
        A_, B_ = toe_line(i), toe_line(i + 1); u_ = np.linspace(0, 1, 7); R_ = []; F_ = []
        for v in np.linspace(0, 1, 7):
            t = .02 + v * (.86 - .22 * np.sin(np.pi * u_) ** .8); a, b = np.array(A_(t)), np.array(B_(t)); p = a + (b - a) * u_; z = 7.6 - 3.0 * v - 1.2 * np.sin(np.pi * u_) * (.35 + .65 * v); h = .42 * (1 - .6 * v); R_.append(np.r_[at(p[0], p[1], z + h), at(p[0], p[1], z - h)[::-1]])
        m = 14; uv = np.stack(np.broadcast_arrays(np.linspace(.05, .55, 7)[:, None], np.r_[np.linspace(.50, .66, 7), np.linspace(.84, .72, 7)][None]), -1); M.add(f"{nm}w{i}", np.array(R_), grid(7, m, True) + [tuple(range(6 * m, 7 * m)), tuple(range(m))[::-1]], uv, "toe", np.array(R_))
    # thumb: leaves the back of the ankle on the inner side, hangs clear of the ground
    r = math.radians(THUMB[2]); d = np.array((math.sin(r), math.cos(r), 0)); side = np.array((math.cos(r), -math.sin(r), 0)); q = spline(np.array([(0,0,13.5,4.5),(4,0,12.7,4.0),(8,0,11.2,3.4),(11,0,10.0,3.6),(13.6,0,9.6,4.0),(15.6,0,9.3,3.5),(17.,0,9.2,1.9)], float), 13)[:, (0, 2, 3)]; o = at(THUMB[0], THUMB[1], 0); C = o + np.outer(q[:, 0] * k / 100, d) + np.outer(q[:, 1] * k / 100, Z); n = len(q); rr = q[:, 2] * k / 100
    loft(M, nm + "9", C, np.tile(side, (n, 1)), np.tile(Z, (n, 1)), rr * .9, rr, rr, (.25, 1), "toe", 14); claw(nm + "9", o + d * 16.2 * k / 100, d, side, .78, [(-4.0,11.8,2.6),(-1.4,12.4,2.75),(1.6,12.4,2.5),(4.6,11.2,2.0),(6.8,9.0,1.35),(7.9,6.8,.7),(8.1,5.1,.06)])
