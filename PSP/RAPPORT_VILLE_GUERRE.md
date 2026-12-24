# Ville en guerre, difficulté, boutons (24/12)

Demande de dev : une scène de guerre plus forte, facile / normal / difficile, plus d'enfants et d'habitants qui fuient et dont certains sont touchés, des maisons accessibles et d'autres vides, croix directionnelle réservée à la posture et aux armes.

Branche `psp-ville-guerre`, partie de `psp-m23-machettes` (cd7bcf1). Pas fusionnée, rien sur le site.

## Boutons
| Bouton | Avant | Maintenant |
|---|---|---|
| Croix bas | recharger | s'accroupir / se relever |
| Croix haut | courir | changer d'arme |
| Croix gauche / droite | tourner | fiche des armes (jeu en pause) |
| SELECT | changer d'arme | recharger |
| Stick à fond vers l'avant (0,4 s) | marcher | courir |
| L + SELECT | vue 1re / 3e personne | inchangé |

Accroupi : œil à 1 m, vitesse x 0,52, tir plus précis, moins facile à toucher (x 0,62) et à repérer. Derrière un muret, L ou R fait se relever. La posture est calculée (`modele_accroupir`, `src/perso.c`) : elle marche avec toutes les animations.

## Difficulté (`DIFF`, `src/main.c`)
| | Facile | Normal | Difficile |
|---|---|---|---|
| Dégâts reçus | x 0,6 | x 1 | x 1,4 |
| Précision du M23 | x 0,65 | x 1 | x 1,3 |
| Santé d'un combattant | 75 | 100 | 130 |
| Taille des vagues (16 vivants au plus) | x 0,75 | x 1 | x 1,35 |
| Pause entre leurs rafales | x 1,4 | x 1 | x 0,72 |
| Retour de la santé après | 3 s | 5 s | 7 s |

Rangée dans le 11e octet de OPTIONS.BIN.

## Ville (`src/ville.c`)
- Foule : jusqu'à 28 habitants autour de Patrick, environ la moitié d'enfants, en familles. Au calme ils marchent et jouent ; sous le feu ils courent, se cachent dans les maisons ouvertes. Table `villes[]` par mission.
- Des adultes sont touchés (blessés ou tués). Rester 2 s près d'un blessé le relève ; le total est affiché à la fin de la mission. **Aucun enfant n'est jamais visé ni touché** (choix de Claude).
- Bataille : rafales au loin, obus à plus de 24 m de Patrick et à plus de 13 m des personnages de mission, toits en feu, fumées noires. Intensité 0 à 3 par mission.
- La foule a son propre tableau : elle ne compte ni dans les objectifs ni dans les échecs.

## Maisons (`src/maisons.c`)
Au chargement, des maisons pleines sont remplacées sur place par des maisons creuses : 16 à Kivunda, 18 à Goma, moins ailleurs. Trois sur cinq sont meublées, deux sur cinq sont vides. Aucune carte n'est modifiée ; mettre 0 dans la 3e colonne de `villes[]` rend toutes les maisons d'avant. Exclues : la maison de la mission 03 et celles qui brûlent.

## Essais
Tous dans l'émulateur PPSSPP, au pilote automatique (Patrick invulnérable, vitesse x 3).
- Terminées : missions 1, 2, 3, 4, 6, 8, 9, 10, 11, 12 (la 12 par sa dernière étape seule, après correction). Mission 13 : jouée jusqu'à sa scène finale. Mission 7 : jouée jusqu'à la scène de Mwamba, pas au-delà. Les missions 1, 2, 6, 8, 9 et 11 n'ont pas été rejouées en entier après les dernières corrections.
- Difficulté : mission 4, Patrick debout sans rien faire. En difficile, il meurt en 23 s environ. En facile et en normal, il tient les 44 s de l'essai : l'écart entre ces deux-là reste à sentir en jouant.
- Rechargement par SELECT, accroupi, fiche des armes, course au stick, secours d'un blessé, maisons meublées et vides : vus en capture.

## Corrections trouvées pendant les essais
- Fluidité : la mission 4 tombait à 30 images par seconde. Le processeur était la limite : poses sans interpolation de loin (`modele_simple`), ombres lointaines sur quatre points (`monde_ombre_loin`), rien pour ce qu'on ne voit pas, nombre d'habitants dessinés réglé en continu (`foule_regler`, 4 à 14). Mesure après : 60 avec 14 habitants à l'écran.
- Mission 12 : quand les 48 places de personnages étaient prises, Zobalazo n'apparaissait pas et la mission ne pouvait plus finir. Un personnage de l'histoire prend maintenant la place d'un corps.
- Cinématiques : la foule ne passe plus à moins de 2,5 m de ceux qui parlent.

## Connu
- Fin de la mission 13 (plage) : 30 à 50 images par seconde dans cette version. Corrigé dans la version réunie (`RAPPORT_VERSION_REUNIE.md`), où la mission 7 est aussi jouée jusqu'au bout.

## Non vérifié
- Fluidité et mémoire sur téléphone. Équilibre réel des trois difficultés avec un vrai joueur. Rendu des sons à l'oreille.
- Aucun sifflement d'obus : il n'existe pas dans les sons du jeu.
