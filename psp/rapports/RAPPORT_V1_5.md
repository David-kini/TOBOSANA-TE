# MAKILA PSP v1.5 : véhicules et fuite vers les camps (22/12/2026)

## Ce qui a été fait
| Demande de dev | Résultat |
|---|---|
| Moto de l'APK réduite pour la PSP | Honda CB750 du dépôt GTA-BOMA-MAP : 7 100 triangles de près, 2 300 de loin, pilote M23 posé dessus, roues qui tournent, inclinaison en virage, chute. Remplace l'ancienne moto dans les missions 5, 6 et 8. |
| Voiture des soldats | 4x4 militaire libre (artie31, CC0) repeint en camouflage FARDC, 5 700 triangles. |
| Camion des soldats | Même gabarit, repeint, poussière et ombres cuites, vraies roues crantées qui tournent. |
| Véhicule ennemi | Pick-up UAZ libre (ANDREO12 / farcodev, CC-BY 4.0) repeint M23, avec mitrailleuse et tireur sur le plateau. Destructible (tirs ou grenades). |
| Fuite vers les camps, jouable et cinématique | Mission 8 refaite : 5 cinématiques et 5 scènes jouables (voir plus bas). |
| Se corriger | Cols déchirés de Patrick et des FARDC refaits, ombres sous les véhicules, objectifs longs sur deux lignes, repère de but à l'écran, voix de combat coupées quand il n'y a plus d'ennemi, feux qui s'accumulaient quand on rejouait une mission. |

Aucun ancien modèle n'est supprimé : les nouveaux sont ajoutés à côté et le jeu reprend les anciens s'ils manquent.

## Mission 8, étape par étape
1. Cinématique : la colonne des familles. Jouable : marcher avec elles.
2. Cinématique : les motos et le pick-up sortent de la forêt. Jouable : protéger les familles cachées derrière l'épave (point de contrôle).
3. Cinématique : le 4x4 et le camion des FARDC arrivent du camp. Jouable : trouver de l'eau pour Grâce (point de contrôle).
4. Jouable : aider Espoir, un enfant perdu, à retrouver sa mère (point de contrôle). Cinématique : les retrouvailles.
5. Jouable : rejoindre l'entrée du camp (point de contrôle). Cinématique finale déjà validée.

**Inventé par Claude, à valider par dev** : la marche de nuit, l'attaque de la colonne, Espoir et sa mère, les 30 nouveaux textes. **Lingala à relire** (fin de `src/scenario_textes_ln.h`). Voix à enregistrer : numéros 125 à 154.

## Vérifié et non vérifié
- Émulateur du serveur : missions 1 à 7 et 9 à 13 lancées et jouées quelques secondes ; mission 8 jouée étape par étape par un pilote automatique, jusqu'à l'écran de fin.
- Attaque de la mission 8 : 58 000 triangles de personnages et véhicules, 16 000 de décor, 33 Mo de mémoire.
- **Non vérifié** : fluidité sur le téléphone de dev, difficulté avec un vrai joueur, son (non écoutable ici), missions 1 à 7 et 9 à 13 jusqu'au bout.

## Relecture du projet : ce qui reste à modifier
### Bloqué par dev
1. **Char** : image de référence attendue.
2. **Écran « chargement » de PPSSPP** : capture attendue.
3. **Voix** : aucune réplique de l'histoire n'est enregistrée.
4. **Licences** : Honda, Toyota IST, musique et sons fournis par dev, à confirmer avant toute publication.

### Priorité haute
5. **Missions 9 à 13** : toutes sur le même modèle (éliminer les M23 d'une carte), sans histoire ni cinématique. C'est le plus gros écart avec les missions 1 à 8.
6. **Partie 2, Mabila** : style village en ruines demandé par dev le 21/12, pas commencé.
7. **Mission 3** : la maison touchée par le char ne s'effondre pas.
8. **Mission 7** : la mort de Mwamba tient en un seul plan fixe.

### Priorité moyenne
9. Épaules des soldats trop relevées en position de tir (vues de dos).
10. Visages fixes : les personnages parlent sans bouger la bouche (choix de dev pour l'instant).
11. Civils : 5 modèles seulement, les mêmes tenues se répètent dans la colonne et dans le camp.
12. Pas de poussière derrière les véhicules, pas de bruit de moteur.
13. Herbe trop verte et trop lisse à Kivunda par rapport au ton sombre du jeu.

## Reconstruire
`bash outils/vehicules_libres.sh` (véhicules), `bash outils/personnages_v11.sh` (Patrick, FARDC), puis `make -C src` et `bash outils/livrer.sh`. Crédits : `modeles_sources/vehicules/libres/LISEZMOI.md`.
