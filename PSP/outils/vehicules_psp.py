#!/usr/bin/env python3
"""Lit un véhicule .glb statique (déjà allégé) et le rend en triangles colorés pour la carte PSP.

Utilisé par construire_monde.py : chaque véhicule de la carte devient des triangles « couleur de sommet »
(aucune texture à charger sur la PSP). La couleur vient du matériau ; si le matériau a une texture
(palette du kit Kenney), on lit la couleur de la texture au centre du triangle.

charger(chemin, repeindre={'Carrosserie': (r, g, b)}, longueur=None)
  -> liste de (a, b, c, couleur) en mètres, avant = +Z, haut = +Y, roues posées à y = 0, centré en x/z.
"""
import json, struct, io, math
import numpy as np
from PIL import Image

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
_cache = {}


def _lire(chemin):
    b = open(chemin, 'rb').read()
    lj = struct.unpack('<I', b[12:16])[0]
    J = json.loads(b[20:20 + lj])
    bin_ = b[20 + lj + 8:]

    def acc(i):
        a = J['accessors'][i]
        v = J['bufferViews'][a['bufferView']]
        dt = np.dtype(CT[a['componentType']]); nc = NC[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        st = v.get('byteStride', dt.itemsize * nc)
        if st == dt.itemsize * nc:
            r = np.frombuffer(bin_, dt, a['count'] * nc, off).reshape(a['count'], nc)
        else:
            r = np.stack([np.frombuffer(bin_, dt, nc, off + k * st) for k in range(a['count'])])
        r = r.astype(np.float64)
        if a.get('normalized'):
            r = r / float(np.iinfo(dt).max)
        return r

    imgs = {}

    def image(i):
        if i not in imgs:
            im = J['images'][i]
            if 'uri' in im:      # texture à côté du fichier (kit Kenney : Textures/colormap.png)
                import os
                data = open(os.path.join(os.path.dirname(chemin), im['uri']), 'rb').read()
            else:
                v = J['bufferViews'][im['bufferView']]
                data = bin_[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
            imgs[i] = np.asarray(Image.open(io.BytesIO(data)).convert('RGB'))
        return imgs[i]

    def mat_nodes(n, M):
        nd = J['nodes'][n]
        if 'matrix' in nd:
            L = np.array(nd['matrix']).reshape(4, 4).T
        else:
            t = nd.get('translation', [0, 0, 0]); q = nd.get('rotation', [0, 0, 0, 1]); s = nd.get('scale', [1, 1, 1])
            x, y, z, w = q
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            L = np.eye(4); L[:3, :3] = R * np.array(s); L[:3, 3] = t
        G = M @ L
        yield n, G
        for c in nd.get('children', []):
            yield from mat_nodes(c, G)

    racines = J['scenes'][J.get('scene', 0)]['nodes']
    tris = []
    for r in racines:
        for n, G in mat_nodes(r, np.eye(4)):
            nd = J['nodes'][n]
            if 'mesh' not in nd:
                continue
            for p in J['meshes'][nd['mesh']]['primitives']:
                P = acc(p['attributes']['POSITION'])
                P = (np.c_[P, np.ones(len(P))] @ G.T)[:, :3]
                idx = acc(p['indices']).astype(int).ravel() if 'indices' in p else np.arange(len(P))
                m = J['materials'][p['material']] if 'material' in p else {}
                pbr = m.get('pbrMetallicRoughness', {})
                base = np.array(pbr.get('baseColorFactor', [1, 1, 1, 1]))
                nom = m.get('name', '')
                uv = acc(p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else None
                tex = None
                if uv is not None and 'baseColorTexture' in pbr:
                    tex = image(J['textures'][pbr['baseColorTexture']['index']]['source'])
                for k in range(0, len(idx) - 2, 3):
                    a, b_, c = idx[k], idx[k + 1], idx[k + 2]
                    col = base[:3].copy()
                    if tex is not None:
                        u, v = (uv[a] + uv[b_] + uv[c]) / 3.0
                        h, w = tex.shape[:2]
                        px = tex[int((v % 1.0) * h) % h, int((u % 1.0) * w) % w] / 255.0
                        col = col * px
                    tris.append((P[a], P[b_], P[c], col, nom, base[3]))
    return tris


def _srgb(c):
    """couleur linéaire glTF -> sRGB 0..255"""
    c = np.clip(c, 0, 1)
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)
    return tuple(int(round(v * 255)) for v in s)


def charger(chemin, repeindre=None, longueur=None, plancher=40, taille=None, teinte=None):
    """repeindre : {nom de matériau: (r, g, b) sRGB} ; longueur : mise à l'échelle (m) ;
    plancher : couleur minimale (les noirs purs sont illisibles sur le petit écran) ;
    taille : (largeur, hauteur, longueur) en m, mise à l'échelle par axe (kit Kenney aux proportions de jouet) ;
    teinte : (r, g, b) sRGB qui remplace la couleur de carrosserie (couleur la plus étendue du modèle)"""
    if chemin not in _cache:
        _cache[chemin] = _lire(chemin)
    tris = _cache[chemin]
    pts = np.array([p for t in tris for p in t[:3]])
    lo, hi = pts.min(0), pts.max(0)
    centre = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    k = (longueur / (hi[2] - lo[2])) if longueur else 1.0
    if taille:
        k = np.array(taille) / (hi - lo)
    corps = None
    if teinte:
        # carrosserie = couleur saturée la plus étendue (le gris des roues/dessous ne compte pas),
        # avec toutes ses nuances (même teinte à ±25°)
        import colorsys
        aires = {}
        for a, b, c, col, nom, alpha in tris:
            cl = _srgb(col); aires[cl] = aires.get(cl, 0) + np.linalg.norm(np.cross(b - a, c - a))
        hsv = {cl: colorsys.rgb_to_hsv(*(v / 255 for v in cl)) for cl in aires}
        sat = [cl for cl in aires if hsv[cl][1] > 0.12]
        if sat:
            dom = max(sat, key=aires.get); h0, _, v0 = hsv[dom]
            corps = {cl: hsv[cl][2] / v0 for cl in sat
                     if min(abs(hsv[cl][0] - h0), 1 - abs(hsv[cl][0] - h0)) < 25 / 360}
    out = []
    for a, b, c, col, nom, alpha in tris:
        if repeindre and nom in repeindre:
            rgb = repeindre[nom]
        elif corps and _srgb(col) in corps:
            f = corps[_srgb(col)]
            rgb = tuple(min(255, int(v * f)) for v in teinte)
        else:
            rgb = _srgb(col)
            if alpha < 0.6:          # vitres : verre sombre bleuté opaque (pas de transparence sur la carte)
                rgb = (40, 52, 60)
        rgb = tuple(max(plancher, v) for v in rgb)
        out.append(((a - centre) * k, (b - centre) * k, (c - centre) * k, rgb))
    return out, ((hi - lo) * k)


if __name__ == '__main__':
    import sys
    t, taille = charger(sys.argv[1])
    print(len(t), 'triangles, taille (m) :', np.round(taille, 2))
