# Visages variés : chaque PNJ reçoit une combinaison tirée (graine = son nom) des formes de tête, nez, bouche, yeux, oreilles.
import random, hashlib
GROUPS=[('Head-Wide','Head-InWide'),('Head-Type','Head-InType'),('Nouse-Big','Nouse-Small'),('Nouse-Type','Nouse-InType'),
        ('Mouth_Big','Mouth_Small'),('Mouth_Type','Mouth_InType'),('Eyes-Big','Eyes-Small'),('Eyes-Type','Eyes-InType'),
        ('Ears-Big','Ears-Small'),('Ears-Type','Ears-InType')]
def face(name,base,force=0.75,lo=0.15,keep_hand=True):
    r=random.Random(int(hashlib.md5(name.encode()).hexdigest()[:8],16))
    w=dict(base)
    for a,b in GROUPS:
        if keep_hand and any(k in base for k in (a,b)): continue   # choix fait à la main dans la fiche : on le garde
        k=a if r.random()<0.5 else b
        w[k]=round(max(w.get(k,0.0),r.uniform(lo,force)),2)
    return w
