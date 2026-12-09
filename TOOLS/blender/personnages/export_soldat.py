import bpy,sys
src,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
for o in bpy.data.objects: o.select_set(o.type in ('MESH','ARMATURE','EMPTY'))
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=False,export_apply=True,export_morph=True,export_skins=True,
  export_animations=True,export_animation_mode='NLA_TRACKS',export_image_format='JPEG',export_morph_normal=False)
print('DONE')
