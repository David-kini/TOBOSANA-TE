import bpy,sys,mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
for o in bpy.data.objects:
    print("OBJ",o.name,o.type,len(o.data.polygons) if o.type=='MESH' else '',o.parent.name if o.parent else None,o.parent_type,o.parent_bone,flush=True)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
print("ARMW",arm.matrix_world,flush=True)
for n in ('Root','Hips','Chest','UpperChest','RightUpperArm','RightLowerArm','RightHand','LeftHand','LeftUpperLeg','LeftLowerLeg','LeftFoot','LeftToes','RightFoot','Arme','Head'):
    b=arm.data.bones[n]; print("B",n,b.parent.name if b.parent else None,tuple(round(x,3) for x in arm.matrix_world@b.head_local),tuple(round(x,3) for x in arm.matrix_world@b.tail_local),b.use_connect,flush=True)
for n in ('RightHand','LeftHand','RightIndexProximal'):
    m=(arm.matrix_world.to_3x3()@arm.data.bones[n].matrix_local.to_3x3()); print("AX",n,[tuple(round(c,2) for c in m.col[i]) for i in range(3)],flush=True)
vs=[]
for o in bpy.data.objects:
    if o.type=='MESH': vs+=[o.matrix_world@v.co for v in o.data.vertices]
print("Z",min(v.z for v in vs),max(v.z for v in vs),flush=True)
print("ACT",[a.name for a in bpy.data.actions],flush=True)
