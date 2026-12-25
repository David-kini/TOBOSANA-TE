# Contenus téléchargeables de MAKILA PSP : formats et publication

Le jeu de base n'est installé qu'une fois. Une mission, une carte ou un modèle ajouté ici est proposé par le menu
**TÉLÉCHARGER DU CONTENU**, sans refaire ni renvoyer le jeu.

## Publier une nouvelle mission, pas à pas
1. Créer un dossier dans `PSP/contenus/sources/missions/`, par exemple `mission_015/` (copier `mission_014/`).
2. Écrire `mission.dat` (la mission) et `contenu.json` (sa fiche), ajouter `vignette.png` (image large, deux fois plus large que haute).
3. Contrôler : `python3 PSP/outils/contenus.py verifier`. L'outil dit la ligne fausse et pourquoi.
4. Fabriquer : `python3 PSP/outils/contenus.py construire DOSSIER_EN_LIGNE`.
5. Mettre `DOSSIER_EN_LIGNE` en ligne (pas à pas : `publication/PUBLIER.md`). **`catalog.json` part en dernier** : il ne doit jamais annoncer un fichier qui n'est pas encore là.

Le joueur voit la mission à la prochaine ouverture du menu.

- **Corriger un contenu** : changer le fichier et augmenter `version` (1.0 devient 1.1). L'outil refuse de modifier une version déjà publiée. Seuls les fichiers changés seront téléchargés.
- **Retirer un contenu** : `"actif": false`, avec une `raison` si on veut. Il n'est plus proposé ; ceux qui l'ont peuvent encore y jouer.
- **Ne jamais supprimer** les anciens dossiers de version tant que des joueurs peuvent être en train de les télécharger.

## Adresse du serveur
Un seul endroit : `PSP/data/contenus.cfg`.
```
serveur=https://makila-web.vercel.app/contenus
serveur=https://github.com/David-kini/makila-web/releases/download/contenus
```
La seconde ligne, facultative, prend le relais si la première ne répond pas. Seul `https://` est accepté.
Si l'hébergeur change d'autorité de certification, ajouter sa racine dans `src/racines_ca.h`.

## Dossier en ligne
Tout est à plat, car une Release GitHub n'a pas de dossiers :
```
catalog.json                       la liste
ID-VERSION-manifest.json           le détail d'un contenu
ID-VERSION-vignette.bin
ID-VERSION-NOM  ou  ID-VERSION-NOM.z      un fichier ; « .z » : compressé (zlib), décompressé par le jeu
```
Des fichiers simples : aucun programme ni base de données côté serveur. Le jeu suit les redirections (4 au plus, https seulement).

## Villes du jeu
Une carte dont l'`id` est `ville_X` apporte `X.mkw`, et au besoin `X_feux.bin` et `X_voies.bin`. Une fois installée, elle remplace `data/X.mkw` partout dans le jeu : campagne, duel, promenade, défense.
- Ville livrée avec le jeu : le menu dit « Déjà dans le jeu ». Version en ligne différente : « Mise à jour disponible ».
- Ville absente : le jeu propose de la télécharger là où on en a besoin, puis reprend au même endroit.
- `outils/livrer_leger.sh` fabrique le jeu sans ces villes. Kivunda n'est pas un contenu : le jeu en a toujours besoin.
- `data/catalogue_depart.json` : copie du catalogue livrée avec le jeu, pour connaître les tailles avant la première connexion.
- En ligne, l'annonce d'une salle porte une empreinte de la carte : on ne peut pas entrer avec une autre version de la ville.

## contenu.json
| Champ | Rôle |
|---|---|
| `id` | minuscules, chiffres, `_`, 31 caractères au plus. Ne change jamais. |
| `type` | `mission`, `carte`, `personnage`, `vehicule`, `arme`, `ressource` |
| `version`, `jeu_min` | version du contenu ; version du jeu nécessaire |
| `ordre` | place dans la liste. Mission : 14, 15... = suite de l'histoire ; 100 et plus = hors histoire |
| `nom`, `description`, `raison` | `{"fr": "...", "ln": "..."}`. Sans lingala, le français s'affiche. |
| `acces` | `gratuit`, `progression` ou `supplement` |
| `condition` | `{"missions": 13}` : mission 13 du jeu terminée ; `{"terminer": "mission_014"}` : mission téléchargée terminée |
| `dependances` | `[{"id": "carte_quartier_est", "min": "1.0"}]`, 4 au plus, téléchargées toutes seules |
| `fichiers` | `[{"nom": "...", "source": "chemin"}]`, 24 au plus ; sans `source`, le fichier est à côté |
| `entree` | mission : le fichier `mission.dat` |
| `remplace` | modèle du jeu remplacé quand le joueur l'active : `[{"base": "data/jeep_fardc.mkm", "fichier": "jeep_fardc.mkm"}]` |
| `essai` | `true` : contrôlé, mais pas fabriqué (pas prêt à être publié) sauf avec `--essais` |
| `licences` | obligatoire : d'où vient chaque élément |

Tailles et empreintes SHA-256 sont calculées par l'outil. Deux contenus qui partagent un fichier ne le font télécharger qu'une fois.

## mission.dat
Un texte lu ligne par ligne, jamais du code. Un mot inconnu ou une valeur hors limites : la mission est refusée.
Coordonnées en mètres, de -160 à 160 ; angles en radians. Textes : `français | lingala`.
```
MAKILA-MISSION 1
carte quartier_est.mkw            carte (dans le contenu ou une dépendance)
climat couvert                    beau couvert mabila foret plaine ruines apres_pluie goma collines lac
feux nom.bin                      facultatif : feux de la carte
lieu QUARTIER EST
titre La route de l'Est | Nzela ya Este
fin Les familles sont sorties | Mabota babimi
depart 58 8 -1.57                 x z angle
arme 30 180 3                     balles, réserve, grenades
perdus_max 3                      habitants perdus avant l'échec
allie 60 11 suivre Sgt Makwala    suivre ou garde ; 6 au plus
civil femme -36 36 suivre4 Maman Zawadi
                                  homme femme garcon vendeuse fillette ; abri, debout, suivre, suivreN (à partir de l'étape N) ; 14 au plus

etape atteindre 28 6 9            x z rayon
etape eliminer                    tous les M23 de l'étape
etape tenir 45                    secondes
etape escorter 60 7 9             x z rayon, avec les habitants qui suivent
```
Sous chaque étape (12 au plus) :
```
objectif Texte court | Lingala
dit Joel : Réplique | Lingala     6 au plus par étape
m23 4 12 [alerte] [machette]      un combattant
vague 6 3 -6 40                   après 6 s, 3 combattants en x z
```
Voix facultatives : `fr_00.raw`, `ln_00.raw`... (s16 mono 22050 Hz), numérotées dans l'ordre des textes `objectif` et `dit`.
Un point de contrôle est enregistré à chaque nouvelle étape.

## Limites
Carte `.mkw` : 22 Mo au plus. Modèle de remplacement : même squelette et mêmes animations que l'original, 1,3 fois sa taille au plus. 48 contenus au catalogue.
Une « arme » ou un « véhicule » téléchargé remplace un modèle existant : ajouter une arme avec un comportement nouveau demande une nouvelle version du jeu.

## Essayer sans rien mettre en ligne
`outils/essais_reseau/serveur.py DOSSIER 8123` puis un EBOOT compilé avec `make DEFS="-DTEST_HTTP"`. Le jeu livré, lui, refuse `http://`.
