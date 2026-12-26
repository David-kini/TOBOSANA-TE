"""MAKILA.PAK : toutes les données du jeu dans une archive (src/pak.c). faire_pak.py DOSSIER_CONVERTI PSP/data PSP/contenus/sources SORTIE"""
import os, struct, sys, zlib
from concurrent.futures import ProcessPoolExecutor
conv, data, contenus, sortie = sys.argv[1:5]; S = 2048
def cle(n):
    h = 2166136261
    for b in n.encode(): h = (h ^ b) * 16777619 & 0xffffffff
    return h
liste = {}
CARTES = 'kivunda mabila fuite pinga camps mabila_ruines goma sud_kivu couchant pack03'.split()
MODELES = os.environ.get('MODELES', '').split()
utiles = set()
for f in sorted(os.listdir(conv)):
    if f.endswith('.mkv') and f[:-4] in CARTES: liste['data/' + f] = conv + '/' + f
    elif f.endswith('.mkp') and (not MODELES or f[:-4] in MODELES):
        liste['data/' + f] = conv + '/' + f; d = open(conv + '/' + f, 'rb').read(); np, nos, ncl, ntex = struct.unpack_from('<4I', d, 4); op, oc = struct.unpack_from('<2I', d, 32)
        for i in range(ntex): utiles.add('t_%08x' % struct.unpack_from('<I', d, 64 + 8 * i)[0])
        for i in range(ncl): utiles.add('c_%08x' % struct.unpack_from('<I', d, oc + 32 * i + 24)[0])
for r in sorted(utiles):
    if os.path.exists(conv + '/' + r): liste[r] = conv + '/' + r
    else: print('absent :', r)
liste['data/sons.adp'] = conv + '/sons.adp'
for f in os.listdir(data):
    if f.endswith('.bin') and f not in ('sons.bin', 'villes_images.bin') and not any(f.startswith(p) for p in ('essai', 'pack0')): liste['data/' + f] = data + '/' + f
for f in ('menu_fond.bin', 'photo_feu.bin', 'logo.bin'): liste['data/' + f] = conv + '/' + f   # images_ps2.py : 640 x 448
for m in ('mission_014', 'patrouille_est'): liste[f'data/{m}.dat'] = f'{contenus}/missions/{m}/mission.dat'
tailles = conv + '/tailles'; open(tailles, 'wb').write(struct.pack('<I', max(os.path.getsize(conv + f'/{c}.mkv') for c in CARTES))); liste['tailles'] = tailles
def compresser(a):
    n, f = a; d = open(f, 'rb').read(); z = zlib.compress(d, 9)
    return n, len(d), None if 'musique' in n or n == 'data/sons.adp' or len(z) > len(d) * 0.95 else z, d
if __name__ == '__main__':
    with ProcessPoolExecutor() as ex: r = list(ex.map(compresser, sorted(liste.items(), key=lambda q: q[0]), chunksize=4))
    assert len({cle(n) for n, *_ in r}) == len(r); pos = (16 + 16 * len(r) + S - 1) // S; tab = []; corps = bytearray()
    for n, t, z, d in r:
        b = z if z is not None else d; tab.append((cle(n), pos + len(corps) // S, len(z) if z is not None else 0, t)); corps += b; corps += bytes(-len(corps) % S)
    tete = b'MPAK' + struct.pack('<III', len(r), 0, 0) + b''.join(struct.pack('<4I', *e) for e in sorted(tab)); tete += bytes(-len(tete) % S)
    open(sortie, 'wb').write(tete + corps); print(len(r), 'fichiers,', sum(e[3] for e in tab) >> 10, 'Ko ->', (len(tete) + len(corps)) >> 10, 'Ko')
