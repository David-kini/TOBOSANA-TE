import bpy, sys, os, math, mathutils, numpy as np
src, out, ratio = sys.argv[-3], sys.argv[-2], float(sys.argv[-1])
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
ms=[x for x in bpy.data.objects if x.type=='MESH']
for m in ms:
    mw=m.matrix_world.copy(); m.parent=None; m.matrix_world=mw
for x in list(bpy.data.objects):
    if x.type!='MESH': bpy.data.objects.remove(x)
for x in bpy.data.objects: x.select_set(True)
bpy.context.view_layer.objects.active=ms[0]
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.ops.object.join()
o=bpy.context.view_layer.objects.active
co=np.array([v.co[:] for v in o.data.vertices]); print("EXT",co.max(0)-co.min(0),co.min(0),co.max(0))
L=co[:,0].max()-co[:,0].min()
s=0.88/L; o.data.transform(mathutils.Matrix.Scale(s,4)); print("scale",s)
d=o.modifiers.new("d","DECIMATE"); d.ratio=ratio; d.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier="d")
o.data.calc_loop_triangles(); print("TRIS",len(o.data.loop_triangles))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"fusil2_pre.blend"))
