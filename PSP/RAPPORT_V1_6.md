# MAKILA PSP v1.6 : missions 9 à 13 et corrections de la v1.5 (22/12/2026)

## Ce qui a changé
| Sujet | Résultat |
|---|---|
| Missions 9 à 13 | Elles étaient toutes « éliminer les M23 ». Chacune a maintenant son déroulement, ses cinématiques et ses dialogues (92 répliques, français et lingala). |
| Mabila (mission 9) | Village en ruines, comme l'image du menu : 27 maisons effondrées (murs cassés, charpentes brûlées, tôles tombées), terre brune, arbres brûlés, clôtures cassées. C'est une carte ajoutée (`mabila_ruines.mkw`) : l'ancienne reste et sert toujours aux missions 5 et 6. |
| Lac de Minova | Barque en bois libre (CC0), vraie étendue d'eau ; 765 arbres et plantes placés dans l'eau ou sur le quai enlevés de la carte ; plage dégagée. |
| Véhicules | Poussière derrière les roues, bruit de moteur (son libre CC0), la vue tourne avec le camion. |
| Patrick et les soldats | Épaules et veste corrigées : elles montaient jusqu'aux oreilles vues de dos. |
| Mission 3 | La maison touchée par le char s'effondre vraiment ; elle reste en ruine en mission 4. |
| Mission 7 | Adieux de Mwamba refilmés ; sa mort est montrée en 4 plans : il tient seul, les tirs s'arrêtent, Patrick regarde les collines. |
| Mission 4 | Plan des enfants recadré, plus personne devant eux. |

Rien n'est supprimé : les anciens modèles (v11, v10) restent à côté et servent de secours. L'ancienne carte de Minova est dans l'historique du dépôt.

## Les cinq missions
9. **Les portes de l'église (Mabila)** : dégager la place, atteindre l'église, retrouver trois habitants cachés et les ramener, puis protéger l'église.
10. **Sous les tentes (camps)** : trouver la caisse de soins, la rapporter à Ebembe, courir prévenir les familles, défendre le poste de santé.
11. **Traverser Goma** : détruire le pick-up du barrage, conduire les familles du marché au camion, protéger le camion pendant la traversée.
12. **La voix sur la colline (Pinga)** : prendre le hameau à la machette sans bruit (un tir fait venir des renforts), protéger Lemba pendant qu'il émet, retrouver Zobalazo et le ramener au 4x4.
13. **La dernière barque (Minova)** : ouvrir la grande rue, conduire les familles du marché à la plage, tenir pendant trois départs de barque.

**Inventé par Claude, à valider par dev** : l'histoire de ces cinq missions et les 92 répliques. **Lingala à relire** avant tout enregistrement. Voix à enregistrer : numéros 155 à 246, ajoutés à la fin de `SCRIPT_ENREGISTREMENT_VOIX.md`.

## Vérifié (émulateur du serveur, pilote automatique)
- Missions 9 à 13 : toutes les étapes atteintes, écran « Mission terminée » affiché.
- Sans l'aide « invulnérable », le pilote automatique survit aux missions 10, 11 et 13.
- Mission 9 rejouée étape par étape sur la carte en ruines. Au point de départ : 35 000 triangles de décor (24 000 avant, 44 000 à 51 000 à Kivunda), 39 Mo de mémoire.
- Mission 1 jusqu'à la fin ; cinématiques des missions 2, 3, 4 et 7 revues ; missions 5, 6 et 8 relancées, mission 8 jusqu'à la cinématique de fin.

## Non vérifié
- Fluidité sur le téléphone de dev, difficulté avec un vrai joueur, son (non écoutable ici), reprise d'une ancienne sauvegarde (le code la fait repartir au début de la mission, pas essayé).

## Ce qui reste
1. **Attend dev** : image du char, capture de l'écran « chargement » de PPSSPP, enregistrement des voix, licences (Honda, Toyota IST, musiques et sons fournis).
2. Style « village en ruines » : fait pour Mabila seulement ; Goma, Pinga, les camps et Minova gardent leur aspect.
3. Cinq modèles de civils seulement : les tenues se répètent.
4. Visages fixes pendant les dialogues.
5. Herbe très verte à Kivunda et dans d'autres cartes (l'aspect de Kivunda a été validé par dev, donc non touché).

## Reconstruire
`outils/personnages_v12.sh`, `outils/vehicules_libres.sh` (barque comprise), `outils/creer_sons.py`, `MAKILA_ZONE=sud_kivu outils/construire_monde.py`, `outils/plan_ruines.py` et `MAKILA_ZONE=mabila MAKILA_RUINES=1 outils/construire_monde.py` (Mabila en ruines), puis `make -C src` et `outils/livrer.sh`.
