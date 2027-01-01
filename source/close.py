"""Skin close-ups. args: out"""
import bpy, sys, math, numpy as np; from mathutils import Vector as V
out = sys.argv[-1]; sc = bpy.context.scene; rig = bpy.data.objects["PearlDragonRig"]; rig.animation_data.action = bpy.data.actions["Idle"]; sc.frame_set(1)
w = bpy.data.worlds.new("n"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .64, .67, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .85
c = bpy.data.objects.new("lc", bpy.data.cameras.new("lc")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; s = bpy.data.objects.new("ls", bpy.data.lights.new("ls", "SUN")); sc.collection.objects.link(s); s.data.energy = 1.8; s.data.angle = .3
sc.view_settings.view_transform = "Standard"; sc.render.engine = "CYCLES"; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
for x in q.devices: x.use = x.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.resolution_x = 700; sc.render.resolution_y = 700; sc.render.image_settings.file_format = "PNG"; T = []
for az, el, t, z in [(35, 0, (0, -1.5, 1.45), 1.7), (90, 5, (0, -.3, 1.05), 1.9), (62, 15, (.3, -1.25, .35), 1.1), (150, 25, (0, 1.2, .9), 1.9), (100, 50, (0, .2, 1.2), 1.9), (120, 10, (.9, .3, 2.2), 1.9)]:
    a, e = math.radians(az), math.radians(el); d = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); c.data.ortho_scale = z; c.location = V(t) + d * 9; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); s.rotation_euler = (-(d + V((0, -.4, 1.2)))).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = out + "_v.png"; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(out + "_v.png", check_existing=False); p = np.empty(700 * 700 * 4, "f"); i.pixels.foreach_get(p); T.append(p.reshape(700, 700, 4))
A = np.concatenate((np.concatenate(T[3:], 1), np.concatenate(T[:3], 1))); I = bpy.data.images.new("s", A.shape[1], A.shape[0]); I.pixels.foreach_set(A.ravel()); I.filepath_raw = out + ".png"; I.file_format = "PNG"; I.save()
