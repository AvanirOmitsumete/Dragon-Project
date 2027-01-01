"""Wing close-ups against the close-up references. args: folder"""
import bpy, sys, math, numpy as np; from mathutils import Vector as V
D = sys.argv[-1] + "/"; sc = bpy.context.scene; rig = bpy.data.objects["PearlDragonRig"]; w = bpy.data.worlds.new("n"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .64, .67, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
c = bpy.data.objects.new("lc", bpy.data.cameras.new("lc")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; c.data.sensor_fit = "HORIZONTAL"; s = bpy.data.objects.new("ls", bpy.data.lights.new("ls", "SUN")); sc.collection.objects.link(s); s.data.energy = 1.6; s.data.angle = .4
sc.view_settings.view_transform = "Standard"; sc.render.engine = "CYCLES"; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
for x in q.devices: x.use = x.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.image_settings.file_format = "PNG"; H = 560
def rd(p): i = bpy.data.images.load(p, check_existing=False); W, h = i.size; a = np.empty(W * h * 4, "f"); i.pixels.foreach_get(a); return a.reshape(h, W, 4)[::-1, :, :3]
def fit(a, W, h): return a[((np.arange(h) + .5) * a.shape[0] / h).astype(int)][:, ((np.arange(W) + .5) * a.shape[1] / W).astype(int)]
def shot(t, d, wd, W, h, rest): rig.data.pose_position = "REST" if rest else "POSE"; sc.frame_set(1); d = V(d).normalized(); c.location = V(t) + d * 9; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); c.data.ortho_scale = wd; s.rotation_euler = (-(d + V((0, -.4, 1)))).to_track_quat("-Z", "Y").to_euler(); sc.render.resolution_x, sc.render.resolution_y = W, h; sc.render.filepath = D + "c_v.png"; bpy.ops.render.render(write_still=True); return rd(D + "c_v.png")
R = lambda n: rd(D + "refs/" + n + ".png")
# top view, whole span: the picture spans 1272 px, wing tip to wing tip 1232 px
wt = 2 * max(v.co.x for v in bpy.data.objects["PearlDragon"].data.vertices) * 1272 / 1232; a = np.concatenate((fit(R("wings_top"), 2000, 440), shot((0, -1.13, 0), (0, .0001, 1), wt, 2000, 440, True)))
row = [fit(R("arm_top"), 654, H), shot((.55, -1.25, 0), (0, .0001, 1), 1.45, 340, H, True), fit(R("arm_side"), 321, H), shot((0, -1.15, 1.95), (1, 0, 0), 1.75, 340, H, False), shot((.6, -1.2, 2.0), (.5, -1, .1), 1.75, 345, H, False)]
b = np.concatenate(row, 1); Z = np.concatenate((a, b)); I = bpy.data.images.new("z", Z.shape[1], Z.shape[0]); I.pixels.foreach_set(np.dstack((Z, np.ones(Z.shape[:2])))[::-1].astype("f").ravel()); I.filepath_raw = D + "out/wings.png"; I.file_format = "PNG"; I.save()
