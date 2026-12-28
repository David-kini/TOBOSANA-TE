# Pack 02 : végétation de Kivunda

36 modèles de plantes, posés dans le quartier d'essai du pack 01. Maisons A à G inchangées. La carte de Kivunda n'est pas modifiée.

## Audit de l'ancienne végétation
- Arbres calculés par `construire_monde.py` (fonctions `arbre`, `palmier`, `acacia`, `boule`) : 5 formes, toutes faites de quelques plans croisés avec la même image de feuilles, d'où l'effet de boules répétées. Aucun bananier. Un seul buisson, une seule touffe d'herbe.
- Les palmes utilisaient l'image de feuilles d'arbre. Le sol d'herbe était très vert.
- À garder : format `.mkw`, tri par texture, distances d'affichage (20 m, 48 m), test de transparence sans tri, lumière cuite dans les sommets, troncs en cercles de collision. Rien n'a été remplacé dans ce système.
- Limites : 16 textures par carte ; aucune animation du décor.

## Modèles (triangles de près / de loin)
| Famille | Modèles |
| --- | --- |
| Bananiers | jeune 60 / 38, adulte 124 / 54, dense 180 / 62, abîmé 116 / 46 |
| Grands arbres | large 168 / 36, rond 138 / 28, élevé 144 / 30, irrégulier 152 / 32 |
| Petits arbres | jeune 42 / 14, fruitier 72 / 16, planté avec tuteur 30 / 12, sauvage 64 / 14 |
| Buissons | rond 20, bas 26, dense 36, sauvage 50, sec 32 (6 de loin) |
| Herbes | courte 4, touffe 6, jaune 4, sèche 6, écrasée 8, haute 6, haute sèche 6, massif 16 |
| Plantes | taro 40, maïs 48, manioc 16, haricots 12, fleurs 12, plante de mur 10, plante large 48 |
| Bords de route | herbes 16, fourré 22, branche tombée 22, pousse 20 |

Deux textures de 256 x 256 pour tout : `feuillages.png` et `plantes.png` (`decors/vegetation/textures`).

## Mesures (PPSSPP sur PC, même caméra)
| | Avant | Pack 02 |
| --- | --- | --- |
| Vue sur les maisons A à D : triangles du décor / appels de dessin | 18 320 / 110 | 29 511 / 110 |
| Vue sur les maisons E à G : triangles du décor / appels de dessin | 17 838 / 89 | 24 229 / 83 |
| Images par seconde | 60 | 60 |
| Textures en mémoire | 717 Ko | 717 Ko |
| Fichier de la carte | 4 297 Ko | 9 307 Ko |

Sur 24 vues calculées à partir des cartes : médiane 24 274 triangles, maximum 30 991 (avant : 17 050 et 20 067). La carte actuelle de Kivunda en demande déjà 40 859 en médiane et 64 153 au maximum, sur 24 autres vues.
Première version à 35 190 triangles sur la vue A à D : les plantes et la forêt passent maintenant au modèle simple au-delà d'environ 40 m.

## Vent
Une seule petite inclinaison par morceau de carte, calculée une fois par image ; les sommets ne sont pas touchés. Le pied reste fixe et la cime bouge de 1 à 2 % de sa hauteur, à moins d'environ 70 m. Réservé aux textures marquées « vent » : les autres cartes ne changent pas. Pour l'enlever : mettre `0.012f` à `0` dans `monde.c`.

## Code modifié
- `src/monde.c` : drapeau de texture 3 (découpée + vent) et la fonction `vent_matrice`.
- `src/main.c` : lignes `#ifdef ESSAI_PACK02` seulement.
- `outils/construire_monde.py` : branche `pack02` (l'herbe du sol y est plus olive). `outils/decor_vegetation.py` pose les plantes.

## Vérifié
- `kivunda.mkw` et `pack01.mkw` reconstruits : identiques. Rendu de Kivunda avec l'ancien et le nouveau `monde.c` : 4 vues identiques au pixel près.
- Le joueur atteint la porte de la maison A et entre dans la maison F par la brèche, à travers les nouvelles plantes.
- Aucune plante sur la route ni devant les portes : la pose les refuse. Seuls les troncs arrêtent le joueur.

## Pas vérifié
- Images par seconde et chargement sur téléphone ou vraie PSP. La carte d'essai est deux fois plus lourde, et les feuillages superposés coûtent plus cher sur une vraie PSP que sur PC.
- Combats et ennemis dans cette végétation : les plantes n'arrêtent pas la vue des ennemis (comme les anciens arbres).

## Dans Kivunda, après validation
Avec les packs 01 et 02, il faut 18 à 20 textures : même changement de limite, 16 à 20, que pour le pack 01.

## Nouvelle variante
1. `outils/blender/vegetation.py` : copier une ligne de la famille voulue, changer nom, hauteur, nombre de feuilles ou masses de feuillage.
2. `python outils/blender/vegetation.py bananiers` (module bpy) écrit `decors/vegetation/bananiers/` : `.blend`, `.glb`, `.json`.
3. Ajouter le modèle dans `outils/plan_pack02.py`, le lancer, puis `MAKILA_ZONE=pack02 python3 outils/construire_monde.py`.
4. Essai : `make DEFS="-DESSAI_MAISON -DESSAI_PACK02 -DTEST_BALADE -DTEST_PX=0.0f -DTEST_PZ=20.0f -DTEST_PA=3.14159f"`.

Dans Blender, un objet par modèle et par distance : `nom__1` (moins de 48 m), `nom__2` (de loin), `nom__3` (moins de 20 m). Textures : `outils/textures_vegetation2.py`.
