# Jouer au monde assemblé (branche `monde-jouable`)

Le jeu démarre maintenant sur le **menu principal** (`SCENES/menu_principal.tscn`). Pas encore de scénario :
on explore les 6 cartes, avec les habitants, les combattants du M23 et les véhicules.

## Lancer

1. `git fetch` puis `git checkout monde-jouable` (Godot 4.7).
2. Ouvrir le projet dans Godot, attendre la fin de l'import, appuyer sur **F5** (lance le menu principal).
   Sur Intel HD 4600 : si l'écran reste noir, choisir le rendu **Compatibilité** (en haut à droite de l'éditeur).
3. Menu : **Explorer** → choisir la carte → choisir la ville, le village, le marché ou le hameau.
   **Options** : qualité (par défaut « PC léger », conseillé pour la HD 4600), heure d'arrivée,
   nombre d'habitants autour du joueur, sensibilité de la souris.

Raccourci pour tester une carte directement (sans menu) :
`godot --path . res://SCENES/monde.tscn -- --carte=goma --lieu="Marché central" --heure=17.5`

## Touches

| Action | Touche |
|---|---|
| Marcher / courir | ZQSD (ou WASD) / Maj |
| Sauter / s'accroupir | Espace / C |
| Tirer / viser | clic gauche / clic droit |
| Recharger / changer d'arme | R / 1 (AK) 2 (machette) ou molette |
| Monter dans un véhicule, en descendre, parler à un habitant | E |
| Conduire | ZQSD, Espace = frein |
| Sauvegarde rapide / chargement rapide | F5 / F8 |
| Heure +1 / −1, cycle jour-nuit | F3 / Maj+F3, F4 |
| Menu pause | Échap |

## Sauvegardes et retour en arrière

- **Points de sauvegarde** : un drapeau vert à chaque lieu nommé. En passant à côté, la partie est sauvegardée.
  Il y a aussi une sauvegarde automatique toutes les 3 minutes (sauf en plein combat) et à l'arrivée sur une carte.
- **Revenir en arrière** (menu pause) : les 12 derniers points de sauvegarde, avec une image et l'heure.
- **Sauvegarder** (menu pause) : 3 emplacements manuels. **F5 / F8** : sauvegarde rapide.
- Quand Patrick tombe : reprendre au dernier point, revenir plus en arrière, charger, ou recommencer la carte.
- Ce qui est gardé : carte, position, regard, santé, munitions, arme, heure, véhicules déplacés,
  véhicule conduit, soldats M23 déjà neutralisés. Dossier : `user://sauvegardes/` (sous Windows :
  `%APPDATA%\Godot\app_userdata\L'EST N'OUBLIE PAS\sauvegardes`).

## Ce qui vit dans les cartes

- **Habitants** : 26 civils anonymes (modèles PNJ v9, version Android légère ~7 k triangles) apparaissent autour
  du joueur (25 à 80 m) dans les rues, places, marchés et cours ; ils marchent, discutent, attendent.
  Sous les tirs (à moins de 70 m) : sursaut ou panique, puis ils courent se cacher derrière la maison la plus sûre
  (côté opposé au tireur), s'accroupissent ou pleurent, et reviennent 20 s après le dernier tir.
  Une balle les blesse (ils restent au sol, le jeu prévient le joueur). E = leur parler (phrases écrites, pas d'audio).
  Les 10 personnages du scénario et la famille de Patrick ne sont PAS mis au hasard : les missions les placeront.
- **Combattants M23** : un groupe à chaque lieu nommé (sauf l'entrée de la carte) + 5 patrouilles. 40 tenues
  différentes (SoldatVariante). Ils patrouillent, voient le joueur (≤ 55 m devant eux, ≤ 75 m en alerte),
  entendent les tirs (90 m), tirent par rafales, meurent et laissent 30 balles.
- **Véhicules** : tous les véhicules garés des cartes se conduisent (4x4, pick-up, taxi, moto, minibus, camion).

## Tests automatiques

`godot --headless --path . res://SCENES/monde.tscn -- --autotest --carte=kivunda`
(cartes : kivunda, mabila, camps, goma, pinga, sud_kivu). 27 vérifications : sol, habitants, fuite, recharge,
soldats (repérage, mort, munitions), santé, véhicule (monter, rouler, rester au sol, descendre), sauvegarde,
chargement, historique, mort et reprise. Ajouter `--captures=/dossier` (avec rendu) pour des images.
