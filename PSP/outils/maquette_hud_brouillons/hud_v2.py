# -*- coding: utf-8 -*-
"""Maquette du HUD MAKILA : tout est dessiné en coordonnées PSP (480 x 272), en SVG, puis posé sur de vraies captures du jeu."""
import math
CREME='#f6eee1'; OR='#ffc93c'; ROUGE='#ff4b3c'; BLEU='#5bb4ff'; VERT='#96bf4f'; NOIR='#0b0907'; BLANC='#ffffff'
BIAIS=.5   # pente commune à toutes les pièces : celle du drapeau

from PIL import ImageFont
_F={}
def mes(t,taille,police='bar',gras=600,ls=0):
    k=(police,gras)
    if k not in _F:
        if police=='osw': ft=ImageFont.truetype('/tmp/w/actuel/Oswald-Variable.ttf',100); ft.set_variation_by_axes([gras])
        else: ft=ImageFont.truetype('/tmp/w/actuel/Barlow-SemiBold.ttf' if gras>=600 else '/tmp/w/actuel/Barlow-Medium.ttf',100)
        _F[k]=ft
    return _F[k].getlength(t)*taille/100+ls*len(t)
def f(v): 
    s='%.2f'%v; return s.rstrip('0').rstrip('.') if '.' in s else s
def vie_couleur(pv): return VERT if pv>60 else OR if pv>25 else ROUGE

class Hud:
    def __init__(s, img=lambda n:'assets/a_%s.png'%n): s.o=[]; s.defs=[]; s.img=img; s.n=0
    def add(s,x): s.o.append(x)
    def uid(s,p='i'): s.n+=1; return '%s%d'%(p,s.n)
    # --- pièces de base
    def txt(s,x,y,t,taille,c=CREME,a='start',police='bar',gras=600,op=1,ls=0,ombre=1,extra=''):
        fam={'bar':"Barlow, sans-serif",'osw':"Oswald, sans-serif"}[police]
        st='font-family:%s;font-weight:%d;font-size:%spx;'%(fam,gras,f(taille))
        if ls: st+='letter-spacing:%spx;'%f(ls)
        if ombre: st+='paint-order:stroke;stroke:rgba(11,9,7,%s);stroke-width:%spx;stroke-linejoin:round;'%(f(.62*ombre),f(1.5 if taille<16 else 1.9))
        t=t.replace('&','&amp;').replace('<','&lt;')
        s.add('<text x="%s" y="%s" text-anchor="%s" fill="%s"%s style="%s"%s>%s</text>'%(f(x),f(y),a,c,' opacity="%s"'%f(op) if op<1 else '',st,extra,t))
    def poly(s,pts,c,op=1,trait=None,lt=.6,opt=1,extra=''):
        s.add('<polygon points="%s" fill="%s"%s%s%s/>'%(' '.join('%s,%s'%(f(x),f(y)) for x,y in pts),c,' fill-opacity="%s"'%f(op) if op<1 else '',' stroke="%s" stroke-width="%s" stroke-opacity="%s" stroke-linejoin="round"'%(trait,f(lt),f(opt)) if trait else '',extra))
    def para(s,x,y,w,h,c,op=1,trait=None,lt=.6,opt=1,extra=''):   # parallélogramme penché comme le drapeau
        d=h*BIAIS; s.poly([(x+d,y),(x+w+d,y),(x+w,y+h),(x,y+h)],c,op,trait,lt,opt,extra)
    def rect(s,x,y,w,h,c,op=1): s.add('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"%s/>'%(f(x),f(y),f(w),f(h),c,' fill-opacity="%s"'%f(op) if op<1 else ''))
    def rond(s,x,y,r,c,op=1,trait=None,lt=1,opt=1): s.add('<circle cx="%s" cy="%s" r="%s" fill="%s"%s%s/>'%(f(x),f(y),f(r),c,' fill-opacity="%s"'%f(op) if op<1 else '',' stroke="%s" stroke-width="%s" stroke-opacity="%s"'%(trait,f(lt),f(opt)) if trait else ''))
    def chemin(s,d,c='none',op=1,trait=None,lt=1,opt=1,extra=''): s.add('<path d="%s" fill="%s"%s%s%s/>'%(d,c,' fill-opacity="%s"'%f(op) if op<1 else '',' stroke="%s" stroke-width="%s" stroke-opacity="%s" stroke-linejoin="round" stroke-linecap="round"'%(trait,f(lt),f(opt)) if trait else '',extra))
    def etoile(s,x,y,r,c=OR,op=1,trait=NOIR,lt=.9,opt=.6):
        p=[]
        for i in range(10):
            a=-math.pi/2+i*math.pi/5; q=r if i%2==0 else r*.42; p.append((x+math.cos(a)*q,y+math.sin(a)*q))
        s.poly(p,c,op,trait,lt,opt,' style="paint-order:stroke"')
    def losange(s,x,y,r,c=ROUGE,op=1,trait=NOIR,lt=1,opt=.65): s.poly([(x,y-r),(x+r,y),(x,y+r),(x-r,y)],c,op,trait,lt,opt,' style="paint-order:stroke"')
    def ombre(s,x,y,rx,ry,op=.5):   # ombre douce, comme dans la prairie : elle remplace les cases noires
        i=s.uid('o'); s.defs.append('<radialGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity="%s"/><stop offset=".55" stop-color="#0b0907" stop-opacity="%s"/><stop offset="1" stop-color="#0b0907" stop-opacity="0"/></radialGradient>'%(i,f(op),f(op*.55)))
        s.add('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#%s)"/>'%(f(x),f(y),f(rx),f(ry),i))
    def image(s,n,x,y,w,h,op=1): s.add('<image href="%s" x="%s" y="%s" width="%s" height="%s"%s preserveAspectRatio="xMidYMid meet"/>'%(s.img(n),f(x),f(y),f(w),f(h),' opacity="%s"'%f(op) if op<1 else ''))
    def groupe(s,op=1,tr=None,extra=''): s.add('<g%s%s%s>'%(' opacity="%s"'%f(op) if op<1 else '',' transform="%s"'%tr if tr else '',extra))
    def fin(s): s.add('</g>')
    def svg(s,extra=''): return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 272" width="480" height="272" role="img" aria-label="HUD"%s><defs>%s</defs>%s</svg>'%(extra,''.join(s.defs),''.join(s.o))

    # --- pictogrammes maison
    def goutte(s,x,y,h,pv,c=None):   # makila = le sang : la goutte se vide avec la vie. (x,y) = pointe
        c=c or vie_couleur(pv); w=h*.74; r=w/2; cy=y+h-r
        d='M%s %s C%s %s %s %s %s %s A%s %s 0 0 1 %s %s C%s %s %s %s %s %s Z'%tuple(f(v) for v in (x,y, x+r*.35,y+h*.28, x+r,y+h*.44, x+r,cy, r,r, x-r,cy, x-r,y+h*.44, x-r*.35,y+h*.28, x,y))
        i=s.uid('g'); niv=y+h*(1-max(0,min(100,pv))/100*.94)
        s.defs.append('<clipPath id="%s"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath>'%(i,f(x-w),f(niv),f(2*w),f(h*1.2)))
        s.chemin(d,NOIR,.55,NOIR,1.8,.5); s.chemin(d,c,1,extra=' clip-path="url(#%s)"'%i); s.chemin(d,'none',1,CREME,.75,.95)
        s.chemin('M%s %s q%s %s %s %s'%tuple(f(v) for v in (x-r*.52,cy+r*.05, r*.05,r*.5, r*.5,r*.6)),'none',1,BLANC,.8,.75)
    def personne(s,x,y,h,c=CREME,op=1,barre=False):   # (x,y) = haut de la tête, centre ; buste : tête et épaules
        r=h*.235; w=h*.43; st=' style="paint-order:stroke"'; s.groupe(op); b=y+2*r+h*.07
        s.chemin('M%s %s a%s %s 0 1 0 .01 0 Z'%(f(x),f(y),f(r),f(r)),c,1,NOIR,1.1,.6,st)
        s.chemin('M%s %s C%s %s %s %s %s %s C%s %s %s %s %s %s L%s %s Z'%tuple(f(v) for v in (x-w,y+h, x-w,b+h*.12,x-w*.62,b,x,b, x+w*.62,b,x+w,b+h*.12,x+w,y+h, x-w,y+h)),c,1,NOIR,1.1,.6,st)
        if barre:
            d='M%s %s L%s %s'%(f(x-h*.44),f(y+h*1.0),f(x+h*.44),f(y+h*.02)); s.chemin(d,'none',1,NOIR,3,.8); s.chemin(d,'none',1,BLANC,1.3)
        s.fin()
    def grenade(s,x,y,h,c=CREME,op=1):   # (x,y) = coin haut gauche ; dessin 9 x 12
        k=h/12; s.groupe(op,'translate(%s %s) scale(%s)'%(f(x),f(y),f(k)))
        s.chemin('M2.7 1 h3.2 v1.6 h-3.2z',c,1,NOIR,.9,.6,' style="paint-order:stroke"')
        s.chemin('M5.9 1.2 C8.4 1.3 9 3 8.9 5.6',"none",1,NOIR,2.2,.55); s.chemin('M5.9 1.2 C8.4 1.3 9 3 8.9 5.6',"none",1,c,1.05)
        s.chemin('M4.3 3.1 C7 3.1 8.1 5 8.1 7.3 C8.1 10 6.7 12 4.3 12 C1.9 12 .5 10 .5 7.3 C.5 5 1.6 3.1 4.3 3.1Z',c,1,NOIR,.9,.6,' style="paint-order:stroke"')
        s.chemin('M.9 6 H7.7 M.7 8.8 H7.9 M3 3.6 V11.6 M5.6 3.6 V11.6','none',1,NOIR,.55,.6); s.fin()
    def bombe(s,x,y,h,c=CREME,op=1):   # charge : trois bâtons liés, minuterie
        k=h/12; s.groupe(op,'translate(%s %s) scale(%s)'%(f(x),f(y),f(k)))
        for i in range(3): s.chemin('M%s 3 h2.9 v9 h-2.9z'%f(.2+i*3.1),c,1,NOIR,.8,.6,' style="paint-order:stroke"')
        s.chemin('M0 6 H9.6 v2.6 H0z',NOIR,.75); s.rond(4.8,7.3,1,ROUGE); s.chemin('M4.8 3 C4.8 .8 7 1.6 7.6 .3','none',1,c,.9); s.fin()
    def posture(s,x,y,quoi,c=CREME,op=1):   # (x,y) = sol, centre ; debout / accroupi / couche
        s.groupe(op,'translate(%s %s)'%(f(x),f(y))); st=' style="paint-order:stroke"'
        P={'debout':['M0 -15 a1.9 1.9 0 1 0 .01 0Z','M-2.4 -10.4 L2 -10.4 L6.8 -9.3 L6.6 -8.2 L2.2 -8.4 L2 -5.4 L3 0 L1.2 0 L0 -4.4 L-1.6 0 L-3.4 0 L-2.2 -5.4Z'],
           'accroupi':['M0 -11 a1.9 1.9 0 1 0 .01 0Z','M-2.6 -6.6 L2 -6.6 L7 -5.6 L6.8 -4.5 L2.4 -4.4 L2.2 -3.4 L5 -2.6 L4.6 0 L3 0 L3 -1.5 L-.4 -1.8 L-3.6 0 L-5.4 0 L-3 -2.6Z'],
           'couche':['M5 -5 a1.9 1.9 0 1 0 .01 0Z','M3.2 -2.9 L9.6 -2.4 L9.6 -1.3 L3 -.6 L-9 0 L-9 -1.5 L-2 -2.6Z']}[quoi]
        for d in P: s.chemin(d,c,1,NOIR,1.1,.6,st)
        s.fin()
    def camion(s,x,y,w,c=CREME,op=1):   # (x,y) = coin haut gauche, dessin 40 x 18
        k=w/40; s.groupe(op,'translate(%s %s) scale(%s)'%(f(x),f(y),f(k))); st=' style="paint-order:stroke"'
        s.chemin('M0 1.5 H25 V11.5 H0Z M26 4 H33 L37 8.5 L39.5 9.5 V14 H0 V12.4 H26Z',c,1,NOIR,1.6,.55,st)
        s.chemin('M28 5.4 H32.3 L35 8.6 H28Z',NOIR,.65)
        for cx in (6.5,14,32.5): s.rond(cx,14.6,3.1,NOIR,1); s.rond(cx,14.6,2.3,c); s.rond(cx,14.6,.9,NOIR)
        s.fin()

    def maison(s,x,y,h,c=CREME,op=1):
        k=h/10; s.groupe(op,'translate(%s %s) scale(%s)'%(f(x),f(y),f(k)))
        s.chemin('M5.5 .4 L11 5 H9.4 V10 H6.9 V6.6 H4.1 V10 H1.6 V5 H0Z',c,1,NOIR,1.2,.6,' style="paint-order:stroke"'); s.fin()
    def drapeau(s,x,y,w,h):   # le drapeau de la RDC, penché comme le reste
        d=h*BIAIS; i=s.uid('d'); s.defs.append('<clipPath id="%s"><polygon points="%s"/></clipPath>'%(i,' '.join('%s,%s'%(f(a),f(b)) for a,b in [(x+d,y),(x+w+d,y),(x+w,y+h),(x,y+h)])))
        s.poly([(x+d,y),(x+w+d,y),(x+w,y+h),(x,y+h)],'#1f8fe6',1,NOIR,1.4,.55,' style="paint-order:stroke"'); s.add('<g clip-path="url(#%s)">'%i)
        e=h*.34; s.poly([(x+d*.2,y+h+e*.3),(x+w+d*1.1-e*1.6,y-1),(x+w+d+e*1.4,y-1),(x+w+d+e*1.4,y+e*.55),(x+d*.2+e*2.5,y+h+e*.3)],OR); e2=e*.62
        s.poly([(x+d*.2+e*.55,y+h+e*.3),(x+w+d*1.1-e*1.05,y-1),(x+w+d+e*1.4,y-1),(x+w+d+e*1.4,y+e*.1),(x+d*.2+e*1.95,y+h+e*.3)],'#e0262c'); s.fin()
        s.etoile(x+d+h*.36,y+h*.36,h*.27,OR,1,None)
    # --- les quatre coins
    def sante(s,pv,perdu=0,x=12,y=9,op=1,bat=False,posture=None):
        c=vie_couleur(pv); s.groupe(op); s.goutte(x+4.8,y,14,pv,c); X=x+15; seg=8; pas=9.7; h=6.2; Y=y+4.6
        for i in range(10):
            plein=max(0,min(1,(pv-i*10)/10)); bl=max(0,min(1,(pv+perdu-i*10)/10))
            s.para(X+i*pas,Y,seg,h,NOIR,.5,NOIR,1.4,.35)
            if bl>plein: s.para(X+i*pas,Y,seg*bl,h,BLANC,.95)
            if plein: s.para(X+i*pas,Y,seg*plein,h,c)
        s.txt(X+10*pas+5.5,y+13.1,str(pv),15,c if pv<=25 else CREME,police='osw',gras=600)
        if posture: s.posture(X+10*pas+5.5+mes(str(pv),15,'osw')+(17 if posture=='couche' else 13),y+13.4,posture)
        s.fin()
    def objectif(s,t,faits=None,total=3,x=12,y=38,op=1,plus=None,picto=None):
        s.groupe(op); s.etoile(x+4.9,y-4.1,5.4); s.txt(x+15,y,t,12,OR)
        if faits is not None:
            for i in range(total): s.para(x+15+i*13,y+5.2,9.8,4.4,OR if i<faits else NOIR,1 if i<faits else .5,NOIR,1.2,.4)
        if plus:
            X=x+15+(total*13+7 if faits is not None else 0)
            if picto=='maison': s.maison(X,y+2,10.5); X+=14
            s.txt(X,y+11,plus,10.5,CREME)
        s.fin()
    def bataille(s,m23,vague=None,habitants=None,x=468,y=9,op=1,libelle='M23'):
        n=str(m23); w=8.9*len(n)*1.0+(-2.2*n.count('1')); s.groupe(op)
        s.txt(x,y+18.2,n,22,CREME,'end','osw',700); s.losange(x-w-11,y+10,5.2); s.txt(x-w-21,y+14,libelle,11,CREME,'end',ls=.6)
        yy=y+25
        if vague:
            a,b=vague; pas=13
            for i in range(b): s.para(x-2-(b-i)*pas+pas-10.6,yy,9.8,4.4,CREME if i<a else NOIR,.95 if i<a else .5,NOIR,1.2,.4)
            s.txt(x-b*pas-4,yy+5.6,'VAGUE',9.5,CREME,'end',ls=.6,op=.92); yy+=10
        if habitants:
            v,t=habitants
            for i in range(t): s.personne(x-5-(t-1-i)*12.2,yy,11.5,CREME if i<v else ROUGE,1,i>=v)
            s.txt(x-t*12.2-3,yy+9.6,'HABITANTS',9.5,CREME,'end',ls=.6,op=.92)
        s.fin()
    def radar(s,cap=0,m23=(),amis=(),civils=(),but=None,x=43,y=229,R=31,op=1,alerte=False):
        """points en mètres : (droite, devant) ; portée 50 m"""
        i=s.uid('r'); s.defs.append('<radialGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity=".30"/><stop offset=".72" stop-color="#0b0907" stop-opacity=".40"/><stop offset="1" stop-color="#0b0907" stop-opacity=".58"/></radialGradient>'%i)
        s.groupe(op); s.add('<circle cx="%s" cy="%s" r="%s" fill="url(#%s)"/>'%(f(x),f(y),f(R),i)); K=R/50
        a=math.radians(33); s.chemin('M%s %s L%s %s A%s %s 0 0 1 %s %sZ'%tuple(f(v) for v in (x,y,x-math.sin(a)*R,y-math.cos(a)*R,R,R,x+math.sin(a)*R,y-math.cos(a)*R)),CREME,.17)
        s.rond(x,y,R*.52,'none',1,CREME,.5,.35)
        s.rond(x,y,R,'none',1,NOIR,2.4,.35); s.rond(x,y,R,'none',1,ROUGE if alerte else CREME,1,.9)
        for k in range(4):
            b=math.radians(cap+90*k); r1,r2=(R-1,R+3) if k else (R-1,R+1); s.chemin('M%s %s L%s %s'%tuple(f(v) for v in (x+math.sin(b)*(R-3.4),y-math.cos(b)*(R-3.4),x+math.sin(b)*R,y-math.cos(b)*R)),'none',1,CREME,1,.9)
        b=math.radians(cap); s.rond(x+math.sin(b)*R,y-math.cos(b)*R,4.6,NOIR,.85); s.txt(x+math.sin(b)*R,y-math.cos(b)*R+3,'N',8.5,CREME,'middle',gras=700,ombre=0)
        def pt(p):
            d=math.hypot(*p); k=min(1,(R-3.2)/K/d) if d else 1; return x+p[0]*K*k,y-p[1]*K*k,d*K>R-3.2
        for p in civils: u,v,_=pt(p); s.rond(u,v,1.6,CREME,1,NOIR,.8,.6)
        for p in amis: u,v,_=pt(p); s.rect(u-2.5,v-2.5,5,5,NOIR,.55); s.rect(u-1.9,v-1.9,3.8,3.8,BLEU)
        for p in m23: u,v,b_=pt(p); s.losange(u,v,3.3 if not b_ else 2.7)
        if but: u,v,_=pt(but); s.etoile(u,v,4.8)
        s.poly([(x,y-5),(x+3.7,y+4),(x,y+2),(x-3.7,y+4)],BLANC,1,NOIR,1.2,.8,' style="paint-order:stroke"'); s.fin()
    def arme(s,n,nom,balles=None,reserve=None,chargeur=30,grenades=0,bombes=0,etat=None,recharge=0,x=468,y=262,op=1,larg=74,infini=False):
        """etat : None, 'bas', 'vide', 'recharge'"""
        ratio={'ak':216/672,'svd':136/672,'vss':184/672,'pompe':128/672,'scorpion':328/456,'pistolet':328/472,'machette':96/672,'pkp':168/672}[n]
        if n in('scorpion','pistolet'): larg=30
        s.groupe(op); s.ombre(x-46,y-22,104,42,.42); hh=larg*ratio; s.image(n,x-larg,y-44+(22-hh)/2-1,larg,hh)
        c=ROUGE if etat in('bas','vide') else CREME
        if balles is not None:
            X=x-larg-8
            if reserve is not None: t='/%s'%reserve; s.txt(X,y-24,t,13,CREME,'end','osw',500,.86); X-=mes(t,13,'osw',500)+3.2
            s.txt(X,y-24,'∞' if infini else str(balles),29,c,'end','osw',700)
            Y=y-17; W=126; 
            if etat=='recharge':
                s.para(x-W-3,Y,W,5.4,NOIR,.5,NOIR,1.4,.35); s.para(x-W-3,Y,W*recharge,5.4,OR)
            else:
                nb=chargeur; pas=W/nb; ec=min(1.5,pas*.34)
                for i in range(nb): s.para(x-W-3+i*pas,Y,pas-ec,5.4,(ROUGE if etat in('bas','vide') else CREME) if i<balles else NOIR,1 if i<balles else .5,*( (None,) if i<balles else (NOIR,1,.25)))
        s.txt(x,y+.5,nom,11,CREME,'end',op=.95); X=x-126
        if grenades: s.grenade(X,y-9.6,11.5); s.txt(X+11.5,y+.5,str(grenades),13,CREME,police='osw',gras=600); X+=28
        if bombes: s.bombe(X,y-9.6,11.5); s.txt(X+12.5,y+.5,str(bombes),13,CREME,police='osw',gras=600)
        s.fin()

    # --- au centre
    def viseur(s,e=7,c=CREME,x=240,y=136,op=1,point=True):
        s.groupe(op)
        for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
            a,b=x+dx*e,y+dy*e; a2,b2=x+dx*(e+6),y+dy*(e+6); d='M%s %s L%s %s'%(f(a),f(b),f(a2),f(b2)); s.add('<path d="%s" stroke="#0b0907" stroke-opacity=".6" stroke-width="3" fill="none"/><path d="%s" stroke="%s" stroke-width="1.3" fill="none"/>'%(d,d,c))
        if point: s.rond(x,y,1.7,NOIR,.55); s.rond(x,y,.95,c)
        s.fin()
    def touche(s,x=240,y=136,mort=False):
        c=ROUGE if mort else BLANC
        for dx,dy in((1,1),(-1,1),(1,-1),(-1,-1)):
            d='M%s %s L%s %s'%(f(x+dx*5),f(y+dy*5),f(x+dx*11),f(y+dy*11)); s.add('<path d="%s" stroke="#0b0907" stroke-opacity=".6" stroke-width="3.2" stroke-linecap="round"/><path d="%s" stroke="%s" stroke-width="1.6" stroke-linecap="round"/>'%(d,d,c))
    def tir_recu(s,angle,x=240,y=136,r=52,ouv=30,op=1):   # arc rouge du côté d'où vient le tir (0 = devant, 90 = à droite)
        a=math.radians(angle); o=math.radians(ouv); n=18; ext=[]; inte=[]
        for i in range(n+1):
            t=i/n*2-1; b=a+t*o; ep=7.5*(1-t*t)**.8+.4; ext.append((x+math.sin(b)*(r+ep),y-math.cos(b)*(r+ep))); inte.append((x+math.sin(b)*r,y-math.cos(b)*r))
        s.poly(ext+inte[::-1],ROUGE,op,NOIR,1.4,.35,' style="paint-order:stroke"'); b=a; t=(x+math.sin(b)*(r+14.5),y-math.cos(b)*(r+14.5)); g=(x+math.sin(b-.075)*(r+9.5),y-math.cos(b-.075)*(r+9.5)); d=(x+math.sin(b+.075)*(r+9.5),y-math.cos(b+.075)*(r+9.5)); s.poly([t,g,d],ROUGE,op,NOIR,1.2,.35,' style="paint-order:stroke"')
    def sang(s,force=.7,cote=None):   # bords rouges ; cote : 'd' ou 'g' = plus fort de ce côté
        i=s.uid('s'); cx={'d':.36,'g':.64}.get(cote,.5); s.defs.append('<radialGradient id="%s" cx="%s" cy=".5" r=".72"><stop offset=".5" stop-color="#b00a06" stop-opacity="0"/><stop offset=".8" stop-color="#a80805" stop-opacity="%s"/><stop offset="1" stop-color="#6d0302" stop-opacity="%s"/></radialGradient>'%(i,f(cx),f(force*.42),f(force)))
        s.add('<rect x="0" y="0" width="480" height="272" fill="url(#%s)"/>'%i)
    # --- dans le monde
    def but(s,x,y,dist,op=1): s.groupe(op); s.etoile(x,y,7.2,lt=1.4); s.txt(x,y+17,'%d m'%dist,10.5,OR,'middle'); s.fin()
    def but_bord(s,x,y,dist,sens):   # objectif hors de l'écran ; sens : 'g' ou 'd'
        k=1 if sens=='d' else -1; s.etoile(x,y,6.4,lt=1.4); s.poly([(x+k*16,y),(x+k*10.5,y-4.6),(x+k*10.5,y+4.6)],OR,1,NOIR,1.2,.6,' style="paint-order:stroke"'); s.txt(x,y+16,'%d m'%dist,10.5,OR,'middle')
    def nom_ami(s,x,y,nom,blesse=False):
        if blesse:
            s.rond(x,y-13,7,ROUGE,1,NOIR,1.2,.6); s.rect(x-1.3,y-17,2.6,8,BLANC); s.rect(x-4,y-14.3,8,2.6,BLANC)
        s.txt(x,y+4,nom,10.5,BLEU if not blesse else CREME,'middle')
    # --- textes
    def dialogue(s,qui,lignes,c=BLEU,x=204,y=259):
        n=len(lignes); s.ombre(x,y-4-(n-1)*6.8,150,15+n*9,.62)
        for k,l in enumerate(lignes):
            yy=y-(n-1-k)*13.5
            if k==0 and qui: 
                q=qui.replace('&','&amp;'); t=l.replace('&','&amp;')
                s.add('<text x="%s" y="%s" text-anchor="middle" style="font-family:Barlow, sans-serif;font-weight:600;font-size:12.5px;paint-order:stroke;stroke:rgba(11,9,7,.62);stroke-width:1.6px;stroke-linejoin:round"><tspan fill="%s">%s</tspan><tspan fill="%s" dx="3">%s</tspan></text>'%(f(x),f(yy),c,q,CREME,t))
            else: s.txt(x,yy,l,12.5,CREME,'middle')
    def avis(s,titre,texte,x=240,y=12,c=OR,op=1):   # nouvel objectif, objectif accompli, point de contrôle : 3 secondes, puis il s'efface
        t=max(mes(titre,10.5,gras=600,ls=1.3),mes(texte,13.5)); h=29; w=t+66; X=x-w/2; i=s.uid('v'); s.groupe(op)
        s.defs.append('<linearGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity=".74"/><stop offset=".62" stop-color="#0b0907" stop-opacity=".6"/><stop offset="1" stop-color="#0b0907" stop-opacity="0"/></linearGradient>'%i)
        s.para(X+31,y,w,h,'url(#%s)'%i); s.drapeau(X,y,32,h); s.txt(X+50,y+11.2,titre,10.5,c,ls=1.3); s.txt(X+49,y+24.6,texte,13.5,CREME); s.fin()
    def etape(s,texte,x=240,y=50,op=1):   # petite ligne : point de contrôle enregistré
        w=mes(texte,11)+16; s.groupe(op); s.ombre(x,y-3.5,w*.75,13,.5); s.para(x-w/2,y-7.6,6.4,6.4,OR,1,NOIR,1.2,.45); s.txt(x-w/2+14,y,texte,11,CREME); s.fin()
    def invite(s,touche,texte,x=240,y=176,c=CREME,op=1):   # une action possible : bouton + mot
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
