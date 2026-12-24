# Tenues du M23 (24/12/2026)

Demande de dev (24/12, 1 h 26) : plus d'hommes du M23, certains en singlet avec chapeau de soldat, d'autres en singlet sans chapeau, d'autres seulement en pantalon de tenue, à l'allure de délinquants ; et une tenue M23 différente de celle des FARDC.

## Ce qui change dans le jeu
| Allure | Part des combattants | Détail |
|---|---|---|
| Uniforme | 20 % | treillis sable et brun, casque sable, gilet |
| Singlet et chapeau | 32 % | singlet blanc, chapeau de brousse camouflé |
| Singlet, tête nue | 24 % | singlet bleu-gris, crâne rasé |
| Torse nu | 24 % | pantalon de tenue seulement, cartouchière en travers |

- Tirage au sort pour chaque combattant, au fusil ou à la machette. Il garde sa tenue s'il change d'arme.
- FARDC inchangés : treillis vert, béret rouge. Les motards du M23 ont aussi la tenue sable ; les autres véhicules du M23 n'ont pas changé.
- Vagues : moitié de combattants en plus, 16 vivants au maximum. Mission 3 : 6 au lieu de 4 près du char. Mission 6 : 8 au lieu de 5 après le camion. Les postes et patrouilles des missions d'infiltration n'ont pas changé.
- Au plus 10 corps de M23 au sol : le plus ancien, à plus de 10 m de Patrick, laisse sa place.

## Technique
- `src/tenues.c` (parts, fichiers), `data/m23_t_*.mkm` : un fichier contient le fusil et la machette, les animations restent dans `m23.mkm` et `m23_machette.mkm`.
- Reconstruction : `outils/m23_tenues.sh` (corps entier : `corps_m23.py` ; vêtements : `blender/prototype_m23.py` avec `TENUE=…` ; motards : `pilote_sable.py`).
- Version éloignée sans doigts (`--sans-doigts`) : deux fois moins de parties à animer.
- Revenir en arrière : enlever `data/m23_t_*.mkm`, les anciens M23 reviennent. Aucun ancien modèle n'est supprimé du dépôt.

## Essais (émulateur, pilote automatique)
ESSAIS
