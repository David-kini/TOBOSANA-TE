# Réglage « Graphismes » : faible, normal, élevé (28 décembre 2026)

Demande de dev : un réglage pour alléger le jeu sur les téléphones moins performants. Branche `psp-graphismes`, partie de `psp-salles-wifi` (e35be46).

- OPTIONS (menu principal ou pause), ligne « Graphismes », gauche et droite. Le choix agit aussitôt et reste dans OPTIONS.BIN (15e octet ; les fichiers plus courts donnent « normal »).
- **Normal** : l'image d'avant ce réglage, inchangée. C'est le réglage de départ.
- **Faible** : 30 images par seconde régulières, décor affiché jusqu'à 170 m, petits objets coupés plus tôt, personnages simplifiés plus tôt, ombre des personnages réduite aux pieds, moitié moins d'habitants, herbe lointaine éclaircie, pas de lueur du soir ni de braises sur la prairie, moitié moins de fumée et de pluie.
- **Élevé** : détails et personnages complets de plus loin, plus d'habitants, herbe plus dense.
- Les règles ne changent pas : ennemis, balles et portées sont les mêmes (l'arme qui porte le plus loin va à 170 m). Protocole des salles inchangé.
- Tous les nombres sont dans `src/graphismes.c`. S'ajoute à l'allègement des salles de plus de 10 joueurs (`li_allege`).
- Pourquoi un choix du joueur : dans PPSSPP, l'horloge du jeu ralentit avec le téléphone, donc les réglages automatiques ne voient pas un téléphone lent.

## Mesures (émulateur seulement)
Temps de calcul de l'ordinateur pour la même scène, chargement compris, faible puis normal : mission 1 (30 s) 32 s et 89 s ; Goma (24 s) 23 s et 59 s ; bataille d'ouverture (24 s) 34 s et 79 s.
Vu en images : missions 1, 11, 19 (faible et normal), 15 (faible), 1 (élevé), duel en ligne (faible).

## Pas essayé
Téléphone, vraie PSP, salle de plus de 2 joueurs avec « faible », versions web, APK et PS2 (pas refaites).
