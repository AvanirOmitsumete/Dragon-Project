"""Loads the FBX into an empty Blender and compares it with the finished .blend: last arg = moves to test, comma separated."""
import bpy, sys, numpy as np; from mathutils.kdtree import KDTree
src, fbx, mv = sys.argv[-3:]; mv = mv.split(",")
def pts(o): d = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(d); m = e.to_mesh(); a = np.empty(len(m.vertices) * 3, "f"); m.vertices.foreach_get("co", a); w = np.array(e.matrix_world); a = a.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; e.to_mesh_clear(); return a
bpy.ops.wm.open_mainfile(filepath=src); A = {}; bad = []
for n in mv:
    act = bpy.data.actions[n]; bpy.data.objects["PearlDragonRig"].animation_data.action = act; e = int(act.frame_end)
    for f in sorted({1, e // 4, e // 2, 3 * e // 4, e}): bpy.context.scene.frame_set(f); A[n, f] = pts(bpy.data.objects["PearlDragon"])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.fbx(filepath=fbx)
o = next(x for x in bpy.data.objects if x.type == "MESH"); r = next(x for x in bpy.data.objects if x.type == "ARMATURE"); cnt = [sum(g.weight > 1e-4 for g in v.groups) for v in o.data.vertices]
print("T model tris", len(o.data.polygons), "bones", len(r.data.bones), "influences", min(cnt), max(cnt), "uv", len(o.data.uv_layers), "material", [m.name for m in o.data.materials], "scale", [round(x, 4) for x in r.matrix_world.to_scale()], "takes", sorted((a.name, a.frame_range[:]) for a in bpy.data.actions))
x = [a.name for a in bpy.data.actions if "PawGrip" in a.name or "WingFold" in a.name]; bad += x      # Blender-only sliders must not arrive as moves
for n in mv:
    r.animation_data.action = next(a for a in bpy.data.actions if n in a.name.split("|")); off = r.animation_data.action.frame_range[0] - 1; w = 0
    for (m, f), a in A.items():
        if m != n: continue
        bpy.context.scene.frame_set(int(f + off)); p = pts(o); k = KDTree(len(a)); [k.insert(q, i) for i, q in enumerate(a)]; k.balance(); w = max(w, max(k.find(q)[2] for q in p)); lo = p.min(0); hi = p.max(0)
    bad += [n] * (w > .001); print("T", n, "worst difference over 5 frames (m) %.5f" % w, "size", (hi - lo).round(2))
if bad: print("T FAIL: the exported file moves differently in", bad); raise SystemExit(1)
