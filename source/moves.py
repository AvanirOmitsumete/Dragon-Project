"""Contact sheet of the moves. args: out az:el list  Move:frame,..."""
import bpy, sys, math, numpy as np; from mathutils import Vector as V
out, views, mv = sys.argv[-3:]; sc = bpy.context.scene; rig = bpy.data.objects["PearlDragonRig"]; w = bpy.data.worlds.new("n"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.42, .45, .5, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .85
c = bpy.data.objects.new("lc", bpy.data.cameras.new("lc")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = 7.6; s = bpy.data.objects.new("ls", bpy.data.lights.new("ls", "SUN")); sc.collection.objects.link(s); s.data.energy = 1.7; s.data.angle = .2
bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; m = bpy.data.materials.new("g"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.25, .27, .3, 1); g.data.materials.append(m)
sc.view_settings.view_transform = "Standard"; sc.render.engine = "CYCLES"; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
for x in q.devices: x.use = x.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.render.resolution_x = 600; sc.render.resolution_y = 420; sc.render.image_settings.file_format = "PNG"; ims = []; W, H = 600, 420
for k in mv.split(","):
    n, f = k.split(":"); rig.animation_data.action = bpy.data.actions[n]; sc.frame_set(int(f))
    for v in views.split(","):
        az, el = [math.radians(float(x)) for x in v.split(":")]; d = V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); t = V((0, -.3, 1.3 + (1.6 if n == "Fly" else 0))); c.location = t + d * 12; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); s.rotation_euler = (-(d + V((-.3, 0, 1)))).to_track_quat("-Z", "Y").to_euler(); g.hide_render = el < 0; sc.render.filepath = out + "_v.png"; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(out + "_v.png", check_existing=False); p = np.empty(W * H * 4, "f"); i.pixels.foreach_get(p); ims.append(p.reshape(H, W, 4))
n = len(views.split(",")) if len(views.split(",")) > 2 else 4; A = np.concatenate([np.concatenate((ims[i:i + n] + [np.zeros_like(ims[0])] * n)[:n], 1) for i in range(0, len(ims), n)][::-1]); I = bpy.data.images.new("s", A.shape[1], A.shape[0]); I.pixels.foreach_set(A.ravel()); I.filepath_raw = out + ".png"; I.file_format = "PNG"; I.save()
