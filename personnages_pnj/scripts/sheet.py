import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, glob, os, sys
B=[(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(0,9),(9,10),(10,11),(11,12),(10,13),(13,14),(14,15),(10,16),(16,17),(17,18)]
for f in sorted(glob.glob('/tmp/mocap/dump/*.npz')):
    d=np.load(f); P=d['P']; fr=d['fr']; n=len(P)
    step=max(1,n//40); idx=list(range(0,n,step))[:40]
    fig,axs=plt.subplots(4,10,figsize=(20,9))
    for ax,i in zip(axs.flat,idx):
        p=P[i]; c=p[0]
        for a,b in B:
            col='r' if a in (13,14,15) or b in (13,14,15) or a in(1,2,3) or b in (1,2,3) else 'k'
            ax.plot([p[a,0]-c[0],p[b,0]-c[0]],[p[a,2],p[b,2]],col,lw=1.5)   # vue de face (x,z)
            ax.plot([p[a,1]-c[1]+14,p[b,1]-c[1]+14],[p[a,2],p[b,2]],col,lw=0.8,alpha=0.6)  # vue de côté (y,z) décalée
        ax.set_xlim(-12,26); ax.set_ylim(-1,28); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(str(fr[i]),fontsize=8)
    for ax in list(axs.flat)[len(idx):]: ax.axis('off')
    fig.suptitle(os.path.basename(f)); fig.tight_layout(); fig.savefig('/tmp/mocap/sheets/'+os.path.basename(f)[:-4]+'.png',dpi=55); plt.close(fig)
print('ok')
