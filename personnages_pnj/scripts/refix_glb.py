# v9 : applique la correction cou/tête (headfix) à un .glb existant (fichiers repris d'anciennes versions)
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, headfix
a=sys.argv[sys.argv.index('--')+1:]; src,dst=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
acts=[x for x in bpy.data.actions]
headfix.fix(arm,acts)
bpy.ops.export_scene.gltf(filepath=dst,export_format='GLB',export_skins=True,export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_morph=False,export_image_format='JPEG',export_jpeg_quality=85,export_apply=False)
