# Mettre les villes et les missions en ligne

**Rien n'est en ligne. Demander l'accord de dev avant l'étape 2.**

Adresse écrite dans le jeu : `https://makila-web.vercel.app/contenus`, avec la Release en secours. Vercel ne garde aucun fichier : il renvoie vers la Release GitHub « contenus ». Si l'hébergement change un jour, on change la redirection, pas le jeu.

1. Compiler, puis `PSP/outils/livrer_leger.sh DOSSIER https://makila-web.vercel.app/contenus https://github.com/David-kini/makila-web/releases/download/contenus`.
2. Dans makila-web : pousser `DOSSIER/en_ligne/*` sur une branche sans historique `contenus`, ajouter `.github/workflows/publier-contenus.yml` (fichier à côté de celui-ci), et dans `vercel.json`, liste `redirects` :
   `{"source": "/contenus/:fichier", "destination": "https://github.com/David-kini/makila-web/releases/download/contenus/:fichier", "permanent": false}`
3. dev appuie sur Run workflow (« Publier les villes et les missions »).
4. Contrôler : `https://makila-web.vercel.app/contenus/catalog.json`, puis une ville téléchargée depuis le jeu.
5. **Ensuite seulement**, publier le zip léger `DOSSIER/MAKILA_PSP.zip` : avant l'étape 3, il ne contient que Kivunda (missions 1 à 4).

Les contenus marqués `"essai": true` ne sont pas fabriqués : la tenue FARDC attend la confirmation de sa licence, et dev a demandé de laisser les personnages pour l'instant.
Une fois publié, un fichier ne change plus : une correction porte une nouvelle `version`. Tous les joueurs d'une salle doivent avoir la même version de la ville ; le jeu le vérifie.
