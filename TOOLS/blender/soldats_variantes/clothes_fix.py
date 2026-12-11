# Treillis moins moulant (drapé) + corps caché sous le tissu, sans toucher aux animations.
# 1) on repère les triangles du corps couverts par le vêtement d'origine -> supprimés de l'index (plus de peau qui traverse)
# 2) on lisse fortement veste et pantalon (les muscles ne se voient plus à travers le tissu) ;
#    le tissu peut rentrer de 4,5 cm SAUF là où il reste du corps visible à moins de 4 cm (col, poignets, chevilles)
# 3) les morphs (Male, Muscle, Heavy...) sont lissés de la même manière : delta = S(base+delta) - S(base)
import sys; sys.path.insert(0,'/tmp/w/s')
from glbedit import *
from collections import Counter
src,dst=sys.argv[1:3]
g=GLB(src)

def mesh_weights(node):
    n=[n for n in g.js['nodes'] if n.get('name')==node][0]
    return np.array(g.js['meshes'][n['mesh']].get('weights',[]))

def shown(name):
    pr=g.prim(name); P=g.acc(pr['attributes']['POSITION']).astype(np.float64)
    for k,wk in enumerate(mesh_weights(name)):
        if wk: P=P+wk*g.acc(pr['targets'][k]['POSITION'])
    return P

class Grid:
    def __init__(s,P,cell=0.03):
        s.P=P; s.cell=cell; s.k={}
        for i,c in enumerate(np.floor(P/cell).astype(int)): s.k.setdefault(tuple(c),[]).append(i)
    def nearest(s,p):
        c=np.floor(p/s.cell).astype(int); best=-1; bd=1e9
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                for dz in (-1,0,1):
                    for j in s.k.get((c[0]+dx,c[1]+dy,c[2]+dz),()):
                        d=np.sum((s.P[j]-p)**2)
                        if d<bd: bd=d; best=j
        return best,bd

CLOTHES=('Veste','Pantalon')
HIDERS=('Veste','Pantalon','Rangers')
# --- 1) corps couvert
geo={}
for name in HIDERS:
    pr=g.prim(name); I=g.acc(pr['indices']).reshape(-1,3)
    P=g.acc(pr['attributes']['POSITION']).astype(np.float64)
    _,inv=weld(P)
    S=shown(name); U=np.zeros((inv.max()+1,3)); np.add.at(U,inv,S); U/=np.bincount(inv)[:,None]
    geo[name]=(pr,I,inv,inv[I],U)
def border_rings(TU,n,rings):
    ec=Counter()
    for a_,b_,c_ in TU:
        for e in ((a_,b_),(b_,c_),(c_,a_)): ec[tuple(sorted(e))]+=1
    b=np.zeros(n,bool)
    for (a_,b_),k in ec.items():
        if k==1: b[a_]=b[b_]=True
    NBc,valid,deg=neighbors(TU,n)
    for r in range(rings): b=b|(b[NBc]&valid).any(1)
    return b
CP=np.concatenate([geo[n][4] for n in HIDERS]); CN=np.concatenate([normals(geo[n][4],geo[n][3]) for n in HIDERS])
CB=np.concatenate([border_rings(geo[n][3],len(geo[n][4]),4) for n in HIDERS])
cg=Grid(CP)
prb=g.prim('Humain'); PB=shown('Humain'); IB=g.acc(prb['indices']).reshape(-1,3)
inside=np.zeros(len(PB),bool)
for i,p in enumerate(PB):
    j,bd=cg.nearest(p)
    if j>=0: inside[i]=(not CB[j]) and (bd<0.03**2 or np.dot(CP[j]-p,CN[j])>0)
inside&=((PB[:,1]<1.38)|(np.abs(PB[:,0])>0.09))
keep=~inside[IB].all(1)
print('triangles corps',len(IB),'cachés',(~keep).sum())
g.set_indices(prb,IB[keep].ravel())
# trapèzes / haut du dos : la peau gardée au-dessus du col est rentrée vers le cou (elle ne bombe plus hors de la veste)
PBase=g.acc(prb['attributes']['POSITION']).astype(np.float64)
t=np.clip((PB[:,1]-1.34)/0.06,0,1)*np.clip((1.52-PB[:,1])/0.05,0,1)*(PB[:,2]<0.03)*np.clip((np.abs(PB[:,0])-0.03)/0.04,0,1)
PBase[:,0]-=PB[:,0]*0.22*t
PBase[:,2]+=(0.0-PB[:,2])*0.30*t
PBase[:,1]-=0.012*t
g.write(prb['attributes']['POSITION'],PBase.astype(np.float32))
print('trapèzes rentrés',int((t>0.1).sum()))
band=np.zeros(len(PB),bool)
kept_v=np.where(~inside & ~band)[0]; bg=Grid(PB[kept_v])   # la bande t-shirt de la taille ne bloque pas le drapé

# --- 2) drapé
def smooth(U,TU,NBc,valid,deg,w,lb):
    U0=U.copy(); N0=normals(U0,TU)
    for cyc in range(30):
        for it in range(6):
            L=(U[NBc]*valid[...,None]).sum(1)/deg-U; U=U+0.6*L*w
        d=((U-U0)*N0).sum(1,keepdims=True)
        U=U+N0*np.maximum(0.0,lb-d)*w
    return U+normals(U,TU)*0.008*w

for name,infl in (('Veste',0.014),('Pantalon',0.016)):
    pr,I,inv,TU,Ushown=geo[name]
    P=g.acc(pr['attributes']['POSITION']).astype(np.float64)
    U0=np.zeros_like(Ushown); np.add.at(U0,inv,P); U0/=np.bincount(inv)[:,None]
    NBc,valid,deg=neighbors(TU,len(U0))
    ec=Counter()
    for a_,b_,c_ in TU:
        for e in ((a_,b_),(b_,c_),(c_,a_)): ec[tuple(sorted(e))]+=1
    border=np.zeros(len(U0),bool)
    for (a_,b_),k in ec.items():
        if k==1: border[a_]=border[b_]=True
    # poids progressif depuis le bord (col, ourlet, poignets) : l'ourlet ne se relève plus
    w=np.where(border,0.1,1.0)
    ring=border.copy()
    for r,val in enumerate((0.2,0.35,0.5,0.65,0.8)):
        nxt=(ring[NBc]&valid).any(1)&~ring
        w=np.where(nxt,np.minimum(w,val),w); ring=ring|nxt
    w=w[:,None]
    lb=np.full((len(U0),1),infl-0.045)
    for i,p in enumerate(Ushown):
        j,bd=bg.nearest(p)
        if j>=0 and bd<0.035**2: lb[i]=infl-0.004
    SB=smooth(U0,TU,NBc,valid,deg,w,lb)
    def raise_collar(X):
        # col de la veste remonté au dos et sur les épaules (sinon le haut du dos/t-shirt se voit quand les bras visent)
        if name!='Veste': return X
        X=X.copy()
        f=np.zeros(len(X))
        ring=border.copy(); val=1.0
        for r in range(6):
            f=np.where(ring&(f==0),val,f); val*=0.72
            ring=ring|((ring[NBc]&valid).any(1))
        m=(Ushown[:,1]>1.30)&(Ushown[:,2]<0.05)&(np.abs(Ushown[:,0])<0.2)
        k=f*m
        X[:,1]+=(0.04+0.025*(np.abs(Ushown[:,0])<0.09))*k
        X[:,0]*=1-0.18*k
        X[:,2]=X[:,2]+(-0.01-X[:,2])*0.25*k
        return X
    SB=raise_collar(SB)
    g.write(pr['attributes']['POSITION'],SB[inv].astype(np.float32))
    g.write(pr['attributes']['NORMAL'],normals(SB,TU)[inv].astype(np.float32))
    for k,t in enumerate(pr.get('targets',[])):
        D=g.acc(t['POSITION']).astype(np.float64)
        Dw=np.zeros_like(U0); np.add.at(Dw,inv,D); Dw/=np.bincount(inv)[:,None]
        if np.abs(Dw).max()<1e-6: continue
        SK=raise_collar(smooth(U0+Dw,TU,NBc,valid,deg,w,lb))
        g.write(t['POSITION'],(SK-SB)[inv].astype(np.float32))
        if 'NORMAL' in t: g.write(t['NORMAL'],(normals(SK,TU)-normals(SB,TU))[inv].astype(np.float32))
    print(name,len(U0),'bords',border.sum(),'près du corps visible',int((lb>infl-0.01).sum()))
g.save(dst); print('ok')
