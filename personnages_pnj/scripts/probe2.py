import sys; sys.path.insert(0,'/tmp/pnj/s')
import npc, numpy as np, characters
cfg,f=characters.CHARS['merdi']; C=npc.body(cfg)
hv=np.where(C.headonly)[0]; CO=C.CO
i=hv[np.argmin(CO[hv,1])]; print('NEZ',CO[i], 'HZ',C.HZ,'Hh',C.Hh,'top',CO[hv,2].max(),'chin?',CO[hv,2].min())
# profil frontal : y min par tranche z le long de x~0
for zz in np.arange(CO[i,2]-0.10,CO[i,2]+0.10,0.01):
    s=CO[(np.abs(CO[:,0])<0.006)&(np.abs(CO[:,2]-zz)<0.005)&C.head]
    if len(s): print(round(zz-CO[i,2],3), round(s[:,1].min()-CO[i,1],4))
