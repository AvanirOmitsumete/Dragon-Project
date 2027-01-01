"""How much of the dragon changes when back sides are hidden, as games do: percent of its pixels, from 14 angles. The hair is left out: games draw it from both sides."""
import bpy, bmesh, sys, math, numpy as np; from mathutils import Vector as V
out = sys.argv[-1]; sc = bpy.context.scene; o = bpy.data.objects["PearlDragon"]; r = bpy.data.objects["PearlDragonRig"]; r.animation_data.action = bpy.data.actions["Idle"]; sc.frame_set(1)
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index], context="FACES"); bm.to_mesh(o.data); bm.free()
for x in bpy.data.objects:
    if x.type == "MESH" and x != o: x.hide_render = True
cd = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 800, 600, 100; sc.render.image_settings.file_format = "PNG"; sh = sc.display.shading; sh.light = "FLAT"; sh.color_type = "TEXTURE"
h = r.matrix_world @ r.pose.bones["head"].head; body = sum((o.matrix_world @ V(b) for b in o.bound_box), V()) / 8; views = [(body, 9, a, e) for a in range(0, 360, 60) for e in (12,)] + [(body, 9, 40, 80), (body, 9, 40, -60)] + [(h + V((0, -.45, -.1)), 2.2, a, e) for a, e in ((0, 0), (35, 0), (-35, 0), (35, 25), (35, -30), (90, 0))]
def shot(p): sc.render.filepath = p; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(p); a = np.array(i.pixels[:]).reshape(-1, 4); bpy.data.images.remove(i); return a
res = []
for i, (t, d, a, e) in enumerate(views):
    a, e = math.radians(a), math.radians(e); co.location = t + V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d; co.rotation_euler = (t - co.location).to_track_quat("-Z", "Y").to_euler(); cd.angle = .75
    sh.show_backface_culling = False; A = shot(f"{out}/s{i}a.png"); sh.show_backface_culling = True; B = shot(f"{out}/s{i}b.png"); m = A[:, 3] > .5; res.append(round(100 * float((np.abs(A - B).max(1)[m] > .08).mean()), 2))
print("SIDES % changed", res, "worst", max(res))
if max(res) > 1: print("SIDES FAIL: some faces point the wrong way, so games will hide them"); raise SystemExit(1)
