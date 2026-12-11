import sys,glob,os
import numpy as np
from PIL import Image
res=[]
for f in sorted(glob.glob(sys.argv[1]+'/*.png')):
    a=np.asarray(Image.open(f).convert('RGB')).astype(int)
    m=(a[...,0]>200)&(a[...,1]<70)&(a[...,2]>200)
    res.append((int(m.sum()),os.path.basename(f)))
bad=[r for r in res if r[0]>int(sys.argv[2] if len(sys.argv)>2 else 40)]
print(len(res),'images,',len(bad),'avec magenta')
for n,f in sorted(bad,reverse=True)[:int(sys.argv[3]) if len(sys.argv)>3 else 40]: print(n,f)
