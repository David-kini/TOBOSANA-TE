"""La prairie de la bataille d'ouverture (mission 19, 27/12) : exécuté dans construire_monde.py quand la carte est « prairie ».
   Mêmes objets que decor_kibati.py (sacs de sable, caisses, épaves, drapeau), aux places de prairie_bataille/carte_bataille.py ; rien d'autre n'est gardé dans la carte."""
if os.path.join(RACINE, 'outils', 'prairie_bataille') not in _sys.path: _sys.path.insert(0, os.path.join(RACINE, 'outils', 'prairie_bataille'))
import carte_bataille as PB
_src = open(os.path.join(RACINE, 'outils', 'decor_kibati.py')).read(); exec(_src[:_src.index('# ---- la ligne des FARDC')].replace('eclaire((232, 232, 232), pn)', 'eclaire((166, 156, 136), pn)'))   # les outils (kb_*) et leurs textures ; toile des sacs plus sombre, à la lumière du soir
_gx, _gz = np.meshgrid(X0 + np.arange(N) * PAS, Z0 + np.arange(N) * PAS); H[:] = PB.altitude(_gx, -_gz)      # hauteurs exactes de l'herbe et du sol dessinés
_k0, _b0, _c0 = len(objets.t), len(boites), len(cercles); FEUX.clear()
for (x, z, l), yw in zip(PB.SACS, (6, -4, 3, 0, 0, -4, 4, -8)): kb_sacs(x, z, yw, l)
for x, z, yw, n in ((-14, 80, 10, 2), (-13, 80.4, 70, 1), (13.5, 80, 0, 3), (23.5, 80.5, 30, 2), (-24, 80.5, 5, 2), (33, 81, 80, 1)): kb_caisses(x, z, yw, n)
for x, z, yw, l in PB.ABRIS + PB.POSTES: kb_sacs(x, z, yw, l, 3)
_mx, _mz = PB.BUTTES[2][:2]
for a in (-50, 0, 50, 130, 230): t = math.radians(a); kb_sacs(_mx + 3.6 * math.sin(t), _mz + 3.6 * math.cos(t), a, 3.0, 3)                       # fosse du mortier, butte ouest
for x, z, yw in ((57, -10.5, 4), (52, -11.5, -20), (24, -22, 0), (28.5, -22.6, 15)): kb_sacs(x, z, yw, 2.8, 2)                             # tireurs embusqués
for x, z, yw, n in ((_mx - 2.5, _mz - 2, 20, 2), (_mx + 2, _mz - 3.4, 60, 1), (56, -17, 10, 2)): kb_caisses(x, z, yw, n, kb_BOIS)
for x, z, yw, c in PB.EPAVES: kb_epave(x, z, yw, c)
for k, (a, b, r) in enumerate(PB.CRATERES):   # terre et pierres rejetées autour des cratères
    for q in range(7):
        t = q * .9 + k; xa, za = a + (r + .35) * math.cos(t), b + (r + .35) * math.sin(t); h = rnd_k.uniform(.08, .20)
        boite(objets, repere(xa, za, rnd_k.uniform(0, 90), sol(xa, za)), -h * 1.5, h * 1.5, -.15, h, -h, h, tuple(int(v * rnd_k.uniform(.8, 1.1)) for v in (88, 66, 50)), mat=None)
_i = _src.index('x, z = -5.6, 55.5'); exec(_src[_i:_src.index("print('kibati")].replace('x, z = -5.6, 55.5', 'x, z = -5.6, 82.5'))      # le drapeau
KP_T, KP_B, KP_C, KP_F = objets.t[_k0:], boites[_b0:], cercles[_c0:], list(FEUX)
def prairie_seule():
    """ne garde que les objets ci-dessus : ni sol, ni arbres, ni horizon"""
    global PRAIRIE_MATS
    H[:] = PB.altitude(_gx, -_gz); objets.t = list(KP_T); boites[:] = KP_B; cercles[:] = KP_C; FEUX[:] = KP_F; CELL_HERBE[:] = 0
    PRAIRIE_MATS = {s[2] % LOD_BASE for s in KP_T} | {MAT_ID['ombre'], MAT_ID['ombre_douce']}
    for L in morceaux:
        for M in L: M['sv'] = [M['sv'][0], M['sv'][-1]]; M['si'] = []; M['parts'] = [0, 0, 0, 0]
print('prairie : %d triangles, %d boîtes, %d feux' % (len(KP_T) // 3, len(KP_B), len(KP_F)))
