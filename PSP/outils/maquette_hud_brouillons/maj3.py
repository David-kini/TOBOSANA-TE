# -*- coding: utf-8 -*-
import re
p='/tmp/w/hud/hud.py'; s=open(p,encoding='utf-8').read()
a="mots=texte.split(' ') if isinstance(texte,str) else None; lignes=[]"
assert a in s
s=s.replace(a,"""phr=re.sub(r' ([!?:;])','\\u00a0\\\\1',texte); mots=phr.split(' '); lignes=[]
        ph=re.findall(r'[^.!?…]+(?:\\.{3}|[.!?…])+\\s*',phr)   # deux phrases courtes : une par ligne
        if len(ph)==2 and mes((qui+' ' if qui else '')+phr,T)>larg and all(mes(q.strip(),T)+(mes(qui,T)+3 if not k and qui else 0)<=larg for k,q in enumerate(ph)): lignes=[q.strip() for q in ph]; mots=None""")
s=s.replace("        if mots is None: lignes=list(texte)\n        else:","        if mots is not None:")
s=s.replace("import math\n","import math, re\n",1)
s=s.replace("s.txt(x-12,yy,'PORTE '+NOMS[g],10,col,'end',ls=.4); s.txt(x-12,yy+15.5,t,16,CREME,'end','osw',600)","s.txt(x-12,yy,'PORTE '+NOMS[g],10,CREME,'end',ls=.4); s.txt(x-12,yy+16.5,t,17,col,'end','osw',600)")
open(p,'w',encoding='utf-8').write(s)
q='/tmp/w/hud/scenes.py'; t=open(q,encoding='utf-8').read(); t=t.replace("('machette','Machette','lame')","('machette','Machette','')"); open(q,'w',encoding='utf-8').write(t)
