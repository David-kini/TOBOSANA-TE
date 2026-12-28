import bpy,sys,json,numpy as np
from mathutils import Vector
fbx,jpath,tex,out=sys.argv[-4:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
body=bpy.data.objects['Human_Builder']
for o in list(bpy.data.objects):
    if o is not body: bpy.data.objects.remove(o,do_unlink=True)
body.animation_data_clear()
if body.data.shape_keys: body.data.shape_keys.animation_data_clear()
mw=body.matrix_world.copy(); body.parent=None; body.matrix_world=mw; body.name='Humain'
# appliquer transforms
bpy.context.view_layer.objects.active=body; body.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
J=json.load(open(jpath));L=J['L']
arm_data=bpy.data.armatures.new('Squelette');arm=bpy.data.objects.new('Squelette',arm_data)
bpy.context.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm
for o in bpy.context.selected_objects:o.select_set(False)
arm.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
eb=arm_data.edit_bones
def B(name,h,t,parent=None,conn=False,deform=True):
    b=eb.new(name);b.head=Vector(h);b.tail=Vector(t)
    if parent:b.parent=eb[parent];b.use_connect=conn
    b.use_deform=deform;return b
B('Root',(0,0,0),(0,0.15,0),deform=False)
B('Hips',J['Hips'],J['Spine'],'Root')
B('Spine',J['Spine'],J['Chest'],'Hips',True)
B('Chest',J['Chest'],J['UpperChest'],'Spine',True)
B('UpperChest',J['UpperChest'],J['Neck'],'Chest',True)
B('Neck',J['Neck'],J['Head'],'UpperChest',True)
B('Head',J['Head'],J['HeadTop'],'Neck',True)
for side,s in [('Left',1),('Right',-1)]:
    m=lambda p:(p[0]*s,p[1],p[2])
    B(side+'UpperLeg',m(L['UpperLeg']),m(L['LowerLeg']),'Hips')
    B(side+'LowerLeg',m(L['LowerLeg']),m(L['Foot']),side+'UpperLeg',True)
    B(side+'Foot',m(L['Foot']),m(L['Toes']),side+'LowerLeg',True)
    B(side+'Toes',m(L['Toes']),m(L['ToesTip']),side+'Foot',True)
    B(side+'Shoulder',m(L['Shoulder']),m(L['UpperArm']),'UpperChest')
    B(side+'UpperArm',m(L['UpperArm']),m(L['LowerArm']),side+'Shoulder',True)
    B(side+'LowerArm',m(L['LowerArm']),m(L['Hand']),side+'UpperArm',True)
    B(side+'Hand',m(L['Hand']),m(L['Middle'][0]),side+'LowerArm',True)
    th=L['Thumb'];B(side+'ThumbMetacarpal',m(th[0]),m(th[1]),side+'Hand')
    B(side+'ThumbProximal',m(th[1]),m(th[2]),side+'ThumbMetacarpal',True)
    B(side+'ThumbDistal',m(th[2]),m(th[3]),side+'ThumbProximal',True)
    for f in ['Index','Middle','Ring','Little']:
        p=L[f];B(side+f+'Proximal',m(p[0]),m(p[1]),side+'Hand')
        B(side+f+'Intermediate',m(p[1]),m(p[2]),side+f+'Proximal',True)
        B(side+f+'Distal',m(p[2]),m(p[3]),side+f+'Intermediate',True)
bpy.ops.armature.select_all(action='SELECT');bpy.ops.armature.calculate_roll(type='GLOBAL_NEG_Y')
bpy.ops.object.mode_set(mode='OBJECT')
# poids automatiques
for o in bpy.context.selected_objects:o.select_set(False)
body.select_set(True);arm.select_set(True);bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
import mathutils;bb=[body.matrix_world@mathutils.Vector(c) for c in body.bound_box];print('BBOX',min(p.z for p in bb),max(p.z for p in bb))
vg=[g.name for g in body.vertex_groups];print('VGROUPS',len(vg))
# verts sans poids
import collections
nz=sum(1 for v in body.data.vertices if not any(g.weight>0.001 for g in v.groups));print('UNWEIGHTED',nz)
# materiau peau
mat=bpy.data.materials.new('Peau');mat.use_nodes=True
bsdf=mat.node_tree.nodes.get('Principled BSDF');img=mat.node_tree.nodes.new('ShaderNodeTexImage')
img.image=bpy.data.images.load(tex);mat.node_tree.links.new(img.outputs['Color'],bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value=0.6
body.data.materials.clear();body.data.materials.append(mat)
bpy.ops.object.shade_smooth() if False else None
for p in body.data.polygons:p.use_smooth=True
bpy.ops.wm.save_as_mainfile(filepath=out+'.blend')
bpy.ops.export_scene.gltf(filepath=out+'.glb',export_format='GLB',export_morph=True,export_skins=True,export_animations=False,export_image_format='JPEG')
print('DONE')
