# -*- coding: utf-8 -*-
p='/tmp/w/hud/hud.py'; s=open(p,encoding='utf-8').read()
def rem(a,b,n=1):
    global s
    assert s.count(a)>=1,(a[:80],s.count(a)); s=s.replace(a,b)
def bloc(debut,fin,neuf):
    global s
    i=s.index(debut); j=s.index(fin,i+5); s=s[:i]+neuf+s[j:]

# compteur de M23 : écart mesuré
bloc("    def bataille(","    def radar(",'''    def bataille(s,m23,vague=None,habitants=None,x=468,y=9,op=1,libelle='M23'):
        n=str(m23); w=mes(n,22,'osw',700); s.groupe(op)
        s.txt(x,y+18.2,n,22,CREME,'end','osw',700); s.losange(x-w-10,y+10,5.2); s.txt(x-w-19.5,y+14.2,libelle,12.5,CREME,'end',ls=.4)
        yy=y+26.5
        if vague:
            a,b=vague; pas=13
            for i in range(b): s.para(x-2-(b-i)*pas+pas-10.6,yy,9.8,4.4,CREME if i<a else NOIR,.95 if i<a else .5,NOIR,1.2,.4)
            s.txt(x-b*pas-5,yy+5.8,'VAGUE',10,CREME,'end',ls=.6,op=.95); yy+=10.5
        if habitants:
            v,t=habitants
            for i in range(t): s.personne(x-5-(t-1-i)*12.2,yy,11.5,CREME if i<v else ROUGE,1,i>=v)
            s.txt(x-t*12.2-4,yy+9.4,'HABITANTS',10,CREME,'end',ls=.6,op=.95)
        s.fin()
''')
# radar : l'étoile passe dessous, les ennemis dessus
rem("        for p in civils: u,v,_=pt(p); s.rond(u,v,1.6,CREME,1,NOIR,.8,.6)","        if but: u,v,_=pt(but); s.etoile(u,v,4.8)\n        for p in civils: u,v,_=pt(p); s.rond(u,v,1.6,CREME,1,NOIR,.8,.6)")
rem("        if but: u,v,_=pt(but); s.etoile(u,v,4.8)\n        s.poly([(x,y-5)","        s.poly([(x,y-5)")
rem("s.txt(x+math.sin(b)*R,y-math.cos(b)*R+3,'N',8.5,","s.txt(x+math.sin(b)*R,y-math.cos(b)*R+3.1,'N',8.8,")
# objectif : troisième ligne aérée
bloc("    def objectif(","    def bataille(",'''    def objectif(s,t,faits=None,total=3,x=12,y=38,op=1,plus=None,picto=None):
        s.groupe(op); s.etoile(x+4.9,y-4.2,5.4); s.txt(x+15,y,t,12.5,OR); X=x+15; yy=y+7.2
        if faits is not None:
            for i in range(total): s.para(X+i*13,yy,9.8,4.4,OR if i<faits else NOIR,1 if i<faits else .5,NOIR,1.2,.4)
            X+=total*13+6
        if plus:
            if picto=='maison': s.maison(X,yy-2.2,8.6); X+=12.5
            s.txt(X,yy+5.8,plus,10,CREME)
        s.fin()
''')
# le vrai camion du jeu
bloc("    def vehicule(","    def quartiers(",'''    def vehicule(s,vitesse,pv,x=468,y=262,nom='CAMION',img='camion_c',ratio=186/484,larg=70):
        \'\'\'au volant, le véhicule prend la place de l'arme\'\'\'
        c=vie_couleur(pv); s.ombre(x-46,y-22,104,42,.42); hh=larg*ratio; s.image(img,x-larg,y-22.5-hh,larg,hh); X=x-larg-7; t='km/h'; s.txt(X,y-24,t,12.5,CREME,'end',op=.9); s.txt(X-mes(t,12.5)-4,y-24,str(vitesse),29,CREME,'end','osw',700)
        W=126; pas=W/10
        for i in range(10):
            plein=max(0,min(1,(pv-i*10)/10)); s.para(x-W-3+i*pas,y-17,pas-1.8,5.4,NOIR,.5,NOIR,1.4,.35)
            if plein: s.para(x-W-3+i*pas,y-17,(pas-1.8)*plein,5.4,c)
        s.txt(x,y+.5,nom,11,CREME,'end',op=.95); s.txt(x-W-1,y+.5,str(pv),13,c if pv<=25 else CREME,police='osw',gras=600)
''')
# drapeau : vrai dessin, puis penché
bloc("    def drapeau(","    # --- les quatre coins",'''    def drapeau(s,x,y,w,h):   # le drapeau de la RDC, penché comme le reste ; (x,y) = coin haut gauche du cadre
        d=h*BIAIS; i=s.uid('d'); s.defs.append('<clipPath id="%s"><rect width="%s" height="%s"/></clipPath>'%(i,f(w),f(h))); L=math.hypot(w,h); nx,ny=h/L,w/L
        s.poly([(x+d,y),(x+w+d,y),(x+w,y+h),(x,y+h)],NOIR,.6,NOIR,1.8,.6)
        s.add('<g transform="matrix(1 0 %s 1 %s %s)"><g clip-path="url(#%s)"><rect width="%s" height="%s" fill="#1788e0"/>'%(f(-BIAIS),f(x+d),f(y),i,f(w),f(h)))
        for t,c in((h*.215,OR),(h*.135,'#d9232b')): s.poly([(-w*.2-nx*t,h*1.2-ny*t),(w*1.2-nx*t,-h*.2-ny*t),(w*1.2+nx*t,-h*.2+ny*t),(-w*.2+nx*t,h*1.2+ny*t)],c)
        s.add('</g></g>'); s.etoile(x+d+w*.215-h*.3*BIAIS,y+h*.31,h*.225,OR,1,None)
''')
# avis : à la place de l'objectif, en haut à gauche ; il rétrécit ensuite et devient la ligne d'objectif
bloc("    def avis(","    def etape(",'''    def avis(s,titre,texte,x=12,y=30,c=OR,op=1):
        t=max(mes(titre,10,ls=1.2),mes(texte,14)); h=29; w=t+34; i=s.uid('v'); s.groupe(op)
        s.defs.append('<linearGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity=".78"/><stop offset=".7" stop-color="#0b0907" stop-opacity=".62"/><stop offset="1" stop-color="#0b0907" stop-opacity="0"/></linearGradient>'%i)
        s.para(x+38,y,w,h,'url(#%s)'%i); s.drapeau(x,y,38,h); s.txt(x+61,y+10.8,titre,10,c,ls=1.2); s.txt(x+60,y+24.8,texte,14,CREME); s.fin()
''')
rem("def etape(s,texte,x=240,y=50,op=1):   # petite ligne : point de contrôle enregistré\n        w=mes(texte,11)+16; s.groupe(op); s.ombre(x,y-3.5,w*.75,13,.5); s.para(x-w/2,y-7.6,6.4,6.4,OR,1,NOIR,1.2,.45); s.txt(x-w/2+14,y,texte,11,CREME); s.fin()",
 "def etape(s,texte,x=12,y=72,op=1):   # petite ligne : point de contrôle enregistré\n        w=mes(texte,10)+20; s.groupe(op); s.ombre(x+w/2,y-3.5,w*.8,13,.5); s.para(x+15,y-6.4,9.8,4.4,OR,1,NOIR,1.2,.45); s.txt(x+31,y,texte,10,CREME); s.fin()")
# portes : plan du camp, chronomètres à côté
bloc("    def portes(","    def forces(",'''    def portes(s,etat,actif=(),moi=(0,0),x=413,y=47,c=46):
        \'\'\'plan du camp, nord en haut ; etat = (nord, est, sud, ouest) sur 100 ; actif = {porte: temps restant} ; (x,y) = coin haut gauche du carré\'\'\'
        s.ombre(x+c/2-14,y+c/2,c*1.7,c*1.05,.46); s.rect(x,y,c,c,NOIR,.38); NOMS=('NORD','EST','SUD','OUEST')
        cote=[((x,y),(x+c,y),(0,-1)),((x+c,y),(x+c,y+c),(1,0)),((x+c,y+c),(x,y+c),(0,1)),((x,y+c),(x,y),(-1,0))]
        for g,(a,b,n) in enumerate(cote):
            e=etat[g]/100; att=g in actif; col=ROUGE if e<=.4 else OR if e<=.7 else VERT; l=5 if att else 3.4
            m=((a[0]+b[0])/2,(a[1]+b[1])/2); u=((b[0]-a[0])/c,(b[1]-a[1])/c); q=c*.5-4.5; q2=q*e
            pt=lambda k:(m[0]+u[0]*k,m[1]+u[1]*k); li=lambda k0,k1:'M%s %s L%s %s'%(f(pt(k0)[0]),f(pt(k0)[1]),f(pt(k1)[0]),f(pt(k1)[1]))
            ex=' style="stroke-linecap:butt"'
            s.chemin(li(-q-1,q+1),'none',1,NOIR,l+2.4,.8,ex); s.chemin(li(-q,q),'none',1,CREME,l*.45,.3,ex); s.chemin(li(-q2,q2),'none',1,col,l,1,ex)
            if att:
                for k in(-1,0,1): s.losange(m[0]+n[0]*8+u[0]*k*8.5,m[1]+n[1]*8+u[1]*k*8.5,2.6)
            else: s.txt(m[0]-n[0]*8.2,m[1]-n[1]*8.2+3.4,'NESO'[g],9.4,CREME,'middle',op=.8)
        px,py=x+c/2+moi[0]*(c/2-8),y+c/2-moi[1]*(c/2-8); s.poly([(px,py-4.6),(px+3.4,py+3.7),(px,py+1.9),(px-3.4,py+3.7)],BLANC,1,NOIR,1.1,.8,' style="paint-order:stroke"')
        for k,(g,t) in enumerate(actif.items() if actif else []):
            yy=y+13+k*27; col=ROUGE if etat[g]<=40 else OR; s.txt(x-12,yy,'PORTE '+NOMS[g],10,col,'end',ls=.4); s.txt(x-12,yy+15.5,t,16,CREME,'end','osw',600)
''')
bloc("    def forces(","    def ruban(",'''    def forces(s,part,x=468,y=37,w=100):   # rapport de forces RDC / M23
        h=6.6; lm=mes('M23',10,ls=.4); X=x-lm-6-w-h*BIAIS; s.txt(X-5,y+6.7,'RDC',10,BLEU,'end',ls=.4); s.txt(x,y+6.7,'M23',10,ROUGE,'end',ls=.4); s.para(X,y,w,h,NOIR,.5,NOIR,1.5,.4); k=w*part
        s.para(X,y,k-1.4,h,BLEU); s.para(X+k+1.4,y,w-k-1.4,h,ROUGE); s.para(X+k-1.1-1.2,y-2.4,2.4,h+4.8,CREME,1,NOIR,1,.6)
''')
bloc("    def ruban(","    def vehicule(",'''    def ruban(s,armes,choix,y=150):
        \'\'\'liste des armes, croix du haut maintenue : le jeu continue derrière\'\'\'
        i=s.uid('b'); s.defs.append('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b0907" stop-opacity="0"/><stop offset=".2" stop-color="#0b0907" stop-opacity=".7"/><stop offset=".8" stop-color="#0b0907" stop-opacity=".7"/><stop offset="1" stop-color="#0b0907" stop-opacity="0"/></linearGradient>'%i)
        s.add('<rect x="0" y="%s" width="480" height="96" fill="url(#%s)"/>'%(f(y-48),i)); n=len(armes); L=126; l=(480-L-8)/(n-1); X=4
        R={'ak':216/672,'svd':136/672,'vss':184/672,'pompe':128/672,'scorpion':328/456,'pistolet':328/472,'machette':96/672,'pkp':168/672}
        for k,(im,nom,mun) in enumerate(armes):
            w=L if k==choix else l
            if k==choix:
                j=s.uid('c'); s.defs.append('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6eee1" stop-opacity=".02"/><stop offset="1" stop-color="#f6eee1" stop-opacity=".2"/></linearGradient>'%j)
                s.para(X-14,y-31,w,61,'url(#%s)'%j); s.para(X-15.6,y+30,w,3.2,OR,1,NOIR,1.2,.45)
                iw=100 if R[im]<.5 else 54; s.image(im,X+w/2-iw/2-1,y-13-iw*R[im]/2,iw,iw*R[im]); s.txt(X+w/2-9,y+14,nom,14,OR,'middle'); s.txt(X+w/2-11,y+25.6,mun,10,CREME,'middle')
            else:
                iw=min(l-6,50) if R[im]<.5 else 24; s.image(im,X+w/2-iw/2,y-3-iw*R[im]/2,iw,iw*R[im],.9); s.txt(X+w/2,y+25.6,mun,10,CREME,'middle',op=.8)
            X+=w
''')
bloc("    def quartiers(","    def joueurs(",'''    def quartiers(s,l,x=468,y=39,cle=()):   # défense d'une ville : cinq quartiers à tenir
        ws=[max(27,mes(nom,9.4)+4) for nom,_ in l]; X=x-sum(ws)-2*(len(l)-1)-2.5
        for k,(nom,t) in enumerate(l):
            w=ws[k]; c=VERT if t>=80 else OR if t>=40 else ROUGE; s.para(X,y,w,5,NOIR,.5,NOIR,1.4,.35); s.para(X,y,w*t/100,5,c); s.txt(X+w/2+1,y+15.4,nom,9.4,c if k in cle else CREME,'middle'); X+=w+2
''')
# dialogues : coupure automatique
bloc("    def dialogue(","    def avis(",'''    def dialogue(s,qui,texte,c=BLEU,x=204,y=259,larg=226,T=12.5):
        mots=texte.split(' ') if isinstance(texte,str) else None; lignes=[]
        if mots is None: lignes=list(texte)
        else:
            # au plus court : on répartit pour équilibrer les lignes
            def couper(L):
                r=[];cur='';deb=mes(qui,T)+3 if qui else 0
                for m in mots:
                    t=(cur+' '+m).strip()
                    if mes(t,T)+(deb if not r else 0)>L and cur: r.append(cur); cur=m
                    else: cur=t
                return r+[cur]
            n=len(couper(larg)); L=larg
            while L>60 and len(couper(L-4))==n: L-=4
            lignes=couper(L)
        n=len(lignes); s.ombre(x,y-4-(n-1)*6.8,150,15+n*9,.62)
        for k,l in enumerate(lignes):
            yy=y-(n-1-k)*13.8
            if k==0 and qui:
                q=qui.replace('&','&amp;'); t=l.replace('&','&amp;')
                s.add('<text x="%s" y="%s" text-anchor="middle" style="font-family:Barlow, sans-serif;font-weight:600;font-size:%spx;paint-order:stroke;stroke:rgba(11,9,7,.62);stroke-width:1.6px;stroke-linejoin:round"><tspan fill="%s">%s</tspan><tspan fill="%s" dx="3">%s</tspan></text>'%(f(x),f(yy),f(T),c,q,CREME,t))
            else: s.txt(x,yy,l,T,CREME,'middle')
''')
open(p,'w',encoding='utf-8').write(s)

q='/tmp/w/hud/scenes.py'; t=open(q,encoding='utf-8').read()
i=t.index("@scene('combat'"); j=t.index("def page(nom")
t=t[:i]+'''@scene('combat','grp/15.0.png','En plein combat','Chaque coin répond à une question.')
def _(h):
    coins(h); h.sante(78,perdu=10); h.objectif('Tiens le carrefour',1,plus='4/9 à l’abri',picto='maison')
    h.bataille(8,vague=(2,3),habitants=(2,3))
    h.radar(cap=180,m23=[(4,9),(-9,12),(6,25),(-34,2)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22),(-17,26)],but=(-5,15),alerte=True)
    h.arme('ak','AK-47',22,120,30,grenades=2,bombes=3)
    h.viseur(9); h.but(150,140,12)
    h.dialogue('Habitante :','Ils reviennent par le marché !',c=CREME)

@scene('calme','v11/38.0.png','Quand c’est calme','Presque tout s’efface, tu vois la ville.')
def _(h):
    h.radar(cap=20,m23=[],amis=[(-12,14)],civils=[(3,16),(-6,20)],but=(1,44),op=.85)
    h.arme('ak','AK-47',30,150,30,op=.62); h.viseur(6,op=.75); h.but(236,96,64)

@scene('visee','viseh/14.8.png','Tu touches un ennemi','Le viseur devient rouge et une croix confirme.')
def _(h):
    coins(h); h.sante(78); h.objectif('Tiens le carrefour',1,plus='4/9 à l’abri',picto='maison')
    h.bataille(7,vague=(2,3),habitants=(2,3))
    h.radar(cap=180,m23=[(0,6),(12,24),(-9,21)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22)],but=(-5,15),alerte=True)
    h.arme('ak','AK-47',17,120,30,grenades=2,bombes=3); h.viseur(12,ROUGE); h.touche()

@scene('mire','vise1/14.8.png','Tu vises','L’arme sert de viseur, le reste devient discret.')
def _(h):
    h.sante(78,op=.8); h.bataille(7,op=.8)
    h.radar(cap=180,m23=[(0,6),(12,24),(-9,21)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22)],but=(-5,15),alerte=True,op=.8)
    h.arme('ak','AK-47',12,120,30,grenades=2,bombes=3,op=.9); h.touche(y=140,mort=True)

@scene('touche','viseh/15.4.png','Tu es touché','L’arc rouge montre d’où vient le coup.')
def _(h):
    h.sang(.92,'d'); coins(h,.3,.3); h.sante(18,perdu=22); h.objectif('Tiens le carrefour',1,plus='4/9 à l’abri',picto='maison')
    h.bataille(7,vague=(2,3),habitants=(2,3))
    h.radar(cap=180,m23=[(0,3),(16,9),(-9,21)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22)],but=(-5,15),alerte=True)
    h.arme('ak','AK-47',5,120,30,grenades=2,bombes=3,etat='bas'); h.viseur(9); h.tir_recu(62); h.invite('SELECT','Recharge',y=205)

ARMES=[('machette','Machette','lame'),('pistolet','Pistolet','8/48'),('scorpion','Scorpion','20/120'),('ak','AK-47','30/150'),('pompe','Fusil à pompe','7/35'),('svd','Dragunov','10/40'),('vss','VSS','10/40')]
@scene('armes','hd2/a14.png','Tu choisis ton arme','Croix du haut maintenue. Le jeu ne s’arrête pas.')
def _(h):
    coins(h,.34,.28); h.sante(100); h.objectif('Va au marché',0); h.bataille(0)
    h.ruban(ARMES,3,y=136)
    h.radar(cap=180,m23=[],amis=[(-10,8)],civils=[(12,18),(-15,22)],but=(4,30))
    h.arme('ak','AK-47',30,150,30,grenades=4,bombes=3)

@scene('objectif','k1/20.0.png','Nouvel objectif','Le drapeau l’annonce trois secondes, puis il devient la ligne jaune.')
def _(h):
    h.sante(92); h.ombre(450,8,130,60,.28); h.bataille(6,habitants=(3,3))
    h.avis('NOUVEL OBJECTIF','Ramasse le fusil du combattant tombé'); h.etape('Partie sauvegardée')
    h.radar(cap=200,m23=[(-12,34),(9,41),(22,38)],amis=[],civils=[(-3,7),(10,11),(-9,12),(-14,15)],but=(-5,27),alerte=True)
    h.arme('machette','Machette'); h.but(118,100,27)
    h.dialogue('Habitante :','Patrick, on te suit ! Ne nous laisse pas !',c=CREME)

@scene('portes','v18/44.0.png','Les quatre portes','Un plan du camp : quelle porte tient, laquelle va céder.')
def _(h):
    coins(h,.26,.2); h.sante(64); h.objectif('Tiens les quatre portes',2,4)
    h.bataille(14); h.portes((38,100,84,62),actif={0:'0:42'},moi=(0,.5))
    h.radar(cap=0,m23=[(-3,24),(3,29),(7,33),(-9,38),(1,42)],amis=[(-5,8),(6,8),(-8,2)],civils=[],but=(0,15),alerte=True)
    h.arme('ak','AK-47',30,180,30,grenades=3,bombes=1); h.viseur(7); h.but(238,112,9)
    h.dialogue('Capitaine Ilunga :','Continuez... Tenez la porte...')

@scene('nuit','v14/34.0.png','La nuit','Lisible dans le noir. Le petit soldat dit que tu es accroupi.')
def _(h):
    h.sante(86,posture='accroupi'); h.objectif('Conduis les familles à la plage',1,4); h.bataille(5)
    h.radar(cap=310,m23=[(12,31),(18,36),(26,29)],amis=[(3,5),(-7,-5)],civils=[(-4,-9),(-6,-12),(-2,-13)],but=(-26,26))
    h.arme('ak','AK-47',30,90,30,grenades=1); h.viseur(6,op=.9)
    h.nom_ami(276,104,'Makwala'); h.but_bord(24,132,34,'g')
    h.dialogue('Makwala :','L’orage arrive. Il y a une grotte sous la falaise.')

@scene('prologue','grpp/14.8.png','La grande bataille','La barre montre qui prend le dessus.')
def _(h):
    coins(h,.3,.3); h.sante(88); h.objectif('Tiens la ligne des sacs',0,6); h.bataille(24); h.forces(.58)
    h.radar(cap=350,m23=[(-7,14),(-20,30),(-12,36),(4,38),(12,40),(24,37)],amis=[(3,11),(9,6),(14,9),(-14,4)],civils=[],but=(2,30),alerte=True)
    h.arme('ak','AK-47',30,210,30,grenades=4,bombes=2); h.viseur(8)
    h.nom_ami(311,140,'Joel'); h.dialogue('Joel :','Ils descendent des collines ! Il y en a partout !')

@scene('camion','vol2/36.0.png','Au volant','Le camion prend la place de l’arme.')
def _(h):
    coins(h,.26,.26); h.sante(100); h.objectif('Suis le convoi',1); h.bataille(6)
    h.radar(cap=30,m23=[(-3,-22),(4,-30),(1,-41)],amis=[(-6,26)],civils=[],but=(-6,44),alerte=True)
    h.vehicule(42,63); h.but(210,98,44); h.dialogue('Joel :','Leur camion remonte ! Pousse-le hors de la route !')

@scene('defense','v11/36.0.png','Défense de Goma, en ligne','Tes amis à gauche, les quartiers à droite.')
def _(h):
    coins(h,.34,.34); h.sante(71); h.objectif('Défends le quartier NORD')
    h.joueurs([('Toi',14,'moi'),('Joueur 2',11,'ok'),('Joueur 3',9,'terre'),('Joueur 4',6,'ok')],y=58)
    h.bataille(18,vague=(3,5)); h.quartiers([('CENTRE',100),('NORD',34),('EST',88),('SUD',100),('OUEST',62)],y=49,cle=(1,))
    h.radar(cap=70,m23=[(8,17),(14,26),(21,22),(5,38)],amis=[(-8,6),(-3,18)],civils=[],but=(20,34),alerte=True)
    h.arme('ak','AK-47',30,150,30,grenades=4); h.viseur(8); h.nom_ami(116,196,'Joueur 3',blesse=True); h.but(388,120,40)

'''+t[j:]
open(q,'w',encoding='utf-8').write(t)
