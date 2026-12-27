# La première mission sur la prairie au crépuscule

Demande de dev, 27/12/2026 à 16 h 54 (Kinshasa) : la toute première mission, la scène du futur, se passe sur la prairie construite dans le fil « Créer la prairie au crépuscule PSP », à la place du terrain précédent. Même déroulement. Quand la bataille finit, la première mission de Kivunda commence.

Branche `psp-bataille-prairie` (part de `psp-modernisation`, avec `psp-prairie-crepuscule` fusionnée). Rien n'est mis en ligne.

## Ce qui change dans le jeu

- La mission 19 (numéro interne, jouée en premier) charge `data/prairie.mkw` et `data/prairie_*.bin`. L'ancienne carte reste dans le dépôt (`data/kibati.mkw`, `outils/plan_kibati.py`, `outils/decor_kibati.py`), mais plus dans les zips.
- La prairie d'origine fait 132 x 92 m ; la bataille en demande davantage. Le plateau continue vers le sud : 132 x 154 m, 147 000 touffes, une piste, deux buttes de tireurs, une butte pour le mortier, dix cratères, l'aire de l'hélicoptère. La crête et la vallée dans la brume n'ont pas bougé.
- Au milieu du champ de bataille, l'herbe s'arrête au genou, sinon elle cachait les ennemis.
- Déroulement inchangé : poste avancé submergé à la machette, convoi, six tâches (tenir la ligne, quatre tireurs, camion qui barre la route, deux voitures armées, mortier, tenir jusqu'aux renforts), fuite du M23, course vers l'hélicoptère, tir depuis la porte, fin, puis Kivunda 2012.
- Le M23 arrive par la pente du nord, de plus près qu'avant (24 à 46 m du front au lieu de 36 à 56); toujours 8, 13 ou 16 combattants autour de Patrick selon la difficulté.
- Blocage corrigé : la tâche du mortier pouvait ne jamais finir. Le corps d'un servant mort resservait à un nouveau combattant, que la tâche comptait comme un servant vivant (`b_mortier_maj`).
- Les blindés contournent les épaves et les cratères. Patrick reste sur le plateau : près du bord, la pente le ramène.
- Les soldats, véhicules et armes reçoivent la lumière du crépuscule (`C_CREPUSCULE` dans `climat.c`).
- Une sauvegarde faite dans la bataille sur l'ancien terrain reprend à la même étape, à la place prévue sur la prairie.
- Deux phrases disent « prairie » au lieu de « plaine ».

## Mémoire

La prairie ne tenait pas à côté du reste du jeu. Trois mesures :

| Mesure | Gain |
|---|---|
| Habitants, enfants, Honda, moto, jeep et barque quittent la mémoire pendant la mission 19 (aucun n'y sert) et sont relus avant la carte suivante (`src/memoire.c`) | 8,8 Mo |
| Images de l'horizon réduites de moitié : elles étaient cinq fois plus fines que l'écran (`outils/alleger_decor_prairie.py`) ; `prairie/data` n'a pas changé | 4,3 Mo |
| L'ancienne carte n'est plus chargée | 8,6 Mo |

Mesuré à l'émulateur : 49,4 Mo pendant la mission 19, puis 50,7 Mo à Kivunda, comme avant.

## Fluidité (émulateur, pas une vraie PSP)

Au premier essai, la mission tournait à 30 images par seconde. Calculs de brume et de vent faits une seule fois par image, tri de l'herbe allégé vu d'en haut, herbe écartée une image sur deux quand il y a foule. Brume de la vallée et arbres gardés d'une image à l'autre. Résultat :

| Passage (bataille jouée d'une traite par le pilote automatique) | Moyenne | Minimum relevé |
|---|---|---|
| Tâche 1, première vague | 39 | 33 |
| Tâche 2, tireurs embusqués | 33 | 30 |
| Tâche 3, camion barrage | 42 | 30 |
| Tâches 4 et 5 | 51 à 54 | 35 |
| Tâche 6, renforts | 38 | 35 |
| Poursuite | 49 | 36 |
| Hélicoptère | 33 | 30 |
| Scènes filmées | 40 à 59 | 30 |

Des essais courts, étape par étape, donnent des chiffres plus hauts (environ 50) : il y a alors moins de soldats à l'écran. Ce tableau est celui de la partie continue. Le reste du temps passe surtout dans les soldats (jusqu'à 48), l'herbe et leurs décisions.

L'herbe lointaine s'allège toute seule quand la console peine, puis revient.

## Refaire la carte

```
tar xf sources/rendus_blender.tar.xz            # stockage du projet, psp/prairie_crepuscule/
PYTHONPATH=outils/prairie_bataille PRAIRIE_CARTE=carte_bataille python3 prairie/outils/placer.py SORTIE atlas.bin sol.bin
cp SORTIE/herbe.bin data/prairie_herbe.bin ; cp SORTIE/terrain.bin data/prairie_sol.bin
python3 -I outils/alleger_decor_prairie.py ; cp prairie/data/effets.bin data/prairie_effets.bin
python3 outils/plan_prairie.py ; MAKILA_ZONE=prairie python3 outils/construire_monde.py
```

Relief, piste, buttes et sacs : `outils/prairie_bataille/carte_bataille.py`. Les places du scénario y sont recopiées dans `src/bataille.c` (`B_FRONT`, `B_LZ_*`, `B_MORT_*`, `b_route`, `b_couloir`).

## Limites

- Joué par pilote automatique à l'émulateur seulement : ni téléphone, ni vraie PSP. La difficulté n'a pas été essayée par un joueur et les sons n'ont pas été écoutés.
- Versions navigateur, Android et PS2 pas refaites ; le rendu de la prairie (`src/pr_*.c`) n'y est pas adapté.
- Les soldats sont encore ceux d'avant. Ceux de la prairie les remplaceront (fil « Créer la prairie au crépuscule PSP »).
