# Silhouettes des véhicules du jeu, vues de côté, même rendu que les armes
import sys; sys.path.insert(0,'/home/user/tobosana-te/PSP/outils')
import numpy as np, mkm
from PIL import Image
from multiprocessing import Pool
def dessiner(a):
    nom,fic,LARG=a; M=mkm.lire('/home/user/tobosana-te/PSP/data/%s.mkm'%fic); S=2; tri=[]; 
    for p in M['parts']:
        P=mkm.pose(M,p,0,0) if M['clips'] else p['s']['p']; I=p['i'].reshape(-1,3); T=M['tex'][p['tex']] if p['tex']>=0 else None
        if T is None: tx=np.full((4,4),.6)
        else:
            w,lv,cl=T; c=np.stack([(cl>>s)&255 for s in(0,8,16)],1).astype(float)/255; tx=(c@[.3,.59,.11])[lv[0]]
        for t in I: tri.append((P[t],p['s']['uv'][t],tx))
    A=np.concatenate([t[0] for t in tri]); z0,z1,y0,y1=A[:,2].min(),A[:,2].max(),A[:,1].min(),A[:,1].max(); e=LARG*S/(z1-z0); W=LARG*S+4*S; Hh=int(np.ceil((y1-y0)*e/S)+4)*S
    im=np.zeros((Hh,W)); z=np.full(im.shape,-1e9); cv=np.zeros_like(im)
    for P,U,tx in tri:
        q=np.c_[(P[:,2]-z0)*e+2*S,(y1-P[:,1])*e+2*S]; prof=-P[:,0]   # vu du côté gauche : l'avant est à droite
        x0,yy0=np.floor(q.min(0)).astype(int); x1,yy1=np.ceil(q.max(0)).astype(int)+1; x0,yy0=max(x0,0),max(yy0,0); x1,yy1=min(x1,W),min(yy1,Hh)
        if x1<=x0 or yy1<=yy0: continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(yy0,yy1)+.5); dd=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1])
        if abs(dd)<1e-9: continue
        b=((X-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(Y-q[0,1]))/dd; c=((q[1,0]-q[0,0])*(Y-q[0,1])-(X-q[0,0])*(q[1,1]-q[0,1]))/dd; a_=1-b-c
        ok=(a_>=-.01)&(b>=-.01)&(c>=-.01); zz=a_*prof[0]+b*prof[1]+c*prof[2]; m=ok&(zz>z[yy0:yy1,x0:x1])
        if not m.any(): continue
        n=np.cross(P[1]-P[0],P[2]-P[0]); n=n/(np.linalg.norm(n)+1e-12); uu=a_[...,None]*U[0]+b[...,None]*U[1]+c[...,None]*U[2]
        ix=np.clip((uu[...,0]%1*tx.shape[1]).astype(int),0,tx.shape[1]-1); iy=np.clip((uu[...,1]%1*tx.shape[0]).astype(int),0,tx.shape[0]-1)
        g=tx[iy,ix]**.6*(.6+.34*abs(n[0])+.2*abs(n[1])); z[yy0:yy1,x0:x1][m]=zz[m]; im[yy0:yy1,x0:x1][m]=g[m]; cv[yy0:yy1,x0:x1][m]=1
    v=im[cv>0]; lo,hi=np.percentile(v,(5,96)); im=np.clip((im-lo)/(hi-lo),0,1)*.50+.50; r=lambda k:k.reshape(Hh//S,S,W//S,S).mean((1,3)); al=r(cv); g=np.where(al>0,r(im*cv)/np.maximum(al,1e-6),1)
    o=np.stack([g*250,g*243,g*230,al*255],-1); Image.fromarray(np.clip(o,0,255).astype(np.uint8),'RGBA').save('/tmp/w/hud/assets/a_%s.png'%nom); return nom,W//S,Hh//S
if __name__=='__main__':
    with Pool(4) as p: print(p.map(dessiner,[('camion','camion_fardc2',480),('camion_b','camion_fardc',480),('camion_c','camion_rdc',480),('hilux','hilux_fardc',480),('helico','helico2_fardc',480)]))
