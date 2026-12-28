# Supprime du rendu les faces du corps entièrement dans les bottes (pieds/chevilles), pour toutes les versions.
import sys;sys.path.insert(0,'/tmp/w/s')
import numpy as np
from glbedit import GLB, displayed
g=GLB(sys.argv[1]); R=displayed(g,'Rangers'); top=R[:,1].max()
p=g.prim('Humain'); H=displayed(g,'Humain'); I=g.acc(p['indices']).reshape(-1,3)
cut=top-0.035
keep=~(H[I][:,:,1].mean(1)<cut)
print('haut bottes %.3f, faces retirées %d / %d'%(top,(~keep).sum(),len(I)))
g.set_indices(p,I[keep].ravel()); g.save(sys.argv[2])
