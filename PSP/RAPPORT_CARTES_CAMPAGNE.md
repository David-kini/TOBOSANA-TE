# MAKILA PSP — Cartes 3 à 6 de la campagne

## Ce qui est ajouté
Les quatre zones qui manquaient sur la PSP, à côté de Kivunda et Mabila (rien supprimé) :
| Mission | Carte | Bâtiments | Triangles | Fichier |
|---|---|---|---|---|
| 3 | Camps de déplacés à l'ouest de Goma | 223 abris/tentes (sur 1167 dans la fenêtre) | 140k | data/camps.mkw 10 Mo |
| 4 | Goma sous tension | 149 | 235k | data/goma.mkw 17 Mo |
| 5 | Hauteurs de Pinga | 50 cases | 220k | data/pinga.mkw 16 Mo |
| 6 | Rive du lac (Minova) | 43 | 223k | data/sud_kivu.mkw 16 Mo |
Chaque carte est une fenêtre de 320 m du plan du jeu PC (terrain exporté de Godot, tests/psp_export.gd), éclaircie pour le budget PSP (`outils/plan_zone.py ZONE`), puis construite par `construire_monde.py` (MAKILA_ZONE=<zone>). Nouveau modèle d'abri en bâche (`tente_makila`) pour les camps. Départ, 12-13 M23 et 10-14 habitants placés par moi (choix de conception à valider).

## Campagne
Six missions enchaînées : la victoire propose la mission suivante (testé 3 → 4), chacune avec son objectif, son texte d'introduction, sa brume. Les missions 2 à 6 gardent la règle des habitants (3 touchés = échec). Pas de réplique vocale de victoire pour les missions 3 à 6 (non enregistrées). Les sauvegardes acceptent les missions 1 à 6. Une mission n'est proposée que si sa carte est dans le dossier data.

## Tests (émulateur PPSSPP du serveur)
Chaque carte lancée via `-DTEST_MISSION=n` : départ, marche, 12-13 M23 présents, HUD. Compteurs (START/SELECT/START) : Goma 27k tris / 208 appels, tas 35 Mo ; Pinga 40k / 292 appels, tas 34 Mo ; 60 i/s partout sur l'émulateur du serveur. FPS réel sur PSP ou téléphone NON mesuré.

## Limites
- Même sol rouge (latérite) et mêmes textures partout : les zones se distinguent surtout par les bâtiments et la brume.
- Le lac de la zone 6 n'est pas visible depuis le départ ; pas d'eau modélisée.
- Les camps : tentes en grille éclaircie (223 sur 1167), pas de personnages de déplacés dédiés (habitants génériques).
- Équilibrage non testé en jeu complet (nombre d'ennemis, seuils de points de contrôle 4/8/12).
- Zip : 63 Mo.
