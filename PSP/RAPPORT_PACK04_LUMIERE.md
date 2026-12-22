# Pack 04 : éclairage, ombres et ambiance visuelle

La lumière, les ombres et la profondeur sont reprises dans les 7 cartes, sans toucher à leur géographie. Branche `psp-pack04-lumiere`, sauvegarde `psp-avant-pack04-lumiere`, rien sur le site. Audit de départ : `RAPPORT_PACK04_AUDIT_LUMIERE.md`.

## Ce qui change à l'écran
- **Bâtiments, étals, véhicules garés** : ombre sous les toits, dans les angles et sous les tables ; faces au soleil et faces à l'ombre distinctes.
- **Ombres au sol** : toutes partent du même soleil. Celle d'un arbre commence au pied du tronc et s'étire à l'opposé du soleil ; celle des bâtiments est raccourcie à la bonne longueur. Les étals ont maintenant une ombre.
- **Personnages et véhicules** : leur ombre était à peine visible sur les routes ; elle se voit et s'efface peu à peu avec la distance. Leur clarté ne saute plus à 18 et 30 m, et les véhicules suivent le climat de la mission.
- **Lointain** : les derniers arbres se fondent dans les collines au lieu de paraître plus pâles qu'elles.
- **Sol** : grain adouci à mi-distance (anneau moucheté à Goma, Pinga et au lac).
- **Pinga** : paille des toits moins jaune.

L'effet est net sur les ombres et de près. Il est plus discret à Mabila et à Goma, qui sont toujours sous un ciel couvert.

## Réglages
| Réglage | Avant | Après | Fichier |
| --- | --- | --- | --- |
| Lumière ambiante / soleil, zones ensoleillées | 0,64 / 0,42 | 0,57 / 0,52 | `outils/construire_monde.py` |
| Lumière ambiante / soleil, Mabila et Goma (couvert) | 0,64 / 0,42 | 0,61 / 0,46 | idem |
| Force des ombres au sol, zones ensoleillées / couvertes | 0,72 / 0,72 | 0,80 / 0,72 | idem |
| Longueur d'ombre des bâtiments | 1,5 x hauteur | 1,1 x hauteur | idem |
| Longueur d'ombre des personnages | 0,62 x hauteur | 0,75 x hauteur | `src/main.c` |
| Effacement des ombres, personnages | coupure à 45 m | de 33 à 45 m | `src/main.c` |
| Effacement des ombres, véhicules | coupure à 60 m | de 46 à 60 m | `src/kivunda2012.c` |
| Part des collines dans la couleur du lointain | 0,30 | 0,60 | `src/climat.c` (`LOINTAIN_K`) |
| Adoucissement du grain du sol | 0 | 0,75 niveau | `src/monde.c` |

La lumière cuite est dans `outils/lumiere04.py` : ciel visible jusqu'à 2,6 m, soleil caché jusqu'à 14 m, assombrissement limité à 50 %. Elle est calculée sur le PC de fabrication ; le jeu ne fait aucun calcul en plus.

**Matériaux** : aucune texture modifiée. Seule la teinte de la paille de Pinga change, de (178, 148, 86) à (160, 132, 82).

## Climats
Aucun nouveau système. Les trois états demandés existent déjà par mission et restent réglés dans `src/climat.c` : normal (missions 1, 2, 8, 12, 13), couvert (3 à 7, 9, 11), après la pluie (10). Les trois ont été comparés sur les mêmes vues de Kivunda.

## Mesures (émulateur PPSSPP sur PC, mêmes moments de jeu)
| Mission | Triangles, moyenne avant / après | Maximum avant / après | Appels de dessin, maximum avant / après |
| --- | --- | --- | --- |
| 1, Kivunda | 57 643 / 56 859 | 70 907 / 69 070 | 492 / 485 |
| 2, Kivunda | 48 915 / 47 396 | 57 676 / 56 966 | 456 / 456 |
| 3, Kivunda | 66 128 / 65 602 | 69 845 / 68 079 | 476 / 477 |
| 4, Kivunda | 64 740 / 65 652 | 70 402 / 71 568 | 491 / 492 |
| 5, Mabila | 21 756 / 21 211 | 30 220 / 29 251 | 247 / 242 |
| 6, Mabila | 23 837 / 23 296 | 39 563 / 39 023 | 268 / 270 |
| 7, Pinga | 28 385 / 27 359 | 36 581 / 35 315 | 311 / 311 |
| 8, route de la fuite | 17 971 / 17 835 | 25 453 / 25 326 | 252 / 254 |
| 9, Mabila en ruines | 48 105 / 47 604 | 58 345 / 57 737 | 289 / 289 |
| 10, camp | 20 049 / 19 839 | 23 699 / 23 539 | 246 / 249 |
| 11, Goma | 28 697 / 27 807 | 47 089 / 45 936 | 290 / 290 |
| 12, Pinga | 22 969 / 22 305 | 39 027 / 36 639 | 331 / 326 |
| 13, rive du lac | 14 054 / 13 755 | 48 884 / 47 436 | 324 / 325 |

- **Images par seconde** : 58 à 60 avant comme après. À la mission 13, trois relevés sur 44 descendent entre 37 et 48, aux mêmes endroits et aux mêmes valeurs dans les deux versions. L'émulateur est plafonné à 60 : cela ne prouve rien pour un téléphone ou une PSP.
- **Coût des ombres cuites** : moins de triangles qu'avant dans les 7 cartes (Kivunda 29 894 / 27 858, Pinga 32 118 / 27 666, Goma 29 264 / 25 008).
- **Matériaux et textures** : inchangés (Kivunda 20 matériaux et 21 textures ; Goma 12 et 14).
- **Mémoire libre au plus bas** : 508 Ko avant et après.
- **Chargement de carte dans l'émulateur** : Kivunda 307 / 305 ms, Goma 279 / 275 ms, Pinga 240 / 236 ms, Mabila 230 / 228 ms.

## Tests
| Test demandé | Résultat |
| --- | --- |
| Luminosité des maisons, ombres sous les vérandas, ombres des arbres | comparées avant / après sur les mêmes vues |
| Visibilité des personnages, luminosité des véhicules, couleur des routes | scène de référence : pick-up, 4x4, moto, char et soldats |
| Collines, transition près / loin | comparées dans chaque zone |
| Ciel normal, couvert, après la pluie | mêmes vues, trois climats |
| Combats, cinématiques, fumée et feu | images prises pendant les missions 1, 3, 8, 9, 11, 12 et 13 |
| Fluidité en déplacement et avec plusieurs personnages | relevée pendant les 13 missions, sur l'émulateur seulement |

- Les 13 missions vont jusqu'au bout avec le pilote automatique (joueur invulnérable).
- Les 7 cartes gardent exactement leur relief, leurs textures, leurs collisions et leurs points de mission.
- Anciennes sauvegardes : reprise vérifiée aux missions 2 et 8.
- Quartier au couchant : les deux images de contrôle sont identiques au pixel près.
- Contenu du zip d'essai : nouvelle partie, mission 1 et pause vérifiées.

## Défauts trouvés et corrigés pendant le travail
- Taches sombres autour des fenêtres et du clocher dans la première version de la lumière cuite.
- Triangles clairs à bord net dans les ombres d'arbres, dans les pentes de Pinga (le défaut existait déjà par endroits).

## Revenir en arrière
- Cartes : `MAKILA_LUMIERE=ancien python3 outils/construire_monde.py` (avec `MAKILA_ZONE=...`). Vérifié : les 7 cartes reviennent à l'octet près.
- Jeu complet : branche `psp-avant-pack04-lumiere`.

## Compatibilité
Seulement les fonctions pspdev déjà employées par le jeu : aucune bibliothèque ajoutée, aucune allocation nouvelle pendant le jeu. Commandes, caméra, déplacements, missions, points de contrôle et sauvegardes non modifiés. Refaire les cartes demande le module Python `embreex` sur le PC de fabrication.

## Problèmes restants
- **Téléphone et vraie PSP non testés.** Kivunda reste la carte la plus lourde (environ 70 000 triangles au maximum).
- Missions jouées par le pilote automatique, pas à la main.
- Une carte garde une seule lumière cuite : Kivunda sert par beau temps et par temps couvert, donc le contraste est resté modéré.
- L'ombre des arbres est un ovale doux, pas la forme des feuilles.

## Fichiers modifiés
`outils/lumiere04.py` (nouveau), `outils/construire_monde.py`, `outils/decor_vegetation.py`, `src/climat.c`, `src/climat.h`, `src/main.c`, `src/monde.c`, `src/monde.h`, `src/kivunda2012.c`, et les 7 cartes de `data/`.
