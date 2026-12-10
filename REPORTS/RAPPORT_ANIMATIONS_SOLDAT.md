# Rapport — Système d'animations des personnages (soldat)

Date : 09/12/2026. Branche : `personnages-animations`. Profil : un seul (le profil actuel, comme demandé). Les 4 profils seront vus après validation.

## 1. Audit de l'existant (avant toute modification)

- `GAME/npc` et `GAME/player` étaient vides. Aucun `Skeleton3D`, `AnimationPlayer` ni `AnimationTree` dans le dépôt.
- Le joueur (`WORLD/player/forest_walk.gd`) est une capsule à la première personne, sans corps visible.
- Conclusion : il n'y avait pas de système d'animation, donc pas de risque de créer un système concurrent. Aucun fichier existant n'a été modifié ni supprimé.

## 2. Ce qui a été fait

| Élément | Fichier |
|---|---|
| Modèle soldat (glb, 18,6 Mo) | `ASSETS/models/characters/soldat/soldat.glb` |
| Système d'animation réutilisable | `GAME/npc/character_animator.gd` (`CharacterAnimator`) |
| PNJ soldat (déplacement + animation) | `GAME/npc/soldat.gd` (`Soldat`) |
| Test et captures Godot | `TESTS/soldat_anim_render.tscn` / `.gd` |
| Chaîne Blender (habillage, poses, export) | `TOOLS/blender/personnages/` |
| Captures, journal, GIF | `REPORTS/screens/soldat/` |

- Modèle : Human ZBuilder (TurboSquid, licence standard), squelette de 52 os aux noms du profil humanoïde Godot, plus un os `Arme` (sans déformation) qui porte le fusil.
- Habillage : veste et pantalon camouflage, rangers et casque, générés à partir du corps. Ils suivent le squelette et les morphs.
- Fusil : générique, en formes simples, sans marque ni modèle réel.
- Morphs : 50 réduits à 12 dans le glb du jeu (Male, Female, Afro, Muscle, Heavy, Skinny, Older, Young, Angry, Joy, Eyes-Closed, Mouth-Open). Le fichier d'origine avec les 50 morphs est conservé hors du dépôt.

## 3. Animations disponibles (30 i/s, sur place, sans root motion)

| Nom Godot | Durée | Boucle | Remarque |
|---|---|---|---|
| Idle | 2,0 s | oui | debout, arme basse, respiration, regard |
| Walk | 1,07 s | oui | 1,24 m/s |
| Run | 0,67 s | oui | 3,45 m/s, arme tenue contre la poitrine |
| CrouchIdle | 1,6 s | oui | un genou presque au sol |
| CrouchWalk | 1,33 s | oui | 0,66 m/s |
| Hide | 1,9 s | non | mise à couvert cinématique, tient la dernière pose |
| Sleep | 2,4 s | oui | allongé, yeux fermés (morph), arme cachée |
| WeaponRest | 2,0 s | oui | crosse au sol, main sur le garde-main |
| CinematicAim | 1,3 s | oui | pose de visée (fiction) |
| CinematicFire | 0,33 s | non | recul visuel et éclair lumineux, retour à Aim |
| HitReaction | 0,87 s | non | recul non graphique, retour à Move |
| Fall | 1,47 s | non | chute non graphique, l'arme tombe au sol |
| GetUp | 2,0 s | non | se relève et reprend l'arme, retour à Move |
| TurnLeft / TurnRight | 0,8 s | non | pivot de 90°, le corps est tourné à la fin |
| Jump | 1,33 s | non | retour à Move |

Les anciennes animations Garde, Frappe et Saut (boxe) restent dans le fichier séparé `humain_anim.glb`. Elles n'ont pas été ajoutées au soldat.

## 4. Architecture Godot

- Un `AnimationTree` construit par le code (`CharacterAnimator.setup(modele)`).
- Une machine à états : `Move` (BlendSpace1D Idle → Walk → Run selon la vitesse), `Crouch` (BlendSpace1D CrouchIdle → CrouchWalk), puis un état par animation unique.
- Toutes les transitions sont des fondus de 0,25 s. Les retours automatiques se font en fin d'animation : Fire → Aim, Hit/GetUp/Jump/Turn → Move.
- API : `set_speed(v)`, `go("Hide")`, `fire()`, `current()`, `set_morphs({...})`. Le signal `state_finished` est émis à chaque changement d'état.
- Synchronisation : `Soldat` déplace le `CharacterBody3D` et envoie la vitesse réelle au BlendSpace. Les points du BlendSpace sont placés aux vitesses réelles des cycles, pour limiter le glissement des pieds.

## 5. Tests (réels, dans Godot 4.3)

Commande : `godot --path . --fixed-fps 30 res://TESTS/soldat_anim_render.tscn -- --out=REPORTS/screens/soldat` (ajouter `--seq` pour la séquence complète).

- 25 étapes enchaînées : Idle → Walk → Run → Crouch → CrouchWalk → Hide → WeaponRest → Aim → Fire → Hit → TurnLeft → TurnRight → Jump → Fall → GetUp → Sleep → Idle.
- **0 erreur** : chaque état attendu a été atteint et il n'y a eu aucune erreur de script (voir `journal.txt`).
- 17 captures et une séquence de 377 images (`sequence_godot.gif`).
- Limite du test : le rendu se fait en OpenGL logiciel (llvmpipe, mode Compatibilité), pas en Forward+ sur une vraie carte graphique. Les couleurs et les ombres seront différentes dans le jeu.

## 6. Autocritique (3 contrôles)

**Contrôle visuel**
- Les poses sont lisibles et l'arme reste dans les mains dans 15 animations sur 16.
- Les animations sont faites par poses clés calculées (cinématique inverse), pas en capture de mouvement. La marche et la course restent un peu mécaniques : pas de mouvement secondaire, pas de balancier des épaules, et la tête est fixe.
- La veste et le pantalon collent à la peau : on voit les muscles à travers. Il n'y a ni gilet, ni ceinturon, ni poches. Les rangers gardent la forme des orteils.
- Le fusil est un bloc simple, sans détail.

**Contrôle technique**
- Squelette compatible Godot, transitions sans erreur, boucles correctes.
- Défauts corrigés pendant les tests : fusil enfoncé dans le sol en position accroupie et à couvert (positions mal calculées) ; fusil planté à la verticale à la fin de la chute (il tombe maintenant au sol) ; casque trop haut, puis trop petit (il est maintenant calé sur la forme réelle de la tête).
- Fin des rotations TurnLeft/TurnRight : le corps est tourné de 90° au même instant. Il peut rester un saut d'une image (non vérifié image par image).

**Contrôle qualité / performances**
- Environ 158 000 triangles par soldat (corps de 95 000 + vêtements), et le corps reste entier sous les vêtements. C'est trop lourd pour beaucoup de PNJ à l'écran. L'optimisation est prévue à l'étape des profils, après ta validation.
- Le glb pèse 18,6 Mo à cause des 12 morphs appliqués sur chaque vêtement.
- Les performances n'ont pas été mesurées sur une vraie carte graphique.

## 7. Problèmes restant à corriger

1. Vêtements trop moulants, pas d'équipement (gilet, ceinturon, sac).
2. Marche et course encore mécaniques (à améliorer, ou à remplacer par des animations Mixamo reciblées).
3. Le fusil générique est à remplacer par un vrai modèle de qualité (avec licence vérifiée).
4. Poids : supprimer le corps caché sous les vêtements et créer des niveaux de détail (LOD).
5. La main gauche se décale un peu du garde-main pendant la marche.
6. Le soldat n'est pas encore placé dans les zones (Kivunda, Mabila) et n'a pas d'IA de patrouille.
7. Les captures sont à refaire en Forward+ sur un vrai GPU.

Ce n'est pas un résultat parfait : c'est une base fonctionnelle et testée, à valider avant d'aller plus loin.

## 8. Mise à jour du 09/12 : fusil, prise en main, animations Mixamo

**Fusil** : nouveau fusil d'assaut générique sans marque (`TOOLS/blender/personnages/arme_fusil.py`, `tex_arme.py`), environ 6 900 triangles.

**Prise de l'arme** :
- Les points de prise sont définis dans le repère du fusil (`grips.py`) : la poignée pistolet pour la main droite et le garde-main pour la main gauche.
- Pour les poses faites par script, le fusil recule jusqu'à ce que la main gauche soit à portée du bras.
- Pour Mixamo (`retarget_mixamo.py`), le fusil est placé entre les deux paumes. Les bras sont ensuite recollés par IK, avec le coude Mixamo comme pôle.
- Les doigts reprennent les poses réelles de Mixamo (`doigts_mixamo.json`).
- Gros plans : `screens/soldat/mains_apres_*.png`.

**Animations Mixamo reciblées** (fichiers fournis par le développeur, jouées sur place) :

| Godot | Fichier Mixamo | Notes |
|---|---|---|
| Idle | Rifle Idle (regarde autour) | remplace l'Idle procédural |
| WeaponRest | Rifle Idle | |
| Vault | Jumping Over Into Combat | le corps avance de 3,75 m pendant l'animation (`TRAVEL`) |
| Dive | Jump Away | plongeon de 2,8 m vers la droite, puis passe en ProneFire |
| Death | Dying | état final, pas de retour |
| ProneFire | Prone Firing Rifle | boucle |
| ProneCrawl | Prone Forward | le corps avance à 0,215 m/s |
| CoverStand | Taking Cover Idle | debout, dos au mur |
| CoverLow | Cover Idle | accroupi derrière un abri bas |
| CoverPeek | Stand Cover To Look | regarde par-dessus, puis revient en CoverStand |

`Jump` (saut sur place) reste dans le .glb mais n'est plus dans la machine à états : le développeur l'a jugé inutile.

**Test** : `TESTS/soldat_anim_render` passe en 24 étapes, sans erreur (captures 13 à 24).

**Autocritique** :
- Le déplacement de Vault et Dive est linéaire. Le vrai mouvement accélère puis freine, donc les pieds glissent un peu au départ et à l'arrivée.
- Vault et Dive sont filmés sans obstacle : en l'air, le soldat semble flotter.
- Death fait tomber l'arme sous le corps : on ne la voit plus.
- Le passage direct de ProneFire à Move est un fondu, pas une vraie animation. Il manque « Prone To Standing » et « Standing To Prone ».
- Dans CoverPeek, la main gauche lâche le fusil, comme dans l'original Mixamo.
- L'Idle Mixamo tient le fusil d'une seule main.
- Il manque encore Crouch, Rifle Run, Hit Reaction et Getting Up venant de Mixamo. Les versions procédurales sont gardées en attendant.

## 9. Animations faites à la main (09/12, après-midi)

Le développeur n'avait pas le temps de chercher dans Mixamo. Les animations prioritaires manquantes ont donc été faites par script : poses clés, IK à deux os, raccord exact sur les poses Mixamo Idle et ProneFire.

- **StandToProne** (40 images, 1,3 s) : un genou au sol, puis les deux genoux avec la main gauche qui va au sol, puis l'appui sur la main pendant que les jambes partent en arrière, et enfin la pose de tir couché.
- **ProneToStand** (52 images) : il pousse sur le bras, ramène les genoux, pose un genou, se relève, puis reprend l'Idle.
- **ProneIdle** (120 images) : couché immobile avec la respiration. ProneFire tire en continu, ce n'est pas une attente.
- **ProneCrawl** : le fusil tournait dans tous les sens, parce que l'animation Mixamo d'origine est sans arme. Il est maintenant couché sur le côté, canon vers l'avant, tenu par la main droite et toujours au-dessus du sol.
- **HitReaction** refaite, plus violente : buste projeté en arrière, canon qui monte, pas en arrière, puis il se recroqueville et récupère.
- **Run** : le corps penche vers l'avant (12°), comme dans une course de combat.
- **Godot** : `go("ProneFire")` ou `go("ProneCrawl")` depuis la position debout passe d'abord par StandToProne. `go("Move")` (ou tout état debout) depuis la position couchée passe d'abord par ProneToStand. Dive et StandToProne finissent en ProneIdle.
- **Script** : `TOOLS/blender/personnages/transitions_couche.py` (POSES=transitions_poses.py ou retouches_poses.py), et `crawl_gun.py`.

**Autocritique, 3 tours :**
1. Le canon s'enfonçait dans le sol quand il était à genoux : le fusil est maintenant placé dans le repère du monde, canon vers l'avant.
2. La main gauche n'atteignait pas le sol : le buste penche davantage (50°) et la cible de la main a été rapprochée.
3. Les jambes restaient pliées en l'air : les pieds partent plus loin en arrière, plus bas.

**Ce qui reste imparfait :**
- Les doigts de la main gauche ne s'ouvrent pas à plat sur le sol.
- Pendant la reptation, la main droite tient le garde-main de façon approximative : il n'y a pas d'IK des doigts.
- La réaction aux tirs part de l'Idle Mixamo. Si elle est déclenchée pendant la course, c'est un fondu de 0,25 s.

## 10. Changement d'arme (10/12)

`CharacterAnimator.set_weapon(id)` et `cycle_weapon()` changent l'arme tenue. Les modèles viennent de la branche armes-telechargement (dossier `ASSETS/models/armes/`, origine dans la main, canon ou lame vers -Z). Les .glb ne sont pas dans cette branche : à fusionner avec armes-telechargement.

- Armes : fusil générique (d'origine), AK simple (3DHArt, CC BY), AK détaillé (Quantek Studio, CC BY, 20 000 triangles), machette (CC0). Le Lebel n'est pas utilisé (licence CC BY-NC-ND).
- Le modèle est posé dans le repère de l'os « Arme », avec la poignée pistolet dans la main droite (`GRIP_POINT`). Le bout du canon sert au flash.
- Machette : arme à une main. Le bras gauche est ramené le long du corps par un `SkeletonModifier3D` (`LeftArmRest`). La lame pointe vers l'avant et le bas.
- Test : `TESTS/soldat_anim_render` photographie chaque arme au repos, en visée, en course, accroupi et couché (planche `changement_arme_godot.png`). Sans erreur.

**Autocritique** :
- Les animations sont celles du fusil. La machette est donc portée mais ne frappe pas : il manque une animation de coup.
- Le bras gauche de la machette est raide.
- La main gauche tient le garde-main du fusil générique. Sur l'AK, la distance est proche mais pas exacte.
