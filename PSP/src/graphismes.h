/* 28/12, demande de dev : réglage « Graphismes » des options (faible, normal, élevé), pour alléger le jeu sur les téléphones moins puissants.
   Dans PPSSPP, l'horloge du jeu ralentit avec le téléphone : les réglages automatiques (foule, herbe, détail) ne voient pas un téléphone lent. Ce choix-ci est donc fait par le joueur.
   « Normal » était l'image d'avant ce réglage ; depuis le 28/12 au soir, il a aussi les effets de realisme.c (comme « élevé »). Rien ici ne change les règles du jeu : ennemis, balles, portées et collisions sont les mêmes partout. */
#ifndef GRAPHISMES_H
#define GRAPHISMES_H
enum { GFX_FAIBLE, GFX_NORMAL, GFX_ELEVE, GFX_NB };
typedef struct {
	const char *nom, *aide;
	int images;              /* attente entre deux images, en rafraîchissements de l'écran : 1 = 60 images par seconde, 2 = 30 */
	float vue;               /* distance d'affichage au plus (m) ; la brume se referme avec elle */
	float detail_min, detail_max; int tris_haut, tris_bas;   /* détail du décor (monde.c) : baisse au-dessus de tris_haut triangles, remonte sous tris_bas */
	float perso;             /* multiplie les distances où un personnage passe à sa version légère */
	float ombre; int ombre_longue;   /* ombres des personnages : distance (m) ; 0 : seulement l'ombre sous les pieds */
	int foule, figurants;    /* habitants, puis combattants du fond de la bataille, dessinés en même temps au plus */
	float herbe_min, herbe_max;      /* herbe haute de la prairie */
	int lueur;               /* prairie : lueur du soir, qui relit toute l'image (lent sur un petit téléphone), poussières et braises */
	float particules;        /* feu, fumée, pluie */
	int realisme;            /* 28/12, realisme.c : reflets de l'eau, rayons, halo, courbe de cinéma, feuilles à contre-jour ; relit l'image comme la lueur de la prairie */
} Graphismes;
extern const Graphismes GRAPHISMES[GFX_NB], *gfx; extern int gfx_choix;
void gfx_choisir(int n);
#endif
