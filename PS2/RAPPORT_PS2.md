# Version PS2 de MAKILA (26/12)
Le code du jeu est celui de la version PSP (PSP/src, parties `#ifdef PS2`). PS2/ contient le moteur propre à la console.

- `src/gu_ps2.c`, `src/vu1.vsm` : sceGu/sceGum refaits, sommets par le VU1, textures en mémoire du GS (anneau).
- `src/monde.c`, `src/perso.c` : cartes .mkv et personnages .mkp, déjà rangés en paquets VIF par `outils/convertir.cpp`.
- `src/pak.c` : archive unique MAKILA.PAK (`outils/faire_pak.py`), lue sur disque, par Open PS2 Loader, ou à côté de l'ELF (mass:, host:).
- `src/systeme_ps2.c` : manette, carte mémoire (deux blocs alternés), modules IOP. `src/son.c` : audsrv, ADPCM, musique en flux.
- Mémoire : 32 Mo. Véhicules chargés par mission, dans la place laissée par la carte ; images des menus rendues pendant les missions. Reste au moins 1,1 Mo.

- Image (retour de dev, « flou ») : 640 x 448 au lieu de 512 x 448, filtre anti-scintillement en option (Image : nette ou douce, 12e octet d'OPTIONS.BIN), lettres et images des menus à la taille exacte de l'écran (`outils/images_ps2.py DOSSIER_POLICES DOSSIER_CONVERTI`, écrit aussi `src/police_ps2.h`), textures un tiers de niveau plus fines. Il reste 1,27 Mo de mémoire vidéo pour les textures. Essayé dans Play!, qui ne montre pas l'effet du filtre.

Construire : `make O=dossier` puis `outils/faire_iso.sh ELF PAK sortie.iso`. Données : convertir, convertir_sons.cpp, icone.py, images_ps2.py, puis faire_pak.py.
Essais : `outils/emulateur/essai_play.cpp` (émulateur Play! sans écran). Boutons = masques de bits.

Essayé dans Play! : missions 1 à 13 (joueur automatique, Patrick invulnérable, jeu accéléré), début de la 14 et de la patrouille, menus, pause, sauvegarde et reprise.
Pas essayé : vraie console, Open PS2 Loader, PCSX2, lancement par uLaunchELF, télé PAL. Pas de mode en ligne.
Pièges : V_FLUSHE obligatoire avant de changer les constantes du VU1 (invisible dans Play!) ; `initVersionCdvdfsv = 0x200` sinon blocage dans Play!.
