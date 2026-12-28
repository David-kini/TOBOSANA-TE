# -*- coding: utf-8 -*-
# Deux autres styles possibles, sur la même scène et avec les mêmes informations
import sys; sys.path.insert(0,'/tmp/w/hud')
from hud import *
import math
def arc(x,y,r,a0,a1):
    p=lambda a:(x+math.sin(math.radians(a))*r,y-math.cos(math.radians(a))*r); g=1 if abs(a1-a0)>180 else 0; q0,q1=p(a0),p(a1)
    return 'M%s %s A%s %s 0 %d %d %s %s'%(f(q0[0]),f(q0[1]),f(r),f(r),g,1 if a1>a0 else 0,f(q1[0]),f(q1[1]))
BUTT=' style="stroke-linecap:butt"'
def medaillon(h):
    """B : deux cadrans ronds, tout est en bas"""
    h.ombre(20,250,150,110,.42); h.ombre(460,250,150,110,.42)
    pv,perdu=78,10; x,y=52,217; R=30; c=vie_couleur(pv)
    h.radar(cap=180,m23=[(4,9),(-9,12),(6,25),(-34,2)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22),(-17,26)],but=(-1,12),x=x,y=y,R=R)
    n=20; A0,A1=-140,140; pas=(A1-A0)/n
    for i in range(n):
        a0=A0+i*pas+1.1; a1=A0+(i+1)*pas-1.1; v=(i+1)*100/n; col=c if v<=pv+2 else BLANC if v<=pv+perdu else None
        h.chemin(arc(x,y,R+7.5,a0-.6,a1+.6),'none',1,NOIR,8,.55,BUTT)
        h.chemin(arc(x,y,R+7.5,a0,a1),'none',1,col or CREME,5.4,1 if col else .22,BUTT)
    h.ombre(x,y+R+13,24,10,.8); h.goutte(x-14,y+R+6,11.5,pv,c); h.txt(x-6.5,y+R+17.4,str(pv),14,CREME,police='osw',gras=600)
    # à droite : le chargeur en cadran
    X,Y=426,217; r=30; b,ch=22,30; h.add('<circle cx="%s" cy="%s" r="%s" fill="#0b0907" fill-opacity=".42"/>'%(X,Y,r)); pas=(A1-A0)/ch
    for i in range(ch):
        a0=A0+i*pas+1; a1=A0+(i+1)*pas-1; ok=i<b
        h.chemin(arc(X,Y,r+7.5,a0-.7,a1+.7),'none',1,NOIR,8,.5,BUTT); h.chemin(arc(X,Y,r+7.5,a0,a1),'none',1,CREME,5.4,1 if ok else .2,BUTT)
    h.txt(X,Y+5.5,str(b),30,CREME,'middle','osw',700); h.txt(X,Y+20,'120',13,CREME,'middle','osw',500,.85)
    h.ombre(X,Y-52,62,18,.4); h.image('ak',X-36,Y-r-34,72,23.2); h.txt(X-r-13,Y+44,'AK-47',11,CREME,'end',op=.95)
    h.grenade(X-15.5,Y+r+1.6,10.5); h.txt(X-5.6,Y+r+11.6,'2',12.5,CREME,police='osw',gras=600); h.bombe(X+4.5,Y+r+1.6,10.5); h.txt(X+16,Y+r+11.6,'3',12.5,CREME,police='osw',gras=600)
    h.ombre(40,8,190,56,.3); h.ombre(450,8,150,66,.3)
    h.objectif('Tiens le carrefour',1,plus='4/9 à l’abri',picto='maison',y=22); h.bataille(8,vague=(2,3),habitants=(2,3))
    h.viseur(9); h.but(230,93,12); h.dialogue('Habitante :','Ils reviennent par le marché !',c=CREME,x=214)

def plaque(h,x,y,w,hh,op=.5,coupe=6,cote='d',accent=None):
    p=[(x,y),(x+w-coupe,y),(x+w,y+coupe),(x+w,y+hh),(x+coupe,y+hh),(x,y+hh-coupe)] if cote=='d' else [(x+coupe,y),(x+w,y),(x+w,y+hh-coupe),(x+w-coupe,y+hh),(x,y+hh),(x,y+coupe)]
    h.poly(p,NOIR,op,CREME,.7,.42)
    if accent: h.rect(x if cote=='d' else x+w-2,y+(0 if cote=='d' else 0),2,hh-coupe,accent)
def plaques(h):
    """C : plaques sombres à coins coupés, bordures fines"""
    pv,perdu=78,10; c=vie_couleur(pv)
    plaque(h,10,8,146,20); h.rect(18,15.4,2.6,6.6,c); h.rect(16,17.4,6.6,2.6,c)
    X=28; W=92; h.rect(X,14.6,W,7,CREME,.16); h.rect(X,14.6,W*(pv+perdu)/100,7,BLANC,.92); h.rect(X,14.6,W*pv/100,7,c)
    for i in range(1,10): h.rect(X+W*i/10-.4,14.6,.8,7,NOIR,.55)
    h.txt(148,23.6,str(pv),15,CREME,'end','osw',600,ombre=0)
    plaque(h,10,32,146,31,accent=OR); h.txt(18,44.2,'Tiens le carrefour',12,OR,ombre=0)
    for i in range(3): h.rect(18+i*11,51.6,8.6,4,OR if i<1 else CREME,1 if i<1 else .25)
    h.maison(54,48.8,8.2); h.txt(66,57.2,'4/9 à l’abri',9.8,CREME,ombre=0)
    plaque(h,366,8,104,55,cote='g',accent=ROUGE); h.txt(376,24.4,'M23',12.5,CREME,ombre=0,ls=.4); h.losange(436,20,4.8); h.txt(463,27.6,'8',21,CREME,'end','osw',700,ombre=0)
    h.txt(376,40.4,'VAGUE',9.6,CREME,ombre=0,op=.85,ls=.4)
    for i in range(3): h.rect(430+i*11.6,34.6,9.4,4.6,CREME,.95 if i<2 else .22)
    h.txt(376,55,'HABITANTS',9.6,CREME,ombre=0,op=.85,ls=.4)
    for i in range(3): h.personne(435+i*11.6,45.6,10,CREME if i<2 else ROUGE,1,i==2)
    # radar carré à coins coupés
    x,y,q=43,230,31; p=[(x-q+7,y-q),(x+q-7,y-q),(x+q,y-q+7),(x+q,y+q-7),(x+q-7,y+q),(x-q+7,y+q),(x-q,y+q-7),(x-q,y-q+7)]
    h.poly(p,NOIR,.5,CREME,.7,.42); i=h.uid('k'); h.defs.append('<clipPath id="%s"><polygon points="%s"/></clipPath>'%(i,' '.join('%s,%s'%(f(a),f(b)) for a,b in p))); h.add('<g clip-path="url(#%s)">'%i)
    h.chemin('M%s %s L%s %s L%s %sZ'%(x,y,x-24,y-38,x+24,y-38),CREME,.13); h.rond(x,y,15.5,'none',1,CREME,.5,.4); h.chemin('M%s %s H%s M%s %s V%s'%(x-q,y,x+q,x,y-q,y+q),'none',1,CREME,.4,.22); K=31/50
    pt=lambda a:(x+a[0]*K,y-a[1]*K); h.etoile(*pt((-1,12)),4.6)
    for a in[(-20,20),(-24,22),(-17,26)]: h.rond(*pt(a),1.6,CREME)
    for a in[(-14,-9),(9,-14)]: u,v=pt(a); h.rect(u-1.9,v-1.9,3.8,3.8,BLEU)
    for a in[(4,9),(-9,12),(6,25),(-34,2)]: h.losange(*pt(a),3)
    h.fin(); h.poly([(x,y-5),(x+3.7,y+4),(x,y+2),(x-3.7,y+4)],BLANC,1,NOIR,1,.8)
    # arme
    plaque(h,330,210,140,52,.56,cote='g'); h.image('ak',392,214,72,23); h.txt(338,239.5,'22',25,CREME,police='osw',gras=700,ombre=0); h.txt(338+mes('22',25,'osw',700)+3,239.5,'/120',11.5,CREME,police='osw',gras=500,ombre=0,op=.85)
    for i in range(30): h.rect(338+i*4.2,243.6,2.9,4.6,CREME,.95 if i<22 else .2)
    h.grenade(338,250.2,9.6); h.txt(347.5,259,'2',11,CREME,police='osw',ombre=0); h.bombe(358,250.2,9.6); h.txt(368.6,259,'3',11,CREME,police='osw',ombre=0); h.txt(464,258.8,'AK-47',10.5,CREME,'end',ombre=0)
    h.viseur(9); h.but(230,93,12); w=mes('Habitante : Ils reviennent par le marché !',12)+18; plaque(h,204-w/2,244,w,18,.5); h.txt(204,257,'Habitante : Ils reviennent par le marché !',12,CREME,'middle',ombre=0)
