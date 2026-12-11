import sys; sys.path.insert(0,'/tmp/w/s')
exec(open('/tmp/w/s/bake_export.py').read().split("# point de prise")[0])
act=bpy.data.actions['accroupi_tir']
print("SLOTS",[s.identifier for s in act.slots], ad.action_slot)
ad.action=act
try: ad.action_slot=act.slots[0]
except Exception as ex: print("slotErr",ex)
bpy.context.scene.frame_set(1); upd()
pb=arm.pose.bones['Hips']; print("HIPS",tuple(pb.location),tuple(pb.rotation_quaternion))
pb=arm.pose.bones['RightHand']; print("RH",tuple(pb.location),tuple(pb.rotation_quaternion), pb.matrix.translation)
fc=[f for f in act.fcurves][:3] if hasattr(act,'fcurves') else None
print(fc)
