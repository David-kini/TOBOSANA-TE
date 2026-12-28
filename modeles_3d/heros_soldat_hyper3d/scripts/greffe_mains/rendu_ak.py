import bpy, sys, json, os
from mathutils import Vector, Matrix
a=sys.argv[sys.argv.index('--')+1:]; SRC,PRE=a[0],a[1]
CAS=[x.split(':') for x in a[2:]]   # action:frame:main:avecAK
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath='/mnt/project-files/modeles_3d/fusil/fusil_ak_detaille.glb')
ak=[o for o in bpy.data.objects if o not in before and o.parent is None][0]
G=Matrix(json.load(open('/tmp/pg/grip_ref.json'))['grip'])
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24
sc.render.resolution_x=sc.render.resolution_y=640; sc.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.55,0.58,0.6,1)
L=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); L.data.energy=3; L.rotation_euler=(0.8,0.2,0.6); sc.collection.objects.link(L)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
for act,fr,S,avec in CAS:
    arm.animation_data.action=bpy.data.actions[act]; sc.frame_set(int(fr)); bpy.context.view_layer.update()
    RH=arm.matrix_world@arm.pose.bones['RightHand'].matrix
    ak.matrix_world=RH@G; ak.hide_render=(avec!='1')
    for o in ak.children_recursive: o.hide_render=(avec!='1')
    bw=lambda n: arm.matrix_world@arm.pose.bones[n].head
    c=(bw(S+'Hand')+bw(S+'HandMiddle1'))/2
    sx=-1 if S=='Right' else 1
    for i,off in enumerate([(sx*0.05,-0.30,0.10),(sx*0.30,0.0,0.05),(0.0,0.05,-0.30)]):
        cam.location=c+Vector(off); cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f'/tmp/pg/shots/k_{PRE}_{act}_{S}_{i}.png'; bpy.ops.render.render(write_still=True)
print('ok')
