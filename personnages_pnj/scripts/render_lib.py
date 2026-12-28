import sys; sys.path.insert(0,'/tmp/pnj/s')
import bpy, lib, math
from PIL import Image
blend=sys.argv[sys.argv.index('--')+1]; names=sys.argv[sys.argv.index('--')+2:]
bpy.ops.wm.open_mainfile(filepath=blend)
for o in list(bpy.data.objects):
    if o.type in ('LIGHT','CAMERA'): bpy.data.objects.remove(o)
arm=bpy.data.objects['Squelette']; ad=arm.animation_data_create()
lib.setup_render((360,560),8); sc=bpy.context.scene
for name in names:
    act=bpy.data.actions[name]; ad.action=act
    try: ad.action_slot=act.slots[0]
    except Exception: pass
    f0,f1=map(int,act.frame_range); N=6; paths=[]
    for i in range(N):
        f=int(f0+(f1-f0)*i/(N-1 if N>1 else 1)); sc.frame_set(f)
        lib.cam((2.2,-3.4,1.1),(0,0,0.8),45); p=f'/tmp/pnj/out/lib_{name}_{i}.png'; lib.render(p); paths.append(p)
    ims=[Image.open(p).convert('RGB') for p in paths]; c=Image.new('RGB',(360*N,560))
    for i,im in enumerate(ims): c.paste(im,(360*i,0))
    c.save(f'/tmp/pnj/out/lib_{name}.jpg',quality=82)
