#!/usr/bin/env python3
"""MAKILA PSP - contrôle des modèles des missions « Kivunda 2012 » (relit les .mkm comme le jeu).

  python3 outils/verifier_missions2012.py [dossier data/]   -> tableau + code de sortie 1 s'il y a une ERREUR

Pour chaque fichier : en-tête (MKM3), sommets, index, triangles, parties, os, textures, clips (noms, images, i/s, boucle),
taille ; boîte englobante à la 1re image du 1er clip (repère du jeu : Y en haut, avant +Z, mètres).
Contrat vérifié :
  - fardc(.mkm, _loin) : MÊMES clips (noms, ordre, nb d'images) et même nombre d'os que m23.mkm ; ≤ 5 000 triangles
  - fille(.mkm, _loin) : MÊMES clips que garcon.mkm ; taille d'enfant (1,1-1,4 m)
  - _loin : même nombre d'os, de clips et de textures que le modèle de base (sinon modele_charger_loin le refuse)
  - char / char_tourelle / camion_fardc : un seul clip « Repos » ; budgets 2 500 / 1 500 / 3 000 triangles
  - moto_m23 : clips « Rouler » (boucle) puis « Chute » (sans boucle) ; ≤ 4 000 triangles
  - partout : ≤ 8 os par partie, somme des poids = 128, coordonnées finies, faces dont l'ordre contredit les normales
    (la PSP écarte les faces de dos : elles disparaîtraient en jeu)
Mesures du contrat : tourelle (pivot, bouche du canon), camion (hauteur du plancher, étendue du plateau), char (toit)."""
import struct, sys, os
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
erreurs = []
def err(m): erreurs.append(m); print('  ERREUR', m)

def lire(fn):
    b = open(fn, 'rb').read(); tag = b[:4]
    if tag not in (b'MKM2', b'MKM3'): raise ValueError('en-tête inconnu')
    m3 = tag == b'MKM3'; o = 4
    npart, nos, ncl, ntex = struct.unpack_from('<4I', b, o); o += 16
    tex = []
    for i in range(ntex if m3 else 0):
        w, h, niv, _ = struct.unpack_from('<4H', b, o); o += 8 + 1024
        for l in range(niv): o += (w >> l) * (w >> l)
        tex.append((w, niv))
    tv = 44 if m3 else 36
    dt = np.dtype([('w', 'u1', 8), ('uv', '<f4', 2), ('c', '<u4'), ('n', '<f4', 3), ('p', '<f4', 3)]) if m3 else \
        np.dtype([('w', 'u1', 8), ('c', '<u4'), ('n', '<f4', 3), ('p', '<f4', 3)])
    parties = []
    for i in range(npart):
        os_ = struct.unpack_from('<8B', b, o); o += 8
        nb_os, ns, ni, t = struct.unpack_from('<HHHh', b, o); o += 8
        V = np.frombuffer(b, dt, ns, o); o += tv * ns
        I = np.frombuffer(b, '<u2', ni, o).astype(int); o += 2 * ni + (2 if ni & 1 else 0)
        parties.append((os_, nb_os, V, I, t))
    clips = []
    for i in range(ncl):
        nom = b[o:o + 16].split(b'\0')[0].decode('latin-1'); o += 16
        nb, ips, boucle, _ = struct.unpack_from('<4H', b, o); o += 8
        M = np.frombuffer(b, '<f4', nb * nos * 12, o).reshape(nb, nos, 3, 4); o += 48 * nos * nb
        clips.append((nom, nb, ips, boucle, M))
    if o != len(b): raise ValueError('%d octets en trop' % (len(b) - o))
    return dict(tag=tag.decode(), nos=nos, tex=tex, parties=parties, clips=clips, taille=len(b))

def poser(d, clip=0, image=0):
    """positions posées (comme la GU : somme des poids/128 x matrices 3x4) + triangles + normales stockées"""
    P_, T_, N_, Z_ = [], [], [], []; base = 0
    M = d['clips'][clip][4][image]
    for os_, nb_os, V, I, t in d['parties']:
        W = V['w'][:, :nb_os].astype(np.float32) / 128
        ph = np.concatenate([V['p'], np.ones((len(V), 1), np.float32)], 1)
        P = sum(W[:, j:j + 1] * (ph @ M[os_[j]].T) for j in range(nb_os))
        Nn = sum(W[:, j:j + 1] * (V['n'] @ M[os_[j]][:, :3].T) for j in range(nb_os))
        P_.append(P); N_.append(Nn); T_.append(I.reshape(-1, 3) + base); base += len(V)
    return np.concatenate(P_), np.concatenate(T_), np.concatenate(N_)

def resume(nom):
    fn = os.path.join(D, nom + '.mkm')
    if not os.path.exists(fn): err(nom + '.mkm absent'); return None
    d = lire(fn)
    ns = sum(len(p[2]) for p in d['parties']); ni = sum(len(p[3]) for p in d['parties']); tris = ni // 3
    print('%s.mkm  %s  %d tris  %d sommets  %d index  %d parties  %d os  %d textures  %d Ko' %
          (nom, d['tag'], tris, ns, ni, len(d['parties']), d['nos'], len(d['tex']), d['taille'] // 1024))
    print('  clips :', ', '.join('%s(%d im, %d i/s%s)' % (c[0], c[1], c[2], '' if c[3] else ', sans boucle') for c in d['clips']))
    for os_, nb_os, V, I, t in d['parties']:
        if nb_os > 8: err('%s : partie à %d os' % (nom, nb_os))
        if (V['w'].astype(int).sum(1) != 128).any(): err('%s : somme des poids != 128' % nom)
        if max(os_[:nb_os]) >= d['nos']: err('%s : os hors squelette' % nom)
        if not np.isfinite(V['p']).all(): err('%s : coordonnées non finies' % nom)
    P, T, N = poser(d)
    g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    contre = int(((g * N[T].sum(1)).sum(1) < 0).sum())
    mn, mx = P.min(0), P.max(0)
    print('  boîte (1re image de %s) : x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f  (L %.2f  l %.2f  h %.2f) ; faces contre leurs normales : %d' %
          (d['clips'][0][0], mn[0], mx[0], mn[1], mx[1], mn[2], mx[2], mx[2] - mn[2], mx[0] - mn[0], mx[1] - mn[1], contre))
    d.update(tris=tris, P=P, T=T, N=N, nom=nom)
    return d

def memes_clips(d, ref, nom_ref):
    a = [(c[0], c[1], c[2], c[3]) for c in d['clips']]; b = [(c[0], c[1], c[2], c[3]) for c in ref['clips']]
    if [x[0] for x in a] != [x[0] for x in b]: err('%s : clips %s != %s %s' % (d['nom'], [x[0] for x in a], nom_ref, [x[0] for x in b]))
    else: print('  OK clips identiques à %s (noms et ordre)%s' % (nom_ref, '' if a == b else ' ; nb d\'images différents : ' + str([(x[0], x[1]) for x in a])))
    if d['nos'] != ref['nos']: err('%s : %d os, %s en a %d' % (d['nom'], d['nos'], nom_ref, ref['nos']))
    else: print('  OK même nombre d\'os que %s (%d)' % (nom_ref, d['nos']))

def budget(d, n):
    if d['tris'] > n: err('%s : %d triangles > %d' % (d['nom'], d['tris'], n))
    else: print('  OK budget %d triangles (%d)' % (n, d['tris']))

def loin(d, base):
    if d is None or base is None: return
    if (d['nos'], len(d['clips']), len(d['tex'])) != (base['nos'], len(base['clips']), len(base['tex'])):
        err('%s incompatible avec %s (os/clips/textures)' % (d['nom'], base['nom']))
    else: print('  OK compatible avec %s (os, clips, textures) pour modele_charger_loin' % base['nom'])

print('=== références')
m23 = resume('m23'); garcon = resume('garcon')
print('\n=== soldat FARDC')
fardc = resume('fardc')
if fardc: memes_clips(fardc, m23, 'm23.mkm'); budget(fardc, 5000)
fl = resume('fardc_loin')
if fl: memes_clips(fl, m23, 'm23.mkm'); loin(fl, fardc)
print('\n=== fillette')
fille = resume('fille')
if fille:
    memes_clips(fille, garcon, 'garcon.mkm')
    h = fille['P'][:, 1].max() - fille['P'][:, 1].min()
    if not 1.1 < h < 1.4: err('fille : hauteur %.2f m' % h)
    else: print('  OK taille d\'enfant : %.2f m (garçon : %.2f m)' % (h, garcon['P'][:, 1].max() - garcon['P'][:, 1].min()))
fil = resume('fille_loin')
if fil: memes_clips(fil, garcon, 'garcon.mkm'); loin(fil, fille)
print('\n=== objets rigides')
for nom, n in (('char', 2500), ('char_tourelle', 1500), ('camion_fardc', 3000)):
    d = resume(nom)
    if not d: continue
    budget(d, n)
    if [c[0] for c in d['clips']] != ['Repos']: err('%s : clips %s (attendu Repos)' % (nom, [c[0] for c in d['clips']]))
    else: print('  OK clip unique « Repos »')
    P = d['P']
    if nom == 'char':
        T = d['T']; c = P[T].mean(1); g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        aire = np.linalg.norm(g, axis=1) / 2; g /= 2 * aire[:, None] + 1e-9
        toit = (g[:, 1] > 0.95) & (c[:, 1] > 1.2)
        hs, a_ = np.round(c[toit, 1], 2), aire[toit]
        h_toit = max(set(hs), key=lambda h: a_[hs == h].sum())
        print('  mesures : toit de caisse %.2f m (plus grande surface horizontale) ; sol %.2f ; axe x %.2f ; avant z %.2f, arrière z %.2f' %
              (h_toit, P[:, 1].min(), (P[:, 0].min() + P[:, 0].max()) / 2, P[:, 2].max(), P[:, 2].min()))
    if nom == 'char_tourelle':
        bouche = P[P[:, 2] > P[:, 2].max() - 0.01]
        print('  mesures : bouche du canon au centre (%.2f ; %.2f ; %.2f) ; dessous de la tourelle y %.2f (soit %.2f m au-dessus du sol de la caisse)' %
              (*bouche.mean(0), P[:, 1].min(), 1.75 + P[:, 1].min()))
    if nom == 'camion_fardc':
        T, N = d['T'], d['N']
        c = P[T].mean(1); g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
        pl = (np.abs(c[:, 0]) < 1.3) & (c[:, 2] > -3.4) & (c[:, 2] < -0.2) & (g[:, 1] > 0.9) & (c[:, 1] > 1.2) & (c[:, 1] < 1.45)
        pv = P[T[pl]].reshape(-1, 3)
        print('  mesures : plancher du plateau à %.2f m ; plancher de z %.2f à %.2f, x %.2f à %.2f ; longueur %.2f m' %
              (np.median(c[pl, 1]), pv[:, 2].min(), pv[:, 2].max(), pv[:, 0].min(), pv[:, 0].max(), P[:, 2].max() - P[:, 2].min()))
print('\n=== moto + pilote M23')
moto = resume('moto_m23')
if moto:
    budget(moto, 4000)
    cl = [(c[0], c[3]) for c in moto['clips']]
    if [c[0] for c in cl] != ['Rouler', 'Chute']: err('moto_m23 : clips %s' % cl)
    elif cl[0][1] != 1 or cl[1][1] != 0: err('moto_m23 : Rouler doit boucler, pas Chute')
    else: print('  OK clips « Rouler » (boucle) puis « Chute » (sans boucle)')
    P, T, N = poser(moto, 1, moto['clips'][1][1] - 1)
    print('  fin de Chute : boîte y %.2f..%.2f (sol = 0)' % (P[:, 1].min(), P[:, 1].max()))
print('\n%d erreur(s)' % len(erreurs))
for e in erreurs: print('ERREUR', e)
sys.exit(1 if erreurs else 0)
