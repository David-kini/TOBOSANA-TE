# -*- coding: utf-8 -*-
"""Maquette du HUD MAKILA : tout est dessiné en coordonnées PSP (480 x 272), en SVG, puis posé sur de vraies captures du jeu."""
import math, re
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
    compteur=0
    def __init__(s, img=lambda n:'assets/a_%s.png'%n): s.o=[]; s.defs=[]; s.img=img; s.n=0; s.noir=0   # noir=1 : HUD posé sur du noir (lunette), les cases vides deviennent claires
    def creux(s,x,y,w,h,lt=1.4,opt=.35):   # case vide d'une barre
        if s.noir: s.para(x,y,w,h,CREME,.17)
        else: s.para(x,y,w,h,NOIR,.5,NOIR,lt,opt)
    def add(s,x): s.o.append(x)
    def uid(s,p='i'): Hud.compteur+=1; return '%s%d'%(p,Hud.compteur)   # unique sur toute la page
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
    def drapeau(s,x,y,w,h):   # le drapeau de la RDC, penché comme le reste ; (x,y) = coin haut gauche du cadre
        d=h*BIAIS; i=s.uid('d'); s.defs.append('<clipPath id="%s"><rect width="%s" height="%s"/></clipPath>'%(i,f(w),f(h))); L=math.hypot(w,h); nx,ny=h/L,w/L
        s.poly([(x+d,y),(x+w+d,y),(x+w,y+h),(x,y+h)],NOIR,.6,NOIR,1.8,.6)
        s.add('<g transform="matrix(1 0 %s 1 %s %s)"><g clip-path="url(#%s)"><rect width="%s" height="%s" fill="#1788e0"/>'%(f(-BIAIS),f(x+d),f(y),i,f(w),f(h)))
        for t,c in((h*.215,OR),(h*.135,'#d9232b')): s.poly([(-w*.2-nx*t,h*1.2-ny*t),(w*1.2-nx*t,-h*.2-ny*t),(w*1.2+nx*t,-h*.2+ny*t),(-w*.2+nx*t,h*1.2+ny*t)],c)
        s.add('</g></g>'); s.etoile(x+d+w*.215-h*.3*BIAIS,y+h*.31,h*.225,OR,1,None)
    # --- les quatre coins
    def sante(s,pv,perdu=0,x=12,y=9,op=1,bat=False,posture=None):
        c=vie_couleur(pv); s.groupe(op); s.goutte(x+4.8,y,14,pv,c); X=x+15; seg=8; pas=9.7; h=6.2; Y=y+4.6
        for i in range(10):
            plein=max(0,min(1,(pv-i*10)/10)); bl=max(0,min(1,(pv+perdu-i*10)/10))
            s.creux(X+i*pas,Y,seg,h)
            if bl>plein: s.para(X+i*pas,Y,seg*bl,h,BLANC,.95)
            if plein: s.para(X+i*pas,Y,seg*plein,h,c)
        s.txt(X+10*pas+5.5,y+13.1,str(pv),15,c if pv<=25 else CREME,police='osw',gras=600)
        if posture: s.posture(X+10*pas+5.5+mes(str(pv),15,'osw')+(17 if posture=='couche' else 13),y+13.4,posture)
        s.fin()
    def objectif(s,t,faits=None,total=3,x=12,y=38,op=1,plus=None,picto=None):
        s.groupe(op); s.etoile(x+4.9,y-4.2,5.4); s.txt(x+15,y,t,12.5,OR); s.etapes(x+15,y+7.2,faits,total,plus,picto); s.fin()
    def etapes(s,X,yy,faits=None,total=3,plus=None,picto=None):
        if faits is not None:
            for i in range(total):
                if i<faits: s.para(X+i*13,yy,9.8,4.4,OR,1,NOIR,1.2,.4)
                else: s.creux(X+i*13,yy,9.8,4.4,1.2,.4)
            X+=total*13+6
        if plus:
            if picto=='maison': s.maison(X,yy-2.2,8.6); X+=12.5
            s.txt(X,yy+5.8,plus,10,CREME)
    def bataille(s,m23,vague=None,habitants=None,x=468,y=9,op=1,libelle='M23'):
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
    def radar(s,cap=0,m23=(),amis=(),civils=(),but=None,x=43,y=229,R=31,op=1,alerte=False):
        """points en mètres : (droite, devant) ; portée 50 m"""
        i=s.uid('r'); s.defs.append('<radialGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity=".30"/><stop offset=".72" stop-color="#0b0907" stop-opacity=".40"/><stop offset="1" stop-color="#0b0907" stop-opacity=".58"/></radialGradient>'%i)
        s.groupe(op); s.add('<circle cx="%s" cy="%s" r="%s" fill="url(#%s)"/>'%(f(x),f(y),f(R),i)); K=R/50
        a=math.radians(33); s.chemin('M%s %s L%s %s A%s %s 0 0 1 %s %sZ'%tuple(f(v) for v in (x,y,x-math.sin(a)*R,y-math.cos(a)*R,R,R,x+math.sin(a)*R,y-math.cos(a)*R)),CREME,.17)
        s.rond(x,y,R*.52,'none',1,CREME,.5,.35)
        s.rond(x,y,R,'none',1,NOIR,2.4,.35); s.rond(x,y,R,'none',1,ROUGE if alerte else CREME,1,.9)
        for k in range(4):
            b=math.radians(cap+90*k); r1,r2=(R-1,R+3) if k else (R-1,R+1); s.chemin('M%s %s L%s %s'%tuple(f(v) for v in (x+math.sin(b)*(R-3.4),y-math.cos(b)*(R-3.4),x+math.sin(b)*R,y-math.cos(b)*R)),'none',1,CREME,1,.9)
        b=math.radians(cap); s.rond(x+math.sin(b)*R,y-math.cos(b)*R,4.6,NOIR,.85); s.txt(x+math.sin(b)*R,y-math.cos(b)*R+3.1,'N',8.8,CREME,'middle',gras=700,ombre=0)
        def pt(p):
            d=math.hypot(*p); k=min(1,(R-3.2)/K/d) if d else 1; return x+p[0]*K*k,y-p[1]*K*k,d*K>R-3.2
        if but: u,v,_=pt(but); s.etoile(u,v,4.8)
        for p in civils: u,v,_=pt(p); s.rond(u,v,1.6,CREME,1,NOIR,.8,.6)
        for p in amis: u,v,_=pt(p); s.rect(u-2.5,v-2.5,5,5,NOIR,.55); s.rect(u-1.9,v-1.9,3.8,3.8,BLEU)
        for p in m23: u,v,b_=pt(p); s.losange(u,v,3.3 if not b_ else 2.7)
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
                for i in range(nb):
                    if i<balles: s.para(x-W-3+i*pas,Y,pas-ec,5.4,ROUGE if etat in('bas','vide') else CREME)
                    else: s.creux(x-W-3+i*pas,Y,pas-ec,5.4,1,.25)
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
    # --- dans la lunette (Dragunov : cercle plein écran ; VSS : cercle plus petit)
    def lunette(s,precision=True,c=CREME,dist=None,op=1):
        """tout est noir autour du cercle : les coins du HUD tombent dans le noir et restent lisibles"""
        R=126 if precision else 112; X,Y=240,136; i=s.uid('l'); s.groupe(op)
        s.defs.append('<radialGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity="0"/><stop offset=".8" stop-color="#0b0907" stop-opacity="0"/><stop offset=".93" stop-color="#0b0907" stop-opacity=".45"/><stop offset="1" stop-color="#0b0907" stop-opacity=".96"/></radialGradient>'%i)
        s.add('<circle cx="%s" cy="%s" r="%s" fill="url(#%s)"/>'%(X,Y,R+.5,i))
        s.add('<path d="M0 0H480V272H0Z M%s %s a%s %s 0 1 0 %s 0 a%s %s 0 1 0 %s 0Z" fill="#0b0907" fill-rule="evenodd"/>'%(X-R,Y,R,R,2*R,R,R,-2*R))
        s.rond(X,Y,R-1.2,'none',1,CREME,.7,.28)
        def trait(d,col=CREME,lt=.9): s.add('<path d="%s" fill="none" stroke="#0b0907" stroke-opacity=".62" stroke-width="%s" stroke-linejoin="round"/><path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>'%(d,f(lt+1.7),d,col,f(lt)))
        if precision:
            for k in(1,-1):   # branches coupées en biais, comme les barres du HUD
                s.poly([(X+k*R,Y-1.9),(X+k*88,Y-1.9),(X+k*88-1.9,Y+1.9),(X+k*R,Y+1.9)],NOIR,.92)
                trait(' '.join('M%s %s V%s'%(f(X+k*(16+j*7.2)),f(Y-(3.6 if j%5==4 else 2)),f(Y+(3.6 if j%5==4 else 2))) for j in range(10)))
            s.poly([(X-1.9,Y+R),(X-1.9,Y+88),(X+1.9,Y+86.1),(X+1.9,Y+R)],NOIR,.92)
            for j in range(3): trait('M%s %s L%s %s L%s %s'%tuple(f(v) for v in (X-4.4,Y+30.5+j*16,X,Y+25+j*16,X+4.4,Y+30.5+j*16)))
        else:
            for k in(1,-1): trait('M%s %s H%s'%(f(X+k*22),f(Y),f(X+k*70)))
            trait('M%s %s V%s'%(f(X),f(Y+22),f(Y+70)))
        trait('M%s %s L%s %s L%s %s'%tuple(f(v) for v in (X-7,Y+8.6,X,Y,X+7,Y+8.6)),c,1.5)   # le chevron du milieu : rouge quand un ennemi est dessous
        if dist is not None: s.txt(X+16,Y+17.5,'%d m'%dist,11.5,c)
        s.fin(); s.noir=1
    # --- fins : le jeu reste visible derrière
    def bouton_rond(s,x,y,quoi,r=7.6,c=CREME):   # touches de la PSP : croix et rond
        s.rond(x,y,r,NOIR,.8,c,1); k=r*.42
        if quoi=='X': s.chemin('M%s %s L%s %s M%s %s L%s %s'%tuple(f(v) for v in (x-k,y-k,x+k,y+k,x+k,y-k,x-k,y+k)),'none',1,c,1.5)
        else: s.rond(x,y,k*1.15,'none',1,c,1.5)
    def choix(s,l,y,x=240,gauche=None):   # [(touche, texte), ...] sur une ligne, centrés, ou à partir de gauche
        T=12.5; ec=20; w=sum(18+5+mes(t,T) for _,t in l)+ec*(len(l)-1); X=x-w/2 if gauche is None else gauche-.6
        for q,t in l: s.bouton_rond(X+8,y-4.4,q); s.txt(X+21,y,t,T,CREME); X+=23+mes(t,T)+ec
    def tombe(s,cp,y=176):   # l'ennemi reste visible au-dessus du texte
        s.rect(0,0,480,272,NOIR,.3); s.sang(1); s.ombre(240,y+16,230,72,.8); t='TU ES TOMBÉ'; w=mes(t,29,'osw',700,ls=1.2)
        s.goutte(240-w/2-6,y-25,27,0,ROUGE); s.txt(240+12,y,t,29,CREME,'middle','osw',700,ls=1.2)
        s.txt(240,y+19,'Tu reprends au point de contrôle %d.'%cp,12.5,CREME,'middle',op=.94); s.choix([('X','Reprendre'),('O','Menu principal')],y+51)
    def victoire(s,titre,texte,phrase,suite,y=70):
        t=max(mes(titre,12,ls=1.6),mes(texte,19)); w=t+46; X=240-(w+70)/2; i=s.uid('w'); h=52
        s.defs.append('<linearGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity=".82"/><stop offset=".72" stop-color="#0b0907" stop-opacity=".66"/><stop offset="1" stop-color="#0b0907" stop-opacity="0"/></linearGradient>'%i)
        s.para(X+66,y,w,h,'url(#%s)'%i); s.drapeau(X,y,68,h); s.txt(X+107,y+19,titre,12,OR,ls=1.6); s.txt(X+105.5,y+41,texte,19,CREME)
        X+=106; s.ombre(X+70,y+h+17,120,14,.5); s.txt(X,y+h+21,phrase,12.5,CREME); s.ombre(X+120,y+h+49,170,17,.6); s.choix([('X',suite),('O','Menu principal')],y+h+53,gauche=X)
    # --- dans le monde
    def but(s,x,y,dist,op=1): s.groupe(op); s.etoile(x,y,7.2,lt=1.4); s.txt(x,y+17,'%d m'%dist,10.5,OR,'middle'); s.fin()
    def but_bord(s,x,y,dist,sens):   # objectif hors de l'écran ; sens : 'g' ou 'd'
        k=1 if sens=='d' else -1; s.etoile(x,y,6.4,lt=1.4); s.poly([(x+k*16,y),(x+k*10.5,y-4.6),(x+k*10.5,y+4.6)],OR,1,NOIR,1.2,.6,' style="paint-order:stroke"'); s.txt(x,y+16,'%d m'%dist,10.5,OR,'middle')
    def nom_ami(s,x,y,nom,blesse=False):
        if blesse:
            s.rond(x,y-13,7,ROUGE,1,NOIR,1.2,.6); s.rect(x-1.3,y-17,2.6,8,BLANC); s.rect(x-4,y-14.3,8,2.6,BLANC)
        s.txt(x,y+4,nom,10.5,BLEU if not blesse else CREME,'middle')
    # --- textes
    def dialogue(s,qui,texte,c=BLEU,x=204,y=259,larg=226,T=12.5):
        phr=re.sub(r' ([!?:;])','\u00a0\\1',texte); mots=phr.split(' '); lignes=[]
        ph=re.findall(r'[^.!?…]+(?:\.{3}|[.!?…])+\s*',phr)   # deux phrases courtes : une par ligne
        if len(ph)==2 and mes((qui+' ' if qui else '')+phr,T)>larg and all(mes(q.strip(),T)+(mes(qui,T)+3 if not k and qui else 0)<=larg for k,q in enumerate(ph)): lignes=[q.strip() for q in ph]; mots=None
        if mots is not None:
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
    def avis(s,titre,texte,x=12,y=30,c=OR,op=1):
        t=max(mes(titre,10,ls=1.2),mes(texte,14)); h=29; w=t+34; i=s.uid('v'); s.groupe(op)
        s.defs.append('<linearGradient id="%s"><stop offset="0" stop-color="#0b0907" stop-opacity=".78"/><stop offset=".7" stop-color="#0b0907" stop-opacity=".62"/><stop offset="1" stop-color="#0b0907" stop-opacity="0"/></linearGradient>'%i)
        s.para(x+38,y,w,h,'url(#%s)'%i); s.drapeau(x,y,38,h); s.txt(x+61,y+10.8,titre,10,c,ls=1.2); s.txt(x+60,y+24.8,texte,14,CREME); s.fin()
    def etape(s,texte,x=12,y=72,op=1):   # petite ligne : point de contrôle enregistré
        w=mes(texte,10)+20; s.groupe(op); s.ombre(x+w/2,y-3.5,w*.8,13,.5); s.para(x+15,y-6.4,9.8,4.4,OR,1,NOIR,1.2,.45); s.txt(x+31,y,texte,10,CREME); s.fin()
    def invite(s,touche,texte,x=240,y=176,c=CREME,op=1):   # une action possible : bouton + mot
        w=mes(texte,12.5); tw=max(15,mes(touche,9.5)+9); t=w+tw+6; X=x-t/2; s.groupe(op); s.ombre(x,y-4,t*.72,15,.5)
        s.add('<rect x="%s" y="%s" width="%s" height="14" rx="%s" fill="#0b0907" fill-opacity=".78" stroke="%s" stroke-width="1"/>'%(f(X),f(y-10.8),f(tw),'7' if tw<17 else '3.6',c)); s.txt(X+tw/2,y-.4,touche,9.5,c,'middle',ombre=0); s.txt(X+tw+6,y+.4,texte,12.5,c); s.fin()
    # --- situations particulières
    def portes(s,etat,actif=(),moi=(0,0),x=413,y=47,c=46):
        '''plan du camp, nord en haut ; etat = (nord, est, sud, ouest) sur 100 ; actif = {porte: temps restant} ; (x,y) = coin haut gauche du carré'''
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
            yy=y+13+k*27; col=ROUGE if etat[g]<=40 else OR; s.txt(x-12,yy,'PORTE '+NOMS[g],10,CREME,'end',ls=.4); s.txt(x-12,yy+16.5,t,17,col,'end','osw',600)
    def forces(s,part,x=468,y=37,w=100):   # rapport de forces RDC / M23
        h=6.6; lm=mes('M23',10,ls=.4); X=x-lm-6-w-h*BIAIS; s.txt(X-5,y+6.7,'RDC',10,BLEU,'end',ls=.4); s.txt(x,y+6.7,'M23',10,ROUGE,'end',ls=.4); s.para(X,y,w,h,NOIR,.5,NOIR,1.5,.4); k=w*part
        s.para(X,y,k-1.4,h,BLEU); s.para(X+k+1.4,y,w-k-1.4,h,ROUGE); s.para(X+k-1.1-1.2,y-2.4,2.4,h+4.8,CREME,1,NOIR,1,.6)
    def ruban(s,armes,choix,y=150):
        '''liste des armes, croix du haut maintenue : le jeu continue derrière'''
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
    def vehicule(s,vitesse,pv,x=468,y=262,nom='CAMION',img='camion_c',ratio=186/484,larg=70):
        '''au volant, le véhicule prend la place de l'arme'''
        c=vie_couleur(pv); s.ombre(x-46,y-22,104,42,.42); hh=larg*ratio; s.image(img,x-larg,y-22.5-hh,larg,hh); X=x-larg-7; t='km/h'; s.txt(X,y-24,t,12.5,CREME,'end',op=.9); s.txt(X-mes(t,12.5)-4,y-24,str(vitesse),29,CREME,'end','osw',700)
        W=126; pas=W/10
        for i in range(10):
            plein=max(0,min(1,(pv-i*10)/10)); s.para(x-W-3+i*pas,y-17,pas-1.8,5.4,NOIR,.5,NOIR,1.4,.35)
            if plein: s.para(x-W-3+i*pas,y-17,(pas-1.8)*plein,5.4,c)
        s.txt(x,y+.5,nom,11,CREME,'end',op=.95); s.txt(x-W-1,y+.5,str(pv),13,c if pv<=25 else CREME,police='osw',gras=600)
    def quartiers(s,l,x=468,y=39,cle=()):   # défense d'une ville : cinq quartiers à tenir
        ws=[max(27,mes(nom,9.4)+4) for nom,_ in l]; X=x-sum(ws)-2*(len(l)-1)-2.5
        for k,(nom,t) in enumerate(l):
            w=ws[k]; c=VERT if t>=80 else OR if t>=40 else ROUGE; s.para(X,y,w,5,NOIR,.5,NOIR,1.4,.35); s.para(X,y,w*t/100,5,c); s.txt(X+w/2+1,y+15.4,nom,9.4,c if k in cle else CREME,'middle'); X+=w+2
    def joueurs(s,l,x=12,y=66):
        for k,(nom,n,etat) in enumerate(l):
            yy=y+k*13.5; c={'moi':CREME,'ok':BLEU,'terre':ROUGE}[etat]; s.para(x,yy-8.2,5,8.6,c,1,NOIR,1.2,.45); s.txt(x+15,yy,nom,10.5,c); s.txt(x+15+max(52,mes(nom,10.5)+8),yy,str(n),12,CREME,police='osw',gras=600)
