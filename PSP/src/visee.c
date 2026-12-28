/* visee.c : visée adaptée à chaque arme (inclus dans main.c, comme kivunda2012.c).
   Dégâts, cadence et précision sont dans armes.c : ce fichier ne règle que
   la commande L, la position de l'arme à l'écran, le champ de vision, l'avancée de la caméra et le réticule.

   Pour donner une lunette à une future arme : une ligne dans visees[], rien d'autre. */
enum { VISEE_SIMPLE,      /* pas d'organe de visée (machette, grenade) : l'arme ne bouge pas, réticule adapté au geste */
       VISEE_METAL,       /* cran de mire + guidon du modèle 3D, alignés sur le centre de l'écran */
       VISEE_OPTIQUE,     /* lunette courte : cercle large, grossissement moyen */
       VISEE_PRECISION }; /* fusil de précision : cercle plein écran, croix fine graduée, fort grossissement */
#define FOV_NORMAL 55.0f
typedef struct {
	int type;
	float fov;        /* champ de vision en visant (55 sans viser) */
	float avance;     /* la caméra avance de ... m */
	float rotation;   /* vitesse de rotation en visant (rad/s) : plus lente quand l'image est grossie */
	float x, y, z;    /* décalage du modèle (repère du modèle) qui met la ligne de mire devant l'œil ; VISEE_METAL seulement */
	float incl;       /* inclinaison (rad) qui aligne le cran et le guidon */
} Visee;
/* dans l'ordre des armes (armes.c).
   AK : mesuré sur bras_v13.mkm / bras_hd.mkm (même fusil), clip debout_tir, image 0 : cran x -0,1440 y -0,0280 z 0,409 ; guidon x -0,1442 y -0,0328 z 0,777.
   L'œil est posé un peu au-dessus du cran (5 pixels) : sur un petit écran, le guidon aligné au ras du cran serait invisible. */
static Visee visees[NB_ARMES] = {
	{VISEE_METAL,  42.0f, 0.10f, 1.1f, 0.1441f, 0.0153f, -0.10f, -0.0258f},
	{VISEE_SIMPLE, 48.0f, 0.05f, 1.1f, 0, 0, 0, 0},
	{VISEE_SIMPLE, 48.0f, 0.05f, 1.1f, 0, 0, 0, 0},                          /* grenade */
	{VISEE_PRECISION, 12.0f, 0, 0.32f, 0.1445f, 0.056f, -0.08f, 0},          /* Dragunov : lunette forte */
	{VISEE_OPTIQUE, 22.0f, 0, 0.6f, 0.1445f, 0.056f, -0.08f, 0},             /* VSS : lunette courte */
	{VISEE_METAL, 46.0f, 0.05f, 1.2f, 0.1445f, 0.0638f, -0.10f, -0.029f},    /* fusil à pompe : guidon au bout du canon */
	{VISEE_METAL, 45.0f, 0.05f, 1.3f, 0.153f, 0.280f, 0.06f, 0},             /* Scorpion */
	{VISEE_METAL, 45.0f, 0.05f, 1.3f, 0.153f, 0.301f, 0.06f, 0},             /* pistolet */
	{VISEE_SIMPLE, 48.0f, 0.05f, 1.1f, 0, 0, 0, 0},                          /* bombe */
	{VISEE_METAL,  38.0f, 0.10f, 1.1f, 0.1441f, 0.0153f, -0.10f, -0.0258f},  /* fusil laser : même mire que l'AK, un peu plus grossi */
	{VISEE_SIMPLE, 40.0f, 0, 1.0f, 0, 0, 0, 0},                              /* mitrailleuse de bord */
};
static int visee_on;         /* Patrick vise (L) */
static float visee_k;        /* 0 = arme à la hanche, 1 = arme en position de visée (progressif) */
#define VISEE_MAINTIEN 0.30f /* appui plus court : la visée reste active ; plus long : elle s'arrête quand on relâche */

static void visee_couper(void) { visee_on = 0; }
/* l'arme quitte l'œil pendant le rechargement et le changement d'arme, puis la visée revient d'elle-même */
static int visee_levee(void) { return visee_on && (he_actif() ? he_vise_lunette() : vue_fps) && recharge_t <= 0 && chg_t <= 0; }   /* 28/12 : à l'épaule, la vue ne change que pour une lunette */
static const Visee *visee_arme(void) { return &visees[arme]; }
static int visee_lunette(void) { return visees[arme].type >= VISEE_OPTIQUE && visee_k > 0.6f; }   /* l'œil est dans la lunette : le modèle n'est plus dessiné */

/* bouton L : appui court = active / désactive, appui maintenu = vise tant qu'on tient (comme avant).
   L + SELECT (vue 1re / 3e personne) ne laisse pas la visée active. */
static void visee_bouton(u32 boutons, u32 appuye, float dt) {
	static int tenu, couper; static float duree;
	int l = (boutons & PSP_CTRL_LTRIGGER) != 0;
	if (appuye & PSP_CTRL_LTRIGGER) { couper = visee_on; visee_on = 1; tenu = 1; duree = 0; }
	if (tenu && l) { duree += dt; if (appuye & PSP_CTRL_SELECT) couper = 1; }
	if (tenu && !l) { tenu = 0; if (couper || duree >= VISEE_MAINTIEN) visee_on = 0; }
}
