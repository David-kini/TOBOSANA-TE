# planche des visages : rend la tête de chaque PNJ depuis son .glb (pose Attente, image 0)
import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy,lib
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; glbs=a[1:]
for glb in glbs:
    if glb.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=glb)
    else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    ad=arm.animation_data_create(); act=bpy.data.actions.get('Attente')
    if act:
        ad.action=act
        try: ad.action_slot=act.slots[0]
        except Exception: pass
    bpy.context.scene.frame_set(int(act.frame_range[0]) if act else 0); bpy.context.view_layer.update()
    hb=arm.pose.bones['Head']; h=arm.matrix_world@hb.head; t=arm.matrix_world@hb.tail
    c=h+(t-h)*0.5
    lib.setup_render((300,340),10)
    import mathutils
    fwd=(arm.matrix_world.to_3x3()@(hb.matrix.to_3x3()@mathutils.Vector((0,0,1)))).normalized()   # avant de la tête
    fwd.z=0; fwd=fwd.normalized() if fwd.length>1e-3 else mathutils.Vector((0,-1,0))
    side=mathutils.Vector((-fwd.y,fwd.x,0))
    import os
    k=float(os.environ.get('SIDE','0.18')); cp=c+fwd*0.70+side*k+mathutils.Vector((0,0,0.05))
    lib.cam(tuple(cp),tuple(c),70)
    nm=glb.split('/')[-1].replace('.glb','')
    import os; lib.render(os.environ.get('FSDIR','/tmp/pnj/fs')+f'/{nm}.png'); print('FACE',nm,flush=True)
