import base64,io,json
from PIL import Image,ImageEnhance
P=[("GOMA","0/37","Immeubles abîmés, boutiques fermées"),("KIVUNDA","1/35","Village de briques, longue rue de terre"),("MABILA","2/33","Maisons en feu autour de l'église"),("MABILA EN RUINES","3/33","Murs brûlés, peu d'abris"),("CAMPS DE DÉPLACÉS","4/29","Tentes et terrain très ouvert"),("PINGA","5/25","Cases de chaume sur la colline, forêt"),("RIVE DU LAC","6/37","Bourg clair, une grande rue au milieu")]
L=["GOMA","KIVUNDA","MABILA","RUINES","CAMPS","PINGA","LAC"]
D=[]
for (n,f,t),c in zip(P,L):
    im=Image.open(f"/tmp/vue/{f}.png").convert("RGB"); print(im.size)
    im=ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.12)).enhance(1.1)
    b=io.BytesIO(); im.resize((960,544),Image.LANCZOS).save(b,"JPEG",quality=88)
    D.append(dict(n=n,c=c,t=t,i="data:image/jpeg;base64,"+base64.b64encode(b.getvalue()).decode()))
open("index.html","w").write(open("modele.html").read().replace("__D__",json.dumps(D,ensure_ascii=False)))
