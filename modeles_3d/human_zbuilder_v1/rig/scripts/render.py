import bpy,sys,math
from mathutils import Matrix,Vector
blend,out=sys.argv[-2:]
exec(open('/tmp/scripts/pose_fn.py').read())
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['Squelette'];body=bpy.data.objects['Humain'];arm.hide_render=True
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.device='CPU'
sc.render.resolution_x=700;sc.render.resolution_y=1000;sc.render.film_transparent=False
w=bpy.data.worlds.new('W');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.78,0.8,1);w.node_tree.nodes['Background'].inputs[1].default_value=0.6
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam'));sc.collection.objects.link(cam);sc.camera=cam
cam.location=(1.2,-3.6,1.15);cam.rotation_euler=(math.radians(88),0,math.radians(18));cam.data.lens=50
l=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN'));l.data.energy=3.5;l.rotation_euler=(math.radians(50),math.radians(10),math.radians(30));sc.collection.objects.link(l)
variants=[('neutre_repos',{},False),('homme_afro_muscle',{'Male':1,'Afro':1,'Muscle':0.6},True),('femme_afro',{'Female':1,'Afro':1},True),('homme_afro_maigre_age',{'Male':1,'Afro':1,'Skinny':0.8,'Older':0.6},True)]
for name,keys,posed in variants:
    for kb in body.data.shape_keys.key_blocks[1:]:kb.value=keys.get(kb.name,0)
    for pb in arm.pose.bones:pb.matrix_basis=Matrix()
    bpy.context.view_layer.update()
    if posed: combat(arm)
    sc.render.filepath=f'{out}_{name}.png';bpy.ops.render.render(write_still=True);print('RENDERED',name)
