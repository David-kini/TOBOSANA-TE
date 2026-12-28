# -*- coding: utf-8 -*-
# Version téléphone (application Android, écran 20:9) : mêmes pièces, mais rangées loin des pouces
import sys, os, subprocess; sys.path.insert(0,'/tmp/w/hud'); os.chdir('/tmp/w/hud')
from hud import *
W=604
def bouton(h,x,y,r,quoi,c=CREME,fond=NOIR,op=.34,trait=.8,ep=1.1):
    h.rond(x,y,r,fond,op,c,ep,trait); k=r/18; h.groupe(1,'translate(%s %s) scale(%s)'%(f(x),f(y),f(k)))
    if quoi=='tirer':   # balle penchée
        h.groupe(1,'rotate(45)'); h.chemin('M-4 12 V-3 C-4 -8 -1.6 -12.6 0 -14 C1.6 -12.6 4 -8 4 -3 V12Z',CREME,1,NOIR,1.2,.5,' style="paint-order:stroke"'); h.chemin('M-4 -2.4 H4 M-4 8.4 H4','none',1,NOIR,1.4,.7); h.fin()
    if quoi=='viser':
        h.rond(0,0,7.6,'none',1,CREME,1.8); h.rond(0,0,1.5,CREME)
        for a in(0,90,180,270): h.chemin('M0 -11 V-5','none',1,CREME,1.8,1,' transform="rotate(%d)"'%a)
    if quoi=='charger':
        h.chemin('M7.6 -4.2 A8.7 8.7 0 1 0 8.7 1.6','none',1,CREME,2.1); h.chemin('M9.4 -9.6 L8.9 -2.3 L2.2 -5.2Z',CREME)
    if quoi=='accroupi': h.fin(); h.groupe(1,'translate(%s %s) scale(%s)'%(f(x-1.2*k),f(y+7.4*k),f(k*1.35))); h.posture(0,0,'accroupi')
    if quoi=='grenade': h.grenade(-6.4,-8.6,17)
    if quoi=='pause': h.rect(-4.6,-6.4,3.2,12.8,CREME); h.rect(1.4,-6.4,3.2,12.8,CREME)
    if quoi=='courir': h.chemin('M-6 -4.5 L0 -10.5 L6 -4.5 M-6 2.5 L0 -3.5 L6 2.5','none',1,CREME,2)
    h.fin()
def telephone(h,guide=True):
    # haut gauche : radar, puis vie et objectif juste à côté
    h.ombre(80,12,230,86,.36); h.ombre(W-40,8,150,64,.3)
    X=58
    h.radar(cap=180,m23=[(0,10),(12,24),(-9,21)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22)],but=(-1,14),x=X,y=43,R=31,alerte=True)
    h.sante(78,x=X+42,y=10); h.objectif('Tiens le carrefour',1,plus='4/9 à l’abri',picto='maison',x=X+42,y=39)
    # haut droite : la bataille, à gauche du bouton pause
    h.bataille(8,vague=(2,3),habitants=(2,3),x=W-62); bouton(h,W-34,24,12.5,'pause')
    # bas : l'arme au milieu, entre les deux pouces ; on la touche pour en changer
    h.arme('ak','AK-47',22,120,30,x=W/2+74,y=262)
    # pouce gauche
    h.rond(92,196,40,NOIR,.22,CREME,1.1,.5); h.rond(102,184,18,CREME,.62,NOIR,1,.3); bouton(h,92,139,9.5,'courir',op=.2,trait=.5)
    # pouce droit
    bouton(h,W-74,204,27,'tirer',ROUGE,'#c9321f',.52,1,1.6); bouton(h,W-134,222,17,'charger'); bouton(h,W-122,176,17,'grenade'); h.txt(W-108,196,'2',11.5,CREME,police='osw',gras=600)
    bouton(h,W-76,150,19,'viser'); bouton(h,W-30,164,14.5,'accroupi')
    h.viseur(9,x=W/2,y=136)
FOND='viseh/14.4.png'
def page(fond=FOND,cadre=False):
    H=Hud(); telephone(H); svg=H.svg().replace('viewBox="0 0 480 272" width="480"','viewBox="0 0 %d 272" width="%d"'%(W,W)).replace('width="480" height="272" fill="url','width="%d" height="272" fill="url'%W)
    hh=W*272/480; return '''<!DOCTYPE html><html><meta charset="utf-8"><style>
@font-face{font-family:Oswald;src:url(/tmp/w/actuel/Oswald-Variable.ttf);font-weight:200 700}
@font-face{font-family:Barlow;src:url(/tmp/w/actuel/Barlow-SemiBold.ttf);font-weight:500 700}
*{margin:0;padding:0}body{width:%dpx;height:272px;overflow:hidden;background:#000;position:relative}
img.f{position:absolute;left:0;top:%spx;width:%dpx;height:%spx}svg{position:absolute;left:0;top:0}</style><img class="f" src="file:///tmp/w/hd/%s">%s</html>'''%(W,f(-(hh-272)*.52),W,f(hh),fond,svg.replace('assets/','/tmp/w/hud/assets/'))
if __name__=='__main__':
    open('sortie/telephone.html','w').write(page())
    subprocess.run(['google-chrome','--headless=new','--no-sandbox','--disable-gpu','--hide-scrollbars','--allow-file-access-from-files','--disable-background-networking','--disable-component-update','--user-data-dir=/tmp/w/chrome_tel','--force-device-scale-factor=4','--window-size=%d,272'%W,'--screenshot=/tmp/w/hud/sortie/telephone.png','--virtual-time-budget=2500','file:///tmp/w/hud/sortie/telephone.html'],stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
