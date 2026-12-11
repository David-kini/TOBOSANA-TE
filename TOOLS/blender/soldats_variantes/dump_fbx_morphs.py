import bpy, numpy as np
FBX='/mnt/project-files/modeles_3d/human_zbuilder_v1/Human_ZBuilder_morphs.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
b=bpy.data.objects['Human_Builder']
b.animation_data_clear(); b.data.shape_keys.animation_data_clear()
MW=b.matrix_world.copy()
kb=b.data.shape_keys.key_blocks
d={}
for k in kb:
    d[k.name]=np.array([MW@x.co for x in k.data],dtype=np.float32)
np.savez('/tmp/w/faces/fbx_morphs.npz',**d)
print([k.name for k in kb])
