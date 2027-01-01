"""Same-size comparison with the sheets: reference on top, model below. args: S blend-independent, bg grey."""
import bpy, sys, math, numpy as np; from mathutils import Vector as V
S = sys.argv[-1]; D = S + "/"; sc = bpy.context.scene; rig = bpy.data.objects.get("PearlDragonRig"); w = bpy.data.worlds.new("n"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .62, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
c = bpy.data.objects.new("lc", bpy.data.cameras.new("lc")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; s = bpy.data.objects.new("ls", bpy.data.lights.new("ls", "SUN")); sc.collection.objects.link(s); s.data.energy = 1.6; s.data.angle = .4
sc.view_settings.view_transform = "Standard"; sc.render.engine = "CYCLES"; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
for x in q.devices: x.use = x.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.image_settings.file_format = "PNG"
def rd(p): i = bpy.data.images.load(p, check_existing=False); W, H = i.size; a = np.empty(W * H * 4, "f"); i.pixels.foreach_get(a); return a.reshape(H, W, 4)[::-1, :, :3]
def fit(a, W, H): y = ((np.arange(H) + .5) * a.shape[0] / H).astype(int); x = ((np.arange(W) + .5) * a.shape[1] / W).astype(int); return a[y][:, x]
H = 520; T = []
# name, picture, crop, az, el, centre (x,f->-y,z), metres wide, pose
VW = [("side", "ref7", (60, 395, 660, 740), 90, 0, (0, -.05, 1.585), 6.0, 1), ("head", "ref6", (452, 2, 893, 374), 90, 0, (0, -2.349, 2.018), 1.225, 0), ("face", "ref6", (2, 2, 446, 374), 0, 0, (0, -2.3, 1.99), 1.175, 0), ("front", "ref5", (25, 260, 280, 592), 0, 0, (0, 0, 1.31), 2.16, 1), ("back", "ref5", (545, 260, 800, 592), 180, 4, (0, 0, 1.31), 2.16, 1), ("close", "ref7", (674, 381, 1342, 754), 90, 0, (0, -(365 - 281) / 100, (726 - 636.5) / 100), 3.58, 1), ("top", "ref7", (674, 2, 1342, 376), 90, 89.9, (0, 0, 1), 3.0, 0)]
for n, pic, (x0, y0, x1, y1), az, el, t, wd, idle in VW:
    if rig: rig.data.pose_position = "POSE" if idle else "REST"
    sc.frame_set(1); W = int(H * (x1 - x0) / (y1 - y0)); sc.render.resolution_x, sc.render.resolution_y = W, H; c.data.ortho_scale = wd * max(1, 1); c.data.sensor_fit = "HORIZONTAL"; a, e = math.radians(az), math.radians(el); d = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); t = V(t); c.location = t + d * 12; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); s.rotation_euler = (-(d + V((0, -.4, 1.4)))).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = D + "c_v.png"; bpy.ops.render.render(write_still=True); T.append(np.concatenate((fit(rd(D + "refs/" + pic + ".jpg")[y0:y1, x0:x1], W, H), rd(D + "c_v.png"))))
def save(n, L): A = np.concatenate(L, 1); I = bpy.data.images.new(n, A.shape[1], A.shape[0]); I.pixels.foreach_set(np.dstack((A, np.ones(A.shape[:2])))[::-1].astype("f").ravel()); I.filepath_raw = D + n + ".png"; I.file_format = "PNG"; I.save()
save("cmpA", T[:3]); save("cmpB", T[3:])
