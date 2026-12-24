# Missions 6 et 7 : fuite, sacrifices, combats (24/12, demande de dev)

Branche privée `psp-fuite`, partie de `psp-reperes` (9783364). Rien sur le site.

## Mission 6
1. Sur le plateau : abattre les motos (comme avant), sur la nouvelle route de forêt (`data/fuite.mkw`, 1152 m, plan dans `outils/plan_fuite.py`).
2. Le chauffeur est mort : Patrick prend le volant. Kalume reste.
3. Au volant (`src/mission6.c`) : stick = tourner, R ou X = accélérer, L ou Carré = freiner. Barre CAMION (balles, talus, épaves). Les motos remontent à côté : on peut les écraser. Les hommes du plateau tirent.
4. Après 40 m environ : on voit Kalume se battre, un genou à terre (il en abat trois).
5. Plus loin : la voiture du M23 le traîne par terre, attaché par les pieds.
6. En vue de l'église : le pneu éclate, accident. Fuite à pied derrière l'église, vers la forêt.

## Mission 7
- Chaque homme qui reste se bat et abat trois M23 (scène « lutte ») quand Patrick s'éloigne, puis sa mort arrive plus loin.
- Pendant ce temps, la moitié des M23 continuent de tirer sur Patrick tant qu'il est à moins de 35 m.
- Bahati : la tête coupée. Tshibangu : grenade, puis coupé en morceaux (inchangé). Mwamba : sa fin d'avant, mais il en abat encore trois.

## Combats (toutes les missions)
- M23 : murs, véhicules, troncs ; ils s'accroupissent, sortent pour une rafale, se recachent. Au plus 2, 3 ou 4 tirent sur Patrick en même temps (facile, normal, difficile).
- Plus lent : course 4,6 -> 3,9 m/s, machette 5,2 -> 4,4, pauses entre rafales plus longues, moitié de chaque vague retardée de 5 à 11 s.
- Hommes de Patrick : touchés, ils tombent (croix rouge « À terre ») ; rester 2 s à côté les relève. Au bout de 40 s ou à la 3e chute, un soldat sans nom meurt ; ceux de l'histoire se relèvent seuls.
- Aucun enfant n'est visé ni touché.

## Réglages
- `src/mission6.c` : `VO_VMAX`, `EPAVES`, `ACC_AVANT`, `volant_degats`. `src/kivunda2012.c` : `TERRE_SANTE`, `TERRE_MAX`. `src/main.c` : `M23_COURSE`, `M23_AVANCE`, `m23_tireurs`.
- Essais : `-DTEST_IA` (caméra sur un M23, `ms0:/ia.txt`, `ms0:/volant.txt`), `-DTEST_TERRE` (un compagnon tombe).

## Vérifié (émulateur, pilote automatique, Patrick invulnérable)
- Missions 6 et 7 jouées par étapes, de bout en bout. Missions 1 à 5, 8, 9, 10 et 12 terminées ; 11 et 13 suivies jusqu'à leur scène de fin.
- Conduite : 60 images par seconde. Sans jamais tourner le stick, le camion arrive au-delà des trois quarts de la route : elle pardonne.

## Non vérifié
- Téléphone, vraie PSP, équilibre avec un vrai joueur, sons à l'oreille. Textes en lingala à relire.
