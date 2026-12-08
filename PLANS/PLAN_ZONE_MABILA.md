# Plan de la zone de référence : Forêt de Mabila (Zone 2)
Carte 1 km x 1 km (4 tuiles de 512 m, cellules de streaming 128 m). Données exactes : `zone_mabila_plan.json` (généré par `TOOLS/plan_zone_mabila.py`). Repère : x = est, z = nord, en mètres.

| Élément | Position (x, z) | Remarque |
|---|---|---|
| Départ du joueur | 308, 30 | sur la route, face au nord |
| Convoi (microbus, camion) | 330,150 / 342,185 | sur la route |
| Poste de contrôle + mirador | 350,300 / 395,312 | clairière de 28 m |
| Pont en bois sur la Luhoma | 452, 538 | 18 m x 5 m, tablier à +2,5 m |
| Mirador du pont | 498, 575 | 7 m, drapeau RDC |
| Village (10 maisons) | autour de 520-690, 640-865 | de part et d'autre de la route |
| Place du village / étal | 575, 760 | clairière de 22 m |
| Plantation de bananiers | 740, 800 | espace réservé (bananiers mis de côté) |
| Sortie de zone | 718, 1005 | carrefour nord |

Rivière Luhoma : 14 m de large, 2,5 m de profondeur, d'ouest en est (z de 450 à 600). Route de terre rouge : 7 m, sud vers nord.
À coder ensuite : creuser la rivière dans le terrain, route par points de contrôle, clairières sans arbres, placement des objets depuis le JSON.
