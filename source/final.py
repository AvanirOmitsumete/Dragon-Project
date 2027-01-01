"""PearlDragon.blend with its film scene, and one picture of it, PearlDragon.png. Run on rig.blend; -- folder"""
import bpy, sys
S = sys.argv[-1]; D = S + "/"; sys.path.insert(0, D); import stage; sc = bpy.context.scene; rig = bpy.data.objects["PearlDragonRig"]; rig.animation_data.action = bpy.data.actions["Idle"]; sc.frame_set(1)
import motion, numpy as np, math
def slider():
    """Wing_Fold on the skeleton (Object > Custom Properties), 0 open .. 1 tucked: draws the wings from the pose of whatever move plays to the tuck of the dive; below 1 they can still be posed by hand"""
    a = bpy.data.actions.new("WingFold"); a.use_fake_user = True; T = {}; ad = rig.animation_data; was, slot = ad.action, ad.action_slot; ad.action = a; rig["Wing_Fold"] = 0.; rig.id_properties_ui("Wing_Fold").update(min=0., max=1., description="Folds the wings: 0 open, 1 tucked for a dive")
    for n, m in motion.tuck(1.): T[n] = T.get(n, np.eye(3)) @ m
    for n, m in T.items():
        R = np.array(rig.data.bones[n].matrix_local.to_3x3()); q = __import__("mathutils").Matrix((R.T @ m @ R).tolist()).to_quaternion()
        for i in range(4):
            c = a.fcurve_ensure_for_datablock(rig, f'pose.bones["{n}"].rotation_quaternion', index=i, group_name=n)
            for f in (0, 10): c.keyframe_points.insert(f, q[i])
        b = rig.pose.bones[n].constraints.new("ACTION"); b.name = "Wing_Fold"; b.action = a; b.action_slot = a.slots[0]; b.frame_start, b.frame_end = 0, 10; b.use_eval_time = True; b.eval_time = 1.; b.mix_mode = "REPLACE"; d = b.driver_add("influence").driver; d.type = "AVERAGE"; v = d.variables.new(); v.targets[0].id = rig; v.targets[0].data_path = '["Wing_Fold"]'
    ad.action = was; ad.action_slot = slot
if "wing1.L" in rig.data.bones: slider()
def grip():
    """Paw_Grip on the bone of every foot (ffoot, hfoot), -0.5 toes wide apart .. 0 as the move has them .. 1 tight claw grip; it is added to whatever move plays. The claw end closes before the middle, the middle before the root; the toes spread while open and come together while closing"""
    Q = __import__("mathutils").Matrix; ad = rig.animation_data; was, slot = ad.action, ad.action_slot
    for foot in [b for b in rig.pose.bones if b.name.split(".")[0] in ("ffoot", "hfoot")]:
        k, s = foot.name[0], foot.name[5:]; foot["Paw_Grip"] = 0.; foot.id_properties_ui("Paw_Grip").update(min=-.5, max=1., description="-0.5 toes wide apart, 0 relaxed, 1 tight grip"); a = bpy.data.actions.new("PawGrip" + foot.name); a.use_fake_user = True; ad.action = a; K = {}
        for f, (curl, spread) in {0: (-7, 11), 10: (0, 0), 20: (10, -2), 30: (20, -3)}.items():
            T = {}
            for n, m in motion.toes(k, curl, spread, curl * .2, curl * .9):
                if n.endswith(s): T[n] = m
            for n, m in T.items(): K.setdefault(n, []).append((f, m))
        for n, L in K.items():
            R = np.array(rig.data.bones[n].matrix_local.to_3x3()); lead = {"a": .62, "b": 1., "c": 1.35}[n.split(".")[0][-1]]
            for i in range(4):
                c = a.fcurve_ensure_for_datablock(rig, f'pose.bones["{n}"].rotation_quaternion', index=i, group_name=n)
                for f, m in L:
                    q = Q((R.T @ m @ R).tolist()).to_quaternion()
                    if f == 20: ax, an = q.to_axis_angle(); q = __import__("mathutils").Quaternion(ax, an * lead)
                    c.keyframe_points.insert(f, q[i]).interpolation = "LINEAR"
            b = rig.pose.bones[n].constraints.new("ACTION"); b.name = "Paw_Grip"; b.action = a; b.action_slot = a.slots[0]; b.frame_start, b.frame_end = 0, 30; b.use_eval_time = True; b.mix_mode = "AFTER_FULL"; d = b.driver_add("eval_time").driver; d.type = "SCRIPTED"; v = d.variables.new(); v.name = "g"; v.targets[0].id = rig; v.targets[0].data_path = f'pose.bones["{foot.name}"]["Paw_Grip"]'; d.expression = "(g + .5) / 1.5"
    ad.action = was; ad.action_slot = slot
grip()
stage.pretty(stage.studio()); stage.camera("hero"); stage.engine(1920, 1080, 128); bpy.ops.object.select_all(action="DESELECT"); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=D + "PearlDragon.blend", compress=True)
sc.render.filepath = D + "PearlDragon.png"; bpy.ops.render.render(write_still=True)
