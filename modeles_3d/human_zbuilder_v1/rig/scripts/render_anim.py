import bpy,sys,math
blend,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=blend)
arm=bpy.data.objects['Squelette'];body=bpy.data.objects['Humain'];arm.hide_render=True
for kb in body.data.shape_keys.key_blocks[1:]: kb.value={'Male':1,'Afro':1,'Muscle':0.4}.get(kb.name,0)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.device='CPU'
sc.render.resolution_x=400;sc.render.resolution_y=520
w=bpy.data.worlds.new('W');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.78,0.8,1);w.node_tree.nodes['Background'].inputs[1].default_value=0.6
bpy.ops.mesh.primitive_plane_add(size=6);gr=bpy.context.object;m=bpy.data.materials.new('sol');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.35,0.3,0.22,1);gr.data.materials.append(m)
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam'));sc.collection.objects.link(cam);sc.camera=cam
cam.location=(-2.6,-3.6,1.3);cam.rotation_euler=(math.radians(85),0,math.radians(-35));cam.data.lens=40
l=bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN'));l.data.energy=3.5;l.rotation_euler=(math.radians(45),math.radians(10),math.radians(-30));sc.collection.objects.link(l)
for t in arm.animation_data.nla_tracks: t.mute=True
for name,step in [('Garde',4),('Frappe',1),('Saut',2)]:
    act=bpy.data.actions[name];arm.animation_data.action=act
    if hasattr(arm.animation_data,'action_slot') and act.slots: arm.animation_data.action_slot=act.slots[0]
    f0,f1=[int(x) for x in act.frame_range]
    for f in range(f0,f1+1,step):
        sc.frame_set(f);sc.render.filepath=f'{out}/{name}_{f:03d}.png';bpy.ops.render.render(write_still=True)
    print('DONE',name)
