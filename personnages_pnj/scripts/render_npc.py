import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib, math
blend,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=blend)
for o in list(bpy.data.objects):
    if o.type in ('LIGHT','CAMERA'): bpy.data.objects.remove(o)
H=max((o.matrix_world@v.co).z for o in bpy.data.objects if o.type=='MESH' for v in o.data.vertices)
lib.setup_render((700,1000),20)
d=H*2.55
for nm,ang in (('face',0),('34',35),('dos',180)):
    a=math.radians(ang); lib.cam((d*math.sin(a),-d*math.cos(a),H*0.55),(0,0,H*0.5),50); lib.render(f'{out}_{nm}.png')
lib.setup_render((600,600),20) if False else None
bpy.context.scene.render.resolution_x=600; bpy.context.scene.render.resolution_y=600
lib.cam((0.25,-0.75,H-0.10),(0,0,H-0.13),70); lib.render(f'{out}_tete.png')
