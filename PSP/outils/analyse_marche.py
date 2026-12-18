#!/usr/bin/env python3
"""analyse_marche.py FICHIER... : fluidité de la marche à partir des positions de caméra (marche_test.sh).
Accélération = dérivée seconde de la position par rapport au TEMPS (pas à l'image) : un mouvement fluide a une accélération faible.
Affiche : vitesse moyenne, écart-type de la vitesse (régime établi), pic d'accélération verticale, écart-type de l'accélération verticale, durées d'image."""
import sys, numpy as np
for f in sys.argv[1:]:
    d = np.loadtxt([l[3:] for l in open(f) if l.startswith('MV')])
    x, y, z, dt = d.T
    t = np.cumsum(dt)
    ok = (t > t[0] + 1.5)    # on laisse passer l'accélération du départ
    vh = np.hypot(np.diff(x), np.diff(z)) / dt[1:]
    vy = np.diff(y) / dt[1:]
    ay = np.diff(vy) / dt[2:]
    o = ok[2:]; ov = ok[1:]
    print(f"{f}: images {len(d)}, durée {t[-1]:.1f}s, dt moyen {dt.mean()*1000:.1f} ms (écart-type {dt.std()*1000:.1f} ms)")
    print(f"  vitesse horizontale : moyenne {vh[ov].mean():.2f} m/s, écart-type {vh[ov].std():.3f}")
    print(f"  vertical : vitesse écart-type {vy[ov].std():.3f} m/s, accélération écart-type {ay[o].std():.2f} m/s², pic {np.abs(ay[o]).max():.1f} m/s²")
