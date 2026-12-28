# Intégration des packs 01, 02 et 03 : Kivunda et route de la fuite

Les maisons, la végétation et les sols des trois packs sont dans la vraie carte de Kivunda (missions 1 à 4). La route de la fuite et le camp (missions 8 et 10) reçoivent la végétation et les pistes. Même village : mêmes rues, mêmes emplacements, même jeu. Branche `psp-integration-kivunda`, rien sur le site.

## Ce qui est où
| | Kivunda | Route de la fuite et camp |
| --- | --- | --- |
| Maisons | 80 remplacées à la même place, dans l'ancienne emprise | aucune : tentes et abris gardés |
| Gardés tels quels | église, école, boutiques, maisons à étage, maisons peintes, cases rondes, pisé, château d'eau | tout le camp |
| Végétation | mêmes arbres aux mêmes pieds, plus bananeraies, potagers, maïs, haies, herbes | mêmes arbres, herbes et buissons |
| Sols | route boueuse avec traces de pneus, chemins jusqu'aux portes, boue, flaques | trois pistes visibles là où la mission 8 fait déjà marcher les familles et rouler les véhicules |

- Maison abandonnée, détruite et brûlée : on entre dans la détruite (F) et la brûlée (G).
- Relief : de -10 à +19 cm, nul près des bâtiments, étals et véhicules garés. Seuils et fondations suivent la pente.

## Mesures
| | Kivunda avant | Kivunda après | Fuite avant | Fuite après |
| --- | --- | --- | --- | --- |
| Fichier de la carte (Mo) | 22,8 | 21,7 | 10,3 | 11,0 |
| Triangles visibles, médiane de 18 vues | 48 627 | 54 768 | 18 218 | 19 067 |
| Triangles visibles, maximum | 73 163 | 77 136 | 25 818 | 23 545 |
| Appels de dessin, maximum | 435 | 545 | 199 | 221 |
| Textures en mémoire (Ko) | 568 | 1 120 | 568 | 1 120 |
| Nombre de textures | 14 | 21 | 14 | 21 |
| Chargement (s, émulateur PC) | 0,37 | 0,32 | 0,21 | 0,18 |
| Images par seconde (émulateur PC, missions 2 et 8) | 56 à 58 | 55 à 56 | 55 à 56 | 55 à 56 |

Sur une vraie PSP, 510 Ko de textures ne tiennent plus dans la mémoire vidéo et sont lues en mémoire centrale, plus lente.

## Tests
| Test | Résultat |
| --- | --- |
| Démarrage, maisons, végétation | Oui, relus sur 32 points de vue de Kivunda et 8 de la fuite |
| Collisions | Les 1 428 anciens cercles et 33 points de mission sont identiques. Boîtes : 161 puis 170, aucune plus grande. 198 troncs ajoutés |
| Routes, chemins, passages étroits | Le code de collision du jeu, joué hors du jeu sur toute la carte (pas de 50 cm, deux tailles de joueur) : aucun passage fermé, seuls les pieds des nouveaux arbres bloquent |
| Missions 1, 2, 3, 4, 8, 10 | Jouées jusqu'à la fin par un pilote automatique, Patrick invincible |
| Départs, étapes | Missions 1 à 4 : chaque étape tombe à la même seconde sur l'ancienne et la nouvelle carte. Missions 8 et 10 : 2 secondes d'écart au plus sur les étapes comparées |
| Véhicules | Trajets relevés en jeu (char, camions, 4x4, pick-up, motos) dans les missions 3, 4, 8 et 10 : aucun nouvel obstacle |
| Sauvegardes | Partie enregistrée dans la mission 2 avec l'ancienne carte, reprise dans la nouvelle. Reprise vérifiée aussi dans la mission 8 |
| Flaques | 4 flaques vues en avançant de 15 cm à la fois : stables |
| Autres cartes | Mabila, Mabila en ruines, Goma, Pinga, Sud-Kivu : images identiques avec le moteur modifié |

## Pas testé ou à savoir
- **Téléphone (PPSSPP Android) et vraie PSP** : fluidité, chargement et confort ne sont pas mesurés. C'est le test qui compte avant de remplacer la version jouée.
- Aucune partie jouée à la main du début à la fin.
- Une porte au fond de certaines boutiques scintille. C'était déjà le cas avec l'ancienne carte ; je n'y ai pas touché.
- Déjà présents aussi avant : le char de la mission 3, un camion de la mission 4 et des véhicules de la mission 10 frôlent ou touchent un bâtiment sur leur trajet.

## Fichiers modifiés
- `data/kivunda.mkw`, `data/camps.mkw` : les deux cartes.
- `outils/decor_integration.py` : nouveau, toute l'intégration.
- `outils/construire_monde.py`, `decor_essai_maison.py`, `decor_vegetation.py`, `decor_sols.py` : points d'accroche.
- `src/monde.c`, `src/monde.h` : sommets compacts (12 octets au lieu de 24), un niveau de détail de plus, 24 textures au lieu de 16. Sans ces sommets, la carte pesait 37 Mo et ne chargeait plus.
- Caméra, commandes, combat, missions et sauvegardes : aucun fichier touché.

## Revenir en arrière
`MAKILA_ANCIEN=1 python3 outils/construire_monde.py` (ajouter `MAKILA_ZONE=camps` pour la fuite) refait les anciennes cartes, à l'octet près. Copie de sécurité : `psp/sauvegarde_kivunda_avant_packs/` dans le dossier du projet.
