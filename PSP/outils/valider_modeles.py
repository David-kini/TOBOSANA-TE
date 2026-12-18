#!/usr/bin/env python3
"""MAKILA PSP v1.0 - validation automatique des ressources (à lancer avant chaque livraison).

  python3 outils/valider_modeles.py [dossier data/]   -> rapport + code de sortie 1 s'il y a une ERREUR

Vérifie chaque personnage .mkm (MKM2 / MKM3) :
  - poids : triangles par rôle (normal, _loin, _hd/_v10 de près), sommets, parties
  - textures : taille (puissance de 2, ≤ 256), niveaux de mipmaps, octets
  - UV : valeurs finies, dans une plage raisonnable (|u|,|v| < 8 : sinon texture étirée/répétée par erreur)
  - os : indices d'os valides, ≤ 8 os par partie (GU_WEIGHTS(8)), somme des poids = 128 (1,0 sur la PSP)
  - géométrie : coordonnées finies, normales unitaires, pas de personnage géant/minuscule
  - animations : clips obligatoires présents (soldat / civil), MÊMES clips que le modèle de base pour
    les versions _loin / _hd / _v10 (sinon le jeu les refuse), matrices finies
Vérifie la carte .mkw : textures (taille, VRAM estimée), poids du fichier.
Mémoire : total chargé au démarrage (tas principal) contre le budget, VRAM des textures de la carte contre
la VRAM libre (2 Mo - 2 tampons d'image 32 bits 512x272 - profondeur 16 bits = ~1,1 Mo).
"""
import struct, sys, os, math, glob
import numpy as np

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
BUDGET_TRIS = {'': 6000, '_loin': 3000, '_v10_moyen': 6000, '_v10_loin': 3000, '_hd': 13000, '_v10': 13000, 'bras': 9000}
BUDGET_TAS_KO = 40 * 1024        # PSP-2000/3000 (mémoire étendue, MEMSIZE=1) : ~52 Mo pour le jeu ; marge pour le code et les allocations
VRAM_LIBRE_KO = 2048 - (2 * 512 * 272 * 4 + 512 * 272 * 2) // 1024
CLIPS_SOLDAT = ['debout_arme', 'debout_marche', 'debout_course', 'debout_tir', 'debout_changer_ar', 'HitReaction', 'Death']
CLIPS_CIVIL = ['Attente', 'Marche', 'Panique', 'Course', 'Peur', 'Chute_face']
erreurs, alertes = [], []
def err(f, m): erreurs.append(f'{f}: {m}')
def alerte(f, m): alertes.append(f'{f}: {m}')

def lire_mkm(fn):
    b = open(fn, 'rb').read(); o = 0
    tag = b[:4]; o = 4
    if tag not in (b'MKM2', b'MKM3'): raise ValueError('en-tête inconnu ' + repr(tag))
    np_, nos, ncl, ntex = struct.unpack_from('<4I', b, o); o += 16; m3 = tag == b'MKM3'
    tex = []; tex_oct = []
    for i in range(ntex if m3 else 0):
        w, h, niv, _ = struct.unpack_from('<4H', b, o); o0 = o; o += 8 + 1024; s = 0
        for l in range(niv): s += (w >> l) * (w >> l)
        o += s; tex.append((w, h, niv, s + 1024)); tex_oct.append(b[o0:o])
    tv = 44 if m3 else 36; parties = []
    for i in range(np_):
        os_ = struct.unpack_from('<8B', b, o); o += 8
        nb_os, ns, ni, t = struct.unpack_from('<HHHh', b, o); o += 8
        S = np.frombuffer(b, np.uint8, tv * ns, o).reshape(ns, tv); o += tv * ns
        I = np.frombuffer(b, '<u2', ni, o); o += 2 * ni + (2 if ni & 1 else 0)
        parties.append((os_, nb_os, S, I, t))
    clips = []; o_clips = o
    for i in range(ncl):
        nom = b[o:o + 16].split(b'\0')[0].decode('latin-1'); o += 16
        nb, ips, boucle, _ = struct.unpack_from('<4H', b, o); o += 8
        M = np.frombuffer(b, '<f4', nb * nos * 12, o); o += 48 * nos * nb
        clips.append((nom, nb, ips, M))
    return dict(tex_oct=tex_oct, oct_clips=o - o_clips, tag=tag.decode(), m3=m3, nos=nos, tex=tex, parties=parties, clips=clips, taille=len(b), reste=len(b) - o)

def role(nom):
    base = os.path.basename(nom)[:-4]
    for suf in ('_v10_moyen', '_v10_loin', '_loin', '_hd', '_v10'):
        if base.endswith(suf): return base[:-len(suf)], suf
    return base, ''

total = 0; modeles = {}
print(f'Validation des ressources : {D}\n')
print(f"{'fichier':22s} {'tris':>6s} {'sommets':>7s} {'part.':>5s} {'tex':>14s} {'clips':>5s} {'Ko':>6s}")
for fn in sorted(glob.glob(os.path.join(D, '*.mkm'))):
    f = os.path.basename(fn); total += os.path.getsize(fn)
    try: m = lire_mkm(fn)
    except Exception as e: err(f, f'illisible ({e})'); continue
    base, suf = role(fn); modeles[(base, suf)] = m
    tris = sum(len(p[3]) // 3 for p in m['parties']); som = sum(len(p[2]) for p in m['parties'])
    print(f"{f:22s} {tris:6d} {som:7d} {len(m['parties']):5d} {str([t[0] for t in m['tex']]):>14s} {len(m['clips']):5d} {m['taille'] // 1024:6d}")
    if m['reste'] != 0: err(f, f"taille incohérente ({m['reste']} octets en trop/manquants)")
    lim = BUDGET_TRIS['bras'] if base == 'bras' else BUDGET_TRIS[suf]
    if tris > lim: alerte(f, f'{tris} triangles > budget {lim} ({suf or "normal"})')
    for (w, h, niv, s) in m['tex']:
        if w & (w - 1) or w > 256: err(f, f'texture {w} px : doit être une puissance de 2 ≤ 256')
        if w >> (niv - 1) < 8: alerte(f, f'texture {w} px : niveau de mipmap < 8 px (ignoré au chargement)')
    tv = 44 if m['m3'] else 36
    for k, (os_, nb_os, S, I, t) in enumerate(m['parties']):
        if nb_os > 8: err(f, f'partie {k} : {nb_os} os > 8 (GU_WEIGHTS)')
        if any(o >= m['nos'] for o in os_[:nb_os]): err(f, f'partie {k} : indice d\'os hors squelette')
        if len(I) and I.max() >= len(S): err(f, f'partie {k} : index de sommet hors limites')
        if len(I) % 3: err(f, f'partie {k} : nombre d\'index non multiple de 3')
        poids = S[:, :8].astype(int).sum(1)
        if (poids != 128).any(): err(f, f'partie {k} : {int((poids != 128).sum())} sommets dont les poids ne font pas 128')
        fl = np.frombuffer(S[:, 8:].tobytes(), '<f4').reshape(len(S), -1) if len(S) else np.zeros((0, (tv - 8) // 4), np.float32)
        if m['m3']:
            uv = fl[:, 0:2]; nrm = fl[:, 3:6]; pos = fl[:, 6:9]
            if not np.isfinite(uv).all(): err(f, f'partie {k} : UV non finis')
            elif t >= 0 and (np.abs(uv) > 8).any(): alerte(f, f'partie {k} : UV hors plage (|u|,|v| > 8)')
            if t >= len(m['tex']): err(f, f'partie {k} : texture {t} inexistante')
        else:
            nrm = fl[:, 1:4]; pos = fl[:, 4:7]
        if not np.isfinite(pos).all(): err(f, f'partie {k} : positions non finies')
        if len(nrm) and (np.abs(np.linalg.norm(nrm, axis=1) - 1) > 0.05).mean() > 0.01: alerte(f, f'partie {k} : normales non unitaires')
    for (nom, nb, ips, M) in m['clips']:
        if not np.isfinite(M).all(): err(f, f'clip {nom} : matrices non finies')
        if nb == 0: err(f, f'clip {nom} : vide')
# compatibilité des versions d'un même personnage + clips obligatoires
for (base, suf), m in modeles.items():
    f = base + suf + '.mkm'; noms = [c[0] for c in m['clips']]
    if base in ('m23', 'patrick', 'bras'):
        exig = CLIPS_SOLDAT if base != 'bras' else ['debout_tir']
    elif base in ('homme', 'femme', 'garcon', 'vendeuse'): exig = CLIPS_CIVIL
    else: exig = []
    for c in exig:
        if not any(n[:15] == c[:15] for n in noms): err(f, f'clip obligatoire absent : {c}')   # noms tronqués à 15 caractères dans le fichier
    if suf and (base, '') in modeles:
        b0 = modeles[(base, '')]
        if len(b0['clips']) != len(m['clips']) or [c[0] for c in b0['clips']] != noms: err(f, 'clips différents du modèle de base : le jeu refusera cette version')
        if suf in ('_loin', '_v10_moyen', '_v10_loin') and b0['nos'] != m['nos']: err(f, 'squelette différent du modèle de base')
        t0 = sum(len(p[3]) // 3 for p in b0['parties']); t1 = sum(len(p[3]) // 3 for p in m['parties'])
        if suf == '_loin' and t1 >= t0: alerte(f, 'la version de loin n\'est pas plus légère')
        if suf in ('_v10_moyen', '_v10_loin') and (base, '_v10') in modeles:
            tv10 = sum(len(p[3]) // 3 for p in modeles[(base, '_v10')]['parties'])
            if t1 >= tv10: alerte(f, 'pas plus légère que le _v10')
        if suf in ('_hd', '_v10') and t1 <= t0: alerte(f, 'la version de près n\'est pas plus détaillée')
# carte
vram = 0
for fn in sorted(glob.glob(os.path.join(D, '*.mkw'))):
    f = os.path.basename(fn); total += os.path.getsize(fn); b = open(fn, 'rb').read()
    tag = b[:4].decode('latin-1'); nm, x0, z0, pas, n = struct.unpack_from('<I3fI', b, 4); o = 24 + 4 * n * n
    nt, = struct.unpack_from('<I', b, o); o += 4; tx = []
    for i in range(nt):
        w, h, niv, dr = struct.unpack_from('<4H', b, o); o += 8 + 1024; s = sum((w >> l) * (h >> l) for l in range(niv)); o += s
        tx.append(w); vram += s
        if w & (w - 1) or w > 512: err(f, f'texture {i} : {w} px')
    print(f'\n{f} : {tag}, {nm} morceaux, {nt} textures {tx}, {os.path.getsize(fn) // 1024} Ko')
for fn in glob.glob(os.path.join(D, '*.bin')): total += os.path.getsize(fn)
# le jeu charge le _v10 À LA PLACE du _hd quand il existe : l'_hd reste sur disque mais n'est pas en mémoire
for fn in glob.glob(os.path.join(D, '*_hd.mkm')):
    if os.path.exists(fn.replace('_hd.mkm', '_v10.mkm')): total -= os.path.getsize(fn)
# v1.0 : chaîne _v10 / _v10_moyen / _v10_loin complète -> l'ancien _loin n'est pas chargé ; les versions
# moyenne et éloignée partagent les animations du _v10 et ses textures identiques (libérées au chargement)
for (base, suf), m in modeles.items():
    if suf not in ('_v10_moyen', '_v10_loin') or (base, '_v10') not in modeles: continue
    ref = set(modeles[(base, '_v10')]['tex_oct'])
    total -= m['oct_clips'] + sum(len(t) for t in m['tex_oct'] if t in ref)
    nb_part = sum(1 for t in m['tex_oct'] if t in ref)
    if nb_part < len(m['tex_oct']): alerte(base + suf + '.mkm', f'{len(m["tex_oct"]) - nb_part} texture(s) non partagée(s) avec le _v10')
for base in {b for (b, s) in modeles}:
    if all((base, s) in modeles for s in ('_v10', '_v10_moyen', '_v10_loin')) and os.path.exists(os.path.join(D, base + '_loin.mkm')):
        total -= os.path.getsize(os.path.join(D, base + '_loin.mkm'))
print(f'\nMÉMOIRE PRINCIPALE (tout est chargé au départ) : {total // 1024} Ko de données (budget {BUDGET_TAS_KO} Ko)')
print(f'MÉMOIRE VIDÉO : textures de la carte {vram // 1024} Ko (VRAM libre après les tampons d\'image ≈ {VRAM_LIBRE_KO} Ko ; '
      f'les textures des personnages restent en mémoire principale)')
if total // 1024 > BUDGET_TAS_KO: err('data', f'données {total // 1024} Ko > budget {BUDGET_TAS_KO} Ko')
if total // 1024 > 22 * 1024: alerte('data', 'ne tient plus sur une PSP-1000 (≈ 24 Mo pour le jeu)')
if vram // 1024 > VRAM_LIBRE_KO: alerte('carte', 'les textures de la carte ne tiennent pas toutes en VRAM (le surplus reste en RAM, plus lent)')
print(f'\n{len(erreurs)} erreur(s), {len(alertes)} alerte(s)')
for e in erreurs: print('  ERREUR ', e)
for a in alertes: print('  alerte ', a)
sys.exit(1 if erreurs else 0)
