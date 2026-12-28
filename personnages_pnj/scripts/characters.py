from npc import *
def W(n): return n  # alias
CHARS={}
def char(name,**cfg):
    def deco(f): CHARS[name]=(cfg,f); return f
    return deco
F=lambda **k:k

# ===================== 10 personnages importants =====================
@char('eve',morph=F(Female=1,Afro=0.75,Young=0.3,Skinny=0.15),height=1.64,dark=0.70,titre='Eve, infirmière, responsable médicale')
def eve(C):
    scrub=mat('Tunique',(0.06,0.30,0.34)); coat=mat('Blouse',(0.80,0.81,0.79),rough=0.75)
    top('Tunique',scrub,sleeve=0.42,neck='v',offset=0.007,bottom=C.ZHIP-0.04)
    pants('Pantalon',scrub,offset=0.011,flare=0.02)
    shoes('basket',col=(0.78,0.78,0.77))
    top('Blouse',coat,sleeve=0.90,neck='ouvert',neck_depth=0.26,offset=0.022,smooth=20,bottom=C.ZHIP-0.02)
    skirt('Blouse_pans',coat,C.ZHIP+0.02,C.ZKNEE+0.05,m0=0.024,m1=0.045,legs=1.0)
    pockets(coat,[C.ZW-0.10],[0.11,-0.11],w=0.09,h=0.09,extra=0.026)
    hair('chignon'); stethoscope(extra=0.045)

@char('creole',morph=F(Afro=0.9,Heavy=0.3,Older=0.35,**{'Head-Wide':0.4,'Nouse-Big':0.3}),height=1.76,dark=0.62,titre='Creole, conseiller politique')
def creole(C):
    suit=mat('Costume',(0.10,0.11,0.14),rough=0.7); shirt=mat('Chemise',(0.85,0.86,0.86)); tiem=mat('Cravate',(0.45,0.06,0.08),rough=0.5)
    top('Chemise',shirt,sleeve=0.93,neck='col',offset=0.006,bottom=C.ZHIP-0.04)
    collar(shirt); tie(tiem,extra=0.014)
    pants('Pantalon',suit,offset=0.014,flare=0.03)
    top('Veste',suit,sleeve=0.90,neck='ouvert',neck_depth=0.30,offset=0.022,smooth=24,bottom=C.ZHIP-0.02)
    skirt('Veste_pans',suit,C.ZHIP+0.02,C.ZHIP-0.13,m0=0.024,m1=0.03,legs=0.6)
    shoes('chaussure'); hair('degarni',col_tex='cheveux_gris.jpg',col=(0.40,0.40,0.40)); beard('cheveux_gris.jpg',(0.32,0.32,0.32))

@char('djessi',morph=F(Female=1,Afro=0.85,Young=0.2,**{'Mouth_Big':0.4,'Eyes-Big':0.3}),height=1.66,dark=0.66,titre='Djessi, coordination humanitaire')
def djessi(C):
    polo=mat('Polo',(0.85,0.85,0.83)); vest=mat('Gilet',(0.08,0.38,0.62),rough=0.8); cargo=mat('Pantalon',(0.42,0.38,0.28))
    top('Polo',polo,sleeve=0.40,neck='col',offset=0.007,bottom=C.ZHIP-0.04); collar(polo)
    pants('Pantalon',cargo,offset=0.015,flare=0.035)
    top('Gilet',vest,sleeve=0.0,neck='v',neck_depth=0.20,offset=0.024,smooth=24,bottom=C.ZHIP-0.04)
    pockets(vest,[C.ZW+0.02],[0.09,-0.09],w=0.08,h=0.07,extra=0.028)
    shoes('botte',col=(0.25,0.18,0.12)); hair('court'); cap(mat('Casquette',(0.08,0.38,0.62)))

@char('merdi',morph=F(Afro=0.8,Young=0.35,Skinny=0.3,**{'Ears-Big':0.3,'Head-Type':0.3}),height=1.74,dark=0.70,titre='Merdi, informaticien, conseiller et entraîneur')
def merdi(C):
    sh=mat('Chemise',(0.55,0.62,0.70)); je=mat('Jean',None,tex='jean.jpg',scale=4)
    top('Chemise',sh,sleeve=0.55,neck='col',offset=0.010,bottom=C.ZHIP-0.07,smooth=16); collar(sh)
    pants('Pantalon',je,offset=0.013,flare=0.03)
    shoes('basket',col=(0.15,0.15,0.17),sole_col=(0.9,0.9,0.9)); hair('ras'); glasses()
    belt(mat('Ceinture',(0.08,0.05,0.03),rough=0.5))

@char('yvon',morph=F(Afro=1.0,Muscle=0.15,**{'Mouth_Big':0.3,'Nouse-Type':0.4}),height=1.80,dark=0.58,titre='Yvon, défenseur des droits des civils')
def yvon(C):
    sh=mat('Chemise',(0.92,0.92,0.90)); ve=mat('Veste',(0.32,0.30,0.24),rough=0.85); pa=mat('Pantalon',(0.16,0.16,0.18))
    top('Chemise',sh,sleeve=0.93,neck='col',offset=0.006,bottom=C.ZHIP-0.04); collar(sh)
    pants('Pantalon',pa); top('Veste',ve,sleeve=0.90,neck='ouvert',neck_depth=0.28,offset=0.022,smooth=24,bottom=C.ZHIP-0.02)
    skirt('Veste_pans',ve,C.ZHIP+0.02,C.ZHIP-0.12,m0=0.024,m1=0.03,legs=0.6)
    shoes('chaussure',col=(0.20,0.12,0.06)); hair('ras'); beard()

@char('dola',morph=F(Female=1,Afro=0.9,Heavy=0.35,Older=0.25,**{'Head-Wide':0.3}),height=1.62,dark=0.62,titre='Dola, représentante des familles déplacées')
def dola(C):
    wx=mat('Wax',None,tex='wax_orange.jpg',scale=3); bl=mat('Blouse',None,tex='wax_orange.jpg',scale=3)
    top('Blouse',bl,sleeve=0.45,neck='rond',offset=0.010,bottom=C.ZHIP-0.02,smooth=16)
    skirt('Pagne',wx,C.ZW+0.02,C.ZANK+0.05,m0=0.016,m1=0.05,NR=14,legs=0.7)
    shoes('sandale',col=(0.25,0.12,0.06)); headwrap(mat('Foulard',None,tex='wax_orange.jpg',scale=2),knot=False,height=0.04)

@char('brunella',morph=F(Female=1,Afro=0.8,Muscle=0.3,**{'Head-InWide':0.2,'Eyes-Type':0.3}),height=1.72,dark=0.64,titre='Brunella, officière, donne les ordres')
def brunella(C):
    cm=mat('Treillis',None,tex='camo.jpg',scale=4)
    top('Treillis',cm,sleeve=0.80,neck='col',offset=0.012,smooth=18,bottom=C.ZHIP-0.08); collar(cm)
    pants('Pantalon',cm,offset=0.015,flare=0.03,bottom=C.ZANK+0.12)
    belt(mat('Ceinture',(0.10,0.10,0.08),rough=0.6),margin=0.022)
    pockets(cm,[C.ZW+0.17],[0.08,-0.08],w=0.08,h=0.07,extra=0.016)
    shoes('botte'); hair('court'); beret(mat('Beret',(0.30,0.05,0.07),rough=0.9))

@char('joel',morph=F(Afro=0.9,Muscle=0.4,Young=0.2,**{'Head-Wide':0.2}),height=1.78,dark=0.66,titre='Joel, soldat, frère d armes de Patrick')
def joel(C):
    cm=mat('Treillis',None,tex='camo.jpg',scale=4)
    top('Treillis',cm,sleeve=0.88,neck='col',offset=0.012,smooth=18,bottom=C.ZHIP-0.08); collar(cm)
    pants('Pantalon',cm,offset=0.015,flare=0.03,bottom=C.ZANK+0.12)
    top('Gilet',mat('Gilet_tactique',(0.20,0.22,0.15)),sleeve=0.0,neck='v',neck_depth=0.12,offset=0.035,smooth=28,bottom=C.ZW-0.04)
    pockets(mat('Gilet_tactique',(0.20,0.22,0.15)),[C.ZW+0.02],[0.09,0.0,-0.09],w=0.07,h=0.09,extra=0.04)
    belt(mat('Ceinture',(0.10,0.10,0.08),rough=0.6),margin=0.022)
    shoes('botte'); hair('ras'); helmet(mat('Casque',(0.22,0.25,0.16),rough=0.8))

@char('cynthia',morph=F(Female=1,Afro=0.7,Young=0.35,Skinny=0.2,**{'Eyes-Big':0.4,'Nouse-Small':0.3}),height=1.68,dark=0.76,titre='Cynthia, journaliste d investigation')
def cynthia(C):
    ts=mat('Tshirt',(0.12,0.12,0.13)); je=mat('Jean',None,tex='jean.jpg',scale=4); ve=mat('Gilet',(0.55,0.48,0.34),rough=0.85)
    top('Tshirt',ts,sleeve=0.38,neck='rond',offset=0.007,bottom=C.ZHIP-0.04)
    pants('Pantalon',je,offset=0.012,flare=0.02)
    top('Gilet',ve,sleeve=0.0,neck='ouvert',neck_depth=0.32,offset=0.022,smooth=24,bottom=C.ZHIP-0.05)
    pockets(ve,[C.ZW-0.03],[0.10,-0.10],w=0.07,h=0.07,extra=0.026)
    shoes('basket',col=(0.35,0.28,0.20)); hair('afro'); camera(extra=0.05)

@char('francine',morph=F(Female=1,Afro=0.85,Older=0.3,Heavy=0.15,**{'Mouth_Big':0.2,'Head-Type':0.3}),height=1.70,dark=0.60,titre='Francine, conseillère aux affaires sociales')
def francine(C):
    wx=mat('Wax',None,tex='wax_bleu.jpg',scale=3)
    top('Robe_haut',wx,sleeve=0.62,neck='rond',offset=0.010,bottom=C.ZHIP-0.02,smooth=16)
    skirt('Robe_jupe',wx,C.ZW+0.02,C.ZANK+0.12,m0=0.016,m1=0.04,NR=14,legs=0.7)
    shoes('chaussure',col=(0.12,0.10,0.18)); headwrap(wx,knot=False,height=0.08)

# ===================== famille de Patrick =====================
@char('emmanuel',morph=F(Afro=0.9,Older=0.6,Skinny=0.25,**{'Ears-Big':0.2,'Nouse-Big':0.2}),height=1.73,dark=0.62,titre='Emmanuel, père de Patrick, enseignant')
def emmanuel(C):
    sh=mat('Chemise',(0.80,0.76,0.62)); pa=mat('Pantalon',(0.28,0.24,0.18))
    top('Chemise',sh,sleeve=0.93,neck='col',offset=0.007,bottom=C.ZHIP-0.04); collar(sh)
    pants('Pantalon',pa); belt(mat('Ceinture',(0.08,0.05,0.03),rough=0.5))
    shoes('chaussure',col=(0.15,0.09,0.05)); hair('degarni',col_tex='cheveux_gris.jpg',col=(0.45,0.45,0.45)); glasses(); beard('cheveux_gris.jpg',(0.38,0.38,0.38))

@char('marie',morph=F(Female=1,Afro=0.9,Older=0.45,Heavy=0.3),height=1.63,dark=0.62,titre='Marie, mère de Patrick, agricultrice et commerçante')
def marie(C):
    wx=mat('Wax',None,tex='wax_vert.jpg',scale=3); bl=mat('Blouse',(0.85,0.75,0.45))
    top('Blouse',bl,sleeve=0.45,neck='rond',offset=0.010,bottom=C.ZHIP-0.02,smooth=16)
    skirt('Pagne',wx,C.ZW+0.02,C.ZANK+0.05,m0=0.016,m1=0.05,NR=14,legs=0.7)
    shoes('sandale',col=(0.12,0.10,0.10)); headwrap(wx,knot=False,height=0.02)

@char('jeannette',morph=F(Female=1,Afro=0.8,Young=0.6,Skinny=0.1),height=1.55,dark=0.68,titre='Jeannette, sœur de Patrick')
def jeannette(C):
    ts=mat('Tshirt',(0.10,0.45,0.42)); wx=mat('Wax',None,tex='wax_bordeaux.jpg',scale=3)
    top('Tshirt',ts,sleeve=0.40,neck='rond',offset=0.008,bottom=C.ZHIP-0.03)
    skirt('Jupe',wx,C.ZW+0.02,C.ZKNEE-0.12,m0=0.016,m1=0.045,NR=12,legs=0.75)
    shoes('sandale',col=(0.10,0.10,0.10)); hair('chignon')

@char('soeur2',morph=F(Female=1,Afro=0.8,Young=0.9,**{'Head-Big':0.5}),height=1.38,dark=0.66,titre='Deuxième sœur de Patrick (prénom à choisir)')
def soeur2(C):
    wx=mat('Wax',None,tex='wax_violet.jpg',scale=3)
    top('Robe_haut',wx,sleeve=0.30,neck='rond',offset=0.008,bottom=C.ZHIP-0.02)
    skirt('Robe_jupe',wx,C.ZW+0.02,C.ZKNEE-0.05,m0=0.014,m1=0.04,NR=10,legs=0.75)
    shoes('sandale',col=(0.6,0.2,0.4)); hair('afro')

@char('petit_frere',morph=F(Afro=0.8,Young=1.0,**{'Head-Big':0.5}),height=1.22,dark=0.68,titre='Petit frère de Patrick (prénom à choisir)')
def petit_frere(C):
    ts=mat('Tshirt',(0.85,0.70,0.10)); sh=mat('Short',(0.18,0.22,0.35))
    top('Tshirt',ts,sleeve=0.40,neck='rond',offset=0.008,bottom=C.ZHIP-0.04)
    pants('Short',sh,bottom=C.ZKNEE+0.04,offset=0.014,flare=0.025)
    shoes('sandale',col=(0.1,0.3,0.6)); hair('ras')

# ===================== civils =====================
@char('medecin',morph=F(Afro=0.9,Older=0.3,**{'Head-InWide':0.3,'Nouse-Small':0.2}),height=1.77,dark=0.60,titre='Médecin (civil)')
def medecin(C):
    sh=mat('Chemise',(0.62,0.72,0.82)); coat=mat('Blouse',(0.82,0.83,0.81),rough=0.75); pa=mat('Pantalon',(0.20,0.20,0.22))
    top('Chemise',sh,sleeve=0.93,neck='col',offset=0.006,bottom=C.ZHIP-0.04); collar(sh); tie(mat('Cravate',(0.10,0.18,0.35),rough=0.5),extra=0.014)
    pants('Pantalon',pa)
    top('Blouse',coat,sleeve=0.90,neck='ouvert',neck_depth=0.30,offset=0.024,smooth=24,bottom=C.ZHIP-0.02)
    skirt('Blouse_pans',coat,C.ZHIP+0.02,C.ZKNEE+0.04,m0=0.026,m1=0.045,legs=1.0)
    shoes('chaussure'); hair('ras'); glasses(); stethoscope(extra=0.05)

@char('avocat',morph=F(Afro=0.85,Male=0.3,**{'Head-Type':0.4,'Mouth_Small':0.3}),height=1.75,dark=0.66,titre='Avocat (civil)')
def avocat(C):
    suit=mat('Costume',(0.22,0.23,0.25),rough=0.7); shirt=mat('Chemise',(0.90,0.90,0.92)); tiem=mat('Cravate',(0.12,0.25,0.45),rough=0.5)
    top('Chemise',shirt,sleeve=0.93,neck='col',offset=0.006,bottom=C.ZHIP-0.04); collar(shirt); tie(tiem,extra=0.014)
    pants('Pantalon',suit)
    top('Veste',suit,sleeve=0.90,neck='ouvert',neck_depth=0.30,offset=0.022,smooth=24,bottom=C.ZHIP-0.02)
    skirt('Veste_pans',suit,C.ZHIP+0.02,C.ZHIP-0.13,m0=0.024,m1=0.03,legs=0.6)
    shoes('chaussure'); hair('ras'); glasses((0.25,0.18,0.08))

@char('garcon',morph=F(Afro=0.85,Young=1.0,**{'Head-Big':0.55}),height=1.30,dark=0.70,titre='Garçon (uniforme scolaire)')
def garcon(C):
    sh=mat('Chemise',(0.90,0.90,0.92)); sb=mat('Short',(0.08,0.12,0.30))
    top('Chemise',sh,sleeve=0.40,neck='col',offset=0.008,bottom=C.ZHIP-0.04); collar(sh)
    pants('Short',sb,bottom=C.ZKNEE+0.04,offset=0.014,flare=0.025)
    shoes('chaussure'); hair('ras')

@char('fille',morph=F(Female=1,Afro=0.85,Young=1.0,**{'Head-Big':0.5}),height=1.28,dark=0.66,titre='Fille (uniforme scolaire)')
def fille(C):
    sh=mat('Chemise',(0.90,0.90,0.92)); sb=mat('Jupe',(0.08,0.12,0.30))
    top('Chemise',sh,sleeve=0.40,neck='col',offset=0.008,bottom=C.ZHIP-0.04); collar(sh)
    skirt('Jupe',sb,C.ZW+0.02,C.ZKNEE-0.03,m0=0.014,m1=0.045,NR=10,legs=0.75)
    shoes('chaussure'); hair('chignon')

@char('homme',morph=F(Afro=0.9,Muscle=0.2,**{'Nouse-Big':0.3,'Mouth_Big':0.3}),height=1.75,dark=0.56,titre='Homme adulte (civil)')
def homme(C):
    ts=mat('Tshirt',(0.12,0.28,0.16)); pa=mat('Pantalon',(0.35,0.30,0.22))
    top('Tshirt',ts,sleeve=0.42,neck='rond',offset=0.013,bottom=C.ZHIP-0.07,smooth=26)
    pants('Pantalon',pa); shoes('sandale',col=(0.08,0.08,0.08)); hair('ras')

@char('femme',morph=F(Female=1,Afro=0.85,Heavy=0.15,**{'Eyes-Type':0.3}),height=1.64,dark=0.64,titre='Femme adulte (civile)')
def femme(C):
    wx=mat('Wax',None,tex='wax_bordeaux.jpg',scale=3); bl=mat('Blouse',None,tex='wax_bordeaux.jpg',scale=3)
    top('Blouse',bl,sleeve=0.45,neck='rond',offset=0.010,bottom=C.ZHIP-0.02,smooth=16)
    skirt('Pagne',wx,C.ZW+0.02,C.ZANK+0.05,m0=0.016,m1=0.05,NR=14,legs=0.7)
    shoes('sandale',col=(0.2,0.1,0.05)); headwrap(mat('Foulard',None,tex='wax_vert.jpg',scale=2),knot=False,height=0.04)

@char('grand_pere',morph=F(Afro=0.9,Older=1.0,Skinny=0.3),height=1.68,dark=0.58,titre='Grand-père (civil)')
def grand_pere(C):
    sh=mat('Chemise',(0.55,0.50,0.38)); pa=mat('Pantalon',(0.22,0.20,0.17))
    top('Chemise',sh,sleeve=0.93,neck='col',offset=0.010,bottom=C.ZHIP-0.07,smooth=16); collar(sh)
    pants('Pantalon',pa); shoes('sandale',col=(0.12,0.08,0.05))
    hair('degarni',col_tex='cheveux_gris.jpg',col=(0.75,0.75,0.75)); beard('cheveux_gris.jpg',(0.6,0.6,0.6),full=True); cap(mat('Casquette',(0.20,0.25,0.20)))

@char('grand_mere',morph=F(Female=1,Afro=0.9,Older=1.0,Heavy=0.15),height=1.57,dark=0.58,titre='Grand-mère (civile)')
def grand_mere(C):
    wx=mat('Wax',None,tex='wax_violet.jpg',scale=3); bl=mat('Blouse',(0.30,0.20,0.40))
    top('Blouse',bl,sleeve=0.55,neck='rond',offset=0.010,bottom=C.ZHIP-0.02,smooth=16)
    skirt('Pagne',wx,C.ZW+0.02,C.ZANK+0.04,m0=0.016,m1=0.05,NR=14,legs=0.7)
    shoes('sandale',col=(0.1,0.1,0.1)); headwrap(mat('Foulard',(0.85,0.85,0.80)),knot=False,height=0.02)

# ===================== civils supplémentaires (physiques variés, 10/12 nuit) =====================
@char('vendeuse',morph=F(Female=1,Afro=0.9,Heavy=0.7,**{'Head-Wide':0.3,'Mouth_Big':0.3}),height=1.60,dark=0.60,titre='Vendeuse du marché (forte corpulence)')
def vendeuse(C):
    wx=mat('Wax',None,tex='wax_vert.jpg',scale=3); bl=mat('Blouse',(0.92,0.62,0.18))
    top('Blouse',bl,sleeve=0.45,neck='rond',offset=0.012,bottom=C.ZHIP-0.02)
    skirt('Pagne',wx,C.ZW+0.02,C.ZANK+0.05,m0=0.018,m1=0.05,NR=14,legs=0.7)
    shoes('sandale',col=(0.3,0.15,0.05)); headwrap(mat('Foulard',None,tex='wax_orange.jpg',scale=2),knot=True,height=0.07)

@char('etudiante',morph=F(Female=1,Afro=0.8,Young=0.55,Skinny=0.45,**{'Eyes-Big':0.3}),height=1.70,dark=0.72,titre='Étudiante (grande et mince)')
def etudiante(C):
    ts=mat('Tshirt',(0.85,0.30,0.25)); je=mat('Jean',None,tex='jean.jpg',scale=4)
    top('Tshirt',ts,sleeve=0.38,neck='rond',offset=0.008,bottom=C.ZHIP-0.03)
    pants('Pantalon',je,offset=0.012,flare=0.02); shoes('basket',col=(0.9,0.9,0.9)); hair('afro')

@char('etudiant',morph=F(Afro=0.85,Young=0.6,Skinny=0.4,**{'Ears-Big':0.2,'Nouse-Type':0.3}),height=1.78,dark=0.66,titre='Étudiant')
def etudiant(C):
    sh=mat('Chemise',(0.35,0.45,0.30)); pa=mat('Pantalon',(0.18,0.18,0.20))
    top('Chemise',sh,sleeve=0.55,neck='col',offset=0.009,bottom=C.ZHIP-0.06); collar(sh)
    pants('Pantalon',pa); shoes('basket',col=(0.15,0.15,0.17),sole_col=(0.9,0.9,0.9)); hair('court')

@char('moto_taxi',morph=F(Afro=0.9,Muscle=0.55,**{'Head-Wide':0.3,'Nouse-Big':0.4}),height=1.76,dark=0.55,titre='Conducteur de moto-taxi (musclé)')
def moto_taxi(C):
    ts=mat('Tshirt',(0.80,0.70,0.15)); ve=mat('Gilet',(0.85,0.45,0.05)); pa=mat('Pantalon',(0.12,0.12,0.14))
    top('Tshirt',ts,sleeve=0.40,neck='rond',offset=0.012,bottom=C.ZHIP-0.05)
    top('Gilet',ve,sleeve=0.0,neck='v',neck_depth=0.18,offset=0.024,bottom=C.ZHIP-0.05)
    pants('Pantalon',pa); shoes('basket',col=(0.1,0.1,0.1)); hair('ras'); cap(mat('Casquette',(0.1,0.1,0.1)))

@char('pasteur',morph=F(Afro=0.9,Heavy=0.55,Older=0.5,**{'Head-Wide':0.3}),height=1.72,dark=0.60,titre='Pasteur (âgé, corpulent)')
def pasteur(C):
    suit=mat('Costume',(0.05,0.05,0.07),rough=0.7); shirt=mat('Chemise',(0.95,0.95,0.95))
    top('Chemise',shirt,sleeve=0.93,neck='col',offset=0.006,bottom=C.ZHIP-0.04); collar(shirt)
    pants('Pantalon',suit,offset=0.015)
    top('Veste',suit,sleeve=0.90,neck='ouvert',neck_depth=0.30,offset=0.024,bottom=C.ZHIP-0.02)
    skirt('Veste_pans',suit,C.ZHIP+0.02,C.ZHIP-0.13,m0=0.026,m1=0.032,legs=1.0)
    shoes('chaussure'); hair('degarni',col_tex='cheveux_gris.jpg',col=(0.45,0.45,0.45)); glasses()

@char('cultivateur',morph=F(Afro=0.95,Skinny=0.6,Older=0.45,**{'Ears-Big':0.3}),height=1.70,dark=0.52,titre='Cultivateur (maigre)')
def cultivateur(C):
    ts=mat('Tshirt',(0.55,0.42,0.30)); pa=mat('Pantalon',(0.30,0.32,0.22))
    top('Tshirt',ts,sleeve=0.40,neck='rond',offset=0.010,bottom=C.ZHIP-0.06)
    pants('Pantalon',pa,bottom=C.ZANK+0.14); shoes('botte',col=(0.08,0.08,0.08)); hair('ras'); beard()

@char('ouvrier',morph=F(Afro=0.9,Muscle=0.75,Heavy=0.15,**{'Head-InWide':0.2}),height=1.83,dark=0.58,titre='Ouvrier (très musclé, grand)')
def ouvrier(C):
    ts=mat('Tshirt',(0.25,0.30,0.40)); pa=mat('Pantalon',(0.25,0.30,0.45))
    top('Tshirt',ts,sleeve=0.0,neck='rond',offset=0.010,bottom=C.ZHIP-0.05)
    pants('Pantalon',pa,offset=0.015,flare=0.035); belt(mat('Ceinture',(0.1,0.07,0.04)))
    shoes('botte',col=(0.30,0.20,0.10)); hair('ras')

@char('vieille_maigre',morph=F(Female=1,Afro=0.9,Older=1.0,Skinny=0.6),height=1.52,dark=0.55,titre='Vieille femme (maigre, petite)')
def vieille_maigre(C):
    wx=mat('Wax',None,tex='wax_bleu.jpg',scale=3); bl=mat('Blouse',(0.80,0.78,0.70))
    top('Blouse',bl,sleeve=0.62,neck='rond',offset=0.010,bottom=C.ZHIP-0.02)
    skirt('Pagne',wx,C.ZW+0.02,C.ZANK+0.04,m0=0.016,m1=0.05,NR=14,legs=0.7)
    shoes('sandale',col=(0.1,0.1,0.1)); headwrap(mat('Foulard',None,tex='wax_bleu.jpg',scale=2),knot=False,height=0.03)

@char('adolescente',morph=F(Female=1,Afro=0.85,Young=0.75,**{'Head-Big':0.2,'Eyes-Big':0.3}),height=1.52,dark=0.70,titre='Adolescente')
def adolescente(C):
    ts=mat('Tshirt',(0.95,0.85,0.30)); wx=mat('Jupe',None,tex='wax_orange.jpg',scale=3)
    top('Tshirt',ts,sleeve=0.38,neck='rond',offset=0.008,bottom=C.ZHIP-0.03)
    skirt('Jupe',wx,C.ZW+0.02,C.ZKNEE-0.10,m0=0.016,m1=0.045,NR=12,legs=0.75)
    shoes('sandale',col=(0.8,0.2,0.3)); hair('court')

@char('adolescent',morph=F(Afro=0.85,Young=0.75,Skinny=0.2,**{'Head-Big':0.2}),height=1.58,dark=0.64,titre='Adolescent (maillot de foot)')
def adolescent(C):
    ts=mat('Maillot',(0.85,0.10,0.10)); sh=mat('Short',(0.95,0.95,0.95))
    top('Maillot',ts,sleeve=0.38,neck='v',neck_depth=0.08,offset=0.009,bottom=C.ZHIP-0.04)
    pants('Short',sh,bottom=C.ZKNEE+0.05,offset=0.014,flare=0.03); shoes('basket',col=(0.1,0.1,0.1)); hair('ras')

@char('petit_garcon',morph=F(Afro=0.85,Young=1.0,**{'Head-Big':0.75}),height=1.05,dark=0.66,titre='Petit garçon (5-6 ans)')
def petit_garcon(C):
    ts=mat('Tshirt',(0.20,0.55,0.85)); sh=mat('Short',(0.35,0.25,0.15))
    top('Tshirt',ts,sleeve=0.40,neck='rond',offset=0.008,bottom=C.ZHIP-0.04)
    pants('Short',sh,bottom=C.ZKNEE+0.04,offset=0.012,flare=0.02); shoes('sandale',col=(0.1,0.5,0.2)); hair('ras')

@char('petite_fille',morph=F(Female=1,Afro=0.85,Young=1.0,**{'Head-Big':0.75}),height=1.02,dark=0.70,titre='Petite fille (5-6 ans)')
def petite_fille(C):
    wx=mat('Robe',(0.90,0.45,0.60))
    top('Robe_haut',wx,sleeve=0.25,neck='rond',offset=0.008,bottom=C.ZHIP-0.02)
    skirt('Robe_jupe',wx,C.ZW+0.02,C.ZKNEE-0.02,m0=0.014,m1=0.045,NR=10,legs=0.75)
    shoes('sandale',col=(0.9,0.9,0.9)); hair('chignon')

@char('homme_fort',morph=F(Afro=0.9,Heavy=0.85,**{'Head-Wide':0.4,'Mouth_Big':0.3}),height=1.74,dark=0.62,titre='Homme corpulent (commerçant)')
def homme_fort(C):
    wx=mat('Chemise_wax',None,tex='wax_bleu.jpg',scale=3); pa=mat('Pantalon',(0.15,0.15,0.17))
    top('Chemise',wx,sleeve=0.45,neck='col',offset=0.012,bottom=C.ZHIP-0.08); collar(wx)
    pants('Pantalon',pa,offset=0.016,flare=0.035); shoes('chaussure',col=(0.2,0.1,0.05)); hair('court')

@char('femme_grande',morph=F(Female=1,Afro=0.85,Skinny=0.35,**{'Head-Type':0.4,'Nouse-Small':0.3}),height=1.80,dark=0.62,titre='Femme grande et élancée')
def femme_grande(C):
    wx=mat('Robe',None,tex='wax_violet.jpg',scale=3)
    top('Robe_haut',wx,sleeve=0.0,neck='rond',offset=0.008,bottom=C.ZHIP-0.02)
    skirt('Robe_jupe',wx,C.ZW+0.02,C.ZKNEE+0.02,m0=0.015,m1=0.05,NR=12,legs=0.75)
    shoes('sandale',col=(0.6,0.45,0.25)); hair('chignon')

@char('infirmier',morph=F(Afro=0.9,Young=0.3,Heavy=0.2,**{'Ears-Big':0.2}),height=1.73,dark=0.64,titre='Infirmier')
def infirmier(C):
    sc=mat('Tunique',(0.15,0.35,0.60))
    top('Tunique',sc,sleeve=0.40,neck='v',offset=0.008,bottom=C.ZHIP-0.05)
    pants('Pantalon',sc,offset=0.012,flare=0.025); shoes('basket',col=(0.9,0.9,0.9)); hair('ras')

@char('enseignante',morph=F(Female=1,Afro=0.85,Older=0.25,Heavy=0.3,**{'Eyes-Type':0.3}),height=1.66,dark=0.66,titre='Enseignante')
def enseignante(C):
    bl=mat('Chemisier',(0.92,0.92,0.95)); ju=mat('Jupe',(0.10,0.12,0.25))
    top('Chemisier',bl,sleeve=0.55,neck='col',offset=0.009,bottom=C.ZHIP-0.02); collar(bl)
    skirt('Jupe',ju,C.ZW+0.02,C.ZKNEE-0.06,m0=0.016,m1=0.04,NR=12,legs=0.75)
    shoes('chaussure',col=(0.08,0.05,0.05)); hair('court'); glasses((0.35,0.10,0.10))

@char('jeune_pere',morph=F(Afro=0.9,Young=0.2,Muscle=0.25,Skinny=0.2,**{'Nouse-Big':0.3,'Head-Type':0.3}),height=1.70,dark=0.68,titre='Jeune père de famille')
def jeune_pere(C):
    sh=mat('Chemise',None,tex='wax_orange.jpg',scale=3); je=mat('Jean',None,tex='jean.jpg',scale=4)
    top('Chemise',sh,sleeve=0.45,neck='col',offset=0.010,bottom=C.ZHIP-0.07); collar(sh)
    pants('Pantalon',je,offset=0.013); shoes('sandale',col=(0.1,0.1,0.1)); hair('court'); beard()

@char('vieux_canne',morph=F(Afro=0.9,Older=1.0,Heavy=0.35,**{'Head-Wide':0.2,'Ears-Big':0.3}),height=1.64,dark=0.56,titre='Vieil homme (corpulent)')
def vieux_canne(C):
    sh=mat('Chemise',(0.85,0.82,0.75)); pa=mat('Pantalon',(0.40,0.35,0.28))
    top('Chemise',sh,sleeve=0.93,neck='col',offset=0.010,bottom=C.ZHIP-0.07); collar(sh)
    pants('Pantalon',pa,offset=0.014); shoes('chaussure',col=(0.25,0.15,0.08))
    hair('chauve'); beard('cheveux_gris.jpg',(0.7,0.7,0.7)); beret(mat('Beret',(0.15,0.15,0.15),rough=0.9))
