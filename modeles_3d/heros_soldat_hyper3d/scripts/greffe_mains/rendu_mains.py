# Rendu Cycles des mains : python rendu_mains.py -- fichier.glb prefixe
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; SRC, PRE = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = [o for o in bpy.data.objects if o.type=='ARMATURE'][0]
sc = bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.device='CPU'
sc.render.resolution_x=sc.render.resolution_y=640; sc.view_settings.view_transform='AgX'
w = bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.55,0.58,0.6,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
L = bpy.data.objects.new('sun', bpy.data.lights.new('sun','SUN')); L.data.energy=3; L.rotation_euler=(0.8,0.2,0.6); sc.collection.objects.link(L)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50
def bw(n):
    b = arm.pose.bones[n]; return arm.matrix_world @ b.head
def vise(t, off):
    cam.location = t + Vector(off); d = t - cam.location
    cam.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
def pose(action, frame):
    if action:
        arm.animation_data.action = bpy.data.actions[action]
        sc.frame_set(frame)
    else:
        if arm.animation_data: arm.animation_data.action=None
        for pb in arm.pose.bones: pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0); pb.rotation_euler=(0,0,0); pb.scale=(1,1,1)
        sc.frame_set(0)
    bpy.context.view_layer.update()
CAS = [('arme', 'debout_arme', 10), ('tir', 'debout_tir', 10), ('machette', 'debout_machette', 10)]
for nom, act, f in CAS:
    if act and act not in bpy.data.actions: print('absent', act); continue
    pose(act, f)
    for S, sx in (('Right',-1),('Left',1)):
        c = (bw(S+'Hand') + bw(S+'HandMiddle1'))/2
        for vn, off in (('dessus',(sx*0.05,-0.30,0.12)),):
            vise(c, off); sc.render.filepath=f'/tmp/pg/shots/b_{PRE}_{nom}_{S}_{vn}.png'; bpy.ops.render.render(write_still=True)
print('ok')
