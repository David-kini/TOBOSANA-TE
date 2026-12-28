# -*- coding: utf-8 -*-
# Rend chaque pictogramme de la maquette en PNG, 8 points par point de PSP, blanc à contour noir (le jeu met la couleur)
import sys, math, json, subprocess, os
sys.path.insert(0,'/tmp/w/hud')
import hud
from hud import *
hud.CREME=hud.BLANC=hud.ROUGE=hud.OR=hud.VERT='#ffffff'; hud.NOIR='#000000'
W='#ffffff'; N='#000000'; S={}
def ico(nom,w,h,fn):
    hh=Hud(); fn(hh); S[nom]=(w,h,hh.svg())
def goutte(h,x,y,H,plein):
    r=H*.74/2; e=.45 if plein else 0; cy=y+H-r; y0=y+e*2.2; r-=e
    d='M%s %s C%s %s %s %s %s %s A%s %s 0 0 1 %s %s C%s %s %s %s %s %s Z'%tuple(f(v) for v in (x,y0, x+r*.35,y+H*.28, x+r,y+H*.44, x+r,cy, r,r, x-r,cy, x-r,y+H*.44, x-r*.35,y+H*.28, x,y0))
    if plein: h.chemin(d,W)
    else: h.chemin(d,N,.55,N,1.9,.5); h.chemin(d,'none',1,W,.8,1)
ico('goutte_fond',13,16.5,lambda h:goutte(h,6.5,1.3,14,0)); ico('goutte_plein',13,16.5,lambda h:goutte(h,6.5,1.3,14,1))
ico('personne',12,13.5,lambda h:h.personne(6,1,11.5,W))
def barre(h):
    d='M%s %s L%s %s'%(f(6-11.5*.44),f(1+11.5),f(6+11.5*.44),f(1+11.5*.02)); h.chemin(d,'none',1,N,3,.8); h.chemin(d,'none',1,W,1.3)
ico('barre',13,14,barre)
ico('grenade',9.5,11.5,lambda h:h.grenade(1,1,9.5,W)); ico('bombe',9.5,11.5,lambda h:h.bombe(1,1,9.5,W))
ico('grenade_g',14,17.5,lambda h:h.grenade(1.2,1.2,15.2,W)); ico('bombe_g',15,17.5,lambda h:h.bombe(1.2,1.2,15.2,W))
def detonateur(h):
    st=' style="paint-order:stroke"'; h.chemin('M8.6 1.4 V7','none',1,N,2.8,.6); h.chemin('M8.6 1.4 V7','none',1,W,1.2)
    h.chemin('M2.4 6.2 H10 V17.4 H2.4Z',W,1,N,1.1,.62,st); h.rond(6.2,9.6,1.9,N,.8); h.chemin('M4 13.4 H8.4 M4 15.3 H8.4','none',1,N,.7,.7)
ico('detonateur',12.5,18.8,detonateur)
ico('maison',12,10.8,lambda h:h.maison(1.1,1,8.8,W)); ico('etoile',17,17,lambda h:h.etoile(8.5,8.9,7,W,1,N,1.5,.62))
ico('losange',13,13,lambda h:h.losange(6.5,6.5,5.2,W,1,N,1.1,.65)); ico('losange_p',9.5,9.5,lambda h:h.losange(4.75,4.75,3.3,W,1,N,1.1,.65))
def carre(h): h.rect(1.15,1.15,5.2,5.2,N,.58); h.rect(1.85,1.85,3.8,3.8,W)
ico('carre',7.5,7.5,carre); ico('rond',6.5,6.5,lambda h:h.rond(3.25,3.25,1.75,W,1,N,1.1,.62))
def moi(h): x,y=6,6.2; h.poly([(x,y-5),(x+3.7,y+4),(x,y+2),(x-3.7,y+4)],W,1,N,1.3,.8,' style="paint-order:stroke"')
ico('moi',12,12.5,moi)
ico('pointe',13,10.5,lambda h:h.poly([(6.5,1.6),(11.4,9),(6.5,7.2),(1.6,9)],W,1,N,1.4,.62,' style="paint-order:stroke"'))
ico('accroupi',16,15,lambda h:h.posture(7,13.5,'accroupi',W)); ico('couche',22,8,lambda h:h.posture(10.5,6.6,'couche',W))
def croix(h): h.chemin('M3.6 1.2 h2.6 v2.4 h2.4 v2.6 h-2.4 v2.4 h-2.6 v-2.4 h-2.4 v-2.6 h2.4Z',W,1,N,1.1,.6,' style="paint-order:stroke"')
ico('croix',9.8,9.8,croix)
def bande(ep,ct,op): return lambda h:(h.rect(1.5-ct,1.5-ct,12+2*ct,ep+2*ct,N,op),h.rect(1.5,1.5,12,ep,W))
ico('bande',15,8.4,bande(5.4,.9,.58)); ico('trait',15,4,bande(1.0,.75,.42))
def cases(n,pas,l,H,ct=1.4,op=.58):
    def g(h):
        for i in range(n): h.para(1+i*pas,1,l,H,W,1,N,ct,op,' style="paint-order:stroke"')
    return g
ico('cases_vie',10*9.7+3.6,8.4,cases(10,9.7,8,6.2)); ico('cases_etape',6*13+3,6.6,cases(6,13,9.8,4.4,1.3,.6))
for n,nom in((30,'balles_30'),(20,'balles_20'),(10,'balles_10')):
    pas=84/n; ico(nom,84+3.4,5.8,cases(n,pas,pas-min(1.4,pas*.32),3.8,1.1,.55))
json.dump(S,open('icones.json','w'))
page='<!doctype html><style>*{margin:0}body{background:transparent}div{position:absolute;overflow:hidden}svg{position:absolute;left:0;top:0}</style>'
y=0; L=[]
for n,(w,h,s) in S.items():
    w2=math.ceil(w*2)/2; h2=math.ceil(h*2)/2; page+='<div id="%s" style="left:0;top:%spx;width:%spx;height:%spx">%s</div>'%(n,y,w2,h2,s); L.append((n,0,y,w2,h2)); y+=math.ceil(h2)+4
# le drapeau (couleurs à lui)
import importlib; importlib.reload(hud); h=hud.Hud(); h.drapeau(2,2,38,29); page+='<div id="drapeau" style="left:0;top:%spx;width:57px;height:33px">%s</div>'%(y,h.svg()); L.append(('drapeau',0,y,57,33)); y+=40
open('icones.html','w').write('<html><body style="width:480px;height:%dpx">'%y+page); json.dump(L,open('liste.json','w')); print(len(L),y)
