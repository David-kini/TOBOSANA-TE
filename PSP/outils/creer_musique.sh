#!/bin/bash
# Musique fournie par dev (« Congo avenir ») -> data/musique_menu.bin (0 à 50 s) et data/musique_jeu.bin (1 min 10 à 2 min 50).
# Format : s16 petit-boutiste, mono, 22050 Hz, brut ; fondu d'entrée 0,5 s et de sortie 1,5 s (la lecture boucle).
cd "$(dirname "$0")/.."
S=outils/sons_libres/congo_avenir.mp3
ffmpeg -y -v error -ss 0 -t 50 -i $S -ac 1 -ar 22050 -af "afade=t=in:d=0.5,afade=t=out:st=48.5:d=1.5" -f s16le data/musique_menu.bin
ffmpeg -y -v error -ss 70 -t 100 -i $S -ac 1 -ar 22050 -af "afade=t=in:d=0.5,afade=t=out:st=98.5:d=1.5" -f s16le data/musique_jeu.bin
ls -l data/musique_*.bin
# hymne national (« Debout Congolais », fourni par dev), en entier : séquence d'ouverture, puis joué après la musique du jeu
ffmpeg -y -v error -i outils/sons_libres/debout_congolais.mp3 -ac 1 -ar 22050 -af "afade=t=in:d=0.5,afade=t=out:st=87:d=2" -f s16le data/musique_hymne.bin
