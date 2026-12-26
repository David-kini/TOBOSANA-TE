# MAKILA dans le navigateur et sur Android (26/12)

Branche privée `web-android`, partie de `psp-deux-versions` 57d205b. Rien n'est en ligne.

## Ce que c'est
Le code du jeu PSP (`PSP/src`) compilé en WebAssembly. `PORTABLE/src/gu_gl.c` refait les fonctions graphiques de la PSP sur WebGL 2 : mêmes modèles, mêmes textures, mêmes ombres, à la définition de l'écran.
L'APK contient les mêmes fichiers et les affiche dans la vue web d'Android (WebView). Ce n'est ni un émulateur PSP, ni un moteur écrit pour Android : la fluidité dépend aussi de la version d'Android System WebView.

## Contenu
Missions 1 à 13, mission 14, patrouille du quartier est, quartier d'essai, options, français et lingala, sauvegardes.
Jeu à plusieurs sur le même Wi-Fi : APK seulement, un navigateur ne peut pas ouvrir de salle. Le téléchargement de contenu n'est pas repris : tout est déjà dedans.

## Changé par rapport à la PSP
- Vue élargie sur les téléphones longs, police redessinée, commandes clavier et souris, tactiles et manette.
- Options « Vitesse du regard » et « Image » (la définition baisse seule si l'appareil ne suit pas).
- Correction commune avec la PSP : un habitant coincé derrière un mur pouvait empêcher la mission 14 de finir. Il rejoint la file après 12 s (`k_perdu`, kivunda2012.c). À reprendre dans la version PSP.

## Fabriquer
1. `construire.sh SORTIE` (Emscripten).
2. `outils/donnees.py MAKILA/data SORTIE/donnees`. `outils/laisses.txt` : 41 anciens modèles de repli, gardés dans le dépôt, pas envoyés.
3. `android/construire_apk.sh SORTIE MAKILA.apk makila.p12` (augmenter NUMERO à chaque version). La clé n'est pas dans le dépôt.
4. `pc/` : lanceur Windows.

## Essayé
- Chrome sans écran, rendu logiciel : missions 1 à 14 et patrouille au pilote automatique, Patrick invulnérable ; menus, clavier, doigts, conduite, son (niveau mesuré), sauvegarde après rechargement.
- Duel entre deux pages avec un réseau simulé ; classe Java `Reseau` essayée sur une vraie prise UDP (JVM).
- Code Android compilé aussi contre la bibliothèque d'Android 14 ; signatures v2 et v3 vérifiées. Serveur du lanceur essayé avec PowerShell 7 sous Linux.

- Émulateur Android 11 (WebView 83, sans accélération, donc très lent) : installation, chargement, menus au doigt, introduction, mission 1 affichée. Cet essai a montré que l'ancienne WebView refusait `??=`, `inset` et `:is()` : corrigé (esbuild pour Chrome 80, CSS réécrit).

## Pas essayé
Un vrai téléphone, un vrai PC Windows, Firefox et Safari, une manette, la fluidité réelle, les sons à l'oreille, une partie entre deux vrais téléphones, l'équipe et la défense de Goma.
