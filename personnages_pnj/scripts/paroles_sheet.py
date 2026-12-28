# planche : 8 animations de parole, corps entier (haut) + visage au moment où la bouche est la plus ouverte (bas)
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib, mathutils
from PIL import Image, ImageDraw
a=sys.argv[sys.argv.index('--')+1:]; glb,out=a[0],a[1]
NAMES=['Parler','Raconter','Parler_assis','Ecouter_assis','Parler_emu','Ecouter','Crier','Rire']
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; sc=bpy.context.scene; ad=arm.animation_data_create()
lib.setup_render((300,420),10); top=[]; bot=[]
for nm in NAMES:
    act=bpy.data.actions.get(nm)
    if act is None: continue
    ad.action=act
    try: ad.action_slot=act.slots[0]
    except Exception: pass
    f0,f1=map(int,act.frame_range); J=arm.pose.bones['Jaw']; best=(f0,-1)
    for f in range(f0,f1+1,2):
        sc.frame_set(f); ang=J.matrix_basis.to_quaternion().angle
        if ang>best[1]: best=(f,ang)
    sc.frame_set(best[0]); bpy.context.view_layer.update()
    hp=arm.matrix_world@arm.pose.bones['Hips'].head
    lib.setup_render((300,420),10); lib.cam((hp.x+1.2,hp.y-2.2,hp.z+0.25),(hp.x,hp.y,hp.z-0.05),42)
    p=f'/tmp/pnj/cap7/ps_{nm}_b.png'; lib.render(p); top.append((nm,Image.open(p).convert('RGB')))
    hb=arm.pose.bones['Head']; M=arm.matrix_world@hb.matrix; h=arm.matrix_world@((hb.head+hb.tail)/2)
    d=(M.to_3x3()@mathutils.Vector((0,0,1))).normalized(); x=(M.to_3x3()@mathutils.Vector((1,0,0))).normalized()
    lib.setup_render((300,300),10); lib.cam(tuple(h+d*0.42+x*0.12),tuple(h-mathutils.Vector((0,0,0.03))),35)
    p=f'/tmp/pnj/cap7/ps_{nm}_f.png'; lib.render(p); bot.append(Image.open(p).convert('RGB'))
S=Image.new('RGB',(300*len(top),720),'white'); dr=ImageDraw.Draw(S)
for i,((nm,im),f) in enumerate(zip(top,bot)):
    S.paste(im,(300*i,0)); S.paste(f,(300*i,420)); dr.text((300*i+8,6),nm,fill=(0,0,0))
S.save(out,quality=85)
