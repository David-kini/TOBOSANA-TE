# Sons réels libres de droits

| Fichiers | Source | Auteur | Licence |
|---|---|---|---|
| pas_herbe_0..3.wav, pas_dur_0..1.wav (convertis depuis footstep_grass_000..003.ogg, footstep_concrete_000..001.ogg) | Kenney « Impact Sounds » (copie dans https://github.com/Boyquotes/kenney-impact-sounds-for-godot, licence CC0-1.0 du dépôt) | Kenney (kenney.nl) | CC0 1.0 (domaine public, aucune attribution requise) |

Conversion : ffmpeg -ac 1 -ar 44100, puis outils/creer_sons.py (coupe à 0,5 s, fondu, normalisation).
Les tirs, rechargements et impacts restent synthétisés (aucun enregistrement réel libre vérifiable n'a pu être téléchargé).

| tir_sks_0/1.wav, tir_mosin_0.wav (coupés dans sks.wav / mosin.wav) | OpenGameArt « Gunshot Sounds » https://opengameart.org/content/gunshot-sounds (enregistrements réels d'un SKS, d'un Mosin Nagant, d'un CZ-52 et d'un fusil à pompe) | Vincent Sevedge (© 2009) | La page indique CC0 ; le fichier creativecommons.txt de l'archive indique CC BY 3.0. Par prudence on applique la plus stricte : attribution « Gunshot Sounds, Vincent Sevedge, OpenGameArt.org » (écran de crédits / page du jeu). |

**Tir actuel** : tir_universfield.wav = « Gunshot » de Universfield (fichier universfield-gunshot-352466.mp3, fourni par dev ; probablement Pixabay, licence Pixabay Content License : usage libre, y compris commercial, sans attribution obligatoire, mais pas de redistribution du son seul). Coupé à 0,6 s. Le tir de loin = même son filtré. Les enregistrements SKS/Mosin ci-dessus servent aux armes données par les FARDC (outils/sons_armes.py, 26/12) et, depuis le 28/12, au tir de l'AK de Patrick (celui de la prairie d'essai : tir_sks_0).

**Tir continu (Patrick)** : mitrailleuse_dragonstudio.wav = « Machine Gun » de Dragon Studio (fichier dragon-studio-machine-gun-653000.mp3 fourni par dev, probablement Pixabay : licence Pixabay Content License, à confirmer sur la page d'origine). 0-0,75 s rejoué tant qu'on tire, 0,80-1,0 s joué à l'arrêt. Le tir isolé des ennemis reste le « Gunshot » de Universfield.

**Voix de rechargement** : voix_recharge_pilipi_kuku_mokili.wav (« nazo kotisa masasi », lingala) = fichier « Pilipi Kuku Mokili - nazo kotisa, masasi » fourni par dev (probablement une voix générée ; source et licence à confirmer par dev). Remplace la voix de synthèse « Je recharge ! ».

**Voix de Patrick blessé (50 % de santé)** : voix_blesse_pilipi_kuku_mokili.wav (« kimisanga, nako kufa », lingala) = fichier fourni par dev (probablement une voix générée ; source et licence à confirmer). Remplace « Je suis touché… ».

**Répliques de Patrick** (outils/sons_libres/voix_patrick/) : tir_1.wav = « yo, kamata lisasi » (en tirant), bas_1.wav = « kimisanga, nako kufa » (santé ≤ 50 %). Fichiers fournis par dev, source et licence à confirmer. On peut ajouter tir_2..5.wav et bas_2..5.wav puis relancer outils/creer_sons.py : le jeu tire au hasard parmi celles qui existent.

**Répliques « aucun ennemi en vue »** (voix_patrick/cherche_1..5.wav) : cherche_1.wav = « Bo bima awa, maboma na bino, bilongi mabe » (lingala), fichier fourni par dev, source et licence à confirmer.

**Moteurs (v1.6)** : moteur_diesel_domasx2.wav et moteur_moto_domasx2.wav = « racing car engine sound loops » (loop_0 et loop_2) de domasx2, OpenGameArt.org, CC0, https://opengameart.org/content/racing-car-engine-sound-loops. Ralenti (camion, 4x4) ou accéléré (moto) et assourdi par outils/creer_sons.py.

**Cris de Mwamba (23/12, fin de la mission 7)** : cri_haeldb_9.wav, cri_haeldb_2.wav, cri_haeldb_5.wav = « Male Grunt/Yelling sounds » (3yell9, 3yell2, 3yell5) de HaelDB, OpenGameArt.org, CC0, https://opengameart.org/content/male-gruntyelling-sounds. Coupés par outils/sons_mwamba.py. gemi_haeldb_3.wav = 3grunt3 du même paquet. Les pleurs sont refaits à partir de cri_haeldb_5.wav et le battement de cœur est synthétisé, par le même script.

**Cris de Kalume, Bahati et Tshibangu (23/12, missions 6 et 7)** : cri_haeldb_2yell8.wav, cri_haeldb_2yell2.wav, cri_haeldb_3yell1.wav, cri_haeldb_3yell6.wav, cri_haeldb_2yell6.wav, cri_haeldb_2yell4.wav, du même paquet de HaelDB (CC0, même adresse). Coupés par outils/sons_mwamba.py.

**Bruits de la prairie d'essai (28/12)** : pas dans l'herbe = mêmes fichiers Kenney que plus haut (pas_herbe_0..3), moins de souffle ; pompe, changement d'arme, chargeur ôté et mis, culasse, herbe coupée : calculés par prairie/outils/sons.py, faits pour MAKILA. Copiés à la suite des autres par outils/heros/exporter_heros.py.
