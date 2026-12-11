import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
for o in bpy.data.objects:
    n=len(o.data.polygons) if o.type=='MESH' else ''
    print("OBJ",o.name,o.type,n,o.parent.name if o.parent else None, o.parent_bone if o.parent_type=='BONE' else '',flush=True)
print("ACT",[a.name for a in bpy.data.actions],flush=True)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE']
if arm: print("BONES",[b.name for b in arm[0].data.bones],flush=True)
