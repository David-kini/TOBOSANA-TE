import bpy,sys
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
for o in bpy.data.objects:
    if o.type=='MESH' and o.data.shape_keys: print("SK",o.name,[k.name for k in o.data.shape_keys.key_blocks])
