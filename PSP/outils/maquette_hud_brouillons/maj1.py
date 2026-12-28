# -*- coding: utf-8 -*-
# mise au point de la bibliothèque : mesures exactes du texte, dialogues en bas au centre, plan du camp, ruban d'armes, etc.
p='/tmp/w/hud/hud.py'; s=open(p,encoding='utf-8').read()

# ---- mesure du texte
s=s.replace('''def f(v): ''','''from PIL import ImageFont
_F={}
def mes(t,taille,police='bar',gras=600,ls=0):
    k=(police,gras)
    if k not in _F:
        if police=='osw': ft=ImageFont.truetype('/tmp/w/actuel/Oswald-Variable.ttf',100); ft.set_variation_by_axes([gras])
        else: ft=ImageFont.truetype('/tmp/w/actuel/Barlow-SemiBold.ttf' if gras>=600 else '/tmp/w/actuel/Barlow-Medium.ttf',100)
        _F[k]=ft
    return _F[k].getlength(t)*taille/100+ls*len(t)
def f(v): ''',1)
s=s.replace("VERT='#9ccc5c'","VERT='#96bf4f'")

# ---- santé avec posture à côté du chiffre
s=s.replace("def sante(s,pv,perdu=0,x=12,y=9,op=1,bat=False):","def sante(s,pv,perdu=0,x=12,y=9,op=1,bat=False,posture=None):")
s=s.replace("s.txt(X+10*pas+5.5,y+13.1,str(pv),15,c if pv<=25 else CREME,police='osw',gras=600); s.fin()",
"""s.txt(X+10*pas+5.5,y+13.1,str(pv),15,c if pv<=25 else CREME,police='osw',gras=600)
        if posture: s.posture(X+10*pas+5.5+mes(str(pv),15,'osw')+(17 if posture=='couche' else 13),y+13.4,posture)
        s.fin()""")

# ---- objectif : étapes + avancement propre à la tâche
s=s.replace("def objectif(s,t,faits=None,total=3,x=12,y=38,op=1):","def objectif(s,t,faits=None,total=3,x=12,y=38,op=1,plus=None,picto=None):")
s=s.replace("""OR if i<faits else NOIR,1 if i<faits else .5,NOIR,1.2,.4)
        s.fin()
    def bataille""","""OR if i<faits else NOIR,1 if i<faits else .5,NOIR,1.2,.4)
        if plus:
            X=x+15+(total*13+7 if faits is not None else 0)
            if picto=='maison': s.maison(X,y+2,10.5); X+=14
            s.txt(X,y+11,plus,10.5,CREME)
        s.fin()
    def bataille""")

# ---- pictos en plus
s=s.replace("    # --- les quatre coins","""    def maison(s,x,y,h,c=CREME,op=1):
        k=h/10; s.groupe(op,'translate(%s %s) scale(%s)'%(f(x),f(y),f(k)))
        s.chemin('M5.5 .4 L11 5 H9.4 V10 H6.9 V6.6 H4.1 V10 H1.6 V5 H0Z',c,1,NOIR,1.2,.6,' style="paint-order:stroke"'); s.fin()
    def drapeau(s,x,y,w,h):   # le drapeau de la RDC, penché comme le reste
        d=h*BIAIS; i=s.uid('d'); s.defs.append('<clipPath id="%s"><polygon points="%s"/></clipPath>'%(i,' '.join('%s,%s'%(f(a),f(b)) for a,b in [(x+d,y),(x+w+d,y),(x+w,y+h),(x,y+h)])))
        s.poly([(x+d,y),(x+w+d,y),(x+w,y+h),(x,y+h)],'#1f8fe6',1,NOIR,1.4,.55,' style="paint-order:stroke"'); s.add('<g clip-path="url(#%s)">'%i)
        e=h*.34; s.poly([(x+d*.2,y+h+e*.3),(x+w+d*1.1-e*1.6,y-1),(x+w+d+e*1.4,y-1),(x+w+d+e*1.4,y+e*.55),(x+d*.2+e*2.5,y+h+e*.3)],OR); e2=e*.62
        s.poly([(x+d*.2+e*.55,y+h+e*.3),(x+w+d*1.1-e*1.05,y-1),(x+w+d+e*1.4,y-1),(x+w+d+e*1.4,y+e*.1),(x+d*.2+e*1.95,y+h+e*.3)],'#e0262c'); s.fin()
        s.etoile(x+d+h*.36,y+h*.36,h*.27,OR,1,None)
    # --- les quatre coins""")

# ---- bloc arme : chiffres serrés, silhouette plus grande
a=s.index("        c=ROUGE if etat in('bas','vide') else CREME\n        if balles is not None:"); b=s.index("            Y=y-17; W=126; ")
s=s[:a]+"""        c=ROUGE if etat in('bas','vide') else CREME
        if balles is not None:
            X=x-larg-8
            if reserve is not None: t='/%s'%reserve; s.txt(X,y-24,t,13,CREME,'end','osw',500,.86); X-=mes(t,13,'osw',500)+3.2
            s.txt(X,y-24,'∞' if infini else str(balles),29,c,'end','osw',700)
"""+s[b:]
s=s.replace("larg=70,infini","larg=74,infini")

# ---- dialogues : en bas au centre, entre le radar et l'arme
s=s.replace("def dialogue(s,qui,lignes,c=BLEU,x=240,y=207):","def dialogue(s,qui,lignes,c=BLEU,x=204,y=259):").replace("n=len(lignes); s.ombre(x,y-4-(n-1)*6.5,178,16+n*8,.46)","n=len(lignes); s.ombre(x,y-4-(n-1)*6.8,150,15+n*9,.62)")

# ---- avis avec le drapeau
a=s.index("    def avis("); b=s.index("    def invite(")
s=s[:a]+"""    def avis(s,titre,texte,x=240,y=12,c=OR,op=1):   # nouvel objectif, objectif accompli, point de contrôle : 3 secondes, puis il s'efface
        t=max(mes(titre,10.5,gras=600,ls=1.3),mes(texte,13.5)); h=29; w=t+66; X=x-w/2; i=s.uid('v'); s.groupe(op)
        s.defs.append('<linearGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity=".74"/><stop offset=".62" stop-color="#0b0907" stop-opacity=".6"/><stop offset="1" stop-color="#0b0907" stop-opacity="0"/></linearGradient>'%i)
        s.para(X+31,y,w,h,'url(#%s)'%i); s.drapeau(X,y,32,h); s.txt(X+50,y+11.2,titre,10.5,c,ls=1.3); s.txt(X+49,y+24.6,texte,13.5,CREME); s.fin()
    def etape(s,texte,x=240,y=50,op=1):   # petite ligne : point de contrôle enregistré
        w=mes(texte,11)+16; s.groupe(op); s.ombre(x,y-3.5,w*.75,13,.5); s.para(x-w/2,y-7.6,6.4,6.4,OR,1,NOIR,1.2,.45); s.txt(x-w/2+14,y,texte,11,CREME); s.fin()
"""+s[b:]
a=s.index("    def invite("); s=s[:a]+"""    def invite(s,touche,texte,x=240,y=176,c=CREME,op=1):   # une action possible : bouton + mot
        w=mes(texte,12.5); tw=max(15,mes(touche,9.5)+9); t=w+tw+6; X=x-t/2; s.groupe(op); s.ombre(x,y-4,t*.72,15,.5)
        s.add('<rect x="%s" y="%s" width="%s" height="14" rx="%s" fill="#0b0907" fill-opacity=".78" stroke="%s" stroke-width="1"/>'%(f(X),f(y-10.8),f(tw),'7' if tw<17 else '3.6',c)); s.txt(X+tw/2,y-.4,touche,9.5,c,'middle',ombre=0); s.txt(X+tw+6,y+.4,texte,12.5,c); s.fin()
    # --- situations particulières
    def portes(s,etat,actif=None,temps=None,moi=(0,0),x=424,y=40,c=44):
        '''plan du camp, nord en haut ; etat = (nord, est, sud, ouest) sur 100 ; actif = portes attaquées ; (x,y) = coin haut gauche du carré'''
        s.ombre(x+c/2,y+c/2,c*1.25,c*1.0,.42); s.rect(x,y,c,c,NOIR,.34)
        cote=[((x,y),(x+c,y),(0,-1)),((x+c,y),(x+c,y+c),(1,0)),((x+c,y+c),(x,y+c),(0,1)),((x,y+c),(x,y),(-1,0))]
        for g,(a,b,n) in enumerate(cote):
            e=etat[g]/100; att=actif and g in actif; col=ROUGE if e<=.35 else OR if att or e<=.6 else VERT; l=4.6 if att else 3.2
            m=((a[0]+b[0])/2,(a[1]+b[1])/2); u=((b[0]-a[0])/c,(b[1]-a[1])/c); q=c*.5-3
            p1=(m[0]-u[0]*q,m[1]-u[1]*q); p2=(m[0]+u[0]*q,m[1]+u[1]*q); pe=(p1[0]+(p2[0]-p1[0])*e,p1[1]+(p2[1]-p1[1])*e)
            s.chemin('M%s %s L%s %s'%(f(p1[0]),f(p1[1]),f(p2[0]),f(p2[1])),'none',1,NOIR,l+2.2,.75); s.chemin('M%s %s L%s %s'%(f(p1[0]),f(p1[1]),f(p2[0]),f(p2[1])),'none',1,CREME,l*.5,.35)
            s.chemin('M%s %s L%s %s'%(f(p1[0]),f(p1[1]),f(pe[0]),f(pe[1])),'none',1,col,l)
            if att:
                for k in(-1,0,1): s.losange(m[0]+n[0]*(8.5+abs(k)*1.5)+u[0]*k*9,m[1]+n[1]*(8.5+abs(k)*1.5)+u[1]*k*9,2.7)
            else: s.txt(m[0]+n[0]*8,m[1]+n[1]*8+3.2,'NESO'[g],8.5,CREME,'middle',op=.9)
        if temps: s.txt(x+c/2,y+c/2+5.6,temps,15,OR,'middle','osw',600)
        px,py=x+c/2+moi[0]*(c/2-7),y+c/2-moi[1]*(c/2-7); s.poly([(px,py-4),(px+3,py+3.2),(px,py+1.6),(px-3,py+3.2)],BLANC,1,NOIR,1.1,.8,' style="paint-order:stroke"')
    def forces(s,part,x=468,y=39,w=112):   # rapport de forces RDC / M23
        h=6.4; X=x-w-3; s.txt(X-4,y+6.2,'RDC',10,BLEU,'end',ls=.5); s.para(X,y,w,h,NOIR,.5,NOIR,1.5,.4); k=w*part
        s.poly([(X+h*BIAIS,y),(X+h*BIAIS+k+1.6,y),(X+k-1.6,y+h),(X,y+h)],BLEU); s.poly([(X+h*BIAIS+k+1.6,y),(X+w+h*BIAIS,y),(X+w,y+h),(X+k-1.6,y+h)],ROUGE)
        s.poly([(X+h*BIAIS+k+.4,y-2.4),(X+h*BIAIS+k+2.8,y-2.4),(X+k-.6,y+h+2.4),(X+k-3,y+h+2.4)],OR,1,NOIR,1,.5,' style="paint-order:stroke"')
    def ruban(s,armes,choix,y=150):
        '''liste des armes, croix du haut maintenue : le jeu continue derrière'''
        i=s.uid('b'); s.defs.append('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b0907" stop-opacity="0"/><stop offset=".22" stop-color="#0b0907" stop-opacity=".66"/><stop offset=".78" stop-color="#0b0907" stop-opacity=".66"/><stop offset="1" stop-color="#0b0907" stop-opacity="0"/></linearGradient>'%i)
        s.add('<rect x="0" y="%s" width="480" height="92" fill="url(#%s)"/>'%(f(y-46),i)); n=len(armes); L=132; l=(480-L-14)/(n-1); X=7
        R={'ak':216/672,'svd':136/672,'vss':184/672,'pompe':128/672,'scorpion':328/456,'pistolet':328/472,'machette':96/672,'pkp':168/672}
        for k,(im,nom,mun) in enumerate(armes):
            w=L if k==choix else l
            if k==choix:
                j=s.uid('c'); s.defs.append('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc93c" stop-opacity=".0"/><stop offset="1" stop-color="#ffc93c" stop-opacity=".34"/></linearGradient>'%j)
                s.para(X-5,y-30,w-6,60,'url(#%s)'%j); s.para(X-6.4,y+29,w-6,3,OR,1,NOIR,1.2,.45)
                iw=104 if R[im]<.5 else 56; s.image(im,X+w/2-iw/2,y-16-iw*R[im]/2+3,iw,iw*R[im]); s.txt(X+w/2-3,y+13.4,nom,13.5,OR,'middle'); s.txt(X+w/2-5,y+25,mun,11,CREME,'middle')
            else:
                iw=min(l-7,46) if R[im]<.5 else 24; s.image(im,X+w/2-iw/2,y-6-iw*R[im]/2,iw,iw*R[im],.8); s.txt(X+w/2,y+22,nom,8.6,CREME,'middle',op=.86)
            X+=w
    def vehicule(s,vitesse,pv,x=468,y=262):   # au volant, le camion prend la place de l'arme
        c=vie_couleur(pv); s.ombre(x-46,y-22,104,42,.42); s.camion(x-52,y-45,52); X=x-60; t='km/h'; s.txt(X,y-24,t,11.5,CREME,'end',op=.88); s.txt(X-mes(t,11.5)-4,y-24,str(vitesse),29,CREME,'end','osw',700)
        W=126; pas=W/10
        for i in range(10):
            plein=max(0,min(1,(pv-i*10)/10)); s.para(x-W-3+i*pas,y-17,pas-1.8,5.4,NOIR,.5,NOIR,1.4,.35)
            if plein: s.para(x-W-3+i*pas,y-17,(pas-1.8)*plein,5.4,c)
        s.txt(x,y+.5,'CAMION',11,CREME,'end',op=.95,ls=.4); s.txt(x-W-1,y+.5,str(pv),13,c if pv<=25 else CREME,police='osw',gras=600)
    def quartiers(s,l,x=468,y=39,cle=()):   # défense d'une ville : cinq quartiers à tenir
        n=len(l); w=27; 
        for k,(nom,t) in enumerate(l):
            X=x-(n-k)*(w+2)-1; c=VERT if t>=80 else OR if t>=40 else ROUGE; s.para(X,y,w,5,NOIR,.5,NOIR,1.4,.35); s.para(X,y,w*t/100,5,c); s.txt(X+w/2,y+15,nom,8.4,c if k in cle else CREME,'middle')
    def joueurs(s,l,x=12,y=66):
        for k,(nom,n,etat) in enumerate(l):
            yy=y+k*13.5; c={'moi':CREME,'ok':BLEU,'terre':ROUGE}[etat]; s.para(x,yy-8.2,5,8.6,c,1,NOIR,1.2,.45); s.txt(x+15,yy,nom,10.5,c); s.txt(x+15+max(52,mes(nom,10.5)+8),yy,str(n),12,CREME,police='osw',gras=600)
"""
open(p,'w',encoding='utf-8').write(s)
