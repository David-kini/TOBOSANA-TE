# Crédits des assets — MAKILA / TOBOSANA-TE

Liste de tous les assets 3D, textures, armes, personnages et animations utilisés (ou reçus pour le jeu), avec le **site d'où ils viennent**, l'auteur et la licence.
Mise à jour : 10/12/2026. Sources vérifiées : les 15 branches du dépôt (fichiers `LICENCE.txt`, `SOURCES.txt`, `ASSET_REGISTRY.md`, listes de `DOWNLOADS/`), le dossier `modeles_3d/` du projet et les métadonnées internes des fichiers `.glb` Sketchfab.

Légende : ✅ source et licence connues · ⚠️ à compléter ou à vérifier · ⛔ problème de licence

---

## 1. À régler avant la publication du jeu

| Asset | Problème | Que faire |
|---|---|---|
| ⚠️ Maison de village `african-village-house.glb` | Site : **Sketchfab** (selon dev, 10/12). Le fichier a été réenregistré (pygltflib) : auteur, page et licence effacés. Sur Sketchfab, la licence change d'un modèle à l'autre. | Retrouver le lien de la page Sketchfab, ou remplacer (maisons faites par script). |
| ⚠️ Microbus `egyptian-microbus.glb` | Site : **Sketchfab** (selon dev, 10/12). Même cas : auteur, page et licence effacés. | Retrouver le lien de la page Sketchfab, ou remplacer. |
| ⚠️ Human ZBuilder et GAZ Tigr (TurboSquid) | Page produit exacte non retrouvée. | Garder le reçu / la page TurboSquid du téléchargement. |
| ⚠️ Textures Poly Haven des bâtiments | Licence CC0 sûre, mais l'auteur de chaque texture n'est pas noté (l'API Poly Haven n'est pas joignable d'ici). | Facultatif (CC0 n'exige pas de crédit). Compléter depuis polyhaven.com si on veut créditer tout le monde. |
| ⚠️ Véhicules 3dassets.dev | CC0 selon le catalogue, modèles générés par IA. Décision du 08/12 : ne plus utiliser ce site. | Remplacer à terme. |

---

## 2. Poly Haven — https://polyhaven.com — ✅ CC0 (domaine public, crédit non obligatoire)

Téléchargés par GitHub Actions (MD5 vérifiés). Originaux dans `ASSETS/source/polyhaven/`, versions du jeu dans `ASSETS/models/vegetation/` et `ASSETS/textures/`.

### Modèles 3D (forêts, végétation, rochers)

| Asset | Auteur(s) Poly Haven | Utilisé pour |
|---|---|---|
| Island Tree 01, 02, 03 | (non noté) | Vrais arbres de forêt (PC) |
| Jacaranda Tree | Rob Tuytel, Rico Cilliers | Arbres Kivunda |
| Tree Small 02 | Rico Cilliers | Arbres |
| Searsia Lucida | James Ray Cock, Jenelle van Heerden | Arbustes |
| Pachira Aquatica 01 | Rob Tuytel, Rico Cilliers | Forêt « boma » |
| Searsia Burchellii | (non noté) | Forêt « boma » |
| Shrub 01, 02, 03, 04 | Rico Cilliers (01, 03, 04) ; 02 non noté | Buissons |
| Fern 02 | Rob Tuytel, Rico Cilliers | Fougères |
| Calathea Orbifolia 01 | Rob Tuytel, Rico Cilliers | Sous-bois |
| Anthurium Botany 01 | Rob Tuytel, Rico Cilliers | Sous-bois |
| Nettle Plant | Rob Tuytel, Rico Cilliers | Sous-bois |
| Weed Plant 02 | Rob Tuytel, Rico Cilliers | Herbes |
| Grass Medium 02 | Rico Cilliers | Herbes |
| Grass Bermuda 01 | Rico Cilliers | Herbes |
| Moss 01 | Rob Tuytel | Mousse |
| Dead Tree Trunk | Rob Tuytel | Troncs au sol |
| Dead Tree Trunk 02 | Jenelle van Heerden, Rico Cilliers | Troncs au sol |
| Dry Branches Medium 01 | Rico Cilliers | Branches au sol |
| Tree Stump 01, 02 | Rob Tuytel | Souches |
| Root Cluster 01 | Jenelle van Heerden, Rico Cilliers | Racines |
| Single Root | Jenelle van Heerden | Racines |
| Rock 07, Rock 09 | Jenelle van Heerden | Rochers (rivière) |
| Stone 01 | Dario Barresi, Rico Cilliers | Pierres |
| Namaqualand Stones 01 | Greg Zaal, Jenelle van Heerden | Pierres |

### Textures de sol et de terrain

| Texture | Auteur(s) |
|---|---|
| Forest Ground 05, 06 | Charlotte Baglioni |
| Forrest Ground 01 | (non noté) |
| Brown Mud Leaves 01 | Rob Tuytel |
| Brown Mud Rocks 01 | Rob Tuytel |
| Brown Mud 02 | (non noté) |
| Dirt Floor | eye-candy.xyz |
| Dry Decay Leaves | Amal Kumar |
| Aerial Mud 1 | Rob Tuytel |
| Aerial Grass Rock | (non noté) |
| Dry Ground 01 | Rob Tuytel |
| Dry Mud Field 001 | Rob Tuytel, Rico Cilliers |
| Red Dirt Mud 01 | Rob Tuytel |
| Red Mud Stones | Rob Tuytel |
| Red Laterite Soil Stones | (non noté) |
| River Small Rocks | Rob Tuytel, Rico Cilliers |
| Mossy Rock | Rob Tuytel |
| Leafy Grass, Grass Path 2 | (non noté) |

### Textures des bâtiments, routes et véhicules (auteurs non notés)

Utilisées par les maisons, cases, bâtiments de ville, camp, barques et véhicules de ville faits par script :
Large Red Bricks, Brown Brick 02, Painted Worn Brick, Red Plaster Weathered, Yellow Plaster 02, Blue Plaster Weathered, Worn Plaster Wall, Plastered Wall 02, Plastered Wall 04, Damaged Plaster, White Stucco 02, Beige Wall 001, Concrete Wall 006, Concrete Wall 008, Concrete Floor 02, Concrete Floor Painted, Concrete Pavers, Painted Concrete, Asphalt 02, Asphalt Track, Corrugated Iron, Rusty Corrugated Iron, Worn Corrugated Iron, Rust Coarse 01, Painted Metal Shutter, Rusted Shutter, Thatch Roof Angled, Reed Roof 04, Weathered Planks, Rough Wood, Wood Planks.

---

## 3. Sketchfab — https://sketchfab.com

Auteur et licence lus directement dans les métadonnées des fichiers `.glb` téléchargés.

| Asset | Auteur | Licence | Lien | Statut |
|---|---|---|---|---|
| « AK47 Model with PBR Texture » → `fusil.glb`, `fusil_legere.glb` | 3DHArt | CC BY 4.0 | https://sketchfab.com/3d-models/ak47-model-with-pbr-texture-bcc1e3ed2cce48299999f0377ea99375 | ✅ **Crédit obligatoire** |
| « AK-47 » (détaillé, usé) → `fusil_ak_detaille.glb` | Quantek Studio | CC BY 4.0 | https://sketchfab.com/3d-models/ak-47-c8af6108004f48f382960373987597ec | ✅ **Crédit obligatoire** (auteur trouvé aujourd'hui, avant noté « inconnu ») |
| « Stylized Ak 47 low Poly » (voxel) | RETENEIZER | CC BY 4.0 | https://sketchfab.com/3d-models/stylized-ak-47-low-poly-5a10da679f9c475e82e09e2dcf9a2f74 | ✅ Reçu, pas utilisé. Crédit obligatoire si utilisé |
| « Axe stylized psx/ps1 » (hache) | martlab | CC BY 4.0 | https://sketchfab.com/3d-models/axe-stylized-psxps1-4d5d9123379d4817b928d0e189154834 | ✅ Reçu, pas utilisé. Crédit obligatoire si utilisé |
| « Coupe d'instruction du fusil Lebel » | Alienor.org, Conseil des musées | **CC BY-NC-ND 4.0** | https://sketchfab.com/3d-models/coupe-dinstruction-du-fusil-lebel-16e2d6159c95494fb5df37cd7109a718 | ⛔ Supprimé le 10/12 (licence interdisant l'usage commercial et la modification). Ne pas le retélécharger. |

---

## 4. OpenGameArt — https://opengameart.org

| Asset | Auteur | Licence | Lien | Statut |
|---|---|---|---|---|
| « PBR Machete CC0 » → `machette.glb`, `machette_legere.glb` | Lucian Pavel | CC0 1.0 | https://opengameart.org/content/pbr-machete-cc0 | ✅ |

---

## 5. TurboSquid — https://www.turbosquid.com

Licence TurboSquid Standard : usage dans un jeu autorisé, revente ou partage du modèle seul interdit.

| Asset | Auteur | Utilisé pour | Statut |
|---|---|---|---|
| Human ZBuilder v1 (corps, 50 morphs, textures de peau dont `h-afro`) | Tsvetomir Georgiev (« ceco »), 2012 | Base du soldat `soldat.glb` (corps + peau `soldat_peau_afro_2k.jpg`) et futurs PNJ | ⚠️ page produit à retrouver |
| GAZ Tigr (véhicule) | « Pavel », 2014 | Pas encore converti (fichier .max) | ⚠️ page produit à retrouver |

---

## 6. Hyper3D Rodin — https://hyper3d.ai (modèles générés par IA)

Générés par Claude via le connecteur Hyper3D, sur le compte de l'utilisateur. Conditions : https://hyper3d.ai/legal/copyright-license (droits commerciaux à confirmer selon l'abonnement).

| Asset | Détails |
|---|---|
| Héros soldat (`heros_soldat_rig_10anims.glb`, `heros_soldat_sans_rig.glb`, LOD `heros_lod1_leger.glb`, `heros_lod2_tres_leger.glb`) | Modèle texte, rig et 10 animations du catalogue Hyper3D (idle fusil, marche, marche furtive, accroupi, rampé, tir, course-arrêt, mort, impact tête, course-mort) |
| Soldat africain (`soldat_hyper3d/`) | Essai Gen-2.5 Extreme-Low |
| Soldat « hyper qualité » (`soldat_hyper3d_max/`) | Gen-2.5 Max à partir d'une image de référence de l'utilisateur |

---

## 7. Mixamo (Adobe) — https://www.mixamo.com

Animations téléchargées par l'utilisateur, reciblées sur le soldat. Licence Mixamo : gratuites et libres de droits dans un jeu (personnel ou commercial), mais interdiction de redistribuer les fichiers d'animation seuls. Pas de crédit obligatoire.

| Animation Mixamo | Utilisée comme |
|---|---|
| Rifle Idle (regarde autour) | Idle |
| Rifle Idle | WeaponRest |
| Jumping Over Into Combat | Vault |
| Jump Away | Dive |
| Dying | Death |
| Prone Firing Rifle | ProneFire |
| Prone Forward | ProneCrawl |
| Taking Cover Idle | CoverStand |
| Cover Idle | CoverLow |
| Stand Cover To Look | CoverPeek |

---

## 8. 3dassets.dev — https://3dassets.dev (CC0 selon le catalogue, modèles générés par IA)

Décision du 08/12 : ne plus utiliser ce site (trop cartoon). Ces fichiers sont encore dans le dépôt.

| Asset | Fichier du jeu |
|---|---|
| Armoured Column and Field Camp — Supply Truck | `camion_ravitaillement.glb` (camion du convoi) |
| Armoured Column and Field Camp — Armoured Car | `voiture_blindee.glb` (voiture de guerre) |
| Armoured Column and Field Camp — Wheeled APC | `transport_blinde.glb` |
| Korean Hanok Village — Market Stall with Awning | non converti, pas utilisé |

---

## 9. Faits pour le jeu (pas de source externe)

Modèles construits par code ou par script Blender dans le dépôt. Seules leurs textures viennent de Poly Haven (section 2).

- Terrain, routes, rivière, ponts, poste de contrôle, arbres procéduraux : code du jeu.
- Maisons africaines (`TOOLS/blender/maisons_africaines.py`), cases en chaume du village, bâtiments de ville (église, hôpital, école, mairie, immeubles, boutiques, station-service, château d'eau, kiosque, centre de santé) et intérieurs.
- Camp de déplacés (tentes, abris en bâche, latrines, point d'eau).
- Véhicules de ville (moto, pick-up, taxi, 4x4), barques et pirogues, remorque du convoi.
- Animations du soldat faites à la main par script (StandToProne, ProneToStand, ProneIdle, HitReaction, Run…) et animations Garde / Frappe / Saut de l'humain.
- Rig du Human ZBuilder (squelette 52 os) fait par Claude.
- Son de tir `ASSETS/sons/tir_fusil.wav` (appli Test Personnages v0.11) : entièrement synthétisé par le script `modeles_3d/soldats_variantes/scripts/son_tir.py` (bruit + basses + écho, aucun enregistrement extérieur). Placé dans le domaine public : **CC0 1.0**, aucun crédit obligatoire.
- Soldats peau noire (40 variantes, gilet tactique, animations arme à deux mains) : scripts dans `modeles_3d/soldats_variantes/scripts/`, à partir du Human ZBuilder (section 5).

### Captures de mouvement CMU — http://mocap.cs.cmu.edu (copie BVH : github.com/una-dinosauria/cmu-mocap)

Base de captures de mouvement de Carnegie Mellon University. Utilisée (reciblée par `personnages_pnj/scripts/retarget.py` et `guerre.py`) pour les 27 animations de guerre des PNJ et des soldats (panique, se cacher, pleurer, courir…). Licence CMU : utilisation libre, y compris dans un jeu commercial ; **interdit de revendre ou redistribuer les données de capture elles-mêmes**. Crédit non obligatoire mais demandé : « The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. »

---

## 10. Texte de crédits obligatoires à mettre dans le jeu

> « AK47 Model with PBR Texture » par 3DHArt (Sketchfab), licence CC BY 4.0
> « AK-47 » par Quantek Studio (Sketchfab), licence CC BY 4.0
>
> Si utilisés : « Stylized Ak 47 low Poly » par RETENEIZER (Sketchfab), CC BY 4.0 · « Axe stylized psx/ps1 » par martlab (Sketchfab), CC BY 4.0
>
> Remerciements (non obligatoires) : Poly Haven (CC0), Lucian Pavel pour la machette (OpenGameArt, CC0), Tsvetomir Georgiev pour Human ZBuilder (TurboSquid), Mixamo (Adobe), Hyper3D Rodin, base de captures de mouvement CMU (mocap.cs.cmu.edu, financée par NSF EIA-0196217).

## PSP : bruits de pas (18/12)
- pas_herbe_0..3 : Kenney « Impact Sounds » (footstep_grass_000..003), CC0 1.0, via la copie du dépôt github.com/Boyquotes/kenney-impact-sounds-for-godot. Détail : PSP/outils/sons_libres/CREDITS_SONS.md.
- PSP, tirs : « Gunshot Sounds » (SKS réel, coupé), Vincent Sevedge, OpenGameArt.org, page CC0 mais fichier CC BY 3.0 → attribution à afficher. https://opengameart.org/content/gunshot-sounds
- PSP, tir actuel : Gunshot de Universfield (fichier fourni par dev, probablement Pixabay Content License, à confirmer sur la page d'origine).
- PSP, tir continu de Patrick : Machine Gun de Dragon Studio (fichier fourni par dev, probablement Pixabay, à confirmer).

## PSP v1.5 : véhicules (22/12)
- 4x4 militaire (repeint FARDC) : artie31, CC0, https://opengameart.org/content/soviet-military-off-road-vehicle
- Pick-up UAZ (repeint M23) : ANDREO12 (Sketchfab), publié par farcodev, CC BY 4.0, crédit obligatoire (déjà dans l'écran Crédits du jeu), https://opengameart.org/content/uaz-truck
- Honda CB750 : dépôt privé de dev GTA-BOMA-MAP, auteur et licence inconnus, à vérifier avant publication.

## PSP v1.6 (22/12)
- Barque : « Medieval Boat » d'AnyRPG (d'après « Simple wood boat »), CC0, https://opengameart.org/content/medieval-boat
- Bruits de moteur : « racing car engine sound loops » de domasx2, CC0, https://opengameart.org/content/racing-car-engine-sound-loops

## PSP : armes données par les FARDC (26/12)
- Scorpion : « Submachine gun (scorpion inspired) », Kutejnikov, CC BY 4.0, crédit obligatoire, https://opengameart.org/content/submachine-gun-scorpion-inspired
- Dragunov : « Various small arms », Tabasco, CC BY 3.0 ou CC0, https://opengameart.org/content/various-small-arms-assault-rifles-sniper-pistol
- VSS : « Soviet special sniper rifle 3D », GGBotNet, CC0, https://opengameart.org/content/soviet-special-sniper-rifle-3d
- Fusil à pompe : « Shotgun », MikeMoon, CC0, https://opengameart.org/content/shotgun-1
- Pistolet : loafbrr_1, CC0, https://opengameart.org/content/pistol-5
- Bombe : « Plastic bomb pack », Yughues (Nobiax), CC0, https://opengameart.org/content/plastic-bomb-pack
