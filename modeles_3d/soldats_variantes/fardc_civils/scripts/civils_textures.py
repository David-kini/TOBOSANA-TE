# Textures civiles pour les combattants civils de 2012 (atlas UV du soldat, 1024).
import numpy as np
from PIL import Image, ImageFilter
N=1024; OUT='/tmp/w/fardc/'
rng=np.random.default_rng(3)
def grain(img,amt=0.06,seed=0):
    r=np.random.default_rng(seed)
    g=r.standard_normal((N,N))*amt
    y=np.arange(N); weave=(np.sin(y[:,None]*np.pi*0.9)*np.sin(y[None,:]*np.pi*0.9))*5
    return np.clip(img*(1+g[...,None])+weave[...,None],0,255)
def save(n,img,blur=0.6,sat=0.72,val=0.88):
    g=img.mean(2,keepdims=True); img=np.clip((g+(img-g)*sat)*val,0,255)
    Image.fromarray(img.astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)).save(OUT+n,quality=90)
def uni(c,seed): 
    img=np.zeros((N,N,3)); img[:]=c; return grain(img,0.05,seed)
def carreaux(c1,c2,c3,pas,seed):
    y=np.arange(N); a=((y//pas)%2)[:,None]; b=((y//pas)%2)[None,:]
    img=np.zeros((N,N,3)); img[:]=c1
    img[(a==1)&(b==0)]=c2; img[(a==0)&(b==1)]=c2; img[(a==1)&(b==1)]=c3
    # fines lignes
    fl=((y%pas)==pas//2); img[fl,:]=img[fl,:]*0.7+np.array(c3)*0.3; img[:,fl]=img[:,fl]*0.7+np.array(c3)*0.3
    return grain(img,0.05,seed)
def tuile(path,n,teinte=(1,1,1)):
    t=Image.open(path).convert('RGB'); s=N//n; t=t.resize((s,s))
    img=np.zeros((N,N,3))
    a=np.asarray(t).astype(float)*np.array(teinte)
    for i in range(n):
        for j in range(n): img[i*s:(i+1)*s,j*s:(j+1)*s]=a
    return img
save('civil_carreaux_bleu.jpg',carreaux((70,95,150),(40,60,110),(25,35,70),22,1))
save('civil_carreaux_rouge.jpg',carreaux((150,40,35),(90,25,25),(30,20,20),26,2))
save('civil_chemise_blanche.jpg',uni((200,196,182),3)*np.array([1,1,1]))
save('civil_chemise_noire.jpg',uni((34,33,32),4))
save('civil_chemise_kaki.jpg',uni((140,124,88),5))
save('civil_tshirt_jaune.jpg',uni((176,146,70),6))
T='/mnt/project-files/personnages_pnj/scripts/textures/'
save('civil_wax_vert.jpg',tuile(T+'wax_vert.jpg',5),0.4,0.6,0.8)
save('civil_jean.jpg',tuile(T+'jean.jpg',6,(0.75,0.8,0.9)),0.3,0.6,0.8)
save('civil_pantalon_kaki.jpg',uni((120,104,72),7))
save('civil_pantalon_noir.jpg',uni((30,30,32),8))
