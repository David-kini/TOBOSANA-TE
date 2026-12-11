import sys, traceback; sys.path.insert(0,'/tmp/w/s')
src=open('/tmp/w/s/bake_export.py').read()
exec(src.split("# point de prise")[0])
try:
  for f in (0,1):
    ad.action=None; apply(arm,ak,'accroupi_tir',f)
    ref={pb.name:(pb.matrix.copy(),tuple(pb.location),tuple(pb.rotation_quaternion)) for pb in arm.pose.bones}
    ad.action=bpy.data.actions['accroupi_tir']; ad.action_slot=ad.action.slots[0]; bpy.context.scene.frame_set(f); upd()
    for pb in arm.pose.bones:
        d=(pb.matrix.translation-ref[pb.name][0].translation).length
        if d>1e-3: print("F",f,pb.name,round(d,3),ref[pb.name][1],tuple(pb.location),ref[pb.name][2],tuple(pb.rotation_quaternion)); break
    else: print("F",f,"all ok")
except Exception: traceback.print_exc()
