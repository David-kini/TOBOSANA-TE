#include <malloc.h>
#include <pspsysmem.h>
/* MAKILA — L'Est n'oublie pas : version PSP (homebrew).
   Carte : village de Kivunda, territoire de Rutshuru (Nord-Kivu), juillet 2012.
   Patrick, civil de 20 ans, chasse les combattants du M23 qui occupent le village et protège les habitants.
   Graphismes « époque PSP » : couleurs de sommets, aucune texture (sauf la petite police 8x8), brouillard. */
#include <pspkernel.h>
#include <pspdisplay.h>
#include <pspgu.h>
#include <pspgum.h>
#include <pspctrl.h>
#include <psprtc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "callbacks.h"
#include "gu_base.h"
#include "perso.h"
#include "monde.h"
#include "lointain.h"
#include "prairie.h"
#include "hud.h"
#include "images_villes.h"
#include "son.h"
#include "campagne.h"
#define HUD_PANNEAU_H 0x8c241c16   /* 27/12 : fond des panneaux du HUD, bleu nuit translucide : haut et bas du dégradé */
#define HUD_PANNEAU_B 0x64181210
#include "feu.h"
#include "contenu.h"
#include "reseau.h"
#include "lan.h"

#ifdef PORTABLE
#define RAPPORT gl_rapport()             /* largeur / hauteur de l'image : plus large que la console sur un téléphone allongé */
#define NOM_VERSION (port_quitter_possible() ? "Version Android" : "Version web")
/* un clic ou un doigt sur la ligne la choisit et la valide ; la souris qui passe dessus la choisit */
static int zone_touche(int x, int y, int l, int h, u32 bouton) { if (port_touche(x, y, l, h)) { port_appuyer(bouton); return 1; } return port_survole(x, y, l, h); }
#define TOUCHER(x, y, l, h, agir) if (zone_touche(x, y, l, h, PSP_CTRL_CROSS)) { agir; }
#define TOUCHER_LISTE(x, y, l, pas, n, sel) for (int i_ = 0; i_ < (n); i_++) TOUCHER((x) - 14, (y) + i_ * (pas) - 2, l, pas, sel = i_)
static const char *const *port_commandes(void) {
	static const char *const C[3][4] = {
		{"Z Q S D ou W A S D : marcher     Maj : courir     Souris : regarder", "Clic gauche : tirer ou frapper     Clic droit : viser     R : recharger", "C : s'accroupir     A, E ou molette : changer d'arme", "P ou Échap : pause"},
		{"Pouce gauche : marcher, à fond : courir     Pouce droit : regarder", "Bouton rouge : tirer ou frapper, en glissant : tourner en même temps", "Autres boutons : viser, recharger, s'accroupir, changer d'arme", "En haut : pause et arme suivante"},
		{"Stick gauche : marcher, à fond : courir     Stick droit : regarder", "RT : tirer ou frapper     LT : viser     X : recharger", "B : s'accroupir     Y : changer d'arme", "Croix gauche ou droite : arme     Start : pause"}};
	return C[port_appareil()];
}
#else
#define RAPPORT (480.0f / 272.0f)
#define NOM_VERSION "Version PSP"
#define TOUCHER(x, y, l, h, agir)
#define TOUCHER_LISTE(x, y, l, pas, n, sel) {}   /* pas vide : sinon le « if » qui précède avalait la ligne suivante */
#endif

PSP_MODULE_INFO("MAKILA", 0, 1, 0);
PSP_MAIN_THREAD_ATTR(THREAD_ATTR_USER | THREAD_ATTR_VFPU);
PSP_HEAP_SIZE_KB(-2048);   /* mémoire laissée hors du tas : modules réseau de la PSP et piles des fils (menu de téléchargement) */

#define CIEL 0xffa09890          /* ABGR : ciel couvert (v1.1 : pluie qui menace) */
static unsigned int brume_v = 0xffa69e96;   /* ABGR (150,158,166) : égal à BRUME de construire_monde.py ; Mabila : fumée brune (104,96,92) */
#define BRUME brume_v
#define VUE 115.0f
#define LOD_PERSO 16.0f
#define LOD_SILHOUETTE 30.0f   /* 27/12 : au-delà, soldats et combattants passent à leur silhouette (data/*_silhouette.mkm, outils/silhouettes_mkm.py) */
#define LOD_PROCHE 9.0f   /* en deçà : modèle détaillé (~10 000 triangles) */   /* distance (m) où les personnages passent à leur version allégée */
#define PI 3.14159265f

/* ------------------------------------------------------------------ personnages */
enum { T_PATRICK, T_M23, T_CIVIL, T_FARDC };   /* v1.4 : T_FARDC = soldats alliés (Kivunda 2012) */
enum { E_CALME, E_ALERTE, E_PANIQUE, E_PEUR, E_MORT, E_SUIT, E_ABRI, E_SCRIPT };   /* v1.4 : suit Patrick, va se cacher à un point, piloté par une cinématique */
typedef struct { int arme, marche, course, tir, recharge, touche, mort; } ClipsSoldat;
typedef struct { int attente, marche, panique, course, peur, chute; } ClipsCivil;
typedef struct Perso_ {
	const Modele *m; int type;
	float x, y, z, a;
	int clip; float t; int clip_ant; float t_ant, melange;
	int pv, etat; float minuterie, tir_cd; int rafale;
	float bx, bz;           /* but de marche */
	float ox, oz;           /* point d'origine */
	float vit; float sang_t;   /* sang_t : temps depuis la mort (flaque de sang qui s'étend) */
	float touche;           /* temps restant de la réaction au tir */
	int abri; float cote_t, cote;   /* M23 : 0 cherche un abri, 1 y court, 2 en position ; pas de côté */
	/* v1.4 : missions de Kivunda 2012 */
	int k_suit;             /* rang dans le groupe qui suit Patrick (0 = ne suit pas) */
	float k_perdu;          /* secondes passées loin de Patrick alors qu'il doit le suivre */
	int k_prot;             /* habitant protégé : sa mort compte pour l'échec de la mission */
	int k_invuln;           /* ne peut pas mourir (personnage de l'histoire, ou Patrick pendant une cinématique) */
	int k_nom;              /* nom affiché au-dessus de la tête (indice + 1 dans k12_noms ; 0 = aucun) */
	int k_sourd;            /* M23 occupé (pillage) : ne repère pas Patrick tout seul */
	float k_sv; int k_sclip, k_sfin;   /* E_SCRIPT : vitesse, clip pendant le trajet, clip à l'arrivée */
	int k_mont; float k_mx, k_mz, k_ma;   /* monté sur l'engin k_mont - 1 (0 = à pied), position et orientation sur le plateau */
	struct Perso_ *k_vise;  /* M23 : cible imposée (leurre) */
	float k_ct; int k_ci;   /* M23 / FARDC : minuterie et indice de la cible choisie (-1 = Patrick) */
	int k_tenue;   /* 24/12 : tenue du combattant M23 (tenues.c) */
	int k_mach; float k_coup, k_pause;   /* 23/12 : M23 à la machette (machette.c) ; temps dans le coup en cours (0 = aucun), pause avant le suivant */
	float acc, taille;   /* 24/12 : accroupi (0 à 1) ; taille (0 = normale) */
	float k_h, k_l; int k_pote;   /* 24/12, enfants : hauteur et largeur du corps (0 = normales) ; numéro de l'écolier du groupe */
	float k_loin, k_ferme, k_at; int k_assaut, k_ap;   /* 24/12, M23 : distance à laquelle il reste (diminue avec le temps), pause entre deux réactions aux balles ; assaillant : temps avant la prochaine pause, phase */
	int k_heros;            /* 24/12 : il se sacrifie : il vise juste et ne tombe pas avant sa scène */
	float k_terre, k_degats, k_soin, k_repit; int k_chutes;   /* soldat allié : à terre depuis (s), coups encaissés, soins de Patrick, temps depuis la dernière balle, nombre de chutes */
	int k_couv, k_cyc; float k_cache, k_cherche, k_avance, k_retard, k_tirt;   /* M23 : abri (1 mur ou véhicule, 2 tronc), cycles, temps caché, recherche d'un angle de tir, avance, départ retardé, dernier tir */
	int k_coupe; float k_saigne;   /* 23/12 : coupé par la machette de Patrick (coupe.c) : bit 0 main, bit 1 corps ; temps depuis la coupe */
	float k_ax, k_az, k_v, k_tp, k_han, k_recul;   /* 27/12 (soldats.c) : place et temps à l'image précédente, vitesse réelle, jambes tournées, recul du dernier tir */
} Perso;

static Modele mod_patrick, mod_m23, mod_civ[6], mod_civ_hd[6]; static int nb_mod_civ;   /* v1.4 : indice 4 = fillette (fille.mkm ou, à défaut, garçon) */
static Modele mod_fardc; static int fardc_ok;   /* v1.4 : soldat FARDC (fardc.mkm ; à défaut le modèle M23) */
static Modele mod_patrick_hd, mod_m23_hd, mod_m23_v10, mod_patrick_v10;   /* versions détaillées de près (v0.8) */
static ClipsSoldat cs_patrick, cs_m23, cs_m23m, cs_fardc; static ClipsCivil cc[6];
#define MAX_PERSOS 48
static Perso persos[MAX_PERSOS]; static int nb_persos;
static Perso *patrick;

static void clips_soldat(const Modele *m, ClipsSoldat *c) {
	c->arme = modele_clip(m, "debout_arme"); c->marche = modele_clip(m, "debout_marche"); c->course = modele_clip(m, "debout_course");
	c->tir = modele_clip(m, "debout_tir"); c->recharge = modele_clip(m, "debout_changer_ar"); c->touche = modele_clip(m, "HitReaction");
	c->mort = modele_clip(m, "Death");
}
static void clips_civil(const Modele *m, ClipsCivil *c) {
	c->attente = modele_clip(m, "Attente"); c->marche = modele_clip(m, "Marche"); c->panique = modele_clip(m, "Panique");
	c->course = modele_clip(m, "Course"); c->peur = modele_clip(m, "Peur"); c->chute = modele_clip(m, "Chute_face");
}

static Modele mod_m23m;   /* 23/12 : combattant du M23 à la machette (facultatif : nb_parties = 0 s'il manque) */
static Modele mod_mwamba; static int cl_cri = -1, cl_sol = -1;   /* 23/12 : Mwamba vu de près (la bouche s'ouvre), chargé à la mission 7 ; facultatif */
static float plan_proche = 0.3f;   /* distance minimale visible ; plus courte quand on voit par les yeux de Mwamba (ses mains) */
static int cine_seuls;   /* scène où seuls les personnages filmés bougent : le reste de la carte attend */
static int groupe_serre;   /* cinématique avec six combattants tout près : modèle moyen pour chacun, et aucun n'est écarté du champ */
static float ecart_angle(float a, float b);
#include "soldats.c"   /* 27/12 : les personnages de la prairie, à la place des soldats d'avant */
#include "tenues.c"   /* 24/12 : singlet, torse nu, chapeau : plusieurs allures de M23 */
static void a_la_machette(Perso *p); static void au_fusil(Perso *p);
static const ClipsSoldat *cs_ennemi(const Perso *p) { return p->k_mach ? &cs_m23m : &cs_m23; }
static void jouer(Perso *p, int clip) {
	if (p->clip == clip) return;
	p->clip_ant = p->clip; p->t_ant = p->t; p->melange = 1.0f;
	p->clip = clip; p->t = 0;
	if (so_ok && p->acc > 0.5f && p->m && p->m->rang && (clip == cs_m23.mort || clip == cs_m23m.mort)) p->t = SO_MORT_GENOU;   /* il avait un genou à terre : il ne se relève pas pour tomber */
}

static int i_hash(int v) { v ^= v >> 7; v *= 2654435761u; return v ^ (v >> 13); }
static float alea(void) { return (rand() & 0xffff) / 65535.0f; }
static float angle_vers(float dx, float dz) { return atan2f(dx, dz); }
static float ecart_angle(float a, float b) { float d = fmodf(b - a + 3 * PI, 2 * PI) - PI; return d; }
static void tourner_vers(Perso *p, float cible, float vitesse, float dt) {
	float d = ecart_angle(p->a, cible), m = vitesse * dt;
	p->a += d > m ? m : d < -m ? -m : d;
}

/* ------------------------------------------------------------------ effets : traçantes et éclairs */
typedef struct { float ax, ay, az, bx, by, bz, vie; u32 c; } Trace;
#define MAX_TRACES 96
#define TRACE_PATRICK 0x6890c8e8   /* couleur des tirs de Patrick */
#define TRACE_MITR 0xc030a0fe      /* mitrailleuse de l'hélicoptère : un trait doré jusqu'au sol */
#define TRACE_LASER 0xc02020ff     /* fusil laser : un trait rouge continu */
static Trace traces[MAX_TRACES];
static void ajouter_trace(float ax, float ay, float az, float bx, float by, float bz, u32 c) {
	for (int i = 0; i < MAX_TRACES; i++) if (traces[i].vie <= 0) {
		Trace *t = &traces[i]; t->ax = ax; t->ay = ay; t->az = az; t->bx = bx; t->by = by; t->bz = bz; t->vie = 0.07f; t->c = c; return;
	}
}

/* impacts : poussière (sol, murs) et sang */
typedef struct { float x, y, z, vx, vy, vz, vie; u32 c; } Part;
#define MAX_PARTS 160
static Part parts[MAX_PARTS];
static void impact(float x, float y, float z, int sang) {
	int n = sang ? 16 : 6;
	for (int i = 0, k = 0; i < MAX_PARTS && k < n; i++) if (parts[i].vie <= 0) {
		Part *p = &parts[i]; k++;
		p->x = x; p->y = y; p->z = z;
		p->vx = ((rand() & 255) / 128.0f - 1) * (sang ? 1.5f : 1.2f); p->vz = ((rand() & 255) / 128.0f - 1) * (sang ? 1.5f : 1.2f);
		p->vy = (rand() & 255) / 255.0f * (sang ? 2.6f : 2.5f);
		p->vie = (sang ? 0.5f : 0.35f) + (rand() & 255) / 255.0f * (sang ? 0.55f : 0.35f);
		p->c = sang ? 0xff1010b4 - ((rand() & 15) << 8) : 0xff46607c - ((rand() & 31) * 0x010101);
	}
	if (!sang) feu_nuage(x, y + 0.05f, z, ((rand() & 255) / 255.0f - 0.5f) * 0.6f, 0.5f + (rand() & 255) / 255.0f * 0.6f, ((rand() & 255) / 255.0f - 0.5f) * 0.6f, 0.10f, 0.55f + (rand() & 255) / 255.0f * 0.35f, 0x6088a4);   /* 27/12 : la balle soulève un peu de poussière */
	if (!sang) for (int i = 0, k = 0; i < MAX_PARTS && k < 3; i++) if (parts[i].vie <= 0) {   /* v1.1 : 3 étincelles chaudes, rapides, qui retombent vite */
		Part *p = &parts[i]; k++;
		p->x = x; p->y = y; p->z = z;
		p->vx = ((rand() & 255) / 128.0f - 1) * 2.2f; p->vz = ((rand() & 255) / 128.0f - 1) * 2.2f; p->vy = 1.0f + (rand() & 255) / 255.0f * 2.0f;
		p->vie = 0.16f + (rand() & 255) / 255.0f * 0.12f; p->c = 0xff40d8ff;
	}
}

/* ------------------------------------------------------------------ état du jeu */
enum { S_TITRE, S_INTRO, S_JEU, S_PAUSE, S_MORT, S_VICTOIRE, S_HYMNE, S_HISTOIRE, S_FIN, S_ARMES, S_CONTENU, S_LIGNE };   /* S_ARMES (fiche des armes, 24/12) : retirée le 26/12 à la demande de dev ; la place reste, la version web lit ces numéros */   /* v1.4 : S_HISTOIRE = intro historique (voix off), S_FIN = fin de la première partie */   /* S_HYMNE : séquence d'images avant l'intro, avec l'hymne */
static int scene = S_TITRE; static float temps_scene, dt_image = 1 / 60.0f;
static int munitions, reserve; static float recharge_t, dernier_coup, flash_rouge, marque_touche;
static int cible = -1; static int m23_restants, civils_touches;
#define CIVILS_MAX_M2 3   /* v1.3 : mission 02 : à la 3e personne civile touchée, la mission est perdue (retour au checkpoint) */
static int echec_civils;
static char message[96]; static float message_t;
#ifdef TEST_VILLE
static float ville_us, cpu_us, image_us;   /* mesures des essais (TEST_VILLE) */
#endif
static int voir_ips; static float ips_lisse = 60;
static float cam_x, cam_y, cam_z;
static float oe[3], ov[3];   /* caméra de la dernière image */
static float raf_t, raf_rejoue; static int en_raf;   /* son de tir continu */
#ifdef TEST_PORTRAIT
static int vue_fps = 0;
#else
static int vue_fps = 1;
#endif
 static float tangage, fov = 55.0f, t_bras; static int clip_bras;
/* couvert : 0 aucun, 1 obstacle bas (voiture, étal, muret) = accroupi, 2 mur = se pencher au coin pour tirer */
static int couvert, couvert_vu; static float oeil_h = 1.62f, pench_x, pench_z, roulis, cible_y = 1.4f;
static Modele mod_bras; static int bras_ok; static ClipsSoldat cs_bras;
/* armes en 1re personne : voir armes.c.
   28/12, dev : « prends les commandes de la prairie » : heros.c. À bord d'un véhicule et dans la vue à la 1re personne (options) : croix haut ou droite = arme suivante, gauche = arme précédente, bas = s'accroupir / se relever, SELECT = recharger. */
static Modele mod_bras_m, mod_bras_g; static int bras_m_ok, bras_g_ok, clip_bras_m, clip_bras_g;
static int arme, arme_voulue, grenades = 4, coup_fait, lance_fait; static float chg_t, coup_t, coup_cd, lance_t, secousse;
typedef struct { float x, y, z, vx, vy, vz, t; int actif; } Gren; static Gren grens[4];
#define MAX_BOUMS 6
typedef struct { float x, y, z, t, g; } Boum;   /* g : grosseur (0 = grenade ; obus : 1,9) */ static Boum boums[MAX_BOUMS];
static int accroupi; static float course_t;   /* accroupi : choisi par le joueur (croix bas) ; course_t : depuis quand le stick est poussé à fond */
/* 24/12, dev : facile, normal, difficile (choix à chaque nouvelle partie, dans les options et sur l'écran des niveaux) */
#ifdef TEST_DIFF
static int difficulte = TEST_DIFF;
#else
static int difficulte = 1;
#endif
typedef struct { const char *nom, *l1, *l2; float degats, precision, soin, attente, vagues; int pv, pertes; } Difficulte;
static const Difficulte DIFF[3] = {
	{"FACILE", "Les ennemis visent moins bien et sont moins nombreux.", "Patrick encaisse plus et récupère vite.", 0.6f, 0.65f, 3.0f, 1.4f, 0.75f, 90, 1},
	{"NORMAL", "La guerre telle qu'elle a été pensée.", "Il faut se mettre à couvert.", 1.0f, 1.0f, 5.0f, 1.0f, 1.0f, 135, 0},
	{"DIFFICILE", "Plus d'ennemis, plus résistants, qui visent juste.", "Rester debout à découvert, c'est mourir.", 1.25f, 1.2f, 7.0f, 0.75f, 1.3f, 165, 0}};
static int en_ligne;   /* partie en ligne (en_ligne.c) : ni objectif, ni sauvegarde ; les M23 y ont toujours le réglage DIFFICILE, le même pour tous */
#define DIF (&DIFF[en_ligne ? 2 : difficulte])
static int explosion_decor;   /* 24/12 : obus d'une cinématique : le bruit et le feu, personne n'est touché */
static int as_actif; static float as_x, as_z; static float as_g[4][2];   /* as_g : camp à quatre portes, k_assaut = 2 + numéro de la porte */   /* 24/12 : porte que les assaillants veulent atteindre (postes.c) */

static int k12_sans_ak;
static int k12_helico;   /* 26/12, soir : Patrick tire à la porte de l'hélicoptère (bataille.c) */
static int b_tues;       /* M23 abattus par Patrick pendant la grande bataille */
/* 28/12 : heros.c, inclus plus bas : le Patrick de la prairie d'essai, ses gestes, ses commandes et sa caméra */
#ifdef PORTABLE
enum { he_ok = 0 };
#else
static int he_ok;        /* data/heros*.bin sont là */
#endif
static int vue_choix;    /* options : 0 à l'épaule, 1 en recul, 2 tout près, 3 première personne (comme avant) */
#ifdef TEST_FICHIER   /* test : mission et étape lues dans ms0:/essai.txt (« mission=5 », « etape=2 ») : un seul programme pour tous les essais */
static int essai(const char *nom, int d) { char l[64]; int n = strlen(nom); FILE *f = fopen("ms0:/essai.txt", "r"); if (f) { while (fgets(l, sizeof l, f)) if (!strncmp(l, nom, n) && l[n] == '=') d = atoi(l + n + 1); fclose(f); } return d; }
#define TEST_MISSION essai("mission", 1)
#define TEST_ETAPE essai("etape", 0)
#endif
static int he_actif(void), he_vise_lunette(void), he_couche(void), he_montre(void), he_dessine(void);
static float he_cap_tir(void), he_cap_corps(void), he_yeux(void); static void he_neuf(void), he_habit(int soldat), he_canon(float *x, float *y, float *z), he_main(float *x, float *y, float *z), he_arrivee(const float *vers, float *ex, float *ey, float *ez), he_feu(float x, float y, float z, int sol), he_angles_tir(float *a, float *h);
static void b_rail(void); static int b_tir_helico(float bx, float by, float bz); static int b_fig_balle(float ax, float az, float *bx, float *by, float *bz); static int b_fig_visibles(Perso **l, float ex, float ez, float dx, float dz); static void b_fig_souffle(float x, float z, int de_patrick); static void b_charger(void); static void b_rendre(void); static void b_faisceau(float ex, float ez, float dx, float dz);
#include "armes.c"   /* 26/12 : table des armes, armes données par les FARDC */
#ifdef TEST_MEM
#include <malloc.h>
#endif
#include "visee.c"

static void annoncer(const char *m, float t) { strncpy(message, m, sizeof message - 1); message_t = t; }

static void blesser(Perso *p, int degats, float depuis_x, float depuis_z);
static int nb_m23_total;
/* v1.3 : la mission 02 (village de Mabila) a sa propre carte. Une seule carte en mémoire à la fois (tas 38 Mo) : on libère l'ancienne avant de charger l'autre. */
static Campagne camp;
static int carte_chargee = 1;
/* v1.4 : déclarations anticipées du module Kivunda 2012 (src/kivunda2012.c, inclus plus bas) */
static int k12_etape, k12_etape_depart, k12_sans_ak, k12_rail, k12_volant;   /* k12_volant : Patrick conduit (mission6.c) */
static void volant_degats(float d);
static void k12_souffle(float x, float z); static void k12_peupler(void); static void maj_rail(void); static void fil_reset(void); static void fil_maj(void);
/* v1.3 : six missions, une carte par mission (data/<carte>.mkw) ; une mission n'est proposée que si sa carte est livrée */
/* v1.4 : treize missions. 01 à 08 = première partie « Kivunda, juillet 2012 » (missions scriptées, src/kivunda2012.c) ;
   09 à 13 = les anciennes missions 02 à 06 (Mabila, camps, Goma, Pinga, Sud-Kivu), inchangées. L'ancienne mission 01 « Libère Kivunda »
   (peuplée par les points de la carte) reste dans le code : -DTEST_ANCIENNE_M1 la remet en mission 01. */
#define NB_MISSIONS CAMP_NB_MISSIONS
#define M_DL (NB_MISSIONS + 1)   /* case de la mission téléchargée en cours (mission_dl.c) */
#define M_LIGNE (NB_MISSIONS + 2)   /* case de la partie en ligne (en_ligne.c) */
#ifdef ANCIENNES_9_13       /* v1.6 : garde l'ancien déroulement des missions 09 à 13 (éliminer les M23 de la carte) */
#define K12_DERNIERE 8
#else
#define K12_DERNIERE NB_MISSIONS
#endif
/* 26/12, dev : « on ne saute pas d'étapes ». Les nouvelles missions gardent des numéros internes à la suite (14 à 18) pour ne rien décaler
   (sauvegardes, villes en ligne, voix) ; cette table donne l'ordre du jeu, et le rang affiché au joueur. Chapitres : voir CHAPITRES (kivunda2012.c). */
static const signed char ORDRE_JEU[NB_MISSIONS] = {19, 1, 2, 3, 4, 5, 6, 7, 14, 15, 16, 8, 17, 18, 9, 10, 11, 12, 13};
static int m_rang(int m) { for (int i = 0; i < NB_MISSIONS; i++) if (ORDRE_JEU[i] == m) return i; return m; }   /* numéro affiché ; 0 = le prologue (mission 19, la bataille d'ouverture) : les autres gardent leur numéro */
static const char *m_nom(int m) { static char b[24]; if (m_rang(m)) sprintf(b, "Mission %02d", m_rang(m)); else strcpy(b, "Prologue"); return b; }
static int m_suivante(int m) { int r = m_rang(m) + 1; return m >= 1 && m <= NB_MISSIONS && r < NB_MISSIONS ? ORDRE_JEU[r] : 0; }   /* 0 : dernière mission du jeu, ou mission téléchargée */
static int m_finie(u32 terminees, int m) { return terminees >> (m - 1) & 1; }
static int m_ouverte(u32 terminees, int m) { int r = m_rang(m); return r <= 1 || m_finie(terminees, m) || m_finie(terminees, ORDRE_JEU[r - 1]); }
#define DL_RANG(n) ((n) + NB_MISSIONS - 14)   /* les missions téléchargées ont été numérotées à partir de 14, après les treize premières */
#define ETAPE_V16 0x4000    /* missions 09-13 : marque les points de contrôle du nouveau scénario (les anciennes sauvegardes y rangeaient un masque de M23) */
#ifdef TEST_ANCIENNE_M1
#define K12(m) (((m) >= 2 && (m) <= K12_DERNIERE) || (m) == M_DL)
#else
#define K12(m) (((m) >= 1 && (m) <= K12_DERNIERE) || (m) == M_DL)
#endif
typedef struct { const char *mkw, *feux, *chargement, *texte, *objectif, *libere, *intro[2]; unsigned int brume; int civils_max; } InfoMission;
static InfoMission info[NB_MISSIONS + 3] = {   /* la case M_DL est remplie par mission_dl.c */
	[M_LIGNE] = {"data/goma.mkw", "data/goma_feux.bin", "Chargement de Goma...", "En ligne.", "En ligne", "", {0, 0}, 0xff968e8c, 0},
	[0] =
	/* index 0 : quartier d'essai « au couchant » (promenade libre, hors campagne ; -DTEST_BALADE y va directement) */
#ifdef ESSAI_PACK03   /* le même quartier avec les sols du pack 03 (-DESSAI_MAISON -DESSAI_PACK03 -DTEST_BALADE), outils/plan_pack03.py */
	{"data/pack03.mkw", "data/essai_maison_feux.bin", "Chargement du quartier...", "Essai pack 03.", "Promenade", "", {0, 0}, 0xffa69e96, 0},
#elif defined(ESSAI_PACK02)   /* le même quartier avec la végétation du pack 02 (-DESSAI_MAISON -DESSAI_PACK02 -DTEST_BALADE), outils/plan_pack02.py */
	{"data/pack02.mkw", "data/essai_maison_feux.bin", "Chargement du quartier...", "Essai pack 02.", "Promenade", "", {0, 0}, 0xffa69e96, 0},
#elif defined(ESSAI_PACK01)   /* essai à part (avec -DESSAI_MAISON -DTEST_BALADE) : quartier des maisons A à G, outils/plan_pack01.py ; absent du jeu normal */
	{"data/pack01.mkw", "data/essai_maison_feux.bin", "Chargement du quartier...", "Essai pack 01.", "Promenade", "", {0, 0}, 0xffa69e96, 0},
#elif defined(ESSAI_MAISON)   /* essai à part (avec -DTEST_BALADE) : scène isolée du prototype « maison A », outils/plan_essai_maison.py ; absent du jeu normal */
	{"data/essai_maison.mkw", "data/essai_maison_feux.bin", "Chargement de la maison...", "Essai maison A.", "Promenade", "", {0, 0}, 0xffa69e96, 0},
#else
	{"data/couchant.mkw", "data/couchant_feux.bin", "Chargement du quartier...", "Quartier d'essai.", "Promenade", "", {0, 0}, 0xff647c96, 0},
#endif
	{"data/kivunda.mkw", "data/kivunda_feux.bin", "Chargement de Kivunda...", "Mission 01 : La première résistance.", "Défends Kivunda", "Les premiers assaillants sont repoussés", {0, 0}, 0xffa69e96, 0},
	{"data/kivunda.mkw", "data/kivunda_feux.bin", "Chargement de Kivunda...", "Mission 02 : Protéger les habitants.", "Protège les habitants", "Les familles ont tenu", {0, 0}, 0xffa69e96, 0},
	{"data/kivunda.mkw", "data/kivunda_feux.bin", "Chargement de Kivunda...", "Mission 03 : Le char et la maison.", "Survis au char", "Les FARDC sont arrivés", {0, 0}, 0xff9a9490, 0},
	{"data/kivunda.mkw", "data/kivunda_feux.bin", "Chargement de Kivunda...", "Mission 04 : Le refus d'abandonner.", "Couvre l'évacuation", "Les enfants sont évacués", {0, 0}, 0xff9a9490, 0},
	{"data/mabila.mkw", "data/mabila_feux.bin", "Sur la route...", "Mission 05 : Le réveil.", "Reprends tes esprits", "Le convoi roule", {0, 0}, 0xff5c6068, 0},
	{"data/fuite.mkw", "data/fuite_feux.bin", "Sur la route...", "Mission 06 : La fuite sans fin.", "Protège le convoi", "Le groupe a atteint la forêt", {0, 0}, 0xff5c6068, 0},
	{"data/pinga.mkw", "data/pinga_feux.bin", "Dans la forêt...", "Mission 07 : Les hommes qui restent.", "Avance avec les soldats", "La colline est atteinte", {0, 0}, 0xffa0aa96, 0},
	{"data/camps.mkw", "data/camps_feux.bin", "La zone de regroupement...", "Mission 11 : La zone de regroupement.", "Rejoins le regroupement", "La colonne est arrivée", {0, 0}, 0xff8ea4b0, 0},
	{"data/mabila_ruines.mkw", "data/mabila_ruines_feux.bin", "Chargement de Mabila...", "Mission 14 : Les portes de l'église.", "Libère les habitants de Mabila", "L'église a tenu", {0, 0}, 0xff5c6068, 3},
	{"data/camps.mkw", "data/camps_feux.bin", "Chargement des camps...", "Mission 15 : Sous les tentes.", "Protège les camps de déplacés", "Les tentes ont tenu", {"Des milliers de déplacés se sont réfugiés à l'ouest de Goma.", "Les combattants du M23 approchent des camps."}, 0xff8ea4b0, 3},
	{"data/goma.mkw", "data/goma_feux.bin", "Chargement de Goma...", "Mission 16 : Traverser Goma.", "Sors les familles de Goma", "Les familles sont passées", {"La ville de Goma est sous tension.", "Les combattants tiennent les rues du centre."}, 0xff968e8c, 3},
	{"data/pinga.mkw", "data/pinga_feux.bin", "Chargement de Pinga...", "Mission 17 : La voix sur la colline.", "Fais passer le message radio", "Personne n'est resté derrière", {"Dans les collines de Pinga, les villages se vident.", "Il faut tenir les hauteurs."}, 0xffa0aa96, 3},
	{"data/sud_kivu.mkw", "data/sud_kivu_feux.bin", "Chargement de la rive du lac...", "Mission 18 : La dernière barque.", "Conduis les familles au lac", "Les barques sont parties", {"Sur la rive du lac, vers Minova, les familles attendent.", "Les combattants bloquent le port."}, 0xffc4baaa, 3},
	/* 26/12 : la fuite allongée et le camp assiégé (partie_camp.c) */
	{"data/passage.mkw", "data/passage_feux.bin", "Au bord du lac...", "Mission 08 : Les barques de la nuit.", "Traverse le lac de nuit", "Les deux barques ont passé", {0, 0}, 0xff30241a, 0},
	{"data/passage.mkw", "data/passage_feux.bin", "Sous la colline...", "Mission 09 : Le ventre de la colline.", "Traverse la grotte", "Le jour est revenu", {0, 0}, 0xff30241a, 0},
	{"data/fuite.mkw", "data/fuite_feux.bin", "Sur la piste...", "Mission 10 : La piste sous l'orage.", "Conduis sous l'orage", "Le camion a tenu jusqu'au bout", {0, 0}, 0xff30241a, 0},
	{"data/camp_siege.mkw", "data/camp_siege_feux.bin", "Le camp...", "Mission 12 : Derrière la clôture.", "Entre dans le camp", "Le camp ne se rend pas", {0, 0}, 0xff8ea4b0, 0},
	{"data/camp_siege.mkw", "data/camp_siege_feux.bin", "Le camp assiégé...", "Mission 13 : Les quatre portes.", "Défends les quatre portes", "Fin de la première partie", {0, 0}, 0xff8ea4b0, 0},
	/* 26/12, soir : la grande bataille d'ouverture (bataille.c), jouée avant tout le reste */
	{"data/prairie.mkw", "data/prairie_feux.bin", "La prairie de Kibati...", "Prologue : la prairie de Kibati.", "La bataille de Goma", "La prairie est reprise", {0, 0}, 0xff5a7ab0, 0},
};
static int balade, balade_haut; static Campagne camp_avant;   /* quartier d'essai : la campagne est mise de côté puis rendue telle quelle */
static int dl_en_cours, dl_echec, dl_sauv_avant; static void dl_sortir(void);   /* mission téléchargée : campagne mise de côté dans camp_avant */
static int mission_ok[NB_MISSIONS + 3] = {0, [1 ... NB_MISSIONS] = 1, [M_LIGNE] = 1};
_Static_assert(M_DL == CLIMAT_DL, "climat.h : CLIMAT_DL doit valoir M_DL");
static char mkw_charge[224] = "data/kivunda.mkw";   /* fichier de la carte en mémoire : deux missions qui le partagent ne le rechargent pas */
static float vue_m = VUE;   /* distance d'affichage du climat */
static int climat_ligne = 11;   /* mission dont la partie en ligne prend le ciel */
static void regler_climat(int m) {   /* pack 04 : ciel, lumière, visibilité et teintes de la mission */
	climat_choisir(m == M_LIGNE ? climat_ligne : m); brume_v = climat ? climat_lointain : info[m].brume; vue_m = climat ? climat->vue : VUE;
}
static void villes_verifier(void) {   /* missions dont la carte est lisible, livrée avec le jeu ou téléchargée ; à refaire après chaque passage dans le menu de téléchargement */
	contenu_villes(); for (int m = 0; m <= NB_MISSIONS; m++) if (m != 1) mission_ok[m] = contenu_present(info[m].mkw);
	mission_ok[M_LIGNE] = mission_ok[11]; contenu_modifie = 0;
}
static void ville_maisons(int carte);
static void b_rendre(void);   /* bataille.c */ static void habitants_ranger(void); static void habitants_revenir(void);   /* memoire.c */
#ifdef TEST_MEM   /* test : mémoire occupée à une étape du chargement */
static int bloc_libre(void) { int lib = 0; for (int p = 1 << 24; p >= 4096; p >>= 1) { void *volatile q = malloc(lib + p); if (q) { free(q); lib += p; } } return lib; }   /* 28/12 : volatile : sans lui, le compilateur supprimait la mesure et annonçait toujours 32 Mo */
static void mem_noter(const char *ou) { int lib = bloc_libre(); FILE *f = fopen("ms0:/mem.txt", "a"); if (f) { fprintf(f, "%s : occupé %d Ko, plus grand bloc libre %d Ko, vram libre %u Ko\n", ou, (int)mallinfo().uordblks / 1024, lib / 1024, gu_vram_libre() / 1024); fclose(f); } }
#else
#define mem_noter(ou)
#endif
static void charger_carte(int mission) {
	int voulue = (mission >= 1 && mission <= M_LIGNE && mission_ok[mission]) ? mission : (mission == 0 && balade && mission_ok[0]) ? 0 : 1;
	const char *fichier = contenu_data(info[voulue].mkw);   /* ville téléchargée, sinon data/ */
	if (!strcmp(fichier, mkw_charge)) { carte_chargee = voulue; regler_climat(voulue); return; }
	gu_fin_image();   /* on est au milieu d'une image : on la termine, on affiche l'écran de chargement, puis on rouvre une image vide */
	gu_debut_image(0xff000000); hud_debut(); hud_texte(240, 130, info[voulue].chargement, 1, 0xffffffff, 1); gu_fin_image();
	monde_liberer(); lointain_liberer(); monde_tex_oublier(); perso_tex_oublier(); visages_liberer();
	if (voulue != 19) b_rendre();   /* les modèles de la bataille d'ouverture partent AVANT la carte suivante : Kivunda ne tient pas en mémoire à côté d'eux */
	/* 27/12 : la bataille d'ouverture se passe sur la prairie (pr_*.c). Elle prend la place des habitants ; tout revient avec la carte suivante */
	if (pr_active) { pr_liberer(); gu_vram_reset(); }
	mem_noter("carte rendue");
	if (voulue == 19) { habitants_ranger(); mem_noter("habitants rangés"); if (pr_charger() != 0) { mission_ok[19] = 0; voulue = 1; fichier = "data/kivunda.mkw"; b_rendre(); gu_vram_reset(); } }
	if (voulue != 19) habitants_revenir();
	mem_noter(voulue == 19 ? "prairie" : "habitants");
	strcpy(mkw_charge, fichier);
	if (monde_charger(mkw_charge) != 0) {   /* fichier absent : retour à Kivunda */
		if (pr_active) { pr_liberer(); b_rendre(); habitants_revenir(); }
		monde_liberer(); monde_charger("data/kivunda.mkw"); mission_ok[voulue] = 0; voulue = 1; strcpy(mkw_charge, "data/kivunda.mkw");
	}
	lointain_charger(mkw_charge);
	ville_maisons(voulue); mem_noter(info[voulue].mkw);
	sceKernelDcacheWritebackAll();
	carte_chargee = voulue;
	regler_climat(voulue);
	gu_debut_image(0xff000000); hud_debut();
}
static void coupe_reset(void); static void ville_reset(void); static void ville_maisons(int carte); static void ville_alerte(float x, float z, float rayon);
static int ville_balle(float ax, float az, float *bx, float *by, float *bz, int de_patrick); static void ville_souffle(float x, float y, float z, int de_patrick); static int ville_visibles(Perso **l, float ex, float ez, float dx, float dz);
static void nouvelle_partie(void) {
	monde_ruine_reset();   /* la maison détruite en mission 03 est remise debout */
	/* 28/12 : il se voit maintenant tout le temps ; en ligne, il porte le treillis que les autres joueurs lui voient (mission 19 : b_charger s'en occupe) */
	if (he_ok && camp.mission != 19) { if (!en_ligne) he_habit(0); patrick_bras(en_ligne); }
	if (!bras_utiles(camp.mission)) bras_rendre();
	charger_carte(camp.mission); if (bras_utiles(camp.mission)) bras_prendre();
	if (he_ok && en_ligne) he_habit(1);
	feu_charger(contenu_data(info[carte_chargee].feux));   /* v1.3 : flammes animées, remises à neuf à chaque partie (fichier absent = aucun feu) */
	nb_persos = 0; m23_restants = 0; cine_seuls = 0; groupe_serre = 0; plan_proche = 0.3f; civils_touches = 0; cible = -1; couvert = 0; oeil_h = 1.62f; pench_x = pench_z = roulis = 0; cible_y = 1.4f;
	memset(traces, 0, sizeof traces); memset(parts, 0, sizeof parts); coupe_reset();
	int ic = 0;
	for (int i = 0; i < monde_nb_points && nb_persos < MAX_PERSOS; i++) {
		PointCarte *pt = &monde_points[i];
		if (pt->type == PT_LIEU) continue;
		if ((K12(camp.mission) || en_ligne) && pt->type != PT_DEPART) continue;   /* v1.4 : missions scriptées : population créée par le scénario */
		Perso *p = &persos[nb_persos++];
		memset(p, 0, sizeof *p);
		p->x = p->ox = p->bx = pt->x; p->z = p->oz = p->bz = pt->z; p->a = pt->a;
		p->y = monde_sol(p->x, p->z);
		p->t = alea() * 3.0f;
		if (pt->type == PT_DEPART) { p->type = T_PATRICK; p->m = &mod_patrick; p->pv = 100; p->clip = cs_patrick.arme; p->a = 0; patrick = p; }
		else if (pt->type == PT_M23) { p->type = T_M23; tenue_tirer(p); p->m = m23_modele(p, 0); p->pv = 100; p->clip = cs_m23.arme; m23_restants++; }
		else { p->type = T_CIVIL; p->m = &mod_civ[ic % nb_mod_civ]; p->vit = ic % nb_mod_civ; ic++; p->pv = 40; p->clip = cc[(int)p->vit].attente; }
		p->clip_ant = p->clip;
	}
	munitions = 30; reserve = 150; recharge_t = 0; dernier_coup = 10; flash_rouge = 0;
	nb_m23_total = m23_restants; arme = arme_voulue = 0; chg_t = 0; visee_couper(); visee_k = 0; grenades = 4; armes_fin();   /* v1.2 : tout repart de l'état de départ ; la campagne restaure ensuite son checkpoint */
	accroupi = 0; course_t = 0; memset(boums, 0, sizeof boums);
	if (K12(camp.mission) || en_ligne) k12_peupler();   /* en ligne : remet seulement à zéro ce qu'une mission a pu laisser */
	for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && !K12(camp.mission)) persos[i].pv = DIF->pv;
	ville_reset(); he_neuf();
	cam_x = patrick->x; cam_z = patrick->z - 4; cam_y = patrick->y + 2;
#ifdef TEST_VICTOIRE   /* test : un seul M23 reste (le plus proche) */
	{ int garde = -1; float dm = 1e9f;
	  for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23) { float dx = persos[i].x - patrick->x, dz = persos[i].z - patrick->z; if (dx * dx + dz * dz < dm) { dm = dx * dx + dz * dz; garde = i; } }
	  for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && i != garde) blesser(&persos[i], 999, 0, 0); }
#endif
}

/* ------------------------------------------------------------------ tir */
/* voix : une à la fois (attente entre deux répliques), volume et côté selon la position */
static float voix_attente;
/* sous-titres français des voix (dev, 19/12) : affichés en bas de l'écran tant que la réplique est dite */
static char sous_titre[110]; static float sous_titre_t;
static const char *texte_voix(int v) {
	switch (v) {
	case VOIX_M23_ALERTE: return "M23 : L'ennemi ! Là-bas !";
	case VOIX_M23_TIRE: return "M23 : Tirez ! Tirez sur lui !";
	case VOIX_M23_CONTOURNE: return "M23 : Contournez ! Vite !";
	case VOIX_RECHARGE: return "Patrick : Je recharge les balles.";
	case VOIX_ABRI: return "Patrick : Restez à l'abri !";
	case VOIX_BOKIMA: return "Fuyez ! Fuyez !";
	case VOIX_SECOURS: return "Au secours !";
	case VOIX_VICTOIRE: return "Patrick : Kivunda est libre.";
	case VOIX_VICTOIRE2: return "Patrick : Mabila est libre.";
	case VOIX_PTIR0: return "Patrick : Toi, prends cette balle !";
	case VOIX_PBAS0: return "Patrick : Je vais mourir !";
	case VOIX_PCHE0: return "Patrick : Sortez de là, je vous tue, sales visages !";
	default: return 0;
	}
}
static void dire(int v, float x, float z, float pause) {
	if (voix_attente > 0 || !patrick) return;
	if (v >= VOIX_M23_ALERTE && v <= VOIX_M23_CONTOURNE) return;   /* v1.3 : plus de voix de synthèse pour les ennemis (dev : « son robotique ») */
	float dx = x - patrick->x, dz = z - patrick->z, d = sqrtf(dx * dx + dz * dz);
	if (d > 70) return;
	float rx = -cosf(patrick->a), rz = sinf(patrick->a);
	son_jouer(v, d < 2 ? 1.0f : 1.0f - d / 85.0f, d < 2 ? 0 : -(dx * rx + dz * rz) / (d + 0.1f));
	voix_attente = pause;
	const char *t = texte_voix(v); if (t) { strncpy(sous_titre, t, sizeof sous_titre - 1); sous_titre_t = 2.6f; }
}

static void alerter(float x, float z, float rayon) {
	ville_alerte(x, z, rayon);
	for (int i = 0; i < nb_persos; i++) {
		Perso *p = &persos[i];
		if (p->etat == E_MORT) continue;
		float dx = p->x - x, dz = p->z - z;
		if (dx * dx + dz * dz > rayon * rayon) continue;
		if (p->type == T_M23 && p->etat == E_CALME) { p->etat = E_ALERTE; dire(VOIX_M23_ALERTE, p->x, p->z, 2.5f); }
		if (p->type == T_CIVIL && p->etat == E_CALME) {
			p->etat = E_PANIQUE; p->minuterie = 6 + alea() * 5;
			if (alea() < 0.5f) dire(alea() < 0.5f ? VOIX_BOKIMA : VOIX_SECOURS, p->x, p->z, 2.0f);
			float d = sqrtf(dx * dx + dz * dz) + 0.01f;
			p->bx = p->x + dx / d * 40; p->bz = p->z + dz / d * 40;
		}
	}
}

static void blesser(Perso *p, int degats, float depuis_x, float depuis_z) {
	if (p->etat == E_MORT || p->k_invuln) return;
	if (p == patrick && k12_volant && degats < 900) { volant_degats(degats * DIF->degats * 0.5f); return; }   /* au volant : c'est le camion qui prend */
#ifdef TEST_INVULN
	if (p == patrick) return;
#endif
	if (p == patrick && degats < 900) { degats = (int)(degats * DIF->degats + 0.5f); if (degats < 1) degats = 1; }
	p->pv -= degats;
#ifdef TEST_TIREUR
	if (p == patrick) { FILE *f = fopen("ms0:/coups.txt", "a"); if (f) { fprintf(f, "t=%.1f -%d de %.1f m pv=%d couvert=%d acc=%d\n", temps_scene, degats, sqrtf((depuis_x - p->x) * (depuis_x - p->x) + (depuis_z - p->z) * (depuis_z - p->z)), p->pv, couvert, accroupi); fclose(f); } }
#endif
	if (p->pv <= 0) {
		p->pv = 0; p->etat = E_MORT; p->sang_t = 0;
		if (p->type == T_M23) { jouer(p, cs_ennemi(p)->mort); m23_restants--; if (depuis_x == patrick->x && depuis_z == patrick->z) b_tues++; }
		else if (p->type == T_CIVIL) jouer(p, cc[(int)p->vit].chute);
		else jouer(p, cs_patrick.mort);
		p->melange = 0.3f;
		return;
	}
	if (p->type == T_M23) {
		if (p->k_ferme <= 0) { p->touche = p->k_mach ? 0.3f : 0.45f; p->k_coup = 0; p->k_ferme = 1.3f; }   /* 24/12 : coriace : une rafale ne le cloue plus sur place */
		if (!p->k_mach && !p->k_assaut) { p->k_avance = 0; if (p->k_couv && p->k_cache <= 0) p->k_cache = 1.3f; else if (!p->k_couv && p->abri == 2) p->abri = 0; }   /* touché, il se remet à couvert */
		if (p->k_mont) return; p->etat = E_ALERTE; if (p->touche > 0) p->a = angle_vers(depuis_x - p->x, depuis_z - p->z);
	}
}


/* ------------------------------------------------------------------ v1.2 : campagne, checkpoints, sauvegarde */
static Campagne camp; static int sauv_etat = SAUV_ABSENTE;   /* sauv_etat : SAUV_OK si une sauvegarde valide existe (lue au lancement ou écrite depuis) */
static float cp_notif; static int quitter;
static int morts_m23(void) { int k = 0, m = 0; for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23) { if (persos[i].etat == E_MORT) m |= 1 << k; k++; } return m; }
static int eliminations(void) { return nb_m23_total - m23_restants; }
/* photographie l'état à conserver (aucun pointeur) et, si demandé, l'écrit sur le Memory Stick */
static void capturer_checkpoint(int id, int ecrire) {
	camp.cp = id; camp.x = patrick->x; camp.z = patrick->z; camp.a = patrick->a;
	camp.pv = patrick->pv < 1 ? 1 : patrick->pv; camp.munitions = munitions; camp.reserve = reserve > 999 ? 999 : reserve; camp.arme = arme; camp.grenades = grenades;
	camp.morts = K12(camp.mission) ? (k12_etape | (camp.mission >= 9 ? ETAPE_V16 : 0)) : morts_m23(); camp.civils = civils_touches > 999 ? 999 : civils_touches;
	camp.etat = CAMP_ACTIVE; camp.etat_mission = MISSION_EN_COURS;
	if (ecrire) {
		int r = camp_sauver(&camp);
		if (r == SAUV_OK) sauv_etat = SAUV_OK; else annoncer(camp_message(r), 4);
	}
}
/* remet la mission dans l'état du dernier checkpoint : même chargement que « nouvelle partie », puis morts, position, santé, munitions, arme */
static void restaurer_checkpoint(void) {
	int ancien = K12(camp.mission) && camp.mission >= 9 && !(camp.morts & ETAPE_V16);   /* sauvegarde d'avant la v1.6 : la mission reprend à son début */
	k12_etape_depart = K12(camp.mission) && !ancien ? camp.morts & ~ETAPE_V16 : 0;
	nouvelle_partie(); if (dl_en_cours && carte_chargee != M_DL) { dl_echec = 1; return; }   /* carte téléchargée illisible : rien n'est écrit */
	if (ancien) { capturer_checkpoint(0, 1); cam_x = patrick->x; cam_z = patrick->z; cam_y = patrick->y + 1.6f; return; }
	int k = 0;
	if (!K12(camp.mission)) for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23) {
		if (camp.morts & (1 << k)) { Perso *q = &persos[i]; blesser(q, 999, 0, 0); q->t = 9; q->melange = 0; q->rafale = -1; }   /* les combattants déjà éliminés le restent (pas de munitions à reprendre) */
		k++;
	}
	if (!pr_active || pr_bord(camp.x, camp.z) < -3) { patrick->x = patrick->ox = camp.x; patrick->z = patrick->oz = camp.z; } patrick->a = camp.a;   /* sauvegarde de la bataille faite sur l'ancienne plaine : la place de l'étape */
	monde_pousser(&patrick->x, &patrick->z, 0.5f); patrick->y = monde_sol(patrick->x, patrick->z);
	patrick->pv = camp.pv; munitions = camp.munitions; reserve = camp.reserve; grenades = camp.grenades; arme = arme_voulue = camp.arme; chg_t = 0;
	if (K12(camp.mission)) { k12_sans_ak = camp.mission == 1 && k12_etape == 0; if (arme != A_AK && !arme_possedee(arme)) arme = arme_voulue = A_AK; if (k12_rail) maj_rail(); fil_reset(); fil_maj(); }
	civils_touches = camp.civils; tangage = 0; voix_attente = 0; cp_notif = 0; message_t = 0; sous_titre_t = 0; he_neuf();
	cam_x = patrick->x; cam_z = patrick->z; cam_y = patrick->y + 1.6f;
	camp.etat_mission = MISSION_EN_COURS;
}
static const char *texte_mission(int m) { return info[m < 1 || m > M_DL ? 1 : m].texte; }
static void commencer_mission(u32 terminees, int nouvelle_campagne, int mission) {   /* nouvelle partie / rejouer : état de départ = checkpoint 0, écrit tout de suite */
	u64 t; sceRtcGetCurrentTick(&t);
	camp_nouvelle(&camp, nouvelle_campagne ? (u32)t : camp.id, terminees); camp.mission = mission;
	k12_etape_depart = 0;
#ifdef TEST_ETAPE   /* test : démarrer une mission 01-08 à l'étape n */
	k12_etape_depart = TEST_ETAPE;
#endif
	nouvelle_partie();
#ifdef TEST_PREELIMINE   /* test : n combattants déjà éliminés au départ (pour atteindre un checkpoint vite) */
	{ int n = TEST_PREELIMINE; for (int i = 0; i < nb_persos && n > 0; i++) if (persos[i].type == T_M23) { blesser(&persos[i], 999, 0, 0); n--; } }
#endif
	if (dl_en_cours && carte_chargee != M_DL) { dl_echec = 1; return; }
	if (carte_chargee != camp.mission) camp.mission = carte_chargee;   /* carte absente : on reste à Kivunda */
	capturer_checkpoint(0, 1);
	cp_notif = 0; voix_attente = 0;
}
/* checkpoints 1, 2, 3 : 4, 8 et 12 combattants éliminés, enregistrés dès qu'aucun ennemi alerté n'est à moins de 40 m */
static void maj_checkpoints(float dt) {
	if (cp_notif > 0) cp_notif -= dt;
	if (K12(camp.mission) || patrick->etat == E_MORT || m23_restants == 0 || recharge_t > 0) return;   /* missions 01-08 : points de contrôle par étape (kivunda2012.c) */
	int e = eliminations(), seuil = nb_m23_total >= 13 ? 4 : 3, id = e / seuil > 3 ? 3 : e / seuil;   /* Kivunda (13) : 4, 8, 12 ; Mabila (10) : 3, 6, 9 */
	if (id <= camp.cp) return;
	for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT || q->etat == E_CALME) continue;
		float dx = q->x - patrick->x, dz = q->z - patrick->z; if (dx * dx + dz * dz < 40 * 40) return;
	}
	capturer_checkpoint(id, 1); cp_notif = 3.0f; son_jouer(SON_RECHARGE, 0.5f, 0);
}
static void valider_mission(void) {   /* vraie condition de victoire : plus aucun M23 */
	capturer_checkpoint(camp.cp, 0);
	camp.etat = CAMP_MISSION_TERMINEE; camp.etat_mission = MISSION_TERMINEE; camp.terminees |= 1u << (camp.mission - 1); camp.objectifs |= 1u << (camp.mission - 1);
	int r = camp_sauver(&camp); if (r == SAUV_OK) sauv_etat = SAUV_OK; else annoncer(camp_message(r), 4);
}

/* bouche du fusil (approximation : à droite et devant la poitrine) */
static void bouche(const Perso *p, float *x, float *y, float *z) {
	float fx = sinf(p->a), fz = cosf(p->a);
	if (p == patrick && !vue_fps && he_actif()) { he_canon(x, y, z); return; }   /* 28/12 : le vrai bout du canon */
	if (p == patrick && vue_fps) {
		float cp = cosf(tangage), sp = sinf(tangage);
		if (k12_helico) { *x = p->x + fx * cp * 1.5f - fz * 0.16f; *z = p->z + fz * cp * 1.5f + fx * 0.16f; *y = p->y + oeil_h - 0.19f + sp * 1.5f; return; }
		*x = p->x + pench_x + fx * cp * 1.05f - fz * 0.16f; *z = p->z + pench_z + fz * cp * 1.05f + fx * 0.16f; *y = p->y + oeil_h - 0.18f + sp * 1.05f;
		return;
	}
	if (p->m && p->m->rang) {   /* 27/12 : soldats de la prairie : vraie place du canon, debout ou un genou à terre ; cette fonction n'est appelée qu'au moment d'un tir */
		const int bas = p->acc > 0.5f && !p->k_mont; *x = p->x + fx * 0.63f - fz * 0.13f; *z = p->z + fz * 0.63f + fx * 0.13f; *y = p->y + (bas ? 1.0f : 1.47f); ((Perso *)p)->k_recul = 1; return; }
	*x = p->x + fx * 0.75f - fz * 0.12f; *z = p->z + fz * 0.75f + fx * 0.12f; *y = p->y + 1.38f;
	if (p == patrick) { *x += pench_x; *z += pench_z; *y += oeil_h - 1.62f; }
}

/* ------------------------------------------------------------------ v1.4 : première partie « Kivunda, juillet 2012 » */
/* coupures (coupe.c, plus bas) : utilisées aussi par les scènes de mort des missions 6 et 7 */
#define C_MAIN 1
#define C_CORPS 2
#define C_TETE 8   /* seulement la mort de Bahati (mission 7) */
#define C_BRAS 4   /* au coude : seulement dans les scènes de mort (missions 6 et 7) */
static void gicler(float x, float y, float z, float dx, float dz, int n, float v);
static void tacher(float x, float z, float r);
static void couper_membre(Perso *q, const Perso *av, int quoi, float dx, float dz);
static void couper_corps(Perso *q, const Perso *av, float dx, float dz);
static const float *couper_tete(Perso *q, const Perso *av, float dx, float dz);
#include "enfants.c"   /* 24/12 : tenues et corps des enfants */
#include "kivunda2012.c"

static void ligne_tir(int visee);   /* en_ligne.c */
#ifdef PORTABLE
static int va_actif(void);   /* vise_auto.c */
#endif
static void tir_patrick(int visee) {
#ifdef PORTABLE
	const int vise_main = va_actif() && visee_on, vise_seul = va_actif() && !visee_on && cible >= 0;   /* au doigt : le joueur vise lui-même, ou le jeu vise pour lui */
#else
	enum { vise_main = 0, vise_seul = 0 };
#endif
	if (en_ligne) { ligne_tir(visee); return; }
	if (k12_helico) { float hx, hy, hz; bouche(patrick, &hx, &hy, &hz); tir_degats = ARMES[A_MITR].degats; b_tir_helico(hx, hy, hz); return; }
	const Arme *w = &ARMES[arme]; tir_degats = w->degats;
	const int lunette = visee_lunette();
	float bx, by, bz; bouche(patrick, &bx, &by, &bz);
	alerter(patrick->x, patrick->z, w->bruit);
	{   /* Patrick prévient les habitants proches (au plus une fois toutes les 20 s) */
		static float dernier_abri = -30; float maintenant = temps_scene;
		if (maintenant - dernier_abri > 20 && w->bruit > 20)
			for (int i = 0; i < nb_persos; i++) {
				Perso *c = &persos[i];
				if (c->type != T_CIVIL || c->etat == E_MORT) continue;
				float dx = c->x - patrick->x, dz = c->z - patrick->z;
				if (dx * dx + dz * dz < 15 * 15) { voix_attente = 0; dire(VOIX_ABRI, patrick->x, patrick->z, 2.0f); dernier_abri = maintenant; break; }
			}
	}
	/* cible : celle verrouillée, sinon le M23 le plus proche dans un cône étroit devant */
	int t = cible; const int he_tire = he_actif(); const float cap = he_cap_tir();   /* 28/12 : vu par-dessus l'épaule, Patrick tire vers le point sous le viseur */
	if (t < 0) {
		float meilleur = 1e9f; float fx = sinf(cap), fz = cosf(cap);
		for (int i = 0; i < nb_persos; i++) {
			Perso *p = &persos[i];
			if (p->type != T_M23 || p->etat == E_MORT) continue;
			float dx = p->x - patrick->x, dz = p->z - patrick->z, d = sqrtf(dx * dx + dz * dz);
			if (d > w->portee + (vise_main ? 20 : 0) || d < 0.5f) continue;
			float c = (dx * fx + dz * fz) / d;
#ifdef PORTABLE   /* au doigt, bouton Viser : c'est l'ennemi sous le viseur qui est touché, pas le plus proche */
			if (vise_main) {
				float cote = sqrtf(c < 1 ? 1 - c * c : 0) * d, haut = p->y + 1.0f - 0.4f * p->acc - (patrick->y + oeil_h + tanf(tangage) * d);
				if (c < 0.9f || cote > 0.6f + d * 0.012f || fabsf(haut) > 1.2f + d * 0.012f) continue;
				if (cote / d < meilleur && monde_vue_libre(bx, by, bz, p->x, p->y + 1.3f - 0.5f * p->acc, p->z)) { meilleur = cote / d; t = i; }
				continue;
			}
#endif
			if (lunette) {   /* dans la lunette, la balle part au centre de la croix : c'est l'ennemi le plus près de l'axe qui est touché */
				float cote = sqrtf(c < 1 ? 1 - c * c : 0) * d, haut = p->y + 1.0f - 0.4f * p->acc - (patrick->y + oeil_h + tanf(tangage) * d);
				if (c < 0.9f || cote > 0.45f + d * 0.006f || fabsf(haut) > 1.0f + d * 0.006f) continue;
				if (cote < meilleur && monde_vue_libre(bx, by, bz, p->x, p->y + 1.3f - 0.5f * p->acc, p->z)) { meilleur = cote; t = i; }
				continue;
			}
			if (c < 0.975f) continue;
			if (d < meilleur && monde_vue_libre(bx, by, bz, p->x, p->y + 1.3f - 0.5f * p->acc, p->z)) { meilleur = d; t = i; }
		}
	}
	float ex, ey, ez; int arrive = 0;   /* arrive : 1 quelqu'un, 2 un véhicule */
	if (t >= 0) {
		Perso *p = &persos[t];
		float dx = p->x - patrick->x, dz = p->z - patrick->z, d = sqrtf(dx * dx + dz * dz);
		float chance = (visee ? w->cv : w->ch) - d / (visee ? w->dv : w->dh) + 0.10f * patrick->acc;   /* accroupi : plus stable */
		if (vise_main && arme == A_AK) chance = 0.95f - d / 220.0f;   /* bien visé, le tir de loin touche */
		if (chance < 0.15f) chance = 0.15f;
		if (d > w->portee) chance = 0;
		if (p->k_couv == 2 && p->acc > 0.5f) chance *= lunette ? 0.7f : 0.3f;   /* accroupi derrière un tronc */
		int vue = monde_vue_libre(bx, by, bz, p->x, p->y + 1.3f - 0.5f * p->acc, p->z);
		if (vue && alea() < chance) {
			blesser(p, arme == A_POMPE ? (int)(w->degats * (1 - d / (w->portee + 6))) : w->degats, patrick->x, patrick->z); marque_touche = 0.15f;   /* chevrotine : la gerbe s'ouvre, les dégâts baissent avec la distance */
			ex = p->x; ey = p->y + 1.1f - 0.45f * p->acc + alea() * 0.5f; ez = p->z; arrive = 1;
		} else {
			ex = p->x + (alea() - 0.5f) * 2.0f; ey = p->y + 0.5f + alea() * 1.8f; ez = p->z + (alea() - 0.5f) * 2.0f;
			if (he_tire) { const float v[3] = {ex, ey, ez}; he_arrivee(v, &ex, &ey, &ez); }   /* à côté : elle finit dans le sol ou le mur, derrière lui */
		}
	} else if (k12_tir_engin(bx, by, bz, &ex, &ey, &ez)) arrive = 2;   /* v1.4 : motos et char (missions 2012) */
	else if (he_tire) he_arrivee(0, &ex, &ey, &ez);
	else {
		const float loin = camp.mission == 19 ? 115 : 60; ex = bx + sinf(patrick->a) * loin; ez = bz + cosf(patrick->a) * loin; ey = by + (alea() - 0.4f) * 1.5f;
	}
	/* un civil sur la trajectoire ? */
	float sx = ex - bx, sz = ez - bz, L = sqrtf(sx * sx + sz * sz) + 0.001f;
	for (int i = 0; i < nb_persos && !vise_seul; i++) {   /* quand le jeu vise à sa place, le joueur n'est pas puni pour un habitant qui passe */
		Perso *p = &persos[i];
		if (p->type != T_CIVIL || p->etat == E_MORT) continue;
		float qx = p->x - bx, qz = p->z - bz, u = (qx * sx + qz * sz) / L;
		if (u < 0.5f || u > L) continue;
		float lat = fabsf(qx * sz - qz * sx) / L;
		if (lat < 0.35f && alea() < 0.5f) {
			blesser(p, 40, patrick->x, patrick->z); civils_touches++;
			annoncer("Attention ! Tu as touché un habitant.", 3);
			ex = p->x; ez = p->z; ey = p->y + 1.2f; arrive = 1; break;
		}
	}
	if (marque_touche < 0.14f && ville_balle(bx, bz, &ex, &ey, &ez, 1)) arrive = 1;
	if (he_tire) { he_feu(ex, ey, ez, !arrive); if (arrive == 1) impact(ex, ey, ez, 1); return; }   /* flamme, douille, traçante, terre qui vole : he_tirs.c */
	if (visee_k > 0) {   /* arme à l'œil : le trait part du canon, sous la ligne de mire (dessin seulement, le calcul du tir ne change pas) */
		bx += cosf(patrick->a) * 0.16f * visee_k; bz -= sinf(patrick->a) * 0.16f * visee_k; by += 0.12f * visee_k;
		if (t < 0 && visee_levee()) ey += sinf(tangage) * 60;   /* sans cible, l'impact suit le regard */
	}
	ajouter_trace(bx, by, bz, ex, ey, ez, arme == A_LASER ? TRACE_LASER : TRACE_PATRICK);
	if (arme == A_POMPE) for (int i = 0; i < 4; i++) { float o = 0.05f * sqrtf((ex - bx) * (ex - bx) + (ez - bz) * (ez - bz)); ajouter_trace(bx, by, bz, ex + (alea() - 0.5f) * 2 * o, ey + (alea() - 0.5f) * o, ez + (alea() - 0.5f) * 2 * o, TRACE_PATRICK); }
	if (marque_touche > 0.14f) impact(ex, ey, ez, 1);
	else { impact(ex, monde_sol(ex, ez) + 0.05f > ey - 1.5f ? monde_sol(ex, ez) + 0.05f : ey, ez, 0); }
}

static void def_tir(Perso *p, Perso *c); static void def_frapper(Perso *p, Perso *c);   /* defense.c */
static void tir_m23_sur(Perso *p, Perso *c) {   /* v1.4 : tir sur un soldat FARDC (ou un autre allié) */
	if (en_ligne) { def_tir(p, c); return; }
	float bx, by, bz; bouche(p, &bx, &by, &bz);
	float dx = c->x - p->x, dz = c->z - p->z, d = sqrtf(dx * dx + dz * dz);
	float chance = 0.3f * (1.0f - d / 60.0f); if (chance < 0.05f) chance = 0.05f;
	float ex, ey, ez;
	if (alea() < chance) { if (c->type == T_FARDC) allie_touche(c, 8 + rand() % 6); else blesser(c, 8 + rand() % 6, p->x, p->z); ex = c->x; ey = c->y + 1.2f; ez = c->z; }
	else { ex = c->x + (alea() - 0.5f) * 3; ez = c->z + (alea() - 0.5f) * 3; ey = monde_sol(ex, ez) + 0.05f; if (alea() < 0.4f) impact(ex, ey, ez, 0); }
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff);
	k12_trace_son(p->x, p->z, 1);
}
static void tir_m23(Perso *p) {
	if (en_ligne) { def_tir(p, patrick); return; }
	float bx, by, bz; bouche(p, &bx, &by, &bz);
	alerter(p->x, p->z, 45);
	if (patrick->k_invuln) {   /* cinématique : les balles passent à côté */
		float ex = patrick->x + (alea() - 0.5f) * 6, ez = patrick->z + (alea() - 0.5f) * 6;
		ajouter_trace(bx, by, bz, ex, monde_sol(ex, ez) + 0.05f, ez, 0xa040a0ff); k12_trace_son(p->x, p->z, 1); return;
	}
	float dx = patrick->x - p->x, dz = patrick->z - p->z, d = sqrtf(dx * dx + dz * dz);
	float chance = 0.36f * (1.0f - d / 60.0f) * DIF->precision;
	if (accroupi && !couvert) chance *= he_couche() ? 0.42f : 0.62f;   /* cible plus petite */
	if (patrick->vit > 4.0f) chance *= 0.5f; else if (patrick->vit > 0.5f) chance *= 0.8f;
	if (couvert) chance *= 0.45f;   /* seuls la tête et l'arme dépassent du couvert */
	if (chance < 0.04f) chance = 0.04f;
	float ex, ey, ez;
	if (patrick->etat != E_MORT && alea() < chance) {
		blesser(patrick, 7 + (rand() % 6), p->x, p->z); dernier_coup = 0; flash_rouge = 0.35f;
		
		ex = patrick->x; ey = patrick->y + 1.2f; ez = patrick->z;
		son_jouer(SON_TOUCHE, 0.8f, 0);
	} else {
		/* balles qui soulèvent la poussière autour de Patrick */
		ex = patrick->x + (alea() - 0.5f) * 4; ez = patrick->z + (alea() - 0.5f) * 4; ey = monde_sol(ex, ez) + 0.05f;
		{ float qx = ex + (ex - bx) * 0.4f, qy = ey, qz = ez + (ez - bz) * 0.4f; if (ville_balle(bx, bz, &qx, &qy, &qz, 0)) { ex = qx; ey = qy; ez = qz; } }   /* balle perdue */
		if (alea() < 0.5f) impact(ex, ey, ez, 0);
		if (d < 30 && alea() < 0.4f) son_jouer(SON_IMPACT, 0.5f, 0);
	}
	ajouter_trace(bx, by, bz, ex, ey, ez, 0xa040a0ff);
	if (alea() < 0.15f) dire(alea() < 0.6f ? VOIX_M23_TIRE : VOIX_M23_CONTOURNE, p->x, p->z, 4.0f);
	{   /* son : plus faible et plus sourd de loin, à gauche ou à droite selon la position */
		float rx = -cosf(patrick->a), rz = sinf(patrick->a);
		float pan = -(dx * rx + dz * rz) / (d + 0.1f);
		float vol = 1.0f - d / 110.0f;
		son_jouer(d < 25 ? SON_TIR : SON_TIR_LOIN, vol * (d < 25 ? 0.55f : 0.9f), pan);
	}
}

/* ------------------------------------------------------------------ logique */
/* se mettre à couvert : tout seul, en restant contre un mur, une voiture ou un étal.
   Obstacle bas : Patrick s'accroupit et se relève pour tirer (L ou R). Mur : en visant près d'un coin, il se penche. */
static void maj_couvert(Perso *p, int visee, int tire, float dt) {
	float nx, nz, tx, tz, bp, bm, h = 0;
	int c = 0;
	if (p->etat != E_MORT && p->vit < 4.0f && !k12_helico) h = monde_couvert(p->x, p->z, 0.9f, &nx, &nz, &tx, &tz, &bp, &bm);
	if (h > 0.6f) c = h < 1.75f ? 1 : 2;
	float but_oeil = 1.62f, but_px = 0, but_pz = 0, but_roulis = 0;
	int sortir = visee || tire;
	if ((c == 1 && !sortir) || (accroupi && !(c == 1 && sortir))) but_oeil = 1.02f;   /* accroupi derrière un muret : L ou R fait se relever pour tirer */
	if (he_actif()) but_oeil = he_yeux();   /* 28/12 : heros.c décide de la posture, abri compris */
	if (c == 2 && sortir) {
		/* regard vers le mur (ou le long) et coin à moins de 1,4 m : on se penche de ce côté */
		float fx = sinf(p->a), fz = cosf(p->a);
		float face = -(fx * nx + fz * nz);
		float cote = 0, bord = 9;
		if (bp < bm && bp < 1.4f) { cote = 1; bord = bp; } else if (bm < 1.4f) { cote = -1; bord = bm; }
		if (cote != 0 && face > -0.2f) {
			float l = bord + 0.45f; if (l > 1.3f) l = 1.3f;
			float qx = p->x + tx * cote * l, qz = p->z + tz * cote * l;
			monde_pousser(&qx, &qz, 0.25f);
			but_px = qx - p->x; but_pz = qz - p->z;
			float rx = -fz, rz = fx;   /* droite du joueur : pencher à droite = roulis négatif */
			but_roulis = -(but_px * rx + but_pz * rz) * 0.12f;
		}
	}
	float k = dt * 8; if (k > 1) k = 1;
	oeil_h += (but_oeil - oeil_h) * k; pench_x += (but_px - pench_x) * k; pench_z += (but_pz - pench_z) * k; roulis += (but_roulis - roulis) * k;
	couvert = c; p->acc = (1.62f - oeil_h) / 0.60f; if (p->acc < 0) p->acc = 0; if (p->acc > 1) p->acc = 1;
	cible_y = oeil_h - 0.25f; if (cible_y < 0.35f) cible_y = 0.35f;   /* hauteur de Patrick vue par les M23 (accroupi : caché derrière une voiture) */
	if (c && !couvert_vu && !k12_calme()) {
		couvert_vu = 1;
		annoncer(c == 1 ? "À couvert : L pour te relever et tirer." : "Contre le mur : L près d'un coin pour te pencher et tirer.", 4);
	}
}

#ifdef TEST_COUVERT
/* test : Patrick posé contre l'obstacle le plus proche du départ (1 = mur près d'un coin, 2 = voiture / étal), face à lui */
static void test_couvert(void) {
	Boite b, m; int n = monde_boite(0, &b), best = -1; float bd = 1e9f;
	for (int k = 0; k < n; k++) {
		monde_boite(k, &b);
		if (TEST_COUVERT == 1 ? b.h < 2.5f || b.hx < 2.0f : (b.h > 1.75f || b.hx < 0.6f || b.hz < 1.5f || b.hx > 1.4f)) continue;
		float dx = b.cx - patrick->x, dz = b.cz - patrick->z, d = dx * dx + dz * dz;
		if (d < bd) { bd = d; best = k; }
	}
	if (best < 0) return;
	monde_boite(best, &m);
	float lx = TEST_COUVERT == 1 ? m.hx - 0.8f : 0, lz = m.hz + 0.55f;
	patrick->x = m.cx + lx * m.c + lz * m.s; patrick->z = m.cz - lx * m.s + lz * m.c;
	patrick->y = monde_sol(patrick->x, patrick->z);
	float nx = m.s, nz = m.c;   /* normale locale +z en repère monde */
	patrick->a = angle_vers(-nx, -nz);
	for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23) persos[i].x += 300;   /* pas de combat pendant le test */
}
#endif

static float zone_morte(float a) { float s = a < 0 ? -1.0f : 1.0f, v = fabsf(a); return v < 0.25f ? 0.0f : s * (v - 0.25f) / 0.75f; }

/* ---- machette et grenades (v1.1) */
static void prendre_arme(int a) {   /* immédiat : le tir est possible dès que l'arme est montée (CHG_DUREE) */
	arme = arme_voulue = a; chg_t = CHG_DUREE; recharge_t = 0; coup_t = lance_t = 0; patrick->tir_cd = 0; if (he_actif()) return;   /* 28/12 : comme dans la prairie : il range l'arme et prend l'autre (he_armes.c), L reste L */
	visee_couper(); son_jouer(SON_VIDE, 0.5f, 0);
}
static void changer_arme(int sens) {   /* marche aussi pendant un rechargement, qui est alors abandonné */
	if (lance_t > 0 && !lance_fait) return;   /* la grenade part d'abord */
	int k = 0; while (k < NB_ARMES - 1 && ORDRE[k] != arme) k++;
	for (int n = 1; n < NB_ARMES; n++) { int a = ORDRE[(k + sens * n + NB_ARMES * 2) % NB_ARMES]; if (arme_possedee(a)) { prendre_arme(a); return; } }
}
#include "coupe.c"   /* 23/12 : main et corps coupés, sang au sol */
static void frapper(Perso *p) {   /* coup de machette : tout ce qui est à moins de 2,3 m devant */
	float fx = sinf(p->a), fz = cosf(p->a); int touche = 0;
	for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i];
		if (q == p || q->etat == E_MORT || (q->type != T_M23 && q->type != T_CIVIL)) continue;
		float dx = q->x - p->x, dz = q->z - p->z, d = sqrtf(dx * dx + dz * dz);
		if (d > 2.3f || d < 0.01f || (dx * fx + dz * fz) / d < 0.55f) continue;
		if (q->type == T_M23) {
			Perso av = *q; blesser(q, 70, p->x, p->z); marque_touche = 0.15f;
			if (COUPE_ACTIVE && !q->k_mont && !q->k_invuln) { if (q->etat == E_MORT) couper_corps(q, &av, dx / d, dz / d); else if (!(q->k_coupe & C_MAIN)) couper_main(q, &av, dx / d, dz / d); }
		}
		else { blesser(q, 40, p->x, p->z); civils_touches++; annoncer("Attention ! Tu as touché un habitant.", 3); }
		if (!COUPE_ACTIVE || !q->k_coupe) impact(q->x, q->y + 1.2f, q->z, 1);   /* sinon le sang part de la coupe */
		touche = 1;
	}
	if (touche || !he_actif()) son_jouer(touche ? SON_IMPACT : SON_SWISH, touche ? 0.9f : 0.4f, 0);   /* le sifflement de la lame : he_tirs.c */
}
static void lancer_grenade(Perso *p) {
	for (int i = 0; i < 4; i++) if (!grens[i].actif) {
		Gren *g = &grens[i]; float ca = cosf(tangage), fx = sinf(p->a) * ca, fy = sinf(tangage), fz = cosf(p->a) * ca;
		g->x = p->x + fx * 0.6f; g->y = p->y + oeil_h - 0.15f + fy * 0.6f; g->z = p->z + fz * 0.6f; if (he_actif()) he_main(&g->x, &g->y, &g->z);
		g->vx = fx * 13; g->vy = fy * 13 + 3.5f; g->vz = fz * 13; g->t = 2.4f; g->actif = 1; return;
	}
}
static float souffle_r = 7, souffle_d = 160;   /* grenade ; la bombe les change le temps de son explosion */
static void exploser(float x, float y, float z) {
	if (!ennemi_explose) k12_souffle(x, z);   /* v1.5 : grenade contre motos et pick-up */
	for (int i = 0; i < MAX_BOUMS; i++) if (boums[i].t <= 0 || i == MAX_BOUMS - 1) { boums[i] = (Boum){x, y, z, 0.001f, souffle_r > 8 ? 1.5f : 1}; break; }
	feu_explosion(x, y, z, souffle_r > 8 ? 1.5f : 1);   /* 27/12 : boule de feu et fumée en textures douces (feu.c) ; boums ne sert plus qu'au souffle et aux repères */
	float dp = sqrtf((x - patrick->x) * (x - patrick->x) + (z - patrick->z) * (z - patrick->z));
	son_jouer(SON_BOUM, dp < 70 ? 1.0f - dp / 90.0f : 0.2f, 0);
	if (dp < 30) { float s = 1.0f - dp / 30.0f; if (s > secousse) secousse = s; }
	for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i];
		if (q->etat == E_MORT || explosion_decor) continue;
		float dx = q->x - x, dz = q->z - z, d = sqrtf(dx * dx + dz * dz + 0.25f);
		float R = souffle_r - (q == patrick ? 1.0f : 0);
		if (d > R) continue;
		int dmg = (int)(souffle_d * (1 - d / R)); if (!monde_vue_libre(x, y + 0.4f, z, q->x, q->y + 1.0f, q->z)) dmg /= 3;
		if (dmg <= 0) continue;
		if (q == patrick) { blesser(q, dmg > 90 ? 90 : dmg, x, z); dernier_coup = 0; flash_rouge = 0.45f; }
		else if (q->type == T_M23) { blesser(q, dmg, x, z); if (!ennemi_explose) marque_touche = 0.2f; }
		else if (q->type == T_CIVIL) { blesser(q, dmg, x, z); if (!ennemi_explose) civils_touches++; }
		else if (q->type == T_FARDC) blesser(q, dmg, x, z);
	}
	ville_souffle(x, y, z, !ennemi_explose);
	for (int i = 0, k = 0; i < MAX_PARTS && k < 48; i++) if (parts[i].vie <= 0) {
		Part *p = &parts[i]; k++;
		float a = (rand() & 255) / 255.0f * 6.2832f, v = 1.5f + (rand() & 255) / 255.0f * 4.5f;
		p->x = x; p->y = y + 0.3f; p->z = z; p->vx = cosf(a) * v; p->vz = sinf(a) * v; p->vy = 1.0f + (rand() & 255) / 255.0f * 6.0f;
		p->vie = 0.6f + (rand() & 255) / 255.0f * 0.6f;
		p->c = (k & 3) == 0 ? 0xff606870 : (k & 3) == 1 ? 0xff3070d0 : (k & 3) == 2 ? 0xff1858f0 : 0xff5a7aa8;
	}
}
static void maj_armes(Perso *p, u32 appuye, float dt) {
	if (chg_t > 0) { chg_t -= dt; if (chg_t < 0) chg_t = 0; }
	if (armes_annonce > 0 && !cine_actif && (armes_annonce -= dt) < 5) { armes_annonce = 0; annoncer(he_ok ? "Les FARDC t'ont donné leurs armes ! Croix haut : changer, maintenir : choisir" : "Les FARDC t'ont donné leurs armes ! Gauche / Droite : changer d'arme", 6); }
	if (coup_cd > 0) coup_cd -= dt;
	if (arme == 1 && !he_actif() && chg_t <= 0 && coup_t <= 0 && coup_cd <= 0 && (appuye & PSP_CTRL_RTRIGGER)) { coup_t = 0.45f; coup_cd = 0.65f; coup_fait = 0; son_jouer(SON_SWISH, 0.7f, 0.1f); }
	if (coup_t > 0) { float u = 1 - coup_t / 0.45f; coup_t -= dt; if (!coup_fait && u > 0.4f) { coup_fait = 1; frapper(p); } }
	if (arme == 2 && chg_t <= 0 && lance_t <= 0 && grenades > 0 && (appuye & PSP_CTRL_RTRIGGER)) { lance_t = 0.9f; lance_fait = 0; son_jouer(SON_VIDE, 0.6f, 0); }
	if (lance_t > 0) {
		float u = 1 - lance_t / 0.9f; lance_t -= dt;
		if (!lance_fait && u > 0.4f) { lance_fait = 1; lancer_grenade(p); grenades--; }
		if (lance_t <= 0 && grenades <= 0) { annoncer("Plus de grenades.", 2); changer_arme(1); }
	}
	if (charge.posee) charge.t += dt;
	if (arme == A_BOMBE && chg_t <= 0 && coup_cd <= 0 && (appuye & PSP_CTRL_RTRIGGER)) {
		coup_cd = ARMES[A_BOMBE].cadence;
		if (!charge.posee) {   /* posée au sol, juste devant */
			float x = p->x + sinf(p->a) * 1.4f, z = p->z + cosf(p->a) * 1.4f; monde_pousser(&x, &z, 0.2f);
			charge.posee = 1; charge.x = x; charge.z = z; charge.y = monde_sol(x, z); charge.a = p->a; charge.t = 0; bombes--; chg_t = CHG_DUREE; son_jouer(SON_IMPACT, 0.4f, 0);
			annoncer("Bombe posée. Éloigne-toi de plus de 11 m, puis R.", 3);
		} else {
			charge.posee = 0; message_t = 0; souffle_r = 11; souffle_d = 320; exploser(charge.x, charge.y + 0.2f, charge.z); souffle_r = 7; souffle_d = 160; alerter(charge.x, charge.z, 90);
			if (bombes <= 0) { annoncer("Plus de bombes.", 2); changer_arme(1); } else chg_t = CHG_DUREE;
		}
	}
}
static void maj_grenades(float dt) {
	for (int i = 0; i < 4; i++) {
		Gren *g = &grens[i]; if (!g->actif) continue;
		g->t -= dt; g->vy -= 14 * dt;
		float nx = g->x + g->vx * dt, ny = g->y + g->vy * dt, nz = g->z + g->vz * dt;
		float sol = monde_sol(nx, nz) + 0.07f;
		if (ny < sol) { ny = sol; g->vy = -g->vy * 0.35f; g->vx *= 0.6f; g->vz *= 0.6f; if (fabsf(g->vy) < 0.8f) g->vy = 0; }
		if (!monde_vue_libre(g->x, g->y, g->z, nx, ny, nz)) { g->vx *= -0.3f; g->vz *= -0.3f; g->vy *= 0.5f; nx = g->x; nz = g->z; }
		g->x = nx; g->y = ny; g->z = nz;
		if (g->t <= 0) { g->actif = 0; exploser(g->x, g->y, g->z); }
	}
	for (int i = 0; i < MAX_BOUMS; i++) if (boums[i].t > 0) { boums[i].t += dt; if (boums[i].t > (boums[i].g > 1 ? 3.6f : 1.8f)) boums[i].t = 0; }
	if (secousse > 0) { secousse -= dt * 1.6f; if (secousse < 0) secousse = 0; }
}

#ifdef PORTABLE
static float regard_t;   /* > 0 : le joueur vient de bouger le regard lui-même */
#include "vise_auto.c"
#define TIR_SERVI va_du = 0;
#else
#define TIR_SERVI
#endif
/* à chaque image, quelle que soit la vue : munitions ramassées, répliques, santé */
static void patrick_suite(Perso *p, float dt) {
	/* ramasser les munitions sur les M23 tombés */
	for (int i = 0; i < nb_persos; i++) {
		Perso *q = &persos[i];
		if (q->type == T_M23 && q->etat == E_MORT && q->rafale >= 0 && !q->k_mach) {
			float dx = q->x - p->x, dz = q->z - p->z;
			if (dx * dx + dz * dz < 2.5f) { reserve += 60; if (reserve > 999) reserve = 999; q->rafale = -1; if (armes_fardc) for (int a = 0; a < NB_ARMES; a++) if (a != A_AK && est_feu(a)) { stock[a] += (ARMES[a].chargeur + 1) / 2; if (stock[a] > ARMES[a].stock) stock[a] = ARMES[a].stock; } annoncer("+60 munitions", 1.5f); }
		}
	}
	/* santé qui revient après 4 s sans blessure */
	dernier_coup += dt;
	{   /* aucun ennemi en vue : toutes les 20 à 35 s, Patrick lance une réplique au hasard (test de vue toutes les 0,5 s) */
		static float test_t, sans, prochaine = 20; static int voit;
		test_t -= dt;
		if (test_t <= 0) {
			test_t = 0.5f; voit = 0;
			for (int i = 0; i < nb_persos && !voit; i++) {
				Perso *q = &persos[i]; if (q->type != T_M23 || q->etat == E_MORT) continue;
				float dx = q->x - p->x, dz = q->z - p->z; if (dx * dx + dz * dz > 60 * 60) continue;
				if (monde_vue_libre(p->x, p->y + 1.6f, p->z, q->x, q->y + 1.3f - 0.5f * q->acc, q->z)) voit = 1;
			}
		}
		if (voit || p->pv <= 50) sans = 0; else sans += dt;
		if (sans > prochaine) {
			int n = 0, ok[5]; for (int i = 0; i < 5 && !k12_calme() && k12_ligne < 0; i++) if (son_existe(VOIX_PCHE0 + i)) ok[n++] = i;
			if (n) { voix_attente = 0; dire(VOIX_PCHE0 + ok[rand() % n], p->x, p->z, 2.0f); }
			sans = 0; prochaine = 20 + alea() * 15;
		}
	}
	{   /* santé basse (50 % ou moins) : Patrick lance une réplique au hasard parmi celles de dev, au plus toutes les 14 s */
		static float cd_bas = 4; static int palier; if (cd_bas > 0) cd_bas -= dt;
		{   /* en franchissant 50 % puis 80 % de dégâts (santé 20 %) : réplique tout de suite */
			int np = p->pv <= 0 ? palier : p->pv <= 20 ? 2 : p->pv <= 50 ? 1 : 0;
			if (np > palier) cd_bas = 0;
			if (p->pv >= 60) palier = 0; else if (np > palier) palier = np;
		}
		if (p->pv > 0 && p->pv <= 50 && cd_bas <= 0) {
			int n = 0, ok[5]; for (int i = 0; i < 5; i++) if (son_existe(VOIX_PBAS0 + i)) ok[n++] = i;
			if (n) { voix_attente = 0; dire(VOIX_PBAS0 + ok[rand() % n], p->x, p->z, 2.0f); cd_bas = 14; }
		}
	}
	if (dernier_coup > DIF->soin && p->pv < 100) { static float reste; reste += 14 * dt; p->pv += (int)reste; reste -= (int)reste; if (p->pv > 100) p->pv = 100; }
	if (p->pv <= 0 && p->etat != E_MORT) { p->etat = E_MORT; jouer(p, cs_patrick.mort); }
}
#include "heros.c"   /* 28/12 : les commandes, la marche, les gestes et la caméra de la prairie */
static void maj_patrick(SceCtrlData *pad, u32 appuye, float dt) {
	Perso *p = patrick;
	if (p->etat == E_MORT) { p->t += dt; return; }
#ifndef PORTABLE
	if (he_actif()) { heros_maj(pad, appuye, dt); return; }   /* la suite : à bord d'un véhicule, ou vue à la 1re personne choisie dans les options */
#endif
	float ax = (pad->Lx - 128) / 128.0f, ay = (pad->Ly - 128) / 128.0f;
	/* v1.1 : zone morte rééchelonnée (avant : saut brutal de 0 à 25 % de la vitesse dès que le stick sort de la zone) */
	ax = zone_morte(ax); ay = zone_morte(ay);
	/* 24/12 : la croix ne déplace plus Patrick (armes et posture). Courir : pousser le stick à fond vers l'avant un court instant. */
	if (appuye & PSP_CTRL_DOWN) { accroupi ^= 1; course_t = 0; son_jouer(SON_PAS0, 0.12f, 0); }
	if (ay < -0.86f && fabsf(ax) < 0.55f && !accroupi && !visee_on && !(pad->Buttons & PSP_CTRL_RTRIGGER)) course_t += dt; else if (ay > -0.7f || accroupi || visee_on || (pad->Buttons & PSP_CTRL_RTRIGGER)) course_t = 0;
	int visee = visee_on;
	int course;
#ifdef PORTABLE   /* souris, doigt ou stick droit : le regard suit directement ; il reste où on le laisse */
	int regard; float tourne_x, tourne_y; { float rx, ry; regard = port_regard(&rx, &ry); tourne_x = rx; tourne_y = ry; float lent = visee ? visee_arme()->fov / FOV_NORMAL : 1; if (lent < 0.45f) lent = 0.45f; p->a -= rx * lent; tangage -= ry * lent; regard_t = rx || ry ? 0.35f : regard_t - dt; }
#else
	const int regard = 0;
#endif
	if (vue_fps) {
		/* comme les FPS de la PSP : stick = avancer / pas de côté ; Carré/Rond = tourner ; Triangle/X = regarder haut/bas */
		ax = zone_morte((pad->Lx - 128) / 128.0f);
		float tour = 0, haut = 0;
		if (pad->Buttons & (PSP_CTRL_SQUARE)) tour += 1; if (pad->Buttons & (PSP_CTRL_CIRCLE)) tour -= 1;
		if (pad->Buttons & PSP_CTRL_TRIANGLE) haut += 1; if (pad->Buttons & PSP_CTRL_CROSS) haut -= 1;
		float vt = visee ? visee_arme()->rotation : 2.4f;
		{   /* v1.1 : la rotation démarre et s'arrête en douceur (0,1 s) au lieu de passer de 0 à pleine vitesse en une image */
			static float tour_l, haut_l; float k = dt * 11 > 1 ? 1 : dt * 11;
			tour_l += (tour - tour_l) * k; haut_l += (haut - haut_l) * k; if (!tour && fabsf(tour_l) < 0.01f) tour_l = 0; if (!haut && fabsf(haut_l) < 0.01f) haut_l = 0;
			tour = tour_l; haut = haut_l;
		}
		p->a += tour * vt * dt; tangage += haut * vt * 0.6f * dt;
		if (tangage > 0.7f) tangage = 0.7f; if (tangage < (k12_helico ? -1.05f : -0.6f)) tangage = k12_helico ? -1.05f : -0.6f;
		if (!regard && !haut && !visee && !k12_helico) tangage *= 1.0f - dt * 0.8f;       /* le regard revient doucement à l'horizon */
		course = course_t > 0.4f && !visee;
	} else {
		course = ((pad->Buttons & PSP_CTRL_CROSS) || course_t > 0.4f) && !visee && !accroupi && ay < 0;
	}
	/* verrouillage de cible en visant */
#ifdef PORTABLE
	const int va = va_actif(); if (va && visee) { cible = va_engin = -1; va_test = va_du = va_ecart = 0; }   /* bouton Viser : le joueur vise lui-même */
	else if (va) { va_choisir(dt); va_viser(pad, appuye, tourne_x, tourne_y, dt); } else
#else
	const int va = 0;
#endif
	if (visee) {
		if (cible >= 0 && persos[cible].etat == E_MORT) cible = -1;
		if (cible < 0) {
			float meilleur = 1e9f, fx = sinf(p->a), fz = cosf(p->a);
			for (int i = 0; i < nb_persos; i++) {
				Perso *q = &persos[i];
				if (q->type != T_M23 || q->etat == E_MORT) continue;
				float dx = q->x - p->x, dz = q->z - p->z, d = sqrtf(dx * dx + dz * dz);
				const int lun = visees[arme].type >= VISEE_OPTIQUE && !en_ligne;
				if (d > (k12_helico ? 125 : lun ? 105 : 48)) continue;
				float c = (dx * fx + dz * fz) / (d + 0.01f);
				float score = lun ? (1 - c) * 2000 + d * 0.1f : d * (2.0f - c);   /* lunette : l'ennemi vers lequel on regarde déjà, même loin */
				if (c > (lun ? 0.94f : 0.35f) && score < meilleur && monde_vue_libre(p->x + pench_x, p->y + oeil_h - 0.1f, p->z + pench_z, q->x, q->y + 1.4f, q->z)) { meilleur = score; cible = i; }
			}
		}
	} else cible = -1;
	float fx = sinf(p->a), fz = cosf(p->a), rx = -fz, rz = fx;
	float vx = 0, vz = 0;
	if (vue_fps) {
#ifdef PORTABLE   /* la visée automatique laisse la main dès qu'on bouge le regard */
		if (visee && cible >= 0 && regard_t <= 0) {
#else
		if (visee && cible >= 0) {   /* aide à la visée : le regard glisse vers l'ennemi verrouillé */
#endif
			Perso *q = &persos[cible];
			float dx = q->x - p->x, dz = q->z - p->z, d = sqrtf(dx * dx + dz * dz);
			tourner_vers(p, angle_vers(dx, dz), 2.5f, dt);
			const int juste = en_ligne || visees[arme].type >= VISEE_OPTIQUE; float tc = atan2f(q->y + 1.2f - (juste ? 0.45f * q->acc : 0) - (p->y + (juste ? oeil_h : 1.62f)), d);
			tangage += (tc - tangage) * (dt * 4 > 1 ? 1 : dt * 4);
		}
		float v = visee ? 2.0f : course ? 6.0f : 3.6f;
		if (ay > 0) v = 2.4f;
		vx = (fx * -ay + rx * ax * 0.8f) * v; vz = (fz * -ay + rz * ax * 0.8f) * v;
	} else if (visee) {
		if (cible >= 0) tourner_vers(p, angle_vers(persos[cible].x - p->x, persos[cible].z - p->z), 6.0f, dt);
		else p->a -= ax * 1.4f * dt;
		float v = 2.0f;
		vx = (fx * -ay + rx * (cible >= 0 ? ax : 0)) * v; vz = (fz * -ay + rz * (cible >= 0 ? ax : 0)) * v;
	} else {
		if (!regard) p->a -= ax * 2.6f * dt;
		float v = course ? 6.0f : 3.2f;
		if (ay > 0) v = 2.2f;
		vx = fx * -ay * v; vz = fz * -ay * v;
		if (regard) { vx += rx * ax * 0.8f * v; vz += rz * ax * 0.8f * v; }   /* le regard a sa propre commande : le stick fait des pas de côté */
	}
	if (vue_fps) {   /* v1.1 : accélération progressive (≈ 0,12 s) : plus de démarrage ni d'arrêt instantané de la vue */
		static float wx, wz; float k = dt * 9 > 1 ? 1 : dt * 9;
		wx += (vx - wx) * k; wz += (vz - wz) * k; if (!vx && !vz && wx * wx + wz * wz < 0.01f) wx = wz = 0;
		vx = wx; vz = wz;
	}
	if (accroupi) { vx *= 0.52f; vz *= 0.52f; }
	vx *= k12_ralenti; vz *= k12_ralenti;   /* v1.4 : dans la rivière */
	p->x += vx * dt; p->z += vz * dt;
	if (k12_lac && monde_sol(p->x, p->z) < LAC_Y - 0.45f) { p->x -= vx * dt; p->z -= vz * dt; if (monde_sol(p->x, p->z) < LAC_Y - 0.45f) p->z -= 2 * dt; }   /* v1.6 : on ne marche pas dans le lac */
	monde_pousser(&p->x, &p->z, 0.5f);
	p->y = monde_sol(p->x, p->z) - (k12_ralenti < 1 ? 0.35f : 0); if (k12_helico) b_rail();
	p->vit = sqrtf(vx * vx + vz * vz);
	/* arme */
	static float tir_t; if (appuye & PSP_CTRL_RTRIGGER) tir_t = 0.22f; else if (tir_t > 0) tir_t -= dt; const u32 appuye_tir = tir_t > 0 ? PSP_CTRL_RTRIGGER : 0;   /* coup par coup : un appui un peu en avance compte */
	const Arme *w = &ARMES[arme]; const int feu = est_feu(arme); int *mun = arme_balles(arme), *res = arme_stock(arme);
	p->tir_cd -= dt;
	if (recharge_t > 0) {
		recharge_t -= dt;
		if (recharge_t <= 0) { int *m = arme_balles(arme), *r = arme_stock(arme), n = w->chargeur - *m; if (n > *r) n = *r; *m += n; *r -= n; }
	} else if (feu && chg_t <= 0 && (appuye & PSP_CTRL_SELECT) && (he_ok || !(pad->Buttons & PSP_CTRL_LTRIGGER)) && *mun < w->chargeur && *res > 0) { recharge_t = w->recharge; jouer(p, cs_patrick.recharge); son_jouer(SON_RECHARGE, 0.8f, 0); voix_attente = 0; dire(VOIX_RECHARGE, p->x, p->z, 2.0f); }
	else if (feu && chg_t <= 0 && ((w->auto_ ? pad->Buttons : appuye_tir) & PSP_CTRL_RTRIGGER) && p->tir_cd <= 0
#ifdef PORTABLE
		&& (!va || va_prete())
#endif
		) {
		if (*mun > 0) { (*mun)--; p->tir_cd = w->cadence; tir_t = 0; tir_patrick(visee || (va && cible >= 0)); TIR_SERVI p->rafale = 6; if (arme == A_AK) raf_t = 0.16f; else son_jouer(w->son, w->vol, 0.1f); }
		else if (*res > 0) { recharge_t = w->recharge; jouer(p, cs_patrick.recharge); son_jouer(SON_VIDE, 0.6f, 0); son_jouer(SON_RECHARGE, 0.8f, 0); voix_attente = 0; dire(VOIX_RECHARGE, p->x, p->z, 2.0f); }
		else if (appuye & PSP_CTRL_RTRIGGER) annoncer(armes_fardc ? "Vide : change d'arme, ou ramasse les munitions des M23." : "Plus de munitions : ramasse celles des M23 tombés.", 2);
	}
	if (p->rafale > 0) p->rafale--;
	maj_armes(p, appuye, dt);
	{   /* tir continu : le son de mitrailleuse (0-0,75 s) est rejoué tant qu'on tire sans lâcher ; à l'arrêt on joue sa fin (0,80-1,0 s) */
		if (raf_t > 0) {
			raf_t -= dt;
			if (!en_raf) {
				en_raf = 1; raf_rejoue = 0;
				{   /* réplique de Patrick au début d'une rafale (1 fois sur 3, au plus toutes les 8 s) */
					static float cd_tir = 0; int n = 0, ok[5]; for (int i = 0; i < 5; i++) if (son_existe(VOIX_PTIR0 + i)) ok[n++] = i;
					if (n && temps_scene - cd_tir > 8 && alea() < 0.34f) { voix_attente = 0; dire(VOIX_PTIR0 + ok[rand() % n], p->x, p->z, 2.0f); cd_tir = temps_scene; }
				}
			}
			if (raf_rejoue <= 0) { son_jouer(SON_RAFALE, 0.8f, 0.1f); raf_rejoue = 0.72f; }
			raf_rejoue -= dt;
			if (raf_t <= 0) { son_arreter(SON_RAFALE); son_jouer(SON_RAFALE_FIN, 0.8f, 0.1f); en_raf = 0; }
		}
	}
	/* animation */
	int clip;
	if (recharge_t > 0) clip = cs_patrick.recharge;
	else if (visee || p->rafale > 0 || (pad->Buttons & PSP_CTRL_RTRIGGER)) clip = p->vit > 0.5f ? cs_patrick.marche : cs_patrick.tir;
	else if (p->vit > 4.5f) clip = cs_patrick.course;
	else if (p->vit > 0.3f) clip = cs_patrick.marche;
	else clip = cs_patrick.arme;
	jouer(p, clip);
	float k = clip == cs_patrick.marche ? p->vit / 1.6f : clip == cs_patrick.course ? p->vit / 5.0f : 1.0f;
	if (ay > 0 && clip == cs_patrick.marche) k = -k * 0.8f;
	p->t += dt * (k > 0.2f || k < -0.2f ? k : 1.0f);
	if (p->t < 0) p->t += clip_duree(p->m, p->clip);
	maj_couvert(p, visee, (pad->Buttons & PSP_CTRL_RTRIGGER) != 0, dt);
	patrick_suite(p, dt);
}

#include "machette.c"   /* 23/12 : combattants à la machette */

/* 24/12, dev : « le M23 aussi doit se cacher », « le jeu va trop vite, pas le temps de combattre ».
   Un combattant cherche un mur, un véhicule ou un tronc, s'y accroupit, se lève pour une rafale, se recache ; tous ne tirent pas sur Patrick en même temps. */
#define M23_COURSE 3.9f
#define M23_AVANCE 3.4f
#define M23_MARCHE 1.9f
static int nb_joueurs = 1;   /* en ligne : joueurs de la salle */
static int m23_tireurs(void) { int n = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->type == T_M23 && q->etat == E_ALERTE && q->x < 4000 && q->k_tirt > 0 && temps_scene - q->k_tirt < 0.7f && temps_scene >= q->k_tirt) n++; } return n; }
static int m23_abri_pris(const Perso *p, float x, float z) { for (int i = 0; i < nb_persos; i++) { const Perso *q = &persos[i]; if (q == p || q->type != T_M23 || q->etat == E_MORT || !q->k_couv) continue; float dx = q->bx - x, dz = q->bz - z; if (dx * dx + dz * dz < 1.3f * 1.3f) return 1; } return 0; }
static int m23_chercher(Perso *p, const Perso *c, float d) {   /* le meilleur abri proche, qui ne le rapproche pas trop et ne le fait pas reculer de loin */
	float ax, az; int k = 0;
	if (monde_abri(p->x, p->z, c->x, c->z, 20.0f, &ax, &az) && !m23_abri_pris(p, ax, az)) k = 1;
	else if (monde_abri_tronc(p->x, p->z, c->x, c->z, 16.0f, p->k_cyc + (int)(p - persos), &ax, &az) && !m23_abri_pris(p, ax, az)) k = 2;
	if (!k) return 0;
	float qx = ax - c->x, qz = az - c->z, q = sqrtf(qx * qx + qz * qz); if (q < (p->k_loin > 7 ? p->k_loin : 7) || q > d + (d > 30 ? 1 : 6)) return 0;   /* de loin, il progresse d'abri en abri */
	p->bx = ax; p->bz = az; p->k_couv = k; return 1;
}
static void m23_posture(Perso *p, float but, float dt) { float m = 4.5f * dt, e = but - p->acc; p->acc += e > m ? m : e < -m ? -m : e; }
static void m23_pas(Perso *p, float vx, float vz, float dt) { p->x += vx * dt; p->z += vz * dt; monde_pousser(&p->x, &p->z, 0.4f); p->y = monde_sol(p->x, p->z); }

/* 24/12 : une porte à défendre (postes.c) : les assaillants courent vers elle, un genou à terre le temps d'une rafale, puis repartent */
static void maj_assaut(Perso *p, float dt) {
	float gx = p->k_assaut > 1 ? as_g[p->k_assaut - 2][0] : as_x, gz = p->k_assaut > 1 ? as_g[p->k_assaut - 2][1] : as_z, dx = gx - p->x, dz = gz - p->z, d = sqrtf(dx * dx + dz * dz), qx = patrick->x - p->x, qz = patrick->z - p->z, q = sqrtf(qx * qx + qz * qz);
	p->k_at -= dt;
	if (d < 1.9f || p->k_ap || q < 3.5f) {   /* il tire */
		int vue = monde_vue_libre(p->x, p->y + 1.5f, p->z, patrick->x + pench_x, patrick->y + cible_y, patrick->z + pench_z);
		tourner_vers(p, angle_vers(qx, qz), 5, dt); m23_posture(p, d < 1.9f || q < 6 ? 0 : 0.85f, dt); jouer(p, cs_m23.tir); p->tir_cd -= dt;
		if (p->tir_cd <= 0) { if (p->rafale <= 0) { static const int max_t[3] = {2, 3, 4}; if (d > 1.9f && m23_tireurs() >= max_t[difficulte]) { p->tir_cd = 0.4f; p->k_ap = 0; p->k_at = 1.2f + alea(); return; } p->rafale = 3; } if (vue) { tir_m23(p); p->k_tirt = temps_scene; } p->rafale--; p->tir_cd = p->rafale > 0 ? 0.13f : (1.1f + alea()) * DIF->attente; if (p->rafale <= 0) p->k_ap = 0; }
		if (p->k_at < -3.5f) p->k_ap = 0; if (!p->k_ap) p->k_at = 1.8f + alea() * 1.8f;
		return;
	}
	if (p->k_at <= 0 && q < 40) { p->k_ap = 1; p->k_at = 0; p->tir_cd = 0.35f; p->rafale = 0; return; }
	float ox = p->x, oz = p->z; m23_posture(p, 0, dt);
	if (p->cote_t > 0) { p->cote_t -= dt; p->a += p->cote * 2.6f * dt; } else tourner_vers(p, angle_vers(dx, dz) + 0.22f * sinf(temps_scene * 1.7f + (p - persos)), 5, dt);
	m23_pas(p, sinf(p->a) * 4.3f, cosf(p->a) * 4.3f, dt);
	float mv = (p->x - ox) * (p->x - ox) + (p->z - oz) * (p->z - oz), v = 4.3f * dt * 0.35f; if (mv < v * v && p->cote_t <= 0) { p->cote_t = 0.5f; p->cote = alea() < 0.5f ? -1 : 1; }
	jouer(p, cs_m23.course);
}
/* 24/12 : une vague ne doit pas rester bloquée par un dernier homme perdu derrière une maison : resté longtemps sans voir personne,
   il revient par un coin d'où il débouche sur Patrick (choisi hors de sa vue, entre 16 et 38 m) */
static float egare[MAX_PERSOS];
static void m23_egare(Perso *p, float dt) {
#ifdef TEST_TIREUR
	if ((int)(temps_scene / 10) != (int)((temps_scene - dt) / 10)) { FILE *f = fopen("ms0:/dernier.txt", "a"); if (f) { fprintf(f, "t=%.0f %.1f,%.1f etat=%d abri=%d couv=%d mach=%d ass=%d loin=%.0f av=%.1f pv=%d egare=%.1f touche=%.1f\n", temps_scene, p->x, p->z, p->etat, p->abri, p->k_couv, p->k_mach, p->k_assaut, p->k_loin, p->k_avance, p->pv, egare[p - persos], p->touche); fclose(f); } }
#endif
	float *e = &egare[p - persos]; if (camp.mission == 6 || camp.mission == 7 || (camp.mission >= 14 && camp.mission <= 19) || p->k_vise || p->k_mont || cine_actif) { *e = 0; return; }
	float dx = patrick->x - p->x, dz = patrick->z - p->z, d2 = dx * dx + dz * dz;
	*e += dt; if (*e < 1) return;
	if (((int)(*e * 4) != (int)((*e - dt) * 4)) && d2 < 50 * 50 && monde_vue_libre(p->x, p->y + 1.5f, p->z, patrick->x, patrick->y + 1.5f, patrick->z)) { *e = 0; return; }
	if (*e < 9) return;
	*e = 7;   /* pas de place cette fois : nouvel essai dans 2 s */
	for (int k = 0; k < 14; k++) {
		float a = angle_vers(p->x - patrick->x, p->z - patrick->z) + (alea() - 0.5f) * (k < 7 ? 1.6f : 5), r = 16 + alea() * 22, x = patrick->x + sinf(a) * r, z = patrick->z + cosf(a) * r, s = (k & 1) ? 1 : -1;
		if (!sol_libre(x, z, 0.6f) || monde_vue_libre(x, monde_sol(x, z) + 1.6f, z, patrick->x, patrick->y + 1.5f, patrick->z)) continue;
		float x2 = x + cosf(a) * 3.5f * s, z2 = z - sinf(a) * 3.5f * s; if (!sol_libre(x2, z2, 0.5f) || !monde_vue_libre(x2, monde_sol(x2, z2) + 1.6f, z2, patrick->x, patrick->y + 1.5f, patrick->z)) continue;
		p->x = x; p->z = z; p->y = monde_sol(x, z); p->k_loin = 0; p->abri = 0; p->k_couv = 0; p->k_avance = 3; p->k_retard = 0; p->a = angle_vers(x2 - x, z2 - z); *e = 0; return;
	}
}
static void maj_m23(Perso *p, float dt) {
	p->t += dt;
	if (p->etat == E_MORT) return;
	if (p->k_ferme > 0) p->k_ferme -= dt;
	if (p->etat == E_ALERTE && camp.mission > 0 && !en_ligne && k12_m23_vivants() <= 3) m23_egare(p, dt); else egare[p - persos] = 0;
	if (coupe_agonie(p, dt)) return;
	if (p->touche > 0) { p->touche -= dt; jouer(p, cs_ennemi(p)->touche); return; }
	if (p->k_retard > 0 && p->etat != E_CALME) {   /* deuxième moitié d'une vague : elle attend, un genou à terre */
		float qx = patrick->x - p->x, qz = patrick->z - p->z; p->k_retard -= dt; if (qx * qx + qz * qz < 20 * 20 || p->pv < 60) p->k_retard = 0;
		tourner_vers(p, angle_vers(qx, qz), 3, dt); m23_posture(p, 0.9f, dt); jouer(p, cs_ennemi(p)->arme); return;
	}
	if (p->k_mach && p->etat != E_CALME) { m23_posture(p, 0, dt); maj_machette(p, dt); return; }
	if (p->k_assaut && as_actif && p->etat != E_CALME) { maj_assaut(p, dt); return; }
	/* v1.4 : cible = Patrick, ou le soldat FARDC le plus proche s'il est plus près (ou une cible imposée : leurre) */
	Perso *c = patrick;
	if (p->etat != E_CALME) {
		p->k_ct -= dt;
		if (p->k_ct <= 0) {
			p->k_ct = 0.6f + alea() * 0.4f; p->k_ci = -1;
			float dp = (patrick->x - p->x) * (patrick->x - p->x) + (patrick->z - p->z) * (patrick->z - p->z);
			if (p->k_vise && p->k_vise->k_heros && ((p - persos) & 1) && dp < 35 * 35) ;   /* même quand un homme se sacrifie, la moitié continue de tirer sur Patrick tant qu'il est près */
			else if (p->k_vise && p->k_vise->etat != E_MORT && p->k_vise->x < 4000) p->k_ci = (int)(p->k_vise - persos);
			else for (int i = 0; i < nb_persos; i++) {
				Perso *q = &persos[i]; if (q->type != T_FARDC || q->etat == E_MORT || q->x > 4000 || q->k_terre > 0) continue;
				float d2 = (q->x - p->x) * (q->x - p->x) + (q->z - p->z) * (q->z - p->z);
				if (d2 < dp * ((p - persos) % 3 ? 0.7f : 2.2f) && d2 < 50 * 50)   /* un sur trois s'en prend d'abord aux compagnons */ { dp = d2; p->k_ci = i; }
			}
		}
		if (p->k_ci >= 0 && p->k_ci < nb_persos && persos[p->k_ci].etat != E_MORT && persos[p->k_ci].x < 4000 && persos[p->k_ci].k_terre <= 0) c = &persos[p->k_ci];
	}
	float dx = c->x - p->x, dz = c->z - p->z, d = sqrtf(dx * dx + dz * dz);
	int vue = c == patrick ? d < 70 && monde_vue_libre(p->x, p->y + 1.5f, p->z, patrick->x + pench_x, patrick->y + cible_y, patrick->z + pench_z)
		: d < 70 && monde_vue_libre(p->x, p->y + 1.5f, p->z, c->x, c->y + 1.4f, c->z);
	if (p->etat == E_CALME) {
		/* garde : regarde autour, repère Patrick à 35 m s'il est devant lui */
		p->minuterie -= dt;
		if (p->minuterie <= 0) { p->minuterie = 2 + alea() * 4; p->bx = p->a + (alea() - 0.5f) * 2.0f; }
		tourner_vers(p, p->bx, 0.8f, dt);
		float cv = (dx * sinf(p->a) + dz * cosf(p->a)) / (d + 0.01f);
		if (!p->k_sourd && vue && (d < (accroupi ? 7 : 12) || (d < (accroupi ? 24 : 38) && cv > 0.3f))) { p->etat = E_ALERTE; alerter(p->x, p->z, 30); }
		jouer(p, so_ok && p->k_mach ? so_calme : cs_ennemi(p)->arme);
		return;
	}
	if (c->etat == E_MORT) { jouer(p, cs_m23.arme); return; }
	/* alerte. abri : 0 cherche, 1 y court, 2 y est (ou reste à découvert, un genou à terre) */
	if (p->k_avance > 0) p->k_avance -= dt;
	if (p->k_loin > 0) p->k_loin -= dt * (vue ? 0.28f : 0.9f);   /* 24/12 : le combat commence de loin ; ils se rapprochent peu à peu, plus vite s'ils ne voient personne */
	if (p->abri == 0) {
		p->k_couv = 0; p->k_cherche = 0; p->minuterie = 7;
		if (p->k_avance <= 0 && m23_chercher(p, c, d)) p->abri = 1; else { p->abri = 2; p->k_cache = 0; p->minuterie = 1.5f + alea(); }
	}
	if (p->abri == 1) {
		float ex = p->bx - p->x, ez = p->bz - p->z, de = sqrtf(ex * ex + ez * ez);
		p->minuterie -= dt; m23_posture(p, 0, dt);
		if (de < 0.7f) { p->abri = 2; p->k_cache = 0.6f + alea() * 1.2f; }
		else if (p->minuterie <= 0) { p->abri = 2; p->k_couv = 0; p->k_cache = 0; }
		else { tourner_vers(p, angle_vers(ex, ez), 6.0f, dt); m23_pas(p, sinf(p->a) * M23_COURSE, cosf(p->a) * M23_COURSE, dt); jouer(p, cs_m23.course); return; }
	}
	if (p->k_couv) {
		float ex = p->bx - p->x, ez = p->bz - p->z, de = sqrtf(ex * ex + ez * ez);
		if (p->k_cache > 0 && d > 8) {   /* caché : il revient à son abri s'il en est sorti, puis s'accroupit */
			p->k_cache -= dt;
			if (de > 0.5f) { tourner_vers(p, angle_vers(ex, ez), 7, dt); m23_pas(p, ex / de * 2.4f, ez / de * 2.4f, dt); m23_posture(p, 0.4f, dt); jouer(p, cs_m23.marche); }
			else { tourner_vers(p, angle_vers(dx, dz), 4, dt); m23_posture(p, 1, dt); jouer(p, cs_m23.arme); }
			if (p->k_cache <= 0) { p->k_cherche = 0; p->tir_cd = 0.35f; p->cote = alea() < 0.5f ? -1 : 1; }
			return;
		}
		if (!vue) {   /* le mur le gêne : il sort d'un côté, puis de l'autre ; sinon il avance */
			p->k_cherche += dt; m23_posture(p, 0, dt); tourner_vers(p, angle_vers(dx, dz), 5, dt);
			if (p->k_cherche > (d > 45 ? 0.1f : d > 30 ? 1.6f : 3.6f)) { p->k_couv = 0; p->k_avance = 2.5f + alea() * 2; p->minuterie = 0; }
			else { float s = p->k_cherche < 1.6f ? p->cote : -p->cote; m23_pas(p, dz / (d + 0.01f) * s * 2.0f, -dx / (d + 0.01f) * s * 2.0f, dt); jouer(p, cs_m23.marche); return; }
		}
	}
	if (p->cote_t > 0) {   /* à découvert : pas de côté entre deux rafales */
		p->cote_t -= dt; m23_posture(p, 0, dt);
		tourner_vers(p, angle_vers(dx, dz), 4.0f, dt);
		m23_pas(p, -cosf(p->a) * p->cote * M23_MARCHE, sinf(p->a) * p->cote * M23_MARCHE, dt);
		jouer(p, cs_m23.marche);
		return;
	}
	if (vue && d < (p->k_loin > 0 ? 60 : 45) && (p->k_avance <= 0 || d < 20 || d < p->k_loin)) {
		tourner_vers(p, angle_vers(dx, dz), 4.0f, dt); m23_posture(p, p->k_couv == 1 ? 0 : p->k_couv == 2 ? 0.35f : 0.85f, dt);
		p->tir_cd -= dt;
		if (p->tir_cd <= 0) {
			static const int max_tireurs[3] = {2, 3, 4};
			if (p->rafale <= 0 && (en_ligne ? m23_tireurs() >= 3 + nb_joueurs * 2 : c == patrick && m23_tireurs() >= max_tireurs[difficulte])) p->tir_cd = 0.4f + alea() * 0.5f;   /* les autres attendent leur tour */
			else {
				if (p->rafale <= 0) p->rafale = 3 + rand() % 2;
				if (c == patrick) { tir_m23(p); p->k_tirt = temps_scene; } else { tir_m23_sur(p, c); if (en_ligne) p->k_tirt = temps_scene; } p->rafale--;
				p->tir_cd = p->rafale > 0 ? 0.13f : (1.5f + alea() * 1.8f) * DIF->attente;
				if (p->rafale <= 0) {
					p->k_cyc++;
					if (p->k_couv) { p->k_cache = (1.6f + alea() * 1.8f) * DIF->attente; if (p->k_cyc % 3 == 0) { p->abri = 0; if (d > 22) p->k_avance = 1.5f + alea() * 2; } }
					else if (alea() < 0.4f) { p->cote_t = 0.7f + alea() * 0.6f; p->cote = alea() < 0.5f ? -1 : 1; }
					else if (p->k_cyc % 2 == 0) p->abri = 0;
				}
			}
		}
		jouer(p, cs_m23.tir);
	} else {
		/* pas de vue, ou il est temps d'avancer : vers sa cible, puis il cherche un abri plus près */
		float v = d > 30 ? M23_AVANCE : M23_MARCHE; m23_posture(p, 0, dt);
		tourner_vers(p, angle_vers(dx, dz), 3.0f, dt);
		float ox = p->x, oz = p->z;
		if (d < p->k_loin) { float s = ((int)(p - persos) & 1) ? 1 : -1; v = M23_MARCHE; m23_pas(p, dz / (d + 0.01f) * s * v, -dx / (d + 0.01f) * s * v, dt); }   /* à sa distance : il cherche un angle de tir sur le côté */
		else m23_pas(p, sinf(p->a) * v, cosf(p->a) * v, dt);
		float mv = (p->x - ox) * (p->x - ox) + (p->z - oz) * (p->z - oz);
		if (mv < (v * dt * 0.3f) * (v * dt * 0.3f)) p->a += 1.2f * dt * ((i_hash((int)(p->ox)) & 1) ? 1 : -1) * 3;
		p->minuterie -= dt;
		if (p->k_avance <= 0 && p->minuterie <= 0) p->abri = 0;
		jouer(p, v > 3 ? cs_m23.course : cs_m23.marche);
	}
}

static void maj_civil(Perso *p, float dt) {
	ClipsCivil *c = &cc[(int)p->vit];
	p->t += dt;
	if (p->etat == E_MORT) return;
	if (p->etat == E_CALME) {
		p->minuterie -= dt;
		if (p->minuterie <= 0) {
			p->minuterie = 4 + alea() * 6;
			if (alea() < 0.5f) { p->bx = p->ox + (alea() - 0.5f) * 10; p->bz = p->oz + (alea() - 0.5f) * 10; }
			else { p->bx = p->x; p->bz = p->z; }
		}
		float dx = p->bx - p->x, dz = p->bz - p->z, d = sqrtf(dx * dx + dz * dz);
		if (d > 0.5f) {
			tourner_vers(p, angle_vers(dx, dz), 3, dt);
			p->x += sinf(p->a) * 1.2f * dt; p->z += cosf(p->a) * 1.2f * dt;
			monde_pousser(&p->x, &p->z, 0.35f); p->y = monde_sol(p->x, p->z);
			jouer(p, c->marche);
		} else jouer(p, c->attente);
		return;
	}
	if (p->etat == E_PANIQUE) {
		p->minuterie -= dt;
		float dx = p->bx - p->x, dz = p->bz - p->z;
		tourner_vers(p, angle_vers(dx, dz), 5, dt);
		float ox = p->x, oz = p->z;
		p->x += sinf(p->a) * 4.5f * dt; p->z += cosf(p->a) * 4.5f * dt;
		monde_pousser(&p->x, &p->z, 0.35f); p->y = monde_sol(p->x, p->z);
		if ((p->x - ox) * (p->x - ox) + (p->z - oz) * (p->z - oz) < 0.0004f) { p->bx = p->x + (alea() - 0.5f) * 40; p->bz = p->z + (alea() - 0.5f) * 40; }
		jouer(p, c->course);
		if (p->minuterie <= 0) { p->etat = E_PEUR; }
		return;
	}
	jouer(p, c->peur);
}

/* ------------------------------------------------------------------ rendu */
static int projeter(float x, float y, float z, int *sx, int *sy);
#include "ville.c"   /* 24/12 : la foule, les blessés et la bataille autour */
static void lumieres(void) {
	/* 3 lumières, comme le décor cuit : soleil du matin chaud, ciel bleuté à l'opposé, lumière renvoyée
	   par la latérite (rouge-orangé, par en dessous) ; ambiance plus basse = plus de relief */
	sceGuEnable(GU_LIGHTING); sceGuEnable(GU_LIGHT0); sceGuEnable(GU_LIGHT1); sceGuEnable(GU_LIGHT2);
	ScePspFVector3 soleil = {0.45f, 0.8f, 0.4f}, ciel = {-0.5f, 0.55f, -0.45f}, sol_r = {0.0f, -1.0f, 0.0f};
	sceGuLight(0, GU_DIRECTIONAL, GU_DIFFUSE, &soleil); sceGuLightColor(0, GU_DIFFUSE, 0xff788480);   /* ABGR : R a0 G 88 B 70 */
	sceGuLight(1, GU_DIRECTIONAL, GU_DIFFUSE, &ciel);   sceGuLightColor(1, GU_DIFFUSE, 0xff40342a);
	sceGuLight(2, GU_DIRECTIONAL, GU_DIFFUSE, &sol_r);  sceGuLightColor(2, GU_DIFFUSE, 0xff203050);
	sceGuAmbient(0xff9a9a9a);
#ifndef ESSAI_MAISON   /* l'essai de la maison garde la lumière normale du jeu */
	if (balade) {   /* quartier au couchant : soleil bas et doré venant de la droite, ombres bleutées */
		ScePspFVector3 couchant = {-0.84f, 0.44f, -0.16f};
		sceGuLight(0, GU_DIRECTIONAL, GU_DIFFUSE, &couchant); sceGuLightColor(0, GU_DIFFUSE, 0xff4a8cc8);
		sceGuLightColor(1, GU_DIFFUSE, 0xff4c3830); sceGuAmbient(0xff787884);
	}
#endif
	if (climat && climat->dir[1] > 0) { ScePspFVector3 bas = {climat->dir[0], climat->dir[1] + (SOLEIL_BAS(climat) ? 0.12f : 0), climat->dir[2]}; sceGuLight(0, GU_DIRECTIONAL, GU_DIFFUSE, &bas); }   /* soleil couchant */
	if (climat) { sceGuLightColor(0, GU_DIFFUSE, climat_abgr(climat->soleil)); sceGuLightColor(1, GU_DIFFUSE, climat_abgr(climat->ciel)); sceGuLightColor(2, GU_DIFFUSE, climat_abgr(climat->terre)); sceGuAmbient(climat_abgr(climat->ambiance)); }
	sceGuColorMaterial(GU_AMBIENT | GU_DIFFUSE);
}

static void ruban(float ax, float ay, float az, float bx, float by, float bz, float l, float l2, u32 c, float dx, float dz) {   /* l, l2 : demi-largeurs aux deux bouts. trait épais : deux rubans croisés, l'un debout, l'autre à plat */
	SommetC *v = sceGuGetMemory(12 * sizeof(SommetC)); float w = l2 / l;
	for (int k = 0; k < 2; k++) { float x = k ? 0 : -dz * l, y = k ? l : 0, z = k ? 0 : dx * l; SommetC p[4] = {{c, ax - x, ay - y, az - z}, {c, ax + x, ay + y, az + z}, {c, bx + x * w, by + y * w, bz + z * w}, {c, bx - x * w, by - y * w, bz - z * w}}; static const char I[6] = {0, 1, 2, 0, 2, 3}; for (int i = 0; i < 6; i++) v[k * 6 + i] = p[(int)I[i]]; }
	sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 12, 0, v);
}
static int nb_morceaux_vus;
/* position écran d'un point 3D (caméra de la dernière image) ; 0 si derrière */
static int projeter(float x, float y, float z, int *sx, int *sy) {
	float fx = ov[0] - oe[0], fy = ov[1] - oe[1], fz = ov[2] - oe[2], l = sqrtf(fx * fx + fy * fy + fz * fz); fx /= l; fy /= l; fz /= l;
	float sxv = -fz, szv = fx, ls = sqrtf(sxv * sxv + szv * szv); sxv /= ls; szv /= ls;   /* f x haut */
	float ux = -szv * fy, uy = szv * fx - sxv * fz, uz = sxv * fy;                         /* s x f */
	float dx = x - oe[0], dy = y - oe[1], dz = z - oe[2];
	float xc = dx * sxv + dz * szv, yc = dx * ux + dy * uy + dz * uz, zc = dx * fx + dy * fy + dz * fz;
	if (zc < 0.3f) return 0;
	float t = tanf(fov * 0.5f * PI / 180.0f);
	*sx = 240 + (int)(xc / (zc * t * (480.0f / 272.0f)) * 240); *sy = 136 - (int)(yc / (zc * t) * 136);
	return 1;
}

/* v1.3 : flaques de sang sous les corps (elles s'étendent pendant quelques secondes) */
static void flaques_dessiner(Perso **vus, int nb_vus) {
	int nf = 0; static const float cs8[9] = {1, 0.7071f, 0, -0.7071f, -1, -0.7071f, 0, 0.7071f, 1}, sn8[9] = {0, 0.7071f, 1, 0.7071f, 0, -0.7071f, -1, -0.7071f, 0};
	for (int i = 0; i < nb_vus; i++) if ((vus[i]->etat == E_MORT || (i >= nb_persos && vus[i]->etat == E_PEUR)) && vus[i]->type != T_PATRICK && vus[i]->x < 4000) nf++;
	if (nf) {
		SommetC *v = sceGuGetMemory(24 * nf * sizeof(SommetC)); int k = 0;
		for (int i = 0; i < nb_vus; i++) {
			Perso *q = vus[i]; if (!(q->etat == E_MORT || (i >= nb_persos && q->etat == E_PEUR)) || q->type == T_PATRICK || q->x > 4000) continue;
			float r = (q->sang_t < 0 ? 0 : 0.25f + (q->sang_t > 4.0f ? 4.0f : q->sang_t) * 0.17f) * (i >= nb_persos ? 0.55f : 1), cx = q->x + sinf(q->a) * 0.3f, cz = q->z + cosf(q->a) * 0.3f, cy = monde_sol(cx, cz) + 0.07f;
			for (int j = 0; j < 8; j++) {
				v[k++] = (SommetC){0xc808085a, cx, cy, cz};
				v[k++] = (SommetC){0xc808085a, cx + cs8[j + 1] * r, cy, cz + sn8[j + 1] * r * 0.8f};
				v[k++] = (SommetC){0xc808085a, cx + cs8[j] * r, cy, cz + sn8[j] * r * 0.8f};
			}
		}
		sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
		sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, k, 0, v);
		sceGuEnable(GU_CULL_FACE);
	}
}
/* 27/12 : la prairie. Temps propre (il s'arrête en pause) ; l'herbe s'écarte autour des sept marcheurs les plus proches */
static float temps_prairie, prairie_dt;
static void prairie_herbe(float ex, float ez, float dx, float dz) {
	Foulee f[7]; float d2[7]; int n = 0;
	if (!k12_helico) for (int i = 0; i < nb_persos; i++) {
		Perso *p = &persos[i]; if (p->x > 4000 || p->k_mont) continue; float qx = p->x - ex, qz = p->z - ez, d = qx * qx + qz * qz; if (d > 24 * 24 || (d > 9 && qx * dx + qz * dz < -1)) continue;
		int k; if (n < 7) k = n++; else if (d < d2[6]) k = 6; else continue; while (k > 0 && d2[k - 1] > d) { d2[k] = d2[k - 1]; f[k] = f[k - 1]; k--; }
		d2[k] = d; f[k] = (Foulee){{p->x, p->y, p->z}, {sinf(p->a), 0, cosf(p->a)}, p == patrick ? p->vit : p->clip == cs_m23.course || p->clip == cs_fardc.course ? 3 : 0, p->etat == E_MORT || d > 17 * 17 ? 0 : 1, 0, i};
#ifndef PORTABLE
		if (p == patrick && he_montre()) f[k] = (Foulee){{he.pos.x, he.pos.y, he.pos.z}, {sinf(he.cap), 0, cosf(he.cap)}, he_vitesse, f[k].ombre, he_d2 >= 0, i, he.couche};   /* couché, il aplatit l'herbe de tout son long */
#endif
	}
	pr_herbe(scene == S_PAUSE ? 0 : prairie_dt, temps_prairie, f, n);
	perso_tex_oublier(); monde_tex_oublier(); sceGuEnable(GU_FOG); sceGuFog(14, 330, BRUME); lumieres();
}
static void dessiner_3d(float ex, float ey, float ez, float cx, float cy, float cz) {
	oe[0] = ex; oe[1] = ey; oe[2] = ez; ov[0] = cx; ov[1] = cy; ov[2] = cz;
#ifdef TEST_SANS3D   /* mesures d'équilibre : rien à dessiner, l'essai va plus vite */
	return;
#endif
#ifdef TEST_SAUT   /* essais avec captures à la seconde ronde : on ne dessine qu'autour d'elle */
	{ int ms = (int)((sceKernelGetSystemTimeWide() / 1000) % 1000); if (ms > 120 && ms < 800) return; }
#endif
	sceGumMatrixMode(GU_PROJECTION); sceGumLoadIdentity(); sceGumPerspective(fov, 480.0f / 272.0f, cine_actif ? plan_proche : 0.3f, pr_active ? 900.0f : 600.0f);
	sceGumMatrixMode(GU_VIEW); sceGumLoadIdentity();
	float hx = 0, hz = 0;
	if (roulis != 0) { float dx = cx - ex, dz = cz - ez, l = sqrtf(dx * dx + dz * dz) + 1e-4f; hx = -dz / l * sinf(roulis); hz = dx / l * sinf(roulis); }
	ScePspFVector3 oeil = {ex, ey, ez}, vise = {cx, cy, cz}, haut = {hx, cosf(roulis), hz};
	sceGumLookAt(&oeil, &vise, &haut);
	sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_FOG); sceGuDisable(GU_CULL_FACE);
	sceGuDisable(GU_DEPTH_TEST); sceGuDepthMask(GU_TRUE);
	if (!climat) {   /* ciel : dégradé bleu -> brume de l'horizon (pack 04 : remplacé par climat_ciel) */
		typedef struct { u32 c; s16 x, y, z, p; } V2;
		/* 3 bandes : bleu profond en haut, bleu clair, voile chaud du matin vers l'horizon, brume */
		V2 *v = sceGuGetMemory(8 * sizeof(V2));
		v[0] = (V2){0xff544a40, 0, 0, 0, 0};    v[1] = (V2){0xff544a40, 480, 0, 0, 0};
		v[2] = (V2){0xff807468, 0, 80, 0, 0};   v[3] = (V2){0xff807468, 480, 80, 0, 0};
		v[4] = (V2){0xff9a9288, 0, 125, 0, 0};  v[5] = (V2){0xff9a9288, 480, 125, 0, 0};
		v[6] = (V2){BRUME, 0, 160, 0, 0};       v[7] = (V2){BRUME, 480, 160, 0, 0};
		sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_16BIT | GU_TRANSFORM_2D, 8, 0, v);
	}
	sceGuDepthMask(GU_FALSE);
	sceGuEnable(GU_DEPTH_TEST); sceGuDisable(GU_BLEND);
	sceGuEnable(GU_CULL_FACE);
	sceGuFog(balade ? 55.0f : climat ? climat->debut : 30.0f, balade ? 175.0f : vue_m, BRUME);
	float dx = cx - ex, dz = cz - ez, l = sqrtf(dx * dx + dz * dz) + 1e-4f; dx /= l; dz /= l;
	if (pr_active) {   /* 27/12 : la prairie au crépuscule : son ciel, sa vallée et son sol ; les objets de la carte par-dessus, dans la même brume */
		pr_camera(ex, ey, ez, cx, cy, cz, fov); pr_fond(temps_prairie); monde_tex_oublier(); BRUME = pr_brume(dx, dz); sceGuFog(14, 330, BRUME);
	}
	monde_tan_h = tanf(fov * 0.5f * PI / 180.0f) * RAPPORT;
#ifndef PORTABLE
	if (he_ok) { if (!pr_active) pr_camera(ex, ey, ez, cx, cy, cz, fov); he_preparer(ex, ez); }
#endif
	if (!pr_active) {
		if (climat) climat_ciel(ex, ey, ez);
		if (lointain_present()) lointain_dessiner(ex, ey, ez, dx, dz); else monde_dessiner_horizon(ex, ez);   /* 27/12 : volcan, faubourgs et lac, si la ville en a */
	}
	sceGuEnable(GU_FOG);
	monde_sans_sol = pr_active; nb_morceaux_vus = monde_dessiner(ex, ez, dx, dz, vue_m); monde_abris_dessiner(ex, ez, dx, dz);
	if (pr_active) { pr_vallee(temps_prairie); monde_tex_oublier(); sceGuEnable(GU_FOG); sceGuFog(14, 330, BRUME); }
	dessiner_lac(ex, ez); dessiner_riviere(ex, ez);   /* v1.4 : mission 07 */
	/* ombres rondes sous les personnages (avant eux : mélangées sur le sol) */
	Perso *vus[MAX_PERSOS + 32]; int nb_vus = nb_persos; for (int i = 0; i < nb_persos; i++) vus[i] = &persos[i];
	nb_vus += ville_visibles(vus + nb_persos, ex, ez, dx, dz);   /* 24/12 : la foule */
#ifndef PORTABLE
	if (he_dessine()) { int n = 0; for (int i = 0; i < nb_vus; i++) if (!he_masque(vus[i])) vus[n++] = vus[i]; nb_vus = n; }   /* 28/12 : personne devant l'objectif */
#endif
	if (so_ok) for (int i = 0; i < nb_vus; i++) if (vus[i]->type == T_M23 || vus[i]->type == T_FARDC) soldat_rythme(vus[i], dt_image);
	monde_ombres_debut();
	for (int i = 0; i < nb_vus; i++) {
		Perso *p = vus[i];
		float qx = p->x - ex, qz = p->z - ez;
		if (qx * qx + qz * qz > 45 * 45) continue;
		if (qx * dx + qz * dz < -2 || fabsf(qx * dz - qz * dx) > (qx * dx + qz * dz) * (monde_tan_h * 1.08f + 0.05f) + 4) continue;   /* 24/12 : rien pour ceux qu'on ne voit pas */
		if (p == patrick && (k12_volant || (vue_fps && !cine_actif && k12_rail) || he_dessine())) continue;
		monde_ombre_loin(qx * qx + qz * qz > 12 * 12);
		if (p->etat == E_MORT) monde_ombre_corps(p->x + sinf(p->a) * 0.6f, p->z + cosf(p->a) * 0.6f, sinf(p->a), cosf(p->a));
		else monde_ombre_perso(p->x, p->z, p->type == T_CIVIL ? 1.6f : 1.8f, climat ? 0.75f : 0.62f, climat ? monde_fondu(qx * qx + qz * qz, 33, 45) : 1);
	}
	monde_ombre_loin(0);
	k12_ombres_engins(ex, ez); monde_abris_ombres(ex, ez);
	monde_ombres_fin();
#ifndef PORTABLE
	if (he_dessine()) { acteurs_ombres(); sceGuDisable(GU_TEXTURE_2D); monde_tex_oublier(); }   /* 28/12 : son ombre a sa silhouette ; sans texture ensuite, sinon les vêtements unis du premier habitant dessiné sont noirs */
#endif
	/* personnages */
	lumieres(); perso_tex_oublier(); perso_stat_tris = perso_stat_appels = 0;
	for (int i = 0; i < nb_vus; i++) {
		Perso *p = vus[i];
		if (p == patrick && (k12_volant || he_montre())) continue;   /* dans la cabine ; 28/12 : dessiné par heros.c */
		if (cine_seuls && cine_actif && p->type == T_FARDC && !ami_dans_scene(p)) continue;   /* la caméra d'une scène de mort ne traverse pas un compagnon */
		if (p == patrick && vue_fps && !(balade && balade_haut) && p->etat != E_MORT && !cine_actif) continue;
		if (p == patrick && cine_actif && K12(camp.mission) && camp.mission == 5 && !m5_dehors) continue;   /* mission 05 : la caméra est son regard */
		if (p->x > 4000) continue;   /* v1.4 : personnage retiré de la scène */
		float qx = p->x - ex, qz = p->z - ez;
		if (qx * qx + qz * qz > vue_m * vue_m) continue;
		{   /* hors du champ de vision (cône réel + marge d'un personnage) */
			float av = qx * dx + qz * dz, lat = fabsf(qx * dz - qz * dx), kk = monde_tan_h * 1.08f + 0.05f;
			if (!(groupe_serre && cine_actif) && (av < -1.5f || lat - av * kk > 1.5f * sqrtf(1 + kk * kk))) continue;
		}
		sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity();
		ScePspFVector3 t = {p->x, p->y, p->z}; sceGumTranslate(&t); sceGumRotateY(p->a);
		if (p->taille > 0) { ScePspFVector3 ta = {p->taille, p->taille, p->taille}; sceGumScale(&ta); }
		if (p->k_h > 0) { ScePspFVector3 ta = {p->k_l, p->k_h, p->k_l}; sceGumScale(&ta); }
		sceGumUpdateMatrix();
		/* LOD : au-delà de 14 m, version allégée (même squelette, mêmes animations) ; pas de mélange au-delà de 30 m */
		float d2 = qx * qx + qz * qz;
		const Modele *mo = (d2 > LOD_PERSO * LOD_PERSO && p->m->loin) ? p->m->loin : (d2 < LOD_PROCHE * LOD_PROCHE && p->m->proche) ? p->m->proche : p->m;
		float md = monde_detail(); if (p->m->rang && md < 0.7f) md = 0.7f; md *= md;   /* image très chargée : versions légères plus tôt ; les nouveaux soldats, déjà légers, gardent leur forme jusqu'à 21 m */
		if (p->m->proche && p->m->proche->moyen) {   /* v1.0 : même modèle à toutes les distances (pas de saut d'apparence à 9 m ni à 16 m) */
			const Modele *q = p->m->proche;
			float lk = p->taille > 0 ? 0.45f : 1;   /* 24/12 : la foule s'allège plus tôt */
			mo = d2 < LOD_PROCHE * LOD_PROCHE * lk && !(groupe_serre && cine_actif) ? q : (d2 < LOD_PERSO * LOD_PERSO * lk * md || !q->moyen->loin) ? q->moyen : q->moyen->loin;
		}
		{ float z = fov / FOV_NORMAL; if (d2 * z * z > LOD_SILHOUETTE * LOD_SILHOUETTE * (k12_helico ? 0.36f : 1) * md && mo->loin) mo = mo->loin; }   /* 27/12 : silhouette (environ 700 triangles) ; la lunette rapproche, elle garde la version précédente */
		/* v1.1 : au-delà de 18 m, les personnages sont plus lumineux (ils se détachaient mal du décor, surtout sous le ciel couvert) */
		sceGuAmbient(balade ? 0xff808088 : climat ? climat_ambiante(d2, 0) : d2 > 18 * 18 ? (d2 > 30 * 30 ? 0xffd0d0d0 : 0xffc0c0c0) : 0xff9a9a9a);
		if (p->taille > 0) {   /* habitants de la foule : vêtements de teintes légèrement différentes */
			u32 t = climat ? climat_ambiante(d2, 0) : 0xff9a9a9a; int g = i_hash((int)(p->taille * 100000)), c[3]; for (int k = 0; k < 3; k++) { c[k] = (int)((t >> (8 * k) & 255) * (0.80f + ((g >> (5 * k + 3)) & 31) * 0.0125f)); if (c[k] > 255) c[k] = 255; }
			sceGuAmbient(0xff000000 | c[2] << 16 | c[1] << 8 | c[0]);
		}
		if (d2 < 12 * 12) sceGuDisable(GU_CULL_FACE); else sceGuEnable(GU_CULL_FACE);   /* v1.5 : de près, recto-verso (cols, manches et bottes laissaient voir des trous) */
		Coupe cp[2]; modele_couper(cp, coupe_du_perso(p, cp));
		modele_accroupir((p->etat == E_MORT && !mo->rang) || p->k_mont ? 0 : p->acc); modele_hanches(p->k_han); modele_recul(p->k_recul);
		modele_simple(d2 > (p->taille > 0 ? 13 * 13 : 22 * 22) && !cine_actif);
		if (p->melange > 0 && d2 < (p->taille > 0 ? 13 * 13 : 30 * 30)) {   /* v0.9 : transition adoucie (courbe en S, 0,28 s) au lieu d'un fondu linéaire de 0,2 s */
			float k = p->melange > 1 ? 1 : p->melange; k = k * k * (3 - 2 * k);
			modele_dessiner_melange(mo, p->clip, p->t, p->clip_ant, p->t_ant, k);
		}
		else modele_dessiner(mo, p->clip, p->t);
		modele_couper(0, 0); modele_accroupir(0); modele_simple(0); modele_hanches(0); modele_recul(0);
	}
	coupe_dessiner(ex, ez);
	sceGuEnable(GU_CULL_FACE);
#ifndef PORTABLE
	if (he_dessine()) he_dessiner();
#endif
	k12_dessiner_engins(ex, ez, dx, dz);   /* v1.4 : char, camion, motos, fusil au sol */
	if (pr_active) { flaques_dessiner(vus, nb_vus); taches_dessiner(ex, ez); prairie_herbe(ex, ez, dx, dz); }   /* l'herbe cache les pieds et le sang au sol : après eux */
	sceGuAmbient(0xff9a9a9a);
	sceGuDisable(GU_LIGHTING);
#ifndef PORTABLE
	if (he_ok) { tirs_dessiner(); sceGuEnable(GU_FOG); sceGuEnable(GU_DEPTH_TEST); sceGuDisable(GU_TEXTURE_2D); perso_tex_oublier(); monde_tex_oublier(); }   /* flammes, fumée, douilles, terre et brins qui volent */
#endif
	/* traçantes et éclairs de bouche */
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix();
	sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_FIX, 0, 0xffffffff);
	sceGuDisable(GU_CULL_FACE); sceGuDepthMask(GU_TRUE);
	for (int i = 0; i < MAX_TRACES; i++) {
		Trace *t = &traces[i];
		if (t->vie <= 0) continue;
		if (t->c == TRACE_MITR) { bouche(patrick, &t->ax, &t->ay, &t->az);   /* part du canon, même si l'hélicoptère a avancé */
			/* 27/12 (dev : « réduis l'éclairage quand je tire ») : une traçante fine qui file vers le sol, au lieu d'un trait lumineux continu */
			float lx = t->bx - t->ax, ly = t->by - t->ay, lz = t->bz - t->az, L = sqrtf(lx * lx + ly * ly + lz * lz) + 0.01f, u = 1 - t->vie / 0.07f, s0 = 6 + u * L, s1 = s0 + 9; if (s1 > L) s1 = L; if (s0 > s1 - 0.5f) continue; s0 /= L; s1 /= L;
			ruban(t->ax + lx * s0, t->ay + ly * s0, t->az + lz * s0, t->ax + lx * s1, t->ay + ly * s1, t->az + lz * s1, 0.012f + 0.03f * s0, 0.012f + 0.03f * s1, 0x7060b0f0, dx, dz); continue; }
		if (t->c == TRACE_LASER) { ruban(t->ax, t->ay, t->az, t->bx, t->by, t->bz, 0.03f, 0.16f, 0xb02020ff, dx, dz); ruban(t->ax, t->ay, t->az, t->bx, t->by, t->bz, 0.01f, 0.05f, 0xffb0b0ff, dx, dz); continue; }
		SommetC *v = sceGuGetMemory(2 * sizeof(SommetC));
		/* traçante : seulement un segment de 6 m qui avance */
		float k = 1.0f - t->vie / 0.07f, lx = t->bx - t->ax, ly = t->by - t->ay, lz = t->bz - t->az;
		float L = sqrtf(lx * lx + ly * ly + lz * lz) + 0.01f, s0 = k * L, s1 = s0 + 6; if (s1 > L) s1 = L;
		v[0].c = t->c; v[0].x = t->ax + lx * s0 / L; v[0].y = t->ay + ly * s0 / L; v[0].z = t->az + lz * s0 / L;
		v[1].c = t->c; v[1].x = t->ax + lx * s1 / L; v[1].y = t->ay + ly * s1 / L; v[1].z = t->az + lz * s1 / L;
		sceGuDrawArray(GU_LINES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 2, 0, v);
		if (k < 0.35f && !(t->c == TRACE_PATRICK && vue_fps)) {   /* éclair de bouche : 27/12 : petite lueur douce (centre clair, bord transparent) ; à la première personne il est dessiné sur l'arme */
			SommetC *e = sceGuGetMemory(8 * sizeof(SommetC)); const float r = 0.10f; static const float C6[6] = {1, 0.5f, -0.5f, -1, -0.5f, 0.5f}, S6[6] = {0, 0.866f, 0.866f, 0, -0.866f, -0.866f}; e[0] = (SommetC){0x90a0d8ff, t->ax, t->ay, t->az};
			for (int j = 0; j < 7; j++) { float a = r * (j & 1 ? 0.6f : 1); e[j + 1] = (SommetC){0x002070ff, t->ax - dz * C6[j % 6] * a, t->ay + S6[j % 6] * a, t->az + dx * C6[j % 6] * a}; }
			sceGuDrawArray(GU_TRIANGLE_FAN, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 8, 0, e);
		}
	}
	if (arme == A_LASER && vue_fps && scene == S_JEU && !cine_actif && patrick->etat != E_MORT && recharge_t <= 0 && !balade) b_faisceau(ex, ez, dx, dz);
	/* impacts */
	{
		float rx = -dz * 0.06f, rz = dx * 0.06f; int n = 0;
		for (int i = 0; i < MAX_PARTS; i++) if (parts[i].vie > 0) n++;
		if (n) {
			sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
			SommetC *v = sceGuGetMemory(3 * n * sizeof(SommetC)); int k = 0;
			for (int i = 0; i < MAX_PARTS; i++) {
				Part *p = &parts[i]; if (p->vie <= 0) continue;
				{ float qx = p->x - ex, qy = p->y - ey, qz = p->z - ez; if (qx * qx + qy * qy + qz * qz < 2.0f) continue; }   /* v1.3 : pas de grosses gouttes collées à la caméra */
				int etin = p->c == 0xff40d8ff;
				u32 a = etin ? 255 : (u32)(p->vie * 3.0f * 255); if (a > 235 && !etin) a = 235;
				u32 c = (p->c & 0x00ffffff) | (a << 24);
				if ((p->c & 0xff) == 0x9c) {   /* coupe.c : goutte fine, étirée dans le sens de sa chute */
					float l = 0.018f, gx = rx * 0.13f, gz = rz * 0.13f, vy = p->vy;
					v[k++] = (SommetC){c, p->x - gx, p->y, p->z - gz}; v[k++] = (SommetC){c, p->x + gx, p->y, p->z + gz}; v[k++] = (SommetC){c, p->x - p->vx * l * 1.6f, p->y - vy * l * 1.6f - 0.012f, p->z - p->vz * l * 1.6f};
					continue;
				}
				float s = etin ? 0.35f : ((p->c >> 8) & 0xff) >= 0x40 ? 1.0f + (0.7f - p->vie) * 2 : 0.8f + (1.0f - p->vie) * 0.7f;   /* sang : G < 0x40 */   /* gouttes de sang plus grosses */
				{ float qx = p->x - ex, qz = p->z - ez, kd = 0.30f + sqrtf(qx * qx + qz * qz) * 0.035f; s *= kd > 1 ? 1 : kd; }   /* 27/12 : éclats plus fins de près (avant : de gros triangles clairs au premier plan) */
				v[k++] = (SommetC){c, p->x - rx * s, p->y, p->z - rz * s};
				v[k++] = (SommetC){c, p->x + rx * s, p->y, p->z + rz * s};
				v[k++] = (SommetC){c, p->x, p->y + 0.1f * s, p->z};
			}
			sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, k, 0, v);
		}
	}
	if (!pr_active) flaques_dessiner(vus, nb_vus);
	if (!pr_active) taches_dessiner(ex, ez);
	/* v1.1 : grenades en vol (petits octaèdres olive) et explosions (boule de feu puis fumée, plans face à la caméra) */
	for (int i = 0; i < 4; i++) {
		Gren *g = &grens[i]; if (!g->actif) continue;
		SommetC *v = sceGuGetMemory(24 * sizeof(SommetC)); float r = 0.05f;
		float P[6][3] = {{r, 0, 0}, {-r, 0, 0}, {0, r * 1.3f, 0}, {0, -r * 1.3f, 0}, {0, 0, r}, {0, 0, -r}};
		static const int F[8][3] = {{0, 2, 4}, {4, 2, 1}, {1, 2, 5}, {5, 2, 0}, {4, 3, 0}, {1, 3, 4}, {5, 3, 1}, {0, 3, 5}};
		for (int f = 0; f < 8; f++) for (int j = 0; j < 3; j++) {
			int q = F[f][j]; v[f * 3 + j] = (SommetC){f & 1 ? 0xff2a3a20 : 0xff3a5030, g->x + P[q][0], g->y + P[q][1], g->z + P[q][2]};
		}
		sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 24, 0, v);
	}
	if (charge.posee) {   /* bombe posée : pain d'explosif, sangles et témoin rouge qui clignote */
		static const float B[4][6] = {{0, .035f, 0, .115f, .035f, .12f}, {0, .036f, .06f, .118f, .036f, .012f}, {0, .036f, -.06f, .118f, .036f, .012f}, {0, .08f, 0, .03f, .012f, .022f}};
		static const u32 C[4] = {0xff7898a8, 0xff20262a, 0xff20262a, 0xff404448}; const float ca = cosf(charge.a), sa = sinf(charge.a); SommetC *v = sceGuGetMemory(4 * 30 * sizeof(SommetC)); int k = 0;
		for (int b = 0; b < 4; b++) for (int f = 0; f < 5; f++) {   /* pas de face dessous */
			static const signed char F[5][4][3] = {{{-1, 1, -1}, {-1, 1, 1}, {1, 1, 1}, {1, 1, -1}}, {{-1, -1, 1}, {1, -1, 1}, {1, 1, 1}, {-1, 1, 1}}, {{1, -1, -1}, {-1, -1, -1}, {-1, 1, -1}, {1, 1, -1}}, {{1, -1, 1}, {1, -1, -1}, {1, 1, -1}, {1, 1, 1}}, {{-1, -1, -1}, {-1, -1, 1}, {-1, 1, 1}, {-1, 1, -1}}};
			static const int T3[6] = {0, 1, 2, 0, 2, 3}; u32 c = b == 3 && f == 0 && fmodf(charge.t, 0.8f) < 0.4f ? 0xff2020ff : C[b]; if (f) c = 0xff000000 | (((c >> 16 & 255) * (5 + (f & 1)) / 8) << 16) | (((c >> 8 & 255) * (5 + (f & 1)) / 8) << 8) | ((c & 255) * (5 + (f & 1)) / 8);
			for (int j = 0; j < 6; j++) { const signed char *q = F[f][T3[j]]; float x = B[b][0] + q[0] * B[b][3], y = B[b][1] + q[1] * B[b][4], z = B[b][2] + q[2] * B[b][5]; v[k++] = (SommetC){c, charge.x + x * ca + z * sa, charge.y + 0.01f + y, charge.z - x * sa + z * ca}; }
		}
		sceGuDisable(GU_CULL_FACE); sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, k, 0, v); sceGuEnable(GU_CULL_FACE);
	}
	sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	ville_panaches(ex, ez, dx, dz);
	feu_dessiner(ex, ey, ez, dx, dz);
	pluie_dessiner(ex, ey, ez, dx, dz);
	if (pr_active) { pr_air(scene == S_PAUSE ? 0 : prairie_dt, temps_prairie); monde_tex_oublier(); perso_tex_oublier(); }
	sceGuDepthMask(GU_FALSE); sceGuDisable(GU_BLEND);
}

/* mains + AK de Patrick devant la caméra (vue 1re personne) */
static void dessiner_bras(float dt, int visee) {
	if (!bras_ok) return; if (!bras_la) bras_prendre();
	Perso *p = patrick;
	int c;
	Modele *mb = &mod_bras;
	if (recharge_t > 0) c = cs_bras.recharge;
	else c = cs_bras.tir;   /* arme épaulée : l'AK reste dans le champ de vision */
	if (bras_neufs) { const Arme *w = &ARMES[arme]; if (w->court) { mb = &mod_bras_m; c = clip_bras_m; } mb->arme = arme == A_BOMBE && charge.posee ? NUM_DETONATEUR : w->num; mb->arme_aussi = arme == A_LASER ? 1 : 0; }
	else if (arme == 1 && bras_m_ok) { mb = &mod_bras_m; c = clip_bras_m; }
	else if (arme == 2 && bras_g_ok) { mb = &mod_bras_g; c = clip_bras_g; }
	c += 1000 * arme;   /* clip_bras identifie (arme, clip) : t_bras repart à 0 au changement d'arme */
	if (c != clip_bras) { clip_bras = c; t_bras = 0; }
	c -= 1000 * arme;
	t_bras += dt * (c == cs_bras.marche ? p->vit / 1.8f : 1.0f);
	sceGuClear(GU_DEPTH_BUFFER_BIT);
	sceGumMatrixMode(GU_PROJECTION); sceGumLoadIdentity(); sceGumPerspective(visee_arme()->type == VISEE_SIMPLE ? FOV_NORMAL : fov, 480.0f / 272.0f, 0.04f, 20.0f);   /* machette et grenade : elles restent à l'écran quand l'image se resserre */
	/* v0.8 : le vrai AK (fusil_ak_detaille, modèle « double face ») a des faces dans les deux sens : pas d'élimination */
	sceGuDisable(GU_FOG); sceGuDisable(GU_CULL_FACE);
	lumieres(); perso_tex_oublier();
	/* v1.1 : l'arme est dessinée DANS LE REPÈRE DE LA CAMÉRA (vue = identité). Avant, elle était posée à la position du monde de l'œil
	   (x, z de 100 à 400 m) puis ramenée par la matrice de vue : la PSP calcule en flottants réduits, les sommets de l'arme tombaient
	   sur une grille d'environ 1 cm qui change à chaque pas : l'arme tremblait quand on marchait. */
	{   /* les lumières sont données dans le monde : on les tourne dans le repère de l'arme (même éclairage qu'avant) */
		float ca = cosf(p->a), sa = sinf(p->a), ct = cosf(-tangage), st = sinf(-tangage);
		ScePspFVector3 *lv[3]; ScePspFVector3 soleil = {0.45f, 0.8f, 0.4f}, ciel = {-0.5f, 0.55f, -0.45f}, sol_r = {0.0f, -1.0f, 0.0f};
		if (climat && climat->dir[1] > 0) soleil = (ScePspFVector3){climat->dir[0], climat->dir[1] + (SOLEIL_BAS(climat) ? 0.12f : 0), climat->dir[2]};
		lv[0] = &soleil; lv[1] = &ciel; lv[2] = &sol_r;
		for (int i = 0; i < 3; i++) {
			float x = lv[i]->x, y = lv[i]->y, z = lv[i]->z;
			float x1 = x * ca - z * sa, z1 = x * sa + z * ca;          /* Ry(a)^T */
			float y2 = y * ct + z1 * st, z2 = -y * st + z1 * ct;       /* Rx(-t)^T */
			lv[i]->x = -x1; lv[i]->y = y2; lv[i]->z = -z2;              /* Ry(pi) */
		}
		sceGuLight(0, GU_DIRECTIONAL, GU_DIFFUSE_AND_SPECULAR, &soleil);   /* reflet du soleil sur le métal de l'AK (v0.8), discret pour la peau des mains */
		sceGuLight(1, GU_DIRECTIONAL, GU_DIFFUSE, &ciel);
		sceGuLight(2, GU_DIRECTIONAL, GU_DIFFUSE, &sol_r);
		sceGuLightColor(0, GU_SPECULAR, 0xff90b0d0);
		sceGuMaterial(GU_SPECULAR, 0xff505050); sceGuSpecular(14.0f);
	}
	sceGumMatrixMode(GU_VIEW); sceGumLoadIdentity();
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity();
	if (arme == A_MITR && !bras_soldat) {   /* mitrailleuse à la porte de l'hélicoptère : elle suit le regard */
		static float km; if (p->rafale == 6) km = 1; else if (km > 0 && (km -= dt * 12) < 0) km = 0;
		sceGumTranslate(&(ScePspFVector3){0, -1.62f, -0.62f + 0.035f * km}); sceGumRotateY(PI); sceGumUpdateMatrix(); modele_dessiner(&mod_mitr, 0, 0); sceGuDisable(GU_LIGHTING);
		if (p->rafale > 3) {
			sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_FIX, 0, 0xffffffff); float s = 0.13f + alea() * 0.09f, y = 1.16f, z = 1.42f; SommetC *e = sceGuGetMemory(12 * sizeof(SommetC));
			for (int k = 0; k < 4; k++) { float a = k * 1.5708f + alea(), c = cosf(a) * s, q = sinf(a) * s; e[k * 3] = (SommetC){0xf0a0f0ff, 0, y, z}; e[k * 3 + 1] = (SommetC){0x002080ff, c, y + q, z}; e[k * 3 + 2] = (SommetC){0xa040a0ff, c * 0.4f - q * 0.25f, y + q * 0.4f + c * 0.25f, z}; }
			sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 12, 0, e); sceGuDisable(GU_BLEND);
		}
		return;
	}
	{   /* v1.1 : gestes de l'arme, dans le repère de la caméra (autour de la main) : changement, coup de machette, lancer de grenade */
		float dy = 0, rz = 0, ry = 0, rx = 0, tx = 0, tz = 0;
		if (chg_t > 0) { float k = chg_t / CHG_DUREE; dy -= 0.28f * k * k; }   /* 26/12 : l'arme choisie est déjà là, elle monte */
		if (recharge_t > 0 && ARMES[arme].court) { float k = 1 - recharge_t / ARMES[arme].recharge, s = sinf(PI * k); dy -= 0.16f * s; rx -= 0.5f * s; rz += 0.35f * s; }   /* une main : l'arme descend, le chargeur change hors du cadre */
		if (coup_t > 0) {
			float u = 1 - coup_t / 0.45f, a;
			if (u < 0.3f) { a = u / 0.3f; a = a * a * (3 - 2 * a); rz = 0.7f * a; ry = 0.4f * a; dy += 0.05f * a; }
			else if (u < 0.65f) { a = (u - 0.3f) / 0.35f; a = a * a * (3 - 2 * a); rz = 0.7f - 1.5f * a; ry = 0.4f - 0.8f * a; dy += 0.05f - 0.10f * a; tz = -0.1f * sinf(PI * a); }
			else { a = (u - 0.65f) / 0.35f; a = a * a * (3 - 2 * a); rz = -0.8f * (1 - a); ry = -0.4f * (1 - a); dy += -0.05f * (1 - a); }
		}
		if (lance_t > 0) {
			float u = 1 - lance_t / 0.9f, k, a;
			if (u < 0.42f) {
				k = u / 0.42f; a = k * k; dy += 0.10f * a; tz += 0.10f * a; rx = -0.55f * a;
				if (k > 0.72f) { float f = (k - 0.72f) / 0.28f; tz -= 0.38f * f; rx += 1.1f * f; dy -= 0.05f * f; }
			} else if (u < 0.7f) dy = -0.8f;                                   /* la main est vide : elle quitte l'écran */
			else { a = (u - 0.7f) / 0.3f; a = a * a * (3 - 2 * a); dy = -0.8f * (1 - a); }   /* nouvelle grenade */
		}
		sceGumTranslate(&(ScePspFVector3){tx, dy, tz}); sceGumRotateZ(rz); sceGumRotateY(ry); sceGumRotateX(rx);
	}
	sceGumRotateY(PI);   /* l'avant de l'arme (+z) devient l'avant de la caméra (-z) */
	/* balancement de la marche (le clip de tir est fixe) */
	static float pas; static int pas_n; pas += dt * p->vit * 1.9f;
	{   /* v1.1 : un bruit de pas réel à chaque pas (même phase que le balancement) */
		int n = (int)(pas / 3.14159f);
		if (n != pas_n) { pas_n = n; if (p->vit > 0.5f) son_jouer(SON_PAS0 + (int)(alea() * 3.99f), p->vit > 4.5f ? 0.15f : 0.09f, (n & 1) ? 0.12f : -0.12f); }
	}
	const Visee *vi = visee_arme(); float vk = vi->type == VISEE_SIMPLE ? 0 : visee_k;
	float bal = visee ? 0.3f - 0.2f * vk : p->vit > 4.5f ? 1.8f : 1.0f, bx = sinf(pas) * 0.012f * bal, by = (cosf(2 * pas) - 1.0f) * 0.007f * bal;   /* v1.1 : courbe lisse (avant |cos| : pointe brusque à chaque pas) */
	static float kick; if (p->rafale == 6) kick = 1; else if (kick > 0) { kick -= dt * 10; if (kick < 0) kick = 0; }   /* v1.1 : recul lissé : l'arme recule et se relève à chaque coup, puis revient */
	const float rec = ARMES[arme].recul; float recul = ((p->rafale > 3 ? -0.012f : 0) - 0.022f * kick) * rec;
	const float hx = ARMES[arme].ox, hy = ARMES[arme].oy, hz = ARMES[arme].oz; ScePspFVector3 off = {hx + bx, hy + by, hz + recul};
	if (vk > 0) {   /* visée : le cran et le guidon viennent se placer devant l'œil, au centre de l'écran */
		off.x += (vi->x - hx) * vk; off.y += (vi->y - hy) * vk; { float kz = ARMES[arme].court ? vk * 4 : vk; if (kz > 1) kz = 1; off.z += (vi->z - hz) * kz; }   /* une main : le bras recule d'abord, sinon l'intérieur de la manche passe devant l'œil */
		sceGumRotateX((vi->incl - 0.010f * kick * rec) * vk);
	}
	if (rec > 1.5f) sceGumRotateX(-0.030f * kick * rec * (1 - 0.7f * vk));   /* gros calibres : le canon se lève */
	sceGumTranslate(&off);   /* armes à une main : la main du clip « debout_machette » pend à 32 cm sous l'œil, ox, oy, oz la remontent dans le champ */
	sceGumUpdateMatrix();
	if (visee_lunette()) { sceGuDisable(GU_LIGHTING); return; }   /* œil dans la lunette : seul le réticule est dessiné (hud_visee) */
	/* le clip de tir fait bouger l'arme en boucle : en visant il est figé sur sa première image, sinon la mire quitterait le centre */
	if (vk >= 1 && recharge_t <= 0) modele_dessiner(mb, clip_bras - 1000 * arme, 0);
	else modele_dessiner_melange(mb, clip_bras - 1000 * arme, t_bras, clip_bras - 1000 * arme, 0, recharge_t > 0 ? 0 : vk);
	sceGuDisable(GU_LIGHTING);
	if (p->rafale > 4 && arme != A_VSS) {   /* 27/12 (dev : « réduis l'éclairage, ce n'est pas professionnel ») : une bouffée de gaz pâle, courte et douce, au bout du canon ; plus d'étoile colorée */
		sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_FIX, 0, 0xffffffff); sceGuDisable(GU_CULL_FACE);
		float x = ARMES[arme].bx, y = ARMES[arme].by, z = ARMES[arme].bz, s = (0.022f + alea() * 0.012f) * (rec > 1.5f ? 1.35f : ARMES[arme].court ? 0.6f : 1), tour = alea() * 6.28f;
		if (vk > 0) { s *= 1 - 0.55f * vk; y -= 0.012f * vk; }   /* en visant : plus petit et plus bas, il ne cache pas la cible */
		SommetC *e = sceGuGetMemory(12 * sizeof(SommetC)); u32 coeur = p->rafale > 5 ? 0x78a8d0f0 : 0x3c90b8e0; e[0] = (SommetC){coeur, x, y, z};
		for (int k = 0; k < 11; k++) { int q = k % 10; float a = tour + q * 0.6283f, r = s * (q & 1 ? 0.55f : 1.0f + 0.35f * ((q * 7) % 5) / 5.0f); e[k + 1] = (SommetC){0x003070c0, x + cosf(a) * r, y + sinf(a) * r, z}; }
		sceGuDrawArray(GU_TRIANGLE_FAN, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, 12, 0, e);
		sceGuDisable(GU_BLEND);
	}
}

/* v1.3 : HUD refait (refonte demandée par dev) : panneaux noirs translucides à fines bordures, blanc/gris pour l'information, vert pour la santé, rouge pour les alertes, jaune pour les objectifs */
#define HUD_PANNEAU 0x78000000
#define HUD_ALLIE 0xff8cd078
#define HUD_BORD 0x38ffffff
#define HUD_JAUNE 0xff4cc8e8
#define HUD_ROUGE 0xff3c3cd0
static u32 hud_alpha(u32 c, float k) { u32 a = (u32)((c >> 24) * (k < 0 ? 0 : k > 1 ? 1 : k)); return (a << 24) | (c & 0x00ffffff); }
static u32 hud_mix(int r1, int g1, int b1, int r2, int g2, int b2, float t) {   /* mélange de deux couleurs RGB -> ABGR opaque */
	if (t < 0) t = 0; if (t > 1) t = 1;
	return 0xff000000 | ((u32)(b1 + (b2 - b1) * t) << 16) | ((u32)(g1 + (g2 - g1) * t) << 8) | (u32)(r1 + (r2 - r1) * t);
}
static void hud_cadre(int x, int y, int w, int h, u32 bord) {   /* panneau translucide + contour d'1 pixel */
	hud_degrade(x, y, w, h, HUD_PANNEAU_H, HUD_PANNEAU_B);   /* 27/12 : bleu nuit translucide en dégradé, un trait fin en haut et en bas seulement */
	hud_rect(x, y, w, 1, bord); hud_rect(x, y + h - 1, w, 1, hud_alpha(bord, 0.45f));
}
static int radar_place(float x, float z, float R, float *sx, float *sy) {   /* point du monde -> radar (haut = devant) ; 0 s'il est hors portée : alors ramené sur le bord */
	float dx = x - patrick->x, dz = z - patrick->z, fx = sinf(patrick->a), fz = cosf(patrick->a);
	*sx = (dx * fz - dz * fx) * -R / 50.0f; *sy = -(dx * fx + dz * fz) * R / 50.0f;
	float d = sqrtf(*sx * *sx + *sy * *sy); if (d <= R - 4) return 1;
	*sx *= R / d; *sy *= R / d; return 0;
}
static void radar_pointe(float x, float y, float a, int losange, float t, u32 c) {   /* losange (but dans le radar) ou pointe tournée vers l'extérieur */
	typedef struct { u32 c; float x, y, z; } V; V *v = sceGuGetMemory(6 * sizeof(V)); float ax = sinf(a), ay = -cosf(a);
	if (losange) { v[0] = (V){c, x, y - t, 0}; v[1] = (V){c, x + t, y, 0}; v[2] = (V){c, x - t, y, 0}; v[3] = (V){c, x, y + t, 0}; v[4] = v[1]; v[5] = v[2]; }
	else { v[0] = (V){c, x + ax * t, y + ay * t, 0}; v[1] = (V){c, x - ax * t * 0.7f - ay * t, y - ay * t * 0.7f + ax * t, 0}; v[2] = (V){c, x - ax * t * 0.7f + ay * t, y - ay * t * 0.7f - ax * t, 0}; }
	sceGuDisable(GU_TEXTURE_2D); sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, losange ? 6 : 3, 0, v);
}
static void radar(void) {
	/* radar circulaire (haut = devant) : portée réelle 50 m ; seuls les M23 en ALERTE (détectés par le système de jeu) sont rouges ; les civils sont blancs */
	float cx = 40, cy = 272 - 40, R = 30;
	hud_disque(cx, cy, R + 1.5f, 0x90000000, 0x90000000);
	hud_disque(cx, cy, R, 0x60342c22, 0x70140f0c);   /* 27/12 : fond bleu nuit, plus de contraste avec les points */
	hud_anneau(cx, cy, R * 0.5f - 0.4f, R * 0.5f + 0.4f, 0x28ffffff);
	hud_anneau(cx, cy, R - 0.8f, R + 0.8f, 0x90d0d0c8);
	hud_rect((int)cx - 1, (int)(cy - R) - 3, 2, 4, 0xc0ffffff); hud_rect((int)cx - 1, (int)(cy + R) - 1, 2, 4, 0x80ffffff);   /* repères avant / arrière */
	hud_rect((int)(cx - R) - 3, (int)cy - 1, 4, 2, 0x80ffffff); hud_rect((int)(cx + R) - 1, (int)cy - 1, 4, 2, 0x80ffffff);
	{   /* cône de vue */
		typedef struct { u32 c; float x, y, z; } V; V *v = sceGuGetMemory(3 * sizeof(V));
		v[0] = (V){0x48ffffff, cx, cy, 0}; v[1] = (V){0x00ffffff, cx - R * 0.5f, cy - R * 0.86f, 0}; v[2] = (V){0x00ffffff, cx + R * 0.5f, cy - R * 0.86f, 0};
		sceGuDisable(GU_TEXTURE_2D); sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 3, 0, v);
	}
	{ float sx, sy; radar_place(patrick->x, patrick->z - 500, R, &sx, &sy); float l = (R + 0.5f) / sqrtf(sx * sx + sy * sy + 0.01f); hud_disque(cx + sx * l, cy + sy * l, 5.5f, 0xd0181210, 0xd0181210); hud_texte((int)(cx + sx * l + 0.5f), (int)(cy + sy * l) - 8, "N", 1, 0xfff0f0f0, 1); }   /* nord des cartes */
	for (int t = 0; t < 2; t++) for (int i = 0; i < nb_persos; i++) {   /* habitants et alliés d'abord, ennemis par-dessus */
		Perso *p = &persos[i];
		if (p == patrick || p->etat == E_MORT || (p->type == T_M23) != t) continue;
		if (t && p->etat != E_ALERTE) continue;   /* pas d'ennemi non détecté */
		float sx, sy; if (!radar_place(p->x, p->z, R, &sx, &sy)) continue;   /* 24/12 : gauche et droite étaient inversées */
		if (t) { float g = p->rafale > 2 ? 4.4f : 3.6f; radar_pointe(cx + sx, cy + sy, 0, 1, g + 1.2f, 0xc0000000); radar_pointe(cx + sx, cy + sy, 0, 1, g, 0xff3838ff); }   /* ennemi : losange rouge, plus gros quand il tire */
		else if (p->type == T_FARDC) { hud_rect((int)(cx + sx) - 2, (int)(cy + sy) - 2, 4, 4, 0xa0000000); hud_rect((int)(cx + sx) - 1, (int)(cy + sy) - 1, 3, 3, HUD_ALLIE); }   /* allié : carré vert */
		else hud_disque(cx + sx, cy + sy, 1.6f, 0xc0e0e0e0, 0xc0e0e0e0);   /* habitant : point blanc */
	}
	if (K12(camp.mission) && !cine_actif) {   /* 24/12 : véhicules du M23, puis direction du but (ocre) ou des derniers M23 (rouge) avec la distance */
		for (int i = 0; i < MAX_ENGINS; i++) { Engin *g = &engins[i]; if (!engin_ennemi(g)) continue; float sx, sy; if (radar_place(g->x, g->z, R, &sx, &sy)) hud_rect((int)(cx + sx) - 3, (int)(cy + sy) - 3, 6, 6, 0xff3030ff); }
		float bx = k12_but_x, bz = k12_but_z; int but = but_actif();
		if (but || repere_ennemi(&bx, &bz)) {
			u32 c = but ? 0xff4cb0e8 : 0xff3030ff; float sx, sy, dx = bx - patrick->x, dz = bz - patrick->z; int dedans = radar_place(bx, bz, R, &sx, &sy);
			radar_pointe(cx + sx, cy + sy, atan2f(sx, -sy), dedans, 7.5f, 0xe0000000); radar_pointe(cx + sx, cy + sy, atan2f(sx, -sy), dedans, 5.5f, c);
			char b[24]; sprintf(b, but ? "%d m" : "M23 : %d m", (int)sqrtf(dx * dx + dz * dz)); int w = hud_largeur(b, 1) + 8, x = but ? 40 - w / 2 : 8; hud_rect(x, 182, w, 14, 0xa0000000); hud_texte(x + 4, 183, b, 1, but ? c : 0xff7070ff, 0);
		}
	}
	typedef struct { u32 c; float x, y, z; } V; V *v = sceGuGetMemory(3 * sizeof(V));   /* Patrick : pointe jaune clair */
	v[0] = (V){0xff80e8ff, cx, cy - 5, 0}; v[1] = (V){0xff80e8ff, cx - 3.2f, cy + 3.5f, 0}; v[2] = (V){0xff80e8ff, cx + 3.2f, cy + 3.5f, 0};
	sceGuDrawArray(GU_TRIANGLES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 3, 0, v);
}

/* réticule v1.3 : 4 traits fins avec contour sombre, un point central et, en visant, un anneau de 12 points ; l'écart s'ouvre quand on bouge ou tire */
static void reticule(int x, int y, int ecart, u32 c, int anneau) {
	int L = anneau ? 4 : 6;
	hud_rect(x - 2, y - ecart - L - 1, 4, L + 2, 0x80000000); hud_rect(x - 2, y + ecart - 1, 4, L + 2, 0x80000000);
	hud_rect(x - ecart - L - 1, y - 2, L + 2, 4, 0x80000000); hud_rect(x + ecart - 1, y - 2, L + 2, 4, 0x80000000);
	hud_rect(x - 1, y - ecart - L, 2, L, c); hud_rect(x - 1, y + ecart, 2, L, c);
	hud_rect(x - ecart - L, y - 1, L, 2, c); hud_rect(x + ecart, y - 1, L, 2, c);
	hud_rect(x - 2, y - 2, 4, 4, 0x80000000); hud_rect(x - 1, y - 1, 2, 2, c);
	if (anneau) {
		static const signed char ax[12] = {20, 17, 10, 0, -10, -17, -20, -17, -10, 0, 10, 17}, ay[12] = {0, 10, 17, 20, 17, 10, 0, -10, -17, -20, -17, -10};
		for (int i = 0; i < 12; i++) { hud_rect(x + ax[i] - 1, y + ay[i] - 1, 3, 3, 0x70000000); hud_rect(x + ax[i], y + ay[i], 1, 1, (c & 0x00ffffff) | 0xb0000000); }
	}
}

/* réticules de visée. Renvoie 1 si le réticule ordinaire doit aussi être dessiné. */
static void hud_reperes_cible(int x, int y, u32 c) {   /* 4 petits coins autour de l'ennemi verrouillé */
	for (int i = 0; i < 4; i++) {
		int sx = i & 1 ? 1 : -1, sy = i & 2 ? 1 : -1, px = x + sx * 11, py = y + sy * 13;
		hud_rect(sx > 0 ? px - 4 : px, py, 5, 1, c); hud_rect(px, sy > 0 ? py - 4 : py, 1, 5, c);
	}
}
static void hud_lunette(int type, u32 c) {   /* cercle de la lunette (tout le reste est noir) et sa croix : 1 bande de triangles + des traits */
	const int N = 48; const float R = type == VISEE_PRECISION ? 126 : 112;
	typedef struct { u32 c; float x, y, z; } V; V *v = sceGuGetMemory(2 * (N + 1) * sizeof(V));
	for (int i = 0; i <= N; i++) {
		float a = i * 2 * PI / N, ca = cosf(a), sa = sinf(a);
		v[2 * i] = (V){0xff000000, 240 + ca * R, 136 + sa * R, 0}; v[2 * i + 1] = (V){0xff000000, 240 + ca * 290, 136 + sa * 290, 0};
	}
	sceGuDisable(GU_TEXTURE_2D); sceGuDrawArray(GU_TRIANGLE_STRIP, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 2 * (N + 1), 0, v);
	hud_anneau(240, 136, R - 7, R + 1, 0x90000000);
	int r = (int)R; u32 n = 0xe0000000;
	if (type == VISEE_PRECISION) {
		hud_rect(240 - r, 135, r - 44, 3, n); hud_rect(284, 135, r - 44, 3, n); hud_rect(239, 180, 3, r - 44, n);   /* branches épaisses */
		hud_rect(196, 136, 40, 1, n); hud_rect(245, 136, 40, 1, n); hud_rect(240, 96, 1, 36, n); hud_rect(240, 141, 1, 40, n);   /* croix fine, centre dégagé */
		for (int i = 1; i <= 3; i++) { hud_rect(240 - i * 12, 134, 1, 5, n); hud_rect(240 + i * 12, 134, 1, 5, n); hud_rect(238, 136 + i * 12, 5, 1, n); }
	} else {
		hud_rect(240 - r, 136, r - 16, 1, n); hud_rect(257, 136, r - 16, 1, n); hud_rect(240, 153, 1, r - 16, n);
		hud_anneau(240, 136, 13, 14.5f, n);
	}
	hud_rect(239, 135, 3, 3, 0x90000000); hud_rect(240, 136, 1, 1, c);
}

static void ville_hud(void);
/* morceaux du HUD, aussi utilisés en ligne */
static void hud_sante(void) {
	char b[96];
	if (flash_rouge > 0) {   /* coup reçu : bords de l'écran rouges */
		u32 a = (u32)(flash_rouge * 400); if (a > 200) a = 200; u32 c = (a << 24) | 0x0000b0;
		hud_degrade(0, 0, 480, 40, c, 0x000000b0); hud_degrade(0, 232, 480, 40, 0x000000b0, c);
	}
	int pv = patrick->pv;
	if (pv < 35 && patrick->etat != E_MORT) {   /* santé basse : vignette rouge qui bat */
		u32 a = (u32)(60 + 50 * sinf(temps_scene * 6)); u32 c = (a << 24) | 0x000090;
		hud_degrade(0, 0, 480, 60, c, 0x00000090); hud_degrade(0, 212, 480, 60, 0x00000090, c);
	}
	/* ---- santé (haut gauche) : barre verte -> jaune -> rouge liée à patrick->pv ; la perte reste visible une seconde en blanc cassé puis se résorbe ; clignotement modéré sous 25 */
	{
		static float pv_trainee = 100, pv_prec = 100; static float t_prec;
		float dts = temps_scene - t_prec; if (dts < 0 || dts > 0.2f) dts = 0.016f; t_prec = temps_scene;
		if (pv > pv_trainee) pv_trainee = (float)pv;
		if (pv < pv_prec - 0.5f) pv_trainee = pv_trainee > pv_prec ? pv_trainee : pv_prec;   /* nouvelle perte : la traînée part de l'ancienne valeur */
		if (pv_trainee > pv) { pv_trainee -= 28.0f * dts * (pv_trainee - pv > 12 ? 1.6f : 1.0f); if (pv_trainee < pv) pv_trainee = (float)pv; }
		pv_prec = (float)pv;
		int vie = pv < 0 ? 0 : pv > 100 ? 100 : pv;
		float crit = (vie < 25 && patrick->etat != E_MORT) ? 0.65f + 0.35f * sinf(temps_scene * 7.0f) : 1.0f;
		static float choc; if (pv_trainee > pv + 0.5f && flash_rouge > 0.35f && choc <= 0) choc = 0.22f; if (choc > 0) choc -= dts;
		const int sx = choc > 0 ? (int)(sinf(choc * 90) * 2.4f) : 0;   /* 27/12 : le panneau tressaille à peine quand Patrick est touché */
		#define SX(v) ((v) + sx)
		hud_cadre(SX(8), 8, 140, 18, vie < 25 ? hud_alpha(HUD_ROUGE, 0.5f + 0.5f * crit) : HUD_BORD);
		u32 ch = vie > 60 ? hud_mix(110, 170, 100, 110, 170, 100, 0) : vie > 35 ? hud_mix(224, 196, 70, 110, 170, 100, (vie - 35) / 25.0f) : hud_mix(210, 60, 50, 224, 196, 70, (vie - 12) / 23.0f);
		u32 cb = (ch & 0xff000000) | (((ch >> 16 & 0xff) * 6 / 10) << 16) | (((ch >> 8 & 0xff) * 6 / 10) << 8) | ((ch & 0xff) * 6 / 10);
		u32 cx_ = vie < 25 ? hud_alpha(HUD_ROUGE, crit) : 0xffe8e8e8; hud_rect(SX(13), 16, 8, 2, cx_); hud_rect(SX(16), 13, 2, 8, cx_);   /* croix médicale */
		hud_rect(SX(26), 13, 92, 8, 0x90000000);
		int wl = (int)(92 * pv_trainee / 100.0f), wv = 92 * vie / 100;
		if (wl > wv) hud_rect(SX(26), 13, wl, 8, 0xb0d8e0e0);
		if (wv > 0) hud_degrade(SX(26), 13, wv, 8, hud_alpha(ch, crit), hud_alpha(cb, crit));
		for (int q = 1; q < 4; q++) hud_rect(SX(26 + 23 * q), 13, 1, 8, 0x90100c0a);   /* quatre segments : on lit l'état sans lire le nombre */
		sprintf(b, "%d", vie); hud_texte(SX(143), 9, b, 1, vie > 60 ? 0xf0ffffff : hud_alpha(ch, crit), 2);
		#undef SX
		if (couvert && patrick->etat != E_MORT && !k12_calme()) {   /* à couvert : étiquette sous la santé */
			const char *t = couvert == 1 ? (oeil_h < 1.3f ? "À COUVERT" : "TIR À COUVERT") : (pench_x * pench_x + pench_z * pench_z > 0.1f ? "PENCHÉ" : "AU MUR");
			hud_cadre(8, 63, hud_largeur(t, 1) + 14, 14, HUD_BORD); hud_texte(15, 64, t, 1, 0xffffffff, 0);
		}
	}
}
static void hud_silhouette(int a, u32 c) {   /* même place que l'AK : 48 x 16 en (344, 240) */
	static const u32 bois = 0xe0486890;
	switch (a) {
	case A_SVD: hud_rect(344, 246, 12, 2, bois); hud_rect(344, 246, 3, 7, bois); hud_rect(344, 252, 11, 2, bois); hud_rect(355, 245, 13, 4, c); hud_rect(368, 245, 10, 4, bois); hud_rect(378, 246, 16, 1, c); hud_rect(362, 249, 4, 5, c); hud_rect(354, 240, 12, 3, c); hud_rect(359, 243, 2, 2, c); break;
	case A_VSS: hud_rect(344, 246, 12, 2, bois); hud_rect(344, 246, 3, 7, bois); hud_rect(344, 252, 11, 2, bois); hud_rect(355, 245, 12, 4, c); hud_rect(367, 245, 21, 3, c); hud_rect(363, 249, 4, 4, c); hud_rect(354, 240, 12, 3, c); hud_rect(359, 243, 2, 2, c); break;
	case A_LASER: hud_rect(346, 242, 10, 6, c); hud_rect(344, 242, 3, 9, c); hud_rect(356, 241, 22, 5, c); hud_rect(378, 242, 10, 2, c); hud_rect(363, 246, 4, 9, c); hud_rect(370, 246, 9, 4, 0xe0303030); hud_rect(379, 247, 14, 2, 0xff3030ff); break;
	case A_MITR: break;
	case A_POMPE: hud_rect(344, 246, 9, 7, bois); hud_rect(352, 245, 5, 4, bois); hud_rect(357, 243, 10, 5, c); hud_rect(367, 243, 25, 2, c); hud_rect(370, 245, 11, 4, bois); break;
	case A_PM: hud_rect(352, 242, 22, 6, c); hud_rect(374, 244, 7, 2, c); hud_rect(353, 248, 5, 8, bois); hud_rect(364, 248, 4, 9, c); break;
	case A_PISTOLET: hud_rect(354, 242, 20, 5, c); hud_rect(355, 247, 6, 9, 0xe0686868); hud_rect(363, 247, 4, 3, 0x90d8d8d8); break;
	case A_BOMBE: if (charge.posee) { hud_rect(360, 244, 8, 13, c); hud_rect(362, 246, 4, 3, 0xff3030e0); hud_rect(366, 238, 1, 6, c); } else { hud_rect(352, 242, 24, 14, 0xe07898a8); hud_rect(363, 242, 1, 14, 0xff304048); hud_rect(352, 245, 24, 2, 0xff202428); hud_rect(352, 251, 24, 2, 0xff202428); hud_rect(361, 247, 6, 3, 0xff3030e0); } break;
	}
}
static void hud_arme(int visee) {
	char b[96];
	/* ---- arme (bas droite) : silhouette, nom, chargeur / réserve ; rechargement et chargeur presque vide signalés */
	{
		const Arme *w = &ARMES[arme]; const int feu = est_feu(arme), mun = *arme_balles(arme), res = *arme_stock(arme);
		int bas = feu && mun <= w->chargeur / 4 && recharge_t <= 0;
		float pulse = 0.55f + 0.45f * sinf(temps_scene * 8.0f);
		u32 bord = bas ? hud_alpha(HUD_ROUGE, 0.5f + 0.5f * pulse) : HUD_BORD;
		if (arme == A_MITR) { hud_cadre(372, 250, 100, 16, HUD_BORD); hud_texte(466, 250, "PKP  sans fin", 1, 0xe0e0e0e0, 2); }   /* 27/12 : à bord, un petit panneau : il cachait la mitrailleuse */
		else {
		hud_cadre(340, 226, 132, 40, bord);
		/* silhouette (rectangles) : même hauteur pour les trois armes, 38 x 16 en (346, 238) */
		u32 ic = 0xe0d8d8d8;
		if (arme == 0) {
			hud_rect(346, 242, 10, 6, ic); hud_rect(344, 242, 3, 9, ic);          /* crosse */
			hud_rect(356, 241, 22, 5, ic); hud_rect(378, 242, 12, 2, ic);          /* boîtier et canon */
			hud_rect(363, 246, 4, 10, ic); hud_rect(364, 254, 5, 3, ic);           /* chargeur courbe */
			hud_rect(358, 245, 4, 6, 0xc0b0b0b0);                                  /* poignée */
		} else if (arme == 1) {
			hud_rect(346, 245, 10, 4, 0xe0786048); hud_rect(356, 243, 26, 6, ic); hud_rect(382, 244, 6, 4, ic); hud_rect(388, 245, 2, 2, ic);   /* manche, lame */
		} else if (arme != A_GRENADE) hud_silhouette(arme, ic);
		else {
			hud_disque(362, 248, 7, ic, 0xe0a8a8a8); hud_rect(358, 238, 8, 3, 0xe0909090); hud_rect(367, 238, 7, 2, 0xe0909090);
		}
		hud_texte(346, 228, w->nom, 1, 0xc0e0e0e0, 0);
		if (feu) {
			u32 cm = !bas ? 0xffffffff : mun ? hud_alpha(0xff6090ff, 0.55f + 0.45f * pulse) : HUD_ROUGE;
			sprintf(b, "%d", mun); hud_texte(432, 233, b, 2, cm, 2);
			sprintf(b, "/ %d", res); hud_texte(437, 242, b, 1, 0xffb8b8b8, 0);
			if (recharge_t > 0) {   /* rechargement : la rangée de balles devient une barre de progression */
				float k = 1 - recharge_t / w->recharge; hud_rect(346, 259, 120, 3, 0x70000000); hud_rect(346, 259, (int)(120 * k), 3, HUD_JAUNE);
			} else for (int i = 0; i < w->chargeur; i++) {
				int x = 346 + i * 120 / w->chargeur;
				hud_rect(x, 259, 120 / w->chargeur - 2, 4, i < mun ? (bas ? hud_alpha(HUD_ROUGE, 0.6f + 0.4f * pulse) : 0xffd8d8d8) : 0x40ffffff);
			}
		} else if (arme == 1) {
			hud_texte(420, 238, "Mêlée", 1, 0xffb8b8b8, 0); hud_texte(346, 252, "R : frapper", 1, 0xffa0a0a0, 0);
		} else if (arme == A_BOMBE) {
			sprintf(b, "%d", bombes); hud_texte(466, 233, b, 2, 0xffffffff, 2);
			hud_texte(346, 252, charge.posee ? "R : faire sauter" : "R : poser", 1, charge.posee ? HUD_JAUNE : 0xffa0a0a0, 0);
		} else {
			sprintf(b, "%d", grenades); hud_texte(466, 233, b, 2, grenades ? 0xffffffff : HUD_ROUGE, 2);
			hud_texte(346, 252, "R : lancer", 1, 0xffa0a0a0, 0);
		} }
		/* équipement : grenades réellement disponibles, au-dessus du panneau (le chargeur n'est pas répété) */
		if (grenades > 0 && arme != 2 && arme != A_MITR) {
			hud_cadre(412, 210, 60, 14, HUD_BORD);
			for (int g = 0; g < grenades && g < 6; g++) { hud_disque(422 + g * 7, 217, 2.6f, 0xe0b0b0b0, 0xe0808080); }
			if (grenades > 6) hud_texte(466, 212, "+", 1, 0xffd0d0d0, 2);
		}
	}
	if (est_feu(arme) && recharge_t > 0) hud_texte(240, 168, "RECHARGEMENT", 1, hud_alpha(HUD_JAUNE, 0.6f + 0.4f * sinf(temps_scene * 10.0f)), 1);
	else if (est_feu(arme) && *arme_balles(arme) == 0) hud_texte(240, 168, *arme_stock(arme) ? "SELECT : recharger" : "Plus de munitions", 1, HUD_ROUGE, 1);
	if (!en_ligne) { radar(); if (!K12(camp.mission) || !k12_fini) ville_hud(); }
#ifdef PORTABLE   /* au doigt, le bouton montre la posture */
	port_posture(accroupi);
	if (accroupi && !va_actif())
#else
	if (he_posture_nom())
#endif
	{ hud_rect(76, 250, 56, 14, 0x78000000); hud_texte(104, 251, he_posture_nom(), 1, HUD_JAUNE, 1); }
#ifdef PORTABLE
	va_cercle();
#endif
	/* réticule : toujours visible en vue 1re personne ; en visant, il se cale sur la cible */
#ifndef PORTABLE
	if (!vue_fps && he_actif()) he_reticule(visee); else
#endif
	if (vue_fps || visee) {
		int x = 240, y = 136; u32 c = 0xf0e8e8e8; int ecart = (visee ? 3 : 6) + (int)(patrick->vit > 0.5f ? (patrick->vit > 4.5f ? 7 : 3) : 0) * (visee ? 0 : 1) + (en_raf ? 4 : 0);
		if (cible >= 0 && visee && projeter(persos[cible].x, persos[cible].y + 1.2f, persos[cible].z, &x, &y)) c = 0xff4c54b0;
		{ static float ec_l = 6; ec_l += ((float)ecart - ec_l) * (ecart > ec_l ? 0.6f : 0.18f); ecart = (int)(ec_l + 0.5f); }   /* s'ouvre vite au tir, revient progressivement */
		int type = vue_fps ? visee_arme()->type : VISEE_SIMPLE, mire = visee && visee_levee() && type != VISEE_SIMPLE;
		if (mire && visee_k > 0.6f) {   /* la mire de l'arme (ou la lunette) sert de réticule : un point discret sur le guidon, et la cible verrouillée encadrée */
			if (type == VISEE_METAL) { hud_rect(239, 135, 3, 3, 0x80000000); hud_rect(240, 136, 1, 1, cible >= 0 ? 0xff4c54ff : 0xffffffff); }
			if (cible >= 0) hud_reperes_cible(x, y, 0xd04c54ff);
		} else if (visee && vue_fps && arme == A_MACHETTE) {   /* machette : deux crochets, portée du geste */
			for (int i = -1; i <= 1; i += 2) { hud_rect(x + i * 15 - 1, y - 9, 2, 18, c); hud_rect(x + (i < 0 ? -15 : 11), y - 9, 4, 1, c); hud_rect(x + (i < 0 ? -15 : 11), y + 8, 4, 1, c); }
			hud_rect(x - 1, y - 1, 2, 2, c);
		} else reticule(x, y, ecart, c, visee && type == VISEE_SIMPLE);   /* hanche, grenade (anneau), 3e personne : réticules d'avant */
		if (cible >= 0 && visee) { char d[16]; float dx = persos[cible].x - patrick->x, dz = persos[cible].z - patrick->z; sprintf(d, "%d m", (int)sqrtf(dx * dx + dz * dz)); hud_texte(x + 14, y + 6, d, 1, c, 0); }
	}
	if (marque_touche > 0) {   /* marque de touche : croix en X */
		typedef struct { u32 c; float x, y, z; } V; V *v = sceGuGetMemory(8 * sizeof(V)); u32 c = 0xffffffff;
		float o = 5, l = 11;
		v[0] = (V){c, 240 - o, 136 - o, 0}; v[1] = (V){c, 240 - l, 136 - l, 0}; v[2] = (V){c, 240 + o, 136 - o, 0}; v[3] = (V){c, 240 + l, 136 - l, 0};
		v[4] = (V){c, 240 - o, 136 + o, 0}; v[5] = (V){c, 240 - l, 136 + l, 0}; v[6] = (V){c, 240 + o, 136 + o, 0}; v[7] = (V){c, 240 + l, 136 + l, 0};
		sceGuDisable(GU_TEXTURE_2D); sceGuDrawArray(GU_LINES, GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D, 8, 0, v);
	}
}
static void hud_messages(void) {
	if (sous_titre_t > 0) {   /* sous-titre de la réplique en cours, en bas de l'écran, contour noir pour rester lisible */
		int w = hud_largeur(sous_titre, 1) + 16; if (w > 470) w = 470;
		hud_rect(240 - w / 2, 244, w, 18, 0x90000000);
		hud_texte(240, 246, sous_titre, 1, 0xffffffff, 1);
	}
	if (message_t > 0) {
		int w = hud_largeur(message, 1) + 20;
		hud_rect(240 - w / 2, 52, w, 18, 0x80000000);
		hud_texte(240, 54, message, 1, 0xffffffff, 1);
	}
}
static void dessiner_hud(int visee) {
	hud_debut();
	if (vue_fps && patrick->etat != E_MORT && !cine_actif && visee_lunette()) hud_lunette(visee_arme()->type, cible >= 0 ? 0xff4c54ff : 0xff3040e0);   /* avant le reste du HUD, qui doit rester lisible */
	char b[96];
	if (cine_actif) { k12_hud_cine(); return; }   /* v1.4 : cinématique : bandes noires et sous-titres seulement */
	if (K12(camp.mission)) k12_hud_noms();
	if (k12_volant) volant_hud(); else hud_sante();
	/* ---- objectif (sous la santé) : ligne discrète ; notification qui s'efface quand il change ou est accompli */
	{
		static int obj_prec = -1; static float obj_t, ok_t;
		int k12m = K12(camp.mission); char bo[96];
		int fini = k12m ? k12_fini : m23_restants <= 0 && nb_m23_total > 0;
		int obj = camp.mission * 1000 + (k12m ? k12_obj + 2 + fini * 500 : fini);
		if (obj != obj_prec) { if (fini) ok_t = 3.5f; else obj_t = 4.0f; obj_prec = obj; son_jouer(fini ? SON_OBJ_FAIT : SON_OBJ_NEUF, fini ? 0.40f : 0.30f, 0); }
		static float t_o; float d_o = temps_scene - t_o; if (d_o < 0 || d_o > 0.2f) d_o = 0.016f; t_o = temps_scene;
		if (obj_t > 0) obj_t -= d_o; if (ok_t > 0) ok_t -= d_o;
		const char *nom = k12m ? k12_objectif_txt(bo) : info[camp.mission < 1 || camp.mission > NB_MISSIONS ? 1 : camp.mission].objectif;
		if (k12m) { int np = 0; for (int i = 0; i < nb_persos; i++) if (persos[i].k_prot) np++; if (camp.mission >= 14 && camp.mission <= 19) np = 0;   /* 26/12 : personne d'autre à perdre dans ces missions */
			if (np) { sprintf(b, "HABITANTS PERDUS  %d / %d", k12_prot_morts, k12_prot_max); hud_degrade(8, 47, hud_largeur(b, 1) + 12, 13, HUD_PANNEAU_H, HUD_PANNEAU_B); hud_texte(15, 47, b, 1, k12_prot_morts ? HUD_ROUGE : 0xffa0a0a0, 0); } postes_hud(); }
		else if (info[camp.mission].civils_max) { sprintf(b, "HABITANTS TOUCHÉS  %d / %d", civils_touches, info[camp.mission].civils_max); hud_degrade(8, 47, hud_largeur(b, 1) + 12, 13, HUD_PANNEAU_H, HUD_PANNEAU_B); hud_texte(15, 47, b, 1, civils_touches ? HUD_ROUGE : 0xffa0a0a0, 0); }
		if (obj_t <= 0 && ok_t <= 0) {   /* v1.4 : la ligne d'objectif attend la fin de la notification centrale (sinon les deux textes se chevauchent) */
		const char *no = fini ? "Accompli" : nom; int wo = hud_largeur(no, 1), dm = 0; char dd[16] = "";
		if (k12m && !fini && but_actif()) { float dx = k12_but_x - patrick->x, dz = k12_but_z - patrick->z; dm = (int)sqrtf(dx * dx + dz * dz); sprintf(dd, "%d m", dm); }
		int wd = dd[0] ? hud_largeur(dd, 1) + 8 : 0, wt = 34 + wo + 8 + wd;
		hud_degrade(8, 31, wt, 15, HUD_PANNEAU_H, HUD_PANNEAU_B);   /* 27/12 : une ligne : avancement (3 points de contrôle), étape en cours, distance du but */
		hud_rect(8, 31, 2, 15, fini ? hud_mix(110, 170, 100, 110, 170, 100, 0) : HUD_JAUNE);
		for (int q = 0; q < 3; q++) { int f = fini || camp.cp > q; hud_rect(15 + q * 7, 36, 5, 5, f ? HUD_JAUNE : 0x50ffffff); if (!f) hud_rect(16 + q * 7, 37, 3, 3, 0xa0181210); }
		hud_texte(38, 31, no, 1, fini ? 0xff90d0a0 : 0xf0e8e8e8, 0);
		if (wd) hud_texte(8 + wt - 6, 31, dd, 1, HUD_JAUNE, 2);
		}
		if (obj_t > 0 || ok_t > 0) {   /* notification centrale, haut de l'écran, hors du viseur */
			float k = ok_t > 0 ? (ok_t > 3.0f ? (3.5f - ok_t) * 2.0f : ok_t > 0.6f ? 1 : ok_t / 0.6f) : (obj_t > 3.4f ? (4.0f - obj_t) / 0.6f : obj_t > 0.6f ? 1 : obj_t / 0.6f);
			const char *t1 = ok_t > 0 ? "OBJECTIF ACCOMPLI" : "NOUVEL OBJECTIF"; u32 c1 = ok_t > 0 ? 0xff90d0a0 : HUD_JAUNE;
			int deux = ok_t <= 0 && hud_largeur(nom, 1) > 190, w = ok_t > 0 || deux ? 176 : hud_largeur(nom, 1) + 24; if (w < 140) w = 140;
			int o = (int)((1 - k) * -14); hud_degrade(255 - w / 2, 8 + o, w, deux ? 45 : 31, hud_alpha(0xff241c16, 0.62f * k), hud_alpha(0xff181210, 0.46f * k)); { int l = (int)(w * k); hud_rect(255 - l / 2, 8 + o, l, 1, hud_alpha(c1, 0.8f * k)); }   /* glisse depuis le haut, puis s'efface */
			#define OY (o)
			hud_texte(255, 11 + OY, t1, 1, hud_alpha(c1, k), 1);
			if (ok_t <= 0) { if (deux) hud_coupe_e2(nom, 255, 24 + OY, hud_alpha(0xffe0e0e0, k), 13); else hud_texte(255, 24 + OY, nom, 1, hud_alpha(0xffe0e0e0, k), 1); }
		}
	}
	/* ---- ennemis restants (haut droite) : nombre réel de M23 encore en vie dans la mission */
	if (m23_restants > 0 || !K12(camp.mission)) {   /* v1.5 : caché dans les scènes calmes des missions 2012 */
	const char *te = camp.mission == 19 ? "ABATTUS" : "ENNEMIS"; sprintf(b, "%d", camp.mission == 19 ? b_tues : m23_restants);   /* bataille d'ouverture : ils viennent sans fin */
	int wn = hud_largeur(b, 2), wp = hud_largeur(te, 1) + wn + 34, x0 = 472 - wp;
	hud_cadre(x0, 8, wp, 24, m23_restants > 0 ? HUD_BORD : hud_alpha(0xff90d0a0, 0.6f));
	u32 cm = m23_restants > 0 ? 0xff4040f0 : 0xff90d0a0; hud_disque(x0 + 12, 15.5f, 3.4f, cm, cm); hud_rect(x0 + 7, 21, 11, 6, cm); hud_rect(x0 + 8, 20, 9, 1, cm);   /* silhouette : tête et épaules */
	hud_texte(x0 + 23, 12, te, 1, 0xc0c8c8c8, 0); hud_texte(466, 5, b, 2, m23_restants > 0 ? 0xffffffff : 0xff90d0a0, 2);
	}
	if (!k12_volant) hud_arme(visee);
	if (K12(camp.mission)) k12_sous_titre(k12_volant ? 165 : 210);
	if (k12_noir_fin > 0) hud_rect(0, 0, 480, 272, 0xff000000);
	hud_messages();
	if (voir_ips) {   /* compteurs (START puis SELECT) : images/s, triangles et appels du décor / des personnages, textures */
		sprintf(b, "%d i/s", (int)(ips_lisse + 0.5f)); hud_texte(240, 4, b, 1, 0xff00ffff, 1);
		sprintf(b, "décor %dk tri %d appels %d tex | persos %dk tri %d appels", (monde_stat_tris + 500) / 1000, monde_stat_appels, monde_stat_tex,
			(perso_stat_tris + 500) / 1000, perso_stat_appels);
		hud_texte(240, 18, b, 1, 0xff00ffff, 1);
		sprintf(b, "tex VRAM %d Ko, RAM %d Ko, libre %d Ko", monde_tex_vram / 1024, monde_tex_ram / 1024, (int)(gu_vram_libre() / 1024));
		hud_texte(240, 30, b, 1, 0xff00ffff, 1);
		/* v0.9 : mémoire principale encore libre (le jeu charge tout au départ) */
		struct mallinfo mi = mallinfo();   /* tas du jeu : réservé d'un bloc au départ, utilisé = données chargées */
		sprintf(b, "tas utilisé %d Ko, HUD %d primitives", mi.uordblks / 1024, hud_appels);
		hud_texte(240, 42, b, 1, 0xff00ffff, 1);
	}
}

static void ecran_titre(float t) {
	hud_debut();
	hud_image(1, 0, 0, 480, 272, t < 0.5f ? (int)(t * 510) : 255);   /* v1.3 : affiche « Guerre à l'est de la RDC » (data/menu_fond.bin) ; sinon l'ancienne affiche */   /* affiche de dev en plein écran (visages visibles), apparition en fondu */
	monde_tex_oublier(); perso_tex_oublier();                     /* la texture du logo remplace celles du décor */
	hud_texte(472, 10, "MAKILA", 3, 0xff6894b0, 2);
	hud_texte(474, 261, NOM_VERSION, 1, 0x80ffffff, 2);
}

/* v1.3 : séquence d'ouverture avant l'intro : images de la guerre (en attendant de vraies vidéos de dev) sur l'hymne national */
#define DUREE_HYMNE 27.0f
static void ecran_hymne(float t) {
	hud_debut(); hud_rect(0, 0, 480, 272, 0xff000000);
	int k = (int)(t / 9.0f); if (k > 2) k = 2;
	float u = (t - k * 9.0f) / 9.0f;                           /* 0..1 dans l'image */
	int slot = k == 0 ? 1 : k == 1 ? 2 : 0;
	float zoom = 1.0f + 0.10f * u; int w = (int)(480 * zoom), h = (int)(272 * zoom);
	int a = u < 0.12f ? (int)(u / 0.12f * 255) : u > 0.88f ? (int)((1 - u) / 0.12f * 255) : 255;
	hud_image(slot, -(w - 480) / 2 - (k == 1 ? (int)(u * 20) : 0), -(h - 272) / 2, w, h, a < 0 ? 0 : a);
	monde_tex_oublier(); perso_tex_oublier();
	hud_rect(0, 196, 480, 76, 0x90000000);
	const char *l[3][2] = {{"Depuis 2012, la guerre déchire l'est de la RDC.", "Des millions de personnes ont fui leurs maisons."},
		{"Des villages entiers brûlent.", "Des familles perdent tout en une nuit."}, {"Ceux qui restent n'ont qu'un choix :", "défendre les leurs."}};
	hud_texte(240, 214, l[k][0], 1, 0xffe0e0e0, 1); hud_texte(240, 232, l[k][1], 1, 0xffe0e0e0, 1);
	if (t > 1.5f) hud_texte(474, 261, "X : passer", 1, 0x80ffffff, 2);
}
static int intro_mission = 1; static const char *annonce_menu;   /* message affiché une fois sur l'écran titre */
static void ecran_intro(float t) {
	hud_debut();
	hud_rect(0, 0, 480, 272, 0xc0000000);
	const char *l1[] = {"Juillet 2012. Territoire de Rutshuru, Nord-Kivu.", "Le M23 occupe le village de Kivunda.",
		"Patrick, 20 ans, n'est pas soldat. Mais il ne fuira pas.", "Chasse les combattants du village.",
		"Protège les habitants : ne tire jamais sur eux."};
	const char *l2[] = {"Kivunda est libre. Mais plus loin, la fumée monte.", "Le village de Mabila brûle.",
		"Les maisons, l'église et les camionnettes sont en feu.", "Chasse les combattants du M23.",
		"Protège les habitants : ne tire jamais sur eux."};
	const char *l3[5] = {"", "", "Chasse les combattants du M23.", "", "Protège les habitants : ne tire jamais sur eux."};
	if (K12(intro_mission)) { ecran_mission_k12(intro_mission, t); return; }   /* v1.4 : écran de mission tapé lettre par lettre (kivunda2012.c) */
	const char **l = intro_mission == 1 ? l1 : intro_mission == 9 ? l2 : l3;
	if (intro_mission >= 10 && intro_mission <= NB_MISSIONS) { l3[0] = info[intro_mission].intro[0]; l3[1] = info[intro_mission].intro[1]; l3[3] = info[intro_mission].objectif; }
	for (int i = 0; i < 5; i++) if (t > i * 0.7f) hud_texte(240, 40 + i * 18, l[i], 1, i == 4 ? 0xff96c4d6 : 0xffffffff, 1);
	if (intro_mission >= 10) { char tt[24]; sprintf(tt, "MISSION %02d", intro_mission); hud_texte(240, 22, tt, 1, 0xff6894b0, 1); }
	if (t > 3.0f) {
		hud_texte(240, 150, "COMMANDES", 1, 0xff6894b0, 1);
#ifdef PORTABLE
		const char *const *c = port_commandes();
#else
		const char *c[] = {"Stick : avancer, à fond : courir   Carré / Rond : tourner", "Triangle / X : regarder haut / bas   SELECT : recharger",
			"L : viser (bref : garder)   R : tirer / frapper   START : pause", he_ok && vue_choix != 3 ? "Croix : bas = accroupi, couché   haut = arme (maintenir : choisir)" : "Croix : gauche / droite = arme, bas = s'accroupir"};
#endif
		for (int i = 0; i < 4; i++) hud_texte(240, 166 + i * 14, c[i], 1, 0xffe0e0e0, 1);
		if (((int)(t * 2)) & 1) hud_texte(240, 240, "X ou START pour commencer", 1, 0xffffffff, 1);
	}
}

/* ------------------------------------------------------------------ boucle */
/* v1.0 : charge les versions moyenne et éloignée d'un modèle _v10 ; 1 si les deux sont là */
static int lod_v10(Modele *q, const char *moyen, const char *loin) {
	q->moyen = modele_charger_lod(q, moyen);
	if (q->moyen) q->moyen->loin = modele_charger_lod(q, loin);
	return q->moyen && q->moyen->loin;
}


#include "memoire.c"   /* 27/12 : ce qui quitte la mémoire pendant la mission 19 */

/* ------------------------------------------------------------------ v1.2 : menus (principal, pause, options, crédits, confirmations) */
#define ORANGE 0xff6894b0
static int vol_gen = 100, vol_voix = 100, vol_mus = 60, vol_eff = 100;
/* v1.3 : les options (volumes, vue) sont conservées dans ms0:/PSP/SAVEDATA/MAKILA00000/OPTIONS.BIN : 'MKOP', 5 octets ; langue, difficulté ; 28/12 : la vue de la prairie (un fichier plus ancien : à l'épaule) */
#define F_OPT "ms0:/PSP/SAVEDATA/MAKILA00000/OPTIONS.BIN"
static void options_sauver(void) {
	unsigned char o[12] = {'M', 'K', 'O', 'P', (unsigned char)vol_gen, (unsigned char)vol_voix, (unsigned char)vol_mus, (unsigned char)vol_eff, (unsigned char)(he_ok ? 1 : vue_fps), (unsigned char)langue, (unsigned char)difficulte, (unsigned char)vue_choix};   /* v1.4 : + langue ; 24/12 : + difficulté */
	sceIoMkdir("ms0:/PSP", 0777); sceIoMkdir("ms0:/PSP/SAVEDATA", 0777); sceIoMkdir("ms0:/PSP/SAVEDATA/MAKILA00000", 0777);
	FILE *f = fopen(F_OPT, "wb"); if (f) { fwrite(o, 1, 12, f); fclose(f); }
}
static void options_charger(void) {
 unsigned char o[12] = {0}; FILE *f = fopen(F_OPT, "rb"); if (!f) return;
	int n = fread(o, 1, 12, f);   /* 9 octets (v1.3) ou 10 (v1.4, avec la langue) */
	if (n >= 10 && o[9] <= 1) langue = o[9];
	if (n >= 11 && o[10] <= 2) difficulte = o[10];
	if (n >= 12 && o[11] <= 3) vue_choix = o[11];
	if (n >= 9 && o[0] == 'M' && o[1] == 'K' && o[2] == 'O' && o[3] == 'P' && o[4] <= 100 && o[5] <= 100 && o[6] <= 100 && o[7] <= 100 && o[8] <= 1) {
		vol_gen = o[4]; vol_voix = o[5]; vol_mus = o[6]; vol_eff = o[7]; vue_fps = o[8];
		son_volume(0, vol_gen / 100.0f); son_volume(1, vol_voix / 100.0f); son_volume(2, vol_mus / 100.0f); son_volume(3, vol_eff / 100.0f);
	}
	fclose(f);
}
static void liste_menu(int x, int y, int pas, const char **t, const int *actif, int n, int sel, int alea_t) {
	for (int i = 0; i < n; i++) {
		u32 c = !actif[i] ? 0xff707070 : i == sel ? 0xffffffff : 0xffc8c8c8;
		if (i == sel) { hud_rect(x - 8, y + i * pas + 1, 4, 11, actif[i] ? ORANGE : 0xff707070); }
		hud_texte(x, y + i * pas, t[i], 1, c, 0);
	}
	(void)alea_t;
}
static void fond_sombre(int a) {   /* v1.3 : photo d'ambiance (village en feu) sous les menus intérieurs, assombrie pour garder le texte lisible */
	hud_image(1, 0, 0, 480, 272, 255); monde_tex_oublier(); perso_tex_oublier();
	hud_rect(0, 0, 480, 272, (u32)(a < 0x70 ? 0x70 : a > 0xb0 ? 0xb0 : a) << 24);
}
/* options : volumes et vue ; renvoie 1 quand on la quitte */
static int ecran_options(u32 ap, int *sel) {
	fond_sombre(0xd0);
#ifdef PORTABLE   /* dix lignes au lieu de huit */
	hud_texte(240, 26, "OPTIONS", 2, ORANGE, 1);
#else
	hud_texte(240, 40, "OPTIONS", 2, ORANGE, 1);
#endif
#ifdef PORTABLE
#define NB_OPT 10
	char b[9][48];
	sprintf(b[7], "Vitesse du regard : %d %%", port_reglage(REG_REGARD) * 10); { static const char *q[3] = {"automatique", "fine", "économe"}; sprintf(b[8], "Image : %s", q[port_reglage(REG_IMAGE)]); }
#else
#define NB_OPT 8
	char b[7][48];
#endif
	sprintf(b[0], "Volume général : %d %%", vol_gen); sprintf(b[1], "Volume des voix : %d %%", vol_voix); sprintf(b[2], "Musique : %d %%", vol_mus);
	sprintf(b[3], "Effets (tirs, pas, impacts) : %d %%", vol_eff); static const char *VUES[4] = {"à l'épaule", "en recul", "tout près", "1re personne"}; sprintf(b[4], "Vue : %s", he_ok ? VUES[vue_choix] : vue_fps ? "1re personne" : "3e personne");
	sprintf(b[5], "Langue (textes et voix) : %s", langue ? "Lingala" : "Français");   /* v1.4 */
	sprintf(b[6], "Difficulté : %s", DIF->nom);
	const char *t[NB_OPT] = {b[0], b[1], b[2], b[3], b[4], b[5], b[6], "Retour"}; int act[NB_OPT] = {1, 1, 1, 1, 1, 1, 1, 1};
#ifdef PORTABLE
	t[7] = b[7]; t[8] = b[8]; t[9] = "Retour"; act[8] = act[9] = 1;
#endif
	if (ap & PSP_CTRL_UP) { *sel = (*sel + NB_OPT - 1) % NB_OPT; son_jouer(SON_VIDE, 0.3f, 0); }
	if (ap & PSP_CTRL_DOWN) { *sel = (*sel + 1) % NB_OPT; son_jouer(SON_VIDE, 0.3f, 0); }
	int d = (ap & PSP_CTRL_RIGHT) ? 1 : (ap & PSP_CTRL_LEFT) ? -1 : 0;
	if (d) {
		if (*sel == 0) { vol_gen += d * 10; if (vol_gen < 0) vol_gen = 0; if (vol_gen > 100) vol_gen = 100; son_volume(0, vol_gen / 100.0f); son_jouer(SON_IMPACT, 0.5f, 0); }
		else if (*sel == 1) { vol_voix += d * 10; if (vol_voix < 0) vol_voix = 0; if (vol_voix > 100) vol_voix = 100; son_volume(1, vol_voix / 100.0f); }
		else if (*sel == 2) { vol_mus += d * 10; if (vol_mus < 0) vol_mus = 0; if (vol_mus > 100) vol_mus = 100; son_volume(2, vol_mus / 100.0f); }
		else if (*sel == 3) { vol_eff += d * 10; if (vol_eff < 0) vol_eff = 0; if (vol_eff > 100) vol_eff = 100; son_volume(3, vol_eff / 100.0f); son_jouer(SON_TIR, 0.6f, 0); }
		else if (*sel == 4) { if (he_ok) vue_choix = (vue_choix + 4 + d) % 4; else vue_fps ^= 1; }
		else if (*sel == 5) langue ^= 1;
		else if (*sel == 6) difficulte = (difficulte + 3 + d) % 3;
#ifdef PORTABLE
		else if (*sel == 7) { int v = port_reglage(REG_REGARD) + d; port_regler(REG_REGARD, v < 3 ? 3 : v > 30 ? 30 : v); } else if (*sel == 8) port_regler(REG_IMAGE, (port_reglage(REG_IMAGE) + 3 + d) % 3);
#endif
		options_sauver();
	}
#ifdef PORTABLE   /* toucher la moitié gauche baisse, la moitié droite monte */
	liste_menu(110, 58, 17, t, act, NB_OPT, *sel, 0);
	for (int i = 0; i < NB_OPT; i++) if (zone_touche(90, 57 + i * 17, 150, 17, i == NB_OPT - 1 ? PSP_CTRL_CROSS : PSP_CTRL_LEFT) || zone_touche(240, 57 + i * 17, 160, 17, i == NB_OPT - 1 ? PSP_CTRL_CROSS : PSP_CTRL_RIGHT)) *sel = i;
	if (*sel < NB_OPT - 1) { hud_texte(94, 58 + *sel * 17, "<", 1, 0xffffffff, 0); hud_texte(388, 58 + *sel * 17, ">", 1, 0xffffffff, 0); }
#else
	liste_menu(110, 66, 19, t, act, 8, *sel, 0);
#endif
	hud_texte(240, 236, "Gauche / droite : régler   Rond : retour", 1, 0xffb0b0b0, 1);
	return (ap & PSP_CTRL_CIRCLE) || ((ap & PSP_CTRL_CROSS) && *sel == NB_OPT - 1);
}
static int ecran_credits(u32 ap) {
	fond_sombre(0xe0);
	hud_texte(240, 22, "CRÉDITS", 2, ORANGE, 1);
	const char *l[] = {
#ifdef PORTABLE
		"MAKILA - L'Est n'oublie pas", "Moteur et jeu : C, WebAssembly, WebGL 2 (Emscripten)"
#else
		"MAKILA - L'Est n'oublie pas (version PSP)", "Moteur et jeu : C, pspdev / sceGu"
#endif
		, "Modèles : Blender ; textures : Poly Haven (CC0)",
		"Véhicules et pas : Kenney (CC0) ; 4x4 : artie31 (CC0) ; barque : AnyRPG (CC0)", "Pick-up : ANDREO12 / farcodev (CC BY 4.0) ; moteurs : domasx2 (CC0)", "AK-47 : Quantek Studio ; Scorpion : Kutejnikov (CC BY 4.0) ; Dragunov : Tabasco", "VSS : GGBotNet ; pompe : MikeMoon ; pistolet : loafbrr ; bombe : Yughues (CC0)", "Polices : Barlow et Oswald (SIL OFL) ; font8x8 (domaine public)",
		"Voix de Patrick : enregistrements de l'auteur ; tirs : Vincent Sevedge, Universfield", "Autres voix : synthèse espeak-ng", "Détail des licences : fichiers CREDITS du projet", "Rond : retour"};
	for (int i = 0; i < 12; i++) hud_texte(240, 52 + i * 16, l[i], 1, i == 11 ? 0xffb0b0b0 : 0xffffffff, 1);
	return (ap & (PSP_CTRL_CIRCLE | PSP_CTRL_CROSS | PSP_CTRL_START)) != 0;
}
/* confirmation : 0 en attente, 1 oui, 2 non */
static int confirmer(u32 ap, int *sel, const char *a, const char *b, const char *c) {
	fond_sombre(0xd8);
	hud_rect(30, 70, 420, 130, 0xe0201810); hud_rect(30, 70, 420, 2, ORANGE);
	hud_texte(240, 82, a, 1, 0xffffffff, 1); hud_texte(240, 98, b, 1, 0xffffffff, 1); if (c) hud_texte(240, 114, c, 1, 0xffffffff, 1);
	if (ap & (PSP_CTRL_LEFT | PSP_CTRL_RIGHT | PSP_CTRL_UP | PSP_CTRL_DOWN)) { *sel ^= 1; son_jouer(SON_VIDE, 0.3f, 0); }
	hud_texte(170, 160, "OUI", 2, *sel == 0 ? 0xffffffff : 0xff808080, 1); hud_texte(310, 160, "NON", 2, *sel == 1 ? 0xffffffff : 0xff808080, 1);
	hud_rect(*sel == 0 ? 130 : 270, 180, 80, 3, ORANGE);
	TOUCHER(110, 150, 120, 44, *sel = 0) TOUCHER(250, 150, 120, 44, *sel = 1)
	if (ap & PSP_CTRL_CIRCLE) return 2;
	if (ap & PSP_CTRL_CROSS) return *sel == 0 ? 1 : 2;
	return 0;
}
static void message_boite(const char *a, const char *b) {
	fond_sombre(0xd8); hud_rect(30, 80, 420, 100, 0xe0201810); hud_rect(30, 80, 420, 2, 0xff4c54b0);
	hud_texte(240, 96, a, 1, 0xffffffff, 1); if (b) hud_texte(240, 114, b, 1, 0xffd0d0d0, 1); hud_texte(240, 150, "Croix ou Rond : retour", 1, 0xffb0b0b0, 1);
}

/* menu principal (par-dessus l'affiche) : le bouton CONTINUER dépend d'une vraie sauvegarde valide. Renvoie 0, ou 1 = nouvelle partie confirmée (intro), 2 = continuer. */
static int menu_sel, menu_sous, menu_sous_sel, menu_init;
static int niveau_libre, niveau_choisi, niveau_dispo_direct;   /* 21/12 : choix d'un niveau déjà joué (sans repartir de zéro) */
static int menu_principal(float t, u32 ap) {
#ifdef TEST_NIVEAUX
	if (!menu_init) { camp_nouvelle(&camp, 1, 0x7); camp.mission = 3; camp.etat_mission = MISSION_TERMINEE; sauv_etat = SAUV_OK; }
#endif
	int valide = sauv_etat == SAUV_OK;
	if (!menu_init) { menu_init = 1; menu_sel = valide ? 1 : 0; }
	const char *items[8] = {"NOUVELLE PARTIE", "CONTINUER", "CHOISIR UN NIVEAU", "JOUER EN LIGNE", langue ? "KOKITISA BILOKO" : "TÉLÉCHARGER DU CONTENU", "OPTIONS", "CRÉDITS", "QUITTER"};
	int dl_la = 0; for (int i = 0; i < nb_contenus; i++) dl_la |= dl_jouable(i);
	int act[8] = {1, valide, valide || mission_ok[0] || dl_la, 1, 1, 1, 1, 1};
	int a = t * 400 > 200 ? 200 : (int)(t * 400);
#ifdef PORTABLE   /* tout est déjà dans le jeu : rien à télécharger ; « Quitter » n'existe que dans l'application */
	int ids[8], nb = 0; for (int i = 0; i < 8; i++) if (i != 4 && (i != 7 || port_quitter_possible())) { items[nb] = items[i]; act[nb] = act[i]; ids[nb++] = i; } const int pas = nb > 6 ? 17 : 20;
#define CHOIX_MENU ids[menu_sel]
#else
	const int nb = 8, pas = 15;
#define CHOIX_MENU menu_sel
#endif
	if (menu_sous == 0) {
		if (ap & PSP_CTRL_UP) { menu_sel = (menu_sel + nb - 1) % nb; son_jouer(SON_VIDE, 0.3f, 0); }
		if (ap & PSP_CTRL_DOWN) { menu_sel = (menu_sel + 1) % nb; son_jouer(SON_VIDE, 0.3f, 0); }
	}
	hud_rect(312, 122, 168, 128, (u32)(a * 6 / 10) << 24 | 0x101010);   /* panneau translucide étroit : le titre MAKILA reste lisible */
	hud_rect(312, 122, 168, 2, ORANGE);
	liste_menu(326, 126, pas, items, act, nb, menu_sel, 0);
	if (menu_sous == 0) TOUCHER_LISTE(326, 126, 168, pas, nb, menu_sel)
	if (valide) { char b[56]; if (camp.etat_mission == MISSION_TERMINEE) sprintf(b, "%s terminée", m_nom(camp.mission)); else sprintf(b, "%s : point %d/3", m_nom(camp.mission), camp.cp); hud_texte(318, 107, b, 1, 0xffffffff, 0); }   /* au-dessus du panneau : il a une ligne de plus qu'avant */
	else if (sauv_etat != SAUV_ABSENTE) hud_texte(318, 107, "Sauvegarde invalide", 1, 0xff4c54b0, 0);
	int r = 0;
	if (menu_sous == 5) {   /* liste des niveaux jouables : déjà terminés, en cours, ou le suivant */
		fond_sombre(0xd8);
		hud_texte(240, 14, "CHOISIR UN NIVEAU", 2, ORANGE, 1);
		int dispo[NB_MISSIONS + 2 + CT_MAX], nd = 0, cur = 0;   /* 100 + k : mission téléchargée */
		if (mission_ok[0]) { if (menu_sous_sel == 0) cur = 0; dispo[nd++] = 0; }
		for (int r = 0; r < NB_MISSIONS; r++) { int m = ORDRE_JEU[r]; if (m != camp.mission && !m_ouverte(camp.terminees, m)) continue; if (m == menu_sous_sel) cur = nd; dispo[nd++] = m; }
		for (int k = 0; k < nb_contenus; k++) if (dl_jouable(k)) { if (100 + k == menu_sous_sel) cur = nd; dispo[nd++] = 100 + k; }
		if (!nd) { menu_sous = 0; return 0; }
		if (!niveau_libre) { niveau_libre = 1; cur = 0; for (int i = 0; i < nd; i++) if (dispo[i] == camp.mission && camp.mission > 0) cur = i; menu_sous_sel = dispo[cur]; }
		if (ap & PSP_CTRL_UP) { cur = (cur + nd - 1) % nd; son_jouer(SON_VIDE, 0.3f, 0); }
		if (ap & PSP_CTRL_DOWN) { cur = (cur + 1) % nd; son_jouer(SON_VIDE, 0.3f, 0); }
		menu_sous_sel = dispo[cur];
		int first = cur > 5 ? cur - 5 : 0;
		for (int i = first; i < nd && i < first + 7; i++) {
			int m = dispo[i]; char b[80]; if (m == 0) strcpy(b, "Quartier d'essai (promenade libre)"); else if (m >= 100) { Contenu *c = &contenus[m - 100]; char no[12] = "+"; if (c->ordre < DL_HORS_HISTOIRE) sprintf(no, "%02d", DL_RANG(c->ordre)); snprintf(b, sizeof b, "%s  %.50s%s", no, c->nom[langue ? 1 : 0], dl_finie(c->id) ? "   (terminée)" : ""); } else sprintf(b, "%02d  %s%s", m_rang(m), info[m].objectif, m_finie(camp.terminees, m) ? "   (terminée)" : ""); int absente = m > 0 && m < 100 && !mission_ok[m];
			int y = 48 + (i - first) * 22;
			if (i == cur) hud_rect(40, y - 3, 400, 18, 0x80000000 | 0x4c54b0);
			TOUCHER(40, y - 4, 400, 22, menu_sous_sel = m)
			hud_texte(52, y, b, 1, i == cur ? 0xffffffff : 0xffc0c0c0, 0); if (absente) hud_texte(432, y, "à télécharger", 1, 0xff4cc8e8, 2);
		}
		if (ap & (PSP_CTRL_LEFT | PSP_CTRL_RIGHT)) { difficulte = (difficulte + (ap & PSP_CTRL_LEFT ? 2 : 1)) % 3; options_sauver(); son_jouer(SON_VIDE, 0.3f, 0); }
		{ char b[64]; sprintf(b, "Gauche / droite : difficulté %s", DIF->nom); hud_texte(240, 222, b, 1, 0xffffffff, 1); }
		hud_texte(240, 238, "Croix : jouer ce niveau   Rond : retour", 1, 0xffb0b0b0, 1);
		if (ap & PSP_CTRL_CIRCLE) { menu_sous = 0; niveau_libre = 0; }
		else if (ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) { niveau_choisi = dispo[cur]; menu_sous = 0; niveau_libre = 0; r = 3; }
	}
	else if (menu_sous == 6) {   /* 24/12 : difficulté de la nouvelle partie */
		fond_sombre(0xd0); hud_texte(240, 26, "DIFFICULTÉ", 2, ORANGE, 1);
		if (ap & (PSP_CTRL_UP | PSP_CTRL_LEFT)) { difficulte = (difficulte + 2) % 3; son_jouer(SON_VIDE, 0.3f, 0); }
		if (ap & (PSP_CTRL_DOWN | PSP_CTRL_RIGHT)) { difficulte = (difficulte + 1) % 3; son_jouer(SON_VIDE, 0.3f, 0); }
		for (int i = 0; i < 3; i++) {
			int y = 62 + i * 54, s = i == difficulte; TOUCHER(60, y, 360, 48, difficulte = i) hud_rect(60, y, 360, 48, s ? 0xc0302820 : 0x90101010); if (s) { hud_rect(60, y, 4, 48, ORANGE); hud_rect(60, y, 360, 1, ORANGE); hud_rect(60, y + 47, 360, 1, ORANGE); }
			hud_texte(78, y + 4, DIFF[i].nom, 1, s ? 0xffffffff : 0xffa8a8a8, 0); hud_texte(78, y + 18, DIFF[i].l1, 1, s ? 0xffd8d8d8 : 0xff808080, 0); hud_texte(78, y + 31, DIFF[i].l2, 1, s ? 0xffd8d8d8 : 0xff808080, 0);
		}
		hud_texte(240, 236, "Croix : commencer   Rond : retour", 1, 0xffb0b0b0, 1);
		if (ap & PSP_CTRL_CIRCLE) menu_sous = 0; else if (ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) { options_sauver(); menu_sous = 0; r = 1; }
	}
	else if (menu_sous == 1) { if (ecran_options(ap, &menu_sous_sel)) menu_sous = 0; }
	else if (menu_sous == 2) { if (ecran_credits(ap)) menu_sous = 0; }
#ifdef PORTABLE
	else if (menu_sous == 7) { message_boite("Le jeu à plusieurs passe par le Wi-Fi entre téléphones.", "Il est dans l'application Android de MAKILA."); if (ap & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE)) menu_sous = 0; }
#endif
	else if (menu_sous == 3) {
		const char *c1 = valide ? "Une progression existe déjà. Commencer une nouvelle partie" : "Un fichier de sauvegarde existe mais n'est pas valide.";
		const char *c2 = valide ? "remplacera cette progression." : "Une nouvelle partie le remplacera.";
		int q = confirmer(ap, &menu_sous_sel, c1, c2, "Continuer ?");
		if (q == 1) menu_sous = 6; else if (q == 2) menu_sous = 0;
	} else if (menu_sous == 4) { message_boite(camp_message(sauv_etat), "Vous pouvez commencer une nouvelle partie."); if (ap & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE)) menu_sous = 0; }
	else if (ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) {
		switch (CHOIX_MENU) {
		case 0: if (sauv_etat == SAUV_ABSENTE) menu_sous = 6; else { menu_sous = 3; menu_sous_sel = 1; } break;
		case 1: if (valide) r = 2; else { menu_sous = 4; } break;
		case 2: if (valide || mission_ok[0] || dl_la) { menu_sous = 5; niveau_libre = 0; menu_sous_sel = 0; } else menu_sous = 4; break;
		case 3: r = 5; break;
		case 4: r = 4; break;
		case 5: menu_sous = 1; menu_sous_sel = 0; break;
		case 6: menu_sous = 2; break;
		case 7: quitter = 1; break;
		}
	}
	return r;
}

#include "menu_contenu.c"   /* TÉLÉCHARGER DU CONTENU */
#include "en_ligne.c"       /* JOUER EN LIGNE */
static void reprendre_partie(void) {
	if (camp.etat_mission == MISSION_TERMINEE) commencer_mission(camp.terminees, 0, camp.mission); else restaurer_checkpoint();
	scene = S_JEU; temps_scene = 0; { char b[64]; sprintf(b, "Partie reprise : point de contrôle %d", camp.cp); annoncer(b, 4); }
}
static int partie_neuve = 1;   /* 1 : l'écran de mission ouvre une nouvelle campagne (progression à zéro) */
static void aller_mission(int m, int reprise) {   /* la mission, ou d'abord le téléchargement de sa ville si elle manque */
	if (!mission_ok[m]) { mc_ouvrir_ville(info[m].mkw, m, reprise); scene = S_CONTENU; }
	else if (reprise) { reprendre_partie(); return; }
	else { partie_neuve = 0; intro_mission = m; scene = S_INTRO; }
	temps_scene = 0;
}
#ifdef TEST_ARENE
#include "outil_terrain.c"
#endif

static void balade_hud(float t) {   /* image nette : léger assombrissement des bords (comme la référence) et une ligne d'aide */
	hud_debut();
	hud_degrade(0, 0, 480, 40, 0x50101830, 0x00101830); hud_degrade(0, 232, 480, 40, 0x00101830, 0x68101830);
#ifdef ESSAI_MAISON
	{ char b[96]; sprintf(b, "%.0f i/s   décor %d triangles, %d appels   textures %d Ko", ips_lisse, monde_stat_tris, monde_stat_appels, (monde_tex_vram + monde_tex_ram) / 1024); hud_texte(8, 4, b, 1, 0xffd8e8f4, 0); }
	hud_texte(240, 250, 
#ifdef ESSAI_PACK03
		"Sols et routes du village   Triangle : vue de haut"
#elif defined(ESSAI_PACK02)
		"Végétation du village   Triangle : vue de haut"
#elif defined(ESSAI_PACK01)
		"Maisons A à G   Triangle : vue de haut"
#else
		"À gauche : maison actuelle   À droite : maison A   Triangle : vue de haut"
#endif
		, 1, 0xffd8e8f4, 1); (void)t;
#else
	if (t < 6) hud_texte(240, 250, he_ok ? "SELECT : vue de haut   START : retour au menu" : "Triangle : vue de haut   START : retour au menu", 1, 0xffd8e8f4, 1);
#endif
}
static void balade_entrer(void) {   /* quartier d'essai : ni objectif, ni ennemi, ni sauvegarde */
	camp_avant = camp; camp.mission = 0; camp.etat_mission = MISSION_EN_COURS; balade = 1; balade_haut = 0;
	k12_etape_depart = 0; nouvelle_partie(); scene = S_JEU; temps_scene = 0;
}
static void balade_sortir(void) {
	camp = camp_avant; balade = 0; scene = S_TITRE; temps_scene = 0; menu_sous = 0; menu_sel = sauv_etat == SAUV_OK ? 1 : 0;
}
/* menu pause : renvoie 0 (reste en pause), 1 reprendre, 2 checkpoint, 3 recommencer la mission (confirmée), 4 menu principal */
static int pause_sel, pause_sous, pause_sous_sel, pause_garde;   /* *_garde : l'appui qui a ouvert l'écran ne compte pas */
static int menu_pause(u32 ap) {
	const char *items[5] = {"REPRENDRE", "RECOMMENCER AU CHECKPOINT", "RECOMMENCER LA MISSION", "OPTIONS", "RETOUR AU MENU PRINCIPAL"}; int act[5] = {1, 1, 1, 1, 1};
	if (pause_sous == 0) {
		if (ap & PSP_CTRL_UP) { pause_sel = (pause_sel + 4) % 5; son_jouer(SON_VIDE, 0.3f, 0); }
		if (ap & PSP_CTRL_DOWN) { pause_sel = (pause_sel + 1) % 5; son_jouer(SON_VIDE, 0.3f, 0); }
	}
	hud_rect(0, 0, 480, 272, 0x90000000); hud_rect(110, 52, 260, 160, 0xe0201810); hud_rect(110, 52, 260, 2, ORANGE);
	hud_texte(240, 60, "PAUSE", 2, 0xffffffff, 1);
	liste_menu(132, 96, 21, items, act, 5, pause_sel, 0);
	if (pause_sous == 0) TOUCHER_LISTE(132, 96, 240, 21, 5, pause_sel)
	char b[48]; sprintf(b, "Point %d/3   Éliminés %d/%d   %s", camp.cp, eliminations(), nb_m23_total, DIF->nom); hud_texte(240, 196, b, 1, 0xffb0b0b0, 1);
	if (pause_sous == 1) { if (ecran_options(ap, &pause_sous_sel)) pause_sous = 0; return 0; }
	if (pause_sous == 2) {
		int q = confirmer(ap, &pause_sous_sel, "Recommencer la mission ?", "La progression de cette mission sera réinitialisée", "(objectifs, éliminations, points de contrôle).");
		if (q == 1) { pause_sous = 0; return 3; } if (q == 2) pause_sous = 0; return 0;
	}
	if ((ap & PSP_CTRL_START) || (ap & PSP_CTRL_CIRCLE)) return 1;
	if (ap & PSP_CTRL_CROSS) switch (pause_sel) {
		case 0: return 1; case 1: return 2;
		case 2: pause_sous = 2; pause_sous_sel = 1; break;
		case 3: pause_sous = 1; pause_sous_sel = 0; break;
		case 4: return 4;
	}
	return 0;
}

/* v1.4 : mise à jour d'un personnage selon son type et son état */
#ifdef TEST_IA   /* essai : la caméra suit un M23 vivant (7 s chacun), compteurs dans ms0:/ia.txt */
static int ia_vue(float dt) {
			static int ia; static float ia_t; ia_t -= dt; if (ia_t <= 0 || persos[ia].etat == E_MORT || persos[ia].type != T_M23) { ia_t = 7; for (int k = 1; k <= nb_persos; k++) { Perso *q = &persos[(ia + k) % nb_persos]; if (q->type == T_M23 && q->etat == E_ALERTE && q->x < 4000 && !q->k_mach) { ia = q - persos; break; } } }
			{ static float tl; if ((tl += dt) > 1) { tl = 0; int n = 0, ca = 0, co = 0, ar = 0, ti = 0, te = 0; for (int i = 0; i < nb_persos; i++) { Perso *q = &persos[i]; if (q->x > 4000 || q->etat == E_MORT) continue; if (q->type == T_FARDC) te += q->k_terre > 0; if (q->type != T_M23) continue; n++; ca += q->k_couv && q->k_cache > 0; co += q->abri == 1; ar += q->k_retard > 0; ti += q->rafale > 0; } FILE *f = fopen("ms0:/ia.txt", "a"); if (f) { fprintf(f, "t %.0f m23 %d caches %d courent %d attendent %d tirent %d (Patrick %d) allies a terre %d pv %d ips %.0f\n", temps_scene, n, ca, co, ar, ti, m23_tireurs(), te, patrick->pv, ips_lisse); fclose(f); } } }
			if (persos[ia].type == T_M23 && persos[ia].etat == E_ALERTE && !k12_volant) { Perso *q = &persos[ia]; float s = sinf(q->a + 2.4f), c = cosf(q->a + 2.4f); cam_x = q->x + s * 5; cam_z = q->z + c * 5; cam_y = monde_sol(cam_x, cam_z) + 2.4f; dessiner_3d(cam_x, cam_y, cam_z, q->x, q->y + 1, q->z); return 1; }
	return 0;
}
#endif
#ifdef TEST_SOLDATS   /* essai : les soldats en rang ; ms0:/banc.txt, une vue par ligne (0,25 s chacune, à partir de TEST_SOLDATS secondes) :
   allure nombre écart distance hauteur angle geste temps arme accroupi hanches recul champ cible_y geste_avant melange */
static void soldats_banc(void) {
	static char l[96][160]; static int nl = -1; if (nl < 0) { nl = 0; FILE *f = fopen("ms0:/banc.txt", "r"); while (f && nl < 96 && fgets(l[nl], 160, f)) if (l[nl][0] > ' ') nl++; if (f) fclose(f); }
	int k = (int)floorf((sceKernelGetSystemTimeLow() * 1e-6f - TEST_SOLDATS) * 4); k = k < 0 ? 0 : k >= nl ? nl - 1 : k; if (nl <= 0) return;
	int a0 = 0, n = 1, w = 0; float e = 1, d = 3, h = 1.4f, an = 0, t = 0, ac = 0, ha = 0, re = 0, ch = 55, cy = 1, ml = 0; char g[24] = "arme", ga[24] = "arme";
	sscanf(l[k], "%d %d %f %f %f %f %23s %f %d %f %f %f %f %f %23s %f", &a0, &n, &e, &d, &h, &an, g, &t, &w, &ac, &ha, &re, &ch, &cy, ga, &ml);
	for (int i = 0; i < nb_persos; i++) persos[i].x = persos[i].ox = 5000;
	const float X = TEST_SX, Z = TEST_SZ; an *= PI / 180;
	for (int i = 0; i < n && i < nb_persos - 1; i++) {
		Perso *p = &persos[i + 1]; memset(p, 0, sizeof *p); p->type = (a0 + i) % NB_ALLURES < SO_M23 ? T_FARDC : T_M23; p->m = &so[(a0 + i) % NB_ALLURES][w][0]; p->x = p->k_ax = X + (i - (n - 1) * 0.5f) * e; p->z = p->k_az = Z; p->y = monde_sol(p->x, p->z);
		p->clip = so_geste(g); p->t = p->k_tp = t; p->acc = ac; p->k_han = ha / 0.85f; p->k_recul = re; p->clip_ant = so_geste(ga); p->melange = ml; if (p->clip < 0) p->clip = 0; if (p->clip_ant < 0) p->clip_ant = 0;
	}
	for (int i = 0; i < MAX_ENGINS; i++) engins[i].actif = 0;
	if (!strncmp(g, "moto", 4)) for (int i = 0; i < n && i < MAX_ENGINS; i++) {   /* les motards sur leur Honda */
		persos[i + 1].x = 5000; Engin *q = &engins[(a0 + i) % MAX_ENGINS]; memset(q, 0, sizeof *q); q->type = EN_MOTO; q->actif = 1; q->x = X + (i - (n - 1) * 0.5f) * e; q->z = Z; q->y = monde_sol(q->x, Z); q->t = q->chute = t; q->detruit = !strcmp(g, "moto_chute"); q->roul = ha; }
	if (!strncmp(g, "mitr", 4)) { Engin *q = &engins[0]; memset(q, 0, sizeof *q); q->type = EN_PICKUP; q->actif = 1; q->x = X; q->z = Z; q->y = monde_sol(X, Z); q->tr = ha; persos[1].k_mont = 1; servir_mitr(&persos[1], q); persos[1].k_han = 0; persos[1].x = X + persos[1].k_mx; persos[1].z = Z + persos[1].k_mz; persos[1].y = q->y + PICKUP_Y; persos[1].a = q->tr; }
	fov = ch; const float y = monde_sol(X, Z); dessiner_3d(X + sinf(an) * d, y + h, Z + cosf(an) * d, X, y + cy, Z);
}
#endif
static void maj_perso(Perso *p, float dt) {
	if (p->etat == E_MORT && p->k_mont) k12_mort_monte(p);
	if (p->etat == E_SCRIPT) maj_script(p, dt);
	else if (p->type == T_M23) maj_m23(p, dt);
	else if (p->type == T_FARDC) maj_fardc(p, dt);
	else if (p->type == T_CIVIL) { if (p->etat == E_SUIT || p->etat == E_ABRI) maj_civil_k12(p, dt); else maj_civil(p, dt); }
}

static void chargement_boot(float p, const char *etape) {
	gu_debut_image(0xff000000); hud_debut();
	hud_image(1, 0, 0, 480, 272, 255);
	hud_rect(0, 0, 480, 272, 0xa8000000);
	hud_rect(0, 86, 480, 84, 0xc0000000); hud_rect(0, 86, 480, 2, 0xff4c54b0); hud_rect(0, 204, 480, 68, 0xc8000000);
	hud_texte(240, 98, "MAKILA", 3, 0xffd6c4a0, 1);
	hud_texte(240, 146, "L'Est n'oublie pas", 1, 0xffb0b0b0, 1);
	hud_rect(90, 222, 300, 6, 0xff302820); hud_rect(90, 222, (int)(300 * p), 6, 0xff6894b0);
	hud_texte(240, 236, etape, 1, 0xffd0d0d0, 1);
	gu_fin_image();
}
int main(void) {
	setupCallbacks(); contenu_init();
	sceCtrlSetSamplingCycle(0); sceCtrlSetSamplingMode(PSP_CTRL_MODE_ANALOG);
	gu_demarrer();
	hud_init();
	/* écran de chargement (21/12) : affiche du jeu assombrie, titre, barre de progression qui avance à chaque étape */
	hud_image_charger(1, "data/menu_fond.bin");
	chargement_boot(0.02f, "Préparation");
	#ifndef FICHIER_CARTE
#define FICHIER_CARTE "data/kivunda.mkw"
#endif
	chargement_boot(0.10f, "Chargement du village");
	int ok = monde_charger(FICHIER_CARTE) == 0; if (ok) lointain_charger(FICHIER_CARTE);   /* 27/12 : collines autour de Kivunda, première carte ouverte */
	if (ok) ville_maisons(1);
	regler_climat(1);
	chargement_boot(0.50f, "Chargement des personnages");
	ok &= modele_charger(&mod_patrick, "data/patrick.mkm") == 0;
	const int neufs = soldats_charger();   /* 27/12 : soldats de la prairie ; sans data/soldats.bin, ceux d'avant */
	if (!neufs) ok &= modele_charger(&mod_m23, "data/m23.mkm") == 0;
	habitants_charger();   /* memoire.c */
	int m23m = !neufs && ok && modele_charger(&mod_m23m, "data/m23_machette.mkm") == 0;
	if (m23m) tenues_charger();
	if (nb_tenues) { mod_m23.proche = &tenues[0][0][0]; clips_machette(&mod_m23m, &cs_m23m); }   /* les anciens modèles ne servent alors plus qu'à leurs animations */
	if (!nb_tenues && !neufs) {
	if (ok && (modele_charger(&mod_m23_v10, "data/m23_v10.mkm") == 0 || modele_charger(&mod_m23_hd, "data/m23_hd.mkm") == 0)) {
		Modele *q = mod_m23_v10.nb_parties ? &mod_m23_v10 : &mod_m23_hd; if (q->nb_clips == mod_m23.nb_clips) mod_m23.proche = q; }
	if (ok && !(mod_m23.proche == &mod_m23_v10 && lod_v10(&mod_m23_v10, "data/m23_v10_moyen.mkm", "data/m23_v10_loin.mkm")))
		modele_charger_loin(&mod_m23, "data/m23_loin.mkm");   /* LOD : facultatif (anciens dossiers data/) */
	/* 23/12 : M23 à la machette (outils/m23_machette.sh) ; fichier absent = tous les M23 gardent leur fusil */
	if (m23m) {
		if (lod_v10(&mod_m23m, "data/m23_machette_moyen.mkm", "data/m23_machette_loin.mkm")) mod_m23m.proche = &mod_m23m;
		clips_machette(&mod_m23m, &cs_m23m); }
	}
	/* v1.6 : patrick_v12 / fardc_v12 = col refait (outils/personnages_v12.sh) ; les versions précédentes restent la solution de repli */
	/* v1.7 : patrick_v13 = nouveau personnage (outils/personnages_v13.sh) */
#ifndef PORTABLE
	if (ok && he_charger() == 0) modele_gestes_seuls(&mod_patrick);   /* 28/12 : le Patrick de la prairie (heros.c) ; patrick.mkm ne sert plus qu'à ses scènes (clips) et patrick_v13 n'est pas chargé : mémoire */
#endif
	int p13 = !he_ok && ok && modele_charger(&mod_patrick_v10, "data/patrick_v13.mkm") == 0;
	int p11 = !he_ok && (p13 || (ok && modele_charger(&mod_patrick_v10, "data/patrick_v12.mkm") == 0));
	if (ok && !he_ok && (p11 || modele_charger(&mod_patrick_v10, "data/patrick_v10.mkm") == 0 || modele_charger(&mod_patrick_hd, "data/patrick_hd.mkm") == 0)) {
		Modele *q = mod_patrick_v10.nb_parties ? &mod_patrick_v10 : &mod_patrick_hd; if (q->nb_clips == mod_patrick.nb_clips) mod_patrick.proche = q; }
	if (ok && mod_patrick.proche == &mod_patrick_v10) lod_v10(&mod_patrick_v10, p13 ? "data/patrick_v13_moyen.mkm" : p11 ? "data/patrick_v12_moyen.mkm" : "data/patrick_v10_moyen.mkm",
		p13 ? "data/patrick_v13_loin.mkm" : p11 ? "data/patrick_v12_loin.mkm" : "data/patrick_v10_loin.mkm");
	chargement_boot(0.88f, "Images et sons");
	hud_logo_charger("data/logo.bin"); hud_image_charger(2, "data/photo_feu.bin");   /* v1.3 : photo des menus intérieurs (facultative) */   /* écran titre : image du jeu (facultative) */
	if (!ok || !nb_mod_civ) {
		while (running()) { gu_debut_image(0xff000040); hud_debut(); hud_texte(240, 120, "Fichiers du jeu manquants :", 1, 0xffffffff, 1); hud_texte(240, 136, "copie le dossier data/ à côté de EBOOT.PBP", 1, 0xffffffff, 1); gu_fin_image(); }
		sceKernelExitGame(); return 0;
	}
	clips_soldat(&mod_patrick, &cs_patrick); if (neufs) soldats_gestes(); else clips_soldat(&mod_m23, &cs_m23);
#ifdef TEST_VISEE_TYPE   /* test : l'AK essaie une autre visée (2 = optique, 3 = précision) ; aucune arme du jeu n'a de lunette aujourd'hui */
	visees[0].type = TEST_VISEE_TYPE; visees[0].fov = TEST_VISEE_TYPE == 3 ? 14 : 28; visees[0].rotation = TEST_VISEE_TYPE == 3 ? 0.45f : 0.8f;
#endif
	/* v1.4 : modèles de Kivunda 2012 (tous facultatifs) */
	if (!neufs) {
	int f11 = modele_charger(&mod_fardc, "data/fardc_v12.mkm") == 0; fardc_ok = f11 || modele_charger(&mod_fardc, "data/fardc.mkm") == 0;
	if (fardc_ok) { modele_charger_loin(&mod_fardc, f11 ? "data/fardc_v12_loin.mkm" : "data/fardc_loin.mkm"); if (f11 && mod_fardc.loin) { static Modele s; const Modele *t[2] = {&mod_fardc, mod_fardc.loin}; if (modele_charger_tenue(&s, "data/fardc_v12_silhouette.mkm", &mod_fardc, t, 2) == 0) { s.arme = mod_fardc.loin->arme; mod_fardc.loin->loin = &s; } } clips_soldat(&mod_fardc, &cs_fardc); } else cs_fardc = cs_m23;
	}
	/* 22/12 : char T-55 détaillé sans branches (dev : « les branches ne sont pas obligées ») ; repli : char camouflé puis char simple */
	char_ok = modele_charger(&mod_char, "data/char_v3.mkm") == 0 || modele_charger(&mod_char, "data/char_camoufle.mkm") == 0 || modele_charger(&mod_char, "data/char.mkm") == 0;
	tourelle_ok = modele_charger(&mod_tourelle, "data/char_tourelle_v3.mkm") == 0 || modele_charger(&mod_tourelle, "data/char_tourelle_camoufle.mkm") == 0 || modele_charger(&mod_tourelle, "data/char_tourelle.mkm") == 0;
	camion_ok = modele_charger(&mod_camion, "data/camion_fardc2.mkm") == 0 || modele_charger(&mod_camion, "data/camion_fardc.mkm") == 0; if (camion_ok) clip_cam_r = modele_clip(&mod_camion, "Rouler");
	vehicules_charger();   /* memoire.c : Honda, jeep, barque, moto */
	pickup_ok = modele_charger(&mod_pickup, "data/pickup_m23.mkm") == 0 && modele_charger(&mod_mitr, "data/mitrailleuse.mkm") == 0; if (pickup_ok) clip_pk_r = modele_clip(&mod_pickup, "Rouler");
	/* v0.8 : AK en textures 256 px si présent, sinon l'ancien bras.mkm (128 px) */
	/* v1.7 : bras_v13 / bras_machette_v13 / bras_grenade_v13 = manches et mains du nouveau Patrick */
	/* 26/12 : une paire de mains pour toutes les armes tenues à deux mains, une autre pour celles tenues à une main (outils/armes_mkm.py) */
	if (he_ok && sceIoGetstat("data/bras_armes_long.mkm", &(SceIoStat){0}) >= 0 && sceIoGetstat("data/bras_armes_main.mkm", &(SceIoStat){0}) >= 0) { bras_neufs = bras_ok = bras_m_ok = bras_g_ok = 1; bras_la = 0; }   /* 28/12 : lues au moment de servir (bras_prendre) */
	else if (modele_charger(&mod_bras, "data/bras_armes_long.mkm") == 0 && modele_charger(&mod_bras_m, "data/bras_armes_main.mkm") == 0) { bras_neufs = bras_ok = bras_m_ok = bras_g_ok = 1; clips_soldat(&mod_bras, &cs_bras); }
	else {
	if (modele_charger(&mod_bras, "data/bras_v13.mkm") == 0 || modele_charger(&mod_bras, "data/bras_hd.mkm") == 0 || (visees[0].type = VISEE_SIMPLE, modele_charger(&mod_bras, "data/bras.mkm")) == 0) {   /* le vieux fusil de bras.mkm a une autre ligne de mire : réticule d'avant */ bras_ok = 1; clips_soldat(&mod_bras, &cs_bras); }
	}
	if (!bras_neufs) bras_m_ok = modele_charger(&mod_bras_m, "data/bras_machette_v13.mkm") == 0 || modele_charger(&mod_bras_m, "data/bras_machette.mkm") == 0;
	if (!bras_neufs) bras_g_ok = modele_charger(&mod_bras_g, "data/bras_grenade_v13.mkm") == 0 || modele_charger(&mod_bras_g, "data/bras_grenade.mkm") == 0;
	if (bras_m_ok && bras_la) clip_bras_m = modele_clip(&mod_bras_m, "debout_machette"); if (bras_g_ok && !bras_neufs) clip_bras_g = modele_clip(&mod_bras_g, "debout_machette");
	sceKernelDcacheWritebackAll();
	son_init("data/sons.bin"); son_volume(2, 0.6f); options_charger();   /* v1.1 : plus d'ambiance (vent), dev la trouvait insupportable */
	srand(1992);
	villes_verifier();
	nouvelle_partie();
	contenu_demarrage_ok(); dl_rafraichir();
	if (contenu_securite) annonce_menu = langue ? "Biloko oyo epelaki ekangami : lisano ebandaki malamu te." : "Modèles téléchargés désactivés : le dernier lancement a échoué.";
	{   /* v1.2 : sauvegarde éventuelle (jamais simulée : CONTINUER n'est actif que si le fichier est valide) */
		Campagne c; sauv_etat = camp_charger(&c);
		if (sauv_etat == SAUV_OK) camp = c; else camp_nouvelle(&camp, 0, 0);
	}
#ifdef TEST_BALAYAGE   /* v1.3 : test de sortie de carte : 14 départs x 48 directions, marche de 0,4 m avec la vraie collision (monde_pousser) ; résultat dans ms0:/balayage.txt */
	{ FILE *f = fopen("ms0:/balayage.txt", "w"); float pire = 0; int fuite[14] = {0}; int ok_dep = 0, atteint_bord = 0; srand(7);
	  for (int d = 0; d < 6; d++) {
		float sx = (rand() % 2000 / 1000.0f - 1) * (monde_demi - 14), sz = (rand() % 2000 / 1000.0f - 1) * (monde_demi - 14), ox = sx, oz = sz;
		monde_pousser(&sx, &sz, 0.5f); if (fabsf(sx - ox) + fabsf(sz - oz) > 0.01f) continue;   /* départ dans un mur : ignoré */
		ok_dep++; float pire_d = 0;
		for (int k = 0; k < 48; k++) {
			float a = k * 6.2831853f / 48, x = sx, z = sz;
			for (int i = 0; i < 700; i++) {
				float nx = x + sinf(a) * 0.4f, nz = z + cosf(a) * 0.4f; monde_pousser(&nx, &nz, 0.5f); x = nx; z = nz;
				float m = fabsf(x) > fabsf(z) ? fabsf(x) : fabsf(z); if (m > pire_d) pire_d = m;
				if (m > monde_demi - 7.0f && f && !fuite[d]) { fuite[d] = 1; fprintf(f, "  fuite depart %d dir %d : franchit la lisière en (%.1f, %.1f) pas %d\n", d, k, x, z, i); }
			}
		}
		if (pire_d > pire) pire = pire_d; if (pire_d > monde_demi - 4.0f) atteint_bord++;
		if (f) fprintf(f, "depart %d (%.0f, %.0f) : distance max au centre atteinte %.1f m\n", d, ox, oz, pire_d);
	  }
	  if (f) { fprintf(f, "demi-carte %.1f m ; departs valides %d ; departs qui atteignent le bord (< 4 m) : %d ; pire = %.1f m\n", monde_demi, ok_dep, atteint_bord, pire); fclose(f); } }
#endif
	#ifdef TEST_BALADE   /* test : on démarre dans le quartier d'essai ; TEST_PX/PZ/PA placent le joueur */
	gu_debut_image(0xff000000); balade_entrer(); gu_fin_image();
#ifdef TEST_HAUT
	balade_haut = 1;
#endif
#endif
	u32 avant = 0; SceCtrlData pad; u64 t0; sceRtcGetCurrentTick(&t0);
	while (running() && !quitter) {
		u64 t1; sceRtcGetCurrentTick(&t1);
#ifdef TEST_VILLE
		{ extern unsigned long long gu_t_cpu, gu_t_image; cpu_us += ((float)(gu_t_cpu - t0) - cpu_us) * 0.05f; image_us += ((float)(gu_t_image - t0) - image_us) * 0.05f; }
#endif
		float dt = (t1 - t0) / 1000000.0f; t0 = t1;
		if (dt > 0.05f) dt = 0.05f; if (dt <= 0) dt = 1 / 60.0f;
		ips_lisse += (1.0f / dt - ips_lisse) * 0.05f;
		{   /* v1.3 : musique de dev : menu (0 à 50 s) pendant titre et intro, jeu (1 min 10 à 2 min 50) ensuite ; en boucle */
			static int musique_cour = -1; int veut = scene == S_TITRE || scene == S_CONTENU || scene == S_LIGNE ? 0 : (scene == S_HYMNE || scene == S_HISTOIRE || scene == S_FIN || (scene == S_INTRO && intro_mission == 1 && musique_cour == 2)) ? 2 : scene == S_INTRO ? (musique_cour < 0 ? 0 : musique_cour) : 1;
			if (veut != musique_cour) { musique_cour = veut; if (veut == 0) son_musique("data/musique_menu.bin"); else if (veut == 2) son_musique("data/musique_hymne.bin"); else son_musique2("data/musique_jeu.bin", "data/musique_hymne.bin"); }
			son_musique_maj();
			if (scene != S_JEU || camp.mission != 19) son_moteur(SON_HELICO, 0, 0);
			if (scene != S_JEU) { son_moteur(SON_MOTEUR_DIESEL, 0, 0); son_moteur(SON_MOTEUR_MOTO, 0, 0); }   /* v1.6 : pas de moteur dans les menus ni en pause */
		}
		{   /* v1.1 : pas de temps lissé (la durée d'image oscille entre 16 et 33 ms : sans lissage, la marche et la caméra saccadent) */
			static float dt_l = 1.0f / 60.0f;
			float e = dt - dt_l; if (e > 0.02f || e < -0.02f) dt_l = dt; else dt_l += e * 0.15f;   /* vrai saut (chargement, pause) : on suit */
			dt = dt_l;
#ifdef TEST_VITE   /* test : le jeu avance TEST_VITE fois plus vite */
			if (scene == S_JEU && !cine_actif) dt *= TEST_VITE;
#endif
		}
		dt_image = dt;
		sceCtrlPeekBufferPositive(&pad, 1);
		u32 appuye = pad.Buttons & ~avant; avant = pad.Buttons;
		temps_scene += dt;
		if (appuye & PSP_CTRL_SELECT) { if (scene == S_JEU) { if ((pad.Buttons & PSP_CTRL_LTRIGGER) && !en_ligne && !he_ok) vue_fps ^= 1; } else voir_ips ^= 1; }   /* seul : recharger (maj_patrick) ; 28/12 : la vue se choisit dans les options, SELECT recharge toujours */
#ifndef PORTABLE
		he_vue();
#endif
		if (dl_echec) { dl_echec = 0; scene = S_TITRE; temps_scene = 0; annonce_menu = "La carte de cette mission est illisible : choisissez Vérifier."; }
		if (dl_en_cours && scene == S_TITRE) { dl_sortir(); menu_sel = sauv_etat == SAUV_OK ? 1 : 0; }   /* unique sortie d'une mission téléchargée : la campagne est rendue telle quelle */
		#ifdef TEST_LIGNE   /* essai : le menu en ligne s'ouvre tout seul */
		{ static int vu; if (!vu && scene == S_TITRE && temps_scene > 0.5f) { vu = 1; ligne_ouvrir(); } }
		#endif
#ifdef PORTABLE
		port_scene(scene, en_ligne, scene == S_JEU && k12_volant, cine_actif || patrick->etat == E_MORT || li_menu || SALON); if (scene != S_JEU) { float rx, ry; port_regard(&rx, &ry); }
#endif
		gu_debut_image(BRUME);
		#ifdef TEST_ARENE
		{ static int fait; if (!fait && scene == S_TITRE) { fait = 1; outil_terrain(); } }
		#endif
		if (scene == S_CONTENU) {   /* menu de téléchargement : le réseau n'existe que pendant cet écran */
			int r = ecran_contenu(dt, appuye);
			if (r) {
				contenu_fermer(); if (contenu_modifie) villes_verifier(); scene = S_TITRE; temps_scene = 0; menu_sous = 0; int m = mc_mission; mc_mission = 0;
				if (m < 0) ligne_revenir(); else if (r == 3 && mission_ok[m]) aller_mission(m, mc_reprise); else if (r == 2) { const char *e = dl_lancer(mc_jouer, mc_neuf); if (e) annonce_menu = e; }
			}
		} else if (scene == S_LIGNE) { ecran_ligne(appuye, dt);
		} else if (scene == S_HISTOIRE) {   /* v1.4 : intro historique (textes, voix off FR ou lingala) */
			if (ecran_histoire(dt, appuye)) { scene = S_INTRO; temps_scene = 0; }
		} else if (scene == S_FIN) {   /* v1.4 : fin de la première partie */
			if (ecran_fin_partie(dt, appuye)) { scene = S_VICTOIRE; temps_scene = 2; }
		} else if (scene == S_HYMNE) {
			ecran_hymne(temps_scene);
			if (temps_scene > DUREE_HYMNE || (temps_scene > 1.5f && (appuye & (PSP_CTRL_START | PSP_CTRL_CROSS)))) { scene = S_INTRO; temps_scene = 0; }
		} else if (scene == S_TITRE || scene == S_INTRO) {
			float a = temps_scene * 0.08f;
			for (int i = 0; i < nb_persos; i++) { Perso *p = &persos[i]; p->t += dt; }
#if defined(TEST_MAISON)   /* test v1.0 : la caméra tourne autour de la maison en briques prototype (1re du plan) */
			#ifndef TEST_MR
#define TEST_MR 9.5f
#endif
#ifndef TEST_MX
#define TEST_MX 1.5f
#define TEST_MZ -14.8f
#endif
			{ const float vx = TEST_MX, vz = TEST_MZ; float ex = vx + cosf(a * 6) * TEST_MR, ez = vz + sinf(a * 6) * TEST_MR;
			  dessiner_3d(ex, monde_sol(ex, ez) + 2.0f, ez, vx, monde_sol(vx, vz) + 2.0f, vz); }
#elif defined(TEST_LISTE)   /* v1.3 : liste de vues (src/test_vues_carte.h, générée par outils/vues_carte.py), 1,6 s chacune : audit des limites de la carte */
			{
#include "test_vues_carte.h"
			  int k = (int)(temps_scene / 1.6f) % NVL; const float *v = VL[k];
			  dessiner_3d(v[0], monde_sol(v[0], v[2]) + v[1], v[2], v[3], monde_sol(v[3], v[5]) + v[4], v[5]); }
#elif defined(TEST_VUESF)   /* 27/12 : vues lues dans ms0:/vues.txt (« x y z cap tangage champ » en mètres et degrés, y au-dessus du sol), une par seconde, sans recompiler ; carte et climat de la mission TEST_VUESF */
			{ static float vf[64][6]; static int nvf = -1; if (nvf < 0) { nvf = 0; FILE *f = fopen("ms0:/vues.txt", "r"); if (f) { while (nvf < 64 && fscanf(f, "%f %f %f %f %f %f", &vf[nvf][0], &vf[nvf][1], &vf[nvf][2], &vf[nvf][3], &vf[nvf][4], &vf[nvf][5]) == 6) nvf++; fclose(f); } charger_carte(TEST_VUESF); if (TEST_VUESF != 19) nb_persos = 0; temps_scene = 0; }
			  int k = (int)(sceKernelGetSystemTimeLow() * 1e-6f - 6); if (k < 0) k = 0; if (k >= nvf) k = nvf - 1; const float *v = vf[k < 0 ? 0 : k]; float a = v[3] * PI / 180, t = v[4] * PI / 180, y = monde_sol(v[0], v[2]) + v[1]; fov = v[5];
			  dessiner_3d(v[0], y, v[2], v[0] + sinf(a) * cosf(t) * 10, y + sinf(t) * 10, v[2] + cosf(a) * cosf(t) * 10);
			  static int ecrit = -1; if (k != ecrit) { ecrit = k; FILE *f = fopen("ms0:/vues_res.txt", "a"); if (f) { fprintf(f, "vue %d triangles %d appels %d morceaux %d\n", k, monde_stat_tris, monde_stat_appels, nb_morceaux_vus); fclose(f); } } }
#elif defined(TEST_VUES)   /* v1.1 : 8 vues fixes de référence (2 s chacune) pour les comparaisons avant / après, même caméra */
			{ static const float V[11][6] = {
#ifdef TEST_Z2   /* v1.3 : zone 2 (Mabila), repère centré sur (600, 750) : place en (14, 21), église en (60, 18) */
				{-30, 1.7f, -20, 14, 3, 21}, {5, 1.7f, 8, 14, 3, 21}, {30, 2.0f, 12, 60, 6, 18}, {-40, 1.7f, 35, 14, 3, 21},
				{14, 1.7f, -4, 14, 12, 21}, {-20, 1.7f, 40, 14, 2, 21}, {0, 1.7f, 45, 40, 3, 40}, {50, 1.7f, 40, 14, 3, 21},
				{-60, 1.7f, -45, 14, 3, 21}, {-60, 1.7f, -45, 14, 3, 21}, {-60, 1.7f, -45, 14, 3, 21}};
#else
				{2, 1.7f, 2, 24, 1.2f, 24},          /* marché */
				{-13, 1.7f, -60, -13, 1.5f, -20},    /* rue depuis le départ */
				{-10, 1.7f, 62, -10, 5, 88},         /* église */
				{-50, 1.8f, -108, -85, 2, -145},     /* champ et lisière de forêt */
				{-131, 1.7f, 35, -140, 2, 26},       /* maison en pisé */
				{40, 7, -40, 0, 0, 0},               /* village vu d'un peu plus haut */
				{12, 1.7f, -4, 30, 1.5f, 20},        /* marché depuis la rue (personnages) */
				{-30, 1.7f, 10, -51, 3, 38},         /* école */
				{-3.5f, 45, -52, -6.5f, 0, -52},     /* v1.1 : vue de dessus, le carré de sol de 8 m autour de la caméra ne doit pas effacer les ombres */
				{2, 1.7f, 2, 60, 46, 10},             /* v1.1 : regard vers le ciel (nuages) */
				{2, 1.7f, 2, 64, 20, 80}};           /* v1.1 : horizon vers une colonne de fumée */
#endif
			  #ifndef TEST_VUE_N
#define TEST_VUE_N 0
#endif
			  const int k = TEST_VUE_N;   /* une vue par compilation (-DTEST_VUE_N=0..7) */
			  const float *v = V[k];   /* temps système : mêmes instants que les captures */
			  dessiner_3d(v[0], monde_sol(v[0], v[2]) + v[1], v[2], v[3], monde_sol(v[3], v[5]) + v[4], v[5]); }
#elif defined(TEST_VEHICULES)   /* test : la caméra tourne autour de chaque véhicule de la carte (4 s chacun) */
			{ static const float V[7][2] = {{-6.5f,-52},{-13.8f,-81.3f},{10.55f,-6.46f},{18.35f,23.13f},{-11.3f,35.1f},{39,11},{8,43}};
			  int k = ((int)(temps_scene / 4)) % 7; float vx = V[k][0], vz = V[k][1];
			  float ex = vx + cosf(a * 6) * 6.5f, ez = vz + sinf(a * 6) * 6.5f;
#ifdef TEST_HAUT
			  ex = vx + 3; ez = vz; dessiner_3d(ex, monde_sol(vx, vz) + 45, ez, vx, monde_sol(vx, vz), vz); }
#else
			  dessiner_3d(ex, monde_sol(ex, ez) + 2.6f, ez, vx, monde_sol(vx, vz) + 0.8f, vz); }
#endif
#elif defined(TEST_SOLDATS)
			soldats_banc();
#elif defined(TEST_PORTRAIT)   /* test : la caméra tourne autour d'un M23 puis d'un habitant */
			{ int k = -1, quel = 2;
			  #ifdef TEST_PORTRAIT_M23
			  for (int i = 0; i < nb_persos && k < 0; i++) if (persos[i].type == T_M23) k = i;
#elif defined(TEST_CIV)   /* v1.0 : civil de modèle N (0 homme, 1 femme, 2 garçon, 3 vendeuse) */
			  for (int i = 0; i < nb_persos && k < 0; i++) if (persos[i].type == T_CIVIL && (int)persos[i].vit == TEST_CIV) k = i;
			  if (k < 0) k = 0;
#else
			  for (int i = 0; i < nb_persos && k < 0; i++) if (persos[i].type == T_PATRICK) k = i;
#endif
#ifdef TEST_PORTRAIT_PRES   /* gros plan : buste et visage */
			  Perso *q = &persos[k]; float ex = q->x + cosf(a * 8) * 1.0f, ez = q->z + sinf(a * 8) * 1.0f;
			  dessiner_3d(ex, q->y + 1.72f, ez, q->x, q->y + 1.55f, q->z); }
#elif defined(TEST_PORTRAIT_R)   /* v1.0 lot 7 : vue à distance fixe (m) pour comparer les versions moyenne / éloignée */
			  Perso *q = &persos[k]; float ex = q->x + cosf(a * 3) * TEST_PORTRAIT_R, ez = q->z + sinf(a * 3) * TEST_PORTRAIT_R;
			  dessiner_3d(ex, q->y + 1.7f, ez, q->x, q->y + 1.0f, q->z); }
#elif defined(TEST_CIV)
			  Perso *q = &persos[k]; float ex = q->x + cosf(a * 8) * 2.4f, ez = q->z + sinf(a * 8) * 2.4f;
			  dessiner_3d(ex, q->y + 1.4f, ez, q->x, q->y + 0.9f, q->z); }
#else
			  Perso *q = &persos[k]; float ex = q->x + cosf(a * 8) * 3.2f, ez = q->z + sinf(a * 8) * 3.2f;
			  dessiner_3d(ex, q->y + 1.5f, ez, q->x, q->y + 1.0f, q->z); }
#endif
#else
			float ex = 24 + cosf(a) * 26, ez = 24 + sinf(a) * 26;
			dessiner_3d(ex, monde_sol(ex, ez) + 7, ez, 24, monde_sol(24, 24) + 1, 24);
#endif
			if (scene == S_TITRE) {
#if !defined(TEST_PORTRAIT) && !defined(TEST_SOLDATS) && !defined(TEST_VEHICULES) && !defined(TEST_MAISON) && !defined(TEST_VUES) && !defined(TEST_VUESF) && !defined(TEST_LISTE)
				ecran_titre(temps_scene);
				if (annonce_menu) { message_boite(annonce_menu, 0); if (appuye & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE | PSP_CTRL_START)) annonce_menu = 0; } else
				{   /* v1.2 : menu principal sur l'affiche */
					int r = menu_principal(temps_scene, appuye);
#if defined(PORTABLE) && defined(TEST_MISSION)
					if (r == 1 && TEST_MISSION >= 100) annonce_menu = dl_lancer(TEST_MISSION - 100, 1); else   /* test : 100 = mission 14, 101 = patrouille */
#endif
					if (r == 1) {   /* v1.4 : l'intro historique remplace la séquence d'images de l'hymne (toujours dans le code : S_HYMNE) */
						partie_neuve = 1; if (mission_ok[19]) { intro_mission = 19; scene = S_INTRO; temps_scene = 0; } else   /* 26/12, soir : le jeu s'ouvre sur la grande bataille ; l'histoire de Kivunda vient après elle */
						{ intro_mission = 1; scene = S_HISTOIRE; temps_scene = 0; k12_intro_reset(); }
#ifdef TEST_MISSION
						intro_mission = TEST_MISSION;
#endif
#if defined(TEST_MISSION) || defined(TEST_SANS_INTRO)
						scene = S_INTRO;
#endif
					}
#ifdef PORTABLE
					else if (r == 5 && !port_quitter_possible()) menu_sous = 7;   /* un navigateur ne peut pas ouvrir de salle sur le Wi-Fi */
#endif
					else if (r == 5) ligne_ouvrir();
					else if (r == 4) { mc_ouvrir(-1); scene = S_CONTENU; temps_scene = 0; }
					else if (r == 3 && niveau_choisi >= 100) annonce_menu = dl_lancer(niveau_choisi - 100, 0);
					else if (r == 3 && niveau_choisi == 0) { balade_entrer(); }
					else if (r == 3) { niveau_dispo_direct = 1; aller_mission(niveau_choisi, 0); }   /* niveau déjà joué : la progression est gardée */
					else if (r == 2) {
						if (camp.etat_mission == MISSION_TERMINEE && m_suivante(camp.mission)) aller_mission(m_suivante(camp.mission), 0);   /* la suite : mission suivante */
						else if (camp.etat_mission == MISSION_TERMINEE && !m_suivante(camp.mission) && dl_suivante() >= 0) annonce_menu = dl_lancer(dl_suivante(), 0);   /* campagne finie : la suite téléchargée */
						else aller_mission(camp.mission, 1);
					}
				}
#else
				 if (appuye & (PSP_CTRL_START | PSP_CTRL_CROSS)) { scene = S_INTRO; temps_scene = 0; }
#endif
				 }
			else { ecran_intro(temps_scene); if (temps_scene > 3.0f && (appuye & (PSP_CTRL_START | PSP_CTRL_CROSS))) { scene = S_JEU; temps_scene = 0; if (intro_mission >= 2 || niveau_dispo_direct || !partie_neuve) { int neuve = partie_neuve && !niveau_dispo_direct; partie_neuve = niveau_dispo_direct = 0; commencer_mission(neuve ? 0 : camp.terminees, neuve, intro_mission); } else { partie_neuve = 0;
#ifdef TEST_MISSION   /* test : « nouvelle partie » démarre directement la mission TEST_MISSION */
				commencer_mission(0, 1, TEST_MISSION); intro_mission = TEST_MISSION;
#else
				commencer_mission(0, 1, 1);
#endif
				} /* objectif : déjà affiché en haut de l'écran (NOUVEL OBJECTIF) */
#ifdef TEST_COUVERT
				test_couvert();
#endif
			} }
		} else {
			if (en_ligne) {   /* ni pause, ni changement d'arme ; tir et visée seulement en duel */
				if ((appuye & PSP_CTRL_START) && !li_menu && !li_clavier) { li_menu = 1; li_menu_sel = 0; }
				if (li_menu) { pad.Lx = pad.Ly = 128; pad.Buttons = 0; }
				ligne_boutons(&pad);
				#ifdef TEST_LIGNE
				if (!li_menu) ligne_pilote(&pad, dt);
				#endif
			}
			u32 appuye_menu = appuye; if (en_ligne) appuye &= pad.Buttons & ~(PSP_CTRL_START | PSP_CTRL_UP | PSP_CTRL_LEFT | PSP_CTRL_RIGHT);
			if (cine_actif || patrick->etat == E_MORT) visee_couper();
			else if (scene == S_JEU) visee_bouton(pad.Buttons, appuye, dt);
			int visee = scene == S_JEU && visee_on;
			if (scene == S_JEU) {
				if (balade && (appuye & (he_ok ? PSP_CTRL_SELECT : PSP_CTRL_TRIANGLE))) balade_haut ^= 1;   /* 28/12 : Triangle sert à regarder vers le haut */
#ifndef PORTABLE
				if (he_planche) he_planche_maj(dt, appuye); else   /* la planche des armes est ouverte : le jeu attend */
#endif
#ifndef ESSAI_MAISON
				if ((appuye & PSP_CTRL_START) && balade) balade_sortir();
				else
#endif
				if ((appuye & PSP_CTRL_START) && !cine_actif) { scene = S_PAUSE; pause_sel = 0; pause_sous = 0; pause_garde = 1; camp.etat_mission = MISSION_EN_PAUSE; }
				else {
					if ((appuye & ((he_actif() ? 0 : PSP_CTRL_UP) | PSP_CTRL_LEFT | PSP_CTRL_RIGHT)) && !cine_actif && !k12_volant) changer_arme(appuye & PSP_CTRL_LEFT ? -1 : 1);
					if (!cine_actif) { if (k12_volant) k12_conduire(&pad, dt); else maj_patrick(&pad, appuye, dt); }
					if (K12(camp.mission)) {
#ifdef TEST_AUTO
						k12_test_auto(dt);
#endif
						k12_maj(dt, appuye);
					}
					if (en_ligne) ligne_maj(dt);
					else for (int i = 0; i < nb_persos; i++) {
						Perso *p = &persos[i];
						if (p->x > 4000) continue;
						if (p->melange > 0) { p->melange -= dt * 3.6f; p->t_ant += dt; }
						if (cine_seuls && cine_actif && p->etat != E_MORT && !ami_dans_scene(p)) continue;
						maj_perso(p, dt);
					}
					if (patrick->melange > 0) { patrick->melange -= dt * 3.6f; patrick->t_ant += dt; }
					for (int i = 0; i < MAX_TRACES; i++) traces[i].vie -= dt;
					for (int i = 0; i < nb_persos; i++) if (persos[i].etat == E_MORT) persos[i].sang_t += dt;
					maj_grenades(dt);
#ifdef TEST_VILLE
					{ u64 a, b; sceRtcGetCurrentTick(&a); ville_maj(dt); sceRtcGetCurrentTick(&b); ville_us += ((float)(b - a) - ville_us) * 0.05f; }
#else
					ville_maj(dt);
#endif

					feu_maj(dt, patrick->x, patrick->z);
#ifdef TEST_ARMES   /* test : toutes les armes, l'arme n en main */
					{ static int fait; if (!fait && !cine_actif) { fait = 1; armer(30, 240, 4); armes_donner(0); armes_remplir(); arme = arme_voulue = TEST_ARMES; } }
#endif
#ifdef TEST_PX   /* test : après 1 s, Patrick est placé en (TEST_PX, TEST_PZ) regardant TEST_PA (radians) */
					{ static float tp; static int fait; tp += dt; if (!fait && tp > 1.0f) { fait = 1; patrick->x = patrick->ox = TEST_PX; patrick->z = patrick->oz = TEST_PZ; patrick->y = monde_sol(TEST_PX, TEST_PZ); patrick->a = TEST_PA; } }
#endif
#ifdef TEST_HUD   /* test du HUD : 1 = blessé (60), 2 = critique (15), 3 = chargeur presque vide (5), 4 = tous les M23 à moins de 45 m en alerte */
					{ static float th; th += dt;
					  if (th > 1.0f) { if (TEST_HUD == 5 && camp.mission == 9) { static float tc; tc += dt; if (tc > 4) civils_touches = 2; if (tc > 8) civils_touches = 3; } if (TEST_HUD == 1) patrick->pv = 60; if (TEST_HUD == 2) patrick->pv = 15; if (TEST_HUD == 3) munitions = 5;
					    if (TEST_HUD == 4) { static int plac; if (!plac) { plac = 1; Perso *m = 0; float dm = 1e9f; for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) { float ddx = persos[i].x - patrick->x, ddz = persos[i].z - patrick->z; if (ddx * ddx + ddz * ddz < dm) { dm = ddx * ddx + ddz * ddz; m = &persos[i]; } } if (m) { patrick->x = patrick->ox = m->x; patrick->z = patrick->oz = m->z - 14.0f; patrick->y = monde_sol(patrick->x, patrick->z); patrick->a = 0; } } }
					    if (TEST_HUD == 4) for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) { float ddx = persos[i].x - patrick->x, ddz = persos[i].z - patrick->z; if (ddx * ddx + ddz * ddz < 45 * 45) persos[i].etat = E_ALERTE; } } }
#endif
#ifdef TEST_FEU   /* test : 3 feux devant Patrick (7 m, 11 m, 15 m) ; le feu du milieu est éteint progressivement à 8 s ; TEST_FEU=2 : 14 feux serrés */
					{ static float tf; static int ini; tf += dt;
					  if (TEST_FEU == 3) { if (carte_chargee != 9) tf = 0; if (!ini && tf > 1) { ini = 1; patrick->x = patrick->ox = -2; patrick->z = patrick->oz = 4; patrick->y = monde_sol(-2, 4); patrick->a = 0.26f; } }
					  else
					  if (!ini) { ini = 1; float fx = sinf(patrick->a), fz = cosf(patrick->a);
					    for (int j = 0; j < (TEST_FEU == 2 ? 14 : 3); j++) { float d = 7 + 4 * (j % 3), l = (j % 3 - 1) * 3.0f + (j / 3) * 2.0f; feu_ajouter(patrick->x + fx * d - fz * l, patrick->y, patrick->z + fz * d + fx * l, 1.2f, 2.0f); } }
					  if (tf > 8 && ini == 1) { ini = 2; feu_eteindre(feu_nb() - 2, 4.0f); } }
#endif
					for (int i = 0; i < MAX_PARTS; i++) if (parts[i].vie > 0) {
						Part *q = &parts[i]; q->vie -= dt; q->vy -= 6 * dt;
						q->x += q->vx * dt; q->y += q->vy * dt; q->z += q->vz * dt;
					}
					maj_coupe(dt);
					if (flash_rouge > 0) flash_rouge -= dt; if (marque_touche > 0) marque_touche -= dt; if (voix_attente > 0) voix_attente -= dt; if (message_t > 0) message_t -= dt; if (sous_titre_t > 0) sous_titre_t -= dt;
#ifdef TEST_VISEE   /* test : après 1 s, les M23 s'éloignent sauf un, immobile, à TEST_VISEE mètres devant Patrick */
					{ static float tv; static Perso *fixe; tv += dt;
					  if (tv > 1 && !fixe) for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23) { if (!fixe) { fixe = &persos[i]; fixe->pv = 400; } else persos[i].x = persos[i].ox = persos[i].bx = 4500; }
					  if (fixe && fixe->etat != E_MORT) { fixe->x = fixe->ox = patrick->x + sinf(TEST_VA) * TEST_VISEE + 1.5f * cosf(TEST_VA); fixe->z = fixe->oz = patrick->z + cosf(TEST_VA) * TEST_VISEE; fixe->y = monde_sol(fixe->x, fixe->z); fixe->a = TEST_VA + PI; }
					  { static int f; if (tv > 1 && !f) { f = 1; patrick->a = TEST_VA; } } }
#endif
#ifdef TEST_COUPE   /* test (mission 12 : la machette est déjà en main) : après 1 s, un seul M23 reste, immobile, à TEST_COUPE mètres devant Patrick ; TEST_GENOU : un genou à terre ; R frappe pour de vrai */
					if (!cine_actif) { static float tc; static Perso *fixe; tc += dt;
					  if (tc > 1 && !fixe) { patrick->a = 0; for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23) { if (!fixe) { fixe = &persos[i]; fixe->k_tenue = 1; fixe->m = m23_modele(fixe, 0); fixe->k_mach = 0; } else persos[i].x = persos[i].ox = persos[i].bx = 4500; } }
					  for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_FARDC) persos[i].x = persos[i].ox = persos[i].bx = 4500;   /* les compagnons ne tirent pas dessus */
					  if (fixe && fixe->etat != E_MORT && !fixe->k_coupe) { fixe->pv = 100; fixe->x = fixe->ox = patrick->x; fixe->z = fixe->oz = patrick->z + TEST_COUPE; fixe->y = monde_sol(fixe->x, fixe->z); fixe->a = PI; fixe->etat = E_ALERTE;
#ifdef TEST_GENOU
						fixe->acc = 0.85f;
#endif
					  } }
#endif
#ifdef TEST_SANG   /* test : à 2 s, Patrick se place à 4 m du M23 le plus proche, tourné vers lui ; on le touche (sang), à 4 s il tombe (flaque) */
					{ static float ts; static int etape; static Perso *fixe; ts += dt; Perso *m = 0; float dm = 1e9f;
					  for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) { float dx = persos[i].x - patrick->x, dz = persos[i].z - patrick->z; if (dx * dx + dz * dz < dm) { dm = dx * dx + dz * dz; m = &persos[i]; } }
					  if (etape >= 1 && fixe) m = fixe; else if (m && etape == 0) fixe = m;
					  if (m && ts > 2 && etape == 0) { etape = 1; patrick->a = 0.0f; patrick->x = m->x; patrick->z = m->z - 4.0f; patrick->ox = patrick->x; patrick->oz = patrick->z; patrick->y = monde_sol(patrick->x, patrick->z); }
					  if (m && etape >= 1) { patrick->a = angle_vers(m->x - patrick->x, m->z - patrick->z); patrick->x = patrick->ox = m->x - sinf(patrick->a) * 0 + 0; patrick->x = patrick->ox = m->x; patrick->z = patrick->oz = m->z - 4.0f; patrick->a = 0; m->a = 3.14159f; m->etat = m->etat == E_MORT ? E_MORT : E_ALERTE; }
					  if (m && ts > 3 && etape == 1) { etape = 2; blesser(m, 30, patrick->x, patrick->z); impact(m->x, m->y + 1.2f, m->z, 1); marque_touche = 0.3f; }
					  if (m && ts > 4 && etape == 2) { etape = 3; blesser(m, 999, patrick->x, patrick->z); impact(m->x, m->y + 1.2f, m->z, 1); } }
#endif
#ifdef TEST_MOURIR   /* test : Patrick meurt au bout de TEST_MOURIR secondes de jeu (une seule fois par partie lancée) */
					{ static float tm; static int fait; tm += dt; if (tm > TEST_MOURIR && !fait) { fait = 1; blesser(patrick, 999, patrick->x, patrick->z); } }
#endif
#ifdef TEST_GAGNER   /* test : tous les M23 tombent au bout de TEST_GAGNER secondes : la vraie condition de victoire (m23_restants == 0) se déclenche d'elle-même */
					{ static float tg; static int fait; tg += dt; if (tg > TEST_GAGNER && !fait) { fait = 1; for (int i = 0; i < nb_persos; i++) if (persos[i].type == T_M23) blesser(&persos[i], 999, 0, 0); } }
#endif
#ifdef TEST_ECHELLE   /* test de répétition : 4, 8 puis 12 éliminations (checkpoints 1 à 3) à 3, 7 et 11 s, puis deux morts à 14 s et 26 s de jeu */
					{ static float te; static int etape; te += dt;
					  int cible[3] = {4, 8, 12}; float quand[3] = {3, 7, 11};
					  if (etape < 3 && te > quand[etape]) { for (int i = 0; i < nb_persos && eliminations() < cible[etape]; i++) if (persos[i].type == T_M23 && persos[i].etat != E_MORT) blesser(&persos[i], 999, 0, 0); etape++; }
					  if ((etape == 3 && te > 14) || (etape == 4 && te > 20)) { etape++; blesser(patrick, 999, patrick->x, patrick->z); } }
#endif
					if (!balade && !en_ligne) maj_checkpoints(dt);
					if (balade || en_ligne || scene != S_JEU) {}
					else if (patrick->etat == E_MORT) { echec_civils = 0; scene = S_MORT; temps_scene = 0; camp.etat_mission = MISSION_ECHOUEE; son_voix_stop(); }
					else if (K12(camp.mission)) {   /* v1.4 : fin des missions scriptées */
						if (k12_echec_prot) { echec_civils = 1; scene = S_MORT; temps_scene = 0; camp.etat_mission = MISSION_ECHOUEE; cine_actif = 0; }
						else if (k12_fini && !cine_actif) {
							valider_mission(); son_voix_stop(); voix_attente = 0;
							if (k12_enchainer && m_suivante(camp.mission) && mission_ok[m_suivante(camp.mission)]) { partie_neuve = 0; intro_mission = m_suivante(camp.mission); scene = S_INTRO; temps_scene = 0; if (camp.mission == 19) { scene = S_HISTOIRE; k12_intro_reset(); } }
							else if (k12_fin_partie) { scene = S_FIN; temps_scene = 0; k12_fin_t = 0; k12_fin_i = -1; }
							else { scene = S_VICTOIRE; temps_scene = 0; }
						}
					}
					else if (info[camp.mission].civils_max && civils_touches >= info[camp.mission].civils_max) { echec_civils = 1; scene = S_MORT; temps_scene = 0; camp.etat_mission = MISSION_ECHOUEE; }
					else if (m23_restants == 0) { scene = S_VICTOIRE; temps_scene = 0; voix_attente = 0; valider_mission(); if (camp.mission == 1 || camp.mission == 9) dire(camp.mission == 9 ? VOIX_VICTOIRE2 : VOIX_VICTOIRE, patrick->x, patrick->z, 3.0f);   /* pas de réplique enregistrée pour les autres missions */ }
				}
			} else if (scene == S_PAUSE) { /* suspendue : aucune mise à jour ; le menu pause est géré à l'affichage */ }
			else {
				patrick->t += dt;
				for (int i = 0; i < nb_persos; i++) if (&persos[i] != patrick && persos[i].x < 4000) maj_perso(&persos[i], dt);
				if (temps_scene > 2.5f) {
					int suite = scene == S_VICTOIRE && !m_suivante(camp.mission) ? dl_suivante() : -1;
					if (scene == S_VICTOIRE && !m_suivante(camp.mission) && (appuye & PSP_CTRL_SQUARE)) { if (dl_en_cours) dl_sortir(); mc_ouvrir(dl_a_telecharger()); scene = S_CONTENU; temps_scene = 0; }
					else if (appuye & PSP_CTRL_CIRCLE) { scene = S_TITRE; temps_scene = 0; menu_sous = 0; menu_sel = sauv_etat == SAUV_OK ? 1 : 0; }
					else if (appuye & (PSP_CTRL_CROSS | PSP_CTRL_START)) {
						if (scene == S_MORT) { restaurer_checkpoint(); { char b[64]; sprintf(b, "Reprise au point de contrôle %d", camp.cp); annoncer(b, 4); } }   /* la progression est conservée */
						else if (m_suivante(camp.mission)) { aller_mission(m_suivante(camp.mission), 0); goto fin_choix; }   /* la suite : mission suivante */
						else if (suite >= 0) { if (dl_en_cours) dl_sortir(); annonce_menu = dl_lancer(suite, 0); if (annonce_menu) { scene = S_TITRE; temps_scene = 0; } goto fin_choix; }
						else { commencer_mission(camp.terminees, 0, camp.mission); annoncer(texte_mission(camp.mission), 4); }
						scene = S_JEU; temps_scene = 0;
						fin_choix:;
					}
				}
			}
#ifndef PORTABLE
			if (scene != S_PAUSE && !he_planche) he_image(dt);
#endif
			prairie_dt = dt; if (scene != S_PAUSE) temps_prairie += dt; if (temps_prairie > 3600) temps_prairie = 0; if (pr_active) { float q = ips_lisse < 50 ? -0.10f * dt : ips_lisse > 57 ? 0.02f * dt : 0; pr_qualite += q; if (pr_qualite < 0.45f) pr_qualite = 0.45f; if (pr_qualite > 1) pr_qualite = 1; }   /* l'herbe lointaine s'allège si la console peine */
			float cible_fov = scene == S_JEU && visee_levee() ? visee_arme()->fov : FOV_NORMAL;
			if (scene == S_JEU) { visee_k += ((visee_levee() ? 1.0f : 0.0f) - visee_k) * (dt * 12 > 1 ? 1 : dt * 12); if (visee_k > 0.995f) visee_k = 1; if (visee_k < 0.005f) visee_k = 0; }
			if (!cine_actif) fov += (cible_fov - fov) * (dt * 10 > 1 ? 1 : dt * 10);
			if (cine_actif && scene == S_JEU) {   /* v1.4 : caméra de cinématique */
				float ey = cine_e[1]; if (secousse > 0) ey += ((rand() & 255) / 128.0f - 1) * secousse * 0.07f;
				cam_x = cine_e[0]; cam_y = ey; cam_z = cine_e[2];
				dessiner_3d(cine_e[0], ey, cine_e[2], cine_c[0], cine_c[1], cine_c[2]);
			} else
			if (balade && balade_haut) {   /* vue de stratégie, comme la référence : derrière et au-dessus du joueur */
				float fx = sinf(patrick->a), fz = cosf(patrick->a);
				cam_x = patrick->x - fx * 11.0f; cam_y = patrick->y + 8.5f; cam_z = patrick->z - fz * 11.0f;
				dessiner_3d(cam_x, cam_y, cam_z, patrick->x + fx * 9.0f, patrick->y + 0.5f, patrick->z + fz * 9.0f);
			} else
#ifdef TEST_IA
			if (ia_vue(dt)) ; else
#endif
			if (k12_volant) {   /* 24/12 : au volant, derrière et au-dessus du camion */
				float e[3], c[3]; volant_camera(dt, e, c); if (secousse > 0) e[1] += ((rand() & 255) / 128.0f - 1) * secousse * 0.07f;
				cam_x = e[0]; cam_y = e[1]; cam_z = e[2]; dessiner_3d(e[0], e[1], e[2], c[0], c[1], c[2]);
			} else
			if (en_ligne && patrick->etat == E_MORT && ligne_camera(dt)) ; else
			if (vue_fps && patrick->etat != E_MORT) {
				float cp = cosf(tangage);
				float ex = patrick->x + pench_x, ey = patrick->y + oeil_h, ez = patrick->z + pench_z;
				{   /* v1.1 : le sol est fait de facettes de 2 à 4 m : chaque changement de pente donnait un à-coup vertical. L'altitude du sol suit un filtre (≈ 0,1 s) */
					static float sol_l; static int init; float k = dt * 10 > 1 ? 1 : dt * 10;
					if (!init || fabsf(patrick->y - sol_l) > 1.5f) { sol_l = patrick->y; init = 1; } else sol_l += (patrick->y - sol_l) * k;
					ey = sol_l + oeil_h;
				}
				cam_x = ex; cam_y = ey; cam_z = ez;
#ifdef TEST_MARCHE
				{ static FILE *fm; if (!fm) fm = fopen("marche.txt", "w"); if (scene == S_JEU && fm) { fprintf(fm, "MV %f %f %f %f\n", cam_x, cam_y, cam_z, dt); fflush(fm); } }
#endif
				if (secousse > 0) ey += ((rand() & 255) / 128.0f - 1) * secousse * 0.07f;   /* explosion de grenade */
				if (visee_k > 0 && couvert != 2) {   /* la caméra se rapproche un peu (pas en se penchant à un coin de mur : l'œil est déjà près du mur) */
					float av = visee_arme()->avance * visee_k; ex += sinf(patrick->a) * cp * av; ey += sinf(tangage) * av; ez += cosf(patrick->a) * cp * av;
				}
#ifndef PORTABLE
				if (he_actif()) { const float t = he_viseur(ex, ey, ez); dessiner_3d(ex, ey, ez, ex + sinf(patrick->a) * cosf(t), ey + sinf(t), ez + cosf(patrick->a) * cosf(t)); } else {   /* l'oeil dans la lunette */
#endif
				dessiner_3d(ex, ey, ez, ex + sinf(patrick->a) * cp, ey + sinf(tangage), ez + cosf(patrick->a) * cp);
				dessiner_bras(scene == S_JEU ? dt : 0, visee);
#ifndef PORTABLE
				}
			} else if (he_ok && he_pret) {
				float e[3], c[3]; he_camera(scene == S_PAUSE || he_planche ? 0 : dt, e, c); cam_x = e[0]; cam_y = e[1]; cam_z = e[2]; dessiner_3d(e[0], e[1], e[2], c[0], c[1], c[2]);
#endif
			} else {
			/* caméra à l'épaule, derrière Patrick ; plus proche en visant */
			float fx = sinf(patrick->a), fz = cosf(patrick->a);
			float dist = visee ? 2.2f : 4.2f, cote = visee ? 0.75f : 0.35f, h = visee ? 1.8f : 2.25f;
			float px = patrick->x - fz * cote, pz = patrick->z + fx * cote;   /* point à droite de Patrick */
			float vx = px - fx * dist, vz = pz - fz * dist, vy = patrick->y + h;
			if (!monde_vue_libre(px, patrick->y + 1.6f, pz, vx, vy, vz)) { vx = px - fx * 1.2f; vz = pz - fz * 1.2f; }
			float sv = monde_sol(vx, vz) + 0.6f; if (vy < sv) vy = sv;
			float k = dt * 10; if (k > 1) k = 1;
			cam_x += (vx - cam_x) * k; cam_y += (vy - cam_y) * k; cam_z += (vz - cam_z) * k;
			dessiner_3d(cam_x, cam_y, cam_z, px + fx * 6, patrick->y + 1.45f, pz + fz * 6);
			}
			if (pr_active) { pr_image(1); monde_tex_oublier(); perso_tex_oublier(); }   /* lueur du soir et bords assombris, avant le HUD */
#ifndef CAPTURE_SANS_HUD
#ifndef PORTABLE
			if (he_planche && scene == S_JEU) he_planche_ecran(); else   /* la planche des armes prend la place de l'affichage */
#endif
			if (en_ligne) ligne_hud(appuye_menu, visee);
			else if (!balade && scene != S_LIGNE) dessiner_hud(visee);
			else if (scene == S_JEU) balade_hud(temps_scene);
#ifdef TEST_BALADE
			{ static int im; if (++im % 30 == 0) { FILE *fs = fopen("ms0:/stats.txt", "a"); if (fs) { fprintf(fs, "decor %d tris %d appels, persos %d tris, ips %.1f\n", monde_stat_tris, monde_stat_appels, perso_stat_tris, ips_lisse); fclose(fs); } } }
#endif
#endif
			if (cp_notif > 0 && scene == S_JEU) {   /* v1.2 : notification discrète de checkpoint */
				u32 a = cp_notif > 0.5f ? 255 : (u32)(cp_notif * 510);
				hud_rect(140, 78, 200, 20, (a * 150 / 255) << 24 | 0x101010); hud_rect(140, 78, 4, 20, a << 24 | 0x6894b0);
				hud_texte(244, 81, "POINT DE CONTRÔLE ENREGISTRÉ", 1, a << 24 | 0xffffff, 1);
			}
#ifdef TEST_MEM   /* test : mémoire libre et images par seconde, une fois par seconde, dans ms0:/mem.txt */
			{ static int im; if (++im % 60 == 0) { int lib = bloc_libre();   /* plus grand bloc que malloc accepte encore */
			  FILE *fm = fopen("ms0:/mem.txt", "a"); if (fm) { fprintf(fm, "mission %d arme %d occupé %d Ko, réservé %d Ko, plus grand bloc libre %d Ko, hors du tas %d Ko, ips %.1f\n", camp.mission, arme, (int)mallinfo().uordblks / 1024, (int)mallinfo().arena / 1024, lib / 1024, (int)sceKernelMaxFreeMemSize() / 1024, ips_lisse); fclose(fm); } } }
#endif
#ifdef TEST_VISEE   /* test : état de la visée, 10 fois par seconde, dans ms0:/visee.txt */
			{ static int im; static FILE *fv; if (!fv) fv = fopen("ms0:/visee.txt", "w");
			  if (fv && ++im % 6 == 0) { fprintf(fv, "%.2f scene %d L %d on %d k %.2f fov %.1f arme %d cible %d pv %d mun %d m23 %d vit %.1f fps %d cine %d decor %d/%d persos %d/%d ips %.1f\n", temps_scene, scene, (pad.Buttons & PSP_CTRL_LTRIGGER) != 0, visee_on, visee_k, fov, arme, cible, patrick->pv, munitions, m23_restants, patrick->vit, vue_fps, cine_actif, monde_stat_tris, monde_stat_appels, perso_stat_tris, perso_stat_appels, ips_lisse); fflush(fv); } }
#endif
			if (scene == S_PAUSE) {
				int r = menu_pause(pause_garde ? 0 : appuye); pause_garde = 0;
				if (r) {
					if (r == 1) { scene = S_JEU; camp.etat_mission = MISSION_EN_COURS; }
					else if (r == 2) { restaurer_checkpoint(); scene = S_JEU; annoncer("Retour au dernier point de contrôle", 3); }
					else if (r == 3) { commencer_mission(camp.terminees, 0, camp.mission); scene = S_JEU; annoncer(texte_mission(camp.mission), 4); }
					else { scene = S_TITRE; temps_scene = 0; menu_sous = 0; menu_sel = sauv_etat == SAUV_OK ? 1 : 0; }
				}
			}
			if (scene == S_MORT && temps_scene > 1.5f) {
				char b[64]; sprintf(b, "X : reprendre au point de contrôle %d", camp.cp);
				hud_rect(0, 100, 480, 80, 0xa0000000); hud_texte(240, 108, echec_civils ? (K12(camp.mission) ? k12_echec_txt ? k12_echec_txt : "Les familles n'ont pas été protégées" : "Trop d'habitants touchés") : "Patrick est tombé", 2, 0xff4c54b0, 1);
				hud_texte(240, 138, b, 1, 0xffffffff, 1); hud_texte(240, 156, "Rond : menu principal", 1, 0xffb0b0b0, 1);
			}
			if (scene == S_VICTOIRE && temps_scene > 1.0f) {
				int fin = !m_suivante(camp.mission), dl = camp.mission == M_DL, suite = fin ? dl_suivante() : -1;   /* dernière mission du jeu ou mission téléchargée */
				char tm[32]; if (dl && dl_num >= DL_HORS_HISTOIRE) strcpy(tm, "MISSION TERMINÉE"); else if (camp.mission == 19) strcpy(tm, "PROLOGUE TERMINÉ"); else sprintf(tm, "MISSION %02d TERMINÉE", dl ? DL_RANG(dl_num) : m_rang(camp.mission));
				hud_rect(0, 70, 480, fin ? 148 : 120, 0xb0000000); hud_texte(240, 76, tm, 2, ORANGE, 1);
				hud_texte(240, 104, info[camp.mission].libere, 2, 0xff6ea08a, 1);
				if (dl) hud_texte(240, 134, k12_prot_morts ? "Des habitants sont tombés..." : "Patrick tient bon.", 1, 0xffffffff, 1);
				else if (K12(camp.mission)) hud_texte(240, 134, camp.mission == 18 ? "La suite : Mabila, quelques mois plus tard." : camp.mission == 14 ? "Le lac est derrière eux." : camp.mission == 15 ? "Dehors, il pleut toujours." : camp.mission == 16 ? "La plaine des camps est au bout de la piste." : camp.mission == 8 ? "Le camp est en vue." : camp.mission == 17 ? "Personne n'a baissé les yeux." : camp.mission == 4 ? "Patrick reprend connaissance sur la route." : camp.mission == 6 ? "Kalume est resté sur la route." : camp.mission == 7 ? "Bahati. Tshibangu. Mwamba." : camp.mission == 13 ? "La suite : 2013. Patrick s'engage." : k12_prot_morts ? "Des habitants sont tombés..." : civils_touches ? "Des habitants ont été touchés..." : "Patrick tient bon.", 1, 0xffffffff, 1);
				else hud_texte(240, 134, civils_touches ? "Des habitants ont été touchés..." : "Aucun habitant touché. Bravo, Patrick.", 1, 0xffffffff, 1);
				if (secourus) { char bs[48]; sprintf(bs, "Habitants secourus : %d", secourus); hud_texte(240, fin ? 202 : 174, bs, 1, 0xff6ea08a, 1); }
				if (fin && suite < 0) {   /* fin des missions installées : la suite se télécharge, jamais de force */
					if (dl_a_telecharger() >= 0) hud_texte(240, 154, langue ? "Mission ya sika ezali." : "Une nouvelle mission est disponible.", 1, 0xff4cc8e8, 1);
					hud_texte(240, 168, langue ? "Kangama na Internet mpo na koyeba lisolo oyo ekobi." : "Connectez-vous à Internet pour découvrir la suite de l'histoire.", 1, 0xffffffff, 1);
				}
				if (fin) hud_texte(240, 186, suite >= 0 ? "X : mission suivante   Carré : télécharger   Rond : menu principal" : "Carré : télécharger la suite   X : rejouer   Rond : menu principal", 1, 0xffd0d0d0, 1);
				else hud_texte(240, 158, m_suivante(camp.mission) ? mission_ok[m_suivante(camp.mission)] ? "X : mission suivante   Rond : menu principal" : "X : télécharger la suite   Rond : menu principal" : "X : rejouer la mission   Rond : menu principal", 1, 0xffd0d0d0, 1);
			}
		}
#ifdef DEBUG
		{ static int n; if (++n % 60 == 0 && scene == S_JEU) printf("DBG t=%.1f pos=%.1f,%.1f a=%.2f Lx=%d Ly=%d b=%x pv=%d m23=%d mun=%d morceaux=%d\n", temps_scene, patrick->x, patrick->z, patrick->a, pad.Lx, pad.Ly, pad.Buttons, patrick->pv, m23_restants, munitions, nb_morceaux_vus); }
#endif
		gu_fin_image();
	}
	sceGuTerm();
	sceKernelExitGame();
	return 0;
}
