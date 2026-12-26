# Mettre les villes et les missions en ligne depuis un dépôt privé

Décision de dev, 25/12 : les villes restent dans un dépôt **privé**, le jeu y accède avec un jeton. **En service depuis le 25/12** (accord de dev : aucune ville sur la page du site, seulement cette adresse pour le jeu ; makila-web 4a43624). Essayé avec le vrai jeton : 37 fichiers identiques, reprise partielle, Goma installée depuis le jeu dans PPSSPP.

Adresse écrite dans le jeu : `https://makila-web.vercel.app/contenus` (une seule, sans secours). `contenus.js` tourne chez Vercel, garde le jeton et renvoie le jeu vers une adresse GitHub valable quelques minutes. Le jeton n'est pas dans le jeu : un jeton copié ou expiré se change dans Vercel, sans refaire le jeu.

Fait par dev : le dépôt privé `makila-villes`, un jeton limité à ce dépôt (Contents, lecture seule), et la variable Vercel `VILLE_CLE`. Le jeton ne s'écrit jamais dans une conversation ni dans un dépôt.

Pour une nouvelle version des villes (l'étape 2 est déjà faite) :
1. `PSP/outils/livrer_leger.sh DOSSIER https://makila-web.vercel.app/contenus` ; pousser `DOSSIER/en_ligne` dans le dépôt privé, dossier `en_ligne/`.
2. Dans makila-web : `api/contenus.js` (fichier à côté de celui-ci) et, dans `vercel.json`, `"rewrites": [{"source": "/contenus/:f", "destination": "/api/contenus?f=:f"}]`. Ne pousser qu'avec l'accord de dev.
3. Contrôler `https://makila-web.vercel.app/contenus/catalog.json`, puis une ville depuis le jeu.
4. Ensuite seulement, livrer le zip léger : avant, il ne contient que Kivunda.

Limites : toute personne qui a le jeu peut toujours copier une ville téléchargée. GitHub accepte 5 000 demandes par heure et par jeton : environ 400 ouvertures complètes du menu par heure.

## Les deux versions du jeu (dev, 26/12)
`livrer_leger.sh` fabrique toujours les deux avec le même EBOOT : `MAKILA_PSP.zip` (légère, 65 Mo, Kivunda seulement) et `MAKILA_PSP_complet.zip` (112 Mo, toutes les villes et tous les contenus en ligne). Les deux téléchargent les nouveautés et peuvent jouer ensemble. Dans la complète, les contenus qui ne sont pas des villes de `data/` sont dans `data/livre/` : lecture seule, une version plus récente téléchargée passe devant, une mission de l'histoire reste verrouillée jusqu'à son tour.
La complète dépasse 100 Mio : elle ne peut pas aller dans un dépôt GitHub.
