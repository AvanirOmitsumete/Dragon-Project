"""The head, measured in head px (x back, y down, l sideways) from refs/mouth1.jpg: skin, real mouth (lips, gums, palate, tongue, teeth), spikes, antlers, ears."""
import numpy as np, math, geo, hairgeo
from geo import H3, grid, spline, tube
NR, NU, NL = 52, 32, 13; CORNER = 654.; NOS = (512., 260., 24.)       # rows back to front, columns above and below the mouth; mouth corner; nostril
# one row = top of the head (x,y) | mouth line (x,y) | middle of the underside (x,y) | half width | how square
HD = [(742,150, 740,238, 728,268, 42,.75),(700,130, 700,243, 694,284, 63,.72),(655,125, 668,236, 664,294, 73,.70),(628,137, 641,242, 641,300, 70,.70),(608,151, 625,249, 625,299, 63,.72),(594,163, 610,251, 611,302, 57,.74),(580,175, 597,261, 598,304, 51,.76),(567,189, 580,269, 583,307, 45,.76),(556,204, 563,276, 567,311, 40,.72),(545,216, 548,284, 553,316, 37,.66),(533,226, 536,295, 541,319, 36,.62),(522,233, 524,295, 531,321, 34,.60),(512,238, 514,294, 522,320, 29.5,.60),(504,242.5, 507,295.5, 514,318, 23,.60),(498,245.5, 501,297.5, 508,315, 13.5,.62),(494,247.5, 497.5,298.8, 504,311, 6,.66),(492.5,248.5, 496.5,299, 503,310, 0,.8)]
st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
brow = lambda x: 193 - (x - 602) * .36      # line of the brow, climbing toward the ear
def rows():
    K = np.array(HD, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.c_[K[:, 2] + K[:, 0], 1.6 * K[:, 6]], axis=0).T))]; t = np.linspace(0, 1, NR) ** .92 * d[-1]; R = np.empty((NR, 8)); q = spline(np.c_[d, 0 * d, K], 400)
    for k in range(8): R[:, k] = np.interp(t, q[:, 0], q[:, 2 + k])
    R[-1, 6] = 0; return R
def head_grid():
    """X, Y, L of the skin: columns 0..NU-1 top to upper lip, NU.. lower lip to the middle of the underside"""
    R = rows(); X, Y, L = [np.zeros((NR, NU + NL)) for _ in range(3)]
    for i, (tx, ty, mx, my, bx, by, W, p) in enumerate(R):
        a = np.linspace(0, math.radians(104 + 14 * st(mx, 560, 520)), NU); c = (1 - np.cos(a)) / (1 - math.cos(a[-1])); X[i, :NU] = tx + (mx - tx) * c; Y[i, :NU] = ty + (my - ty) * c; L[i, :NU] = W * np.sin(a) ** p; X[i, :NU] -= 11 * st(mx, 530, 498) * np.sin(np.pi * c ** .75) ** 1.2
        a = np.linspace(0, math.pi / 2, NL); s = np.sin(a); f = st(mx, CORNER, 505) ; X[i, NU:] = mx + 1.2 * f + (bx - mx - 1.2 * f) * s; Y[i, NU:] = my + .6 * f + (by - my - .6 * f) * s ** 1.15; L[i, NU:] = np.maximum(L[i, NU - 1] - 1.4 * f, 0) * np.cos(a) ** .62
    U = X[:, :NU], Y[:, :NU]; b = lambda x, y, rx, ry: np.exp(-((U[0] - x) / rx) ** 2 - ((U[1] - y) / ry) ** 2); w = np.clip(R[:, 6] / 20, 0, 1)[:, None]
    dy = U[1] - brow(U[0])      # heavy brow: steep where it hangs over the eye, soft above
    L[:, :NU] += w * (17 * np.exp(-((U[0] - 609) / 42) ** 2 - (dy / np.where(dy > 0, 6.5, 13)) ** 2) - 15 * b(602, 210, 20, 12) + 6 * b(640, 226, 26, 11) - 4 * b(565, 235, 24, 14) + 3.5 * b(516, 250, 15, 9) + 2.5 * b(528, 262, 6, 12))
    e = b(NOS[0], NOS[1], 8, 6.5); L[:, :NU] -= 8 * e; X[:, :NU] += 7 * e; L[:, 0] = 0; L[:, -1] = 0; L[-1] = 0; return X, Y, np.maximum(L, 0)
def jaw_up(x, dy): x = np.asarray(x, float); return np.where(x < CORNER, .5 * st(x, 612, CORNER), .5 * (1 - st(x, CORNER, 712))) * (1 - st(dy, 0, 48))     # how much the jaw pulls the skin: above the mouth line
def jaw_lo(x, c): x = np.asarray(x, float); a = np.where(x < CORNER, 1 - .5 * st(x, 612, CORNER), .5 * (1 - st(x, CORNER, 712))); return a + (1 - st(x, 636, 728) - a) * np.clip(c, 0, 1) ** .8   # below it
def jaw_at(x, y, R=None):
    R = rows() if R is None else R; o = np.argsort(R[:, 2]); m = np.interp(x, R[o, 2], R[o, 3]); b = np.interp(x, R[o, 2], R[o, 5]); return float(jaw_up(x, m - y) if y < m else jaw_lo(x, (y - m) / (b - m)))
def P(x, y, l): return H3(x, y, l)
def blade(M, name, path, w, th, nrm, jw, n=6, page="spike", mirror=True, sharp=.72, base=.7):
    """one pointed scale with a ridge: path of (x,y,l) points, nrm = side that faces out"""
    p = np.array(path, float); q = np.empty((n, 3)); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, 1, n)
    if len(p) == 2: q = p[0] + (p[1] - p[0]) * t[:, None]
    else: q = spline(np.c_[d, 0 * d, p], n)[:, 2:]
    T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S = np.cross(T, np.asarray(nrm, float)); S /= np.linalg.norm(S, axis=1)[:, None] + 1e-9; N = np.cross(S, T); r = w * np.interp(t, (0, .28, .5, .75, 1), (base, 1, .86, .45, 0)) + .12
    v = np.stack((q + S * r[:, None], q + N * (r * th)[:, None], q - S * r[:, None], q - N * (r * th * .55)[:, None]), 1); uv = np.stack(np.broadcast_arrays(t[:, None], np.array((.03, .5, .97, .5))[None]), -1); co = H3(v[..., 0], v[..., 1], v[..., 2]); c = np.repeat(H3(q[:, 0], q[:, 1], q[:, 2])[:, None], 4, 1)
    M.add(name, co, grid(n, 4, True) + [(3, 2, 1, 0)], uv, page, c, mirror=mirror, jw=np.full(4 * n, jw))
ANT = [[(640,160,44,15),(661,139,62,14),(692,105,82,13),(726,88,98,11.5),(760,80,112,10),(795,62,121,8.5),(818,32,124,6),(838,-10,122,.8)],[(676,122,72,9),(681,104,72,7.5),(681,86,70,5),(684,64,69,.6)],[(738,86,102,8),(749,66,99,7),(754,44,96,4.5),(760,20,95,.6)],[(768,80,114,7),(790,82,124,5.5),(808,82,131,3.5),(823,70,136,.6)]]   # refs/ref6.jpg: x, y, l, radius
EAR = [(653,197),(657,184),(672,172),(700,156),(740,143),(768,127),(786,119),(776,136),(762,157),(746,180),(726,194),(700,198),(676,198)]
BLADES = [  # path (x,y,l)..., half width, thickness : cheek frill, brow, crown
 ([(640,207,70),(672,195,83)],8,.35),([(652,214,73),(708,192,95)],9.5,.35),([(676,210,76),(716,207,95),(750,198,112),(782,184,125)],11,.35),([(646,223,71),(697,213,90)],8,.35),([(668,228,74),(696,216,88),(722,218,102),(739,231,109)],9.5,.35),([(646,239,70),(680,240,82),(704,243,90)],8,.35),
 ([(676,243,74),(712,236,92),(738,244,106),(764,243,115),(785,235,120)],12,.35),([(668,256,70),(700,262,84),(726,275,95),(751,275,101)],12,.35),([(648,261,68),(684,270,82)],7,.35),([(634,262,64),(663,274,76)],7,.35),([(646,277,60),(676,288,72),(696,297,79)],10,.4),([(622,274,56),(651,280,67)],6,.4),([(630,286,50),(653,294,60),(669,304,65)],8,.4),([(606,280,49),(635,285,58)],5.5,.4),([(612,291,42),(642,302,52)],6,.4),([(596,290,38),(627,304,46)],5.5,.4),
 ([(588,200,34),(603,182,46),(622,164,54)],10,.4),([(604,190,46),(622,174,56),(642,156,64)],10.5,.4),([(620,186,55),(640,170,66),(663,148,74)],11.5,.4),([(634,184,62),(658,166,75),(684,142,86)],12.5,.4),([(576,196,24),(588,178,32),(603,158,37)],10,.4),
 ([(590,176,26),(606,156,34),(622,136,38)],11,.4),([(612,164,40),(628,146,48),(645,124,52)],12,.4),([(634,160,52),(650,142,60),(668,118,64)],12,.4),([(610,152,16),(628,132,22),(645,104,26)],12,.4),([(640,138,26),(662,118,32),(686,94,34)],14,.35),([(655,150,46),(680,128,52),(706,112,50)],14,.35)]
MID = [([(546,217,0),(548,204,0),(553,192,0)],8),([(554,207,0),(560,190,0),(572,171,0)],12),([(566,192,0),(576,168,0),(592,140,0)],17),([(584,174,0),(600,140,0),(622,96,0)],23)]
CHIN = [([(503,302,0),(511,330,0),(526,360,0)],11),([(512,310,19),(526,332,24),(549,352,28)],9.5),([(526,312,29),(544,324,35),(572,334,39)],8.5),([(542,308,33),(558,310,37),(577,315,41)],6),([(508,308,10),(515,325,12),(524,337,13)],6.5)]
NECK = [(700,122),(736,130),(768,148),(800,170),(828,196),(852,224),(872,256),(890,292),(905,330),(917,368),(926,404)]          # back of the neck, where the fins stand
MANE = [  # flowing locks of refs/ref6.jpg: side path, sideways at root and tip, half width
 ([(690,130),(730,108),(760,104),(776,117)],10,14,12),
 ([(700,136),(750,116),(790,121),(808,115)],26,34,12),
 ([(710,146),(760,130),(800,141),(823,127)],38,52,13),
 ([(716,158),(780,140),(822,155),(864,132)],30,46,14),
 ([(730,168),(780,160),(815,168),(838,163)],46,62,12),
 ([(738,178),(790,176),(832,206),(888,192)],42,60,15),
 ([(748,190),(790,203),(830,220),(866,219)],50,66,12),
 ([(756,196),(800,216),(842,252),(890,283)],38,56,15),
 ([(768,206),(818,236),(848,272),(858,291)],46,58,13),
 ([(788,216),(828,260),(850,310),(862,341)],26,40,14),
 ([(796,246),(833,300),(847,366)],16,28,14),
 ([(720,140),(772,128),(816,146),(850,150)],8,12,15),
 ([(744,166),(800,176),(846,212),(880,236)],8,12,16),
 ([(770,190),(826,232),(862,280),(876,320)],8,14,16),
 ([(792,226),(836,290),(856,352)],4,8,15),
 ([(668,122),(712,112),(760,118),(806,136)],0,0,17),
 ([(676,126),(722,122),(772,132),(820,156)],16,22,16),
 ([(690,134),(740,134),(790,150),(838,182)],30,38,15),
 ([(726,150),(776,158),(822,188),(856,224)],22,30,16),
 ([(740,170),(790,192),(828,232),(850,280)],0,0,17),
 ([(690,150),(734,160),(780,180),(816,214)],44,56,14)]
TUFT = [([(616,152),(640,120),(684,98),(734,84),(780,86)],0,0,10),([(632,144),(666,114),(714,98),(766,98)],0,0,10),([(612,156),(630,124),(660,100),(698,76),(720,48)],7,22,8),([(618,152),(644,118),(684,96),(734,76),(770,58)],13,40,9),([(628,150),(658,122),(700,108),(752,106)],22,48,10),([(608,160),(626,134),(650,112),(684,98)],20,46,8),([(640,144),(678,118),(726,112),(778,122)],10,18,12),([(622,148),(646,112),(668,84),(676,54)],3,10,7),([(606,158),(622,130),(640,106),(652,78)],12,34,7)]   # swept back between the antlers, tips parted
WISP = [([(521,307),(518,328),(523,344)],14,18,5),([(532,306),(546,335),(537,368)],5,3,8),([(545,304),(554,332),(552,356)],14,16,6),([(538,306),(541,330),(530,350)],0,0,7),([(508,308),(512,340),(521,372)],4,6,9),([(516,309),(526,345),(540,376)],9,13,9),([(526,309),(542,338),(563,362)],16,22,8),([(511,309),(516,334),(512,362)],0,0,9)]
def tooth(M, name, i, p, d, ln, r, jw, lean, grow):
    """tooth from gum point p along d; when the mouth opens the tip slides out (grow = pull of the other jaw)"""
    t = np.array((0, .35, .72, 1.)); q = p + np.outer(t * ln, d) + np.outer(t ** 2 * ln, lean); rr = r * np.array((1, .86, .5, .03)); a = np.linspace(0, 2 * math.pi, 7)[:-1]; A = np.array((1., 0, 0)); B = np.array((0, 0, 1.)); v = q[:, None] + rr[:, None, None] * (A * np.cos(a)[None, :, None] + B * np.sin(a)[None, :, None])
    uv = np.stack(np.broadcast_arrays(t[:, None], np.linspace(.05, .95, 6)[None]), -1); w = np.repeat(jw + grow * t, 6); M.add(name, H3(v[..., 0], v[..., 1], v[..., 2]), grid(4, 6, True), uv, "tooth", np.repeat(H3(q[:, 0], q[:, 1], q[:, 2])[:, None], 6, 1), jw=w, out=(v - q[:, None]).reshape(-1, 3) * (1, 1, 1))
def lock(M, name, P, l, w, thick, jw=None, tilt=0., chain=None, cards=6):
    """one lock of hair along the path P (x,y), sideways l per point: a bundle of strand cards (hairgeo.py), left and right each grown on their own"""
    for s, k in (("L", 1), ("R", -1)) if np.abs(l).max() > .01 else (("", 1),):
        C = H3(P[:, 0], P[:, 1], l * k); ch = chain(s or "M", l) if callable(chain) else chain; hairgeo.bundle(M, f"hair_{name}" + (s and "." + s), C, w / 360, ch, (C[:, 0].mean() / .09, -.1, .9), cards, jw)
def flow(M, name, g, l0, l1, w, extra, seed, jw=None, ln=1.25, amp=.64, n=14, turn=.75, chain=None, cards=7):
    """a silky tuft: one broad lock and `extra` thin strands that leave the same root, wave together in an S and curl at the tip. g = path (x,y)"""
    rs = np.random.RandomState(seed); P = spline(np.array([tuple(p) for p in g], float), 24); T = np.gradient(P, axis=0); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum() * ln; th = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); N0 = np.array((-T[0, 1], T[0, 0])) / np.linalg.norm(T[0]); mid = l0 == 0 and l1 == 0; ph0 = rs.uniform(-.55, .30); f0 = rs.uniform(.84, .98)      # every lock first sinks, then swings up and ends in a point that flicks up
    for j in range(1 + extra):
        m = n if j == 0 else n - 2; t = np.linspace(0, 1, m); off = 0 if j == 0 else rs.uniform(-.75, .75); e = 1 if j == 0 else rs.uniform(.72, 1.25 if name.startswith("beard") else 1.06); ph = ph0 + (0 if j == 0 else rs.normal(0, .16)); f = f0 * (1 if j == 0 else rs.uniform(.9, 1.2))
        a = np.interp(t, np.linspace(0, 1, 24), th) + amp * (1 if j == 0 else rs.uniform(.75, 1.15)) * np.sin(2 * math.pi * f * t + ph) * t ** .7 + off * .13 * t - .80 * t ** 3
        d = np.stack((np.cos(a), np.sin(a)), 1) * L * e / (m - 1); Q = P[0] + N0 * off * w * .8 + np.r_[[(0, 0)], np.cumsum((d[1:] + d[:-1]) / 2, axis=0)]
        side = 0 if mid and j == 0 else rs.uniform(.15, .7) * w * (1 + 1.2 * t) * (1 if mid else rs.choice((-.5, 1))) if j else 0; l = l0 + (l1 - l0) * t ** 1.2 + side + (0 if mid and j == 0 else w * .45 * np.sin(2 * math.pi * f * t + ph + 1.2) * t); l = l * np.ones(m); l = l if mid and j == 0 else np.maximum(l, .5)
        lock(M, name if j == 0 else f"{name}s{j}", Q, l, w * (.86 if name.startswith("beard") else 1.18) if j == 0 else w * rs.uniform(.46, .74), .20 if j == 0 else .28, jw, (0. if mid and j == 0 else rs.uniform(-.75, .75)) if turn < 1 else turn * (1 if j % 2 else -1) * rs.uniform(.75, 1.), chain, cards if j == 0 else max(3, cards // 2))
# ---------------------------------------------------------------- eyes: a real ball in the socket, with lids that can close. Numbers in head px and degrees
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v); EYE = 25.; TILT = 20.; HALF, UP, LOW = 48., 18.5, 19.      # ball radius; how far the opening slants up to the back; half its length, height above and below the middle
E_N = unit((-.5, 0, .866)); E_T = np.array((.866, 0, .5)); E_U = np.array((0, -1., 0)); E_F, E_V = E_T * math.cos(math.radians(TILT)) + E_U * math.sin(math.radians(TILT)), E_U * math.cos(math.radians(TILT)) - E_T * math.sin(math.radians(TILT)); E_C = np.array((602, 209, 58.)) - E_N * EYE
def eyes(M):
    th = np.radians((4, 9, 14, 19, 24, 29, 34, 39, 47, 60, 74, 88)); al = np.linspace(0, 2 * math.pi, 24, endpoint=False); g = unit(E_N - .10 * E_T); gu = unit(E_V - g * (E_V @ g)); gf = np.cross(gu, g); gf *= np.sign(gf @ E_F); R = EYE + 1.5 * (1 - st(np.degrees(th), 6, 36))
    d = np.cos(th)[:, None, None] * g + np.sin(th)[:, None, None] * (np.sin(al)[:, None] * gf + np.cos(al)[:, None] * gu); d = np.r_[[g], d.reshape(-1, 3)]; C = E_C + d * np.r_[EYE + 1.5, np.repeat(R, len(al))][:, None]; r = (th / th[-1])[:, None] * .5; n = len(al); M.add("eye", H3(*C.T), [(0, 1 + (j + 1) % n, 1 + j) for j in range(n)] + [tuple(i + 1 for i in f) for f in grid(len(th), n, True)], np.r_[[(.5, .5)], np.stack((.5 + r * np.sin(al), .5 - r * np.cos(al)), -1).reshape(-1, 2)], "eye", np.repeat(H3(*E_C)[None], len(C), 0), out=d)
    ph = np.array((-66, -58, -52, -48, -44.5, -40, -34, -26, -17, -8, 0, 8, 17, 26, 34, 40, 44.5, 48, 52, 58, 66.)); edge = np.maximum(1 - (ph / HALF) ** 2, 0) ** .72 - np.maximum(np.abs(ph) - HALF, 0) * .02; thin = 1 - .7 * st(np.abs(ph), 32, 52)
    for nm, sg, h, rows_ in (("lidup", 1, UP, ((-.7, 5), (0, .4), (.9, -.7), (1.8, .4), (2.4, 3.5), (2.2, 8), (2.7, 13), (2.4, 20), (2.4, 34), (2.3, 52), (1.6, 72))), ("lidlow", -1, LOW, ((-.3, 5), (.3, .4), (1.2, -.6), (2.1, .4), (2.5, 3.5), (2.2, 8), (2.7, 13), (2.1, 20), (1.6, 32), (1.0, 50)))):
        q = np.array(rows_, float); t = np.radians(sg * (h * (edge * (.60 + .40 * st(ph, -42, 16) if sg > 0 else 1))[None] + q[:, 1:])); p = np.radians(ph)[None]; d = (np.cos(t) * np.cos(p))[..., None] * E_N + (np.cos(t) * np.sin(p))[..., None] * E_F + np.sin(t)[..., None] * E_V; C = E_C + d * (EYE + np.where(q[:, :1] > 0, q[:, :1] * thin + .5 * (1 - thin), q[:, :1]))[..., None]
        M.add(nm, H3(*np.moveaxis(C, -1, 0)), grid(len(q), len(ph)), np.stack(np.broadcast_arrays((ph[None] + 66) / 132, q[:, 1:] / 72 * .97 + .015 + .01 * (q[:, 1:] < 0)), -1), "lid", np.repeat(H3(*E_C)[None], C.shape[0] * C.shape[1], 0), out=d)
def build(M):
    eyes(M)
    R = rows(); X, Y, L = head_grid(); n, nc = X.shape; full = grid(n, nc); co = H3(X, Y, L); c = np.repeat(H3(X.mean(1), Y.mean(1), 0)[:, None], nc, 1); uv = np.stack(np.broadcast_arrays(np.linspace(0, 1, n)[:, None], (np.r_[np.linspace(0, .62, NU), np.linspace(.625, 1, NL)])[None]), -1)
    up = [f for f in full if f[0] % nc < NU - 1]; lo = [f for f in full if f[0] % nc >= NU]; cl = np.sin(np.linspace(0, math.pi / 2, NL)); jw = np.empty((n, nc)); jw[:, :NU] = jaw_up(R[:, 2:3], R[:, 3:4] - Y[:, :NU]); jw[:, NU:] = jaw_lo(R[:, 2:3], cl[None])
    cen = np.stack((X, Y, L), -1); o = np.stack((X - (X[:, :1] + X[:, -1:]) / 2 - 12 * (R[:, 2:3] < 520), (Y - (Y[:, :1] + Y[:, -1:]) / 2), L + 1), -1)
    for nm, js in (("skull", np.arange(NU)), ("jaw", np.arange(NU, nc))): k = len(js); M.add(nm, co[:, js], grid(n, k), uv[:, js], "skin", c[:, js], jw=jw[:, js], out=o[:, js])
    # ---- the mouth: everything is offset inward from the lip line, as seen from below
    b0 = int(np.argmin(abs(R[:, 2] - 682))); I = np.arange(b0, n); mx, my, ml = R[I, 2], R[I, 3], L[I, NU - 1]; T = np.stack((np.gradient(mx), np.gradient(ml)), 1); T /= np.linalg.norm(T, axis=1)[:, None]; nn = np.stack((-T[:, 1], T[:, 0]), 1); nn[mx > 560] = nn[mx > 560] * (.4, 1); nn[-1] = (1, 0); nn *= np.where(nn[:, 0] * 1 + -nn[:, 1] < 0, -1, 1)[:, None]; hide = 6 * st(mx, CORNER + 2, 668)
    def off(d): d = d + hide; return mx + nn[:, 0] * d, np.maximum(ml + nn[:, 1] * d, 0)
    k_ = len(I); wu, wl = jaw_up(mx, 0), jaw_lo(mx, 0); wl2 = jaw_lo(mx, .6); u = np.linspace(0, 1, k_)
    def sheet(nm, prof, arch, sgn, wa, wb, page, start):
        C = []; W = []
        for d, dy in prof: x, l = off(d); C.append(np.stack((x, my + dy, l), -1)); W.append(wa)
        e = C[-1]; low = arch * (.35 + .65 * st(e[:, 2], 2, 22))
        for t in (.3, .65, 1.): C.append(np.stack((e[:, 0], e[:, 1] + low * (1 - (1 - t) ** 2), e[:, 2] * (1 - t)), -1)); W.append(wa + (wb - wa) * t)
        C = np.stack(C, 1); m = C.shape[1]; W = np.stack(W, 1); o = np.zeros_like(C); o[..., 1] = sgn; o[..., 2] = -.25; o[:, :1] = 0; M.add(nm, H3(C[..., 0], C[..., 1], C[..., 2]), grid(k_, m), np.stack(np.broadcast_arrays(u[:, None], np.linspace(0, 1, m)[None]), -1), page, jw=W, out=o); return C, W
    A, Wa = sheet("palate", [(0, 0), (2.5, 1.2), (5, .5), (7.5, .2), (11, -3), (14, -9)], -13, 1, wu, 0 * wu, "palate", 0); F, Wf = sheet("mfloor", [(0, 0), (2.5, -.6), (5, .4), (7.5, .4), (11, 3), (14, 6)], 3.5, -1, wl, wl2, "mfloor", 0)
    # ---- cheeks: skin between the jaws, folded away when the mouth is shut
    s_ = np.flatnonzero(mx > 597); K = 6; tk = np.linspace(0, 1, K); back = np.interp(mx[s_], (597, 668), (20, 0)); oo = np.argsort(mx)
    for nm, ca, sgn, S in (("cheekin", 2, -1, s_), ("cheekout", 1, 1, s_[mx[s_] < CORNER + 5])):
        C = np.empty((len(S), K, 3)); W = np.empty((len(S), K))
        for a, i in enumerate(S):
            f = 2 if i == s_[-1] else ca; pa, pb = A[i, f], F[i, f]; q = pa + (pb - pa) * tk[:, None]; h = back[np.searchsorted(s_, i)] * np.sin(math.pi * tk); q[:, 0] += h; q[:, 1] += np.interp(q[:, 0], mx[oo], my[oo]) - my[i]; q[1:-1, 2] = np.minimum(np.interp(q[1:-1, 0], mx[oo], ml[oo]) - (7 if f == 2 else 5), 1e3); C[a] = q; W[a] = wu[i] + (wl[i] - wu[i]) * tk
        o = np.zeros_like(C); o[..., 2] = sgn; M.add(nm, H3(C[..., 0], C[..., 1], C[..., 2]), grid(len(S), K), np.stack(np.broadcast_arrays(np.linspace(0, 1, len(S))[:, None], tk[None]), -1), "cheek", jw=W, out=o); CH = (C, W) if nm == "cheekin" else CH
    ring = np.concatenate((A[0, ::-1][:7], CH[0][0], F[0, 2:])); rw = np.concatenate((Wa[0, ::-1][:7], CH[1][0], Wf[0, 2:])); m = len(ring); q = np.r_[ring, [ring.mean(0) * (1, 1, 0) + (8, 0, 0)]]; M.add("throat", H3(q[:, 0], q[:, 1], q[:, 2]), [(j, j + 1, m) for j in range(m - 1)], np.full((m + 1, 2), .5), "throat", jw=np.r_[rw, .25], out=np.tile((-1., 0, 0), (m + 1, 1)))
    # ---- teeth along the gums, counted from the front
    x, l = off(8.5); f = I[::-1] - b0; g = np.stack((x, my, l), -1)[f]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.stack((mx, ml), -1)[f], axis=0), axis=1))]; at = lambda z: np.array([np.interp(z, s, g[:, k]) for k in range(3)])
    for k, (z, ln, r, gr) in enumerate([(4,7,2.5,.03),(10.5,7.5,2.7,.03),(17.5,7,2.6,.03),(29,15,5.6,.24),(43,6,2.4,.03),(52,7,2.8,.05),(62,8,3.1,.06),(73,8.5,3.3,.06),(84,8.5,3.3,.06),(95,8,3.1,.06),(105,7,2.8,.05),(114,6,2.5,.04)]): p = at(z); tooth(M, f"fang{k}", 0, p + (0, -2.2, 0), np.array((0, 1., 0)), ln, r, 0., np.array((.10, 0, -.02)), gr)
    for k, (z, ln, r, gr) in enumerate([(3.5,5,2.2,-.02),(9.5,5.5,2.3,-.02),(21,13,5.2,-.20),(36,6,2.5,-.03),(47,7,2.8,-.05),(57,8,3.1,-.06),(68,8.5,3.3,-.06),(79,8.5,3.3,-.06),(90,8,3.1,-.05),(100,7,2.8,-.05)]): p = at(z); p[2] = max(p[2] - 2.2, 0); p[0] += 2; tooth(M, f"jfang{k}", 0, p + (0, 3., 0), np.array((0, -1., 0)), ln, r, float(np.interp(p[0], mx[oo], wl[oo])), np.array((.10, 0, .02)), gr)
    # ---- tongue
    tx = np.array((694, 676, 655, 630, 605, 582, 562, 546, 535, 528, 525.)); tw = np.array((13, 15, 17, 18.5, 18, 17, 15.5, 13.5, 10.5, 6, .5)); th = np.array((6, 7, 7.5, 7, 6, 5.5, 5, 4.4, 3.8, 2.6, .4)); ty = np.interp(tx, mx[oo], my[oo]) + 7.5 - 2.5 * st(tx, 640, 700); a = np.linspace(0, math.pi, 7); v = np.empty((len(tx), 7, 3)); v[..., 0] = tx[:, None]; v[..., 1] = ty[:, None] - th[:, None] * np.cos(a) * np.where(a < 1.6, 1, .5) + 1.8 * (th[:, None] / 7) * np.exp(-(a / .35) ** 2); v[..., 2] = tw[:, None] * np.sin(a)
    o = np.zeros_like(v); o[..., 1] = -np.cos(a) * 4; o[..., 2] = np.sin(a); M.add("tongue", H3(v[..., 0], v[..., 1], v[..., 2]), grid(len(tx), 7), np.stack(np.broadcast_arrays(np.linspace(0, 1, len(tx))[:, None], np.linspace(0, 1, 7)[None]), -1), "tongue", jw=np.repeat(jaw_lo(tx, .6)[:, None], 7, 1), out=o)
    # ---- antlers, ears, whiskers
    for k, Q in enumerate(ANT):
        Q = spline(np.array(Q, float), 31 if k == 0 else 13); cn, ce, a = tube(H3(Q[:, 0], Q[:, 1], Q[:, 2]), Q[:, 3] / 360, 15 if k == 0 else 11, side=(1, 0, 0)); t_ = np.linspace(0, 1, len(Q))[:, None]; ce_ = np.asarray(ce).reshape(len(Q), -1, 3); cn = ce_ + (cn - ce_) * (1 + (1 - t_ ** 3) * (.13 * np.cos(4 * a[None] + 2.2 * t_ * (1 if k == 0 else .5)) + (.055 * np.sin(44 * t_) * (1 - t_) if k == 0 else 0)))[..., None];      # long ridges that wind up the horn, growth rings near the root
        M.add(f"antler{k}", cn, grid(len(Q), len(a), True), np.stack(np.broadcast_arrays((np.linspace(0, 1, len(Q)) if k == 0 else np.linspace(.45, 1, len(Q)))[:, None], (np.minimum(a, 2 * math.pi - a) / math.pi)[None]), -1), "horn", ce, jw=np.zeros(len(Q) * len(a)))
    geo.solid(M, "ear", EAR, 14, lambda p: (lambda t: H3(p[:, 0], p[:, 1], 66 + 56 * t - 13 * np.exp(-((p[:, 1] - 188 + (p[:, 0] - 680) * .60) / 13) ** 2)))(np.clip((p[:, 0] - 655) / 131, 0, 1)), lambda p, d: .001 + .010 * np.minimum(d, 12) / 12, "ear", geo.flat("ear"))
    W = np.array([(530, 262, 22)] + geo.WHISK, float); w = spline(W, 44); g_ = np.exp(-(np.arange(-7, 8) / 3.) ** 2); w[1:-1] = np.stack([np.convolve(np.pad(w[:, k], 7, mode="reflect", reflect_type="odd"), g_ / g_.sum(), "valid") for k in range(3)], 1)[1:-1]; r = 4.9 * (1 - .88 * np.linspace(0, 1, 44) ** .8) / 360; cn, ce, a = tube(H3(w[:, 0], w[:, 1], w[:, 2]), r, 6); M.add("whisker", cn, grid(44, 6, True), np.stack(np.broadcast_arrays(np.linspace(0, 1, 44)[:, None], (np.abs(a / math.pi - 1))[None]), -1), "white", ce)
    # ---- spikes
    for k, (p, w, t) in enumerate(BLADES[:12]):      # cheek frill: soft locks that run into the mane
        p = np.array(p, float); h_ = spline(np.c_[np.arange(len(p)), 0 * np.arange(len(p)), p], 9)[:8, 2:]; h_[0, :2] -= .25 * (h_[2, :2] - h_[0, :2]); h_[:, 2] += np.interp(np.linspace(0, 1, 8), (0, .22, 1), (-7, 3, 6)); blade(M, f"spikeh{k}", h_, w * 1.25, .34, (-.25, -.1, 1), jaw_at(*p[0][:2], R), n=9, base=.80); D_ = p[-1] - p[-2]; p = np.r_[p, [p[-1] + D_ * .55 + (0, -5, 3)]]; j_ = jaw_at(*p[0][:2], R); fr = lambda s, l, j_=j_: {("cheek" if j_ < .35 else "chop") + s: 1.}; d_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q_ = spline(np.c_[d_, 0 * d_, p], 9)[:, 2:]; t_ = np.linspace(0, 1, 9); ln_ = d_[-1]; q_[:, 1] += ln_ * .055 * np.sin(6.0 * t_ + 2.6 + .5 * k) * t_
        q_ = spline(np.c_[t_, 0 * t_, q_], 25)[6:, 2:][::2]; t_ = np.linspace(0, 1, len(q_)); q_[:, 2] -= 5 * (1 - t_)      # the hair leaves from under the spike
        lock(M, f"spike{k}", q_[:, :2], q_[:, 2], w * .80, .34, j_, .15, fr, 5); e_ = q_.copy(); e_[:, 1] += (5 + w * .5) * t_ * (1 if k % 2 else -1); e_ = e_[0] + (e_ - e_[0]) * (.8 if k % 2 else 1.12); lock(M, f"spike{k}s", e_[:, :2], e_[:, 2] + 2.5, w * .42, .45, j_, .3, fr, 3)
    for k, (p, w, t) in enumerate(BLADES): 
        if k < 12: continue
        p = np.array(p, float); up_ = k >= 16; blade(M, f"spike{k}", p, w, t, (0, -.75 if up_ else -.15, .75 if up_ else 1) if up_ else (-.25, -.1, 1), jaw_at(*p[0][:2], R), n=6 if len(p) == 2 else 8)
    S = np.stack((X, Y, L), -1)[:, :NU]; on = lambda x, y: (lambda g: (S * g[..., None]).sum((0, 1)) / g.sum())(np.exp(-((S[..., 0] - x) ** 2 + (S[..., 1] - y) ** 2) / 14))
    for k, (a, r_) in enumerate([(a, r_) for r_ in (2, 1, 0) for a in np.arange(560 + 7 * (r_ % 2), 656, 14.)]): g_ = (a - 560) / 96; ln_ = 16 + 9 * g_ + 2 * r_; blade(M, f"spikeb{k}", [on(x, brow(x) - 2.5 - 8 * r_ - q_) + (0, 0, z) for x, z, q_ in ((a, -3.2, 0), (a + ln_ * .5, .8, .8), (a + ln_, 5. + 3. * g_, 4. + 2.5 * g_))], 5.8 + 5. * g_, .30, (-.15, -.70, .70), 0., n=7, base=.86)      # brow: three rows of small keeled shields, overlapping like tiles, longer toward the horn
    k = 0      # cheek and jaw: rows of small pointed scales between the eye, the mouth corner and the big ones behind
    for r_, (x0, ln_, w_) in enumerate(((626, 13, 4.6), (640, 17, 6.), (655, 21, 7.4))):
        for y_ in np.arange(226 + 6 * (r_ % 2) - 4 * r_, 292, 12.5):
            p = on(x0, y_); mo = float(np.interp(x0, R[::-1, 2], R[::-1, 3]))
            if abs(y_ - mo) < 6 and x0 < CORNER: continue
            a = math.radians(-14 + 52 * (y_ - 222) / 70); d = np.array((math.cos(a), math.sin(a), 0)); q = on(*(p + d * ln_)[:2]); blade(M, f"spikek{k}", [p - d * 5 - (0, 0, 3.5), p + d * ln_ * .25 + (0, 0, 1.8), q + (0, 0, 3.4 + r_)], w_ * 1.15, .36, (-.25, -.05, 1), jaw_at(x0, y_, R), n=7, base=.80); k += 1
    for k, (p, w) in enumerate(MID): blade(M, f"spikem{k}", [(x + 3, y + 5, l) for x, y, l in p], w * .80, .28, (-.85, -.5, 0), 0., n=8, mirror=False)
    for k, (p, w) in enumerate(CHIN): p = [p[0], tuple(np.array(p[0]) + .52 * (np.array(p[1]) - p[0])), tuple(np.array(p[0]) + .46 * (np.array(p[2]) - p[0]))]; blade(M, f"beard{k}", p, w * .50, .8, (-1, .3, .3 if p[0][2] else 0), 1., n=7, mirror=p[0][2] > 0)
    rs = np.random.RandomState(3); k = 0                                # overlapping scales from the forehead over the back of the head
    dU = np.gradient(S, axis=0); dV = np.gradient(S, axis=1); N = np.cross(dU, dV); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; N *= np.where((N[..., 2:] + 0) < 0, -1, 1)
    for a, xr in enumerate(np.arange(574, 700, 13.)):
        i = int(np.argmin(abs(R[:, 0] - xr))); sz = np.interp(xr, (574, 640, 740), (.62, 1, 1.25))
        for b_ in range(8):
            j = 2.2 + 2.05 * (b_ + .5 * (a % 2)); jj = int(j); y0 = Y[i, min(jj, NU - 1)]
            if j > NU - 6 or (xr < 660 and y0 > brow(X[i, jj]) - 19): continue
            p = S[i, jj]; q = N[i, jj].copy(); q = np.array((0, -1, .02)) if jj == 0 else q; d = S[max(i - 3, 0), jj] - p; d /= np.linalg.norm(d) + 1e-9; d = d + q * .36; d /= np.linalg.norm(d); ln = 29 * sz * rs.uniform(.85, 1.2); w = 12.5 * sz * rs.uniform(.9, 1.1); blade(M, f"spikec{k}", [p - q * 2.5 - d * 5, p + d * ln * .55 + q * 1., p + d * ln + q * (5 + 3 * sz)], w, .20, q, 0., n=5); k += 1
    # ---- flowing mane: head locks, crown tuft, then rows that follow the back of the neck
    for k, (g, l0, l1, w) in enumerate(MANE): flow(M, f"mane{k}", g, l0, l1, w * 1.08, 3, k, ln=1.84 if k in (0, 1, 3, 5, 11, 17) else 1.54, amp=1.12, chain=lambda s, l: (lambda u: {"manC": 1 - u, **({"man" + s: u} if u else {})})(0. if s == "M" else float(np.clip((np.abs(l).mean() - 6) / 26, 0, 1))))
    for k, (g, l0, l1, w) in enumerate(TUFT): flow(M, f"manetop{k}", g, l0, l1, w, 3, 40 + k, ln=1.15, amp=.85, turn=1.05, chain={"crown": 1.}, cards=6)
    for k, (g, l0, l1, w) in enumerate(WISP): flow(M, f"beardw{k}", g, l0, l1, w * 1.25, 2, 60 + k, jw=1., n=9, ln=1.5, chain={"beard": 1.}, cards=5)
    rs = np.random.RandomState(9); Q = spline(np.array(NECK, float), 40); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; O = np.c_[T[:, 1], -T[:, 0]]
    for k, i in enumerate(np.linspace(3, 35, 13).astype(int)):
        for s, l in enumerate((0, 13, 27)):
            z = i + (0, 1, 0)[s]; f = 1 - .25 * k / 12; dn = 50 - math.sqrt(2500 - l * l) + 5; p = Q[z] - O[z] * dn; a, o = T[z], O[z]; e = rs.uniform(.85, 1.2); up_ = rs.uniform(.75, 1.25) * (1 - .25 * s)
            flow(M, f"maneneck{k}_{s}", [p, p + a * 26 * f + o * 17 * up_, p + a * 62 * f * e + o * 27 * up_, p + a * 88 * f * e + o * 27 * up_, p + a * 112 * f * e + o * 40 * up_], l, l * 1.5, (12, 11, 9.5)[s] * f, (2, 1, 1)[s], 80 + 3 * k + s, ln=1.56, amp=.95, n=11, chain=lambda s_, l, q=min(max((k - 1.5) / 3.2, 0), 2.999), k=k: {f"nk{int(q)}{s_ if s_ != 'M' else 'LR'[k % 2]}": 1 - q % 1, f"nk{int(q) + 1}{s_ if s_ != 'M' else 'LR'[k % 2]}": q % 1}, cards=6)
