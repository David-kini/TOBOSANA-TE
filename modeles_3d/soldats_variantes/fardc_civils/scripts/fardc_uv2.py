# Écussons de manche : rastérise les triangles de la veste dans l'atlas UV et peint l'écusson
# là où la position 3D (au repos) tombe dans le rectangle de l'écusson -> aucune déformation de l'écusson.
import sys,json,math,numpy as np
sys.path.insert(0,'/tmp/w/s')
from glbedit import GLB
from PIL import Image, ImageDraw
g=GLB(sys.argv[1]); js=g.js
skin=js['skins'][0]; joints=skin['joints']; ibm=g.acc(skin['inverseBindMatrices']).reshape(-1,4,4)
names=[js['nodes'][j]['name'] for j in joints]
head=lambda n: np.linalg.inv(ibm[names.index(n)].T)[:3,3]
ni=[i for i,n in enumerate(js['nodes']) if n.get('name')=='Veste'][0]
p=js['meshes'][js['nodes'][ni]['mesh']]['primitives'][0]
P=g.acc(p['attributes']['POSITION']); UV=g.acc(p['attributes']['TEXCOORD_0']); NR=g.acc(p['attributes']['NORMAL'])
T=g.acc(p['indices']).reshape(-1,3)
def frame(ua,la):
    h=head(ua); e=head(la); a=e-h; L=np.linalg.norm(a); a/=L
    c=h+a*L*0.28
    f=np.array([0,0,1.0]); f-=a*a.dot(f); f/=np.linalg.norm(f)
    o=np.cross(a,f)
    if o[0]*np.sign(h[0])<0: o=-o
    return c,a,f,o
def paint(img,frm,patch,wm,hm,miroir):
    c,a,f,o=frm; H,W=img.shape[:2]; Pp=np.asarray(patch.convert('RGB')).astype(float); ph,pw=Pp.shape[:2]
    d=P-c; sa=d@a; sf=d@f; so=d@o
    near=(np.abs(sa)<hm)&(np.abs(sf)<wm)&(so>0)&((NR@o)>0.2)
    n=0
    for tri in T[near[T].any(1)]:
        uv=UV[tri]*[W,H]; x0,y0=np.floor(uv.min(0)).astype(int); x1,y1=np.ceil(uv.max(0)).astype(int)
        M=np.array([[uv[1,0]-uv[0,0],uv[2,0]-uv[0,0]],[uv[1,1]-uv[0,1],uv[2,1]-uv[0,1]]])
        if abs(np.linalg.det(M))<1e-9: continue
        Mi=np.linalg.inv(M)
        for py in range(y0,y1+1):
            for px in range(x0,x1+1):
                l1,l2=Mi@(np.array([px+0.5,py+0.5])-uv[0]); l0=1-l1-l2
                if min(l0,l1,l2)<-0.02: continue
                q=l0*P[tri[0]]+l1*P[tri[1]]+l2*P[tri[2]]-c
                qa,qf=q@a,q@f
                if abs(qa)>hm/2 or abs(qf)>wm/2: continue
                u=(0.5-qf/wm) if not miroir else (0.5+qf/wm)
                v=(0.5+qa/hm)       # a pointe vers le coude : haut de l'écusson vers l'épaule
                bord=min(hm/2-abs(qa),wm/2-abs(qf))<0.0025
                if 0<=py<H and 0<=px<W:
                    img[py,px]=(38,40,28) if bord else Pp[min(ph-1,int(v*ph)),min(pw-1,int(u*pw))]; n+=1
    return n
if __name__=='__main__':
    sys.path.insert(0,'/tmp/w/s'); import fardc_textures as ft
