#ifndef PERSO_H
#define PERSO_H
#include <psptypes.h>
/* Personnage MKM2 : couleurs de sommets (aucune texture), squelette animé par la puce graphique de la PSP
   (parties de 8 os au plus, GU_WEIGHTS), animations précalculées (matrices 3x4 par os et par image). */
typedef struct { u8 w[8]; u32 c; float nx, ny, nz; float x, y, z; } SommetPeau;   /* 36 octets */
typedef struct { u8 w[8]; float u, v; u32 c; float nx, ny, nz; float x, y, z; } SommetPeauT;   /* 44 octets, avec texture */
#ifndef PS2
typedef struct { u8 os[8]; u16 nb_os, nb_sommets, nb_index; s16 tex; void *s; u16 *index; u16 arme; } PartiePeau;   /* arme : 0 toujours visible, 1 fusil, 2 machette */
typedef struct { int w, niv; u32 *clut; u8 *px[4]; } TexPerso;
typedef struct { char nom[16]; u16 nb, ips, boucle, _r; float *m; } Clip;           /* m : nb x nb_os x 12 */
#else   /* PS2 (PS2/src/perso.c) : bandes de triangles déjà rangées pour le VU1, animations en 16 bits, textures et animations partagées par empreinte */
typedef struct { u8 os[8]; u8 nb_os, arme; s16 tex; const void *paquet; u16 qwc, quatre; int nb_tris; float densite; u32 _r; } PartiePeau;
typedef struct { int w, niv; u32 *clut; u8 *px[4]; } TexPerso;
typedef struct { char nom[16]; u16 nb, ips, boucle, _r; const s16 *m; float er, et; } Clip;
#endif
typedef struct Modele_ {
#ifdef PS2
	void *blob; float ep, eu; const TexPerso **tx; char *paresseux; u8 dort;   /* paresseux : fichier à relire au premier dessin quand la géométrie a été rendue (véhicules, char, barque) */
#endif
	int nb_parties, nb_os, nb_clips;
	PartiePeau *p; Clip *clips;
	int nb_tex, m3; TexPerso *tex;
	struct Modele_ *loin;   /* version allégée (LOD) : même squelette, animations et textures partagées ; 0 si aucune */
	struct Modele_ *proche; /* version détaillée de près (v0.8) : fichier complet à part (ses propres animations) ; 0 si aucune */
	int arme;               /* 24/12 : arme montrée quand le fichier contient les deux (glb_vers_psp.py --armes) */
	struct Modele_ *moyen;  /* v1.0 : version moyenne d'un modèle _v10 (9-16 m) ; son ->loin = version éloignée (> 16 m) */
} Modele;

int modele_charger(Modele *m, const char *chemin);
/* charge la version allégée de base (fichier _loin.mkm) ; ses animations et textures sont remplacées par celles de base */
int modele_charger_loin(Modele *base, const char *chemin);
/* v1.0 : version allégée (_v10_moyen / _v10_loin) d'un modèle _v10 : animations partagées avec ref,
   textures partagées quand elles sont identiques (sinon gardées) ; 0 si absente ou incompatible */
Modele *modele_charger_lod(const Modele *ref, const char *chemin);
/* 24/12 : tenue du M23, géométrie seule : les animations viennent de clips ; textures partagées avec autres[0..n-1] quand elles sont identiques */
int modele_charger_tenue(Modele *m, const char *chemin, const Modele *clips, const Modele *const *autres, int n);
int modele_clip(const Modele *m, const char *nom);
float clip_duree(const Modele *m, int clip);
/* dessine la pose (clip, temps en s) avec la matrice modèle déjà réglée par sceGum */
void modele_dessiner(const Modele *m, int clip, float t);
/* mélange de deux poses (transition douce) : k = 0 -> clip a, 1 -> clip b */
void modele_dessiner_melange(const Modele *m, int ca, float ta, int cb, float tb, float k);
/* 23/12 : coupe (coupe.c). Les os de « caches » (un bit par os) sont ramenés au point p, porté par l'os « os » (pose de repos) : ils disparaissent dans la coupe.
   À appeler avant modele_dessiner*, puis modele_couper(0, 0). */
typedef struct { unsigned long long caches; int os; float p[3]; } Coupe;
void modele_couper(const Coupe *c, int n);
void modele_os(const Modele *m, int ca, float ta, int cb, float tb, float k, int os, float *M);   /* matrice 3x4 d'un os ; k : part de cb */
/* 24/12 : s'accroupir (dev : croix bas). Le squelette descend de k x 0,42 m, les genoux plient, les pieds restent au sol ; marche avec toutes les animations.
   Pour les modèles à 54 os (Patrick, M23, FARDC). À appeler avant modele_dessiner*, puis modele_accroupir(0). */
void modele_alleger(Modele *m); void modele_accroupir(float k); void modele_simple(int oui);
#ifdef PS2
void modele_vider(Modele *m);                   /* ne garde que les animations */
void modele_endormir(Modele *m);               /* rend la géométrie et les textures ; elles reviennent au premier dessin ou par modele_reveiller */
void modele_reveiller(Modele *m);
int modele_teindre(Modele *d, const Modele *o, u32 (*f)(u32 c, float y, const void *u), const void *u);   /* copie dont les parties sans texture changent de couleur */
#endif
extern int perso_stat_tris, perso_stat_appels;
void perso_tex_oublier(void);   /* à appeler quand une autre texture a été chargée (carte, HUD) */
#endif
