#ifndef PORTABLE_H
#define PORTABLE_H
#include <psptypes.h>
/* Version portable (navigateur, Android) : ce que systeme.c offre au dessin (gu_gl.c) et au jeu. */
/* --- écran */
void port_ecran(void);                 /* ouvre le dessin WebGL 2 sur la page */
void port_taille(int *l, int *h);      /* taille de l'image à dessiner, en points */
int  port_anisotropie(void);
void port_image_finie(void);           /* image terminée : réseau, puis attente de l'écran */
float gl_marge(void); float gl_rapport(void);   /* gu_gl.c : bande visible de chaque côté des 480 points, largeur / hauteur */
extern int gl_stat_appels, gl_stat_tris;
unsigned int gl_image(int w, int h, const void *rgba); void gl_texture_directe(unsigned int t);
/* --- commandes */
enum { APP_CLAVIER, APP_TACTILE, APP_MANETTE };
int  port_appareil(void);              /* ce dont le joueur se sert en ce moment */
int  port_regard(float *dx, float *dy);   /* souris ou doigt : angle à ajouter au regard depuis la dernière image (radians) ; 1 si le regard est libre (pas de retour à l'horizon) */
void port_appuyer(unsigned int boutons);  /* le jeu recevra cet appui à l'image suivante */
/* menus : 1 si le joueur vient de cliquer ou de toucher ce rectangle (points de la console) */
int  port_touche(int x, int y, int l, int h);
int  port_survole(int x, int y, int l, int h);   /* 1 si la souris vient de bouger dessus */
/* phrase d'aide « Croix : jouer   Rond : retour » : réécrite pour l'appareil et rendue cliquable ; 0 si ce n'en est pas une */
int  port_aide(int x, int y, const char *t, int e, u32 c, int align);
void port_posture(int accroupi);        /* le bouton propose alors « debout » */
void port_scene(int scene, int en_ligne, int conduite, int cine);   /* pour afficher les bons boutons tactiles */
#ifdef TEST_AUTO
int port_mission(void);                /* mission demandée par outils/essai.js (-DTEST_MISSION=port_mission()) */
#endif
/* --- réglages gardés avec les sauvegardes du navigateur */
enum { REG_REGARD, REG_IMAGE };        /* sensibilité (5 à 30, 10 = normal) ; image : 0 automatique, 1 fine, 2 économe */
int  port_reglage(int k); void port_regler(int k, int v);
int  port_quitter_possible(void);
/* --- réseau local (application Android seulement) */
int  port_udp_ouvrir(int port, char *ip, int n);   /* 0 si ouvert ; ip : adresse du téléphone */
void port_udp_fermer(void);
void port_udp_envoyer(u32 ip, int port, const u8 *b, int n);
int  port_udp_recevoir(u8 *b, int max, u32 *ip, u16 *port);   /* -1 : plus rien */
void lan_tour(void);                   /* lan.c : le travail du fil réseau de la PSP, une fois par image */
int  port_fichier_existe(const char *nom); u32 port_empreinte(const char *nom);
unsigned int port_jpeg(const char *nom);   /* image décodée par le navigateur : texture prête, 0 si absente */
#endif
