import bpy, sys, os, math, mathutils, numpy as np
src, out = sys.argv[-2], sys.argv[-1]
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
o=[x for x in bpy.data.objects if x.type=='MESH'][0]
bpy.context.view_layer.objects.active=o
for x in bpy.data.objects: x.select_set(False)
# detacher du parent en gardant la transformation monde, puis appliquer
mw=o.matrix_world.copy(); o.parent=None; o.matrix_world=mw
for x in list(bpy.data.objects):
    if x is not o: bpy.data.objects.remove(x)
o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
co=np.array([v.co[:] for v in o.data.vertices])
ext=co.max(0)-co.min(0); print("EXT apres transform", ext, "min", co.min(0), "max", co.max(0))

# pivot = centre de la poignee pistolet ; canon vers +Y Blender (= -Z Godot) ; echelle deja reelle (88 cm)
o.data.transform(mathutils.Matrix.Translation((0.16,0,0.02)))
o.data.transform(mathutils.Matrix.Rotation(math.radians(90),4,'Z'))
o.data.transform(mathutils.Matrix.Translation((0,0,0.034)))
o.data.update(); o.name="Fusil"; o.data.name="Fusil"
o.data.calc_loop_triangles(); print("TRIS",len(o.data.loop_triangles),"DIMS",tuple(round(x,3) for x in o.dimensions))
def export(name, size, fmt):
    for im in bpy.data.images:
        if im.size[0]>size: im.scale(size,size)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out,name), export_format='GLB', export_image_format=fmt, export_jpeg_quality=85)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"fusil_src.blend"))
export("fusil.glb",1024,'AUTO')
export("fusil_legere.glb",512,'JPEG')
