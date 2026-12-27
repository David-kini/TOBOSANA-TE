"""facades_blender.py : façades de la ville, modelées en vrai relief puis photographiées de face. Une case = une travée de 3,2 m sur un étage de 3,2 m.
   facades_blender.py moderne | populaire | ouvertures  ->  $RENDUS/<nom>.png   (cases : voir CASES_FACADES dans textures_ville.py)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atelier import *
Q = 3.2; quoi = sys.argv[-1]; r = random.Random(7); neuf()
beton = lambda: matiere('beton', 'concrete_wall_008', (.92, .90, .86), 3.0, tache=.25, val=1.25, sat=.5)
def mur_mod(): return matiere('mur_mod', 'white_stucco_02', (.86, .82, .74), 3.2, val=1.0, sat=.3, tache=.42, bosse=.5)
def mur_pop(): return matiere('mur_pop', 'plastered_wall_04', (.96, .95, .92), 3.2, val=1.45, sat=.35, tache=.55, bosse=.8)
noir = lambda: matiere('noir', None, (.012, .012, .014), rugueux=.9)
alu = lambda: matiere('alu', None, (.16, .17, .18), rugueux=.45, metal=.3)
blanc = lambda: matiere('blanc', None, (.72, .72, .69), rugueux=.6, tache=.25)
bois = lambda: matiere('bois', 'weathered_planks', (.62, .46, .32), 1.4, val=.9)
bleu = lambda: matiere('volet', 'wood_planks', (.10, .36, .46), 1.6, val=1.5, sat=.2, tache=.35)
fer = lambda: matiere('fer', 'painted_metal_shutter', (.62, .66, .70), 2.0, tache=.55, sat=.4)
rouille = lambda: matiere('rouille', 'painted_metal_shutter', (.50, .40, .34), 2.0, sat=.6, tache=.75)
def fenetre(x0, x1, z0, z1, nc, nr, y=.22, v=None, cadre=None, ep=.05):
    v = v or vitre('v'); cadre = cadre or alu(); pave(x0, x1, y + .04, y + .06, z0, z1, v, 0)
    for k in range(nc + 1): x = x0 + (x1 - x0) * k / nc; pave(max(x0, x - ep / 2), min(x1, x + ep / 2), y - .02, y + .05, z0, z1, cadre, .006)
    for k in range(nr + 1): z = z0 + (z1 - z0) * k / nr; pave(x0, x1, y - .028, y + .05, max(z0, z - ep / 2), min(z1, z + ep / 2), cadre, .006)
def appui(x0, x1, z, m=None): pave(x0 - .08, x1 + .08, -.10, .1, z - .09, z, m or beton())
def grille(x0, x1, z0, z1, y=.02, n=7):
    for k in range(n + 1): x = x0 + (x1 - x0) * k / n; tube((x, y, z0), (x, y, z1), .012, noir(), 6)
    for z in (z0 + .06, (z0 + z1) / 2, z1 - .06): tube((x0, y, z), (x1, y, z), .014, noir(), 6)
def clim(x, z): pave(x - .42, x + .42, -.34, 0, z, z + .56, blanc()); pave(x - .36, x + .12, -.35, -.33, z + .06, z + .5, noir(), 0); [pave(x - .36, x + .12, -.36, -.34, z + .08 + k * .06, z + .10 + k * .06, blanc(), 0) for k in range(7)]
def rideau(x0, x1, z0, z1, m, y=.16):
    n = int((z1 - z0) / .09)
    for k in range(n): a = z0 + (z1 - z0) * k / n; b = z0 + (z1 - z0) * (k + 1) / n; maille('l', [(x0, y, a), (x1, y, a), (x1, y - .035, (a + b) / 2), (x0, y - .035, (a + b) / 2), (x1, y, b), (x0, y, b)], [(0, 1, 2, 3), (3, 2, 4, 5)], m)
    pave(x0, x1, y - .06, y, z0, z0 + .1, alu())
def etagere(x0, x1, z0, z1, y=.9):   # boutique ouverte : rayons, boîtes et bouteilles de couleur dans la pénombre
    pave(x0, x1, y + .3, y + .35, z0, z1, matiere('fond', None, (.10, .09, .08)), 0)
    for z in [z0 + .35 + .42 * k for k in range(int((z1 - z0 - .3) / .42))]:
        pave(x0, x1, y - .1, y + .3, z - .03, z, bois(), 0); x = x0 + .05
        while x < x1 - .15:
            l = r.uniform(.07, .2); h = r.uniform(.12, .32); c = r.choice([(.40, .05, .04), (.45, .30, .04), (.05, .14, .34), (.07, .24, .10), (.45, .43, .38), (.45, .18, .04), (.24, .06, .14)]); pave(x, x + l, y - .08, y + .1, z, z + h, matiere('c%.2f%.2f' % c[:2], None, c, emission=.10), 0); x += l + r.uniform(.01, .05)
def plancher(i, j, m=None): pave(i * Q, (i + 1) * Q, -.09, .3, (j + 1) * Q - .24, (j + 1) * Q, m or beton(), .0)
if quoi in ('moderne', 'populaire'):
    M = mur_mod() if quoi == 'moderne' else mur_pop()
    for n in range(16):
        i, j = n % 4, 3 - n // 4; X, Z = i * Q, j * Q; W = lambda *t, **k: percer(X, X + Q, Z, Z + Q - .24, [(X + a, X + b, Z + c, Z + d) for a, b, c, d in t], M); a = X + Q / 2
        if quoi == 'moderne':
            if n in (0, 1, 2):          # grande fenêtre bleue à six carreaux, retrait, appui ; variantes : climatiseur, rideaux
                W((.42, 2.78, .72, 2.62)); fenetre(X + .42, X + 2.78, Z + .72, Z + 2.62, 3, 2, v=vitre('v%d' % n) if n < 2 else vitre('v2', (.05, .12, .2), (.16, .30, .42))); appui(X + .42, X + 2.78, Z + .72)
                if n == 1: clim(X + .95, Z + .08)
                if n == 2: [pave(X + .5 + k * .16, X + .62 + k * .16, .30, .31, Z + .75, Z + 2.6, matiere('rid', None, (.7, .62, .5))) for k in range(5)]
            elif n == 3:                # fenêtre en bande
                W((0, Q, .95, 2.5)); fenetre(X, X + Q, Z + .95, Z + 2.5, 4, 1); pave(X, X + Q, -.12, .1, Z + .84, Z + .95, beton()); pave(X, X + Q, -.12, .1, Z + 2.5, Z + 2.6, beton())
            elif n == 4:                # loggia : garde-corps, porte vitrée au fond
                W((.2, 3.0, .0, 2.7)); pave(X + .2, X + 3.0, 1.2, 1.3, Z, Z + 2.8, M, 0); pave(X + .2, X + .22, 0, 1.2, Z, Z + 2.8, M, 0); pave(X + 2.98, X + 3.0, 0, 1.2, Z, Z + 2.8, M, 0); fenetre(X + .7, X + 2.4, Z + .1, Z + 2.2, 2, 1, 1.12); pave(X + .2, X + 3.0, -.05, .1, Z, Z + .14, beton()); [tube((X + .3 + k * .13, .02, Z + .1), (X + .3 + k * .13, .02, Z + 1.05), .014, alu(), 6) for k in range(21)]; pave(X + .2, X + 3.0, -.02, .06, Z + 1.03, Z + 1.09, alu())
            elif n == 5: W(); pave(X + .3, X + .38, -.08, 0, Z, Z + Q - .24, blanc())       # mur plein, descente d'eau
            elif n == 6: W((.9, 2.3, 1.1, 2.3)); fenetre(X + .9, X + 2.3, Z + 1.1, Z + 2.3, 2, 1); appui(X + .9, X + 2.3, Z + 1.1)
            elif n == 7:                # claustra d'escalier
                W((.5, 2.7, .3, 2.7)); pave(X + .5, X + 2.7, .5, .55, Z + .3, Z + 2.7, noir(), 0)
                for u in range(8):
                    for v_ in range(9): x, z = X + .5 + .275 * u, Z + .3 + .267 * v_; pave(x, x + .275, -.012, .15, z, z + .05, beton(), 0); pave(x, x + .05, .0, .15, z, z + .267, beton(), 0)
            elif n in (8, 9):           # vitrine de rez-de-chaussée
                W((.15, 3.05, .0, 2.55)); pave(X + .15, X + 3.05, .15, .3, Z, Z + .35, beton()); fenetre(X + .15, X + 1.9, Z + .35, Z + 2.55, 2, 1, v=vitre('v8', (.03, .07, .12), (.12, .22, .32))); fenetre(X + 1.95, X + 3.05, Z + .02, Z + 2.55, 1 if n == 8 else 2, 1, v=vitre('v8')); tube((X + 2.1, .1, Z + .9), (X + 2.1, .1, Z + 1.4), .02, blanc())
                if n == 9: pave(X, X + Q, -.35, 0, Z + 2.6, Z + 2.72, matiere('rouge', None, (.45, .05, .04)))
            elif n in (10, 11): W((.2, 3.0, .0, 2.55)); rideau(X + .2, X + 3.0, Z, Z + 2.55, fer() if n == 10 else matiere('ferb', 'painted_metal_shutter', (.30, .45, .60), 2.0, tache=.5, sat=.3)); pave(X + .1, X + 3.1, -.12, .1, Z + 2.55, Z + 2.8, alu())
            elif n == 12: W((.7, 2.5, .0, 2.4)); fenetre(X + .7, X + 2.5, Z, Z + 2.4, 2, 1, .4, v=vitre('v8')); pave(X + .4, X + 2.8, -.6, .1, Z + 2.5, Z + 2.62, beton()); pave(X + .4, X + 2.8, -.3, 0, Z, Z + .12, beton())
            elif n == 13: W((.5, 2.7, 1.0, 2.4)); fenetre(X + .5, X + 2.7, Z + 1.0, Z + 2.4, 3, 1); grille(X + .5, X + 2.7, Z + 1.0, Z + 2.4, n=14); appui(X + .5, X + 2.7, Z + 1.0)
            elif n == 14: W()
            else:                       # acrotère : muret du toit terrasse, couvertine, coulures
                pave(X, X + Q, 0, .2, Z, Z + Q, M, 0); pave(X, X + Q, -.1, .2, Z + Q - .16, Z + Q, beton(), 0)
        else:
            c_ = matiere('cad', None, (.55, .53, .48), tache=.4)
            def tour(x0, x1, z0, z1): [pave(*q, c_) for q in ((x0 - .1, x0, -.04, .1, z0 - .1, z1 + .001), (x1, x1 + .1, -.04, .1, z0 - .1, z1 + .001), (x0 - .1, x1 + .1, -.05, .1, z1, z1 + .12), (x0 - .16, x1 + .16, -.09, .1, z0 - .1, z0))]
            if n in (0, 1):             # fenêtre à volets de bois bleus
                W((1.0, 2.2, .95, 2.35)); fenetre(X + 1, X + 2.2, Z + .95, Z + 2.35, 2, 1, v=vitre('vp', (.03, .05, .06), (.12, .16, .18)), cadre=blanc()); tour(X + 1, X + 2.2, Z + .95, Z + 2.35); m_ = bleu() if n == 0 else matiere('vert', 'wood_planks', (.16, .34, .16), 1.6, val=1.4, sat=.2, tache=.35)
                for s in (X + .34, X + 2.26): pave(s, s + .6, -.07, -.01, Z + .93, Z + 2.37, m_); [pave(s + .06, s + .54, -.10, -.06, Z + 1.0 + k * .105, Z + 1.05 + k * .105, m_, .004) for k in range(12)]
            elif n in (2, 3):           # fenêtre à barreaux ; variante : linge
                W((.85, 2.35, .95, 2.3)); fenetre(X + .85, X + 2.35, Z + .95, Z + 2.3, 2, 1, v=vitre('vp', (.03, .05, .06), (.12, .16, .18)), cadre=bois()); tour(X + .85, X + 2.35, Z + .95, Z + 2.3); grille(X + .85, X + 2.35, Z + .95, Z + 2.3, n=9)
                if n == 3: [pave(X + .9 + k * .34, X + 1.18 + k * .34, -.14, -.12, Z + .45 + .08 * (k % 2), Z + .93, matiere('li%d' % k, None, c), .0) for k, c in enumerate([(.7, .12, .1), (.8, .78, .7), (.1, .25, .6), (.8, .55, .08)])]
            elif n == 4: W()
            elif n == 5:                # crépi tombé : briques à nu
                W(); b_ = matiere('briq', 'large_red_bricks', (.9, .8, .72), 2.2, val=1.05)
                for _ in range(26): x, z = X + r.gauss(1.7, .42), Z + r.gauss(1.35, .36); q = r.uniform(.10, .34); V = [(x + math.cos(t * .7) * q * r.uniform(.7, 1.2), -.006 - _ * .0002, z + math.sin(t * .7) * q * r.uniform(.6, 1.1)) for t in range(9)]; maille('e', V, [tuple(range(9))], b_)
            elif n == 6:                # balcon à claustra
                W((.5, 2.7, .0, 2.3)); fenetre(X + .5, X + 2.7, Z, Z + 2.3, 3, 1, v=vitre('vp'), cadre=bois()); pave(X, X + Q, -.9, 0, Z - .02, Z + .12, beton()); 
                for u in range(12):
                    for v_ in range(3): x, z = X + .05 + .26 * u, Z + .14 + .27 * v_; pave(x, x + .26, -.892, -.78, z, z + .05, blanc(), 0); pave(x, x + .05, -.88, -.78, z, z + .27, blanc(), 0); pave(x + .1, x + .19, -.87, -.79, z + .1, z + .19, blanc(), 0)
                pave(X, X + Q, -.92, -.74, Z + .95, Z + 1.04, blanc())
            elif n == 7:                # fenêtre cassée, planches
                W((.9, 2.3, .95, 2.3)); pave(X + .9, X + 2.3, .33, .34, Z + .9, Z + 2.3, noir(), 0); tour(X + .9, X + 2.3, Z + .95, Z + 2.3)
                for k in range(3): o = pave(-.85, .85, -.03, .0, -.09, .09, bois()); o.location = (a + .02 * k, .02, Z + 1.25 + .38 * k); o.rotation_euler = (0, r.uniform(-.22, .22), 0)
            elif n in (8, 9): W((.25, 2.95, .0, 2.5)); rideau(X + .25, X + 2.95, Z, Z + 2.5, rouille() if n == 8 else fer()); pave(X + .15, X + 3.05, -.14, .1, Z + 2.5, Z + 2.72, c_)
            elif n in (10, 11):         # boutique ouverte, auvent
                W((.25, 2.95, .0, 2.4)); etagere(X + .25, X + 2.95, Z, Z + 2.4); pave(X + .25, X + 2.95, .1, .5, Z, Z + .95, bleu() if n == 10 else bois()); m_ = matiere('au%d' % n, None, (.62, .07, .05) if n == 10 else (.06, .22, .5), tache=.3); maille('auv', [(X + .1, 0, Z + 2.62), (X + 3.1, 0, Z + 2.62), (X + 3.1, -.8, Z + 2.3), (X + .1, -.8, Z + 2.3), (X + 3.1, -.8, Z + 2.18), (X + .1, -.8, Z + 2.18)], [(0, 1, 2, 3), (3, 2, 4, 5)], m_)
            elif n == 12: W((1.0, 2.2, .0, 2.25)); pave(X + 1.0, X + 2.2, .14, .2, Z, Z + 2.25, bois()); [pave(X + 1.03, X + 2.17, .10, .15, Z + z, Z + z + .12, bois()) for z in (.2, 1.1, 1.95)]; tour(X + 1, X + 2.2, Z, Z + 2.25); pave(X + .7, X + 2.5, -.4, 0, Z, Z + .14, beton())
            elif n == 13: W((1.0, 2.2, .0, 2.25)); p_ = matiere('pf', None, (.055, .15, .22), rugueux=.5, tache=.6); pave(X + 1.0, X + 2.2, .14, .2, Z, Z + 2.25, p_); [pave(X + 1.0 + u, X + 1.5 + u, .11, .15, Z + z, Z + z + .85, p_) for u in (.07, .63) for z in (.15, 1.2)]; tour(X + 1, X + 2.2, Z, Z + 2.25); pave(X + .7, X + 2.5, -.4, 0, Z, Z + .14, beton())
            elif n == 14:               # étage en chantier : parpaings nus
                pave(X, X + Q, .02, .3, Z, Z + Q - .24, matiere('parp', 'concrete_wall_006', (.75, .73, .70), 2.4, val=1.2, sat=.4), 0)
                for u in range(8): pave(X, X + Q, .0, .021, Z + .2 + u * .4, Z + .215 + u * .4, matiere('joint', None, (.40, .38, .35)), 0)
                for u in range(8):
                    for v_ in range(8): x = X + v_ * .4 + .2 * (u % 2); pave(x, x + .014, .0, .021, Z + .2 + (u - 1) * .4, Z + .2 + u * .4, matiere('joint'), 0) if x < X + Q else None
            else: pave(X, X + Q, 0, .2, Z, Z + Q, M, 0); pave(X, X + Q, -.08, .2, Z + Q - .16, Z + Q, beton(), 0)
        if n not in (15,): plancher(i, j) if n != 14 else None
    lumiere(); rendre(quoi + '.png', 2 * Q, 2 * Q, 4 * Q, 4 * Q, 2048, 2048, int(os.environ.get('ECH', 40)))
else:   # planche « ouvertures » de Goma, mêmes cases que textures_goma.py : 1 unité = 256 pixels = 5,4 m
    U = 5.4 / 256; H = 256
    def case(x0, y0, x1, y1): return x0 * U, x1 * U, (H - y1) * U, (H - y0) * U
    C = matiere('cadre', None, (.55, .52, .46), tache=.35); fond = matiere('fondm', None, (.4, .38, .34)); pave(-1, 6.5, .5, .6, -1, 6.5, fond, 0)
    def tour2(c, e=.09): x0, x1, z0, z1 = c; percer(x0, x1, z0, z1, [(x0 + e, x1 - e, z0 + e, z1 - e)], C, 0, .3); return x0 + e, x1 - e, z0 + e, z1 - e
    v2 = vitre('vp', (.03, .05, .07), (.13, .19, .23))
    a, b, c, d = tour2(case(0, 0, 64, 64)); fenetre(a, b, c, d, 2, 1, .16, v2, blanc()); [pave(a + k * .055, a + .045 + k * .055, .19, .195, c, d, matiere('rideau', None, (.55, .20, .12)), 0) for k in range(9)]
    a, b, c, d = tour2(case(64, 0, 128, 64)); fenetre(a, b, c, d, 2, 1, .2, v2, bois()); grille(a, b, c, d, .05, 8)
    a, b, c, d = tour2(case(128, 0, 192, 64)); [(lambda o: (setattr(o, 'location', ((a + b) / 2, .06, c + .3 + .32 * k)), setattr(o, 'rotation_euler', (0, (-1) ** k * .15, 0))))(pave(-.6, .6, -.02, .02, -.08, .08, bois())) for k in range(3)]; pave(a, b, .4, .41, c, d, noir(), 0)
    a, b, c, d = tour2(case(192, 0, 256, 64), .07); m_ = bleu(); [pave(x, x + (b - a) / 2 - .02, .08, .13, c, d, m_) for x in (a, (a + b) / 2 + .01)]; [pave(x + .06, x + (b - a) / 2 - .08, .05, .09, c + .07 + k * .085, c + .115 + k * .085, m_, .004) for x in (a, (a + b) / 2 + .01) for k in range(12)]
    a, b, c, d = tour2(case(0, 64, 48, 160), .07); p_ = matiere('pf', None, (.055, .15, .22), rugueux=.5, tache=.6); pave(a, b, .12, .2, c, d, p_); [pave(a + .1, b - .1, .09, .13, z, z + .75, p_) for z in (c + .12, c + 1.0)]; tube((b - .1, .02, c + .95), (b - .1, .1, c + .95), .025, blanc())
    a, b, c, d = tour2(case(48, 64, 96, 160), .07); [pave(a + k * (b - a) / 5, a + (k + 1) * (b - a) / 5 - .012, .12, .18, c, d, bois()) for k in range(5)]; [pave(a, b, .08, .13, z, z + .11, bois()) for z in (c + .2, c + .95, d - .3)]
    a, b, c, d = tour2(case(96, 64, 144, 160), .07); fenetre(a, b, c + .75, d, 1, 1, .14, v2, blanc(), .1); pave(a, b, .12, .2, c, c + .75, blanc())
    a, b, c, d = tour2(case(144, 64, 256, 160), .06); rideau(a, b, c, d, rouille(), .16)
    x0, x1, z0, z1 = case(0, 160, 128, 192); pave(x0, x1, .4, .41, z0, z1, noir(), 0)
    for u in range(10):
        for v_ in range(3): w_ = (x1 - x0) / 10; h_ = (z1 - z0) / 3; x, z = x0 + u * w_, z0 + v_ * h_; pave(x, x + w_, -.012, .12, z, z + .035, blanc(), 0); pave(x, x + .035, 0, .12, z, z + h_, blanc(), 0); pave(x + .09, x + .18, 0, .12, z + .08, z + .16, blanc(), 0)
    x0, x1, z0, z1 = case(128, 160, 256, 192); [pave(x0 + (x1 - x0) * k / 12, x0 + (x1 - x0) * (k + 1) / 12, -.01, .1, z0, z1, matiere('ar%d' % (k % 2), None, (.55, .06, .04) if k % 2 else (.74, .72, .66), tache=.3), 0) for k in range(12)]
    lumiere(); rendre('ouvertures.png', 2.7, 2.7, 5.4, 5.4, 1024, 1024, 64)
