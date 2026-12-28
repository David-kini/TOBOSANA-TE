# -*- coding: utf-8 -*-
import sys, subprocess, os
sys.path.insert(0,'/tmp/w/hud'); os.chdir('/tmp/w/hud')
from hud import *
HD='/tmp/w/hd/'
SC={}
def scene(nom,fond,titre='',sous=''):
    def d(fn): SC[nom]=(fond,titre,fn,sous); return fn
    return d
def coins(h,hg=.34,hd=.34):
    if hg: h.ombre(40,8,190,70,hg)
    if hd: h.ombre(450,8,150,74,hd)

@scene('combat','grp/15.0.png','En plein combat','Chaque coin répond à une question.')
def _(h):
    coins(h); h.sante(78,perdu=10); h.objectif('Tiens le carrefour',1,plus='4/9 à l’abri',picto='maison')
    h.bataille(8,vague=(2,3),habitants=(2,3))
    h.radar(cap=180,m23=[(4,9),(-9,12),(6,25),(-34,2)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22),(-17,26)],but=(-1,12),alerte=True)
    h.arme('ak','AK-47',22,120,30,grenades=2,bombes=3)
    h.viseur(9); h.but(230,93,12)
    h.dialogue('Habitante :','Ils reviennent par le marché !',c=CREME)

@scene('apres','grp/15.0.png','Après','')
def _(h):
    coins(h); h.sante(100); h.avis('NOUVEL OBJECTIF','Tiens le carrefour'); h.etapes(27,66,0,3,'0/9 à l’abri','maison')
    h.bataille(8,habitants=(3,3))
    h.radar(cap=180,m23=[(4,9),(-4,11),(2,14),(-34,2)],but=(-1,12),alerte=True)
    h.arme('ak','AK-47',30,150,30,grenades=2); h.viseur(9); h.but(230,93,12)
    h.dialogue('Habitante :','Ils reviennent par le marché ! Où est-ce qu’on va ?',c=CREME)

@scene('calme','v11/38.0.png','Quand c’est calme','Presque tout s’efface, tu vois la ville.')
def _(h):
    h.radar(cap=20,m23=[],amis=[(-12,14)],civils=[(3,16),(-6,20)],but=(1,44),op=.85)
    h.arme('ak','AK-47',30,150,30,op=.62); h.viseur(6,op=.75); h.but(236,96,64)

@scene('visee','viseh/14.8.png','Tu touches un ennemi','Le viseur devient rouge et une croix confirme.')
def _(h):
    coins(h); h.sante(78); h.objectif('Tiens le carrefour',1,plus='4/9 à l’abri',picto='maison')
    h.bataille(7,vague=(2,3),habitants=(2,3))
    h.radar(cap=180,m23=[(0,6),(12,24),(-9,21)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22)],but=(-1,12),alerte=True)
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
    h.radar(cap=180,m23=[(0,3),(16,9),(-9,21)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22)],but=(-1,12),alerte=True)
    h.arme('ak','AK-47',5,120,30,grenades=2,bombes=3,etat='bas'); h.viseur(9); h.tir_recu(62); h.invite('SELECT','Recharge',y=205)

ARMES=[('machette','Machette',''),('pistolet','Pistolet','8/48'),('scorpion','Scorpion','20/120'),('ak','AK-47','30/150'),('pompe','Fusil à pompe','7/35'),('svd','Dragunov','10/40'),('vss','VSS','10/40')]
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

@scene('lunette','l_svd/14.2.png','Dans la lunette du Dragunov','Le chevron devient rouge quand un ennemi est dessous.')
def _(h):
    h.lunette(True,ROUGE,27); h.sante(78); h.objectif('Tiens le carrefour',1); h.bataille(7)
    h.radar(cap=180,m23=[(0,27),(9,33),(-9,38)],amis=[(-14,-9),(9,-14)],civils=[(-20,20),(-24,22)],but=(-5,41))
    h.arme('svd','Dragunov',8,40,10,grenades=2,bombes=3)

@scene('tombe','c_marche/15.4.png','Tu tombes','Le jeu reste visible derrière, deux choix clairs.')
def _(h): h.tombe(2)

@scene('victoire','c_vide/14.4.png','Mission terminée','Le drapeau revient en grand.')
def _(h): h.victoire('MISSION 01 TERMINÉE','Les premiers assaillants sont repoussés','Patrick tient bon.','Mission suivante')

import styles
SC['style_b']=('grp/15.0.png','Deux cadrans',styles.medaillon,''); SC['style_c']=('grp/15.0.png','Plaques',styles.plaques,'')

def page(nom,fond=None,w=480,h=272):
    fo,t,fn,_s=SC[nom]; H=Hud(); fn(H); fo=fond or fo
    src='/tmp/w/vues/'+fo if fo.startswith('hd2/') else HD+fo
    return '''<!DOCTYPE html><html><meta charset="utf-8"><style>
@font-face{font-family:Oswald;src:url(/tmp/w/actuel/Oswald-Variable.ttf);font-weight:200 700}
@font-face{font-family:Barlow;src:url(/tmp/w/actuel/Barlow-Medium.ttf);font-weight:500}
@font-face{font-family:Barlow;src:url(/tmp/w/actuel/Barlow-SemiBold.ttf);font-weight:600 700}
*{margin:0;padding:0}body{width:480px;height:272px;overflow:hidden;background:#000;position:relative}
img.f{position:absolute;left:0;top:0;width:480px;height:272px}svg{position:absolute;left:0;top:0;display:block}</style>
<img class="f" src="%s">%s</html>'''%('file://'+src,H.svg())
def rendre(noms,ech=4):
    ps=[]
    for n in noms:
        p='/tmp/w/hud/sortie/%s.html'%n; open(p,'w').write(page(n).replace('assets/','/tmp/w/hud/assets/'))
        ps.append(subprocess.Popen(['google-chrome','--headless=new','--no-sandbox','--disable-gpu','--hide-scrollbars','--allow-file-access-from-files','--disable-background-networking','--disable-component-update','--user-data-dir=/tmp/w/chrome_%s'%n,'--force-device-scale-factor=%d'%ech,'--window-size=480,272','--screenshot=/tmp/w/hud/sortie/%s%s.png'%(n,'' if ech==4 else '_x%d'%ech),'--virtual-time-budget=2500','file://'+p],stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL))
        if len(ps)>=4: ps.pop(0).wait()
    for p in ps: p.wait()
if __name__=='__main__': rendre(sys.argv[1:] or [n for n in SC if os.path.exists(('/tmp/w/vues/' if SC[n][0].startswith('hd2') else HD)+SC[n][0])])
