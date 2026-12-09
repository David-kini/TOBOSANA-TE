# WORLD_DESIGN : territoire fictif de « Kivunda-Nord » (PROPOSITION, à valider)

Territoire entièrement inventé, inspiré du relief et des cultures de l'Est de la RDC. Aucun plan de ville réelle n'est reproduit.

## Carte conceptuelle (de l'ouest vers l'est)
Plaine forestière -> Rivière Luhoma -> Vallée agricole -> Collines de Kivunda -> Haut plateau de Mulenge.

## Régions
| Région | Identité | Zone de campagne |
|---|---|---|
| Collines de Kivunda | Village rural, terre rouge, champs en terrasses, église, école, marché | Zone 1 |
| Forêt de Mabila | Grande zone forestière, route de terre, ponts, postes de contrôle fictifs | Zone 2 |
| Plaine de Nyabisa | Zone basse près de la rivière, camp humanitaire | Zone 3 |
| Ville de Rutshuru (nom réel, choix du développeur le 09/12) | Petite ville : marché, hôpital, quartiers, bâtiments administratifs | Zone 4 |
| Plateau de Mulenge | Montagne isolée, village abandonné, école détruite | Zone 5 |

## Rivière
La Luhoma traverse la vallée du nord au sud, avec deux petits ponts (zone 2) et un gué.

## Circulation
Route principale Rutshuru - Nyabisa - Mabila. Route de terre Mabila - Kivunda. Sentiers forestiers et chemins villageois vers Mulenge.

## Ressources 3D à produire (premier lot, zone 1)
Maisons en briques et toitures métalliques, école primaire, église, marché, boutiques, terrasses agricoles, bananeraies, arbres tropicaux, route en terre rouge, panneaux, clôtures.

## Terrain (étape 03) : plan technique
Secteurs indépendants en tuiles, un secteur par région, heightmap procédurale à partir de bruit, matériaux terre rouge / brun / herbe / roche, collisions par secteur, LOD par profil graphique.

## Points à valider par dev
1. Les noms fictifs ci-dessus.
2. L'ordre de construction : Kivunda (zone 1) en premier.
3. Taille de la première tuile de terrain (proposition : 512 m x 512 m).

## Statut (7 décembre 2026)
Validation de dev reçue : monde Kivunda-Nord, 5 régions, rivière Luhoma, Kivunda en premier. Tuile 512 m x 512 m en 16 secteurs de 128 m testée en prototype (KIVUNDA_TILE_001). Dimension non validée définitivement avant mesures sur Android et GPU PC.

## Zone 2 : Forêt de Mabila (prototype 7 décembre 2026)
Tuile MABILA 512 m en 16 secteurs, route de terre sinueuse (7 m), forêt, poste de contrôle fictif, convoi. Rapport : REPORTS/RAPPORT_ZONE2_MABILA.md. En attente de validation de dev.
