"""Version 17 dragon, measured from the turnaround sheets. Units: side-view pixels ("A") / 100 = metres. Model axes l (its left), f (forward), u (up)."""
import numpy as np, math
from mathutils import Vector as V
from mathutils.geometry import delaunay_2d_cdt as cdt
A3 = lambda x, y, l: np.stack(np.broadcast_arrays(np.asarray(l, float), 365 - np.asarray(x, float), 726 - np.asarray(y, float)), -1) / 100
BX, BY = (1.86442, 484.2748), (1.86271, -618.4195)
A2B = lambda x, y: (x * BX[0] + BX[1], y * BY[0] + BY[1]); B2A = lambda x, y: ((x - BX[1]) / BX[0], (y - BY[1]) / BY[0])
H2A = lambda x, y: (110 + (x - 600) / 3.6, 530 + (y - 209) / 3.6)         # head close-up px -> A px
H3 = lambda x, y, l: A3(*H2A(np.asarray(x, float), np.asarray(y, float)), np.asarray(l, float) / 3.6)
def spline(K, n):
    """Smooth resample of key rows K (first two columns set the spacing); returns n rows."""
    K = np.asarray(K, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K[:, :2], axis=0), axis=1) + 1e-6)]; t = np.linspace(0, d[-1], n); m = np.zeros_like(K); h = np.diff(d)[:, None]; s = np.diff(K, axis=0) / h
    m[1:-1] = (s[:-1] * h[1:] + s[1:] * h[:-1]) / (h[1:] + h[:-1]); m[0], m[-1] = s[0], s[-1]; i = np.clip(np.searchsorted(d, t, side="right") - 1, 0, len(K) - 2); H = (d[i + 1] - d[i])[:, None]; x = ((t - d[i])[:, None]) / H
    return (2*x**3-3*x**2+1) * K[i] + (x**3-2*x**2+x) * H * m[i] + (3*x**2-2*x**3) * K[i+1] + (x**3-x**2) * H * m[i+1]
class Mesh:
    def __init__(s): s.V, s.F, s.UV, s.P, s.n = [], [], [], [], 0; s.parts = []; s.paths = {}
    def add(s, name, co, faces, uv, page, center=None, mirror=True, jw=None, out=None):
        """co (n,3) l,f,u ; uv 0..1 inside `page`; center = point used for bone weights (rigid rings)"""
        co = np.asarray(co, float).reshape(-1, 3); uv = np.asarray(uv, float).reshape(-1, 2); c = co if center is None else np.asarray(center, float).reshape(-1, 3)
        for sgn in ((1, -1) if mirror else (1,)):
            k = np.array((sgn, 1, 1)); s.parts.append(dict(name=name + (".L" if sgn > 0 else ".R") if mirror else name, co=co * k, faces=[tuple(f) if sgn > 0 else tuple(f[::-1]) for f in faces], uv=uv, page=page, center=c * k, jw=None if jw is None else np.asarray(jw, float).ravel(), out=None if out is None else np.asarray(out, float).reshape(-1, 3) * (1, 1, sgn)))
def grid(nv, nu, close=False):
    return [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu if close else nu - 1)]
# ---------------------------------------------------------------- body, neck and tail: back (D) and belly (V) outline points, half width
SP = [(148,512,139,541,14),(172,513,146,549,15),(187,531,157,562,16),(196,552,158,574,17),(201,573,155,592,18),(212,588,153,613,21),(232,594,160,636,26),(250,597,180,656,29),(265,599,214,672,31),(285,602,250,675,31),(303,602,283,667,30.5),(322,599,308,659,30),(344,596,334,658,29.5),(366,602,357,656,27),(388,613,376,655,21),(412,631,400,660,17),(442,650,430,674,14),(472,664,464,687,11.5),(502,667,502,688,9.5),(532,662,537,680,8),(560,657,564,673,6.5),(585,658,585,669,5),(612,668,609,675,3),(628,678,627,681,1)]
BODY = "dragon"      # dragon: four legs and wings | wyvern: two legs and wings | beast: four legs, no wings. new_project.py sets it
WINGS, ARMS = BODY != "beast", BODY != "wyvern"
STOUT, HFOOT = (1., .96) if ARMS else (1.28, 1.16)      # two legs that carry everything are thicker and stand on larger feet
def spine(nv):
    k = np.array(SP, float); mid = np.c_[(k[:, :2] + k[:, 2:4]) / 2, k]; return spline(mid, nv)[:, 2:]
def ring(R, th):
    """points of the body rings R at angles th (0 back .. pi belly): side px x,y and half width l"""
    D, B, W = R[:, None, :2], R[:, None, 2:4], R[:, 4:5]; c = np.cos(th)[None]; s = np.sin(th)[None]; c2 = np.sign(c) * np.abs(c) ** .92; p = (D + B) / 2 + (D - B) / 2 * c2[..., None]; return p[..., 0], p[..., 1], W * np.abs(s) ** .92
# ---------------------------------------------------------------- legs: front and rear outline points in close-up B px, half width, sideways centre
FL = [(856,474,886,466,1,4),(838,492,896,478,7,11),(828,545,912,535,16.5,22),(844,585,917,578,16,26),(868,612,928,606,11.2,28),(872,638,922,640,12.8,28),(866,665,910,668,11.2,27.5),(859,692,895,692,9,27),(850,710,892,712,9.7,27),(846,717,889,720,10,27.5),(850,722,884,725,8.5,27.5),(857,725,874,727,4,27.5)]
HL = [(1130,516,1156,515,1,3),(1114,524,1172,521,7,8.5),(1104,535,1181,533,12.5,14),(1096,552,1184,550,15.2,19.5),(1097,585,1180,583,16,23),(1111,618,1170,604,13.8,25),(1138,642,1189,613,11,25),(1166,654,1214,622,8.9,25),(1184,665,1230,641,8.2,25),(1188,686,1219,684,8.2,26),(1178,708,1215,712,9.2,27),(1173,716,1212,720,9.6,27),(1178,721,1206,724,8,27),(1183,724,1198,726,3.8,27)]
def limb(K, nv, th, conv=None):
    K = np.array(K, float); mid = np.c_[(K[:, :2] + K[:, 2:4]) / 2, K]; R = spline(mid, nv)[:, 2:]; c, s = np.cos(th)[None], np.sin(th)[None]; F, Q = R[:, None, :2], R[:, None, 2:4]; p = (F + Q) / 2 + (F - Q) / 2 * c[..., None]
    x, y = (conv or B2A)(p[..., 0], p[..., 1]); cc = (R[:, :2] + R[:, 2:4]) / 2; cx, cy = (conv or B2A)(cc[:, 0], cc[:, 1]); return x, y, R[:, 5:6] + R[:, 4:5] * s, np.stack((cx, cy, R[:, 5]), 1), p
def muscle(nm, t, a):
    """swelling of a leg across its width: two long muscles on the outer and inner side with a groove between them; the outline seen from the side stays as measured"""
    s = np.abs(np.sin(a))[None]; c = np.cos(a)[None]; t = t[:, None]; on = lambda m, r: np.exp(-((t - m) / r) ** 2)
    if nm == "fleg": amp, mid = .17 * on(.24, .15) + .15 * on(.56, .12), .10 - .25 * t      # shoulder, forearm
    else: amp, mid = .20 * on(.27, .15) + .10 * on(.56, .09), -.12 + .2 * t      # thigh, calf
    return 1 + s * amp * (.75 * np.exp(-((c - mid - .52) / .30) ** 2) + .75 * np.exp(-((c - mid + .52) / .30) ** 2) - 1.0 * np.exp(-((c - mid) / .17) ** 2))
def tube(path, rad, n=8, flat=1.0, side=(1, 0, 0)):
    """round tube through 3D points; returns co, centers, (v,theta)"""
    P = np.asarray(path, float); r = np.asarray(rad, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; s = np.asarray(side, float); X = s - T * (T @ s)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None] + 1e-9; Y = np.cross(T, X); a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return P[:, None] + r[:, None, None] * (X[:, None] * flat * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None]), np.repeat(P[:, None], n, 1), a
def inside(p, poly):
    x, y = p[:, 0], p[:, 1]; s = np.zeros(len(p), bool); q = np.asarray(poly, float)
    for (ax, ay), (bx, by) in zip(q, np.roll(q, -1, 0)):
        if ay != by: s ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return s
def edge_dist(p, poly):
    q = np.asarray(poly, float); d = np.full(len(p), 1e9)
    for a, b in zip(q, np.roll(q, -1, 0)): e = b - a; t = np.clip((p - a) @ e / (e @ e + 1e-9), 0, 1); d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * e, axis=1))
    return d
def shell(poly, step):
    """flat outline -> triangles with inner points; returns points, triangles, distance to the edge"""
    q = np.asarray(poly, float); g = np.stack(np.meshgrid(np.arange(q[:, 0].min(), q[:, 0].max(), step), np.arange(q[:, 1].min(), q[:, 1].max(), step)), -1).reshape(-1, 2); g[(g[:, 1] / step).round().astype(int) % 2 == 0, 0] += step / 2; g = g[inside(g, q)]; g = g[edge_dist(g, q) > step * .55]
    pts = [V(p) for p in q] + [V(p) for p in g]; o = cdt(pts, [], [list(range(len(q)))], 1, 1e-4); v = np.array([p[:] for p in o[0]]); return v, [tuple(f) for f in o[2]], edge_dist(v, q)
def solid(M, name, poly, step, pos, thick, page, uvf, mirror=True):
    """closed thin body: pos(pts)->(n,3), thick(pts,dist)->half thickness, along `nrm` found from the surface"""
    p, f, d = shell(poly, step); co = pos(p); n = np.zeros_like(co)
    for t in f: k = np.cross(co[t[1]] - co[t[0]], co[t[2]] - co[t[0]]); n[list(t)] += k
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; h = thick(p, d)[:, None]; N = len(p); rim = d < 1e-3; ix = np.arange(N) + N; uv = uvf(p)
    M.add(name, np.r_[co + n * h, co - n * h], f + [tuple(ix[list(t)][::-1]) for t in f], np.r_[uv, uv], page, np.r_[co, co], mirror)
def fins(M, name, shape, pos, mirror=False, thick=.011):
    """rayed fins: every tooth is a thin closed leaf; its rays start on a line under the skin and meet in the tip, its front edge is the strong spine"""
    q, B = (np.array(z, float) for z in shape); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]; at = lambda s: np.stack([np.interp(s, d, B[:, k]) for k in (0, 1)], -1); fine = np.linspace(0, d[-1], 600); near = lambda p: fine[np.argmin(((at(fine) - p) ** 2).sum(1))]
    u = np.array((0, .06, .20, .40, .62, .86, 1.)); v = np.linspace(0, 1, 7) ** .9 * .985; w = v[:, None, None]; top, bot, UV, F, n = [], [], [], [], 0; ctl = lambda p, b, t, m=.42: (p - (1 - m) ** 2 * b - m * m * t) / (2 * m * (1 - m))
    for k in range(len(q) // 2):
        a, t, b = q[2 * k:2 * k + 3]; s0, s1 = near(a), near(b); P0 = at(s0 - .45 * (s1 - s0) + 1.45 * (s1 - s0) * u); c0, c1 = ctl(a, P0[0], t), ctl(b, P0[-1], t); p = (1 - w) ** 2 * P0 + 2 * w * (1 - w) * (c0 + (c1 - c0) * u[:, None]) + w * w * t; co = pos(p)
        nr = np.cross(np.gradient(co, axis=1), np.gradient(co, axis=0)); nr /= np.linalg.norm(nr, axis=-1, keepdims=True) + 1e-12; nr = nr.mean((0, 1)); nr *= np.sign(nr[0]) / np.linalg.norm(nr); co = co + nr * (.13 * math.sin(2.4 * k + .7) * np.linalg.norm(t - P0[3]) / 100 * w ** 2)
        h = .0012 + thick * (np.minimum(1, u / .06) * np.minimum(1, (1 - u) / .14) * (.40 + .60 * np.exp(-((u - .06) / .16) ** 2)))[None, :, None] * (1 - .82 * w); top.append((co + nr * h).reshape(-1, 3)); bot.append((co - nr * h).reshape(-1, 3)); UV.append(np.stack(np.broadcast_arrays((k % 3 + .03 + .94 * u[None]) / 3, v[:, None]), -1).reshape(-1, 2)); F += [tuple(i + n for i in f) for f in grid(len(v), len(u))]; n += len(v) * len(u)
    M.add(name, np.r_[np.concatenate(top), np.concatenate(bot)], F + [tuple(i + n for i in f[::-1]) for f in F], np.r_[np.concatenate(UV), np.concatenate(UV)], "fin", mirror=mirror)
# ---------------------------------------------------------------- whisker (the head itself is in headgeo.py)
WHISK = [(541,266,32),(572,274,62),(607,304,96),(640,330,126),(679,347,152),(716,345,172),(750,326,180),(785,300,176),(816,276,171),(842,254,174),(866,246,188),(892,254,206)]
# ---------------------------------------------------------------- wing: outline and arm from the painting; turned flat for the rest pose
WS = .33; W0 = np.array((905., 590.)); WA = math.radians(-40)
def wing(p):
    d = (np.asarray(p, float) - W0) * WS; o, w = d[..., 0], -d[..., 1]; c, s = math.cos(WA), math.sin(WA); return o * c - w * s, o * s + w * c   # outward, forward
def wpos(p):
    o, w = wing(p); z = 596 - .10 * o + .00022 * np.maximum(o - 120, 0) ** 2 - .0012 * np.clip(w - 20, -200, 0) ** 2 * .35 * -1; return A3(238 - w, z, 15 + o)
ARM = [(868,600,884,650,2),(880,555,900,650,12),(905,530,932,602,13),(955,502,970,560,11),(1012,476,1024,538,10),(1068,444,1082,505,10),(1098,412,1136,478,11),(1100,370,1150,408,10),(1120,315,1168,328,9),(1134,250,1182,256,8.5),(1142,198,1194,206,8),(1163,160,1222,172,6.5),(1200,128,1240,140,4.5),(1236,98,1252,112,2.5),(1262,86,1265,90,.5)]
SPN = [(905,598),(928,607),(934,601),(931,616),(944,606),(957,594),(951,614),(936,630),(949,629),(937,643),(926,650),(935,652),(916,668),(903,668)]
# fins: start, tip, dip, tip, dip ... along the back (A px), the neck (A px) and the elbow (B px); each with the line under the skin that its rays start from
FIN = [(326,599),(373,586),(366,596),(394,597),(388,606),(411,610),(403,619),(424,622),(417,630),(438,633),(432,640),(452,642),(447,649),(467,650),(463,657),(484,656),(480,662),(502,658),(500,664),(520,655),(518,661),(537,651),(536,657),(552,650),(552,660)], [(300,608),(322,606),(344,604),(366,610),(388,621),(412,639),(442,657),(472,670),(500,674),(520,668),(552,664)]
RIDGE = [(206,584),(216,577),(217,587),(229,581),(230,591),(243,586),(244,594),(257,588),(258,596),(271,590),(272,598),(285,592),(286,600),(299,593),(300,600),(313,592),(316,600),(327,596),(328,605)], [(198,584),(205,590),(215,597),(240,602),(270,606),(300,608),(330,606)]
def spikes(x0, x1, gap=.80):
    """one unbroken row of swept-back blades on the line of the back, from the shoulders to the plume; returns the same two lists as FIN"""
    K = np.array(SP, float)[:, :2]; q = spline(K, 600); skin = lambda x: float(np.interp(x, q[:, 0], q[:, 1])); tall = lambda x: float(np.interp(x, (200, 235, 300, 350, 400, 470, 540, 605), (11, 17, 19, 21, 19, 15, 11, 6))); O = [(x0, skin(x0) + 1)]; x = x0; k = 0
    while x < x1: h = tall(x) * (1, .80, .93, .74)[k % 4]; n = x + tall(x) * gap; t = (x + tall(x) * (1.05 + .10 * (k % 3))); O += [(t, skin(t) - h), (n, skin(n) - .16 * tall(n))]; x = n; k += 1
    return O, [(v, skin(v) + 4) for v in np.linspace(x0 - 10, x + 6, 60)]
ELBOW = [(906,596),(934,599),(922,614),(957,593),(926,631),(949,628),(918,650),(935,651),(908,668)], [(902,585),(900,632),(900,676)]
PB, PE = np.array((1203., 695.)), np.array((90., -260.)) / 275.1
def plume(p, roll):
    d = (np.asarray(p, float) - PB) * .46; a = d @ PE; b = d @ np.array((-PE[1], PE[0])); bow = -.0016 * a ** 2; return A3(552 + a * .985, 664 + a * .10 + bow + b * math.cos(roll), b * math.sin(roll))
# small swept-back spurs behind the wrist and the hock: path in B px, radius, sideways place
SPUR = {"fleg": [([(896,664),(914,656),(927,640)], 3.0, 29.5), ([(890,682),(907,675),(919,661)], 2.5, 28.5), ([(886,699),(900,694),(910,683)], 2.0, 28)], "hleg": [([(1206,628),(1228,619),(1240,603)], 3.6, 26), ([(1216,646),(1236,639),(1246,626)], 2.9, 26), ([(1212,664),(1230,659),(1241,647)], 2.3, 26.5)]}
# image crops used as flat pages: name -> (picture, x0, y0, x1, y1)
PAGE = {"wing": ("paint", 884, 0, 1920, 664), "ear": ("side", 640, 100, 800, 210)}
def flat(page): _, x0, y0, x1, y1 = PAGE[page]; return lambda p: np.clip((np.asarray(p, float) - (x0, y0)) / (x1 - x0, y1 - y0), .002, .998)
# ---- wing, laid flat: positions in the 5x zoom of the top-down sheet
WQ = lambda x, y, z=0: A3(238 + (np.asarray(y, float) - 400) / 3.6, 610 - .012 * np.minimum(np.maximum(np.asarray(x, float) - 40, 0), 200) + .008 * np.maximum(np.asarray(x, float) - 60, 0) - np.asarray(z, float), 13 + (np.asarray(x, float) - 60) / 3.6)
WARM = [(18,386,.5,-5),(24,386,9,-5),(40,385,18,-4),(62,386,21.5,-3),(92,392,20.5,-2),(128,404,16.5,-1),(175,418,13.2,0),(235,430,11.2,0),(300,436,10.2,0),(350,402,9.2,0),(400,356,9.4,0),(455,300,8.6,0),(505,250,8,0),(552,212,7.6,0),(602,190,6,0),(655,174,3.8,0),(710,166,1.2,0)]   # wing arm: x, y, radius, height; round shoulder, slim elbow and wrist
ZT = lambda L: [((x - 240) * .836 + 98, 352 + (y - 355) * .82) for x, y in L]      # refs/wings_top.png (right half, enlarged to 1984 px wide) -> zoom px
def feather(M, name, a, b, w, z, sharp, bend, roll, hinge, n=8, vid=0, blade=0, page="feather", zt=.45):
    """one feather from root a to tip b (zoom px), half width w; lens-shaped, so it shows from both sides. blade > 0: long flight feather, narrow in front of the shaft, wide behind it, tip swept forward by that share of its length"""
    a, b = np.array(a, float), np.array(b, float); t = 1 - (1 - np.linspace(0, 1, n)) ** (1.45 if blade else 1.7); d = b - a; L = np.hypot(*d); d /= L; sag = 1.5e-4 * (L / 3.6 * t) ** 2; s = np.array((-d[1], d[0])); P = a + (b - a) * t[:, None] + s * (bend * L * 4 * t * (1 - t) + blade * L * (t - t ** 3) * 1.3)[:, None]; g = np.clip(t / .45, 0, 1); g = .5 + .5 * g * g * (3 - 2 * g)
    if blade: u = np.clip((t - .55) / .45, 0, 1); r1 = w * 1.22 * g * (1 - u ** 1.7) ** .85 + .3; r2 = w * .66 * g * (1 - u ** 2.8) ** .75 + .3
    else: r1 = r2 = w * 1.22 * g * np.maximum(1 - t ** sharp, 0) ** .6 + .3
    r = (r1 + r2) / 2; zc = z * (1 - (1 - zt) * t) - sag; q = np.stack((P + s * r1[:, None], P, P - s * r2[:, None]) * 2, 1); th = .8 * (1 - t) + .12; rz = roll * r / 24; Z = np.stack((zc + rz, zc + th + r * .02, zc - rz, zc + rz, zc - th, zc - rz), 1); v = np.array((0, .5, 1) * 2); uv = np.stack(np.broadcast_arrays(t[:, None] * .996 + .002, (v[None] * .92 + .04 + vid) / 4), -1)
    c = np.repeat((WQ(P[:, 0], P[:, 1]) if hinge else np.repeat(WQ(*a)[None], n, 0))[:, None], 6, 1); M.add(name, WQ(q[..., 0], q[..., 1], Z), [f for f in grid(n, 6) if f[0] % 6 != 2], uv, page, c)
# slim spikes along the front edge at the wrist, refs/sky.jpg: x, y, height, radius
WCLAW = [[(548,222,0,4.6),(572,200,0,5.4),(612,174,1,4.2),(672,154,2,2.3),(738,151,3,.1)], [(508,246,0,3.6),(512,222,0,4.6),(530,190,1,3.2),(570,160,2,.1)], [(640,182,0,2.6),(680,174,0,3.6),(745,168,1,2.3),(822,180,2,.1)]]      # roots start inside the arm
PRIM, HAND = [(1085,683),(1200,688),(1316,681),(1450,668),(1602,642),(1757,596),(1895,506),(1942,350),(1768,166)], [(556, 220), (622, 196), (690, 172)]      # tips of the nine long flight feathers; the line on the hand where they are rooted
def fan():
    """five feather columns from the wrist outward: root, bend and tip of the feather each one carries (left, forward, up)"""
    Q, T_ = spline(np.array(HAND, float), 9), np.array(ZT(PRIM)); return [[WQ(*(r + (t - r) * x)) for x in (0, .42, 1)] for r, t in zip(Q[::2], T_[::2])]
def wings(M):
    na, nr = 18, 44; R = spline(np.array(WARM, float), nr); co, ce, a = tube(WQ(R[:, 0], R[:, 1], R[:, 3]), R[:, 2] / 100, na, side=(0, 0, 1)); x = R[:, :1]; sm = lambda v, p, q: (lambda t: t * t * (3 - 2 * t))(np.clip((v - p) / (q - p), 0, 1))
    A = np.abs((a + math.pi / 2) % math.pi - math.pi / 2)[None]; back = np.maximum(np.sin(a), 0)[None]; front = np.maximum(-np.sin(a), 0)[None]          # A = 0 on the upper and lower middle line
    f = 1 - .15 * np.exp(-(A / .30) ** 2) * sm(x, 110, 170) * (1 - sm(x, 500, 560)) + .06 * np.exp(-((A - .85) / .4) ** 2) * sm(x, 110, 170) * (1 - sm(x, 500, 560))      # two long muscles with a groove between them
    f = f + .42 * np.exp(-((x - 304) / 20) ** 2) * back ** 3 - .16 * np.exp(-((x - 300) / 30) ** 2) * front ** 2; co = ce + (co - ce) * f[..., None]      # elbow point behind, crease in front
    M.add("arm", co, grid(nr, na, True), np.stack(np.broadcast_arrays(np.linspace(0, 1, nr)[:, None], (np.abs((a / np.pi + 4 / 9 + 1e-9) % 2 - 1))[None]), -1), "arm", ce)      # 4/9: the seam lies on a row of points, or one picture row smears over a whole strip
    for k, q in enumerate(WCLAW):
        q = spline(np.array(q, float), 7); q[-1, 3] = .1; co, ce, a = tube(WQ(q[:, 0], q[:, 1], q[:, 2]), q[:, 3] / 100, 7); M.add(f"wclaw{k}", co, grid(7, 7, True) + [tuple(range(7))[::-1]], np.stack(np.broadcast_arrays(np.linspace(.45, 1, 7)[:, None], np.abs(np.sin(a / 2))[None]), -1), "horn", np.repeat(ce[:1], 7, 0))
    solid(M, "membrane", ZT([(205,318),(250,338),(300,350),(350,356),(400,354),(450,346),(500,331),(550,307),(600,275),(645,240),(690,200),(735,166),(770,150)]) + [(545,212),(440,312),(360,394),(300,436),(235,425),(150,402),(66,392)], 26, lambda p: WQ(p[:, 0], p[:, 1]), lambda p, d: .002 + .012 * np.minimum(d, 24) / 24, "membrane", lambda p: np.c_[np.clip((p[:, 0] - 60) / 500, 0, 1), np.clip((p[:, 1] - 180) / 270, 0, 1)])
    arc = lambda pts, m: spline(np.array(pts, float), m); tr = [(84, 404), (180, 428), (300, 442), (372, 388), (462, 298), (545, 222)]; hd = HAND
    def row(nm, line, tips, w, z, sharp, roll, hinge, n, vid, page="feather", **q):
        T = ZT(tips); Q = arc(line, len(T))
        for k, (r, p) in enumerate(zip(Q, T)): feather(M, f"{nm}{k}", r, p, w if np.isscalar(w) else np.interp(k, (0, len(T) // 2, len(T) - 1), w), z + (.45 if z > 0 else -.45 if z < 0 else .5) * (k % 2), sharp, .02, roll, hinge, n, (k + vid) % 4, page=page, **{a: (b(k) if callable(b) else b) for a, b in q.items()})
    # every tip is read off refs/wings_top.png
    row("feaS", tr, [(240,720),(310,745),(370,776),(440,805),(515,820),(590,810),(650,782),(705,755),(765,728),(820,698),(885,682),(955,676)], (36, 35, 33), 0, 3.4, 2., False, 10, 0)
    row("feaP", hd, PRIM, (46, 58, 46), 0, 0, 2.4, True, 13, 1, blade=lambda k: .04 + .006 * k)
    for sd in (1, -1):
        c = "u" if sd > 0 else "d"
        row(f"feaP{c}c", hd, [(925,396),(987,398),(1056,386),(1127,368),(1196,338),(1252,292),(1290,240),(1308,166),(1292,100)], (25, 31, 27), sd * 3.0, 3.6, 1.6 * sd, True, 7, 2)
        row(f"feaS{c}c", tr, [(255,592),(305,602),(355,620),(425,642),(485,647),(540,639),(595,627),(645,599),(700,560),(745,524),(790,487),(832,452),(880,422)], 27, sd * 3.0, 3.6, 1.5 * sd, False, 8, 3)
        row(f"feaS{c}l", tr, [(258,540),(303,548),(350,564),(390,572),(430,582),(488,596),(536,580),(588,555),(634,525),(666,498),(698,467),(727,440),(760,408),(790,379),(828,354)], 20, sd * 5.2, 3.8, 1.1 * sd, False, 7, 0, page="covert")
        row(f"feaP{c}l", hd, [(870,292),(910,277),(946,252),(986,237),(1016,211),(1052,166),(1086,130),(1135,88)], 18, sd * 5.0, 3.6, 1.1 * sd, True, 6, 1, page="covert")
        row(f"feaP{c}m", [(552, 214), (590, 198), (640, 180)], [(812,262),(842,246),(868,226),(892,202),(912,172),(940,138)], 13, sd * 7.4, 3.6, .8 * sd, True, 5, 2, page="covert", zt=.6)      # small feathers that cover the wrist
def make():
    M = Mesh(); nv, nt = 76, 15; th = np.linspace(0, math.pi, nt); R = spine(nv); x, y, l = ring(R, th); v = np.linspace(0, 1, nv); uv = np.stack(np.broadcast_arrays(v[:, None], th[None] / math.pi), -1); c = np.repeat(A3((R[:, 0] + R[:, 2]) / 2, (R[:, 1] + R[:, 3]) / 2, 0)[:, None], nt, 1); M.add("body", A3(x, y, l), grid(nv, nt), uv, "spine", c)
    for nm, K, n in (("fleg", FL, 20), ("hleg", HL, 24))[0 if ARMS else 1:]:
        if STOUT != 1: K = [((a + c) / 2 + (a - c) / 2 * STOUT, (b + d) / 2 + (b - d) / 2 * STOUT, (a + c) / 2 - (a - c) / 2 * STOUT, (b + d) / 2 - (b - d) / 2 * STOUT, w * STOUT, s) for a, b, c, d, w, s in K]
        na = 20; a = np.linspace(0, 2 * math.pi, na, endpoint=False); x, y, l, cc, _ = limb(K, n, a); u = np.minimum(a, 2 * math.pi - a) / math.pi; l = cc[:, 2:] + (l - cc[:, 2:]) * muscle(nm, np.linspace(0, 1, n), a); M.add(nm, A3(x, y, l), grid(n, na, True) + [tuple(range((n - 1) * na, n * na))], np.stack(np.broadcast_arrays(np.linspace(0, 1, n)[:, None], u[None]), -1), nm, np.repeat(A3(cc[:, 0], cc[:, 1], cc[:, 2])[:, None], na, 1))
        for j, (q, r, l0) in enumerate(SPUR[nm]): q = spline(np.c_[np.array(q, float), np.linspace(1, 0, len(q)) ** .8 * r + .05], 7); co, ce, a = tube(A3(*B2A(q[:, 0], q[:, 1]), np.linspace(l0, l0 + 2.5, 7)), q[:, 2] / 100, 7); M.add(f"spur{nm}{j}", co, grid(7, 7, True) + [tuple(range(7))[::-1]], np.stack(np.broadcast_arrays(np.linspace(.3, 1, 7)[:, None], (np.abs(a / math.pi - 1))[None]), -1), "spike", ce)
    import feetgeo; ARMS and feetgeo.foot(M, "ftoe", 203, 27.5, 727); feetgeo.foot(M, "htoe", 380, 27, 726, HFOOT)
    if ARMS: fins(M, "elbowfin", ELBOW, lambda p: A3(*B2A(p[..., 0], p[..., 1]), 30 + (p[..., 0] - 903) * .11), True, .0075)
    back = lambda p: A3(p[..., 0], p[..., 1], 0); fins(M, "finback", spikes(204, 604), back)
    import hairgeo; hairgeo.tuft(M)
    import headgeo; headgeo.build(M)
    # wings: one sheet with the painted feather outline, plus a round arm
    if WINGS: wings(M)
    return M
def to_blender(M, name="PearlDragon"):
    """one mesh; Blender axes: faces -Y, up Z, its left is +X"""
    import bpy, bmesh; pages = sorted({p["page"] for p in M.parts}); vs, fs, uv, pg, ce, n = [], [], [], [], [], 0; names = []
    for k, p in enumerate(M.parts):
        vs.append(p["co"]); fs += [tuple(i + n for i in f) for f in p["faces"]]; uv.append(p["uv"]); pg += [p["page"]] * len(p["co"]); ce.append(p["center"]); names += [k] * len(p["co"]); n += len(p["co"])
    co = np.concatenate(vs); me = bpy.data.meshes.new(name); me.from_pydata((co[:, [0, 1, 2]] * (1, -1, 1)).tolist(), [], fs); me.validate(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o, np.concatenate(uv), np.array(pg), np.concatenate(ce) * (1, -1, 1), np.array(names)
