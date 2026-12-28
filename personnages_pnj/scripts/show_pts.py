import sys,json; sys.path.insert(0,'/tmp/pnj/s')
import bpy,lib
a=sys.argv[sys.argv.index('--')+1:]; glb,actn,f,pts,out=a[0],a[1],int(a[2]),a[3],a[4]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; act=bpy.data.actions[actn]; ad=arm.animation_data_create(); ad.action=act
try: ad.action_slot=act.slots[0]
except Exception: pass
bpy.context.scene.frame_set(f)
mat=bpy.data.materials.new('R'); mat.use_nodes=True; b=mat.node_tree.nodes['Principled BSDF']
b.inputs['Emission Color'].default_value=(1,0,0,1); b.inputs['Emission Strength'].default_value=4
P=json.load(open(pts))
for k,p in P[::max(1,len(P)//400)]:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.005,location=p,segments=6,ring_count=4); bpy.context.object.data.materials.append(mat)
hp=arm.matrix_world@arm.pose.bones['Hips'].head
lib.setup_render((500,560),12)
for i,(dx,dy) in enumerate([(0.4,-2.0),(1.8,1.0)]):
    lib.cam((hp.x+dx,hp.y+dy,hp.z+0.4),(hp.x,hp.y,hp.z+0.1),40); lib.render(out.replace('.png',f'_{i}.png'))
