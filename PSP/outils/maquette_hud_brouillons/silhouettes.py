# Silhouettes nettes des armes (même méthode que PSP/prairie/outils/persos/icones_armes.py, 8 fois plus grandes), pour la maquette
import numpy as np, sys
from PIL import Image
from multiprocessing import Pool
D='/tmp/w/armes_src/armes_et_tenue_m23/psp/'; AXE=np.array([0,.287,.958]); FIL=np.array([0,.958,-.287]); L,H,K,S=84,41,8,2
def dessiner(nom):
    lame=nom in('machette','panga','serpe','combat','m9','boucher')
    q=np.load(D+'arme_%s.npz'%nom); P,F,U=q['P'],q['F'],q['U']; tx=np.asarray(Image.open(D+'arme_%s.png'%nom).convert('L'),float)/255
    p=np.c_[P@AXE,P@FIL] if lame else np.c_[P[:,1],-P[:,2]]; prof=P[:,0]
    a,b=p.min(0),p.max(0); d=b-a; e=min((L-2)/d[0],(H-2)/d[1]); T=K*S
    larg,haut=int(np.ceil((d[0]*e+2)))*T,int(np.ceil((d[1]*e+2)))*T
    p=((p-(a+b)/2)*e*T+[larg/2,haut/2]); im=np.zeros((haut,larg)); z=np.full(im.shape,-1e9); couv=np.zeros_like(im)
    for t,u in zip(F,U):
        q=p[t]; x0,y0=np.floor(q.min(0)).astype(int); x1,y1=np.ceil(q.max(0)).astype(int)+1; x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,larg),min(y1,haut)
        if x1<=x0 or y1<=y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); dd=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1])
        if abs(dd)<1e-9: continue
        bb=((X-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(Y-q[0,1]))/dd; cc=((q[1,0]-q[0,0])*(Y-q[0,1])-(X-q[0,0])*(q[1,1]-q[0,1]))/dd; aa=1-bb-cc
        ok=(aa>=-.01)&(bb>=-.01)&(cc>=-.01); zz=aa*prof[t[0]]+bb*prof[t[1]]+cc*prof[t[2]]; m=ok&(zz>z[y0:y1,x0:x1])
        if not m.any(): continue
        n=np.cross(P[t[1]]-P[t[0]],P[t[2]]-P[t[0]]); n=n/(np.linalg.norm(n)+1e-12); hh=-(n@FIL) if lame else n[2]
        uu=aa[...,None]*u[0]+bb[...,None]*u[1]+cc[...,None]*u[2]; ix=np.clip((uu[...,0]%1*tx.shape[1]).astype(int),0,tx.shape[1]-1); iy=np.clip(((1-uu[...,1])%1*tx.shape[0]).astype(int),0,tx.shape[0]-1)
        g=tx[iy,ix]**.55*(.62+.30*abs(n[0])+.22*hh); z[y0:y1,x0:x1][m]=zz[m]; im[y0:y1,x0:x1][m]=g[m]; couv[y0:y1,x0:x1][m]=1
    v=im[couv>0]; lo,hi=np.percentile(v,(4,97)); im=np.clip((im-lo)/(hi-lo),0,1)*.42+.58
    r=lambda k:k.reshape(haut//S,S,larg//S,S).mean((1,3)); al=r(couv); g=np.where(al>0,r(im*couv)/np.maximum(al,1e-6),1)
    c=np.stack([g*250,g*243,g*230,al*255],-1); Image.fromarray(np.clip(c,0,255).astype(np.uint8),'RGBA').save('/tmp/w/hud/assets/a_%s.png'%nom); return nom,larg//S,haut//S
if __name__=='__main__':
    with Pool(4) as p: print(p.map(dessiner,'ak svd vss pompe scorpion pistolet machette pkp m4 g3 combat panga'.split()))
