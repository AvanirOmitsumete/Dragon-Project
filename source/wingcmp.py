"""The painting (left) beside the model: wing from below in its own plane, and the head and mane from the same side. args: folder"""
import bpy, sys, math, numpy as np; from mathutils import Vector as V, Matrix as M
D = sys.argv[-1] + "/"; sc = bpy.context.scene; rig = bpy.data.objects["PearlDragonRig"]; rig.data.pose_position = "REST"; w = bpy.data.worlds.new("n"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.36, .42, .52, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.5
c = bpy.data.objects.new("lc", bpy.data.cameras.new("lc")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; c.data.sensor_fit = "HORIZONTAL"; s = bpy.data.objects.new("ls", bpy.data.lights.new("ls", "SUN")); sc.collection.objects.link(s); s.data.energy = 1.6; s.data.angle = .4
sc.view_settings.view_transform = "Standard"; sc.render.engine = "CYCLES"; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
for x in q.devices: x.use = x.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.image_settings.file_format = "PNG"; H = 760
def rd(p): i = bpy.data.images.load(p, check_existing=False); W, h = i.size; a = np.empty(W * h * 4, "f"); i.pixels.foreach_get(a); return a.reshape(h, W, 4)[::-1, :, :3]
def shot(t, d, up, wd, W):
    d, up = V(d).normalized(), V(up); r = up.cross(d).normalized(); u = d.cross(r); c.matrix_world = M(((r.x, u.x, d.x, 0), (r.y, u.y, d.y, 0), (r.z, u.z, d.z, 0), (0, 0, 0, 1))); c.location = V(t) + d * 9; c.data.ortho_scale = wd; s.rotation_euler = (-(d + u * .7)).to_track_quat("-Z", "Y").to_euler(); sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = D + "c_v.png"; bpy.ops.render.render(write_still=True); return rd(D + "c_v.png")
def crop(x0, y0, x1, y1): a = rd(D + "refs/sky.jpg")[y0:y1, x0:x1]; W = int(H * (x1 - x0) / (y1 - y0)); return a[((np.arange(H) + .5) * a.shape[0] / H).astype(int)][:, ((np.arange(W) + .5) * a.shape[1] / W).astype(int)], W
import json; sys.path.insert(0, D); import geo
A, Wa = crop(640, 0, 1344, 470); a = math.radians(33.7); k = .70 * 2.571; mx, my = (992 - 640) * 2.571 - 340, 235 * 2.571 - 840; cx, cy = (mx * math.cos(a) - my * math.sin(a)) * .7 + 300, (mx * math.sin(a) + my * math.cos(a)) * .7 + 438; t = geo.WQ(cx, cy) * (1, -1, 1); up = V((math.sin(a), -math.cos(a), 0)); L = [A, shot(t, (0, 0, -1), up, 704 * k / 360, Wa)]
B, Wb = crop(335, 30, 675, 370); L2 = [B, shot((0, -2.02, 1.93), (-math.sin(math.radians(68)), -math.cos(math.radians(68)), .05), (0, .12, 1), 1.75, Wb), shot((0, -2.02, 1.93), (0, 0.55, .85), (0, -1, .5), 1.75, Wb)]
def save(n, l): Z = np.concatenate(l, 1); I = bpy.data.images.new(n, Z.shape[1], Z.shape[0]); I.pixels.foreach_set(np.dstack((Z, np.ones(Z.shape[:2])))[::-1].astype("f").ravel()); I.filepath_raw = D + "out/" + n + ".png"; I.file_format = "PNG"; I.save()
save("sky_wing", L); save("sky_mane", L2)
