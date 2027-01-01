"""faces whose picture is smeared: real area but (almost) no area on the skin picture. Run on rig.blend; -- folder"""
import bpy, sys, json, numpy as np
R = json.load(open(sys.argv[-1] + "/rect.json")); m = bpy.data.objects["PearlDragon"].data; m.calc_loop_triangles(); n = len(m.loop_triangles)
co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", co); uv = np.empty(len(m.loops) * 2); m.uv_layers.active.data.foreach_get("uv", uv); t = np.empty(n * 3, int); m.loop_triangles.foreach_get("vertices", t); l = np.empty(n * 3, int); m.loop_triangles.foreach_get("loops", l)
P = co.reshape(-1, 3)[t.reshape(-1, 3)]; U = uv.reshape(-1, 2)[l.reshape(-1, 3)] * 4096; U[..., 1] = 4096 - U[..., 1]
a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2 * 1e4; e = U[:, 1:] - U[:, :1]; u = np.abs(e[:, 0, 0] * e[:, 1, 1] - e[:, 0, 1] * e[:, 1, 0]) / 2; c = U.mean(1)
for k, (x, y, w, h) in R.items():
    x, y, w, h = (z * 4096 for z in (x, y, w, h)); s = (c[:, 0] >= x) & (c[:, 0] <= x + w) & (c[:, 1] >= y) & (c[:, 1] <= y + h)
    if s.any(): b = s & (u < 1) & (a > .5); q = 100 * a[b].sum() / max(a[s].sum(), 1e-9); q > 5 and print("UV look at", k, "- smeared on %.0f%% of its area" % q)
