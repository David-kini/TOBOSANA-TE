import bpy, sys, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
for o in bpy.context.scene.objects:
    print("OBJ",o.name,o.type,o.parent.name if o.parent else None,tuple(o.location),tuple(o.rotation_euler) if o.rotation_mode!='QUATERNION' else tuple(o.rotation_quaternion), tuple(o.scale))
    if o.type=='MESH':
        bb=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
        print(" BB",[(round(min(v[i] for v in bb),3),round(max(v[i] for v in bb),3)) for i in range(3)], len(o.data.polygons))
