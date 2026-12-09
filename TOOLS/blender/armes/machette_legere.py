import bpy, sys, os
out=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(out,"machette.blend"))
for im in bpy.data.images:
    if im.size[0]>512: im.scale(512,512)
for o in list(bpy.data.objects):
    if o.name!="Machette": bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=os.path.join(out,"machette_legere.glb"), export_format='GLB', export_image_format='JPEG', export_jpeg_quality=85)
