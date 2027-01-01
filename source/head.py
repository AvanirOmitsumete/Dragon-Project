"""Head close-ups, mouth closed and open. args: out jawdegrees  (needs rig.blend)"""
import bpy, sys, math, numpy as np; from mathutils import Vector as V, Matrix as M
out = sys.argv[-1]; sc = bpy.context.scene; rig = bpy.data.objects["PearlDragonRig"]; o = bpy.data.objects["PearlDragon"]
rig.animation_data.action = None; rig.data.pose_position = "POSE"
for b in rig.pose.bones: b.matrix_basis = M()
w = bpy.data.worlds.new("n"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .64, .67, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
c = bpy.data.objects.new("lc", bpy.data.cameras.new("lc")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = 1.25
s = bpy.data.objects.new("ls", bpy.data.lights.new("ls", "SUN")); sc.collection.objects.link(s); s.data.energy = 1.6; s.data.angle = .4
sc.view_settings.view_transform = "Standard"; sc.render.engine = "CYCLES"; q = bpy.context.preferences.addons["cycles"].preferences; q.compute_device_type = "OPTIX"; q.get_devices()
for x in q.devices: x.use = x.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.render.resolution_x = 640; sc.render.resolution_y = 560; sc.render.image_settings.file_format = "PNG"; rows = []
j = rig.pose.bones["jaw"]; R = j.bone.matrix_local.to_3x3()
for deg in (0, 30):
    r = R.inverted() @ M.Rotation(math.radians(deg), 3, "X") @ R; j.rotation_mode = "QUATERNION"; j.rotation_quaternion = r.to_quaternion(); bpy.context.view_layer.update(); ims = []
    for az, el in ((0, 0), (90, 0), (50, 5), (0, -38)):
        a, e = math.radians(az), math.radians(el); d = V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); t = V((0, -2.35, 1.95 - (.05 if deg else 0))); c.location = t + d * 9; c.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); s.rotation_euler = (-(d + V((0, -.4, 1.2)))).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = out + "_v.png"; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(out + "_v.png", check_existing=False); p = np.empty(640 * 560 * 4, "f"); i.pixels.foreach_get(p); ims.append(p.reshape(560, 640, 4))
    rows.append(np.concatenate(ims, 1))
A = np.concatenate(rows[::-1]); I = bpy.data.images.new("s", A.shape[1], A.shape[0]); I.pixels.foreach_set(A.ravel()); I.filepath_raw = out + ".png"; I.file_format = "PNG"; I.save(); print("HEAD done")
