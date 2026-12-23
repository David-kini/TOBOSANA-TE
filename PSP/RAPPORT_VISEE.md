# Visée adaptée aux armes (23/12/2026)

Branche `psp-visee`, partie de `psp-patrick-v13` (non fusionnée dans `psp`).

## Ce qui existait
- Armes du joueur : AK-47, machette, grenade. **Aucune arme à lunette ni fusil de précision.**
- L maintenu : verrouillage de cible, champ de vision 55° → 36°, même réticule pour tout ; l'AK partait vers la droite au lieu de venir à l'œil.

## Ce qui a changé (`src/visee.c`, une ligne de réglages par arme)
| Arme | Type | Champ de vision | Caméra | Réticule |
|---|---|---|---|---|
| AK-47 | mire métallique | 42° | + 10 cm | cran et guidon du modèle alignés sur le centre, point sur le guidon |
| Machette | simple | 48° | + 5 cm | deux crochets |
| Grenade | simple | 48° | + 5 cm | anneau (celui d'avant) |
| (aucune) | optique | 28° à l'essai | selon l'arme | lunette courte |
| (aucune) | précision | 14° à l'essai | selon l'arme | lunette plein écran, croix graduée |

- L : appui bref (< 0,3 s) = active / désactive ; appui maintenu = vise tant qu'on tient, comme avant. L + SELECT inchangé.
- La visée s'interrompt pendant le rechargement puis revient ; elle est coupée par un changement d'arme, une cinématique ou la mort.
- Inchangés : dégâts, cadence, chances de toucher, verrouillage, vitesse en visant, couvert, 3e personne (sauf l'appui bref).
- L'éclair de bouche des tirs de Patrick n'est plus dessiné devant l'œil en visant (il cachait la cible).
- La mire est mesurée sur `bras_v13.mkm` / `bras_hd.mkm`. Avec le vieux `bras.mkm` (repli), l'AK garde l'ancien réticule.

## Donner une lunette à une future arme
Mettre `VISEE_OPTIQUE` ou `VISEE_PRECISION` et le champ de vision dans sa ligne de `visees[]`.

## Mesures (PPSSPP v1.19.3 sans écran, Kivunda, même scène ; pas de téléphone)
| | décor (triangles) | personnages (triangles) | appels | i/s min |
|---|---|---|---|---|
| sans viser | 54 466 | 20 288 | 655 | 59,9 |
| AK, mire | 51 761 | 20 744 | 629 | 59,8 |
| lunette courte (essai) | 43 425 | 10 790 | 516 | 59,8 |
| précision (essai) | 39 330 | 5 721 | 332 | 59,8 |

Sans viser, les deux images comparées (menu et début de la mission 01) sont identiques au pixel près à la version précédente.

## Tests
`-DTEST_VISEE=18 -DTEST_VA=0` (un M23 immobile à 18 m, journal `ms0:/visee.txt`), `-DTEST_VISEE_TYPE=2|3` (l'AK essaie une lunette), avec `-DTEST_ANCIENNE_M1 -DTEST_INVULN`.
Vérifiés : appui bref, maintenu, L + SELECT, rechargement, changement d'arme, pause en visant, coin de mur, convoi de la mission 06.
