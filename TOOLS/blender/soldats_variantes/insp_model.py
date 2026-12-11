import bpy, sys, mathutils
glb=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc=bpy.context.scene
for o in sc.objects: print("OBJ",o.name,o.type,o.parent.name if o.parent else None, tuple(round(x,3) for x in o.location), tuple(round(x,3) for x in o.rotation_euler), tuple(round(x,3) for x in o.scale))
arm=[o for o in sc.objects if o.type=='ARMATURE'][0]
for b in arm.data.bones:
    h=arm.matrix_world@b.head_local; t=arm.matrix_world@b.tail_local
    print("BONE",b.name,b.parent.name if b.parent else None,tuple(round(x,3) for x in h),tuple(round(x,3) for x in t))
me=[o for o in sc.objects if o.type=='MESH' and not o.name.startswith('Ico')][0]
print("VG",[g.name for g in me.vertex_groups])
print("MODS",[(m.type) for m in me.modifiers])
print("ACTIONS",[(a.name,a.frame_range[:]) for a in bpy.data.actions])
print("FPS",sc.render.fps)
