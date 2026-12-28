# Visages variés : chaque PNJ reçoit une combinaison tirée (graine = son nom) des formes de tête, nez, bouche, yeux, oreilles.
# v5 : amplitude plus forte, mais plafond par morph (les morphs « nez pincé », « yeux bridés », « oreilles pointues »
# deviennent caricaturaux au-delà de ~0,4 : on les limite, on laisse la forme de la tête et du nez varier davantage).
import random, hashlib
GROUPS=[('Head-Wide','Head-InWide'),('Head-Type','Head-InType'),('Nouse-Big','Nouse-Small'),('Nouse-Type','Nouse-InType'),
        ('Mouth_Big','Mouth_Small'),('Mouth_Type','Mouth_InType'),('Eyes-Big','Eyes-Small'),('Eyes-Type','Eyes-InType'),
        ('Ears-Big','Ears-Small'),('Ears-Type','Ears-InType')]
CAP={'Head-Wide':1.0,'Head-InWide':0.9,'Head-Type':1.0,'Head-InType':1.0,'Nouse-Big':0.8,'Nouse-Small':0.35,
     'Nouse-Type':0.6,'Nouse-InType':0.6,'Mouth_Big':0.55,'Mouth_Small':0.5,'Mouth_Type':0.6,'Mouth_InType':0.6,
     'Eyes-Big':0.45,'Eyes-Small':0.5,'Eyes-Type':0.35,'Eyes-InType':0.4,'Ears-Big':0.4,'Ears-Small':0.6,'Ears-Type':0.25,'Ears-InType':0.5}
def face(name,base,force=0.75,lo=0.15,keep_hand=True,cap=False):
    r=random.Random(int(hashlib.md5(name.encode()).hexdigest()[:8],16))
    w=dict(base)
    for a,b in GROUPS:
        if keep_hand and any(k in base for k in (a,b)): continue   # choix fait à la main dans la fiche : on le garde
        k=a if r.random()<0.5 else b
        if any(x in base for x in (a,b)): k=a if base.get(a,0)>=base.get(b,0) else b   # garde le côté choisi à la main
        v=r.uniform(lo,force)*(CAP[k] if cap else 1.0)
        w[k]=round(max(w.get(k,0.0),v),2)
    return w
