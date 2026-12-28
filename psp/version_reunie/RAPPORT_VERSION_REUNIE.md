# Version réunie du jeu PSP (24/12)

Une seule version à essayer, branche `psp-reunie`. Elle réunit `psp-ville-guerre` (ville en guerre, difficulté, boutons), les M23 à la machette dans leur dernier état, et `psp-telechargement` (téléchargement de missions). Pas fusionnée dans `psp`, rien sur le site. Détails : `RAPPORT_VILLE_GUERRE.md`, `RAPPORT_M23_MACHETTE.md`, `RAPPORT_TELECHARGEMENT.md`.

## Corrigé depuis les versions séparées
- **Plage de la mission 13** : le processeur passait 17 ms par image à calculer les os des personnages et les vagues. Chaque os n'est plus calculé qu'une fois par personnage (`os_fait`, `src/perso.c`) et les vagues utilisent une table. 7 à 10 ms maintenant, 60 images par seconde, décor inchangé.
- **Mémoire** : les anciens modèles d'habitants, jamais dessinés, restaient chargés. Rendus au démarrage (`modele_alleger`) ; les fichiers sont gardés. À Kivunda, environ 4,7 Mo libres au lieu de 1,3.
- **Missions téléchargées** : la table des villes n'avait pas de ligne pour elles (lecture hors limites). Ligne ajoutée.
- **Menu principal** : au retour d'une mission téléchargée, le curseur allait sur « Continuer » même sans sauvegarde.
- **Écran de fin** : les habitants secourus et le message de téléchargement ne se chevauchent plus.

## Essais
Émulateur PPSSPP, pilote automatique, Patrick invulnérable, vitesse x 3.
- Les 13 missions vont jusqu'à leur fin. En une seule partie : 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13. En deux fois : 7 et 8, coupées par la limite de temps de l'essai pendant leur dernière scène, puis reprises à leur dernier point de contrôle et finies.
- Images par seconde : 60 presque partout. Seules baisses mesurées : 43 et 49 pendant quelques secondes de la mission 3 (la plus chargée en personnages proches). Mémoire occupée la plus haute : 47 946 Ko sur environ 52 640.
- Téléchargement, depuis un serveur local : catalogue, téléchargement, installation, partie, arrêt du jeu en pleine mission, reprise au point de contrôle, fin, retour au menu. Avec une campagne en cours à la mission 1, « Continuer » la reprend au même point ensuite.
- La correction du curseur date d'après le lancement des parties ci-dessus ; elle ne touche que le menu et a été vérifiée à part.

## À savoir
- Le menu de téléchargement ne montre aucune mission tant que `data/contenus.cfg` n'a pas d'adresse : l'hébergement reste à choisir par dev.

## Non vérifié
- Vrai téléphone et vraie PSP (fluidité, mémoire, Wi-Fi). Équilibre facile / normal / difficile avec un vrai joueur. Sons à l'oreille.
