# Lancer le jeu sur PC avec Godot (version de test)

1. Télécharger le projet : sur GitHub, dépôt TOBOSANA-TE, branche `menus-android`, bouton **Code > Download ZIP**
   (lien direct quand on est connecté : https://github.com/David-kini/TOBOSANA-TE/archive/refs/heads/menus-android.zip).
   Le zip fait environ 1,3 Go. Le décompresser dans un dossier simple, par exemple `C:\Jeux\MAKILA`.
2. Ouvrir **Godot 4.7** (la 4.4 et plus anciennes ne marchent pas), cliquer sur **Importer**, choisir le fichier
   `project.godot` du dossier, puis **Importer et modifier**. Si Godot propose de convertir le projet pour sa version : accepter.
3. La première ouverture importe tous les modèles et textures : compter 5 à 15 minutes sur une Intel HD 4600.
4. Appuyer sur **F5** (ou le triangle « Lancer le projet » en haut à droite). Le jeu démarre sur l'écran titre.

## Réglages conseillés pour l'Intel HD 4600
- Paramètres > Graphismes : **PC léger**.
- Le compteur FPS est affiché en haut à droite (images/s, minimum sur 2 s, durée d'une image, carte graphique).
  Touche F2 pour l'afficher ou le cacher, ou Paramètres > Graphismes.

## Touches (modifiables dans Paramètres > Touches (PC))
| Action | Touche par défaut (AZERTY) |
|---|---|
| Avancer / reculer / gauche / droite | Z / S / Q / D |
| Courir | Maj |
| Sauter (frein en voiture) | Espace |
| S'accroupir | C |
| Tirer / viser | Clic gauche / clic droit |
| Recharger | R |
| AK / machette | & (1) / é (2), ou la molette |
| Agir (parler, monter, descendre) | E |
| Caméra 1re / 3e personne | V |
| Sauvegarde rapide / charger | F5 / F9 (F8 arrête le jeu dans l'éditeur Godot) |
| Afficher les FPS | F2 |
| Pause | Échap (toujours) ou P |

Touches de test, non modifiables : F3 = avancer l'heure (Maj+F3 recule), F4 = cycle jour/nuit.
Pour changer une touche : Paramètres > Touches (PC), cliquer sur l'action, appuyer sur la nouvelle touche ou un bouton
de souris (Échap annule). Si la touche servait déjà, les deux actions échangent leurs touches. « Touches par défaut » remet tout.
