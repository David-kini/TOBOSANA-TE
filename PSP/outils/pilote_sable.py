#!/usr/bin/env python3
"""Motards du M23 dans la même tenue sable que les nouveaux combattants (24/12) : copie pilote_m23.mkm et moto_m23.mkm en *_sable.mkm
(texture de treillis reprise de m23_t_uniforme.mkm, casque sable). Les fichiers d'origine ne changent pas. Usage : pilote_sable.py (après m23_tenues.sh)"""
import os, struct
import numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')

def textures(b):
    p, _, _, t = struct.unpack('<4I', b[4:20]); pos = 20; L = []
    for _ in range(t):
        w, _, n, _ = struct.unpack('<4H', b[pos:pos + 8]); fin = pos + 1032 + sum((w >> l) ** 2 for l in range(n))
        L.append((pos, fin, w, n, np.frombuffer(bytes(b[pos + 8:pos + 1032]), 'u1').reshape(256, 4)[:, :3].astype(float).mean(0))); pos = fin
    return p, L, pos

u = open(f'{D}/m23_t_uniforme.mkm', 'rb').read()
sable = max(textures(u)[1], key=lambda x: x[4][0] + x[4][1] - x[4][2])   # la plus jaune
for nom in ('pilote_m23', 'moto_m23'):
    b = bytearray(open(f'{D}/{nom}.mkm', 'rb').read()); p, L, pos = textures(b)
    camo = next(x for x in L if x[4][1] >= x[4][0] > 60)   # treillis vert : autant de vert que de rouge
    assert camo[2:4] == sable[2:4]; b[camo[0]:camo[1]] = u[sable[0]:sable[1]]; n = 0
    for _ in range(p):
        _, ns, ni, _ = struct.unpack('<3Hh', b[pos + 8:pos + 16]); pos += 16
        for k in range(ns):
            q = pos + k * 44 + 16; r, g, bl = b[q:q + 3]
            if g > r > bl and g < 90: f = g / 70; b[q:q + 3] = bytes((min(255, int(112 * f)), min(255, int(94 * f)), min(255, int(62 * f)))); n += 1
        pos += ns * 44 + ni * 2 + (ni & 1) * 2
    open(f'{D}/{nom}_sable.mkm', 'wb').write(b); print(nom, 'sommets du casque', n)
