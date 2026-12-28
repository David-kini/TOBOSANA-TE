# MAKILA PSP — Système de flammes animées (v1.2.x)

## Audit avant
- Les feux de la carte Mabila étaient des triangles figés cuits dans le .mkw (`foyer()` : langues oranges, `panache()` : colonne de fumée). Aucune animation, aucun feu à l'exécution.
- Particules existantes (`parts[]` dans main.c : étincelles, sang) : sans texture, mélange alpha ; réutilisé le même état de blend et la même fin d'image. Aucune texture animée dans le moteur. Textures de carte/personnages gérées par monde.c/perso.c (cache `tex_actuelle`, remis à zéro par `monde_tex_oublier()`).

## Ce qui a été fait
- Nouveau module `src/feu.c/.h` (seul ajout ; aucune bibliothèque nouvelle). Sprites verticaux face à la caméra, sceGu, blend additif (flammes, braises, lueur) ou alpha (fumée).
- Atlas 256×32 en 4444 (16 Ko) généré en code au premier affichage : 4 images de flamme (axe qui ondule, cœur jaune clair, pointe rouge), lueur, fumée, braise. Animation cyclique à 11 i/s avec décalage par particule.
- Flammes secondaires : braises montantes de vitesses et durées variées. Fumée grise qui monte, grossit et s'efface. Vent : direction et force qui varient lentement, la flamme et la fumée penchent dans son sens.
- Lueur orange vacillante (somme de sinus) : une silhouette douce autour du feu et un disque posé à plat sur le sol, sans calcul par pixel.
- Extinction progressive : `feu_eteindre(i, secondes)` réduit force, taille et émission.
- Budget : 200 particules en tout, aucun malloc en jeu ; qualité réduite avec plusieurs feux (taux ajusté au nombre de feux à moins de 70 m, moitié au-delà de 35 m ; au-delà de 70 m le feu n'émet plus).
- Intégration : `construire_monde.py` exporte les feux dans `data/<carte>_feux.bin` (FEU1, 38 feux pour Mabila) et ne cuit plus les langues figées (`MAKILA_FEU_STATIQUE=1` les garde). Les colonnes de fumée cuites restent. Chargé à chaque nouvelle partie. Aucun lien avec IA, collisions, caméra, tirs.

## Fichiers modifiés
`src/feu.c`, `src/feu.h` (nouveaux), `src/main.c` (chargement, mise à jour, un appel de dessin, hook -DTEST_FEU), `src/Makefile`, `outils/construire_monde.py`, `data/mabila.mkw` (reconstruit), `data/mabila_feux.bin`.

## Compilation et tests réellement faits (émulateur PPSSPP du serveur)
- Compile sans erreur ni avertissement. Tests (-DTEST_FEU=1) : 3 foyers devant le joueur, le feu du milieu éteint à 8 s (captures feu_3_foyers, feu_extinction) ; 14 foyers serrés (-DTEST_FEU=2) : 60 i/s, budget tenu ; Mabila jouée via mission 2 : les feux se voient au loin sur les toits (mabila_feux_au_loin.png).
- Compteurs Mabila : décor 35k tris / 226 appels, tas 32,9 Mo (les particules de feu ne sont pas dans le compteur de triangles).

## Limites observées
- FPS réel sur PSP ou téléphone NON mesuré ; l'émulateur du serveur n'est pas représentatif.
- La fumée n'est pas triée en profondeur (peu visible avec le ciel couvert). Dans mes captures la fumée animée est discrète à côté des colonnes cuites.
- Vue rapprochée d'un feu de Mabila non vérifiée en capture (le joueur y meurt vite dans le test automatique) ; vue proche vérifiée sur Kivunda avec feux de test.
- Un petit halo vert est apparu sur une capture à 14 foyers sans que j'aie pu l'attribuer.
- L'extinction n'est déclenchée par aucun événement de jeu pour l'instant (API prête).
