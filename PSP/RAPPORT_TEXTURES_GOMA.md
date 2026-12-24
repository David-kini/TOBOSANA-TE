# Goma : textures au niveau de Kivunda (24/12)

Demande de dev : retravailler les textures de Goma, moins belles que celles de Kivunda.

- **Façades** : crépi taché, coulures, parpaings à nu, fissures, impacts. Fenêtres, portes, rideaux de fer, enseignes et auvents peints. Balcons, planchers, réservoirs d'eau, immeubles inachevés.
- **Rues** : bitume usé, bords de cendre, flaques, gravats, papiers. Le moteur (`src/monde.c`) dessine maintenant les textures posées au sol aussi pour les cartes MKW3.
- **Rien n'a bougé** : hauteurs du sol, collisions, départs et points de mission identiques à l'octet près à ceux de l'ancienne carte. Kivunda, Pinga et la rive du lac, reconstruits, sont inchangés.
- **Poids** : 14,0 Mo au lieu de 16,2, grâce aux sommets compacts de Kivunda.
- **Fichiers** : `outils/textures_goma.py` (peint `decors/goma/*.png`), `outils/decor_goma.py`, puis `MAKILA_ZONE=goma python3 outils/construire_monde.py`. `MAKILA_GOMA=ancien` redonne l'ancienne carte.
- **Essais (émulateur)** : défense à 2 joueurs (première vague) et duel (quatre manches) à 60 images par seconde ; mission 11 : introduction et début de la partie.
- **Pas essayé** : téléphone, défense à 4 avec cette carte, mission 11 jusqu'au bout.
- **Piège** : au sol, un gris neutre est pris pour de l'eau par `monde_climat` (reflet du ciel) ; garder les gris un peu chauds.
