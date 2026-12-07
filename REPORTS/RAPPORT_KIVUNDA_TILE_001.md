# Rapport KIVUNDA_TILE_001 (prototype de terrain 512 x 512 m)

Moteur : Godot 4.3 stable (installé dans l'environnement de test Linux, 4 cœurs, pas de GPU).

## Phase 1 : audit
Le dépôt ne contenait que les fondations de l'étape 01 : autoloads `Settings` et `QualityProfiles`, quatre profils. Aucun système de terrain, de chargement ou de ressource réutilisable n'existait. Rien n'a été reconstruit. Conflit relevé : aucun. Seul changement d'un système existant : ajout de 5 clés `terrain_*` dans les 4 profils de `PROFILES/quality_profiles.gd`.

## Architecture (WORLD/terrain/)
- `terrain_params.gd` : paramètres, graine, taille de tuile et nombre de secteurs modifiables (`tile_size_m`, `sectors_per_side`), sauvegarde/relecture JSON de la graine.
- `terrain_generator.gd` : hauteur pure en coordonnées monde (bruit simplex fBm + vallées ridged + détail), normales, poids des 4 matériaux.
- `terrain_sector.gd` : maillage + collision `HeightMapShape3D` indépendants, jupes anti-fissures.
- `terrain_tile.gd` : 16 secteurs de 128 m, chargement/déchargement autour du joueur, LOD à 2 niveaux, changement de profil à chaud.

## Résultats mesurés (TESTS/terrain_test.gd, headless : 44 tests réussis, 0 échec)
Dimensions 512 x 512 m, 16 secteurs de 128 m, limites exactes (AABB), aire 262 144 m2. Couture entre secteurs : écart de hauteur 0,000000 m. Même graine = même terrain, graine différente = terrain différent, graine relue du fichier. Relief : de -9,0 m à 46,5 m. Collisions : 200 rayons, 0 manqué, erreur max 0,23 m (PC_ULTRA). Un joueur (CharacterBody3D) traverse la tuile de x=10 à x=500, par 4 secteurs, sans tomber, dans les 4 profils. Changement de profil à chaud sans erreur.

| Profil | Cases/secteur | Secteurs chargés (coin) | Sommets | Heightmaps | Chargement (coin) | Plus long secteur | Mémoire statique ajoutée |
|---|---|---|---|---|---|---|---|
| PC_ULTRA | 64 (2 m) | 16 | 45 648 | 178 Ko | 185 ms | 18,3 ms | 2,8 Mo |
| PC_LIGHT | 32 (4 m) | 9 | 5 801 | 23 Ko | 28 ms | 6,1 ms | 0,42 Mo |
| ANDROID | 16 (8 m) | 4 | 1 156 | 4,5 Ko | 5,4 ms | 1,3 ms | 0,12 Mo |
| ANDROID_ULTRA_LIGHT | 8 (16 m) | 4 | 156 | 0,6 Ko | 1,3 ms | 0,4 ms | 0,07 Mo |

Pendant le trajet : jamais plus de 16 / 12 / 6 / 6 secteurs chargés (ULTRA / LIGHT / ANDROID / ULTRA_LIGHT).

## Rendu réel (TESTS/terrain_render_test.tscn, Xvfb + OpenGL logiciel)
Rendu 1280x720 par le CPU (llvmpipe), les FPS ne représentent PAS un GPU PC ou Android.

| Profil | FPS (logiciel) | Appels de dessin | Primitives | Mémoire vidéo |
|---|---|---|---|---|
| PC_ULTRA | 9,0 | 34 | 295 936 | 15,5 Mo |
| PC_LIGHT | 15,9 | 34 | 63 360 | 13,5 Mo |
| ANDROID | 22,3 | 25 | 16 000 | 13,2 Mo |
| ANDROID_ULTRA_LIGHT | 66,3 | 6 | 512 | 13,1 Mo |

Utilisable seulement comme comparaison relative : le coût de rendu baisse bien avec les profils. Captures : `REPORTS/screens/`.

## Erreurs corrigées pendant le travail
1. Fissures visibles entre secteurs de LOD différents (profil ANDROID_ULTRA_LIGHT) : corrigées par des jupes de 10 m, vérifié sur capture.
2. Terrain trop pâle et trop rocheux (pentes trop fortes) : amplitude des collines réduite, seuils de pente et poids des matériaux retouchés, terre rouge dominante.

## Limites connues, non validé
- Android : aucun test sur appareil. Aucune mesure GPU PC. La taille 512 m n'est donc pas validée définitivement.
- Végétation : non créée, donc son coût de rendu n'est pas évalué.
- Matériaux : couleurs de sommets (prototype), pas de textures PBR. Une légère ligne d'éclairage reste visible à une frontière de secteur sur la capture ULTRA_LIGHT.
- Le chargement est synchrone : 18 ms pour un secteur PC_ULTRA, à passer en fil séparé avant la zone complète.
- Le trajet du joueur est un test automatique (mouvement horizontal imposé), pas le vrai contrôleur FPS (étape 08).
- 5 messages "Parameter m is null" du moteur apparaissent en headless : bruit du rendu factice, pas dans le rendu réel.
- Test "secteurs lointains déchargés" sans valeur pour PC_ULTRA (tout est chargé).
