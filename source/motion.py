"""The moves. Poses are curves over frames; the feet are pinned by leg IK; tail, hair and whiskers are simulated on top, then every frame is written as keys.
Angles in degrees about the dragon's own axes: p nose down, y turn to its left, r lean left; wings: up, back, twist. Metres: x its left, y backwards, z up."""
import bpy, math, numpy as np; from mathutils import Matrix as M
FPS = 30; tau = 2 * math.pi; sin = lambda t: math.sin(tau * t); cos = lambda t: math.cos(tau * t)
def rot(ax, a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array({"X": ((1, 0, 0), (0, c, -s), (0, s, c)), "Y": ((c, 0, s), (0, 1, 0), (-s, 0, c)), "Z": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[ax], float)
def turn(n, p=0, y=0, r=0): return n, rot("Z", y) @ rot("Y", r) @ rot("X", p)
def wing(n, up=0, back=0, tw=0, yaw=0):
    if n == "wing4": return sum((wing(f"fan{c}t", up, back, tw, yaw) for c in range(5)), [])      # the outer part of every flight feather
    return [(n + s, rot("Z", -k * yaw) @ rot("Y", -k * up) @ rot("Z", k * back) @ rot("X", tw)) for s, k in ((".L", 1), (".R", -1))]
import geo; AIM = [math.degrees(math.atan2(-(t - r)[1], (t - r)[0])) for r, _, t in geo.fan()]
def fan(close, stack=1.):
    """closes the flight feathers toward the second one; the outermost turns most, the innermost 0.6 as much, and each column also leans a little more than the one before it, so they lie on each other like roof tiles"""
    return sum((wing(f"fan{c}", stack * 2.6 * c * abs(close), close * (.6 + .1 * c) / .9 * (AIM[1] - AIM[c])) for c in range(5)), [])
def tuck(k): return wing("wing1", 34 * k, 27 * k, 0, 6 * k) + wing("wing2", 4 * k, -20 * k) + wing("wing3", 4 * k, 46 * k) + fan(.80 * k)      # wings drawn in for a dive; also the Wing_Fold slider of the finished file
def face(snarl=0, flare=0, frown=0): return [(n + s, m(k)) for s, k in ((".L", 1), (".R", -1)) for n, m in (("lip", lambda k: rot("Z", 5 * snarl * k) @ rot("X", -17 * snarl)), ("nose", lambda k: rot("Z", 24 * flare * k)), ("brow", lambda k: rot("X", 11 * frown)))]      # 0..1 each: lip up, nostrils wide, brow down
def pair(n, p=0, out=0): return [(n + s, rot("X", p) @ rot("Y", -k * out)) for s, k in ((".L", 1), (".R", -1))]
def K(f, *k):
    """smooth curve through (frame, value) points: passes through them without stopping and never overshoots"""
    x, y = zip(*k); n = len(x)
    if f <= x[0]: return y[0]
    if f >= x[-1]: return y[-1]
    h = [b - a for a, b in zip(x, x[1:])]; s = [(b - a) / c for a, b, c in zip(y, y[1:], h)]; m = [0.] * n
    for i in range(1, n - 1):
        if s[i - 1] * s[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i])
    i = max(j for j in range(n - 1) if x[j] <= f); u = (f - x[i]) / h[i]; return (2*u**3 - 3*u**2 + 1) * y[i] + (u**3 - 2*u**2 + u) * h[i] * m[i] + (3*u**2 - 2*u**3) * y[i + 1] + (u**3 - u**2) * h[i] * m[i + 1]
ring = lambda f, f0, amp, every, fade: amp * math.exp(-(f - f0) / fade) * math.sin(tau * (f - f0) / every) if f > f0 else 0.      # a shake that dies away
def mix(A, B, k):
    a, b = {}, {}
    for d, L in ((a, A), (b, B)):
        for n, m in L: d[n] = d[n] @ m if n in d else m
    I = np.eye(3); return [(n, np.array(M(a.get(n, I).tolist()).to_quaternion().slerp(M(b.get(n, I).tolist()).to_quaternion(), k).to_matrix())) for n in {**a, **b}]
def toes(k, curl=0, spread=0, claw=0, thumb=None):
    """curl and spread of the single toes of the front ("f") or hind ("h") feet, in degrees: every toe bends about its own axis"""
    L = []
    for i, (dir_, far) in enumerate(((-33, -1), (-14, -.35), (14, .35), (43, 1))):
        for s, m in ((".L", 1), (".R", -1)): z = rot("Z", -dir_ * m); own = lambda p: z @ rot("X", p) @ z.T; L += [(f"{k}toes{i}a{s}", rot("Z", -spread * far * m) @ own(curl * .8)), (f"{k}toes{i}b{s}", own(curl)), (f"{k}toes{i}c{s}", own(curl * .35 + claw))]
    t = curl if thumb is None else thumb; return L + [(f"{k}toes9{c}{s}", rot("X", -t * g)) for c, g in (("a", .5), ("c", .5)) for s in (".L", ".R")]
# the two-legged body carries its chest high over its hind feet, which step forward under it; the neck turns back down so the head looks ahead
AHEAD = 0. if geo.ARMS else -.66
def upright(k=1.): return [] if geo.ARMS else [turn("pelvis", -12 * k), turn("spine", -11 * k), turn("chest", -12 * k), turn("neck1", 12 * k), turn("neck2", 9 * k), turn("neck3", 4 * k), turn("head", 10 * k)] + [turn(f"tail{i}", p * k) for i, p in ((1, 5), (2, 5), (3, 2))]
STAND = lambda k=1.: wing("wing1", 66 * k, 36 * k, 0, 12 * k) + wing("wing2", 5 * k, -3 * k) + wing("wing3", -2 * k, 40 * k) + wing("wing4", 0, 4 * k)
tail = lambda p, y=(0,) * 6: [turn(f"tail{i + 1}", p[i], y[i]) for i in range(6)] + [turn("tail7", .4 * p[5], .7 * y[5])]
FLAT = {k: (0., 0., 0., 0., 0.) for k in ("f.L", "f.R", "h.L", "h.R")[0 if geo.ARMS else 2:]}      # a foot: x, y, z from its place in the rest pose, heel lift, turn of the toes
LEG = lambda n: n.startswith(("farm", "ffoot", "ftoes", "hleg", "hfoot", "htoes"))
def out(L, loc=(0, 0, 0), feet=FLAT, rib=0., **k): return dict(L=L, loc=np.array(loc, float), feet=feet, rib=rib, **k)
# ---------------------------------------------------------------- the eight moves
def idle(f, N=180, high=1.):
    """two slow breaths, the weight goes from side to side, a look to the left and a short one to the right"""
    t = f / N; b = lambda lag=0.: K((2 * t - lag) % 1, (0, 0), (.42, 1), (.90, .03), (1, 0)); look = lambda lag=0.: K((t - lag) % 1, (0, 0), (.10, 0), (.21, 1), (.42, 1.06), (.53, .1), (.64, -.5), (.78, -.56), (.92, 0), (1, 0)); s = K(t, (0, 0), (.18, 1), (.42, .9), (.68, -.9), (.86, -.8), (1, 0)); up = max(look(.01), 0)
    L = STAND() + wing("wing1", 2.4 * b(.04), -1.2 * b(.04)) + wing("wing3", -2.2 * b(.10), 2 * b(.12)) + [turn("pelvis", 0, 1.3 * s, -1.8 * s), turn("spine", 0, -.8 * s, .6 * s), turn("chest", -1.0 * b(), 0, .8 * s), turn("neck1", -1.8 * b(.03) - 2 * up, 3 * look(.0)), turn("neck2", 1.2 * b(.08), 5 * look(.008)), turn("neck3", 1.2 * b(.12) - 2 * up, 6 * look(.016)), turn("head", .8 * b(.16) + 3 * up, 9 * look(.024), -4 * look(.03)), turn("jaw", 1.3 * b())]
    L += tail([0, 1, 2, 1, -1, -3], [3 + 1.0 * sin(2 * t), 5 + 1.6 * sin(2 * t - .06), 7 + 2.4 * sin(2 * t - .12), 9 + 3.4 * sin(2 * t - .18), 9 + 5 * sin(2 * t - .24), 6 + 8 * sin(2 * t - .30) + 5 * sin(3 * t)])
    L += face(0, .55 * b(.30), .25 * max(look(.02), 0))
    L += [("ear.L", rot("X", 0) @ rot("Z", -16 * K(f, (38, 0), (41, 1), (46, 0), (49, .8), (56, 0)))), ("ear.R", rot("Z", 18 * K(f, (118, 0), (121, 1), (128, 0))))]
    L += upright(high)
    return out(L, (.024 * s, 0, .007 * b() - .006 * abs(s)), rib=b())
def base(high=1.): return idle(0, high=high)["L"]
STEP = dict(N=40, duty=.64, sweep=.72)
def foot(u, lift, mid, side, b=STEP["duty"], w=STEP["sweep"], swing=1.):
    """one foot through one stride; u = 0 when it touches down. On the ground it goes straight back at walking speed, then swings forward"""
    u %= 1
    if u < b: s = u / b; return (-.035 * side, mid + w * (s - .5), .010 * K(s, (.60, 0), (1, 1)), 42 * K(s, (.60, 0), (1, 1)) if s < .999 else 42., 0.)
    s = (u - b) / (1 - b); v = w / b * (1 - b) * swing; y = (2*s**3 - 3*s**2 + 1) * w / 2 + (s**3 - 2*s**2 + s) * v - (3*s**2 - 2*s**3) * w / 2 + (s**3 - s**2) * v
    return (-.035 * side + .02 * side * math.sin(math.pi * s), mid + y, .010 * (1 - s) ** 2 + lift * math.sin(math.pi * s ** .72) ** .95, K(s, (0, 42), (.20, 54), (.58, 14), (.84, -13), (1, 0)), K(s, (0, 0), (.08, 1), (.30, 20), (.58, 10), (.84, -16), (1, 0)))
def walk(f, N=STEP["N"]):
    """heavy four-beat walk: left hind, left front, right hind, right front"""
    u = f / N; on = {"f.L": .25, "f.R": .75, "h.L": 0., "h.R": .5}; ft = {k: foot(u - on[k], .15 if k[0] == "f" else .12, .02 if k[0] == "f" else -.13, 1 if k[2] == "L" else -1) for k in FLAT}
    hy, cy = -4.5 * cos(u), -3.5 * cos(u - .25); hr, cr = -3.2 * cos(u - .32), -2.6 * cos(u - .57); fz, hz = [.020 * cos(2 * (u - m)) - .008 * cos(4 * (u - m) + .2) for m in ((.07, .32) if geo.ARMS else (.32, .32))]; p = math.degrees(math.atan2(hz - fz, 1.46)) + 1.2; nod = lambda lag=0.: cos(2 * (u - .10 - lag))
    L = STAND() + wing("wing1", 3.0 * cos(2 * (u - .16)), -2.5 * cos(2 * (u - .20))) + wing("wing3", -3.5 * cos(2 * (u - .27)), 2 * cos(2 * (u - .3))) + [("wing1.L", rot("Y", 1.6 * cos(u - .67))), ("wing1.R", rot("Y", 1.6 * cos(u - .67)))]
    L += [turn("pelvis", p, hy, hr), turn("spine", 0, (cy - hy) * .5, (cr - hr) * .5), turn("chest", 0, (cy - hy) * .5, (cr - hr) * .5), turn("neck1", 9 + 3.4 * nod(), -.35 * cy, -.3 * cr), turn("neck2", 5 + 1.2 * nod(.04), -.35 * cy, -.3 * cr), turn("neck3", -2 - 1.5 * nod(.06), -.2 * cy, -.2 * cr), turn("head", -11 - 2.6 * nod(.07), -.2 * cy, -.2 * cr), turn("jaw", 2 + 1.0 * nod(.2))]
    L += tail([1, 2, 2, 2, 0, -2], [1 - .8 * hy + 1.5 * sin(u - .02), 2 + 2.6 * sin(u - .08), 3 + 3.4 * sin(u - .15), 3 + 4 * sin(u - .23), 3 + 4.6 * sin(u - .32), 2 + 5 * sin(u - .42)]) + upright()
    return out(L, (.030 * cos(u - .445), 0, -.060 + (fz + hz) / 2), ft, .35 + .35 * sin(u))
RUN = dict(N=18, duty=.27, sweep=.98)
def gallop(f, N=RUN["N"]):
    """hind legs push off almost together, the body stretches through the air, the front legs catch it, the back folds and springs open again"""
    u = f / N; on = {"h.L": 0., "h.R": .09, "f.R": .48, "f.L": .58} if geo.ARMS else {"h.L": 0., "h.R": .5}; side = lambda k: 1 if k[2] == "L" else -1; b = RUN["duty"] if geo.ARMS else .40
    ft = {k: foot(u - on[k], .34 if k[0] == "f" else .30, -.06 if k[0] == "f" else -.20, side(k), b, RUN["sweep"], .30) for k in FLAT}
    hop = cos(2 * (u - .42)); p = -7 * cos(u - .30); c = cos(u - .92); pc = p + 6 * c; w = lambda lag: sin(u - lag)      # hop: twice a stride it flies; c: 1 folded .. -1 stretched
    if not geo.ARMS: p *= .3; c *= .3; pc *= .3
    L = mix(STAND(), tuck(.9), .55) + wing("wing1", 5 * cos(u - .55), 3 * cos(u - .6)) + wing("wing3", 4 * cos(u - .7), 0) + [turn("pelvis", p - 8 * c), turn("spine", 9 * c), turn("chest", 5 * c, 0, 2 * w(.5)), turn("neck1", 17 - .55 * pc + 2 * w(.1)), turn("neck2", 9 - .2 * pc), turn("neck3", -4), turn("head", -19 - .30 * pc - 2 * w(.2)), turn("jaw", 6 + 3 * w(.3))]
    L += tail([11 + 7 * c - .5 * p, 9 + 1.5 * w(.25), 6 + 2 * w(.35), 4 + 2 * w(.45), 2 + 2.5 * w(.55), 1 + 3 * w(.65)], [2 * w(.1), 2 * w(.2), 3 * w(.3), 3 * w(.4), 4 * w(.5), 4 * w(.6)]) + face(.2, .8, .5) + upright(); return out(L, (0, 0, -.11 + .075 * hop), ft, .5 * w(.1))
def fly(f, N=40, dn=.74, q=None):
    """one wing beat: down fast with the tips trailing, up slower with the wrists folded; the body is thrown up and sinks, the head stays level"""
    q = f / N if q is None else q; w = lambda x: x + .07 * sin(x); cs = lambda x: (lambda v: v if v > 0 else v * dn)(cos(w(x))); d = sin(w(q)); fold = max(0., -sin(w(q) - .03)) ** 1.4; hv = lambda lag=0.: -cos(q - .18 - lag); g = 3.5 * sin(q - .34)
    L = wing("wing1", 10 + 39 * cs(q), 2 - 7 * d + 13 * fold, -11 * d) + wing("wing2", 4 + 14 * cs(q - .06), -20 * fold) + wing("wing3", 24 * cs(q - .13), 4 + 34 * fold, -5 * d) + wing("wing4", 19 * cs(q - .21), 8 * fold)
    L += pair("farm1", 34 + g) + pair("farm2", 38 - g) + pair("ffoot", 34 + g) + pair("ftoes", 16) + pair("hleg1", 26 + g) + pair("hleg2", 12) + pair("hleg3", 40 - g) + pair("hfoot", 36 + g) + pair("htoes", 14) + toes("f", 26 + 2 * g, -6, 8) + toes("h", 22 - 2 * g, -4, 6)
    L += [turn("pelvis", 5 - 2.2 * sin(q - .08)), turn("chest", -1.5 * sin(q - .1)), turn("neck1", 17 + 9 * hv()), turn("neck2", 9 + 4 * hv(.03)), turn("neck3", -4 - 3 * hv(.05)), turn("head", -21 - 9 * hv(.02)), turn("jaw", 2)] + tail([6 + 1.5 * sin(q - .30), 6 + 2.5 * sin(q - .40), 5 + 3.5 * sin(q - .50), 2 + 4.5 * sin(q - .60), -2 + 5 * sin(q - .70), 1 + 6 * sin(q - .80)])
    return out(L, (0, 0, 2.0 + .20 * hv()), None, .3 + .3 * sin(q))
def climb(f, N=40):
    """strong beats up a steep slope: body and tail follow one long S, the head stays level"""
    q = f / N; w = lambda lag: sin(q - lag); L = fly(f, N)["L"] + [turn("root", -31 + 1.5 * w(.1)), turn("neck1", -24 + 2 * w(.2)), turn("neck2", -12), turn("neck3", 16), turn("head", 27 - 2 * w(.25))] + tail([7, 9, 11, 12, 13, 14], [3 * w(.1), 4 * w(.2), 5 * w(.3), 6 * w(.4), 7 * w(.5), 8 * w(.6)]) + pair("farm1", -14) + pair("hleg1", -12) + toes("f", 8, 4)
    return out(L, (0, 0, 2.3 + .22 * -cos(q - .18)), None, .5 + .4 * sin(q))
def dive(f, N=60):
    """head down with the wings drawn in, feathers stacked; only the tips tremble and the body sways a little"""
    q = f / N; w = lambda n, lag=0.: sin(n * q - lag); L = tuck(1 + .05 * w(2)) + wing("wing4", 2.5 * w(5) + 2, 0) + wing("wing1", 2 * w(1, .1), 0) + [turn("root", 37 + 1.5 * w(1)), turn("pelvis", 0, 0, 2.5 * w(1, .2)), turn("neck1", 2 + 2 * w(1, .1), 2 * w(1)), turn("neck2", 2, 2 * w(1, .05)), turn("neck3", -6), turn("head", -12 - 2 * w(1, .2), -4 * w(1)), turn("jaw", 2)] + tail([3, 3, 2, 1, -1, -3], [3 * w(1, .1), 4 * w(1, .2), 5 * w(1, .3), 7 * w(1, .4), 8 * w(1, .5), 10 * w(1, .6)])
    L += pair("farm1", 62) + pair("farm2", 40) + pair("ffoot", 30) + pair("ftoes", 12) + pair("hleg1", 46) + pair("hleg2", 4) + pair("hleg3", 20) + pair("hfoot", 46) + pair("htoes", 14) + toes("f", 34, -8, 8) + toes("h", 30, -6, 8) + face(.15, .6, .6); return out(L, (0, 0, 2.5 + .05 * w(1)), None, .1)
def dash(f, N=16):
    """very fast flight: one long arrow from nose to tail, wings half swept back with short hard beats"""
    q = f / N; w = lambda lag: sin(q - lag); G = lambda n: n.startswith(("wing", "fan")); L = mix([x for x in fly(0, q=q)["L"] if G(x[0])], tuck(1), .40) + wing("wing1", 7 * cos(q - .03), 0) + [x for x in dive(0)["L"] if LEG(x[0])] + toes("f", 34, -8, 8) + toes("h", 30, -6, 8)
    L += [turn("root", 7 + 1.2 * w(.1)), turn("neck1", 13 - 2 * w(.2)), turn("neck2", 5), turn("neck3", -7), turn("head", -17 + 1.5 * w(.25)), turn("jaw", 3)] + tail([1, 1, 1, 0, -1, -1], [1.5 * w(.1), 2 * w(.2), 2.5 * w(.3), 3 * w(.4), 4 * w(.5), 5 * w(.6)]) + face(.2, 1, .8)
    return out(L, (0, 0, 2.3 + .07 * -cos(q - .18)), None, .3)
def bank(f, N=60):
    """glides round a left turn: rolled over, outer wing high, the head looks back along the turn, the tail swings the other way"""
    q = f / N; w = lambda n, lag=0.: sin(n * q - lag); L = [x for x in mix(fly(0, q=q)["L"], wing("wing1", 12, -3) + wing("wing2", 5) + wing("wing3", 7, 2) + wing("wing4", 8), .66) if not LEG(x[0]) and not x[0].startswith(("neck", "head", "tail", "pelvis", "chest"))] + [x for x in fly(0, q=q)["L"] if LEG(x[0])]
    L += [turn("root", -6, 0, 36 + 3 * w(1)), turn("spine", 0, 5), turn("chest", 0, 7), turn("neck1", -6 + 2 * w(1, .1), 20), turn("neck2", -4, 22), turn("neck3", 2, 20), turn("head", 2 - 2 * w(1, .2), 22, -14)] + tail([5, 6, 7, 7, 6, 5], [7 + 2 * w(1, .1), 8 + 3 * w(1, .2), 9 + 4 * w(1, .3), 8 + 5 * w(1, .4), 5 + 6 * w(1, .5), -4 + 8 * w(1, .6)]) + wing("wing3", 3 * w(2, .1)) + toes("f", 6) + face(0, .3, .3)
    return out(L, (0, 0, 2.3 + .06 * w(1)), None, .3 + .3 * w(1))
def scratch(f, N=54):
    """rears up on its hind legs and slashes, right claw first, then the left, each time with the weight of the whole chest"""
    r = K(f, (0, 0), (4, -.10), (11, 1), (31, .94), (43, 0), (N, 0)); a, b = [lambda g, t=t: K(f - t, *g) for t in (12, 22)]; hit = a(((-4, 0), (0, 0), (4, 1), (11, 0))), b(((-4, 0), (0, 0), (4, 1), (11, 0))); side = hit[0] - hit[1]; any_ = sum(hit)
    L = base() + wing("wing1", -12 * r - 6 * any_, -20 * r) + wing("wing3", 4 * r, -24 * r) + [turn("pelvis", -25 * r + 6 * any_, 3 * side), turn("spine", -5 * r + 3 * any_, 4 * side), turn("chest", -4 * r + 5 * any_, 8 * side, 5 * side), turn("neck1", 9 * r - 4 * any_, -5 * side), turn("neck2", 9 * r, -4 * side), turn("neck3", 2 * r), turn("head", 13 * r - 4 * any_, -3 * side, 5 * side), turn("jaw", 20 * r + 8 * any_)]
    L += [turn(f"tail{i + 1}", v * r - 1.5 * any_, -2.5 * side) for i, v in enumerate((9, 8, 6, 4, 1, 0))] + face(.8 * r, .8 * r, r); ft = dict(FLAT)
    for k, h, s in (("f.R", a, -1), ("f.L", b, 1)):
        up = h(((-9, 0), (-1, 1), (1, .9), (5, 0))); cut = h(((-1, 0), (3.5, 1), (6, 1), (12, 0))); low = h(((1, 0), (6, 1), (12, 0)))      # claw drawn back and out, thrown forward, pulled down and in
        ft[k] = (s * (.20 * up - .24 * low), -.06 * r + .10 * up - .62 * cut, .60 * max(r, 0) + .34 * up + .10 * cut - .34 * low, 34 * r + 22 * up - 40 * cut, 26 * r + 16 * up - 44 * cut + 34 * low)
    return out(L + toes("f", 8 * r + 14 * any_, 9 * r, -10 * r), (.03 * side, .05 * r - .16 * any_, .02 * r - .05 * any_), ft, .6 * r)
def tailwhip(f, N=52):
    """draws the tail to its right, looks over the left shoulder, then the hips throw the tail round to the left like a whip"""
    a = lambda lag=0.: K(f - lag, (0, 0), (13, 1), (16, 1), (22, 0), (N, 0)); h = lambda lag=0.: K(f - lag, (0, 0), (15, 0), (25, 1), (29, .96), (43, 0), (N, 0)); low = a() + h()
    L = base() + wing("wing1", -5 * h(2), -12 * h(2)) + wing("wing3", 2 * h(3), -14 * h(3)) + [turn("pelvis", 2 * low, 7 * a() - 13 * h(), 3 * a() - 5 * h()), turn("spine", 0, -4 * a(.5) + 8 * h(.5)), turn("chest", 2 * low, -5 * a(.5) + 9 * h(.5), 3 * h(.5)), turn("neck1", 3 * low, 4 * a(1) + 13 * h(1)), turn("neck2", 0, 5 * a(1) + 14 * h(1)), turn("neck3", 0, 4 * a(1) + 13 * h(1)), turn("head", -4 * low, 4 * a(1) + 15 * h(1), -6 * h(1)), turn("jaw", 10 * h())] + face(.6 * low, .5 * low, low)
    L += [turn(f"tail{i}", (2.5 if i < 4 else 1.) * low, 15 * a(.5 * i) - (30 + 1.5 * i) * h(1.1 * i)) for i in range(1, 8)]
    return out(L, (.05 * a() - .06 * h(), .02 * low, -.07 * low), FLAT, .5 * a() - .2 * h())
def takeoff(f, N=74):
    """crouch with the wings raised, jump off the hind legs, two strong beats, then exactly the first pose of Fly"""
    c = K(f, (0, 0), (4, .05), (14, 1), (17, 1), (24, -.18), (30, 0)); s = min(max((f - 17) / (N - 17), 0), 1); q = (s**3 - 2*s**2 + s) * 2.45 + (3*s**2 - 2*s**3) * 2 + (s**3 - s**2) * (N - 17) / 40; air = fly(0, q=q if f < N else 0, dn=K(f, (17, .05), (30, .12), (50, .62), (62, .74)))["L"]
    p = K(f, (0, 0), (14, 6), (18, 4), (25, -17), (34, -19), (54, -9), (N, 0)); low = base() + [turn("pelvis", K(f, (0, 0), (14, 5), (24, 0))), turn("neck1", 16 * max(c, 0) - 6 * max(-c, 0)), turn("neck2", 8 * max(c, 0)), turn("head", -20 * max(c, 0))]; k = K(f, (2, 0), (16, 1)); body = K(f, (18, 0), (36, 1))
    W = lambda n: n.startswith("wing"); L = mix([x for x in low if W(x[0])], [x for x in air if W(x[0])], k) + mix([x for x in low if not W(x[0])], [x for x in air if not W(x[0]) and not LEG(x[0])], body) + [turn("root", p if f > 24 else 0), turn("pelvis", p if f <= 24 else 0)] + [turn(f"tail{i}", .30 * max(-p, 0)) for i in range(1, 7)]
    if f <= 24: h = K(f, (15, 0), (24, 1)); lift = K(f, (17, 0), (24, 1)); return out(L, (0, -.10 * K(f, (14, 0), (24, 1)), -.27 * c), {k_: (0, 0, .03 * K(f, (21, 0), (24, 1)), 46 * h, 0) if k_[0] == "h" else (0, .04 * lift, .30 * lift, 50 * lift, 30 * lift) for k_ in FLAT}, max(c, 0))
    z = K(f, (24, .049), (31, .47), (39, .90), (47, 1.12), (57, 1.62), (67, 1.94), (N, 2.0)) + K(f, (28, 0), (N, 1)) * .20 * -cos(q - .18); return out(L, (0, -.10 * (1 - body), z), None, .3, legs=(24, K(f, (24, 0), (34, .3), (54, 1)), [x for x in air if LEG(x[0])]))
def bite(f, N=44):
    """coils back, the whole body drives over the planted feet, jaws snap shut, tears twice, comes back"""
    a = lambda lag=0.: K(f - lag, (0, 0), (10, 1), (12, .96), (16, 0), (44, 0)); h = lambda lag=0.: K(f - lag, (0, 0), (11, 0), (16.5, 1), (24, .96), (28, .9), (40, 0), (44, 0)); j = K(f, (0, 0), (8, .25), (13, 1), (15.5, 1), (17.5, 0), (N, 0)); tear = K(f, (17, 0), (19, 1), (25, .8), (29, 0)) * math.sin(tau * (f - 17) / 7.); back = K(f, (30, 0), (37, 1), (N, 0))
    L = base() + wing("wing1", 5 * a() - 15 * h(1), -10 * h(1)) + wing("wing3", 6 * a(1) + 4 * h(2), -20 * a(1) - 16 * h(2)) + [turn("pelvis", -3 * a() + 3 * h(), 1.5 * tear), turn("chest", -6 * a(.3) + 6 * h(.3), 2 * tear), turn("neck1", -21 * a(.6) + 39 * h(.6) - 3 * back, 3 * tear), turn("neck2", -15 * a(1) + 22 * h(1), 5 * tear), turn("neck3", 9 * a(1.4) - 18 * h(1.4), 7 * tear), turn("head", 21 * a(1.6) - 34 * h(1.7) + 2 * back, 9 * tear, 12 * tear), turn("jaw", 36 * j)] + face(max(j, .7 * h()), .8 * a() + .6 * j, h()) + [turn(f"tail{i}", 1.5 * h(i) + 1.6 * a(i), 3 * a(i) - 4 * h(i) - 2 * tear) for i in range(1, 7)]
    return out(L, (0, .115 * a() - .25 * h(), -.095 * a() - .105 * h()), {k: (0, 0, 0, 24 * h() if k[0] == "h" else 6 * a(), 0) for k in FLAT}, .6 * a() - .2 * h())
def breath(f, N=68):
    """fills its chest, rears back, then throws the head forward and sweeps while the push rocks the body"""
    a = lambda lag=0.: K(f - lag, (0, 0), (16, 1), (19, 1), (25, 0), (N, 0)); h = lambda lag=0.: K(f - lag, (0, 0), (18, 0), (25, 1), (50, .94), (62, 0), (N, 0)); shake = h() * (.7 * math.sin(f * 2.1) + .5 * math.sin(f * 3.7 + 1)); sweep = K(f, (22, 0), (29, -1), (39, .4), (48, 1), (58, 0))
    L = base() + wing("wing1", 6 * a() - 15 * h(1), -8 * a() - 6 * h(1)) + wing("wing3", 6 * a(1) + 2 * h(2), -34 * h(2)) + [turn("pelvis", -3 * a() + 2 * h()), turn("chest", -5 * a(.5) + 3 * h(.5), 1.5 * sweep), turn("neck1", -17 * a(1) + 19 * h(.8), 2 * sweep), turn("neck2", -15 * a(1.5) + 14 * h(1.2), 3 * sweep), turn("neck3", 5 * a(2) - 8 * h(1.6), 4 * sweep), turn("head", 17 * a(2) - 22 * h(2) + .8 * shake, 5 * sweep, -2 * sweep), turn("jaw", 9 * a() + 30 * h() + 1.4 * shake)] + face(.9 * h(), a() + .5 * h(), .8 * h()) + [turn(f"tail{i}", 2 * a(i) + 1.8 * h(i), 3 * h(i)) for i in range(1, 7)]
    return out(L, (.012 * sweep, .11 * a() - .10 * h() + .006 * shake, -.075 * a() - .07 * h() + .003 * shake), {k: (0, 0, 0, 8 * a() if k[0] == "f" else 0, 0) for k in FLAT}, 1.5 * a() + h() * K(f, (24, 1.2), (52, -.5)))
def roar(f, N=84):
    """fills its chest, then rears up with the wings thrown open and roars at the sky, head shaking"""
    a = lambda lag=0.: K(f - lag, (0, 0), (15, 1), (18, 1), (26, 0), (N, 0)); h = lambda lag=0.: K(f - lag, (0, 0), (17, 0), (27, 1), (60, .95), (76, 0), (N, 0)); shake = h() * (.6 * math.sin(f * 1.9) + .5 * math.sin(f * 3.3 + 1)); sway = h(2) * math.sin(tau * (f - 22) / 34)
    L = base() + wing("wing1", 5 * a() - 16 * h(1) + 1.2 * shake, 5 * a() - 24 * h(1)) + wing("wing2", 6 * h(2)) + wing("wing3", 5 * a(1) + 3 * h(2), -36 * h(2)) + wing("wing4", 0, -3 * h(3)) + [turn("pelvis", 2 * a() - 1.5 * h()), turn("chest", 4 * a(.5) - 3 * h(.5), 1.5 * sway), turn("neck1", 15 * a(1) - 17 * h(.8), 2 * sway), turn("neck2", 9 * a(1.5) - 8 * h(1.2), 3 * sway), turn("neck3", -3 * a(2) - 3 * h(1.6), 3 * sway), turn("head", -16 * a(2) + 3 * h(2) + .9 * shake, 4 * sway, 3 * sway), turn("jaw", 5 * a() + 36 * h(.5) + 1.6 * shake)] + face(h(), .6 * a() + h(), h()) + [turn(f"tail{i}", 1.5 * a(i) + 1.5 * h(i), 4 * sway) for i in range(1, 7)]
    return out(L, (.008 * sway, .06 * a() + .07 * h() + .004 * shake, -.06 * a() - .085 * h() + .003 * shake), FLAT, 1.5 * a() + h() * K(f, (26, 1.2), (62, -.5)))
def flap(f, N=64):
    """stands and beats its wings twice: a show of strength, without leaving the ground"""
    k = K(f, (0, 0), (9, 1), (50, 1), (N, 0)); q = K(f, (0, -.12), (10, .02), (50, 1.96), (N, 2.1)); up = -cos(q - .18) * k; air = [x for x in fly(0, q=q, dn=.10)["L"] if x[0].startswith(("wing", "fan"))]
    return out(mix(STAND(), air, k) + [x for x in base() if not x[0].startswith(("wing", "fan"))] + [turn("pelvis", -1. * up), turn("chest", -1.5 * up - 1 * k), turn("neck1", -5 * k + 4 * up), turn("neck2", 2 * up), turn("head", 4 * k - 4 * up), turn("jaw", 5 * k)] + face(.2 * k, .5 * k, .3 * k) + [turn(f"tail{i}", 2 * k + .6 * up) for i in range(1, 7)], (0, .02 * k, .022 * up - .065 * k), FLAT, .4 * k + .3 * up)
def land(f, N=74):
    """only the wings: brakes with two beats that get smaller, then folds them. Body and legs run through TakeOff backwards, see run()"""
    return out(mix(fly(0, q=K(f, (0, 0), (20, .52), (44, 1.35), (N, 2)), dn=K(f, (0, .74), (22, .5), (40, .08), (N, .05)))["L"], STAND(), K(f, (42, 0), (70, 1))) + [turn(f"tail{i}", 5 * K(f, (30, 0), (46, 1), (58, 1), (N, 0))) for i in range(2, 7)], (0, 0, 0), "back")
def hit(f, N=30):
    """the blow lands on the head: neck whips round, body is shoved back over the feet, one front foot catches it"""
    h = lambda lag=0., soft=0: K(f - lag, (0, 0), (3 + soft, 1), (7 + soft, .82), (21, 0), (N, 0)); sh = lambda i: ring(f, 5 + i, 1, 9, 5) * K(f, (18, 1), (N, 0)); st = K(f, (3, 0), (8, 1)); go = K(f, (17, 0), (24, 1))
    L = base() + wing("wing1", -14 * h(1), 14 * h(1)) + wing("wing3", 22 * h(2), 4 * sh(2)) + [turn("pelvis", -3 * h(.6), 3 * h(.6), 2 * h(.6)), turn("chest", -5 * h(.5, 1), 5 * h(.5, 1), 4 * h(.5, 1)), turn("neck1", -21 * h(.3) + 5 * sh(0), 11 * h(.3)), turn("neck2", -13 * h(.2) + 4 * sh(1), 10 * h(.2)), turn("neck3", 6 * h(), 9 * h(), 3 * sh(1)), turn("head", 12 * h() - 6 * sh(2), 18 * h() - 5 * sh(2), 14 * h()), turn("jaw", 19 * h(1))] + [turn(f"tail{i}", 1 * h(i), 3.2 * h(i)) for i in range(1, 7)]
    if not geo.ARMS: L += wing("wing1", 14 * h(1), -12 * h(1))      # the body is steeper, so the wings stay up or their tips dig in
    fr = (0, .14 * (st - go), .07 * (math.sin(math.pi * st) + math.sin(math.pi * go)), 18 * (math.sin(math.pi * st) + math.sin(math.pi * go)), 0); return out(L, (.03 * h(1, 1), .17 * h(.6, 2), -.15 * h(.6, 2)), {**FLAT, "f.R": fr}, -.5 * h())
def faint(f, N=78):
    """staggers, front knees give way, then the hind legs; the body drops, the neck and head follow, the wings sink last"""
    a = K(f, (0, 0), (9, .05), (17, .16), (31, 1), (N, 1)); d = K(f, (0, 0), (15, .04), (24, .2), (37, 1), (N, 1)); n = lambda lag=0.: K(f - lag, (0, 0), (9, -.30), (20, -.18), (36, .30), (50, 1), (N, 1)); hd = K(f, (0, 0), (9, -.4), (24, -.3), (40, .3), (54, 1), (57, .93), (61, 1), (N, 1)); w = lambda lag=0.: K(f - lag, (0, 0), (8, -.10), (22, .06), (46, .85), (60, 1), (N, 1)); sway = K(f, (0, 0), (8, 1), (18, -1.1), (30, .2), (38, 0)); s = lambda i: K(f - i, (6, 0), (31, 1), (N, 1))
    low = base(1 - a); L = [x for x in low if not x[0].startswith(("wing", "tail"))] + mix([x for x in low if x[0].startswith("tail")], [], s(1)) + STAND(1 - w()) + wing("wing1", -11 * w(), 14 * w()) + wing("wing2", -6 * w(1), 0) + wing("wing3", 6 * w(2), 26 * w(2))
    L += [turn("pelvis", 0, 2 * sway, 5 * sway), turn("chest", 5 * n(), 0, 2 * sway), turn("neck1", 57 * n(1), 8 * n(1) + 6 * sway), turn("neck2", 27 * n(2), 12 * n(2) + 4 * sway), turn("neck3", -34 * n(3), 14 * n(3)), turn("head", -47 * hd, 8 * hd - 8 * sway, 10 * hd + 6 * sway), turn("jaw", 9 * n(3) + 12 * K(f, (50, 0), (54, 1), (62, 0)) + 8 * K(f, (4, 0), (10, 1), (24, 0)))]
    L += pair("farm1", 38 * a, 14 * a) + pair("farm2", -108 * a) + pair("ffoot", 70 * a) + pair("hleg1", -58 * d, 20 * d) + pair("hleg2", 66 * d) + pair("hleg3", -92 * d) + pair("hfoot", 84 * d) + [turn(f"tail{i + 1}", p * s(i), y * s(i)) for i, (p, y) in enumerate(((2, 5), (2, 8), (1, 9), (-8, 9), (-17, 9), (22, 6), (9, 5)))]
    return out(L, (.03 * sway, 0, 0), "fall", K(f, (0, 0), (40, .4), (46, -1.2), (N, -.8)), level=K(f, (26, 0), (38, 1)))
# how far the upper lid is down, 0 open .. 1 shut
LID = {"Idle": ((19, 0), (21.5, 1), (22.5, 1), (27, 0), (95, 0), (97.5, 1), (98.5, 1), (102, .1), (104, .1), (106, .9), (110, 0), (153, 0), (155.5, 1), (156.5, 1), (161, 0)), "TakeOff": ((0, 0), (12, .35), (20, .2), (26, 0)), "Bite": ((0, 0), (10, .05), (15, .35), (17.5, .85), (25, .55), (34, .05), (43, 0)), "Breath": ((0, 0), (15, .5), (21, .1), (28, .38), (50, .38), (62, 0)), "Roar": ((0, 0), (14, .55), (22, .05), (30, .32), (58, .32), (74, 0)), "Scratch": ((0, 0), (8, .1), (13, .4), (18, .2), (23, .4), (30, .15), (44, 0)), "TailWhip": ((0, 0), (12, .2), (20, .45), (28, .3), (44, 0)), "Hit": ((0, 0), (2.5, 1), (8, .95), (14, .3), (17, .3), (19, .9), (23, 0)), "Faint": ((0, 0), (5, .7), (9, .15), (22, .4), (30, .25), (50, .8), (56, .6), (68, 1))}
def eyes(name, f):
    """lids blink about the long axis of the eye; in Idle the eyes jump first, then the head follows"""
    c = K(f, *LID[name]) if name in LID else 0.; look = lambda lag: K((f / 180 - lag) % 1, (0, 0), (.10, 0), (.21, 1), (.42, 1.06), (.53, .1), (.64, -.5), (.78, -.56), (.92, 0), (1, 0)); y = 17 * (look(-.045) - look(.03)) if name == "Idle" else 0.; return c, y
MOVES = [m for m in [("Idle", 181, idle, True), ("Walk", 41, walk, True), ("Fly", 41, fly, True), ("TakeOff", 75, takeoff, False), ("Bite", 45, bite, False), ("Breath", 69, breath, False), ("Hit", 31, hit, False), ("Faint", 79, faint, False), ("Climb", 41, climb, True), ("Dive", 61, dive, True), ("Bank", 61, bank, True), ("Roar", 85, roar, False), ("Flap", 65, flap, False), ("Land", 75, land, False), ("Gallop", RUN["N"] + 1, gallop, True), ("Dash", 17, dash, True), ("Scratch", 55, scratch, False), ("TailWhip", 53, tailwhip, False)] if (geo.WINGS or m[0] not in ("Dash", "Fly", "TakeOff", "Climb", "Dive", "Bank", "Roar", "Flap", "Land")) and (geo.ARMS or m[0] != "Scratch")]
# wind in m/s for each move: along x and y, and how gusty it is; the walking and flying dragon meets its own speed
WIND = {"Idle": (.35, .9, .8), "Walk": (.2, 1.7, .7), "Fly": (0, 9., 1.5), "TakeOff": (.35, .9, .8), "Bite": (.35, .9, .8), "Breath": (.35, .9, .8), "Hit": (.35, .9, .8), "Faint": (.35, .9, .6), "Climb": (0, 9., 1.5), "Dive": (0, 13., 1.6), "Bank": (-2.5, 8., 1.3), "Roar": (.35, .9, .8), "Flap": (.35, .9, .8), "Land": (.35, .9, .8), "Gallop": (.1, 6.5, 1.2), "Dash": (0, 16., 1.8), "Scratch": (.35, .9, .8), "TailWhip": (.35, .9, .8)}
def run(rig, o, order, par, seg, co, WG, soft, bumps):
    """soft = chains that are simulated: name -> dict(bones, stiff (root, tip) in rad/s, damp, air, sag); bumps = capsules the hair cannot enter: (bone, a, b, radius)"""
    import json; ix = {n: i for i, n in enumerate(order)}; nb = len(order); P = [ix.get(par[n], -1) for n in order]; H = np.array([seg[n][0] for n in order]); E = np.array([seg[n][1] for n in order]); part = np.empty(len(co), "i"); o.data.attributes["part"].data.foreach_get("value", part); nm = np.array([n.split(".")[0] for n in json.loads(o["parts"])])[part]; J = {n: H[ix[n]] for n in order}
    c1 = np.c_[co, np.ones(len(co))]; solid = ~np.char.startswith(nm.astype(str), "hair"); G = {"f": np.char.startswith(nm, "ftoe") | (nm == "fleg"), "h": np.char.startswith(nm, "htoe") | (nm == "hleg"), "all": solid}; G = {k: (c1[v], WG[v]) for k, v in G.items()}
    def fk(T, loc):
        """T: frames x bones x 3x3 turns -> frames x bones x 4x4 that carry the rest pose along"""
        D = np.zeros((len(T), nb, 4, 4)); m = np.zeros((len(T), 4, 4)); m[:, 3, 3] = 1
        for i in range(nb): m[:, :3, :3] = T[:, i]; m[:, :3, 3] = H[i] - T[:, i] @ H[i] + (loc if P[i] < 0 else 0); D[:, i] = D[:, P[i]] @ m if P[i] >= 0 else m
        return D
    def low(k, D): c, w = G[k]; return float((w * (c @ D[:, 2].T)).sum(1).min())
    def compose(L, legs=None):
        T = np.tile(np.eye(3), (nb, 1, 1))
        for n, m in L:
            if n in ix: T[ix[n]] = T[ix[n]] @ m
        return T
    def plant(T, loc, feet):
        """bends every leg so its foot stands where it should; returns how far the worst foot is out of reach"""
        D = fk(T[None], loc)[0]; miss = 0.; ang = lambda h, a: math.degrees(math.atan2(a[1] - h[1], h[2] - a[2]))
        for leg, (dx, dy, dz, heel, toe) in feet.items():
            k, s = leg[0], leg[1:]; up, lo, ft, ts = [n + s for n in (("farm1", "farm2", "ffoot", "ftoes") if k == "f" else ("hleg1", "hleg2", "hfoot", "htoes"))]; b = D[ix["chest" if k == "f" else "pelvis"]]; F = rot("X", heel); a = J[ts] + (dx, dy + AHEAD, dz) + F @ (J[ft] - J[ts]); go = lambda p: b[:3, :3] @ p + b[:3, 3]; h = go(J[up]); end = ft; e = a; turns = {}
            if k == "h": end = "hleg3" + s; l0 = np.linalg.norm(J[up] - J[ft]); S3 = rot("X", heel * .45 + .55 * (ang(h, a) - ang(J[up], J[ft])) - 80 * max(1 - np.linalg.norm(h - a) / l0, 0)); e = a + S3 @ (J[end] - J[ft]); turns[end] = S3
            kn, e0 = go(J[lo]), go(J[end]); A, B = np.linalg.norm(J[lo] - J[up]), np.linalg.norm(J[end] - J[lo]); v = e - h; d = np.linalg.norm(v); r = min(d, (A + B) * .997); miss = max(miss, d - r); u = v / d; unit = lambda x: x / np.linalg.norm(x); n = unit(np.cross(kn - h, e0 - h)); w0 = unit(e0 - h); ax = np.cross(w0, u); n1 = np.array(M.Rotation(math.atan2(np.linalg.norm(ax), w0 @ u), 3, ax.tolist())) @ n if np.linalg.norm(ax) > 1e-9 else n
            al = math.acos(np.clip((A * A + r * r - B * B) / (2 * A * r), -1, 1)); k1 = h + A * (np.array(M.Rotation(-al, 3, n1.tolist())) @ u); e1 = h + u * r; fr = lambda x: np.stack((unit(x), n, np.cross(unit(x), n)), 1); f1 = lambda x: np.stack((unit(x), n1, np.cross(unit(x), n1)), 1)
            turns[up] = f1(k1 - h) @ fr(kn - h).T @ b[:3, :3]; turns[lo] = f1(e1 - k1) @ fr(e0 - kn).T @ b[:3, :3]; turns[ft] = F; turns[ts] = rot("X", toe)
            for n_ in (up, lo, "hleg3" + s, ft, ts):
                if n_ in turns: q = par[n_]; T[ix[n_]] = (turns[q] if q in turns else b[:3, :3]).T @ turns[n_]
        return miss
    # ---- 1. body
    A = {}
    for name, N, fn, loop in MOVES:
        T = np.empty((N, nb, 3, 3)); loc = np.empty((N, 3)); rib = np.empty(N); miss = 0.; keep = None
        for f in range(N):
            m = fn(f)
            if m["feet"] == "back":      # the way down is the way up, played backwards, with wings of its own
                T[f], loc[f], rib[f] = [x[N - 1 - f] for x in A["TakeOff"]]; W = compose(m["L"])
                for n in order:
                    if n.startswith(("wing", "fan")): T[f, ix[n]] = W[ix[n]]
                    elif n.startswith("tail"): T[f, ix[n]] = T[f, ix[n]] @ W[ix[n]]      # held up, or its plume digs into the ground
                continue
            T[f] = compose(m["L"]); shut, gaze = eyes(name, f)
            for s in (".L", ".R"): ax = np.cross(E[ix["eye" + s]] - H[ix["eye" + s]], E[ix["lid" + s]] - H[ix["lid" + s]]); T[f, ix["lid" + s]] = np.array(M.Rotation(math.radians(-40 * shut), 3, ax.tolist())); T[f, ix["eye" + s]] = rot("Z", gaze)
            loc[f] = m["loc"]; rib[f] = m["rib"]
            if isinstance(m["feet"], dict): miss = max(miss, plant(T[f], loc[f], {k: v for k, v in m["feet"].items() if k in FLAT})); keep = [(n, T[f, ix[n]].copy()) for n in order if LEG(n)]
            elif m["feet"] == "fall" and not geo.ARMS:      # from the standing legs into the lying ones, always resting on the lowest point
                if f == 0: S0 = T[0].copy(); plant(S0, loc[0], FLAT)
                for n, x in mix([(n, S0[ix[n]]) for n in order if LEG(n)], [(n, T[f, ix[n]].copy()) for n in order if LEG(n)], K(f, (3, 0), (34, 1))): T[f, ix[n]] = x
                loc[f, 2] -= low("all", fk(T[f:f + 1], loc[f])[0])
            elif m["feet"] == "fall":        # the lowest points of front and hind legs both touch, later the whole body lies
                an = 0.; r = ix["pelvis"]; T0 = T[f, r].copy()
                for _ in range(5): T[f, r] = rot("X", an) @ T0; D = fk(T[f:f + 1], loc[f])[0]; an += math.degrees(math.atan2(low("f", D) - low("h", D), 1.85))
                T[f, r] = rot("X", an * (1 - m["level"])) @ T0; loc[f, 2] -= low("all", fk(T[f:f + 1], loc[f])[0])
            if "legs" in m: k, B = m["legs"][1:]; [T[f].__setitem__(ix[n], x) for n, x in mix(keep, B, k) if n in ix]
        A[name] = T, loc, rib; print("RIG", name, "frames", N, "| foot out of reach by %.3f m" % miss)
    # ---- 2. tail first, then everything that hangs on the moving body
    import sway
    for tier in sorted({c.get("tier", 0) for c in soft.values()}): sway.run(A, {k: c for k, c in soft.items() if c.get("tier", 0) == tier}, MOVES, WIND, fk, ix, P, H, E, bumps if tier else [], FPS)
    # ---- 3. keys on every frame
    bones = rig.data.bones; R = [np.array(bones[n].matrix_local.to_3x3()) for n in order]; ad = rig.animation_data_create()
    for b in rig.pose.bones: b.rotation_mode = "QUATERNION"
    for name, N, fn, loop in MOVES:
        T, loc, rib = A[name]; a = bpy.data.actions.new(name); a.use_fake_user = True; ad.action = a; fr = np.arange(1, N + 1, dtype=float)
        def write(path, i, v, g): c = a.fcurve_ensure_for_datablock(rig, path, index=i, group_name=g); c.keyframe_points.add(N); c.keyframe_points.foreach_set("co", np.stack((fr, v), 1).ravel()); c.keyframe_points.foreach_set("interpolation", np.ones(N, "i")); c.update()
        for i, n in enumerate(order):
            q = np.array([M((R[i].T @ T[f, i] @ R[i]).tolist()).to_quaternion() for f in range(N)])
            for f in range(1, N): q[f] *= -1 if q[f] @ q[f - 1] < 0 else 1
            for c in range(4): write(f'pose.bones["{n}"].rotation_quaternion', c, q[:, c], n)
        for c, v in enumerate((loc @ R[ix["root"]]).T): write('pose.bones["root"].location', c, v, "root")
        for c, k in enumerate((.050, .008, .036)): write('pose.bones["ribs"].scale', c, 1 + k * rib, "ribs")
        a.use_frame_range = True; a.frame_start, a.frame_end = 1, N; a.use_cyclic = loop
    rig["body"] = geo.BODY; rig["walk_speed"] = STEP["sweep"] / (STEP["duty"] * STEP["N"] / FPS); rig["gallop_speed"] = RUN["sweep"] / (RUN["duty"] * RUN["N"] / FPS); print("RIG walking speed %.2f m/s" % rig["walk_speed"], "moves", [a.name for a in bpy.data.actions])
