# Lancer le jeu sur son PC (Godot 4.7)

Le projet a été construit avec Godot **4.3** ; il s'importe sans erreur dans **4.7** (vérifié sur une copie, en ligne de commande :
import complet et tests d'entrée/escaliers et de la carte Pinga réussis). Le rendu à l'écran n'a pas été vérifié en 4.7 : à confirmer sur ta machine.

## 1. Récupérer le dépôt
1. Installer Git et **Git LFS** (https://git-lfs.com), puis une fois : `git lfs install`.
2. `git clone --branch polyhaven-arbres https://github.com/David-kini/TOBOSANA-TE.git`
   (c'est la branche où se trouve tout le travail récent : 6 cartes, intérieurs, campagne). Prévoir ~2 Go.
3. Si des textures ou modèles apparaissent vides : `git lfs pull` dans le dossier.

## 2. Ouvrir dans Godot 4.7
1. Lancer Godot 4.7 -> Importer -> choisir `project.godot`.
2. Godot propose de convertir un projet 4.3 : accepter (ou faire d'abord une copie du dossier).
3. Le premier import est long (plusieurs minutes, ~700 Mo de cache). Laisser finir.

## 3. Jouer une carte (le plus simple)
Ouvrir une scène dans `SCENES/` puis **F6** (lancer la scène actuelle) :
- `kivunda_walk.tscn` : village de Kivunda + cité de Rutshuru
- `mabila_walk.tscn` : forêts de Walikale (Buleusa)
- `camps_goma_walk.tscn` : camps à l'ouest de Goma
- `goma_walk.tscn` : Goma
- `pinga_walk.tscn` : Hauteurs de Pinga
- `sud_kivu_walk.tscn` : rive du lac, Minova

Touches : ZQSD/WASD marcher, Maj courir, Espace sauter, souris regarder, C s'accroupir, **F1 profil PC_LIGHT / PC_ULTRA**,
F9 mission terminée (passe à la carte suivante de la campagne), Échap libère la souris.
Par défaut c'est **PC_LIGHT**. Rester dessus sur un PC modeste.

## 4. Enchaîner les cartes (campagne)
Menu Débogage -> Personnaliser les instances d'exécution -> arguments de lancement : `--campagne`, puis F5.
(`--continuer` reprend la sauvegarde.)

## 5. Si ça ne s'affiche pas (vieux processeur graphique Intel)
Le projet utilise le moteur de rendu **Forward+** (Vulkan). Sur un Intel de 4e génération (HD 4400/4600),
Vulkan est limité ou absent. Essayer dans l'éditeur le sélecteur de rendu en haut à droite -> **Compatibilité**
(OpenGL) ; moins de fonctions (ombres, brouillard volumétrique, occlusion ambiante), mais plus de chances d'afficher.
Attendre des images lentes : Goma fait ~10 M de triangles en PC_ULTRA. L'allègement est prévu plus tard.

## 6. Chargement et déchargement
- Terrain et forêt : cellules de 128 m chargées autour du joueur et déchargées derrière lui (mesuré sur Goma :
  ~90 cellules en PC_LIGHT, ~170 en PC_ULTRA, constantes pendant la traversée ; `TESTS/streaming_zone_test.gd`).
- Bâtiments, véhicules, clôtures : construits **en une fois à l'ouverture de la carte** (10 à 17 s), pas déchargés ensuite.
  Seuls les intérieurs des bâtiments visitables ne sont dessinés qu'à moins de 40 m.
- Entre deux cartes : écran de transition, la carte suivante se charge en arrière-plan.
