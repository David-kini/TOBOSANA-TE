# -*- coding: utf-8 -*-
# Planches à montrer dans la discussion (1080 px de large, gros textes)
import sys, os, subprocess; sys.path.insert(0,'/tmp/w/hud'); os.chdir('/tmp/w/hud')
from hud import *
import scenes
SO='/tmp/w/hud/sortie/'
CSS='''@font-face{font-family:Oswald;src:url(/tmp/w/actuel/Oswald-Variable.ttf);font-weight:200 700}
@font-face{font-family:Barlow;src:url(/tmp/w/actuel/Barlow-Medium.ttf);font-weight:500}
@font-face{font-family:Barlow;src:url(/tmp/w/actuel/Barlow-SemiBold.ttf);font-weight:600 700}
*{margin:0;padding:0;box-sizing:border-box}body{width:1080px;background:#15110e;color:#f6eee1;font:500 32px/1.32 Barlow}
h1{font:700 66px/1.12 Oswald;padding:52px 48px 6px}h1+p{padding:0 48px 34px;color:#c9bca9;font-size:33px}
h2{font:600 44px/1.15 Oswald}img{display:block}
.e{margin-bottom:44px}.e>img{width:1080px}.e .t{padding:20px 48px 0}.e .t p{color:#c9bca9;font-size:32px;margin-top:4px}
.bande{height:10px;background:linear-gradient(100deg,#1788e0 0 36%,#ffc93c 36% 39%,#d9232b 39% 61%,#ffc93c 61% 64%,#1788e0 64%)}'''
def rendre(nom,corps,css='',large=1080,qual=88,haut=9000):
    open(SO+nom+'.html','w').write('<!DOCTYPE html><html><meta charset="utf-8"><style>%s%s</style><body><div class="bande"></div>%s</body></html>'%(CSS,css,corps.replace('assets/','/tmp/w/hud/assets/')))
    subprocess.run(['google-chrome','--headless=new','--no-sandbox','--disable-gpu','--hide-scrollbars','--allow-file-access-from-files','--disable-background-networking','--disable-component-update','--user-data-dir=/tmp/w/chrome_pl_'+nom,'--force-device-scale-factor=1','--window-size=%d,%d'%(large,haut),'--screenshot='+SO+nom+'_brut.png','--virtual-time-budget=4000','file://'+SO+nom+'.html'],stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
    from PIL import Image
    import numpy as np
    im=Image.open(SO+nom+'_brut.png').convert('RGB'); a=np.asarray(im); bg=np.array([0x15,0x11,0x0e]); l=np.where((np.abs(a.astype(int)-bg).max(-1)>6).any(1))[0][-1]
    im=im.crop((0,0,large,min(im.height,l+50))); im.save(SO+nom+'.jpg',quality=qual,subsampling=0); print(nom,im.size)
def ecran(n,titre=None,sous=None):
    return '<div class="e"><img src="%s%s.png"><div class="t"><h2>%s</h2><p>%s</p></div></div>'%(SO,n,titre or scenes.SC[n][1],sous or scenes.SC[n][3])
def piece(w,h,fn,ech,fond='#3a2a1f'):
    H=Hud(); fn(H); return '<div class="p" style="width:%dpx;height:%dpx;background:%s">%s</div>'%(w*ech,h*ech,fond,H.svg().replace('viewBox="0 0 480 272" width="480" height="272"','viewBox="0 0 %s %s" width="%d" height="%d"'%(f(w),f(h),w*ech,h*ech)))

def p_avant_apres():
    rendre('avant_apres','<h1>Avant, après</h1><p>La même seconde du jeu, avec les mêmes informations.</p><div class="e"><img src="/tmp/w/hd/grph/15.0.png"><div class="t"><h2 style="color:#ff7d70">Le HUD actuel</h2><p>Huit cases sombres, une arme en rectangles, 12 m écrit deux fois, deux messages au milieu de la vue.</p></div></div><div class="e"><img src="%sapres.png"><div class="t"><h2 style="color:#b6dc74">Notre maquette</h2><p>Plus de case. On voit la rue et le ciel, et chaque information garde toujours la même place.</p></div></div>'%SO)
def p_ecrans():
    rendre('ecrans_1','<h1>Pendant le combat</h1><p>De vraies images du jeu, avec le nouveau HUD dessiné dessus.</p>'+''.join(ecran(n) for n in('visee','touche','mire','armes')))
    rendre('ecrans_2','<h1>Pendant l’histoire</h1><p>Le HUD parle quand il faut, et se tait le reste du temps.</p>'+''.join(ecran(n) for n in('objectif','calme','nuit','prologue')))
    rendre('ecrans_3','<h1>Selon la mission</h1><p>Les mêmes pièces, rangées de la même façon partout.</p>'+''.join(ecran(n) for n in('portes','camion','defense')))
def p_styles():
    rendre('styles','<h1>Trois styles possibles</h1><p>Mêmes informations, trois façons de les dessiner.</p>'+ecran('combat','A. Le drapeau','Aucune case. Tout est penché comme la bande rouge du drapeau. La vie est une goutte de sang : c’est le sens de « makila ».')+ecran('style_b','B. Les deux cadrans','La vie entoure le radar, les balles entourent leur chiffre. Le haut de l’écran est plus vide, le bas est plus chargé.')+ecran('style_c','C. Les plaques','Des plaques sombres à coins coupés, comme un jeu militaire classique. Très lisible, mais cache plus le décor.'))
def p_tel():
    rendre('telephone','<h1>Sur téléphone</h1><p>Pour l’application Android : le radar monte en haut à gauche, l’arme passe au milieu, les coins du bas restent libres pour les pouces.</p>','',1080)

L=lambda t,s='':'<div class="l"><h2>%s</h2>%s</div>'%(t,'<p>%s</p>'%s if s else '')
def p_pieces():
    css='''.s{padding:0 48px 46px}.l{margin:0 0 18px}.l p{color:#c9bca9;font-size:31px;margin-top:2px}.p{border-radius:14px;overflow:hidden}.p svg{display:block}.g{display:grid;gap:14px 14px}.g3{grid-template-columns:repeat(3,1fr)}.g2{grid-template-columns:repeat(2,1fr)}.g4{grid-template-columns:repeat(4,1fr)}
    .c{font-size:30px;color:#e6dccb;padding:9px 4px 8px;line-height:1.22}h1+p{padding-bottom:40px}'''
    c=lambda pi,t:'<div>%s<div class="c">%s</div></div>'%(pi,t)
    def vie(pv,perdu=0,pos=None): return lambda h:h.sante(pv,perdu=perdu,x=6,y=5,posture=pos)
    t='<h1>Pièce par pièce</h1><p>Tout ce que le nouveau HUD sait montrer.</p>'
    t+='<div class="s">'+L('Ta vie','La goutte se vide et la barre change de couleur.')+'<div class="g g2">'+''.join(c(piece(156.4,26,vie(*a),3.1),b) for a,b in(((100,),'Vert : tout va bien'),((52,8),'Jaune : fais attention. Le blanc montre ce que tu viens de perdre'),((18,),'Rouge : ça clignote'),))+c(piece(156.4,26,lambda h:(h.posture(44,21,'accroupi'),h.posture(104,21,'couche')),3.1),'Accroupi ou couché, à côté du chiffre')+'</div></div>'
    def leg(h):
        h.radar(cap=332,m23=[(8,22),(16,30),(34,28)],amis=[(-14,-6),(12,-12)],civils=[(-20,14),(-24,18),(-17,20)],but=(-8,38),x=44,y=41,R=33)
        for k,(q,m) in enumerate((('toi','Toi'),('m23','M23'),('ami','FARDC et amis'),('civ','Habitants'),('but','Où aller'))):
            y=13+k*14.6; X=100
            if q=='toi': h.poly([(X,y-5),(X+3.7,y+4),(X,y+2),(X-3.7,y+4)],BLANC,1,NOIR,1.2,.8)
            if q=='m23': h.losange(X,y,4.4)
            if q=='ami': h.rect(X-3.6,y-3.6,7.2,7.2,NOIR,.55); h.rect(X-2.8,y-2.8,5.6,5.6,BLEU)
            if q=='civ': h.rond(X,y,2.6,CREME,1,NOIR,.8,.6)
            if q=='but': h.etoile(X,y,6)
            h.txt(X+12,y+4.2,m,12.5,CREME)
    t+='<div class="s">'+L('Le radar','Les couleurs sont les mêmes partout dans le jeu.')+piece(246,82,leg,4)+'</div>'
    def ar(**k): return lambda h:h.arme(x=149,y=57,**k)
    t+='<div class="s">'+L('Ton arme')+'<div class="g g2">'+''.join(c(piece(156.4,62,ar(**a),3.1),b) for a,b in((dict(n='ak',nom='AK-47',balles=30,reserve=150,grenades=4,bombes=3),'Chargeur plein'),(dict(n='ak',nom='AK-47',balles=5,reserve=150,grenades=4,bombes=3,etat='bas'),'Presque vide : rouge'),(dict(n='ak',nom='AK-47',balles=0,reserve=150,grenades=4,bombes=3,etat='recharge',recharge=.62),'Il recharge : la barre jaune se remplit'),(dict(n='pkp',nom='PKP',balles=100,reserve=None,chargeur=100,infini=True),'Mitrailleuse de l’hélicoptère : sans limite')))+'</div></div>'
    def vis(k):
        def d(h):
            if k==0: h.viseur(7,x=30,y=27)
            if k==1: h.viseur(7,ROUGE,x=30,y=27)
            if k==2: h.viseur(12,ROUGE,x=30,y=27); h.touche(x=30,y=27)
            if k==3: h.touche(x=30,y=27,mort=True)
        return d
    t+='<div class="s">'+L('Le viseur')+'<div class="g g4">'+''.join(c(piece(60,54,vis(k),3.9),b) for k,b in enumerate(('Normal','Un ennemi devant','Touché','Abattu')))+'</div></div>'
    t+='<div class="s">'+L('Les annonces','Trois secondes, puis elles deviennent la petite ligne jaune.')+piece(246,58,lambda h:(h.avis('NOUVEL OBJECTIF','Tiens le carrefour',x=6,y=7),h.etape('Partie sauvegardée',x=6,y=50)),4)+'</div>'
    def rec(h): h.recompenses()
    t+='<div class="s">'+L('Selon la mission')+'<div class="g g2">'+c(piece(156.4,82,lambda h:h.portes((38,100,84,62),actif={0:'0:42'},moi=(0,.4),x=94,y=20,c=46),3.1),'Le camp : quatre portes, celle du nord va céder')+c(piece(156.4,82,lambda h:(h.bataille(24,vague=(3,5),habitants=(2,3),x=149,y=3),h.forces(.58,x=149,y=66,w=80)),3.1),'M23 restants, vagues, habitants, et qui gagne')+c(piece(156.4,62,lambda h:h.vehicule(42,63,x=149,y=57),3.1),'Au volant du camion')+c(piece(156.4,62,lambda h:(h.tir_recu(62,x=60,y=33,r=34,ouv=30),h.viseur(6,x=60,y=33)),3.1),'L’arc rouge montre d’où on te tire dessus')+'</div></div>'
    rendre('pieces',t,css)
if __name__=='__main__':
    import concurrent.futures as cf
    J=dict(avant=p_avant_apres,ecrans=p_ecrans,styles=p_styles,pieces=p_pieces); q=sys.argv[1:] or list(J)
    with cf.ThreadPoolExecutor(4) as e: [r.result() for r in [e.submit(J[k]) for k in q]]
