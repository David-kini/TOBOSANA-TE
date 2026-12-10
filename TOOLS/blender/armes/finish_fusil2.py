import bpy, sys, os, math, mathutils
out=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(out,"fusil2_pre.blend"))
o=[x for x in bpy.data.objects if x.type=='MESH'][0]
o.data.transform(mathutils.Matrix.Translation((-0.152,0.012,-0.106)))
o.data.transform(mathutils.Matrix.Rotation(math.radians(-90),4,'Z'))
o.name="Fusil"; o.data.name="Fusil"; o.data.update()
for im in bpy.data.images:
    if im.size[0]>1024: im.scale(1024,1024)
bpy.ops.export_scene.gltf(filepath=os.path.join(out,"fusil2_legere.glb"), export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88)
