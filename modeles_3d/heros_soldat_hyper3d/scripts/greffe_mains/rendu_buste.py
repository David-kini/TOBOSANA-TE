import bpy, sys
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; SRC,PRE=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=20
sc.render.resolution_x=sc.render.resolution_y=560; sc.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.55,0.58,0.6,1)
L=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); L.data.energy=3; L.rotation_euler=(0.8,0.2,0.6); sc.collection.objects.link(L)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
for act,fr in [('debout_tir',2),('accroupi_arme',10),('debout_changer_arme',18)]:
    arm.animation_data.action=bpy.data.actions[act]; sc.frame_set(fr); bpy.context.view_layer.update()
    c=arm.matrix_world@arm.pose.bones['Spine2'].head
    for i,off in enumerate([(0.15,-0.9,0.15),(-0.75,-0.4,0.15),(0.6,0.6,0.2)]):
        cam.location=c+Vector(off); cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f'/tmp/pg/shots/t_{PRE}_{act}_{i}.png'; bpy.ops.render.render(write_still=True)
