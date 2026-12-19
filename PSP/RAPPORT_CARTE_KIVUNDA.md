# MAKILA PSP v1.2 — Rapport carte Kivunda (limites, organisation, liberté de déplacement)

## 1. Défauts avant (audit)
- Carte de 316 m (±158 m), 156 bâtiments, 1301 arbres, 118 boîtes et 1097 cercles de collision.
- Les 4 sorties de route (nord, ouest, est route, est piste) débouchaient sur du terrain nu et plat : on voyait la fin du décor.
- Coins et lisière : seulement des arbres espacés ; le joueur pouvait atteindre les 14 399 cellules de bord (modèle de remplissage à 0,5 m).
- 193 cellules vides à plus de 9 m de tout obstacle (grands vides).
- Pas de rue au nord-est, nord-ouest, sud-est ni sur la lisière ouest.

## 2. Ce qui a été ajouté / déplacé
Rien n'a été supprimé ni déplacé : les 156 bâtiments, arbres, civils et M23 d'origine sont intacts (arbres 1301, M23 13, civils 13, boîtes 118, cercles 1097 avant ajouts ; vérifié).
- 5 nouvelles voies peintes dans le sol : rue du nord-est (5 m), sentier du nord-ouest (4 m), sentier du marché nord (3,8 m), chemin du sud-est (4,5 m), ruelle de la lisière ouest (3,6 m), raccordées aux routes existantes.
- 4 barrages légers sur les sorties de route (2 barricades décalées en planches, sacs, clôtures, une maison abandonnée d'un côté, buissons de l'autre). Pas de véhicule (coût 4k triangles chacun).
- 12 maisons supplémentaires dans les vides, face à la rue, avec clôture arrière facultative (modèles existants, tirages à part : la carte d'origine n'est pas décalée).
- Haie de lisière : anneau de ~299 buissons à 9 m du bord, arbres de ceinture élargis (collision 1,1 m).
- Mur de collision invisible épais (6 m) derrière la haie : sans lui, les interstices de 0,7 m entre buissons laissaient passer le joueur (poussée séquentielle de monde_pousser).
- monde_pousser : jusqu'à 3 passes.

## 3. Collisions
Murs, clôtures fermées, barricades et buissons bloquent ; les rues et ruelles restent ouvertes ; véhicules et obstacles bas (couvert auto) inchangés. Boîtes 118 → 161, cercles 1097 → 1428.

## 4. Tests réellement effectués (émulateur PPSSPP serveur, pas de PSP ni de téléphone)
- Remplissage 0,5 m (outils/accessibilite.py) : avant 100 % accessible et tout le bord atteignable ; après 91,8 % accessible, 0 cellule de bord atteignable.
- Balayage en jeu (-DTEST_BALAYAGE, vraie collision, 5 départs × 48 directions × 700 pas de 0,4 m) : avant ajout du mur, les 5 départs atteignaient le bord (158 m) ; après : aucun, distance max 150,7 m.
- 18 vues de contrôle (outils/audit_vues.sh), planches avant/après : sorties fermées, rues nouvelles lisibles, coins denses.
- Partie réelle (menu, séquence, intro, marche) : 60 i/s dans l'émulateur serveur ; 13 M23 vivants au départ.
- Les 10 tests demandés : rue principale, rues secondaires, périphérie gauche/droite, tour des maisons, bord des clôtures, vues depuis plusieurs positions, vides, impossibilité de sortir : couverts par les vues + balayage + remplissage. Comportement détaillé des ennemis/civils : NON re-testé en profondeur au-delà du départ de partie (M23 13 présents, partie lancée sans erreur).

## 5. Coûts (émulateur, compteurs START/SELECT/START)
| | v1.1 | v1.2 carte |
|---|---|---|
| triangles carte | 293 256 | 314 458 (+7 %) |
| fichier kivunda.mkw | 20,8 Mo | 22,3 Mo |
| décor en jeu (tris / appels) | 44k / 288 | 45-51k / 285-291 |
| VRAM textures | 568 Ko | 568 Ko |
| tas | 38,7 Mo | 40,6 Mo |
FPS réel PSP/téléphone : NON mesuré.

## 6. Limites restantes
- Le mur invisible n'est pas visible : un joueur qui se glisse entre deux buissons butte sur du vide derrière la haie (poche de 1-2 m).
- Les vides restent ~153 cellules > 9 m (zones de terrain découvert, voulu pour les combats).
- Tas +1,9 Mo : PSP-1000 déjà hors budget ; à valider sur le téléphone.
