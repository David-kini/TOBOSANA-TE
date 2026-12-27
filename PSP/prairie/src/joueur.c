/* Patrick : déplacement libre (relatif à la caméra), marche, course, accroupi ; caméra orbitale adoucie. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <pspctrl.h>
#include "prairie.h"
#include "perso.h"
#include "son.h"

V3 joueur_pos; float joueur_cap = PI, joueur_vitesse; int joueur_vue = 1; float vue_cap = PI, vue_tang = -.2f;
static Modele patrick; static int c_debout, c_marche, c_course, c_accroupi, c_accroupi_m;      /* jeu d'animations en cours */
static int gestes[2][5]; int joueur_arme;                                                      /* 0 arme baissée (promenade), 1 arme levée */
static int clip, clip0; static float temps, temps0, melange, penche; static int accroupi; static V3 vitesse; static float pas_phase, manuel; static V3 pivot; static int pivot_ok; static float d_vue = 5.2f, h_vue = 2, s_vue = .7f, f_vue = 46;

static void choisir_gestes(void) { const int *g = gestes[joueur_arme]; c_debout = g[0]; c_marche = g[1]; c_course = g[2]; c_accroupi = g[3]; c_accroupi_m = g[4]; }
int joueur_charger(void) {
	int r = modele_charger(&patrick, "data/patrick.mkm"); if (r) return r;
	static const char *noms[2][5] = {{"Idle", "Walk", "Run", "CrouchIdle", "CrouchWalk"}, {"debout_arme", "debout_marche", "debout_course", "accroupi_arme", "accroupi_marche"}};
	for (int i = 0; i < 10; i++) gestes[i / 5][i % 5] = modele_clip(&patrick, noms[i / 5][i % 5]);
	choisir_gestes(); clip = clip0 = c_debout;
	return 0;
}
static int clip_essai = -1;
void joueur_geste_essai(const char *nom) { clip_essai = modele_clip(&patrick, nom); }      /* captures automatiques : un seul geste en boucle */
void joueur_poser(float x, float z, float cap) { joueur_pos = (V3){x, terrain_y(x, z), z}; joueur_cap = vue_cap = cap; vitesse = (V3){0, 0, 0}; joueur_vitesse = 0; pivot_ok = 0; }
static int cycle(int c) { for (int a = 0; a < 2; a++) if (c == gestes[a][1] || c == gestes[a][2] || c == gestes[a][4]) return 1; return 0; }
static void jouer(int c) { if (c == clip) return; clip0 = clip; temps0 = temps; melange = 1; temps = cycle(c) && cycle(clip0) ? temps0 / clip_duree(&patrick, clip0) * clip_duree(&patrick, c) : 0; clip = c; }

#define LIMITE 6.0f            /* mètres au-delà du bord du plateau */
static const struct { float dist, haut, cote, tang, fov; } VUES[3] = {{3.3f, 1.72f, .62f, -.10f, 50}, {5.4f, 1.95f, .85f, -.20f, 45}, {13.0f, 2.3f, 1.6f, -.235f, 37}};

void joueur_maj(float dt, u32 t, u32 n, float ax, float ay) {
	/* caméra : L et R (ou croix) tournent la vue */
	float tour = ((t & (PSP_CTRL_RTRIGGER | PSP_CTRL_RIGHT)) ? 1 : 0) - ((t & (PSP_CTRL_LTRIGGER | PSP_CTRL_LEFT)) ? 1 : 0), leve = ((t & PSP_CTRL_UP) ? 1 : 0) - ((t & PSP_CTRL_DOWN) ? 1 : 0);
	static float vt, vl; vt += (tour * 2.1f - vt) * borner(dt * 9, 0, 1); vl += (leve * 1.1f - vl) * borner(dt * 9, 0, 1);
	vue_cap -= vt * dt; vue_tang = borner(vue_tang + vl * dt, -.72f, .42f);
	if (tour || leve) manuel = 1.6f; else manuel -= dt;
	if (n & PSP_CTRL_TRIANGLE) { joueur_vue = (joueur_vue + 1) % 3; vue_tang = VUES[joueur_vue].tang; }
	if (n & PSP_CTRL_CIRCLE) accroupi = !accroupi;
	if (n & PSP_CTRL_SQUARE) { joueur_arme = !joueur_arme; choisir_gestes(); }
	int court = (t & PSP_CTRL_CROSS) != 0; if (court) accroupi = 0;
	/* déplacement voulu */
	float l = sqrtf(ax * ax + ay * ay); if (l > 1) { ax /= l; ay /= l; l = 1; }
	float sx = sinf(vue_cap), cx = cosf(vue_cap), dx = sx * -ay - cx * ax, dz = cx * -ay + sx * ax;     /* avant = (s, c), droite = (-c, s) */
	float vmax = accroupi ? 1.15f : court ? 5.4f : 2.05f; if (l > .02f && !court) vmax *= .55f + .45f * l;
	V3 but = {l > .02f ? dx / l * vmax : 0, 0, l > .02f ? dz / l * vmax : 0};
	float k = borner(dt * (l > .02f ? 5.5f : 8.0f), 0, 1); vitesse.x += (but.x - vitesse.x) * k; vitesse.z += (but.z - vitesse.z) * k;
	/* bord du plateau : on descend un peu dans la pente pour voir la vallée, puis on glisse le long, sans tomber */
	float nx = joueur_pos.x + vitesse.x * dt, nz = joueur_pos.z + vitesse.z * dt, b = terrain_bord(nx, nz);
	if (b > LIMITE) {
		float gx = terrain_bord(nx + .8f, nz) - terrain_bord(nx - .8f, nz), gz = terrain_bord(nx, nz + .8f) - terrain_bord(nx, nz - .8f), g = sqrtf(gx * gx + gz * gz) + 1e-5f; gx /= g; gz /= g;
		float s = vitesse.x * gx + vitesse.z * gz; if (s > 0) { vitesse.x -= gx * s; vitesse.z -= gz * s; }
		nx = joueur_pos.x + vitesse.x * dt - gx * (b - LIMITE) * borner(dt * 4, 0, 1); nz = joueur_pos.z + vitesse.z * dt - gz * (b - LIMITE) * borner(dt * 4, 0, 1);
	}
	joueur_pos.x = nx; joueur_pos.z = nz; float y = terrain_y(nx, nz); joueur_pos.y += (y - joueur_pos.y) * borner(dt * 18, 0, 1);
	joueur_vitesse = sqrtf(vitesse.x * vitesse.x + vitesse.z * vitesse.z);
	/* le corps se tourne vers sa marche */
	float avant = joueur_cap; if (joueur_vitesse > .25f && l > .02f) { float c = atan2f(vitesse.x, vitesse.z), e = fabsf(fmodf(c - joueur_cap + 9 * PI, 2 * PI) - PI); joueur_cap = vers_angle(joueur_cap, c, dt * (2.5f + 5.5f * e)); }
	float tv = borner((joueur_cap - avant) / (dt + 1e-4f), -4, 4) * joueur_vitesse; penche += (borner(-tv * .010f, -.13f, .13f) - penche) * borner(dt * 6, 0, 1);
	/* la caméra revient doucement derrière lui quand on ne la tourne pas */
	if (manuel <= 0 && joueur_vitesse > .6f) { float e = fmodf(joueur_cap - vue_cap, 2 * PI); if (e > PI) e -= 2 * PI; if (e < -PI) e += 2 * PI; vue_cap += sinf(e) * borner(joueur_vitesse / 4, .25f, 1) * .95f * dt; }
	/* animation */
	int bouge = joueur_vitesse > .35f; jouer(clip_essai >= 0 ? clip_essai : accroupi ? (bouge ? c_accroupi_m : c_accroupi) : !bouge ? c_debout : joueur_vitesse > 3.1f ? c_course : c_marche);
	float va = clip == c_marche ? joueur_vitesse / 1.6f : clip == c_course ? joueur_vitesse / 5.0f : clip == c_accroupi_m ? joueur_vitesse / 1.0f : 1; if (va < .55f) va = .55f;
	temps += dt * va; float d = clip_duree(&patrick, clip); while (temps >= d) temps -= d; if (melange > 0) { float d0 = clip_duree(&patrick, clip0); temps0 += dt * va; while (temps0 >= d0) temps0 -= d0; melange -= dt * 3.6f; if (melange < 0) melange = 0; }
	/* pas dans l'herbe : deux par cycle */
	if (bouge) { float ph = temps / d * 2; int a = (int)ph, a0 = (int)pas_phase; if (a != a0) son_jouer(SON_PAS0 + (int)(alea() * 3.99f), clip == c_course ? .55f : accroupi ? .16f : .30f, (a & 1) ? .15f : -.15f); pas_phase = ph; }
}

void joueur_camera(float dt, V3 *pos, float *cap, float *tang, float *fov) {
	float k = borner(dt * 4, 0, 1); d_vue += (VUES[joueur_vue].dist - d_vue) * k; h_vue += (VUES[joueur_vue].haut - (accroupi ? .55f : 0) - h_vue) * k; s_vue += (VUES[joueur_vue].cote - s_vue) * k;
	f_vue += (VUES[joueur_vue].fov + (joueur_vitesse > 3.5f ? 3 : 0) - f_vue) * borner(dt * 2.5f, 0, 1);
	V3 p = {joueur_pos.x, joueur_pos.y, joueur_pos.z}; if (!pivot_ok) { pivot = p; pivot_ok = 1; }
	float q = borner(dt * 9, 0, 1); pivot.x += (p.x - pivot.x) * q; pivot.y += (p.y - pivot.y) * borner(dt * 5, 0, 1); pivot.z += (p.z - pivot.z) * q;
	float sc = sinf(vue_cap), cc = cosf(vue_cap), ct = cosf(vue_tang), st = sinf(vue_tang);
	V3 o = {pivot.x - cc * s_vue - sc * ct * d_vue, pivot.y + h_vue - st * d_vue, pivot.z + sc * s_vue - cc * ct * d_vue};
	/* jamais dans l'herbe : près du bord et dans la pente, l'oeil passe au-dessus des grandes herbes et se penche vers Patrick */
	float sol = terrain_y(o.x, o.z) + 1.15f + .80f * adoucir((terrain_bord(o.x, o.z) + 15) / 9), leve = o.y < sol ? sol - o.y : 0; static float dh; dh += (leve - dh) * borner(dt * 7, 0, 1); if (dh < leve - .35f) dh = leve - .35f;
	o.y += dh; *pos = o; *cap = vue_cap; *tang = vue_tang - atan2f(dh * .50f, d_vue); *fov = f_vue;
}

void joueur_dessiner(void) {
	/* soleil rasant et chaud (selon l'endroit : en plein soleil ou à l'ombre d'une bosse), ciel mauve, léger rebond de l'herbe */
	static float sol = -1; float l = terrain_soleil(joueur_pos.x, joueur_pos.z); if (sol < 0) sol = l; sol += (l - sol) * .06f; float k = .34f + .66f * sol;
	ScePspFVector3 so = {SOLEIL.x, SOLEIL.y + .06f, SOLEIL.z}, ci = {.30f, .90f, .32f}, he = {.80f, -.35f, .30f};
	sceGuEnable(GU_LIGHTING); sceGuEnable(GU_LIGHT0); sceGuEnable(GU_LIGHT1); sceGuEnable(GU_LIGHT2); sceGuDisable(GU_LIGHT3);
	sceGuLight(0, GU_DIRECTIONAL, GU_DIFFUSE, &so); sceGuLightColor(0, GU_DIFFUSE, ABGR(255, (int)(128 * k), (int)(196 * k), (int)(255 * k)));
	sceGuLight(1, GU_DIRECTIONAL, GU_DIFFUSE, &ci); sceGuLightColor(1, GU_DIFFUSE, ABGR(255, 66, 56, 54));
	sceGuLight(2, GU_DIRECTIONAL, GU_DIFFUSE, &he); sceGuLightColor(2, GU_DIFFUSE, ABGR(255, 16, 24, 24));
	sceGuAmbient(ABGR(255, 40, 37, 37)); sceGuColorMaterial(GU_AMBIENT | GU_DIFFUSE);
	sceGuDisable(GU_BLEND); sceGuDisable(GU_ALPHA_TEST); sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(0);
	sceGuEnable(GU_FOG); sceGuFog(14, 330, decor_brume(joueur_pos.x - cam.pos.x, joueur_pos.z - cam.pos.z));
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); ScePspFVector3 p = {joueur_pos.x, joueur_pos.y, joueur_pos.z}; sceGumTranslate(&p); sceGumRotateY(joueur_cap); if (fabsf(penche) > .002f) sceGumRotateZ(penche);
	sceGumUpdateMatrix();   /* perso.c dessine avec sceGuDrawArray : la matrice doit être envoyée avant */
	perso_tex_oublier(); modele_dessiner_melange(&patrick, clip, temps, clip0, temps0, melange * melange * (3 - 2 * melange));
	stat_tris += perso_stat_tris; stat_appels += perso_stat_appels; perso_stat_tris = perso_stat_appels = 0;
	sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_LIGHT0); sceGuDisable(GU_LIGHT1); sceGuDisable(GU_LIGHT2);
}
