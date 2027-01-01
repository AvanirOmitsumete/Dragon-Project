"""Loads the game file into an empty Blender and compares it with the working file, frame by frame."""
import bpy, sys, numpy as np; S = sys.argv[-1]; D = S + "/"
def pts(o): d = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(d); m = e.to_mesh(); a = np.empty(len(m.vertices) * 3, "f"); m.vertices.foreach_get("co", a); a = a.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]; e.to_mesh_clear(); return a
Pz = [("Idle", 20), ("Walk", 9), ("Fly", 11), ("TakeOff", 40), ("Bite", 21), ("Breath", 35), ("Hit", 7), ("Faint", 52), ("Climb", 9), ("Dive", 20), ("Bank", 31), ("Roar", 40), ("Flap", 25), ("Land", 45), ("Gallop", 7), ("Dash", 5), ("Scratch", 16), ("TailWhip", 24)]
bpy.ops.wm.open_mainfile(filepath=D + "rig.blend"); A = {}; Pz = [q for q in Pz if q[0] in bpy.data.actions]
for n, f in Pz: bpy.data.objects["PearlDragonRig"].animation_data.action = bpy.data.actions[n]; bpy.context.scene.frame_set(f); A[n] = pts(bpy.data.objects["PearlDragon"])
end = {a.name: a.frame_end for a in bpy.data.actions}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=D + "PearlDragon.glb"); o = next(x for x in bpy.data.objects if x.type == "MESH" and x.vertex_groups); r = next(x for x in bpy.data.objects if x.type == "ARMATURE"); me = o.data
cnt = [sum(g.weight > 1e-4 for g in v.groups) for v in me.vertices]; print("GLB tris", len(me.polygons), "verts", len(me.vertices), "bones", len(r.data.bones), "influences", min(cnt), max(cnt), "materials", len(me.materials), "images", [(i.name, i.size[:], bool(i.packed_file)) for i in bpy.data.images if i.size[0]]); print("GLB moves", {a.name: (a.frame_range[:], round(end.get(a.name, -1))) for a in bpy.data.actions})
from mathutils.kdtree import KDTree; bad = []
for n, f in Pz:
    r.animation_data.action = next(a for a in bpy.data.actions if a.name.startswith(n)); off = r.animation_data.action.frame_range[0] - 1; bpy.context.scene.frame_set(int(f + off)); p = pts(o); k = KDTree(len(A[n])); [k.insert(q, i) for i, q in enumerate(A[n])]; k.balance(); w = max(k.find(q)[2] for q in p); bad += [n] * (w > .001); print("GLB", n, "largest difference (m) %.4f" % w)
o.name = "PearlDragon"; r.name = "PearlDragonRig"
for a in bpy.data.actions: a.name = a.name.split("_")[0]
bpy.ops.wm.save_as_mainfile(filepath=D + "glbtest.blend")
if bad: print("GLB FAIL: the exported file moves differently in", bad); raise SystemExit(1)
