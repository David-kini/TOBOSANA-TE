import sys; sys.path.insert(0,'/tmp/w/s')
from pose_crouch import *
def ss(x): x=max(0,min(1,x)); return x*x*(3-2*x)

def swap_keys(t):
    # trajectoire du fusil pendant le changement d'arme (aller-retour, échange à t=0.5)
    keys=[(0.0,Vector((0,0,0)),(0,0,0)),(0.28,Vector((-0.02,0.04,0.10)),(-65,0,-5)),
          (0.5,Vector((-0.20,0.48,0.08)),(-80,0,-45)),(0.72,Vector((-0.02,0.04,0.10)),(-65,0,-5)),(1.0,Vector((0,0,0)),(0,0,0))]
    for (t0,p0,r0),(t1,p1,r1) in zip(keys,keys[1:]):
        if t0<=t<=t1:
            u=ss((t-t0)/(t1-t0)); p=p0.lerp(p1,u); r=[a+(b-a)*u for a,b in zip(r0,r1)]
            return p,r
    return keys[-1][1],keys[-1][2]

def frames(name):
    name=name.replace('debout_','accroupi_')
    if name=='accroupi_arme': return 72
    if name=='accroupi_tir': return 8
    if name=='accroupi_changer_arme': return 36
    if name=='accroupi_marche': return 32
    if name=='accroupi_machette': return 72

STAND=dict(drop=0.03, back=0.0, hip_yaw=-24, spine_yaw=-12, lean1=5, lean2=4, lfoot=(0.17,-0.14,-0.806), rfoot=(-0.15,0.16,-0.806),
           rflat=True, lyaw=-15, rknee_pole=(-0.3,-1.0,0.2), lknee_pole=(0.35,-1.0,0.2))
def apply(arm,ak,name,f):
    n=frames(name); t=f/n
    import pose_crouch
    if name.startswith('debout_'):
        name=name.replace('debout_','accroupi_'); base=dict(pose_crouch.P_ORIG); base.update(STAND)
    else: base=dict(pose_crouch.P_ORIG)
    pose_crouch.P.clear(); pose_crouch.P.update(base)
    standing='lyaw' in base and base['drop']<0.1
    def lhand_rest():
        if standing:
            return head(arm,'LeftUpLeg')+Vector((0.2,0.02,-0.04)), hand_rot(arm,'LeftHand',Vector((0.05,0.0,-1)),Vector((-1,0,0)))
        return tail(arm,'LeftUpLeg')+Vector((0.0,0.03,0.07)), hand_rot(arm,'LeftHand',Vector((0.0,-0.6,-0.8)),Vector((0,0,-1)))
    if name=='accroupi_arme': return pose(arm,ak,t)
    if name=='accroupi_tir':
        rc=[0,1,0.75,0.45,0.25,0.1,0.03,0][f%8]
        return pose(arm,ak,0.0,aimv=1.0,recoil=rc)
    if name=='accroupi_marche':
        return pose(arm,ak,t,P=walkP(t))
    if name=='accroupi_machette':
        pose(arm,ak,0.0); pos,R=lhand_rest()
        Rr=Matrix.Rotation(D(-30),3,'Z')@Matrix.Rotation(D(-5),3,'X')
        return pose(arm,ak,t,roff=(Vector((0.04,0.04,-0.12)),Rr),lh=(1.0,pos,R))
    if name=='accroupi_changer_arme':
        info0=pose(arm,ak,0.0); pos,R=lhand_rest()
        p,r=swap_keys(t)
        Rr=(Matrix.Rotation(D(r[2]),3,'Z')@Matrix.Rotation(D(r[0]),3,'X'))
        w=ss((t-0.08)/0.2) if t<0.5 else ss((0.92-t)/0.2)
        lh=(w,pos,R)
        return pose(arm,ak,0.0,roff=(p,Rr),lh=lh)

def foot(ph,L,x,ground=-0.806):
    ph%=1.0
    if ph<0.6: u=ph/0.6; return Vector((x,-L/2+L*u,ground)),0.0
    u=(ph-0.6)/0.4; y=L/2-L*ss(u); z=ground+0.11*math.sin(math.pi*u)
    return Vector((x,y,z)), -18*math.sin(math.pi*u)

def walkP(t):
    P2=dict(P); L=0.46
    lf,lp=foot(t,L,0.15); rf,rp=foot(t+0.5,L,-0.15)
    P2.update(drop=0.30, back=0.0, hip_yaw=-14, spine_yaw=-22, lean1=16, lean2=6, head_yaw=34,
              lfoot=tuple(lf+Vector((0,-0.06,0))), rfoot=tuple(rf+Vector((0,-0.06,0))), rflat=True, lyaw=0, lpitch=lp, rpitch=rp,
              rknee_pole=(-0.25,-1.0,0.0), lknee_pole=(0.3,-1.0,0.0), bob=-0.015*math.cos(4*math.pi*t))
    return P2

if __name__=='__main__':
    out=sys.argv[-1]; os.makedirs(out,exist_ok=True)
    arm,me=load(); ak=load_ak()
    name=sys.argv[-2]
    cam=scene_setup((560,640),16)
    c=Vector((0,-0.1,-0.35)) if name.startswith('accroupi') else Vector((0,-0.1,-0.05))
    k=1.0 if name.startswith('accroupi') else 1.35
    n=frames(name); picks=sorted(set([0,n//4,n//2,3*n//4] if name!='accroupi_tir' else [0,1,3]))
    for f in picks:
        info=apply(arm,ak,name,f)
        print("F",f,"ERR",round(info['err_r'],3),round(info['err_l'],3))
        shoot(cam,f"{out}/{name}_{f}_34.png",c+k*Vector((1.3,-1.8,0.5)),c,45)
        shoot(cam,f"{out}/{name}_{f}_cote.png",c+k*Vector((-2.3,-0.2,0.2)),c,45)
