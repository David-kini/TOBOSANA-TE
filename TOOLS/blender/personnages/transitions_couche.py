# Transitions debout <-> couché faites à la main (poses clés + IK), raccordées aux poses Mixamo Idle et ProneFire.
import bpy,sys,os
src,out=sys.argv[-2:]
bpy.ops.wm.open_mainfile(filepath=src)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'soldat_lib.py')).read())
ad=arm.animation_data
def sample(name,f):
    for t in ad.nla_tracks: t.mute=True
    act=bpy.data.actions[name];ad.action=act
    if act.slots: ad.action_slot=act.slots[0]
    sc.frame_set(f);upd();s=snapshot();ad.action=None;return s
IDLE_S=sample('Idle',1);PRONE_S=sample('ProneFire',1)
def make2(name,keys):
    for t in list(ad.nla_tracks):
        if t.name==name: ad.nla_tracks.remove(t)
    for t in ad.nla_tracks: t.mute=True
    ad.action=None;snaps=[]
    for f,k in keys:
        if isinstance(k,dict) and 'hips' in k: pose(**k);snaps.append((f,snapshot()))
        else: snaps.append((f,k))
    if name in bpy.data.actions: bpy.data.actions[name].name=name+'_ancien'
    act=bpy.data.actions.new(name);act.use_fake_user=True;ad.action=act;prev={}
    for f,sn in snaps:
        for pb in P:
            q,l=sn[pb.name];q=q.copy()
            if pb.name in prev and prev[pb.name].dot(q)<0:q.negate()
            prev[pb.name]=q;pb.rotation_quaternion=q;pb.location=l
            pb.keyframe_insert('rotation_quaternion',frame=f);pb.keyframe_insert('location',frame=f)
    tr=ad.nla_tracks.new();tr.name=name;tr.strips.new(name,1,act);ad.action=None
    print('ANIM',name,f)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),os.environ.get('POSES','transitions_poses.py'))).read())
for t in ad.nla_tracks: t.mute=False
reset()
bpy.ops.wm.save_as_mainfile(filepath=out)
print('DONE')
