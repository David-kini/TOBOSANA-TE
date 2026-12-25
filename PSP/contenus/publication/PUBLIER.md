# Mettre les villes et les missions en ligne depuis un dépôt privé

Décision de dev, 25/12 : les villes restent dans un dépôt **privé**, le jeu y accède avec un jeton. **Rien n'est en ligne pour l'instant.**

Adresse écrite dans le jeu : `https://makila-web.vercel.app/contenus` (une seule, sans secours). `contenus.js` tourne chez Vercel, garde le jeton et renvoie le jeu vers une adresse GitHub valable quelques minutes. Le jeton n'est pas dans le jeu : un jeton copié ou expiré se change dans Vercel, sans refaire le jeu.

À faire par dev : créer le dépôt privé `makila-villes`, un jeton limité à ce dépôt (Contents, lecture seule), et la variable Vercel `VILLES_CLE`. Le jeton ne s'écrit jamais dans une conversation ni dans un dépôt.

Ensuite :
1. `PSP/outils/livrer_leger.sh DOSSIER https://makila-web.vercel.app/contenus` ; pousser `DOSSIER/en_ligne` dans le dépôt privé, dossier `en_ligne/`.
2. Dans makila-web : `api/contenus.js` (fichier à côté de celui-ci) et, dans `vercel.json`, `"rewrites": [{"source": "/contenus/:f", "destination": "/api/contenus?f=:f"}]`. Ne pousser qu'avec l'accord de dev.
3. Contrôler `https://makila-web.vercel.app/contenus/catalog.json`, puis une ville depuis le jeu.
4. Ensuite seulement, livrer le zip léger : avant, il ne contient que Kivunda.

Limites : toute personne qui a le jeu peut toujours copier une ville téléchargée. GitHub accepte 5 000 demandes par heure et par jeton : environ 400 ouvertures complètes du menu par heure.
