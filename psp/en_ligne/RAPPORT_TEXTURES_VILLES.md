# Rive du lac, Mabila, Pinga et camps au niveau de Kivunda et de Goma (25/12)

Demande de dev : « Oui pour autre ville », après Goma. Branche `psp-en-ligne`.

## Ce qui change à l'image
- **Rive du lac, Mabila, Mabila en ruines, Pinga** : elles reçoivent les maisons, les plantes, les routes de terre et les sols de Kivunda (`outils/decor_integration.py`), avec leurs propres couleurs de sol.
- **Murs peints** (`outils/textures_villes.py`) : chaux tachée et écaillée, terre et paille.
- **Boutiques** : rideaux de fer et enseignes (ALIMENTATION, POISSON FRAIS, COIFFURE, BOUTIQUE) à la place des trous noirs.
- **Pinga** : cases avec porte, fenêtres, soubassement et toit de paille en deux couches.
- **Camps** : tentes en bâche cousue, entrée ouverte, cordes et piquets.
- **Mabila en ruines** : herbe morte et feuillages roussis gardés.

## Ce qui ne change pas
- Arbres et points de mission identiques. Le sol bouge de 13 cm au plus, sur les routes et les talus.
- Murs : mêmes places. Seule différence, à la rive du lac : on peut entrer dans les maisons détruites ou brûlées, comme à Kivunda.
- Goma et Kivunda ne sont pas modifiées.

## Revenir en arrière ou reconstruire
- `MAKILA_ZONE=sud_kivu python3 outils/construire_monde.py` (aussi `mabila`, `pinga`, `camps` ; `MAKILA_RUINES=1` avec `mabila` pour les ruines).
- `MAKILA_VILLES=ancien` redonne les cartes d'avant (vérifié à l'octet près pour la rive du lac et les camps).
- `MAKILA_SORTIE=/chemin/essai.mkw` écrit la carte ailleurs que dans `data/`.
- Pièces communes avec Goma : `outils/decor_facades.py`.
