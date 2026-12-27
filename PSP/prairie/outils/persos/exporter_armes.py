"""Assemble les armes pour la PSP -> data/armes.bin : texture 256 en 256 couleurs, maillages à trois finesses en bandes, pièces mobiles à part, places de la main gauche, de la bouche du canon et du tranchant.
Usage : exporter_armes.py sortie.bin"""
import sys, os, struct
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ICI, os.path.dirname(ICI)]
import numpy as np, bpy
from PIL import Image
from commun import *
from leger import alleger
import psptex
from exporter import bandes, angles_francs, ECH
D = TRAV + '/psp/'; A = np.load(SRC + '/anim.npz'); GARDE = np.array([.0118, .228, -.100]); AXE = np.array([0, .287, .958]); FIL = np.array([0, .958, -.287])
LONG, COURT, MACHETTE, COUTEAU = range(4); PIECES = ('corps', 'chargeur', 'mobile')
# ordre du jeu (src/armes.c) : famille, sortie des douilles
ARMES = [('machette', MACHETTE, None), ('panga', MACHETTE, None), ('serpe', MACHETTE, None), ('combat', COUTEAU, None), ('m9', COUTEAU, None), ('boucher', COUTEAU, None),
         ('ak', LONG, (.030, .365, .004)), ('m4', LONG, (.034, .380, .004)), ('g3', LONG, (.034, .398, -.004)), ('pkp', LONG, (-.020, .420, .000)), ('svd', LONG, (.034, .430, -.010)), ('vss', LONG, (.030, .330, .000)), ('pompe', LONG, (.030, .370, -.050)), ('scorpion', COURT, (.0118, .335, .012)), ('pistolet', COURT, (.024, .300, -.015))]


def maillage(f, P, N, F, U):
    """une bande par pièce : uv 16 bits, normale 8 bits, position 16 bits"""
    n = N.reshape(-1, 3); u = np.clip(np.round(U.reshape(-1, 2) * 32768), 0, 32767).astype(int); p = np.clip(np.round(P[F.reshape(-1)] / ECH * 32768), -32767, 32767).astype(int); K = np.c_[u, np.clip(np.round(n * 127), -127, 127).astype(int), p]; S, inv = np.unique(K, axis=0, return_inverse=True); T = inv.ravel()[np.arange(len(F) * 3).reshape(-1, 3)]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; ids, r, b = [], {}, bandes(T)
    for k in b:
        if k not in r: r[k] = len(ids); ids.append(k)
    v = S[ids]; s = np.zeros(len(v), np.dtype([('u', '<i2', 2), ('n', 'i1', 4), ('p', '<i2', 3)])); s['u'] = v[:, :2]; s['n'][:, :3] = v[:, 2:5]; s['p'] = v[:, 5:8]; ix = np.array([r[k] for k in b], '<u2'); f.write(struct.pack('<4H', len(v), len(ix), len(T), 0))
    for o in (s.tobytes(), ix.tobytes()): f.write(o + b'\0' * (-len(o) % 4))
    return len(T)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); LG = {str(n): r for n, r in zip(A['longues'], A['reglages'])}; ak = LG['ak']
    with open(sys.argv[1], 'wb') as f:
        f.write(b'ARM1' + struct.pack('<If', len(ARMES), ECH))
        for nom, fam, ej in ARMES:
            q = np.load(D + 'arme_%s.npz' % nom); P, F, U, pc = q['P'], q['F'], q['U'].copy(), q['piece']; U[..., 1] = 1 - U[..., 1]; noms = [str(n) for n in q['noms']]; pc = np.array([PIECES.index(noms[k]) for k in pc]); c = P[F[pc == 0]].reshape(-1, 3); g = A['prise_g'].copy(); vis = np.zeros(2)
            if fam == LONG: r = LG[nom]; g[:3, 3] += [0, r[0] - ak[0], r[1] - ak[1]]; vis = np.array([np.clip(ak[2] - r[2], 0, .04), ak[3] - r[3]])
            if fam < MACHETTE: b = c[c[:, 1] > c[:, 1].max() - .012]; b = (b.min(0) + b.max(0)) / 2; b[1] = c[:, 1].max(); a = b.copy()
            else: s = (c - GARDE) @ AXE; t = (c - GARDE) @ FIL; h = s > .60 * s.max(); a = GARDE + AXE * .12 + FIL * t[(s > .08) & (s < .20)].max(); k = np.argmax(s); b = c[k]; ej = tuple(GARDE + AXE * s.max() * .62 + FIL * t[h].max())      # base du fil, pointe, milieu du fil
            f.write(struct.pack('<16sI', nom.encode(), fam)); f.write(np.concatenate([g[:3].ravel(), vis, b, a, ej]).astype('<f4').tobytes())
            im = np.asarray(Image.open(D + 'arme_%s.png' % nom).convert('RGB'), float) / 255; im = np.concatenate([im, np.ones((*im.shape[:2], 1))], -1); nv = psptex.niveaux(im, 4); psptex.ecrire_t8(f, nv, psptex.palette(np.concatenate([nv[0].reshape(-1, 4), nv[1].reshape(-1, 4)]), 256, 16), 1., .010); L = []
            for part in (1, .30, .085):
                M = []
                for k in range(3):
                    j = pc == k
                    if not j.any(): continue
                    u = np.unique(F[j]); inv = np.zeros(len(P), int); inv[u] = np.arange(len(u)); p, t, w = P[u], inv[F[j]], U[j]; n = max(14 if k else 60, int(len(t) * part))
                    if len(t) > n * 1.1 and part < 1: p, t, w = alleger(p, t, n, None, w)
                    M.append((k, p, t, w))
                f.write(struct.pack('<I', len(M)))
                for k, p, t, w in M: f.write(struct.pack('<I', k)); L.append(maillage(f, p, angles_francs(p, t, 46), t, w))
            dire(nom, 'bouche ou pointe', np.round(b, 3), 'visée', np.round(vis, 3), 'triangles', L)
        dire('armes.bin', f.tell(), 'octets')
