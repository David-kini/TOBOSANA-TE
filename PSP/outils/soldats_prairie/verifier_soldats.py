"""Relit data/soldats.bin comme le fait le jeu (src/soldats.c, src/perso.c) et contrôle chaque allure, à chaque distance, dans chaque geste :
hauteur du point le plus bas (pieds au sol), taille, poids, index, textures. Usage : verifier_soldats.py data/soldats.bin [--tout]"""
import sys, struct
import numpy as np
B = open(sys.argv[1], 'rb').read(); assert B[:4] == b'SOL1'; nt, np_, na, ng, no = struct.unpack_from('<5I', B, 4); ech, = struct.unpack_from('<f', B, 24); rang = np.frombuffer(B, np.uint8, 54, 28); o = 96; TEX = []; PI_ = []; AL = []; CL = {}
for _ in range(nt):
    w, h, niv, _r = struct.unpack_from('<4H', B, o); assert w == h and 1 <= niv <= 5 and o % 16 == 0; o += 16 + 1024; TEX.append(w)
    for l in range(niv): o += (w >> l) * (w >> l)
for _ in range(np_):
    os_ = list(B[o:o + 8]); nbo, nw, ns, ni, tri, tex = struct.unpack_from('<6H', B, o + 8); o += 20; t = np.dtype([('w', 'u1', nw), ('u', '<i2', 2), ('n', 'i1', 4), ('p', '<i2', 3)]); assert t.itemsize == nw + 14 and nw % 2 == 0 and nbo <= 8 and tex < nt
    s = np.frombuffer(B, t, ns, o); o += (t.itemsize * ns + 3) & ~3; i = np.frombuffer(B, '<u2', ni, o); o += (2 * ni + 3) & ~3; assert i.max() < ns and (s['w'].sum(1) == 128).all() and not s['w'][:, nbo:].any()
    PI_.append((os_, nbo, s, i, tri))
for _ in range(na):
    nom = B[o:o + 16].rstrip(b'\0').decode(); camp, = struct.unpack_from('<I', B, o + 16); o += 20; d = []
    for _ in range(4): n, = struct.unpack_from('<I', B, o); d.append([struct.unpack_from('<2H', B, o + 4 + 4 * k) for k in range(n)]); o += 4 + 4 * n
    AL.append((nom, camp, d))
for _ in range(ng):
    nom = B[o:o + 16].rstrip(b'\0').decode(); nb, ips, bo, v = struct.unpack_from('<4H', B, o + 16); o += 24; CL[nom] = (np.frombuffer(B, '<f4', nb * no * 12, o).reshape(nb, no, 3, 4), ips, bo, v / 1000); o += nb * no * 48
assert o == len(B), (o, len(B)); print(nt, 'textures,', np_, 'morceaux,', na, 'allures,', ng, 'gestes ; fichier relu en entier')


def points(al, d, M, arme):
    """sommets de l'allure al à la distance d pour les images M (nb, os, 3, 4)"""
    R = []
    for k, a in AL[al][2][d]:
        if a and a != arme: continue
        os_, nbo, s, i, tri = PI_[k]; p = np.c_[s['p'] / 32768. * ech, np.ones(len(s))]; w = s['w'][:, :nbo] / 128.; m = M[:, rang[os_[:nbo]]]; R.append((np.einsum('vb,fbij,vj->fvi', w, m, p), os_, k))
    return R


if __name__ == '__main__':
    for n, (M, ips, bo, v) in CL.items():
        ar = 2 if n.startswith('m_') else 1; r = []
        for d in range(4):
            y = [np.concatenate([p[:, :, 1] for p, _, _ in points(a, d, M, ar)], 1) for a in ((0, 3, 6) if '--tout' not in sys.argv else range(na))]; b = np.min([x.min(1) for x in y], 0); r.append('%+.3f à %+.3f' % (b.min(), b.max()))
        print('%-11s %3d images %2d i/s boucle %d vitesse %.2f | point le plus bas : %s' % (n, len(M), ips, bo, v, ' | '.join(r)))
