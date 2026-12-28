# MAKILA : notes du projet (28/12/2026)

Résumé des notes de travail de Claude, pour qu'une personne ou une autre IA puisse reprendre le projet sans l'espace de travail d'origine. C'est un résumé, pas la copie mot à mot. Les détails techniques complets sont dans les fichiers `PSP/RAPPORT_*.md`, `PS2/RAPPORT_PS2.md` et `PORTABLE/RAPPORT.md` des branches du jeu.

## Le projet

- Jeu de tir narratif « L'EST N'OUBLIE PAS » (MAKILA), sur la guerre à l'est de la RDC. Documents de base : `projet.txt` et `LEST_NOUBLIE_PAS_prompts_developpement.md`. En cas de contradiction, le second fait foi.
- Vrais noms de lieux (Rutshuru, Goma, Pinga, Minova, Walikale), sauf Kivunda, village fictif du territoire de Rutshuru.
- Version la plus avancée : le jeu PSP (vrai programme PSP en C, joué sur téléphone avec PPSSPP). Les versions PC et navigateur d'origine sont en Godot.

## Règles et décisions de dev

- Ne jamais supprimer un personnage ni sa version originale. Une version allégée s'ajoute à côté.
- Ne jamais rien mettre en ligne (site makila-web, zip public) sans lui demander. Pousser sur ce dépôt privé est normal.
- Tous les fichiers du projet doivent aussi être sur ce dépôt privé.
- Livrer le jeu complet en un seul fichier, avec un lien direct, pas seulement une mise à jour.
- Montrer les captures directement dans la discussion. Ne pas lancer un gros chantier sans son ordre. Économiser les tokens, répondre court.
- Télécharger des modèles existants plutôt que d'en générer. Poly Haven (CC0) accepté, 3dassets.dev refusé. Vérifier chaque licence.
- Aucun enfant visé ni touché dans le jeu (choix de Claude, à confirmer). Pas d'enfants parmi les otages (décision de dev).
- Licence privée : réutilisation de ses créations interdite, sans couvrir les ressources de tiers. Code source et villes jamais publics.

## Histoire

- Patrick Mbuyi, Congolais né en 1992, civil en 2012. Il défend Kivunda, puis entre dans l'armée (FARDC) en 2013. Famille : Emmanuel (père), Marie (mère), Jeannette (sœur), une deuxième sœur, un petit frère.
- Compagnons FARDC : Makwala (sergent), Chafu (mitrailleur), Lemba (radio), Lubuaku (éclaireur), Ebembe (infirmier), Zobalazo (recrue), Joel.
- Quatre soldats se sacrifient en 2012 : Kalume, Bahati, Tshibangu, Mwamba. Makwala et Joel survivent et recrutent Patrick.
- Autres personnages : Creole, Djessi, Merdi, Yvon, Eve, Dola, Brunella, Cynthia, Francine. Enfants : Merveille, Junior, Grâce.
- Déroulement : scène du futur (grande bataille sur la prairie au crépuscule, 2013), puis Kivunda en juillet 2012, la fuite, et la fin de la première partie au camp assiégé.
- Phrase-signature : « Leur âge n'est pas celui de la guerre. C'est l'âge de vivre, de rire, d'apprendre et de rêver. »
- À valider par dev : les dialogues et le lingala écrits par IA, le capitaine Ilunga et le soldat Mbayo, le contenu des missions affichées 14 à 18, la fin « Goma tient debout ».
- Récit détaillé : `documents_claude/`.

## Branches de code

| Branche | Contenu |
|---|---|
| `psp-graphismes` | jeu PSP le plus récent (28/12) : réglage faible / normal / élevé, salles Wi-Fi, HUD au choix, nouveaux soldats, toutes les villes. **Repartir d'ici.** |
| `psp-salles-wifi` | mode en ligne sur le même Wi-Fi, jusqu'à 4 équipes de 10 (contenue dans la précédente) |
| `psp-prairie-crepuscule` | prairie d'essai des personnages et des 15 armes |
| `ps2` | version PS2 : clé USB (Open PS2 Loader) et ISO |
| `web-android` | versions navigateur et APK du jeu PSP du 26/12 |
| `menus-android`, `jeu-pc`, `monde-jouable` | jeu PC sous Godot 4.7.2 ; mode d'emploi `LANCER_SUR_PC.md` |
| `version-web` | première version navigateur (Godot) |
| `soldats-variantes`, `personnages-animations`, `armes-telechargement` | personnages, animations, armes |
| `credits-assets` | auteurs et licences des ressources |
| `telecharger-*` | fichiers à télécharger pour essayer le jeu |

Les autres branches `psp-*` sont des étapes plus anciennes.

## Fabriquer le jeu PSP

- Outils : pspdev dans `/opt/pspdev` (`export PSPDEV=/opt/pspdev` et ajouter `bin` au PATH, sinon la compilation échoue). `PSP/outils/installer_outils.sh` installe l'émulateur d'essai. Code dans `PSP/src`, cartes et modèles dans `PSP/data`.
- Cartes : `PSP/outils/construire_monde.py`, avec `MAKILA_ZONE=goma` (ou une autre zone). Module Python `embreex` nécessaire.
- Formats maison : `.mkw` (cartes) et `.mkm` (personnages, véhicules).
- Limites : environ 52 Mo de mémoire, 31 textures par carte, 48 personnages par carte, 60 images par seconde jusqu'à environ 130 000 triangles.
- `data/hud.bin`, `data/soldats.bin`, `data/heros*.bin` et `data/VILLE_loin.bin` doivent être dans le zip.
- Ne pas utiliser `outils/livrer.sh`, qui efface `psp/MAKILA`.
- Tous les joueurs en ligne doivent avoir la même version.

## Site et téléchargements

- Page publique : https://makila-web.vercel.app (dépôt public `makila-web`, uniquement la page et les fichiers du jeu).
- Publier une version : une ligne dans `.github/versions.tsv`, le zip en morceaux dans la branche `morceaux`, puis dev appuie sur « Run workflow » dans l'onglet Actions.
- Villes téléchargeables depuis le jeu : dépôt privé `makila-villes`, lu par le site avec la variable Vercel `VILLE_CLE`. Erreur 502 = jeton expiré, 503 = variable absente.
- Compteur de téléchargements : Supabase, variables Vercel `COMPTEUR_URL` et `COMPTEUR_CLE`.

## Origine des ressources à vérifier avant toute publication

- Licence inconnue : Toyota IST, Honda CB750, maison de village, microbus, certaines voix et musiques.
- Crédit obligatoire (CC BY 4.0) : AK détaillé (Quantek Studio), Scorpion, UAZ (ANDREO12 / farcodev), cabane en bois (iGauravRajput).
- Le fusil Lebel d'Alienor.org (CC BY-NC-ND) est interdit dans le jeu.
- Liste complète : `credits/CREDITS_ASSETS.md`.

## Jamais essayé

- Vraie PSP ; vraie PS2 après la correction de l'image floue ; vrais téléphones en réseau.
- La dernière version PSP (`psp-graphismes`) a seulement tourné dans l'émulateur.
- Versions navigateur, Android et PS2 : pas refaites avec les nouveaux soldats, les villes refaites, les commandes de la prairie et le HUD.

## Demandes en attente

- Essai par dev de la dernière version PSP et du réglage graphique.
- Mode en ligne, seulement sur son ordre : parties par Internet avec code, comptes et niveaux, défense d'une ville à 20 joueurs.
- Ses propres voix : 5 répliques par catégorie, et les cris de Mwamba, Kalume, Bahati et Tshibangu (dossier `outils/sons_libres/mwamba_dev/`).
