# Personnages non joueurs de MAKILA (10/12)

23 personnages faits à partir du corps Human ZBuilder (peau africaine h-afro, morphes Femme / Jeune / Âgé / Fort / Maigre / Afro + traits du visage). Tous ont le même squelette de 52 os que le soldat (noms Godot), donc les mêmes animations.

## Liste
- **Les 10 personnages importants** : Eve, Creole, Djessi, Merdi, Yvon, Dola, Brunella, Joel, Cynthia, Francine
- **Famille de Patrick** : Emmanuel, Marie, Jeannette, 2e sœur, petit frère (prénoms à choisir pour ces deux derniers)
- **Civils** : médecin, avocat, garçon, fille (uniforme scolaire bleu et blanc), homme, femme, grand-père, grand-mère

## Dossiers
- `modeles_jeu/` : pour chaque personnage, `nom_complet.glb` (~85 000 à 125 000 triangles) et `nom_leger.glb` (~16 000 triangles, textures en 1024). Le léger est celui à utiliser sur le PC modeste.
- `originaux_blender/` : la scène d'origine de chaque personnage (corps entier intact, vêtements séparés, squelette). Rien n'a été supprimé.
- `captures/` : planches de rendu Blender (face, trois-quarts, dos, visage) et captures prises dans Godot.
- `galerie_windows/GaleriePNJ_MAKILA_Windows.zip` : appli de test. Glisser = tourner autour, molette = zoom, ← → = personnage, Espace = animation, M = modèle léger ou complet.
- `scripts/` : tout le code (npc.py = corps et vêtements, characters.py = la fiche de chaque personnage, anims_civils.py, export_npc.py). Pour changer une tenue, on modifie characters.py et on relance.

## Animations dans chaque .glb
Attente, Marche, Course, Abri (accroupi, mains sur la tête), Touché. Pour Brunella et Joel, il y a aussi les animations du soldat (Soldat_Idle, Soldat_Walk, Soldat_Run, Soldat_CrouchIdle, Soldat_CrouchWalk, Soldat_WeaponRest, Soldat_CinematicAim).
Les jambes viennent des animations du soldat. Les bras sont refaits pour les civils (bras le long du corps, balancés pendant la marche).

## Pose de base
Pose en A, avec les bras écartés à environ 45° du corps, comme tu l'as demandé : aucun bras ne touche le torse, ce qui limite les déformations pendant les animations.

## Autocritique (limites connues)
- Tous les visages viennent de la même tête de base. Les morphes les varient, mais des personnages proches se ressemblent encore.
- Les vêtements sont des « coques » prises sur le corps : ils restent assez près du corps. On voit encore un peu la poitrine et les muscles à travers les hauts moulants.
- La Course et l'Abri gardent la posture du soldat (buste penché).
- Les cheveux sont simples (ras, court, chignon, afro, dégarni) et il n'y a pas encore de tresses.
- Il manque les accessoires tenus en main : canne, porte-documents, trousse médicale, radio de Merdi.
- Il n'y a pas d'animation du visage (bouche pour les dialogues).
