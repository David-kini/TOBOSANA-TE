import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/mnt/project-files/modeles_3d/human_zbuilder_v1/Human_ZBuilder_morphs.fbx')
b=bpy.data.objects['Human_Builder']
print([k.name for k in b.data.shape_keys.key_blocks])
print(len(b.data.vertices), b.dimensions, b.matrix_world)
