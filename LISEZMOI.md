# Sauvegarde complète du projet MAKILA (28/12/2026)

Copie des fichiers du projet, tels qu'ils étaient dans l'espace de travail Claude. Le code du jeu est dans les autres branches de ce dépôt (la plus récente : `psp-graphismes`).

| Branche | Contenu |
|---|---|
| `sauvegarde-1-documents` | scénarios, documents, notes du projet, images de référence, fichiers envoyés par dev |
| `sauvegarde-2-modeles-3d` | modèles 3D : héros, soldats, armes, véhicules |
| `sauvegarde-3-personnages` | personnages non joueurs : originaux Blender et toutes les versions pour le jeu |
| `sauvegarde-4-jeu-psp` | jeu PSP : versions complètes, prairie, sources |
| `sauvegarde-5-captures` | captures d'écran |
| `sauvegarde-6-autres-versions` | PC, PS2, Android, navigateur, applis de test |

Le jeu lui-même est dans d'autres branches :

| Branche | Contenu |
|---|---|
| `psp-graphismes` | code du jeu PSP le plus récent (28/12) |
| `morceaux-complet` | le jeu PSP complet du 28/12, `MAKILA_COMPLET.zip`, en 3 morceaux à recoller |
| `telecharger-mise-a-jour` | petites mises à jour du jeu |

## Télécharger une branche

Sur la page de la branche : bouton vert « Code », puis « Download ZIP ». Pour les grosses branches, mieux vaut un ordinateur :

    git clone --single-branch --depth 1 -b sauvegarde-3-personnages https://github.com/David-kini/TOBOSANA-TE.git

## Recoller un gros fichier

GitHub refuse les fichiers de plus de 100 Mo. Ils sont donc coupés en morceaux, dans un dossier `NOM.morceaux/` (`partie-00`, `partie-01`...). Il faut télécharger tous les morceaux, ouvrir une console dans ce dossier, puis :

- Windows (invite de commandes) : `copy /b partie-* NOM`
- Mac, Linux, Android (Termux) : `cat partie-* > NOM`

`NOM` est le nom du fichier d'origine, par exemple `MAKILA_PSP_complet.zip`. L'empreinte dans `sha256.txt` permet de vérifier le résultat : `certutil -hashfile NOM SHA256` sous Windows, `sha256sum NOM` ailleurs.
