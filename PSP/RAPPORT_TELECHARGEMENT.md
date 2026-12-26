# Téléchargement de missions et de contenus depuis le jeu (24/12/2026)

Branche `psp-telechargement`. Rien n'est en ligne : `data/contenus.cfg` n'a pas encore d'adresse, le menu répond donc « Aucun serveur de contenus n'est configuré ».
Formats et publication : `contenus/LISEZMOI.md`.

## Fonctionnement
Menu principal, **TÉLÉCHARGER DU CONTENU** : 6 catégories et « Mes téléchargements ». Chaque fiche donne image, description, taille restante, version, état, dépendances et compatibilité.
Un téléchargement suit toujours le même ordre : manifeste, place libre, fichiers manquants, empreinte SHA-256 de chacun, rangement, puis la liste des contenus installés, écrite en dernier et d'un seul coup. Avant cette dernière écriture, rien n'est considéré comme installé.

Sur la carte mémoire, à côté du jeu : `telech/` (`objets/` = fichiers rangés par empreinte, `manifestes/`, `temp/`, `images/`, `installes.json`). Le dossier `data/` du jeu n'est jamais modifié.
Une mission téléchargée a sa propre sauvegarde (`DL_xxxxxxxx.BIN`) ; `DATA.BIN` n'est pas touché.

## Fichiers créés (PSP/)
- `src/reseau.c`, `reseau.h`, `racines_ca.h` : Wi-Fi, HTTPS avec contrôle du certificat, reprise
- `src/contenu.c`, `contenu.h` : catalogue, téléchargement, installation, mises à jour, suppression
- `src/mission_dl.c` : lecture et déroulement d'une mission téléchargée, avec le moteur de missions existant
- `src/menu_contenu.c` : les écrans
- `data/contenus.cfg` : adresse du serveur
- `contenus/` : guide et 5 exemples ; `outils/contenus.py`, `outils/repeindre_mkm.py`, `outils/essais_reseau/`

## Fichiers modifiés
`main.c` (menu, liste des niveaux, écran de fin, réserve de mémoire), `campagne.c/.h` (emplacement de sauvegarde), `kivunda2012.c` (aiguillage), `climat.c/.h`, `perso.c` (modèle remplacé), `hud.c/.h` (vignette), `Makefile`, patch de PPSSPP pour les essais. Combat, commandes, caméra et chargeurs de cartes : inchangés.

## Essais dans PPSSPP (serveur local)
| Essai | Résultat |
|---|---|
| Jeu sans Internet (Wi-Fi coupé) | réussi, message clair, menu et missions accessibles |
| Catalogue accessible / serveur absent | réussi / message, retour normal |
| Serveur de secours | réussi |
| Téléchargement complet puis installation | réussi |
| Coupure en route | réussi, reprise seule à l'octet près |
| Jeu fermé en route, puis relancé | réussi, « Téléchargement interrompu », puis reprise |
| Pause, annulation avec effacement | réussi |
| Serveur sans reprise (Range) | réussi, ce fichier seul recommence |
| Espace insuffisant | réussi, refusé avant de commencer |
| Fichier abîmé à l'arrivée | réussi, un nouvel essai, puis refus ; rien n'est installé |
| Fichier abîmé plus tard sur la carte | réussi, « Endommagé », puis Réparer |
| Mission incompatible / dépendance manquante | réussi, refusées avec la raison |
| Mise à jour (seul le fichier changé est pris) et retour en arrière | réussi |
| Suppression, refusée si le contenu sert encore à une mission | réussi |
| Les 2 missions téléchargées jouées jusqu'au bout (pilote automatique, joueur invulnérable) | réussi |
| Reprise au point de contrôle après redémarrage | réussi |
| Ancienne sauvegarde (13 missions finies) | identique à l'octet près |
| Les 13 missions du jeu | démarrent toutes ; pas rejouées en entier |
| HTTPS : bon certificat / mauvais nom / autorité inconnue | accepté / refusé / refusé |
| Tenue FARDC et 4x4 téléchargés | visibles en jeu ; coupés seuls si un lancement échoue |

Mémoire (tas utilisé) : 39 472 Ko dans la mission téléchargée ; 50 258 Ko dans les missions de Kivunda, les plus lourdes, sur environ 52 700 Ko (calcul). 2 Mo restent hors du tas pour le réseau et les fils, contre 1 Mo avant. Les prochains ajouts au jeu de base (habitants, modèles) doivent tenir compte de cette marge d'environ 2,4 Mo.

## Pas vérifié
- **Aucune vraie PSP.** Le Wi-Fi, la mémoire que prennent ses modules et la durée de la connexion sécurisée restent à essayer. PPSSPP ne simule ni l'un ni l'autre, et ses débits ne disent rien de ceux d'une PSP.
- D'après les caractéristiques connues de la console, une PSP gère le WEP et le WPA, pas le WPA2 : il faudra sans doute régler la box ou un partage de connexion en WPA. À vérifier sur l'appareil.
- Vercel et GitHub eux-mêmes : essais faits sur un serveur local, avec un certificat d'essai.
- PSP-1000 : déjà exclue par la mémoire du jeu de base.
- Difficulté des deux missions avec un vrai joueur.

## À valider par dev
Textes des deux missions et du menu, lingala compris (écrits par Claude) ; licence du modèle de soldat FARDC avant toute publication du pack « tenue de saison sèche ».

## Autocritique : corrigé pendant les essais
Rangement qui échouait à l'installation ; « Téléchargement interrompu » affiché alors que rien n'était reçu ; « Mission suivante » qui relançait la mission finie ; fichier manquant non vu au redémarrage ; texte du menu principal qui se superposait ; messages d'erreur trop vagues.
Reste améliorable : la relecture d'une carte entière (« Vérifier ») fige l'image quelques secondes ; le texte « Libre » dépend de ce que la carte annonce.

# Suite du 25/12 : villes téléchargeables (branche psp-villes-telechargees)
Demande de dev : télécharger les villes pour alléger le zip ; laisser les personnages.

- Zip : 65,5 Mo au lieu de 104,7. Dedans : Kivunda (missions 1 à 4), tous les personnages, les sons.
- 8 cartes à télécharger, compressées : Goma 4,4 Mo, Mabila 5,7, la route de la fuite 6,6, Pinga 6,4, camps 5,2, Mabila en ruines 5,6, rive du lac 4,6, quartier au couchant 2,2.
- Défaut trouvé et corrigé : l'adresse signée renvoyée par une Release GitHub (929 caractères) dépassait la place prévue (512). Aucun téléchargement depuis une Release n'aurait marché.
- Protocole des salles : version 4 (l'annonce porte l'empreinte de la carte). Version du jeu : 1.9. Tous les téléphones doivent avoir cette version.

| Essai (PPSSPP) | Résultat |
|---|---|
| Niveau dont la ville manque : proposition, téléchargement, jeu | réussi (missions 11 et 13) |
| Coupure à 85 %, reprise après redémarrage, décompression | réussi |
| Fichier compressé abîmé | réussi, refusé, rien n'est installé |
| Jeu complet (villes dans data/) | réussi, « Déjà dans le jeu » |
| Missions 5 à 13 sur cartes téléchargées | démarrent toutes ; pas rejouées en entier (cartes identiques à l'octet près) |
| Deux joueurs, le second sans Goma : téléchargement, retour, entrée dans le duel | réussi |
| Villes de versions différentes | réussi, entrée refusée avec un message |
| Vrais serveurs : fin du zip public (4,4 Mo) lue par le code du jeu, Vercel puis GitHub, avec reprise | réussi, identique |
| Règles d'une salle (essai_salle.c) | tout est bon |

Pas vérifié : vraie PSP ; défense à plusieurs avec une ville téléchargée pendant la partie d'un autre ; téléphones.

## 26/12 : « Écriture impossible sur la carte mémoire » sur le téléphone de dev
- Le jeu n'essayait d'écrire que dans `telech/`, à côté de lui. Sur le téléphone de dev, ce test d'écriture échoue dès l'ouverture du menu (capture). Cause la plus probable, pas confirmée : le dossier du jeu, copié par une autre application, est interdit d'écriture à PPSSPP.
- Reproduit à l'identique dans PPSSPP (dossier du jeu en lecture seule, émulateur sans droits root).
- Correction (`contenu.c`) : si ce dossier refuse l'écriture ou le renommage, le jeu essaie `ms0:/PSP/GAME/MAKILA/telech`, puis `ms0:/PSP/SAVEDATA/MAKILA00000/telech` (à côté des sauvegardes), et enfin son dossier `umd0:/` s'il est lancé hors de la carte mémoire. Au démarrage, il reprend le dossier où des contenus sont installés. Il ne change jamais de dossier quand des contenus y sont déjà installés.
- Essayé : dossier interdit (Goma installée, redémarrage, mission 11), dossier normal (Goma gardée, Mabila ajoutée), jeu lancé hors de la carte mémoire. Pas essayé : téléphone.

## 26/12 : menu de téléchargement figé et musique qui grésille sur le téléphone de dev
- Cause la plus probable (mesurée dans un émulateur ralenti, pas sur le téléphone) : dans PPSSPP, chaque recherche d'adresse Internet et chaque accès au dossier du jeu arrête tout l'émulateur, musique comprise. Le menu refaisait deux recherches et deux connexions sécurisées pour chaque fichier, et de nombreux accès à la suite.
- Corrections : adresses gardées en mémoire, deux connexions gardées ouvertes (`reseau.c`) ; pause entre deux accès aux fichiers et repos après chaque calcul ; test du dossier une seule fois ; place libre et vignettes suivies par le fil de téléchargement (`contenu.c`) ; petit écran de chargement (`menu_contenu.c`) ; musique mise en pause en fondu pendant la première connexion (`son.c`).
- Mesure (accès fichiers +6 ms, recherche d'adresse +400 ms, ouverture du menu puis Goma) : arrêts de plus de 100 ms, de 12,6 s au total à 0,8 s ; il en reste 2, pendant l'écran de chargement, musique éteinte.
- Essayé aussi : coupure et reprise, fichier abîmé, redirections, Wi-Fi coupé, partie à Goma après le menu. Son pas écouté ; téléphone pas essayé.
