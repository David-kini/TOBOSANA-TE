import bpy,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
vs=[]
for o in bpy.data.objects:
    if o.type=='MESH' and o.name not in ('Icosphere','Fusil'): vs+=[o.matrix_world@v.co for v in o.data.vertices]
for z in (1.45,1.4,1.35,1.3,1.2):
    sl=[v for v in vs if abs(v.z-z)<0.01 and abs(v.x)<0.15]
    rs=[v for v in vs if abs(v.z-z)<0.01 and abs(v.x+0.14)<0.03]
    print("Z",z,round(min(v.y for v in sl),3),round(max(v.y for v in sl),3),"RS",round(min(v.y for v in rs),3) if rs else None,flush=True)
print("ZMIN",min(v.z for v in vs),flush=True)
