# Émulateur d'essai en haute définition

Sert à lancer le jeu sans téléphone, avec des appuis programmés et des captures.

- Base : PPSSPP, commit e49c0bd8836a8a8f678565357773386f1174d3f5, avec `../ppsspp_headless_makila.patch`.
- Ajouter `sceDisplayHD.cpp` dans `Core/HLE/`, `HeadlessHD.cpp` et `SDLHeadlessHostHD.cpp` dans `headless/`, compiler la cible PPSSPPHeadless, puis `lier.sh` fabrique PPSSPPHeadlessHD.
- `lancer.sh VARIANTE DOSSIER "appuis" "captures" durée résolution` lance un essai ; `mes.sh` mesure le temps de calcul d'un niveau de graphismes. Les programmes d'essai se compilent avec `-DTEST_FICHIER`.
- Les chemins `/tmp/w/...` écrits dans les scripts sont à adapter.
