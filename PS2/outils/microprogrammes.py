#!/usr/bin/env python3
"""Fabrique src/vu1.vsm : les microprogrammes du VU1 (décor compact, dessin dynamique, personnages à squelette).

Mémoire du VU1 (en quadruples mots) : 0-15 constantes, 16-47 os (8 x 4), puis deux tampons de 480 (BASE 64, OFFSET 480).
Dans un tampon : les sommets d'entrée, puis l'étiquette GIF et les sommets prêts pour le GS (ST, RGBAQ, XYZF2).
Constantes : 0-3 matrice de projection ; 4 échelle écran (w : brouillard) ; 5 centre écran ; 6 (échelle u, échelle v, 255, échelle couleur) ;
7 étiquette GIF ; 8-10 directions des lumières ; 11-13 couleurs des lumières ; 14 ambiance ; 15 (couleur maximale en x).
"""
import sys
from vu import Bloc

L = []


def ligne(h='NOP', b='NOP'):
    L.append(f'\t{h:44s} {b}')


def init(nom, lumiere, pas):
    L.append(f'\n.global {nom}\n{nom}:')
    for i in range(7):
        ligne(b=f'LQ.xyzw VF{i + 1:02d}, {i}(VI00)')
    if lumiere:
        for i in range(8, 16):
            ligne(b=f'LQ.xyzw VF{i:02d}, {i}(VI00)')
    for r in pas:
        ligne(f'MAXw.z VF{r:02d}, VF00, VF00w')
    ligne(b='IADDIU VI08, VI00, 0x7FFF')
    ligne(b='IADDIU VI09, VI00, 1')
    ligne(b='IADDIU VI08, VI08, 1')
    ligne('NOP[E]')
    ligne()


def debut(nom, sortie):
    L.append(f'{nom}_lot:')
    ligne(b='XTOP VI02')
    ligne(b='XITOP VI04')
    ligne(b='LQ.xyzw VF16, 7(VI00)')
    ligne(b=f'IADDIU VI05, VI02, {sortie}')
    ligne(b='IOR VI06, VI04, VI08')
    ligne(b=f'IADDIU VI03, VI02, {sortie + 1}')
    ligne(b='SQ.yzw VF16, 0(VI05)')
    ligne(b='ISW.x VI06, 0(VI05)')
    L.append(f'{nom}_boucle:')


def fin(nom, b, entree, n):
    b(f'IADDIU VI02, VI02, {entree * n}')
    b(f'IADDIU VI03, VI03, {3 * n}')
    b(f'ISUBIU VI04, VI04, {n}')
    ls = b.ordonner()
    for h, bas in ls:
        ligne(h, bas)
    # le compteur doit être écrit au moins deux cycles avant le branchement
    ligne()
    ligne(b=f'IBGTZ VI04, {nom}_boucle')
    ligne()
    ligne(b='XGKICK VI05')
    ligne('NOP[E]')
    ligne()
    ligne(b=f'B {nom}_lot')
    ligne()
    print(f'{nom} : {len(ls) + 3} cycles pour {n} sommets', file=sys.stderr)


def projeter(b, R, To, f, w, adr_flag, k):
    """R contient la position projetée (x, y dans la bande de garde, z, w) ; écrit XYZF2 avec le bit « ne pas dessiner »."""
    b(f'CLIPw.xyz {R}, {R}w')
    b(f'DIV Q, VF00w, {R}w')
    b('FCAND VI01, 0x3FFFF')
    b(f'ILW.{adr_flag[0]} {f}, {adr_flag[1]}(VI02)')
    b(f'IAND {f}, {f}, VI09')
    b(f'IOR {f}, {f}, VI01')
    b(f'ISUB {f}, VI00, {f}')
    b(f'IAND {f}, {f}, VI08')
    b(f'MULq.xyz {R}, {R}, Q')
    b(f'MULq.xyz {To}, {k[0]}, Q')
    b(f'MUL.xyzw {R}, {R}, VF05')
    b(f'ADD.xyzw {R}, {R}, VF06')
    b(f'MAXx.w {R}, {R}, VF00x')
    b(f'MINIz.w {R}, {R}, VF07z')
    b(f'FTOI4.xyzw {R}, {R}')
    b(f'MTIR {w}, {R}w')
    b(f'IOR {w}, {w}, {f}')
    b(f'MFIR.w {R}, {w}')


def matrice(b, R, P):
    b(f'MULAx.xyzw ACC, VF01, {P}x')
    b(f'MADDAy.xyzw ACC, VF02, {P}y')
    b(f'MADDAz.xyzw ACC, VF03, {P}z')
    b(f'MADDw.xyzw {R}, VF04, VF00w')


def decor(nom, genre, n=4, sortie=228):
    """genre a : compact, couleur 5551 ; b : compact, couleur 8888 ; d : flottants (dessin dynamique)"""
    init(nom, False, [20 + i for i in range(n)])
    debut(nom, sortie)
    b = Bloc()
    for i in range(n):
        R, Tb, To, C = (f'VF{k + i:02d}' for k in (10, 20, 24, 28))
        if 10 + i == 16:
            raise SystemExit('registre')
        f, w = f'VI{10 + 2 * (i % 3):02d}', f'VI{11 + 2 * (i % 3):02d}'
        e, s = 3 * i, 3 * i
        b(f'LQ.xyz {R}, {e}(VI02)')
        b(f'LQ.xy {Tb}, {e + 1}(VI02)')
        b(f'LQ.xyzw {C}, {e + 2}(VI02)')
        if genre != 'd':
            b(f'ITOF0.xyz {R}, {R}')
            b(f'ITOF0.xy {Tb}, {Tb}')
            b(f'MUL.xy {Tb}, {Tb}, VF07')
        if genre == 'a':
            b(f'ITOF0.xyz {C}, {C}')
            b(f'MULw.xyz {C}, {C}, VF07w')
            b(f'FTOI0.xyz {C}, {C}')
        matrice(b, R, R)
        projeter(b, R, To, f, w, ('z' if genre == 'd' else 'x', e + 1), (Tb,))
        b(f'SQ.xyzw {To}, {s}(VI03)')
        b(f'SQ.xyzw {C}, {s + 1}(VI03)')
        b(f'SQ.xyzw {R}, {s + 2}(VI03)')
    fin(nom, b, 3, n)


def perso(nom, nw, sortie):
    """sommets : 0 position, 1 normale, 2 uv, 3 couleur, 4 poids (et os en z, w s'il n'y en a que deux), 5 os (quatre poids)"""
    init(nom, True, [18])
    debut(nom, sortie)
    b = Bloc()
    ne = 5 if nw == 2 else 6
    P, N, Tb, To, C, W = 'VF16', 'VF17', 'VF18', 'VF19', 'VF20', 'VF21'
    M = [f'VF{22 + k}' for k in range(4)]
    b(f'LQ.xyz {P}, 0(VI02)'); b(f'LQ.xyz {N}, 1(VI02)'); b(f'LQ.xy {Tb}, 2(VI02)'); b(f'LQ.xyzw {C}, 3(VI02)'); b(f'LQ.xyzw {W}, 4(VI02)')
    b(f'ITOF0.xyz {P}, {P}'); b(f'ITOF0.xyz {N}, {N}'); b(f'ITOF0.xy {Tb}, {Tb}'); b(f'ITOF0.xyz {C}, {C}'); b(f'ITOF0.xyzw {W}, {W}')
    b(f'MUL.xy {Tb}, {Tb}, VF07')
    os_ = [f'VI{10 + k}' for k in range(nw)]
    for k in range(nw):
        b(f'ILW.{"zw"[k] if nw == 2 else "xyzw"[k]} {os_[k]}, {4 if nw == 2 else 5}(VI02)')
    B = [f'VF{26 + k}' for k in range(4)]
    for c in range(4):
        for k in range(nw):
            b(f'LQ.xyz {B[k]}, {c}({os_[k]})')
        for k in range(nw):
            if k == 0:
                b(f'MULAx.xyz ACC, {B[0]}, {W}x')
            elif k < nw - 1:
                b(f'MADDA{"xyzw"[k]}.xyz ACC, {B[k]}, {W}{"xyzw"[k]}')
            else:
                b(f'MADD{"xyzw"[k]}.xyz {M[c]}, {B[k]}, {W}{"xyzw"[k]}')
    b(f'MULAx.xyz ACC, {M[0]}, {N}x'); b(f'MADDAy.xyz ACC, {M[1]}, {N}y'); b(f'MADDz.xyz {N}, {M[2]}, {N}z')
    b(f'MULAx.xyz ACC, {M[0]}, {P}x'); b(f'MADDAy.xyz ACC, {M[1]}, {P}y'); b(f'MADDAz.xyz ACC, {M[2]}, {P}z'); b(f'MADDw.xyz {P}, {M[3]}, VF00w')
    # lumière : trois directions, couleur du sommet x (ambiance + somme)
    b(f'MULAx.xyz ACC, VF08, {N}x'); b(f'MADDAy.xyz ACC, VF09, {N}y'); b(f'MADDz.xyz {N}, VF10, {N}z')
    b(f'MAXx.xyz {N}, {N}, VF00x')
    b(f'MULAx.xyz ACC, VF11, {N}x'); b(f'MADDAy.xyz ACC, VF12, {N}y'); b(f'MADDAz.xyz ACC, VF13, {N}z'); b(f'MADDw.xyz {N}, VF14, VF00w')
    b(f'MINIx.xyz {N}, {N}, VF15x')
    b(f'MUL.xyz {C}, {C}, {N}')
    b(f'FTOI0.xyz {C}, {C}')
    matrice(b, P, P)
    projeter(b, P, To, 'VI14', 'VI15', ('x', 2), (Tb,))
    b(f'SQ.xyzw {To}, 0(VI03)'); b(f'SQ.xyzw {C}, 1(VI03)'); b(f'SQ.xyzw {P}, 2(VI03)')
    fin(nom, b, ne, 1)


L.append('; fabriqué par outils/microprogrammes.py : ne pas modifier à la main\n.vu\n.align 4\n.global vu_debut\nvu_debut:')
decor('vu_decor', 'a')
decor('vu_decor8', 'b')
decor('vu_dyn', 'd')
perso('vu_peau2', 2, 280)
perso('vu_peau4', 4, 312)
L.append('.global vu_fin\nvu_fin:')
open(sys.argv[1], 'w').write('\n'.join(L) + '\n')
