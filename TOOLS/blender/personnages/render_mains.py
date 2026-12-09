## Gros plans des mains sur le fusil : caméra qui suit le fusil (os Arme).
import bpy,sys,math
from mathutils import Vector,Matrix
blend,out,spec=sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['Squelette'];arm.hide_render=True
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=16;sc.render.resolution_x=520;sc.render.resolution_y=400
w=bpy.data.worlds.new('W');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.78,0.8,1);w.node_tree.nodes['Background'].inputs[1].default_value=0.9
l=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN'));l.data.energy=3;l.rotation_euler=(math.radians(40),math.radians(10),math.radians(-30));sc.collection.objects.link(l)
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=50
REST=arm.data.bones['Arme'].matrix_local
# points de vue dans le repère du fusil (crosse à l'origine, canon -Y, haut +Z)
VIEWS={'droite':(Vector((-0.55,-0.40,0.05)),Vector((0,-0.38,-0.04))),'gauche':(Vector((0.55,-0.45,0.0)),Vector((0,-0.45,-0.04))),'dessous':(Vector((0.15,-0.42,-0.55)),Vector((0,-0.42,-0.03)))}
for t in arm.animation_data.nla_tracks: t.mute=True
for item in spec.split(';'):
    name,frames,vs=item.split(':')
    act=bpy.data.actions[name];arm.animation_data.action=act
    if act.slots: arm.animation_data.action_slot=act.slots[0]
    for f in [int(x) for x in frames.split(',')]:
        sc.frame_set(f);G=arm.matrix_world@arm.pose.bones['Arme'].matrix@REST.inverted()
        for v in vs.split('+'):
            p,t=VIEWS[v];P=G@p;T=G@t
            cam.location=P;d=(T-P);cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
            sc.render.filepath=f'{out}/{name}_{f:03d}_{v}.png';bpy.ops.render.render(write_still=True)
