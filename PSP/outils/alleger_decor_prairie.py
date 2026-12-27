#!/usr/bin/env python3
"""Lointains de la prairie pour la bataille : prairie/data/decor.bin (inchangé) -> data/prairie_decor.bin.
Les images de l'horizon comptent 22,7 points par degré, cinq fois plus que l'écran de la PSP : la bataille les garde à 11,4 points par degré,
la finesse du ciel. Gain : 4,3 Mo de mémoire. À lancer depuis PSP/ : python3 -I outils/alleger_decor_prairie.py"""
import struct
import numpy as np
from PIL import Image

E, S, PREMIERE, DERNIERE = 'prairie/data/decor.bin', 'data/prairie_decor.bin', 8, 45

def deswizzler(b, l, h): return np.frombuffer(b, np.uint8).reshape(h // 8, l // 16, 8, 16).transpose(0, 2, 1, 3).reshape(h, l)
def swizzler(a): h, l = a.shape; return a.reshape(h // 8, 8, l // 16, 16).transpose(0, 2, 1, 3).tobytes()

def reduire(clut, niveau, l, h):
    """Moitié de taille : moyenne des couleurs, puis nouvelle palette de 256 couleurs avec tramage."""
    rvba = np.frombuffer(clut, np.uint8).reshape(256, 4)[deswizzler(niveau, l, h)].astype(np.uint16)
    m = ((rvba[0::2, 0::2] + rvba[1::2, 0::2] + rvba[0::2, 1::2] + rvba[1::2, 1::2] + 2) // 4).astype(np.uint8)
    if m[..., 3].min() < 255: return None
    im = Image.fromarray(m[..., :3], 'RGB').quantize(256, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    im = Image.fromarray(m[..., :3], 'RGB').quantize(palette=im, dither=Image.Dither.FLOYDSTEINBERG)
    p = np.full((256, 4), 255, np.uint8); q = np.array(im.getpalette()[:768], np.uint8).reshape(-1, 3); p[:len(q), :3] = q
    return p.tobytes(), swizzler(np.array(im))

def main():
    b = open(E, 'rb').read(); nb_tex = struct.unpack_from('i', b, 4)[0]; o = 4 + 20 + 4 * (64 + 64 + 65); sortie = [b[:o]]
    for i in range(nb_tex):
        tete = o; l, h, n, f = struct.unpack_from('4H', b, o); reste = b[o + 8:o + 16]; o += 16; clut = b''
        if f == 0: clut = b[o:o + 1024]; o += 1024
        niv = []
        for k in range(n): t = (l >> k) * max(8, h >> k) * (4 if f else 1); niv.append(b[o:o + t]); o += t
        if PREMIERE <= i <= DERNIERE:
            if n > 1: sortie.append(struct.pack('4H', l // 2, h // 2, n - 1, f) + reste + clut + b''.join(niv[1:])); continue      # le niveau suivant existe déjà
            r = reduire(clut, niv[0], l, h)
            if r: sortie.append(struct.pack('4H', l // 2, h // 2, 1, f) + reste + r[0] + r[1]); continue
        sortie.append(b[tete:o])
    sortie.append(b[o:]); s = b''.join(sortie); open(S, 'wb').write(s); print(S, len(b) // 1024, 'Ko ->', len(s) // 1024, 'Ko')

main()
