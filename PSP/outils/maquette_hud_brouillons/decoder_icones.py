import struct, numpy as np, sys
from PIL import Image
def lire_t8(chemin, off=0):
    d=open(chemin,'rb').read()
    l,h,n,fmt=struct.unpack_from('<4H',d,off); p=off+16
    clut=np.frombuffer(d,'<u4',256,p); p+=1024
    a=np.frombuffer(d,np.uint8,l*h,p).reshape(h//8,l//16,8,16).transpose(0,2,1,3).reshape(h,l)
    c=clut[a]; out=np.stack([c&255,c>>8&255,c>>16&255,c>>24&255],-1).astype(np.uint8)
    return Image.fromarray(out,'RGBA'),(l,h,n,fmt)
if __name__=='__main__':
    im,i=lire_t8(sys.argv[1]); print(i); im.save(sys.argv[2])
