"""mkm.py : lit et écrit les personnages MKM3 du jeu PSP (format décrit dans glb_vers_psp.py)."""
import struct,numpy as np
DV=np.dtype([('w','u1',8),('uv','<f4',2),('c','<u4'),('n','<f4',3),('p','<f4',3)])
def lire(f):
    b=open(f,'rb').read(); assert b[:4]==b'MKM3'; np_,no,nc,nt=struct.unpack('<4I',b[4:20]); o=20; T=[];Pa=[];C=[]
    for i in range(nt):
        w,h,nv,_=struct.unpack('<4H',b[o:o+8]); o0=o; o+=8; cl=np.frombuffer(b,'<u4',256,o); o+=1024; lv=[]
        for l in range(nv): t=w>>l; lv.append(np.frombuffer(b,'u1',t*t,o).reshape(t,t)); o+=t*t
        T.append((w,lv,cl))
    for i in range(np_):
        os_=list(b[o:o+8]); nb,ns,ni=struct.unpack('<3H',b[o+8:o+14]); tex,=struct.unpack('<h',b[o+14:o+16]); o+=16
        s=np.frombuffer(b,DV,ns,o).copy(); o+=ns*DV.itemsize; ix=np.frombuffer(b,'<u2',ni,o).copy(); o+=2*(ni+ni%2)
        Pa.append(dict(os=os_[:nb&255],arme=nb>>8,tex=tex,s=s,i=ix))
    for i in range(nc):
        nom=b[o:o+16].rstrip(b'\0').decode(); nb,ips,bo,_=struct.unpack('<4H',b[o+16:o+24]); o+=24; m=np.frombuffer(b,'<f4',nb*no*12,o).reshape(nb,no,3,4); o+=nb*no*48; C.append((nom,nb,ips,bo,m))
    assert o==len(b),(o,len(b)); return dict(no=no,tex=T,parts=Pa,clips=C)
def ecrire(f,M):
    with open(f,'wb') as o:
        o.write(b'MKM3'+struct.pack('<4I',len(M['parts']),M['no'],len(M['clips']),len(M['tex'])))
        for w,lv,cl in M['tex']:
            o.write(struct.pack('<4H',w,w,len(lv),0)+np.asarray(cl,'<u4').tobytes()); [o.write(l.astype('u1').tobytes()) for l in lv]
        for p in M['parts']:
            o.write(struct.pack('<8B3Hh',*(p['os']+[0]*(8-len(p['os']))),len(p['os'])|p['arme']<<8,len(p['s']),len(p['i']),p['tex'])); o.write(p['s'].tobytes()); o.write(np.asarray(p['i'],'<u2').tobytes())
            if len(p['i'])%2: o.write(b'\0\0')
        for nom,nb,ips,bo,m in M['clips']: o.write(nom.encode()[:15].ljust(16,b'\0')+struct.pack('<4H',nb,ips,bo,0)+m.tobytes())
def pose(M,p,clip,im):
    m=M['clips'][clip][4][im]; h=np.c_[p['s']['p'],np.ones(len(p['s']))]; r=np.zeros((len(h),3))
    for k,o in enumerate(p['os']): r+=(p['s']['w'][:,k:k+1]/128.)*(h@m[o].T)
    return r
