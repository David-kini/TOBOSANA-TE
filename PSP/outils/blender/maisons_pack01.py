"""Pack 01 : maisons B à G de Kivunda. /tmp/bpyenv/bin/python outils/blender/maisons_pack01.py [b c d e f g]   (après outils/textures_pack01.py)
Chaque fonction construit une maison ; pour une nouvelle variante, copier la plus proche et changer dimensions, ouvertures, teinte et graine."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maison_outils import Maison, reg, SOUB, BRULE

def toit_2_pans(m, xs, hf, zav, zar, yav, yar, dep, sauf=(), rives=True, col=None, bois='bois', cb=None, faite_d=(0, 0, 0, 0, 0, 0)):
    """faîtage selon x ; xs = limites des travées ; sauf = {(côté, travée)} sans tôle ; renvoie la hauteur du toit en (x, z)"""
    f = [m.h + hf + d for d in faite_d[:len(xs)]]; n = len(xs) - 1
    for c, (z, y) in enumerate(((zav, yav), (zar, yar))):
        for i in range(n):
            if (c, i) in sauf: continue
            a, b = xs[i], xs[i + 1]; m.pan((a, y + faite_d[i], z), (b, y + faite_d[i + 1], z), (b, f[i + 1], 0), (a, f[i], 0), dep[(i + 2 * c) % len(dep)] / 3, col, bords=('g' if (c, i - 1) in sauf else '') + ('d' if (c, i + 1) in sauf else ''))
    for i in range(n):
        if (0, i) in sauf and (1, i) in sauf: continue
        k = lambda z, y: (0, (y - m.h - hf) * .22 / abs(z) + .03, .22 if z > 0 else -.22); m.faitiere((xs[i], f[i], 0), (xs[i + 1], f[i + 1], 0), k(zav, yav), k(zar, yar), col)
    if rives:
        for i, s in ((0, -1), (n, 1)):
            for c, (z, y) in enumerate(((zav, yav), (zar, yar))):
                if (c, min(i, n - 1)) not in sauf: m.rive((xs[i], y + faite_d[i], z), (xs[i], f[i], 0), (s, 0, 0), bois, cb)
    return lambda x, z: m.h + hf + ((yav if z > 0 else yar) - m.h - hf) * abs(z) / abs(zav if z > 0 else zar)
def pignon(m, hf, z=None): z = z or m.d / 2; return [(-z, m.h), (0, m.h + hf), (z, m.h)]
def chevrons(m, xs, t, z0, z1, ob='chevrons_pres', nom='bois', col=None, r=.035):
    for x in xs: m.poutre(ob, (x, t(x, z0) - .10, z0), (x, t(x, z1) - .10, z1), r, nom, col)

def maison_b():
    """petite maison familiale : le pignon fait la façade ; une porte, une fenêtre devant, une sur le côté, petit auvent de tôle"""
    m = Maison('maison_b', 5.4, 4.7, 2.5, 21, teinte=(1.0, .97, .93)); hf = 1.35; F = m.dr      # construite de profil puis tournée
    porte, fen, cote = (-1.45, -.55, 0, 2.02), (.55, 1.45, 1.02, 1.95), (-.45, .45, 1.05, 1.9)
    m.mur_face(F, -2.35, 2.35, [porte, fen], pignon(m, hf), lignes=(2.5,)); m.mur_face(m.ga, -2.35, 2.35, (), pignon(m, hf), .4, lignes=(1.5, 2.5))
    m.mur_face(m.av, -2.7, 2.7, [cote], du=.2); m.mur_face(m.ar, -2.7, 2.7, (), du=.6, cols=(-.9, .9), lignes=(1.5,))
    m.soubassement(F, -2.35, 2.35, vide=porte[:2]); [m.soubassement(f, -a, a) for f, a in ((m.ga, 2.35), (m.av, 2.7), (m.ar, 2.7))]
    T = (.80, .62, .52); m.baie(F, porte, 'porte', col=T); m.baie(F, fen, 'fenetre'); m.baie(m.av, cote, 'fenetre')
    m.volet(F, fen[0], fen[2], fen[3], -1, 12, .45, col=T); m.volet(F, fen[1], fen[2], fen[3], 1, 30, .45, col=T); m.volet(m.av, cote[1], cote[2], cote[3], 1, 8, .85, col=T)
    m.quad('ouvertures', [F(-.28, 2.95, .012), F(.28, 2.95, .012), F(.28, 3.3, .012), F(-.28, 3.3, .012)], 'fenetre')
    t = toit_2_pans(m, [-3.1, -1.1, 1.3, 3.55], hf + .08, 2.8, -2.8, 2.30, 2.27, (1, 0, 2, 0, 2), faite_d=(.02, -.03, -.01, .02))
    a, b = porte[0] - .45, porte[1] + .45      # auvent au-dessus de la porte, deux jambes de force
    m.pan(F(a, 2.18, 1.05), F(b, 2.22, 1.05), F(b, 2.46, .0), F(a, 2.44, .0), .33, v=(.55, .95), ferme=True)
    for s in (a + .12, b - .12): m.poutre('auvent', F(s, 1.5, .02), F(s, 2.12, .85), .035); m.poutre('auvent', F(s, 2.36, .02), F(s, 2.14, .98), .03)
    for x, z in ((-2.2, 1.6), (.4, -1.4), (2.4, 1.1), (-.9, .8)): m.pierre(x, t(x, z) - .01, z, .14)
    m.pave('banc_pres', m.av, -2.2, -1.0, .38, .43, .14, .42); [m.pave('banc_pres', m.av, s, s + .06, -.05, .38, .17, .39, faces='avgd') for s in (-2.1, -1.2)]
    m.pied[1] += .5; m.tourner(); return m

def maison_c():
    """maison familiale : toit à quatre pans, véranda sur toute la façade sous un toit plus plat (deux volumes)"""
    m = Maison('maison_c', 8.4, 5.8, 2.85, 33, teinte=(1.0, .93, .86)); X, Z = 4.2, 2.9; p = (-.5, .5, 0, 2.08); f1, f2 = (-3.0, -1.95, 1.0, 2.08), (1.95, 3.0, 1.0, 2.08); g = (-.5, .5, 1.02, 2.02)
    L = lambda a: [(-a, 2.98), (a, 2.98)]      # les murs montent jusque sous la tôle
    m.mur_face(m.av, -X, X, [p, f1, f2], L(X)); m.mur_face(m.ar, -X, X, [g], L(X), .3, cols=(-2.3, 2.3)); m.mur_face(m.dr, -Z, Z, [g], L(Z), .1); m.mur_face(m.ga, -Z, Z, [g], L(Z), .7)
    m.soubassement(m.av, -X, X, vide=p[:2]); [m.soubassement(f, -a, a) for f, a in ((m.ar, X), (m.dr, Z), (m.ga, Z))]
    T = (1.0, .86, .72); m.baie(m.av, p, 'porte', col=T)
    for F, b, an in ((m.av, f1, (10, 22)), (m.av, f2, (35, 8)), (m.dr, g, (12, 28)), (m.ga, g, (20, 10)), (m.ar, g, None)):
        m.baie(F, b, 'fenetre')
        if an: m.volet(F, b[0], b[2], b[3], -1, an[0], .52, col=T); m.volet(F, b[1], b[2], b[3], 1, an[1], .52, col=T)
    hf = 1.75; deb = .5; Xe, Ze = X + deb, Z + deb; ye = m.h - .12; r = 1.7; yf = m.h + hf; pente = math.hypot(yf - ye, Ze)
    for s in (1, -1):                              # longs pans : triangle, rectangle, triangle ; croupes
        if s > 0: pts = [(-Xe, -r), (-r, r), (r, Xe)]
        V = lambda x, z: (x, yf + (ye - yf) * abs(z) / Ze, z)
        for a, b, forme in ((-Xe, -r, 'g'), (-r, r, 'm'), (r, Xe, 'd')):
            co = {'g': [(a, .004), (b, .004), (b, .996), (b, .996)], 'm': [(a, .004), (b, .004), (b, .996), (a, .996)], 'd': [(a, .004), (b, .004), (a, .996), (a, .996)]}[forme]
            h = {'g': (V(b, 0), V(b, 0)), 'm': (V(b, 0), V(a, 0)), 'd': (V(a, 0), V(a, 0))}[forme]; m.pan((a, ye, s * Ze), (b, ye, s * Ze), h[0], h[1], .1 if s > 0 else .45, coins=co)
        S = lambda z: (s * Xe, ye, z); A = (s * r, yf, 0)
        for z0, z1, c in ((-Ze, 0, [(-Ze, .004), (0, .004), (0, .996), (0, .996)]), (0, Ze, [(0, .004), (Ze, .004), (0, .996), (0, .996)])): m.pan(S(z0), S(z1), A, A, .2, coins=c)
        for z in (Ze, -Ze):                        # arêtiers en tôle pliée
            b = (s * Xe, ye + .03, z); m.poutre('toit', (b[0], b[1] - .02, b[2]), (A[0], A[1] + .01, A[2]), .05, 'metal', bouts=True)
    m.poutre('toit', (-r - .05, yf + .02, 0), (r + .05, yf + .02, 0), .07, 'metal', bouts=True)
    za, zh = Z + 2.35, Z + .12; ya, yh = 2.28, 2.80; xs = [-4.5, -2.4, 0, 2.4, 4.5]; dy = (0, -.03, .02, -.03, 0)   # toit de la véranda
    for i in range(4): m.pan((xs[i], ya + dy[i], za), (xs[i + 1], ya + dy[i + 1], za), (xs[i + 1], yh, zh), (xs[i], yh, zh), (2, 0, 1, 2)[i] / 3)
    for s, i in ((-1, 0), (1, 4)): m.rive((xs[i], ya, za), (xs[i], yh, zh), (s, 0, 0))
    y = lambda z: yh + (ya - yh) * (z - zh) / (za - zh); zp = za - .2
    for x in (-4.25, -2.1, -.95, .95, 2.1, 4.25): m.poutre('auvent', (x + m.R.uniform(-.04, .04), -.5, zp), (x, y(zp) - .17, zp), .07); m.cercles.append((x, zp, .12))
    for a, b in ((-4.4, 0), (0, 4.4)): m.poutre('auvent', (a, y(zp) - .11, zp), (b, y(zp) - .11, zp), .06)
    for k in range(8): x = -4.2 + 1.2 * k; m.poutre('chevrons_pres', (x, y(zh) - .1, zh), (x, y(za - .04) - .1, za - .04), .032, bouts=True)
    for a, b in ((-4.2, -2.15), (2.15, 4.2)):       # garde-corps bas de part et d'autre de l'entrée
        m.poutre('auvent', (a, .78, zp), (b, .78, zp), .035)
        for k in range(4): x = a + (b - a) * (k + .5) / 4; m.poutre('banc_pres', (x, -.05, zp), (x, .78, zp), .022)
    m.quad('murs', [(-4.35, .045, za - .05), (4.35, .045, za - .05), (4.35, .045, Z), (-4.35, .045, Z)], 'ciment', (0, 1, 0)); m.quad('murs', [(-4.35, -.3, za - .05), (4.35, -.3, za - .05), (4.35, .045, za - .05), (-4.35, .045, za - .05)], 'ciment', (0, 0, 1), v=(0, .3))
    for s in (-1, 1): m.quad('murs', [(s * 4.35, -.3, Z), (s * 4.35, -.3, za - .05), (s * 4.35, .045, za - .05), (s * 4.35, .045, Z)], 'ciment', (s, 0, 0), v=(0, .3))
    m.boites = [(0, 0, X, Z, 4.4), (-3.18, zp, 1.05, .06, .8), (3.18, zp, 1.05, .06, .8)]; m.pied[3] = za - .2; return m

def maison_d():
    """maison modeste en bois et terre : mur de terre sur clayonnage, poteaux apparents, toit à une pente"""
    m = Maison('maison_d', 5.6, 4.0, 2.6, 44, mur='mur_terre'); X, Z = 2.8, 2.0; hb = 2.0; p = (-1.75, -.9, 0, 1.92); f = (.75, 1.35, 1.15, 1.7); g = (-.3, .3, 1.15, 1.65)
    m.mur_face(m.av, -X, X, [p, f], y0=0); m.mur_face(m.ar, -X, X, (), [(-X, hb), (X, hb)], .3, 0, cols=(-1.85, 0, 1.85)); m.mur_face(m.dr, -Z, Z, [g], [(-Z, 2.6), (Z, hb)], .5, 0); m.mur_face(m.ga, -Z, Z, (), [(-Z, hb), (Z, 2.6)], .15, 0, cols=(0,))
    for F, a in ((m.av, X), (m.ar, X), (m.dr, Z), (m.ga, Z)): m.quad('murs', [F(-a, -.6), F(a, -.6), F(a, 0), F(-a, 0)], 'suie')
    G = (.92, .84, .76); m.baie(m.av, p, 'porte', col=(1.0, .70, .52), appui=False, soub=False, ret=.1); m.baie(m.av, f, 'fenetre', ret=.1, appui=False); m.baie(m.dr, g, 'fenetre', ret=.1, appui=False)
    m.volet(m.av, f[1], f[2], f[3], 1, 25, .58, col=(1.0, .72, .55)); m.volet(m.dr, g[0], g[2], g[3], -1, 15, .58, col=(1.0, .72, .55))
    for F, ss, h in ((m.av, (-2.76, -.4, 2.0, 2.76), lambda s: 2.55), (m.ar, (-2.76, -.9, .95, 2.76), lambda s: hb), (m.dr, (0.75,), lambda s: 2.27 - s * .14), (m.ga, (-.6,), lambda s: 2.27 + s * .14)):
        for s in ss: e = m.R.uniform(-.05, .05); m.poutre('ossature', F(s + e, -.4, .03), F(s, h(s), .03), .055, col=G)
    m.poutre('ossature', m.av(-2.8, 2.18, .03), m.av(2.8, 2.14, .03), .04, col=G); m.poutre('ossature_pres', m.ar(-2.8, 1.1, .02), m.ar(2.8, 1.16, .02), .035, col=G)
    for F, s in ((m.dr, -1), (m.ga, 1)): m.poutre('ossature_pres', F(-1.95, .95, .02), F(1.95, .9, .02), .035, col=G)
    za, zr = 2.95, -2.45; pt = (2.62 - 2.06) / 4.0; y = lambda z: 2.34 + z * pt; xs = [-3.25, -1.2, .9, 3.25]; dy = (.0, .03, -.02, .02); R = (.92, .84, .78)
    for i in range(3): m.pan((xs[i], y(zr) + dy[i], zr), (xs[i + 1], y(zr) + dy[i + 1], zr), (xs[i + 1], y(za) + dy[i + 1], za), (xs[i], y(za) + dy[i], za), (1, 2, 0)[i] / 3, R); m.quad('toit', [(xs[i], y(za) + dy[i] - .05, za), (xs[i + 1], y(za) + dy[i + 1] - .05, za), (xs[i + 1], y(za) + dy[i + 1], za), (xs[i], y(za) + dy[i], za)], 'metal', (0, 0, 1), v=(0, .5))
    for s, i in ((-1, 0), (1, 3)): m.rive((xs[i], y(zr), zr), (xs[i], y(za), za), (s, 0, 0), col=G)
    for k in range(6): x = -2.9 + 1.16 * k; m.poutre('chevrons_pres', (x, y(Z - .1) - .1, Z - .1), (x, y(za - .04) - .1, za - .04), .035, col=G, bouts=True)
    for x in (-3.0, 3.0): m.poutre('ossature', (x * .98, -.4, za - .18), (x, y(za) - .14, za - .18), .05, col=G); m.cercles.append((x, za - .18, .1))
    m.poutre('ossature', (-3.1, y(za - .18) - .1, za - .18), (3.1, y(za - .18) - .1, za - .18), .045, col=G)
    for x, z in ((-2.2, 1.4), (-.3, -.9), (1.7, .6), (2.6, -1.8), (.4, 2.2)): m.pierre(x, y(z), z, .15)
    m.pave('banc_pres', m.av, 1.0, 2.2, .3, .36, .16, .42, col=G); [m.pave('banc_pres', m.av, s, s + .08, -.05, .3, .2, .38, faces='avgd', col=G) for s in (1.1, 2.0)]
    m.pied[3] += .6; return m

def maison_e():
    """maison abandonnée : murs ternis et fissurés, porte entrouverte, volet décroché, fenêtre condamnée, tôles vieillies, herbes"""
    V = (.80, .84, .84); m = Maison('maison_e', 6.8, 5.4, 2.7, 55, teinte=V); hf = 1.4; X, Z = 3.4, 2.7; p = (-.45, .45, 0, 2.05); f1, f2 = (-2.6, -1.6, 1.02, 2.05), (1.6, 2.6, 1.02, 2.05)
    m.mur_face(m.av, -X, X, [p, f1, f2]); m.mur_face(m.ar, -X, X, (), du=.2, fissures=(-2.4, 1.0)); m.mur_face(m.dr, -Z, Z, (), pignon(m, hf), lignes=(2.7,), fissures=(.4,)); m.mur_face(m.ga, -Z, Z, (), pignon(m, hf), lignes=(2.7,), fissures=(-1.9,))
    m.soubassement(m.av, -X, X, vide=p[:2]); [m.soubassement(f, -a, a) for f, a in ((m.ar, X), (m.dr, Z), (m.ga, Z))]
    U = (.86, .80, .72); N = (.10, .09, .09); m.baie(m.av, p, 'ciment', col=N); m.volet(m.av, p[0] + .03, .06, 2.0, 1, 52, .84, 'porte', U, base=-.10)
    m.baie(m.av, f1, 'fenetre', col=(.7, .7, .7)); m.baie(m.av, f2, 'ciment', col=N)
    m.volet(m.av, f1[0], f1[2], f1[3], -1, 10, .5, col=U, tombe=-.32); m.volet(m.av, f2[1], f2[2], f2[3], 1, 60, .5, col=U)
    for y, a in ((1.18, .12), (1.5, -.09), (1.82, .05)): m.poutre('ouvertures', m.av(f2[0] - .15, y - a, .035), m.av(f2[1] + .12, y + a, .035), .03 + .02 * (y < 1.6), col=(.80, .74, .68)) if y != 1.5 else m.quad('ouvertures', [m.av(f2[0] - .12, 1.42, .05), m.av(f2[1] + .1, 1.36, .05), m.av(f2[1] + .1, 1.54, .05), m.av(f2[0] - .12, 1.6, .05)], 'bois', col=(.80, .74, .68))
    C = (.80, .66, .56); xs = [-3.9, -1.9, .1, 2.0, 3.95]; t = toit_2_pans(m, xs, hf + .08, 3.35, -3.25, 2.42, 2.45, (1, 2, 1, 0, 1, 2), {(0, 2)}, col=C, cb=U, faite_d=(.02, -.06, -.1, -.04, .02))
    a, b = xs[2], xs[3]; zq = 1.55; yf = lambda z: t(0, z) - .06                                                    # travée où le bas de la tôle a disparu
    m.pan((a, yf(zq), zq), (b, yf(zq), zq), (b, m.h + hf + .08 - .04, 0), (a, m.h + hf + .08 - .1, 0), .33, C, v=(0, .5), bords='')
    chevrons(m, (a + .1, (a + b) / 2, b - .1), t, 1.4, 3.25, 'charpente', col=U); m.poutre('charpente', (a, t(0, 2.5) - .04, 2.5), (b, t(0, 2.5) - .04, 2.5), .03, col=U)
    m.quad('charpente', [(a - .3, m.h - .04, .5), (b + .3, m.h - .04, .5), (b + .3, m.h - .04, Z - .05), (a - .3, m.h - .04, Z - .05)], 'suie', (0, 1, 0), col=(.3, .28, .27))   # plafond sombre
    ga, dr, hh = a - .3, b + .3, lambda z: t(0, z) - .12; D = (.16, .15, .15)                                            # combles noirs autour du trou
    m.quad('charpente', [(ga, m.h - .04, .5), (dr, m.h - .04, .5), (dr, hh(.5), .5), (ga, hh(.5), .5)], 'suie', (0, 0, 1), col=D)
    for x, s in ((ga, 1), (dr, -1)): m.quad('charpente', [(x, m.h - .04, Z), (x, m.h - .04, .5), (x, hh(.5), .5), (x, hh(Z), Z)], 'suie', (s, 0, 0), col=D)
    m.pan((b + .15, t(0, 2.9) + .02, 2.9), (b + 1.0, t(0, 2.9) + .16, 2.9), (b + 1.0, t(0, 1.3) + .06, 1.3), (b + .15, t(0, 1.3) + .03, 1.3), .33, (.72, .52, .42), v=(.1, .6), ferme=True)   # tôle soulevée
    chevrons(m, (-3.2, -2.0, -.9, 2.9), t, Z, 3.2, col=U)
    m.pan((1.1, .04, 4.7), (2.0, .10, 4.45), (1.55, .38, 3.05), (.7, .06, 3.3), .33, C, v=(.5, 1), ferme=True)                      # la tôle tombée devant la maison
    for x, z, l, h in ((-3.0, 3.05, .5, .75), (-1.2, 3.1, .4, .55), (1.0, 3.1, .45, .6), (3.0, 3.15, .55, .9), (3.75, 1.2, .5, .7), (3.8, -1.4, .55, .8), (-3.8, .3, .5, .75), (-3.85, -2.0, .55, .85), (-1.2, -3.05, .5, .7), (2.0, -3.1, .5, .8)): m.touffe(x, z, l, h)
    return m

T_ = .22   # épaisseur des murs cassés
def mur_epais(m, F, s0, s1, trous, haut, du, interieur='mur_terre', ti=(.72, .62, .56), cols=(), lignes=()):
    """mur cassé : face dehors, face dedans (reculée de T_), tranche de briques le long du sommet"""
    m.mur_face(F, s0, s1, trous, haut, du, cols=cols, lignes=lignes); G = lambda s, y, e=0: F(s, y, e - T_)
    m.mur_face(G, s0, s1, trous, haut, du, y0=0, cols=cols, lignes=(SOUB, *lignes), dedans=True, mat=interieur, teinte=ti)
    for (a, ya), (b, yb) in zip(haut, haut[1:]):
        k = m.suie(a, ya, trous, False) if m.suie else (1, 1, 1); q = [F(a, ya, 0), F(b, yb, 0), F(b, yb, -T_), F(a, ya, -T_)]
        vers = (0, 1, 0) if b - a > .02 else tuple((-1 if yb > ya else 1) * (F(1, 0)[i] - F(0, 0)[i]) for i in range(3)); L = min(1, math.hypot(b - a, yb - ya) / 1.0)
        m.quad('murs', q, 'tranche', vers, u=(0, max(.15, L)), v=(0, .35), col=k)

def sol_interieur(m, col):
    X, Z = m.w / 2 - T_, m.d / 2 - T_
    for a, b in ((-X, 0), (0, X)):
        for c, d in ((-Z, 0), (0, Z)): m.quad('murs', [(a, .03, d), (b, .03, d), (b, .03, c), (a, .03, c)], 'suie', (0, 1, 0), col=col)

def maison_f():
    """maison touchée par les combats : l'angle avant droit est tombé, la moitié du toit a disparu ; on peut entrer par la brèche"""
    m = Maison('maison_f', 7.0, 5.8, 2.7, 66, teinte=(.95, .92, .90)); hf = 1.45; X, Z = 3.5, 2.9; H = m.h; p = (-1.05, -.05, 0, 2.05); f = (-2.75, -1.75, 1.02, 2.05); g = (-.5, .5, 1.02, 2.02)
    sol_interieur(m, (.95, .82, .72))
    hav = [(-X, H), (.25, H), (.3, 2.45), (.62, 2.4), (.66, 1.95), (1.0, 1.75), (1.05, 1.2), (1.35, 1.0), (1.4, .5), (1.75, .42)]          # façade : s'arrête à la brèche
    hdr = [(-.75, .45), (-.35, .6), (-.3, 1.25), (.1, 1.45), (.14, 2.0), (.55, 2.3), (.6, H + hf * (1 - .6 / Z)), (Z, H)]                 # côté droit : l'avant est tombé
    har = [(-X, H), (-2.2, H), (-2.15, 2.3), (-1.5, 2.2), (-1.45, H), (X, H)]
    mur_epais(m, m.av, -X, 1.75, [p, f], hav, 0); mur_epais(m, m.dr, -.75, Z, (), hdr, .3, cols=(1.7,)); mur_epais(m, m.ar, -X, X, [g], har, .2); mur_epais(m, m.ga, -Z, Z, (), pignon(m, hf), .5, lignes=(H,))
    m.soubassement(m.av, -X, 1.75, vide=p[:2], bout=1); m.soubassement(m.dr, -.75, Z, bout=-1); m.soubassement(m.ar, -X, X); m.soubassement(m.ga, -Z, Z)
    U = (.82, .72, .64); m.baie(m.av, p, 'porte', ferme=False, col=U, ret=T_); m.baie(m.av, f, 'fenetre', ferme=False, col=U, ret=T_); m.baie(m.ar, g, 'fenetre', ferme=False, col=U, ret=T_)
    m.volet(m.av, f[0], f[2], f[3], -1, 14, .5, col=U, tombe=-.2); m.volet(m.av, p[0] + .02, .05, 2.0, 1, 100, .95, 'porte', U, base=-.12)       # porte grande ouverte vers l'extérieur
    xs = [-4.0, -2.0, .0, 1.9, 3.95]; C = (.92, .84, .80); t = toit_2_pans(m, xs, hf + .08, 3.45, -3.4, 2.44, 2.46, (0, 2, 1, 0, 2, 1), {(0, 2), (0, 3), (1, 3)}, col=C, faite_d=(.02, -.02, -.08, -.05, 0))
    chevrons(m, (.9, 1.8), t, .05, 2.3, 'charpente', col=U, r=.045); m.poutre('charpente', (2.7, t(0, .1) - .1, -.1), (2.95, 1.7, 1.5), .045, col=U, bouts=True); chevrons(m, (2.7, 3.4), t, -.05, -3.2, 'charpente', col=U, r=.045)
    m.poutre('charpente', (-.1, H + hf - .02, 0), (3.6, H + hf - .12, 0), .055, col=U, bouts=True); m.poutre('charpente', (0, t(0, 1.6) - .04, 1.6), (2.3, t(0, 1.6) - .14, 1.55), .035, col=U, bouts=True); m.poutre('charpente', (1.9, t(0, -1.7) - .04, -1.7), (3.9, t(0, -1.7) - .06, -1.7), .035, col=U, bouts=True)
    m.pan((.1, 1.75, 3.0), (1.05, 1.55, 3.15), (.95, 2.55, 1.75), (.05, 2.72, 1.7), .33, (.85, .72, .66), v=(.4, 1), ferme=True); m.pan((3.6, .15, 4.5), (4.5, .10, 4.2), (4.2, .70, 2.95), (3.3, .50, 3.25), .0, C, v=(.4, 1), ferme=True)   # tôles pendantes et tombées
    m.poutre('charpente', (2.9, .08, 4.1), (4.0, .85, 1.9), .05, col=U, bouts=True); m.poutre('charpente', (3.3, .05, 1.0), (2.5, .35, -.9), .045, col=U, bouts=True)
    m.tas(3.45, 2.3, .95, .95, .46); m.tas(1.3, 3.4, .7, .5, .24); m.tas(4.0, .4, .5, .8, .3); m.tas(2.4, -1.2, .8, .7, .26)
    for x, z in ((2.1, 4.1), (4.4, 2.0), (4.3, 3.3), (.9, 3.9), (.7, 1.0)): m.pierre(x, -.02, z, m.R.uniform(.1, .17), nom='tranche')
    m.boites = [(-2.3, Z - .11, 1.2, .16, 3.0), (.85, Z - .11, .9, .16, 1.6), (X - .11, -1.1, .16, 1.75, 2.6), (0, -Z + .11, X, .16, 3.0), (-X + .11, 0, .16, Z, 3.6), (3.5, 2.4, .35, .35, .5)]; return m      # brèche : 1,3 m libres entre le mur et les gravats, le joueur (0,5 m de rayon) passe

def maison_g():
    """maison brûlée : murs noircis au-dessus des ouvertures, charpente calcinée à nu, reste de porte, tôles tordues ; flammes = effets du jeu"""
    m = Maison('maison_g', 6.4, 5.2, 2.7, 77, teinte=(.86, .80, .76)); hf = 1.4; X, Z = 3.2, 2.6; H = m.h; p = (-.5, .5, 0, 2.05); f1, f2 = (-2.45, -1.45, 1.02, 2.05), (1.45, 2.45, 1.02, 2.05); g = (-.45, .45, 1.05, 2.0)
    def suie(s, y, trous, dedans):
        k = 1.0 - .35 * max(0, (y - 1.9) / 1.2)
        for a, b, y0, y1 in trous:
            if y > y0 - .05: d = max(a - s, s - b, 0); k = min(k, .30 + .70 * min(1, d / .55) + .25 * max(0, (y1 - .6 - y)) + .12 * max(0, y - y1))
        if dedans: k *= .55
        k = max(.22, min(1, k)); return (k, k * .97, k * .95)
    m.suie = suie; sol_interieur(m, (.40, .36, .34)); el = lambda b: (b[0] - .5, b[1] + .5)
    hpi = [(-Z, H), (-1.2, H + hf * (1 - 1.2 / Z)), (-.6, H + hf * .62), (0, H + hf * .8), (.4, H + hf * .55), (1.0, H + hf * (1 - 1.0 / Z)), (Z, H)]; hav = [(-X, 2.55), (-2.5, H), (.9, H), (1.0, 2.5), (1.9, 2.42), (2.1, H), (X, 2.6)]
    mur_epais(m, m.av, -X, X, [p, f1, f2], hav, 0, cols=(*el(p), *el(f1), *el(f2)), lignes=(2.42,)); mur_epais(m, m.ar, -X, X, [g], [(-X, H), (X, H)], .2, cols=el(g)); mur_epais(m, m.dr, -Z, Z, [g], pignon(m, hf), .4, cols=el(g), lignes=(H,)); mur_epais(m, m.ga, -Z, Z, (), hpi, .1, lignes=(H,))
    K = (.62, .58, .56); m.soubassement(m.av, -X, X, vide=p[:2], col=K); [m.soubassement(f, -a, a, col=K) for f, a in ((m.ar, X), (m.dr, Z), (m.ga, Z))]
    B = (.85, .8, .78); anc = m.teinte; m.teinte = (.42, .38, .36)
    for F, b in ((m.av, p), (m.av, f1), (m.av, f2), (m.ar, g), (m.dr, g)): m.baie(F, b, 'porte', ferme=False, bois='bois_brule', col=B, ret=T_, appui=False)
    m.teinte = anc; q = [m.av(-.5, .05, -.1), m.av(.32, .05, -.1), m.av(.30, 1.05, -.1), m.av(.05, .82, -.1), m.av(-.2, 1.42, -.1), m.av(-.5, 1.2, -.1)]; uv = [reg('porte', (a[0] + .5), 1 - a[1] / 2.05) for a in q]      # bas de porte calciné
    c = [(.55, .5, .46), (.55, .5, .46), (.16, .15, .15), (.14, .13, .13), (.12, .12, .12), (.14, .13, .13)]; m.face('ouvertures', q, uv, 'menuiserie', (0, 0, 1), c); m.face('ouvertures', q, uv, 'menuiserie', (0, 0, -1), c)
    m.volet(m.av, f1[0], f1[2], f1[3], -1, 18, .5, col=(.30, .27, .26), tombe=-.4)
    C = (.50, .42, .38); xs = [-3.7, -1.7, .4, 2.2, 3.75]; t = toit_2_pans(m, xs, hf + .08, 3.15, -3.15, 2.42, 2.42, (1, 0, 2, 1, 1), {(0, 1), (0, 2), (0, 3), (1, 2), (1, 0)}, col=C, bois='bois_brule', cb=B, faite_d=(-.02, -.08, -.14, -.06, 0))
    m.poutre('charpente', (-1.8, H + hf - .02, 0), (3.6, H + hf - .02, 0), .055, 'bois_brule', B, True)
    chevrons(m, (-1.5, -.5, 1.7, 2.8), t, .05, 3.0, 'charpente', 'bois_brule', B, .045); chevrons(m, (-3.0, -2.1, .8, 1.8), t, -.05, -3.0, 'charpente', 'bois_brule', B, .045)
    m.poutre('charpente', (.6, t(0, .3) - .1, .3), (.95, .5, 1.6), .05, 'bois_brule', B, True); m.poutre('charpente', (-1.7, t(0, 1.7) - .04, 1.7), (.3, t(0, 1.7) - .04, 1.7), .032, 'bois_brule', B, True); m.poutre('charpente', (-3.2, t(0, -1.6) - .04, -1.6), (-1.6, t(0, -1.6) - .04, -1.6), .032, 'bois_brule', B, True)
    m.pan((-.2, .35, 1.6), (.8, .15, 1.9), (1.3, 1.5, -.6), (.2, 1.75, -.9), .33, C, v=(.2, 1), ferme=True); m.pan((2.0, 1.55, 3.05), (2.95, 1.75, 3.15), (2.95, 2.6, 2.0), (2.0, 2.62, 1.95), 0, C, v=(.4, 1), ferme=True)
    N = (.34, .30, .29); m.tas(-1.2, -.4, 1.2, 1.0, .35, col=N); m.tas(1.7, .3, .9, 1.1, .3, col=N); m.tas(1.0, 3.3, .7, .45, .16, col=(.42, .38, .36))
    for a, b in (((-2.6, .1, .6), (-.2, .5, -1.2)), ((1.2, .08, 3.7), (2.4, .22, 3.0)), ((-.9, .05, 3.9), (.2, .08, 3.35)), ((2.2, .1, 1.4), (.9, .55, -1.0))): m.poutre('gravats', a, b, .045, 'bois_brule', B, True)
    m.boites = [(-1.85, Z - .11, 1.35, .16, 3.0), (1.85, Z - .11, 1.35, .16, 3.0), (X - .11, 0, .16, Z, 3.5), (-X + .11, 0, .16, Z, 3.0), (0, -Z + .11, X, .16, 3.0)]; return m

TOUTES = {'b': maison_b, 'c': maison_c, 'd': maison_d, 'e': maison_e, 'f': maison_f, 'g': maison_g}
if __name__ == '__main__':
    for k in (sys.argv[1:] or list(TOUTES)): TOUTES[k]().exporter()
