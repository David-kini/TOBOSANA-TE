# Jessie : tunique médicale bleu-vert, pantalon assorti, blouse blanche, baskets, cheveux courts + chignon, stéthoscope
Hh=J['HeadTop'][2]-J['Head'][2]; HZ=J['Head'][2]
x,y,z=CO[:,0],CO[:,1],CO[:,2]
def vneck(depth,width):
    zt=ZNECK-depth
    return (y<0.0)&(z>zt)&(np.abs(x)<(z-zt)*width+0.015)
head=np.array([wsum(v,{'Head','Neck'})>0.5 for v in b.data.vertices])
legs=(z<ZHIP-0.02)
top_m=(~isarm|((APAR<0.40)&(APAR>-5)))&(z>ZHIP-0.13)&(z<ZNECK-0.035)&~head&~vneck(0.13,0.9)
top_m&=~((~isarm)&(z<ZHIP-0.02)&(np.abs(x)>0.0)&(z<ZHIP-0.13))
pants_m=(~isarm)&(z<ZW+0.03)&(z>ZANK+0.035)
shoe_m=(z<ZANK+0.06)&(~isarm)
coat_m=(~isarm|((APAR<0.90)&(APAR>-5)))&(z>ZHIP-0.07)&(z<ZNECK-0.025)&~head&~vneck(0.22,0.55)

scrub=lib.flat_mat('Tunique',(0.06,0.30,0.34),0.85)
coatm=lib.flat_mat('Blouse',(0.80,0.81,0.79),0.75)
shoem=lib.flat_mat('Chaussures',(0.75,0.75,0.74),0.6)
hairm=lib.flat_mat('Cheveux',(0.018,0.013,0.010),0.9)
metal=lib.flat_mat('Stethoscope',(0.03,0.03,0.035),0.35)

tun=shell('Tunique',top_m,0.007,scrub,smooth=10); bind(tun)
pan=shell('Pantalon',pants_m,0.009,scrub,smooth=10); bind(pan)
sho=shell('Chaussures',shoe_m,0.007,shoem,smooth=4,solid=0.003); bind(sho)
coat=shell('Blouse',coat_m,0.022,coatm,smooth=18,solid=0.005); bind(coat)

# --- pans de la blouse jusqu'aux genoux (anneaux autour des deux jambes) ---
import math
rings=[]; NA=40; z0=ZHIP-0.05; z1=ZKNEE+0.04; NR=9
for k in range(NR):
    t=k/(NR-1); zz=z0+(z1-z0)*t
    sl=CO[(np.abs(z-zz)<0.02)&~isarm]
    c=sl[:,:2].mean(0); r=[]
    for a in range(NA):
        th=2*math.pi*a/NA; d=np.array([math.cos(th),math.sin(th)])
        r.append(((sl[:,:2]-c)@d).max()+0.026+0.035*t)
    rings.append([(c[0]+r[a]*math.cos(2*math.pi*a/NA),c[1]+r[a]*math.sin(2*math.pi*a/NA),zz) for a in range(NA)])
# lisser chaque anneau (enveloppe) pour un tissu tombant
for R in rings:
    P=np.array(R)
    for it in range(3): P[:,:2]=(np.roll(P[:,:2],1,0)+2*P[:,:2]+np.roll(P[:,:2],-1,0))/4
    R[:]=P.tolist()
verts=[p for R in rings for p in R]; faces=[]
for k in range(NR-1):
    for a in range(NA):
        faces.append((k*NA+a,k*NA+(a+1)%NA,(k+1)*NA+(a+1)%NA,(k+1)*NA+a))
me=bpy.data.meshes.new('BlousePans'); me.from_pydata(verts,[],faces); me.materials.append(coatm)
for p in me.polygons: p.use_smooth=True
sk=bpy.data.objects.new('BlousePans',me); bpy.context.collection.objects.link(sk)
s=sk.modifiers.new('ep','SOLIDIFY'); s.thickness=0.005; bpy.context.view_layer.objects.active=sk; bpy.ops.object.modifier_apply(modifier='ep')
for n in ('Hips','LeftUpperLeg','RightUpperLeg'): sk.vertex_groups.new(name=n)
for v in sk.data.vertices:
    t=min(max((z0-v.co.z)/(z0-z1),0),1); sx=1/(1+math.exp(-v.co.x/0.04))
    sk.vertex_groups['Hips'].add([v.index],1-0.75*t,'REPLACE')
    sk.vertex_groups['LeftUpperLeg'].add([v.index],0.75*t*sx,'REPLACE')
    sk.vertex_groups['RightUpperLeg'].add([v.index],0.75*t*(1-sx),'REPLACE')
for g in b.vertex_groups:
    if g.name not in sk.vertex_groups: sk.vertex_groups.new(name=g.name)
sk.parent=arm; m=sk.modifiers.new('Armature','ARMATURE'); m.object=arm
# fusion avec la blouse
for o in bpy.context.selected_objects: o.select_set(False)
coat.select_set(True); sk.select_set(True); bpy.context.view_layer.objects.active=coat
coat.modifiers.remove(coat.modifiers['Armature']); sk.modifiers.remove(sk.modifiers['Armature'])
bpy.ops.object.join(); m=coat.modifiers.new('Armature','ARMATURE'); m.object=arm

# --- cheveux : calotte courte + chignon ---
yh=CO[head][:,1]; yf,yb=yh.min(),yh.max()
tt=(y-yf)/(yb-yf)
zh=HZ+Hh*(0.62-0.55*tt)
ear=(np.abs(x)>0.062)&(z<HZ+0.50*Hh)&(tt>0.25)&(tt<0.75)
hair_m=head&(z>zh)&~ear&(z>J['Neck'][2]+0.03)
hair=shell('Cheveux',hair_m,0.011,hairm,smooth=14,solid=0.006); bind(hair)
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=0.05,location=(0,yb+0.015,HZ+0.62*Hh))
bun=bpy.context.active_object; bun.name='Chignon'; bun.scale=(1.0,0.85,0.9); bpy.ops.object.transform_apply(scale=True)
bun.data.materials.append(hairm); [setattr(p,'use_smooth',True) for p in bun.data.polygons]
g=bun.vertex_groups.new(name='Head'); g.add(list(range(len(bun.data.vertices))),1.0,'REPLACE')
bun.parent=arm; m=bun.modifiers.new('Armature','ARMATURE'); m.object=arm

# --- stéthoscope ---
def slab(zz):
    s=CO[(np.abs(z-zz)<0.012)&~isarm&(np.abs(x)<0.2)]; return s
zn=ZNECK-0.04; s=slab(zn); yfront=s[:,1].min(); yback=s[:,1].max(); xr=np.abs(s[:,0]).max()
pts=[]
zc=ZNECK-0.30
for side in (1,-1):
    seq=[(side*0.065,None,zc+0.02*side),(side*0.08,None,zn-0.12),(side*(xr+0.02),(yfront+yback)/2,zn+0.005)]
    pts.append(seq)
def fy(xx,zz):
    s=slab(zz); ss=s[np.abs(s[:,0]-xx)<0.03]; return (ss[:,1].min() if len(ss) else s[:,1].min())-0.03
P=[]
a,bq,c=pts[0]
P+= [(a[0],fy(a[0],a[2]),a[2]),(bq[0],fy(bq[0],bq[2]),bq[2]),c,(0,yback+0.025,zn+0.01)]
a,bq,c=pts[1]
P+= [c,(bq[0],fy(bq[0],bq[2]),bq[2]),(a[0],fy(a[0],a[2]),a[2])]
cu=bpy.data.curves.new('steth','CURVE'); cu.dimensions='3D'; cu.bevel_depth=0.0045; cu.bevel_resolution=2
sp=cu.splines.new('NURBS'); sp.points.add(len(P)-1)
for i,p in enumerate(P): sp.points[i].co=(*p,1)
sp.use_endpoint_u=True; sp.order_u=4; sp.resolution_u=6
so=bpy.data.objects.new('Stethoscope',cu); bpy.context.collection.objects.link(so); cu.materials.append(metal)
bpy.context.view_layer.objects.active=so; so.select_set(True); bpy.ops.object.convert(target='MESH')
so=bpy.context.active_object
bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=0.018,depth=0.008,location=(P[-1][0],P[-1][1]-0.004,P[-1][2]-0.02),rotation=(math.pi/2,0,0))
cp=bpy.context.active_object; cp.data.materials.append(metal)
for o in bpy.context.selected_objects: o.select_set(False)
so.select_set(True); cp.select_set(True); bpy.context.view_layer.objects.active=so; bpy.ops.object.join()
g=so.vertex_groups.new(name='UpperChest'); g.add(list(range(len(so.data.vertices))),1.0,'REPLACE')
so.parent=arm; m=so.modifiers.new('Armature','ARMATURE'); m.object=arm
HIDE=(top_m|pants_m|shoe_m|coat_m)
