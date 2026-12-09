import bpy,sys,math
blend,out,spec=sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['Squelette'];arm.hide_render=True
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.device='CPU'
sc.render.resolution_x=420;sc.render.resolution_y=520
w=bpy.data.worlds.new('W');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.78,0.8,1);w.node_tree.nodes['Background'].inputs[1].default_value=0.6
bpy.ops.mesh.primitive_plane_add(size=8);gr=bpy.context.object;m=bpy.data.materials.new('sol');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.35,0.3,0.22,1);gr.data.materials.append(m)
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam'));sc.collection.objects.link(cam);sc.camera=cam
l=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN'));l.data.energy=3.5;l.rotation_euler=(math.radians(45),math.radians(10),math.radians(-30));sc.collection.objects.link(l)
views={'q':((-2.4,-3.4,1.3),(85,0,-35)),'s':((-5.0,0.6,1.1),(88,0,-90)),'f':((0,-4.2,1.1),(88,0,0)),'b':((2.6,2.6,1.6),(80,0,135))}
for t in arm.animation_data.nla_tracks: t.mute=True
for item in spec.split(';'):
    name,frames,vs=item.split(':')
    act=bpy.data.actions[name];arm.animation_data.action=act
    if act.slots: arm.animation_data.action_slot=act.slots[0]
    for f in [int(x) for x in frames.split(',')]:
        sc.frame_set(f)
        for v in vs:
            (loc,r)=views[v];cam.location=loc;cam.rotation_euler=[math.radians(a) for a in r];cam.data.lens=40
            sc.render.filepath=f'{out}/{name}_{f:03d}_{v}.png';bpy.ops.render.render(write_still=True)
    print('R',name)
