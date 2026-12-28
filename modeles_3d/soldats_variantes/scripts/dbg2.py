import sys; sys.path.insert(0,'/tmp/w/s')
src=open('/tmp/w/s/bake_export.py').read()
exec(src.split("# vérification")[0])
for f in (0,1,3):
    ad.action=None; apply(arm,ak,'accroupi_tir',f); W=ak.matrix_world.copy()
    ad.action=bpy.data.actions['accroupi_tir']; ad.action_slot=ad.action.slots[0]; bpy.context.scene.frame_set(f); upd()
    dg=bpy.context.evaluated_depsgraph_get(); ee=e.evaluated_get(dg)
    print("F",f,W.translation, e.matrix_world.translation, ee.matrix_world.translation, arm.pose.bones['RightHand'].matrix.translation)
