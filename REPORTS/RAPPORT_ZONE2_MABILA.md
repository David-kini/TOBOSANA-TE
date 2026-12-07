# Rapport Zone 2 : Forêt de Mabila (route des disparus), prototype

Godot 4.3, tests headless + rendu logiciel (pas de GPU). Réutilise le système de terrain de KIVUNDA_TILE_001 (non reconstruit) avec un autre jeu de paramètres.

## Contenu
- Tuile 512 m x 512 m, 16 secteurs, graine 9001, collines plus douces, sol vert (forêt).
- Route de terre (`WORLD/roads/road_spec.gd`) : ligne centrale sinueuse, chaussée de 7 m aplatie, raccord de 14 m, couleur terre compacte. Intégrée à la fonction de hauteur : pas de couture entre secteurs.
- Forêt (`WORLD/vegetation/forest_scatter.gd`) : arbres provisoires en MultiMesh, 3 000 au maximum, proportionnels à la densité du profil, jamais à moins de 7 m de la route.
- Poste de contrôle FICTIF (`WORLD/zones/checkpoint.gd`) : sacs de terre, barrière rouge et blanche, abri, panneau vierge. Aucun insigne.
- Convoi : camion avec remorque et deux voitures blindées sur la voie de droite (`WORLD/zones/mabila_zone.gd`).
- Résolution minimale propre à la zone : maillage 8 m, collisions 4 m (sinon la route de 7 m disparaît en Android Ultra Light).

## Tests (TESTS/mabila_test.gd) : 19 réussis, 0 échec. Terrain 001 : 44 réussis, 0 échec (non-régression).
Route entièrement dans la tuile, écart de hauteur en travers de la chaussée 0,000 m, pente maximale 9,8 degrés, 0 arbre sur la route, véhicules sur la route et au sol, poste centré. Dans les 4 profils, un joueur parcourt la route de z=6 à z=495 (2 212 pas physiques), passe le poste et dépasse le convoi sans tomber ni se bloquer.

| Profil | Arbres | Secteurs chargés max pendant le trajet | Construction de la zone (headless) |
|---|---|---|---|
| PC_ULTRA | 3 000 | 16 | 43 ms |
| PC_LIGHT | 1 800 | 16 | 20 ms |
| ANDROID | 900 | 9 | 13 ms |
| ANDROID_ULTRA_LIGHT | 300 | 9 | 8 ms |

Rendu logiciel (REPORTS/mabila_render_results.txt) : 169 appels de dessin en PC, 162 en Android, 48 en Android Ultra Light, mémoire statique 28 Mo. Captures : REPORTS/screens/mabila_*.png.

## Problèmes trouvés puis corrigés
1. Android Ultra Light : joueur bloqué à z=127 (mailles de 16 m, route non représentée) : planchers de résolution par zone.
2. Terrain rose et délavé au lieu de vert : seuils d'altitude des matériaux et brouillard retouchés.
3. Positions des objets lues avant l'entrée dans l'arbre de scène : positions locales.

## Limites, non validé
- Aucune mesure sur GPU, aucun test Android sur appareil, FPS non mesurés.
- Arbres provisoires (boules sur troncs), pas de vraie végétation tropicale ni de LOD d'arbres. 169 appels de dessin à réduire.
- Convoi et poste statiques : ni IA, ni missions, ni civils, ni objectifs de protection.
- Le poste est un décor fictif sans dialogue. Le « couloir de passage » du joueur a été testé, pas l'interaction.
- Véhicules très simples (voir le rapport précédent).
