import bpy,sys,bmesh,math
from mathutils import Vector,Matrix
src,camo,out=sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=src)
body=bpy.data.objects['Humain'];arm=bpy.data.objects['Squelette']
KEEP={'Basis','Male','Female','Afro','Muscle','Heavy','Skinny','Older','Young','Angry','Joy','Eyes-Closed','Mouth-Open'}
for kb in list(body.data.shape_keys.key_blocks):
    if kb.name not in KEEP: body.shape_key_remove(kb)
for kb in body.data.shape_keys.key_blocks[1:]: kb.value=0
# défauts du soldat
body.data.shape_keys.key_blocks['Male'].value=1;body.data.shape_keys.key_blocks['Afro'].value=1;body.data.shape_keys.key_blocks['Muscle'].value=0.3
vg={g.index:g.name for g in body.vertex_groups}
def dom(v):
    best=max(v.groups,key=lambda g:g.weight,default=None);return vg[best.group] if best else ''
def wsum(v,names): return sum(g.weight for g in v.groups if vg[g.group] in names)
SHIRT={'Hips','Spine','Chest','UpperChest','LeftShoulder','RightShoulder','LeftUpperArm','RightUpperArm','LeftLowerArm','RightLowerArm','Neck'}
LEGS={'Hips','LeftUpperLeg','RightUpperLeg','LeftLowerLeg','RightLowerLeg','Spine'}
FEET={'LeftFoot','RightFoot','LeftToes','RightToes','LeftLowerLeg','RightLowerLeg'}
co=[v.co.copy() for v in body.data.vertices]
def shirt_sel(v):
    c=co[v.index]
    if c.z<0.86 or c.z>1.47: return False
    if abs(c.x)>0.47: return False   # avant-bras: manches jusqu'au milieu de l'avant-bras
    if c.z>1.38 and abs(c.x)<0.075: return False  # col ouvert
    return wsum(v,SHIRT)>0.5
def pant_sel(v):
    c=co[v.index];return 0.16<c.z<0.99 and abs(c.x)<0.3 and wsum(v,LEGS)>0.5
def boot_sel(v):
    c=co[v.index];return c.z<0.27 and wsum(v,FEET)>0.5
def make_piece(name,sel,off,mat):
    bpy.ops.object.select_all(action='DESELECT');body.select_set(True);bpy.context.view_layer.objects.active=body
    bpy.ops.object.duplicate();o=bpy.context.object;o.name=name;o.data=o.data.copy() if o.data.users>1 else o.data
    me=o.data;keep=set(v.index for v in me.vertices if sel(v))
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index not in keep],context='VERTS');bm.to_mesh(me);bm.free()
    me.update()
    n=[v.normal.copy() for v in me.vertices]
    for kb in me.shape_keys.key_blocks:
        for i,p in enumerate(kb.data): p.co=p.co+n[i]*off
    for i,v in enumerate(me.vertices): v.co=me.shape_keys.key_blocks['Basis'].data[i].co
    me.materials.clear();me.materials.append(mat)
    print('PIECE',name,len(me.vertices));return o
def mat(name,color=None,img=None,rough=0.85):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    if img:
        t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(img);m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=color
    b.inputs['Roughness'].default_value=rough;return m
mcamo=mat('Treillis',img=camo);mboot=mat('Rangers',(0.03,0.03,0.03,1),rough=0.5);molive=mat('Casque',(0.16,0.18,0.10,1),rough=0.7);mgun=mat('Arme',(0.05,0.05,0.05,1),rough=0.45);mwood=mat('ArmeBois',(0.25,0.13,0.06,1),rough=0.6)
pant=make_piece('Pantalon',pant_sel,0.016,mcamo)
shirt=make_piece('Veste',shirt_sel,0.022,mcamo)
boot=make_piece('Rangers',boot_sel,0.014,mboot)
# casque: demi-sphère attachée à l'os Head
bpy.context.view_layer.objects.active=arm
hb=arm.data.bones['Head'];hh=arm.matrix_world@hb.head_local
dg=bpy.context.evaluated_depsgraph_get();ev=body.evaluated_get(dg);em=ev.to_mesh()
hv=[ev.matrix_world@v.co for v in em.vertices if v.co.z>1.5 and abs(v.co.x)<0.13]
top=max(p.z for p in hv);fr=min(p.y for p in hv if p.z>top-0.10);bk=max(p.y for p in hv if p.z>top-0.10);wd=max(abs(p.x) for p in hv if p.z>top-0.10)
ev.to_mesh_clear()
r=(bk-fr)/2+0.03;cy=(bk+fr)/2+0.005;cz=top+0.035-r;sx=(wd+0.03)/r
print('HEAD',round(top,3),round(fr,3),round(bk,3),round(wd,3))
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=r,location=(0,cy,cz))
hel=bpy.context.object;hel.name='Casque';hel.scale=(sx,1.0,1.0)
cut=(top-0.112)-cz
bm=bmesh.new();bm.from_mesh(hel.data);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<cut-(0.03 if False else 0)],context='VERTS');bm.to_mesh(hel.data);bm.free()
sol=hel.modifiers.new('ep','SOLIDIFY');sol.thickness=0.012
hel.data.materials.append(molive)
for p in hel.data.polygons:p.use_smooth=True
def bone_parent(o,bone):
    mw=o.matrix_world.copy();o.parent=arm;o.parent_type='BONE';o.parent_bone=bone;bpy.context.view_layer.update();o.matrix_world=mw
bpy.context.view_layer.update();bone_parent(hel,'Head')
# fusil générique (formes simples, aucune marque) — construit le long de -Y, crosse à l'origine
parts=[]
def box(name,size,loc,m,rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=size
    if rot:o.rotation_euler=rot
    o.data.materials.append(m);parts.append(o);return o
def cyl(name,r,l,loc,m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=r,depth=l,location=loc,rotation=(math.pi/2,0,0));o=bpy.context.object;o.name=name;o.data.materials.append(m);parts.append(o);return o
box('crosse',(0.04,0.24,0.10),(0,-0.12,-0.03),mwood)
box('boitier',(0.05,0.30,0.075),(0,-0.38,0.0),mgun)
box('poignee',(0.035,0.05,0.10),(0,-0.29,-0.075),mgun,(math.radians(-15),0,0))
box('chargeur',(0.03,0.07,0.17),(0,-0.43,-0.11),mgun,(math.radians(20),0,0))
box('garde_main',(0.05,0.22,0.06),(0,-0.64,0.0),mwood)
cyl('canon',0.011,0.32,(0,-0.89,0.012),mgun)
bpy.ops.object.select_all(action='DESELECT')
for o in parts:o.select_set(True)
bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join();gun=bpy.context.object;gun.name='Fusil'
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
# bouche du canon (repère pour l'éclair)
muz=bpy.data.objects.new('BoucheCanon',None);bpy.context.collection.objects.link(muz);muz.location=(0,-1.05,0.012);muz.parent=gun
gun.location=(0,0,0)
bpy.ops.wm.save_as_mainfile(filepath=out)
print('DONE')
