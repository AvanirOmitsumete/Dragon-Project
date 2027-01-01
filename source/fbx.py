"""Writes PearlDragon.fbx (mesh, skeleton, moves) from the finished .blend. Default axes: the dragon faces Unity's forward (+Z)."""
import bpy, sys
for a in [a for a in bpy.data.actions if a.name.startswith(("WingFold", "PawGrip"))]: bpy.data.actions.remove(a)      # Blender-only sliders, not moves
out = sys.argv[-1]; bpy.ops.object.select_all(action="DESELECT")
for n in ("PearlDragonRig", "PearlDragon"): bpy.data.objects[n].select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects["PearlDragonRig"]
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"ARMATURE", "MESH"}, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", use_triangles=True, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_step=1, bake_anim_simplify_factor=0, path_mode="STRIP", embed_textures=False)
me = bpy.data.objects["PearlDragon"].data; open(out[:-4] + "_expected.txt", "w").write(f"{sum(len(p.vertices) - 2 for p in me.polygons)} {len(bpy.data.objects['PearlDragonRig'].data.bones)}"); print("FBX written")
