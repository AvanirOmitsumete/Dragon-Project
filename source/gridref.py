"""Reference crops enlarged and drawn on the head's own measuring grid (head px: blue every 20, red every 100). args: folder"""
import bpy, sys, numpy as np
D = sys.argv[-1] + "/"
def load(p): i = bpy.data.images.load(D + p); w, h = i.size; a = np.empty(w * h * 4, "f"); i.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1, :, :3].astype("d")
def smp(I, x, y):
    h, w = I.shape[:2]; ok = (x >= 0) & (x < w - 1) & (y >= 0) & (y < h - 1); x = np.clip(x, 0, w - 1.001); y = np.clip(y, 0, h - 1.001); j, i = x.astype(int), y.astype(int); a, b = (y - i)[..., None], (x - j)[..., None]
    return ((I[i, j] * (1 - b) + I[i, j + 1] * b) * (1 - a) + (I[i + 1, j] * (1 - b) + I[i + 1, j + 1] * b) * a) * ok[..., None]
def out(name, I, fx, fy, x0, x1, y0, y1, k):
    X, Y = np.meshgrid(np.arange(x0, x1, 1 / k), np.arange(y0, y1, 1 / k)); C = smp(I, fx(X), fy(Y))
    for g in (X, Y):
        r = np.abs((g + 10) % 20 - 10) < .5 / k + 1e-9; C[r] = C[r] * .55 + np.array((.1, .3, .9)) * .45; r = np.abs((g + 50) % 100 - 50) < 1 / k; C[r] = np.array((.9, .1, .1))
    im = bpy.data.images.new(name, C.shape[1], C.shape[0]); im.pixels.foreach_set(np.dstack((C, np.ones(C.shape[:2])))[::-1].astype("f").ravel()); im.filepath_raw = D + name + ".png"; im.file_format = "PNG"; im.save()
m1 = load("refs/mouth1.jpg"); r6 = load("refs/ref6.jpg")
out("g_side_new", m1, lambda x: 362 + (x - 486) / 1.055, lambda y: 187 + (y - 209) / 1.055, 480, 810, 20, 350, 5)
out("g_side_old", r6, lambda x: x, lambda y: y, 480, 740, 140, 340, 6)
out("g_front", m1, lambda x: 168 + x / 1.055, lambda y: 185 + (y - 209) / 1.055, -140, 140, 20, 350, 5)
