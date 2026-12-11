# Soldats peau noire : variantes, animations, réactions (v0.6 → v0.11, nuit du 10 au 11/12)

Code et scripts seulement. Les fichiers lourds (modèles .glb, textures, son .wav, exe Windows, captures) ne passent pas par Git LFS depuis l'environnement de Claude : ils sont dans les fichiers du projet Claude :
- modèles : `modeles_3d/soldats_variantes/modeles_v9/soldat_{complet,pc_leger,android_normal,android_leger}_v9.glb` (+ versions v7, v8 et originaux gardés) ;
- appli de test : `test_personnages/TestPersonnages_MAKILA_Windows_v0.11.zip` et le projet Godot complet `TestPersonnages_MAKILA_projet_v0.11.zip` ;
- captures : `captures/soldats_v9/`, `captures/demo_reactions/v0.11/`, `captures/controle_deformations_v0.11/`.

## Contenu de cette branche
- `GAME/npc/soldat_variante.gd` (nouveau) : 40 variantes déterministes (camouflage, couvre-chef, gilet, sac, ton de peau, taille, carrure, 20 morphes de visage).
- `GAME/npc/soldat.gd`, `GAME/npc/character_animator.gd` : animations arme à deux mains (MoveArme, debout_saut, couche_arme, couche_rampe), 27 animations de guerre (panique, se cacher, pleurer…), correction du déplacement (MOVING_STATES).
- `TESTS/test_personnages/` : scripts de l'appli de test (menu, soldat_main, démo réactions `soldat_demo.gd` + `pnj_reaction.gd` avec navigation Godot, contrôle des déformations `outils/inspect_articulations.gd`, captures auto `outils/demo_shots.gd`). Le projet complet avec ses ressources est dans le zip du projet cité plus haut.
- `TOOLS/blender/soldats_variantes/` : chaîne Blender/Python (peau noire, vêtements, visages, ceinturon, pieds, gilet, animations portées, greffe dans les glb, son de tir synthétisé `son_tir.py`). `export_tout.py` utilise aussi `guerre.py` et `retarget.py` du fil PNJ (`personnages_pnj/scripts/`).

## Contrôle des déformations (v0.11)
Corps rendu en magenta, masque UV des zones couvertes : 4 versions × 4 gabarits extrêmes (0, 9, 30, 40) × 27 animations de guerre (2 instants) + reptation × 13 articulations = 11 648 vues. Aucune peau ne traverse les vêtements ; seuls restent des points au bord du col (peau du cou, normale).

## Démo réactions
12 soldats sur 12 à l'abri 7 s après le tir (navmesh Godot, points en double filtrés, détection de blocage, places de côté si toutes sont prises).

## Crédits
Son de tir synthétisé (CC0) et captures CMU : voir `CREDITS_ASSETS.md` (branche credits-assets).
