# ProneCrawl : le fusil Mixamo tourne dans tous les sens (l'animation d'origine est sans arme).
# On le pose couché sur le côté, canon vers l'avant, tenu par la main droite au garde-main, au-dessus du sol.
# + ProneIdle : couché immobile, respiration (ProneFire tire sans arrêt, ce n'est pas une attente).
import bpy,sys,os,math
src,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'soldat_lib.py')).read())
ad=arm.animation_data
for t in ad.nla_tracks: t.mute=True
act=bpy.data.actions['ProneCrawl'];ad.action=act
if act.slots: ad.action_slot=act.slots[0]
s,e=map(int,act.frame_range)
# repère du fusil couché : canon -Y monde, « haut » du fusil vers +X (magasin vers le corps)
Rg=Matrix(((0,0,1),(0,1,0),(-1,0,0))).transposed()   # colonnes : x_g, y_g, z_g en monde
Rg=Matrix(((0,0,-1),(0,1,0),(1,0,0)))  # x_g->-Z? on vérifie ci-dessous
xg=Vector((0,0,-1));yg=Vector((0,1,0));zg=Vector((1,0,0))
R3=Matrix((xg,yg,zg)).transposed()
for f in range(s,e+1):
    sc.frame_set(f);upd()
    H=arm.matrix_world@P['RightHand'].matrix
    palm=H@Vector((0,0.07,0))
    grip=R3@GRIP_L['pos']
    pos=palm-grip+Vector((-0.03,0,0))
    pos.z=max(pos.z,0.05-grip.z)          # pas de fusil dans le sol
    G=Matrix.Translation(pos)@R3.to_4x4()
    P['Arme'].matrix=G@REST['Arme'];upd()
    P['Arme'].keyframe_insert('rotation_quaternion',frame=f);P['Arme'].keyframe_insert('location',frame=f)
print('CRAWL',s,e)
# ProneIdle
pf=bpy.data.actions['ProneFire'];ad.action=pf
if pf.slots: ad.action_slot=pf.slots[0]
sc.frame_set(1);upd();base=snapshot();ad.action=None
for t in list(ad.nla_tracks):
    if t.name=='ProneIdle': ad.nla_tracks.remove(t)
pi=bpy.data.actions.new('ProneIdle');pi.use_fake_user=True;ad.action=pi
for f,b,hd in [(1,0,0),(31,1,6),(61,0,-4),(91,1,0),(121,0,0)]:
    for pb in P:
        q,l=base[pb.name];pb.rotation_quaternion=q;pb.location=l
    upd()
    ax=(arm.matrix_world.to_3x3()@P['Hips'].matrix.to_3x3()@Vector((1,0,0))).normalized()
    rot('Chest',ax,1.5*b);rot('Head',Vector((0,0,1)),hd)
    for pb in P:
        pb.keyframe_insert('rotation_quaternion',frame=f);pb.keyframe_insert('location',frame=f)
tr=ad.nla_tracks.new();tr.name='ProneIdle';tr.strips.new('ProneIdle',1,pi);ad.action=None
for t in ad.nla_tracks: t.mute=False
bpy.ops.wm.save_as_mainfile(filepath=out);print('DONE')
