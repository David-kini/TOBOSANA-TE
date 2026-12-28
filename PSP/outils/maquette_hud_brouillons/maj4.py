# -*- coding: utf-8 -*-
p='/tmp/w/hud/hud.py'; s=open(p,encoding='utf-8').read()
i=s.index("    def objectif("); j=s.index("    def bataille(")
s=s[:i]+'''    def objectif(s,t,faits=None,total=3,x=12,y=38,op=1,plus=None,picto=None):
        s.groupe(op); s.etoile(x+4.9,y-4.2,5.4); s.txt(x+15,y,t,12.5,OR); s.etapes(x+15,y+7.2,faits,total,plus,picto); s.fin()
    def etapes(s,X,yy,faits=None,total=3,plus=None,picto=None):
        if faits is not None:
            for i in range(total): s.para(X+i*13,yy,9.8,4.4,OR if i<faits else NOIR,1 if i<faits else .5,NOIR,1.2,.4)
            X+=total*13+6
        if plus:
            if picto=='maison': s.maison(X,yy-2.2,8.6); X+=12.5
            s.txt(X,yy+5.8,plus,10,CREME)
'''+s[j:]
open(p,'w',encoding='utf-8').write(s)
q='/tmp/w/hud/scenes.py'; t=open(q,encoding='utf-8').read()
t=t.replace("but=(-5,15),alerte=True)","but=(-1,12),alerte=True)").replace("h.viseur(9); h.but(150,140,12)\n    h.dialogue('Habitante :','Ils reviennent par le marché !',c=CREME)","h.viseur(9); h.but(230,93,12)\n    h.dialogue('Habitante :','Ils reviennent par le marché !',c=CREME)")
if "scene('apres'" not in t:
    t=t.replace("@scene('calme'","""@scene('apres','grp/15.0.png','Après','')
def _(h):
    coins(h); h.sante(100); h.avis('NOUVEL OBJECTIF','Tiens le carrefour'); h.etapes(27,66,0,3,'0/9 à l’abri','maison')
    h.bataille(8,habitants=(3,3))
    h.radar(cap=180,m23=[(4,9),(-4,11),(2,14),(-34,2)],but=(-1,12),alerte=True)
    h.arme('ak','AK-47',30,150,30,grenades=2); h.viseur(9); h.but(230,93,12)
    h.dialogue('Habitante :','Ils reviennent par le marché ! Où est-ce qu’on va ?',c=CREME)

@scene('calme'""",1)
open(q,'w',encoding='utf-8').write(t)
r='/tmp/w/hud/styles.py'; u=open(r,encoding='utf-8').read(); u=u.replace("but=(-5,15)","but=(-1,12)").replace("h.but(150,140,12)","h.but(230,93,12)").replace("pt((-5,15))","pt((-1,12))"); open(r,'w',encoding='utf-8').write(u)
v='/tmp/w/hud/tel.py'; u=open(v,encoding='utf-8').read(); u=u.replace("but=(-5,15)","but=(-1,14)"); open(v,'w',encoding='utf-8').write(u)
b='/tmp/w/hud/planches.py'; u=open(b,encoding='utf-8').read()
i=u.index("def p_avant_apres"); j=u.index("def p_styles")
u=u[:i]+'''def p_avant_apres():
    rendre('avant_apres','<h1>Avant, après</h1><p>La même seconde du jeu, avec les mêmes informations.</p><div class="e"><img src="/tmp/w/hd/grph/15.0.png"><div class="t"><h2 style="color:#ff7d70">Le HUD actuel</h2><p>Huit cases sombres, une arme en rectangles, 12 m écrit deux fois, deux messages au milieu de la vue.</p></div></div><div class="e"><img src="%sapres.png"><div class="t"><h2 style="color:#b6dc74">Notre maquette</h2><p>Plus de case. On voit la rue et le ciel, et chaque information garde toujours la même place.</p></div></div>'%SO)
def p_ecrans():
    rendre('ecrans_1','<h1>Pendant le combat</h1><p>De vraies images du jeu, avec le nouveau HUD dessiné dessus.</p>'+''.join(ecran(n) for n in('visee','touche','mire','armes')))
    rendre('ecrans_2','<h1>Pendant l’histoire</h1><p>Le HUD parle quand il faut, et se tait le reste du temps.</p>'+''.join(ecran(n) for n in('objectif','calme','nuit','prologue')))
    rendre('ecrans_3','<h1>Selon la mission</h1><p>Les mêmes pièces, rangées de la même façon partout.</p>'+''.join(ecran(n) for n in('portes','camion','defense')))
'''+u[j:]
u=u.replace("vie(*a),4.02)","vie(*a),3.1)").replace("piece(120,24,vie","piece(156.4,26,vie").replace("piece(120,24,lambda h:(h.posture(24,20,'accroupi'),h.posture(76,20,'couche')),4.02)","piece(156.4,26,lambda h:(h.posture(44,21,'accroupi'),h.posture(104,21,'couche')),3.1)")
u=u.replace("def ar(**k): return lambda h:h.arme(x=135,y=57,**k)","def ar(**k): return lambda h:h.arme(x=149,y=57,**k)").replace("piece(140,62,ar(**a),3.44)","piece(156.4,62,ar(**a),3.1)")
u=u.replace("'Conduis les familles au camion',x=6","'Tiens le carrefour',x=6")
i=u.index("+c(piece(140,62,lambda h:h.vehicule(42,63"); j=u.index("+'</div></div>'\n    rendre('pieces'")
u=u[:i]+"+c(piece(156.4,62,lambda h:h.vehicule(42,63,x=149,y=57),3.1),'Au volant du camion')+c(piece(156.4,62,lambda h:(h.tir_recu(-70,x=78,y=31,r=17,ouv=34),h.tir_recu(110,x=78,y=31,r=17,ouv=34),h.viseur(4,x=78,y=31)),3.1),'L’arc rouge montre d’où on te tire dessus')"+u[j:]
u=u.replace("lambda h:h.portes((38,100,84,62),actif={0:'0:42'},moi=(0,.4),x=84,y=20,c=46),3.44)","lambda h:h.portes((38,100,84,62),actif={0:'0:42'},moi=(0,.4),x=94,y=20,c=46),3.1)").replace("piece(140,82,lambda h:h.portes","piece(156.4,82,lambda h:h.portes").replace("piece(140,82,lambda h:(h.bataille(24,vague=(3,5),habitants=(2,3),x=134,y=2),h.forces(.58,x=134,y=68)),3.44)","piece(156.4,82,lambda h:(h.bataille(24,vague=(3,5),habitants=(2,3),x=149,y=3),h.forces(.58,x=149,y=66)),3.1)")
open(b,'w',encoding='utf-8').write(u)
