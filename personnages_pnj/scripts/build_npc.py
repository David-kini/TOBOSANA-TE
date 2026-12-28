# Construit un PNJ : corps Human ZBuilder (morphes) + squelette 52 os (noms Godot) + vêtements par coques
import sys, json, math; sys.path.insert(0,'/tmp/pnj/s')
import bpy, bmesh, numpy as np, lib
from mathutils import Vector, kdtree
CFG=json.load(open(sys.argv[-1]))
OUT=CFG['out']
JOINTS=json.load(open('/mnt/project-files/modeles_3d/human_zbuilder_v1/rig/scripts/joints.json'))

# ---------- corps ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=lib.FBX)
b=bpy.data.objects['Human_Builder']
for o in list(bpy.data.objects):
    if o is not b: bpy.data.objects.remove(o,do_unlink=True)
b.animation_data_clear(); b.data.shape_keys.animation_data_clear()
MW=b.matrix_world.copy(); b.parent=None; b.matrix_world=MW
kb=b.data.shape_keys.key_blocks
base=np.array([MW@k.co for k in kb['Basis'].data])
for k in kb: k.value=CFG['morph'].get(k.name,0.0)
b.shape_key_add(name='MIX',from_mix=True)
mix=[k.co.copy() for k in b.data.shape_keys.key_blocks['MIX'].data]
b.shape_key_clear()
for v,c in zip(b.data.vertices,mix): v.co=c
bpy.context.view_layer.objects.active=b; b.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
M=np.array([v.co[:] for v in b.data.vertices])
zmin=M[:,2].min(); M[:,2]-=zmin
sc=CFG['height']/M[:,2].max(); M*=sc
for v,c in zip(b.data.vertices,M): v.co=c
b.name='Corps'
for p in b.data.polygons: p.use_smooth=True
print('HAUTEUR',M[:,2].max())

# ---------- transfert des articulations ----------
kd=kdtree.KDTree(len(base))
for i,c in enumerate(base): kd.insert(c,i)
kd.balance()
def tr(p,r):
    near=kd.find_range(p,r)
    if len(near)<8: near=kd.find_n(p,24)
    idx=[n[1] for n in near]
    cb=base[idx].mean(0); cm=M[idx].mean(0)
    sb=np.sqrt(((base[idx]-cb)**2).sum(1).mean()); sm=np.sqrt(((M[idx]-cm)**2).sum(1).mean())
    return cm+(np.array(p)-cb)*(sm/max(sb,1e-6))
J={k:tr(v,0.09) for k,v in JOINTS.items() if k!='L'}
for k in J: J[k][0]=0.0
L={}
for k,v in JOINTS['L'].items():
    if isinstance(v[0],list): L[k]=[tr(p,0.02) for p in v]
    else: L[k]=tr(v,0.05 if k not in ('Toes','ToesTip') else 0.03)

# ---------- squelette ----------
ad=bpy.data.armatures.new('Squelette'); arm=bpy.data.objects.new('Squelette',ad)
bpy.context.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm
for o in bpy.context.selected_objects: o.select_set(False)
arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); eb=ad.edit_bones
def B(n,h,t,par=None,conn=False,deform=True):
    e=eb.new(n); e.head=Vector(h); e.tail=Vector(t)
    if par: e.parent=eb[par]; e.use_connect=conn
    e.use_deform=deform
B('Root',(0,0,0),(0,0.15,0),deform=False)
B('Hips',J['Hips'],J['Spine'],'Root'); B('Spine',J['Spine'],J['Chest'],'Hips',True)
B('Chest',J['Chest'],J['UpperChest'],'Spine',True); B('UpperChest',J['UpperChest'],J['Neck'],'Chest',True)
B('Neck',J['Neck'],J['Head'],'UpperChest',True); B('Head',J['Head'],J['HeadTop'],'Neck',True)
for side,s in (('Left',1),('Right',-1)):
    m=lambda p:(p[0]*s,p[1],p[2])
    B(side+'UpperLeg',m(L['UpperLeg']),m(L['LowerLeg']),'Hips'); B(side+'LowerLeg',m(L['LowerLeg']),m(L['Foot']),side+'UpperLeg',True)
    B(side+'Foot',m(L['Foot']),m(L['Toes']),side+'LowerLeg',True); B(side+'Toes',m(L['Toes']),m(L['ToesTip']),side+'Foot',True)
    B(side+'Shoulder',m(L['Shoulder']),m(L['UpperArm']),'UpperChest'); B(side+'UpperArm',m(L['UpperArm']),m(L['LowerArm']),side+'Shoulder',True)
    B(side+'LowerArm',m(L['LowerArm']),m(L['Hand']),side+'UpperArm',True); B(side+'Hand',m(L['Hand']),m(L['Middle'][0]),side+'LowerArm',True)
    th=L['Thumb']; B(side+'ThumbMetacarpal',m(th[0]),m(th[1]),side+'Hand')
    B(side+'ThumbProximal',m(th[1]),m(th[2]),side+'ThumbMetacarpal',True); B(side+'ThumbDistal',m(th[2]),m(th[3]),side+'ThumbProximal',True)
    for f in ('Index','Middle','Ring','Little'):
        p=L[f]; B(side+f+'Proximal',m(p[0]),m(p[1]),side+'Hand')
        B(side+f+'Intermediate',m(p[1]),m(p[2]),side+f+'Proximal',True); B(side+f+'Distal',m(p[2]),m(p[3]),side+f+'Intermediate',True)
bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.calculate_roll(type='GLOBAL_NEG_Y')
bpy.ops.object.mode_set(mode='OBJECT')
for o in bpy.context.selected_objects: o.select_set(False)
b.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
nz=sum(1 for v in b.data.vertices if not any(g.weight>0.001 for g in v.groups)); print('SANS_POIDS',nz)

# ---------- matériau peau ----------
b.data.materials.clear(); b.data.materials.append(lib.skin_mat(dark=CFG.get('dark',0.72)))
b.data.materials[0].node_tree.nodes['Image Texture'].image=bpy.data.images.load('/tmp/pnj/out/h-afro-2k.jpg')

# ---------- aide : poids par vertex ----------
GI={g.index:g.name for g in b.vertex_groups}
def wsum(v,names):
    return sum(g.weight for g in v.groups if GI[g.group] in names)
ARML={s+n for s in ('Left','Right') for n in ('UpperArm','LowerArm','Hand')} | {s+f+x for s in ('Left','Right') for f in ('Thumb','Index','Middle','Ring','Little') for x in ('Metacarpal','Proximal','Intermediate','Distal')}
CO=np.array([v.co[:] for v in b.data.vertices]); NV=len(CO)
isarm=np.array([wsum(v,ARML)>0.5 for v in b.data.vertices])
def armpar(i):
    # paramètre le long du bras : 0 = épaule, 1 = poignet
    s=1 if CO[i,0]>0 else -1; a=np.array([L['UpperArm'][0]*s,*L['UpperArm'][1:]]); h=np.array([L['Hand'][0]*s,*L['Hand'][1:]])
    d=h-a; return float(np.dot(CO[i]-a,d)/np.dot(d,d))
APAR=np.array([armpar(i) if isarm[i] else -1 for i in range(NV)])
ZW=J['Spine'][2]; ZHIP=J['Hips'][2]; ZNECK=J['Neck'][2]; ZKNEE=L['LowerLeg'][2]; ZANK=L['Foot'][2]
print('Z',ZW,ZHIP,ZNECK,ZKNEE,ZANK)

def shell(name,mask,offset,mat,smooth=8,solid=0.004,cut_body=True):
    """duplique les faces du corps dont tous les sommets sont dans mask, lisse, gonfle"""
    bm=bmesh.new(); bm.from_mesh(b.data); bm.verts.ensure_lookup_table()
    keep=[f for f in bm.faces if all(mask[v.index] for v in f.verts)]
    dele=[f for f in bm.faces if f not in set(keep)]
    bmesh.ops.delete(bm,geom=dele,context='FACES')
    loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=loose,context='VERTS')
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    me.materials.clear(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth=True
    if smooth:
        m=o.modifiers.new('lisse','CORRECTIVE_SMOOTH'); m.iterations=smooth; m.use_only_smooth=True; m.smooth_type='LENGTH_WEIGHTED'
    d=o.modifiers.new('gonfle','DISPLACE'); d.direction='NORMAL'; d.strength=offset; d.mid_level=0
    if solid: s=o.modifiers.new('epaisseur','SOLIDIFY'); s.thickness=solid; s.offset=-1
    bpy.context.view_layer.objects.active=o
    for mm in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mm.name)
    o.vertex_groups.clear()
    return o

def bind(o,smooth_iter=0):
    for g in b.vertex_groups: o.vertex_groups.new(name=g.name)
    dt=o.modifiers.new('poids','DATA_TRANSFER'); dt.object=b; dt.use_vert_data=True; dt.data_types_verts={'VGROUP_WEIGHTS'}
    dt.vert_mapping='POLYINTERP_NEAREST'; dt.layers_vgroup_select_src='ALL'; dt.layers_vgroup_select_dst='NAME'
    bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='poids')
    if smooth_iter:
        for o2 in bpy.context.selected_objects: o2.select_set(False)
        o.select_set(True); bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
        bpy.ops.object.vertex_group_smooth(group_select_mode='ALL',factor=0.5,repeat=smooth_iter)
        bpy.ops.object.vertex_group_normalize_all(lock_active=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    o.parent=arm; mo=o.modifiers.new('Armature','ARMATURE'); mo.object=arm

exec(open(CFG['outfit']).read())   # définit les vêtements, cheveux, accessoires ; remplit HIDE (masque des faces du corps à cacher)

# ---------- cacher le corps sous les vêtements (copie : l'original nu est gardé à part) ----------
bpy.ops.wm.save_as_mainfile(filepath=OUT+'_scene.blend')
json.dump({'J':{k:list(map(float,v)) for k,v in J.items()},'L':{k:(np.array(v).tolist()) for k,v in L.items()}},open(OUT+'_joints.json','w'))
print('DONE')
