"""Lecture des fichiers du jeu PSP : cartes .mkw (MKW2 à MKW4) et modèles .mkm (MKM2, MKM3)."""
import struct
import numpy as np

SOMMET_T = np.dtype([('u', '<f4'), ('v', '<f4'), ('c', '<u4'), ('p', '<f4', 3)])
SOMMET_C16 = np.dtype([('u', '<i2'), ('v', '<i2'), ('c', '<u2'), ('p', '<i2', 3)])
SOMMET_C = np.dtype([('c', '<u4'), ('p', '<f4', 3)])
PEAU = np.dtype([('w', 'u1', 8), ('c', '<u4'), ('n', '<f4', 3), ('p', '<f4', 3)])
PEAU_T = np.dtype([('w', 'u1', 8), ('uv', '<f4', 2), ('c', '<u4'), ('n', '<f4', 3), ('p', '<f4', 3)])


class Lecteur:
    def __init__(self, chemin):
        self.b = open(chemin, 'rb').read()
        self.o = 0

    def lire(self, fmt):
        r = struct.unpack_from('<' + fmt, self.b, self.o)
        self.o += struct.calcsize('<' + fmt)
        return r if len(r) > 1 else r[0]

    def tab(self, dtype, n):
        r = np.frombuffer(self.b, dtype, n, self.o)
        self.o += r.nbytes
        return r


def _texture(f, carree=False):
    w, h, niv, dr = f.lire('4H')
    if carree:
        h = w
    t = dict(w=w, h=h, drapeau=dr, clut=f.tab('<u4', 256), px=[])
    for l in range(niv):
        t['px'].append(f.tab('u1', (w >> l) * (h >> l)).reshape(h >> l, w >> l))
    return t


def lire_mkw(chemin):
    f = Lecteur(chemin)
    tag = f.tab('S4', 1)[0]
    v4 = tag == b'MKW4'
    v3 = v4 or tag == b'MKW3'
    assert v3 or tag == b'MKW2', tag
    m = dict(v4=v4, v3=v3)
    m['nm'], m['x0'], m['z0'], m['pas'], m['n'] = f.lire('IfffI')
    n = m['n']
    m['cm'], m['mat_herbe'] = f.lire('II') if v4 else (8, 0)
    m['haut'] = f.tab('<f4', n * n)
    m['herbe'] = f.tab('u1', (n - 1) * (n - 1)) if v4 else None
    m['tex'] = [_texture(f) for _ in range(f.lire('I'))]
    m['morceaux'] = []
    for _ in range(m['nm']):
        c = dict(centre=f.lire('4f'))
        nsv, nsi, ng = f.lire('HHI')
        c['part'] = f.lire('4H') if v4 else None
        c['sv'] = f.tab(SOMMET_T, nsv)
        c['si'] = f.tab('<u2', nsi)
        if nsi & 1:
            f.o += 2
        c['g'] = []
        for _ in range(ng):
            h, nb = f.lire('II')
            g = dict(mat=h & 0xffff, lod=(h >> 16) & 0x7fff if v3 else 0, uv=1.0)
            if v3 and h & 0x80000000:
                g['uv'] = f.lire('f')
                g['c'] = f.tab(SOMMET_C16, nb)
            else:
                g['v'] = f.tab(SOMMET_T, nb)
            c['g'].append(g)
        m['morceaux'].append(c)
    m['horizon'] = f.tab(SOMMET_C, f.lire('I'))
    m['boites'] = f.tab(np.dtype(('<f4', 7)), f.lire('I'))
    m['cercles'] = f.tab(np.dtype(('<f4', 3)), f.lire('I'))
    m['points'] = f.tab(np.dtype([('t', '<u4'), ('p', '<f4', 3)]), f.lire('I'))
    assert f.o == len(f.b), (f.o, len(f.b))
    return m


def lire_mkm(chemin):
    f = Lecteur(chemin)
    tag = f.tab('S4', 1)[0]
    m3 = tag == b'MKM3'
    assert m3 or tag == b'MKM2', tag
    np_, nos, ncl, ntex = f.lire('4I')
    m = dict(m3=m3, nb_os=nos, tex=[_texture(f, True) for _ in range(ntex if m3 else 0)], p=[], clips=[])
    for _ in range(np_):
        os_ = f.tab('u1', 8)
        a, ns, ni, tex = f.lire('HHHh')
        v = f.tab(PEAU_T if m3 else PEAU, ns)
        ix = f.tab('<u2', ni)
        if ni & 1:
            f.o += 2
        m['p'].append(dict(os=os_[:a & 255], arme=a >> 8, tex=tex if m3 else -1, v=v, i=ix))
    for _ in range(ncl):
        nom = bytes(f.tab('u1', 16)).split(b'\0')[0].decode()
        nb, ips, boucle, _r = f.lire('4H')
        m['clips'].append(dict(nom=nom, nb=nb, ips=ips, boucle=boucle, m=f.tab('<f4', 12 * nos * nb).reshape(nb, nos, 12)))
    return m
