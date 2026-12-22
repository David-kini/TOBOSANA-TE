# Audit du rendu : éclairage, ombres et ambiance (Pack 04, phase 1)

Le moteur a déjà tout ce qu'il faut : la lumière du décor est précalculée dans les couleurs des sommets, donc elle ne coûte rien pendant le jeu. Le travail porte sur la qualité de ce précalcul et sur quelques réglages, pas sur un nouveau système. Aucun code n'a été modifié pendant cet audit (état : `f031552`).

## Comment le jeu est éclairé aujourd'hui
| Élément | Système | Où |
| --- | --- | --- |
| Terrain, maisons, arbres, objets, véhicules garés | Lumière cuite dans la couleur des sommets. Pas de normales dans les cartes, pas de lumière sceGu | `construire_monde.py` : `eclaire()` |
| Maisons A à G (Kivunda) | Lumière cuite avec vraies ombres propres (auvent, coins) | `decor_essai_maison.py` : `cuire()` |
| Personnages, véhicules de mission, armes | 3 lumières directionnelles sceGu (soleil, ciel, sol) et une ambiance ; modèles avec normales | `main.c` : `lumieres()` |
| Matériaux | Texture 8 bits à palette multipliée par la couleur du sommet ; ni brillance ni reflet, sauf un reflet discret sur l'arme | `monde.c` : `choisir_tex()` |
| Ombres | Carreaux sombres mélangés, posés sur le sol : bâtiments, arbres, véhicules, personnages | `ombre_portee()`, `ombre_sol()`, `monde_ombre_perso()` |
| Ciel, brouillard, climats | 10 climats fixes, une ligne chacun | `climat.c` |
| Distance | Objets rangés par morceaux de 32 m, seuils à 20 m et 48 m, brouillard de 50 à 65 m jusqu'à 126 à 140 m | `monde_dessiner()` |

Textures : 21 à Kivunda et dans les camps (1 120 Ko), 14 dans les autres cartes (568 Ko).

## Incohérences constatées
1. **Façades plates hors Kivunda.** Mabila, Goma, Pinga, le lac et les camps n'ont pas d'ombre sous les toits ni dans les coins. Seules les maisons A à G en ont.
2. **Les ombres ne suivent pas toutes le même soleil.** Celles des bâtiments sont 1,5 fois trop longues pour la hauteur du soleil. Celles des arbres sont des taches rondes presque sous le tronc.
3. **Étals sans ombre au sol.** Ils semblent flotter.
4. **Sauts de luminosité.** Un personnage passe de 63 % à 75 % d'ambiance à 18 m, puis 82 % à 30 m. Les véhicules de mission sautent aussi à 18 m et ignorent le climat.
5. **Ombres qui disparaissent d'un coup** à 45 m (personnages) et 60 m (véhicules).
6. **Arbres lointains trop clairs.** Dans le brouillard, ils deviennent plus pâles que les collines derrière eux, surtout au lac et à Mabila.
7. **Chaume jaune vif** à Pinga, seul matériau nettement hors palette.
8. **Feuillage peu modelé** dans les anciennes cartes : même teinte du côté du soleil et du côté de l'ombre.

## Différences entre les cartes
| | Quartier d'essai (couchant) | Kivunda et camps | Mabila, Goma, Pinga, lac |
| --- | --- | --- | --- |
| Climat | son propre ciel, laissé tel quel | normal, couvert, après la pluie | normal ou couvert |
| Sol | maille de 4 m | maille de 2 m, routes du Pack 03 | maille de 4 m |
| Maisons | modèles d'essai | A à G et bâtiments d'origine | bâtiments d'origine |
| Végétation | anciens modèles | Pack 02 | anciens modèles |

## Ce qui est retenu
- Calculer pour tous les bâtiments et objets les vraies ombres propres et l'assombrissement des coins, au moment de fabriquer la carte. Même nombre de triangles.
- Une seule direction et une seule longueur d'ombre pour tout.
- Luminosité progressive selon la distance, réglée par le climat.
- Couleur du lointain plus proche de celle des collines.

## Ce qui est écarté
- Ombres dynamiques : elles demanderaient de redessiner la scène une seconde fois.
- Lumière sceGu sur le décor : il faudrait ajouter des normales à tous les sommets, donc de la mémoire.
- Fondu des objets à 20 m et 48 m : il faudrait du mélange transparent sur beaucoup de triangles.

## Risques
- La lumière est unique par carte : à Kivunda, le même calcul sert aux missions ensoleillées (1, 2) et couvertes (3, 4). Le contraste doit rester modéré.
- Une carte de plus de 23 Mo peut ne plus se charger ; Kivunda en fait 21,6.
- Sur une vraie PSP, 60 000 à 70 000 triangles par image à Kivunda sont probablement trop lourds. Cela date d'avant ce pack et reste non mesuré.
