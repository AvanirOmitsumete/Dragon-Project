"""Neutral all-round contact sheet. args: outprefix target(all|head|x,y,z) size views [clay]  views = az:el,az:el ; az 0 = picture camera"""
import bpy, sys, math, numpy as np; from mathutils import Vector as V
a = sys.argv[sys.argv.index("--") + 1:]; out, tgt, size, views = a[:4]; clay = "clay" in a; size = float(size); sc = bpy.context.scene
fr = [x for x in a if x.startswith("f=")]; sc.frame_set(int(fr[0][2:]) if fr else 1)
hide = ("Peak", "Sparkles", "HeadHaze", "HeadGlow", "PaintSheet")
cam0 = sc.camera; d0 = (cam0.matrix_world.translation - cam0.matrix_world @ V((0, 0, -3.65))) if cam0 else V((0, -1, 0)); d0.z = 0; d0.normalize()
for o in bpy.data.objects:
    if o.type in ("LIGHT", "VOLUME", "LATTICE") or o.name.startswith(hide) or any(m.name.startswith(("Haze", "Cloud")) for m in getattr(getattr(o, "data", None), "materials", None) or [] if m): o.hide_render = True
T = {"all": V((-.15, .03, .7)), "head": V((-.93, 0, 1.06))}; t = T.get(tgt) or V(map(float, tgt.split(",")))
w = bpy.data.worlds.new("n"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.42, .45, .5, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
c = bpy.data.objects.new("lc", bpy.data.cameras.new("lc")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = size; c.data.clip_end = 100
s = bpy.data.objects.new("ls", bpy.data.lights.new("ls", "SUN")); sc.collection.objects.link(s); s.data.energy = 2.2; s.data.angle = .3
if clay:
    m = bpy.data.materials.new("clay"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.6, .6, .62, 1); sc.view_layers[0].material_override = m
sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = 0; sc.render.engine = "CYCLES"; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
for x in q.devices: x.use = x.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.resolution_x = sc.render.resolution_y = 600; sc.render.resolution_percentage = 100; sc.render.use_persistent_data = True; sc.render.image_settings.file_format = "PNG"; ims = []
for k in views.split(","):
    az, el = map(lambda x: math.radians(float(x)), k.split(":")); h = V((d0.x * math.cos(az) - d0.y * math.sin(az), d0.x * math.sin(az) + d0.y * math.cos(az), 0)); d = h * math.cos(el) + V((0, 0, math.sin(el))); c.location = t + d * 8; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    l = d + V((0, 0, .8)) + V((-h.y, h.x, 0)) * -.5; s.rotation_euler = (-l).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = out + "_v.png"; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(out + "_v.png", check_existing=False); p = np.empty(600 * 600 * 4, "f"); i.pixels.foreach_get(p); ims.append(p.reshape(600, 600, 4))
n = 4 if len(ims) > 3 else len(ims); rows = [np.concatenate((ims[i:i + n] + [np.zeros_like(ims[0])] * n)[:n], 1) for i in range(0, len(ims), n)]; A = np.concatenate(rows[::-1]); I = bpy.data.images.new("sheet", A.shape[1], A.shape[0]); I.pixels.foreach_set(A.ravel()); I.filepath_raw = out + ".png"; I.file_format = "PNG"; I.save()
