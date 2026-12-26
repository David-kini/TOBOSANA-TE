# La fuite dure, et la première partie s'arrête au camp assiégé (26/12)

Branche privée `psp-histoire-camp` : `psp-armes` + `psp-equipes` (équipes en ligne) + ce travail. Rien sur le site.

## Ordre des missions
Les numéros internes ne changent pas (sauvegardes) ; le numéro affiché vient de `ORDRE_JEU` dans `main.c`.

| Affiché | Interne | Chapitre | Mission |
|---|---|---|---|
| 1 à 4 | 1 à 4 | 1 Kivunda résiste | inchangées |
| 5 à 7 | 5 à 7 | 2 La fuite | inchangées |
| 8 | 14 | 2 La fuite | Les barques de la nuit : la rive, tenir la plage 50 s, la traversée (4 îles, 4 barques ennemies), la plage sous l'orage |
| 9 | 15 | 2 La fuite | Le ventre de la colline : la falaise, 240 m de grotte étroite, tenir le couloir 75 s, la vallée à l'aube |
| 10 | 16 | 2 La fuite | La piste sous l'orage : deux bidons, conduire 800 m, l'arbre en travers (60 s), conduire encore 750 m |
| 11 | 8 | 3 L'espoir est né | inchangée (la marche vers la plaine) |
| 12 | 17 | 3 L'espoir est né | Derrière la clôture : l'entrée, les retrouvailles, les blessés, le feu, l'ultimatum |
| 13 | 18 | 3 L'espoir est né | Les quatre portes : le siège, l'armée, la fin de la première partie |
| 14 à 18 | 9 à 13 | (aucun) | anciennes missions, gardées : sort à décider par dev |

## Les quatre portes
Durées dans `partie_camp.c` (`M18_NORD`, `M18_EST`, `M18_OUEST` 60 s, `M18_DEUX` 75 s, `M18_GRANDE` 90 s) : les mêmes à toutes les difficultés.
Une porte perd de la solidité quand le M23 la touche, et quand Patrick est à plus de 24 m pendant une attaque ; elle se répare s'il est là. À zéro, la mission est perdue.

## Fichiers
`src/partie_camp.c` (missions, pluie, éclairs, chapitres, portes), textes `R_M14_*` à `R_M18_*` (français et lingala), `climat.c` (nuit, orage, grotte, aube, soir), `campagne.c` (sauvegarde version 3, versions 1 et 2 encore lues).
Cartes : `MAKILA_ZONE=passage` ou `camp_siege python3 outils/construire_monde.py` (`plan_*.py` d'abord, `decor_*.py` pour le décor). La mission 10 reprend la route de la forêt à l'envers.

## Essais
`make DEFS="-DTEST_AUTO -DTEST_MISSION=14 -DTEST_ETAPE=2"` ; aussi `TEST_S14` (avancer la traversée), `TEST_FIN18` (1 : grande porte courte, 2 : dernière scène), `TEST_PORTE` (solidité de départ), `TEST_INVULN`.

## Limites
- Joué par un pilote automatique à l'émulateur, étape par étape ; jamais sur téléphone, sur vraie PSP, ni par un joueur. Sons non écoutés.
- Lingala écrit par une IA : à relire. Personnages inventés : capitaine Ilunga, soldat Mbayo, le pêcheur.
- Otages : deux hommes et deux femmes, aucun enfant. Les hommes sont décapités à l'image ; les femmes meurent hors champ (leur modèle a trop d'os pour la coupe).
- 48 personnes au plus en même temps sur une carte.
- Les deux cartes sont dans la version complète et dans la légère ; elles ne sont pas téléchargeables.
