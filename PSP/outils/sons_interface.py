#!/usr/bin/env python3
"""sons_interface.py (27/12/2026) : deux sons discrets d'interface, calculés ici (aucun fichier extérieur), ajoutés à data/sons.bin (63 sons -> 65).
Ordre de son.h : nouvel objectif (deux touches sourdes), objectif accompli (deux notes qui montent)."""
import os, struct
import numpy as np
from sons_armes import octets, SR, ICI
def note(f, d, a, k=9.0):
    n = int(d * SR); t = np.arange(n) / SR; x = (np.sin(2 * np.pi * f * t) + .28 * np.sin(2 * np.pi * 2 * f * t) + .10 * np.sin(2 * np.pi * 3.01 * f * t)) * np.exp(-t * k) * np.minimum(1, t / .004) * a; x[-200:] *= np.linspace(1, 0, 200); return x
def suite(l, d):
    x = np.zeros(int(d * SR))
    for t0, y in l: i = int(t0 * SR); y = y[:len(x) - i]; x[i:i + len(y)] += y
    return x / np.abs(x).max() * .6
if __name__ == '__main__':
    p = os.path.join(ICI, '..', 'data', 'sons.bin'); b = open(p, 'rb').read(); n = struct.unpack('<I', b[4:8])[0]; o = 8; assert n in (63, 65)
    for i in range(63): o += 4 + 2 * struct.unpack('<I', b[o:o + 4])[0]
    S = [suite([(0, note(392, .22, .8, 16)), (.10, note(392, .30, 1, 13))], .42), suite([(0, note(440, .30, .8, 11)), (.13, note(587, .50, 1, 7))], .66)]
    open(p, 'wb').write(b[:4] + struct.pack('<I', 65) + b[8:o] + b''.join(map(octets, S))); print([round(len(s) / SR, 2) for s in S])
