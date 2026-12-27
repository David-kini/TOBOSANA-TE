/* Le personnage que l'on fait marcher (Patrick ou un des neuf autres) : déplacement libre, relatif à la caméra ; caméra orbitale adoucie. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <pspctrl.h>
#include "prairie.h"
#include "son.h"

Acteur acteurs[MAX_ACTEURS]; int moi;
V3 joueur_pos; float joueur_cap = PI, joueur_vitesse; int joueur_vue = 0, joueur_arme, joueur_geste = -1; float vue_cap = PI, vue_tang = -.12f;
static int accroupi, pivot_ok; static V3 vitesse, pivot; static float manuel, d_vue = 3.6f, h_vue = 1.75f, s_vue = .62f, f_vue = 49;

static void recopier(void) { Acteur *a = &acteurs[moi]; a->pos = joueur_pos; a->cap = joueur_cap; a->vitesse = joueur_vitesse; }
void joueur_poser(float x, float z, float cap) { joueur_pos = (V3){x, terrain_y(x, z), z}; joueur_cap = vue_cap = cap; vitesse = (V3){0, 0, 0}; joueur_vitesse = 0; pivot_ok = 0; recopier(); }
void joueur_changer(int p) {
	if (p == moi || p < 0 || p >= nb_persos) return;
	Acteur a = acteurs[moi], b = acteurs[p]; acteurs[p] = a; acteurs[p].perso = p; acteurs[moi] = b; acteurs[moi].perso = moi; groupe_echanger(moi, p); moi = p; recopier();
}

#define LIMITE 6.0f            /* mètres au-delà du bord du plateau */
static const struct { float dist, haut, cote, tang, fov; } VUES[4] = {{3.3f, 1.72f, .62f, -.10f, 50}, {5.4f, 1.95f, .85f, -.20f, 45}, {13.0f, 2.3f, 1.6f, -.235f, 37}, {2.15f, 1.60f, .50f, -.05f, 46}};

void joueur_maj(float dt, u32 t, u32 n, float ax, float ay) {
	/* caméra : L et R tournent la vue, haut et bas la penchent (gauche et droite changent de personnage) */
	float tour = ((t & PSP_CTRL_RTRIGGER) ? 1 : 0) - ((t & PSP_CTRL_LTRIGGER) ? 1 : 0), leve = ((t & PSP_CTRL_UP) ? 1 : 0) - ((t & PSP_CTRL_DOWN) ? 1 : 0);
	static float vt, vl; vt += (tour * 2.1f - vt) * borner(dt * 9, 0, 1); vl += (leve * 1.1f - vl) * borner(dt * 9, 0, 1);
	vue_cap -= vt * dt; vue_tang = borner(vue_tang + vl * dt, -.72f, .42f);
	if (tour || leve) manuel = 1.6f; else manuel -= dt;
	if (n & PSP_CTRL_TRIANGLE) { joueur_vue = (joueur_vue + 1) % 4; vue_tang = VUES[joueur_vue].tang; }
	if (n & PSP_CTRL_CIRCLE) accroupi = !accroupi;
	if (n & PSP_CTRL_SQUARE) joueur_arme = !joueur_arme;
	int court = (t & PSP_CTRL_CROSS) != 0; if (court) accroupi = 0;
	/* déplacement voulu */
	float l = sqrtf(ax * ax + ay * ay); if (l > 1) { ax /= l; ay /= l; l = 1; }
	float sx = sinf(vue_cap), cx = cosf(vue_cap), dx = sx * -ay - cx * ax, dz = cx * -ay + sx * ax;     /* avant = (s, c), droite = (-c, s) */
	float vmax = accroupi ? 1.0f : court ? 5.4f : 1.80f; if (l > .02f && !court) vmax *= .55f + .45f * l;
	V3 but = {l > .02f ? dx / l * vmax : 0, 0, l > .02f ? dz / l * vmax : 0};
	float k = borner(dt * (l > .02f ? 5.5f : 8.0f), 0, 1); vitesse.x += (but.x - vitesse.x) * k; vitesse.z += (but.z - vitesse.z) * k;
	/* bord du plateau : on descend un peu dans la pente pour voir la vallée, puis on glisse le long, sans tomber */
	float nx = joueur_pos.x + vitesse.x * dt, nz = joueur_pos.z + vitesse.z * dt, b = terrain_bord(nx, nz);
	if (b > LIMITE) {
		float gx = terrain_bord(nx + .8f, nz) - terrain_bord(nx - .8f, nz), gz = terrain_bord(nx, nz + .8f) - terrain_bord(nx, nz - .8f), g = sqrtf(gx * gx + gz * gz) + 1e-5f; gx /= g; gz /= g;
		float s = vitesse.x * gx + vitesse.z * gz; if (s > 0) { vitesse.x -= gx * s; vitesse.z -= gz * s; }
		nx = joueur_pos.x + vitesse.x * dt - gx * (b - LIMITE) * borner(dt * 4, 0, 1); nz = joueur_pos.z + vitesse.z * dt - gz * (b - LIMITE) * borner(dt * 4, 0, 1);
	}
	groupe_pousser(&nx, &nz);
	joueur_pos.x = nx; joueur_pos.z = nz; float y = terrain_y(nx, nz); joueur_pos.y += (y - joueur_pos.y) * borner(dt * 18, 0, 1);
	joueur_vitesse = sqrtf(vitesse.x * vitesse.x + vitesse.z * vitesse.z); int bouge = joueur_vitesse > .35f; Acteur *a = &acteurs[moi];
	/* le corps se tourne vers sa marche ; à l'arrêt, arme levée, il se tourne vers ce que l'on regarde */
	float avant = joueur_cap;
	if (joueur_vitesse > .25f && l > .02f) { float c = atan2f(vitesse.x, vitesse.z), e = fabsf(fmodf(c - joueur_cap + 9 * PI, 2 * PI) - PI); joueur_cap = vers_angle(joueur_cap, c, dt * (2.5f + 5.5f * e)); }
	else if (joueur_arme && !bouge) { float e = fabsf(fmodf(vue_cap - joueur_cap + 9 * PI, 2 * PI) - PI); joueur_cap = vers_angle(joueur_cap, vue_cap, dt * 5 * borner(e * 2, 0, 1)); }
	float tv = borner((joueur_cap - avant) / (dt + 1e-4f), -4, 4) * joueur_vitesse; a->penche += (borner(-tv * .010f, -.13f, .13f) - a->penche) * borner(dt * 6, 0, 1);
	/* la caméra revient doucement derrière lui quand on ne la tourne pas */
	if (manuel <= 0 && joueur_vitesse > .6f) { float e = fmodf(joueur_cap - vue_cap, 2 * PI); if (e > PI) e -= 2 * PI; if (e < -PI) e += 2 * PI; vue_cap += sinf(e) * borner(joueur_vitesse / 4, .25f, 1) * .95f * dt; }
	/* gestes ; laissé seul un moment, il surveille les alentours */
	static float attente; attente = bouge || tour || leve || n || joueur_arme || accroupi || attente > 9 + geste_duree(G_SURVEILLE) ? 0 : attente + dt;
	recopier();
	acteur_geste(a, joueur_geste >= 0 ? joueur_geste : accroupi ? (bouge ? G_ACC_MARCHE : joueur_arme ? G_GENOU : G_ACCROUPI) : !bouge ? (joueur_arme ? G_VISE : attente > 9 ? G_SURVEILLE : G_CALME) : joueur_vitesse > 3.1f ? G_COURSE : joueur_arme ? G_VISE_MARCHE : G_MARCHE);
	int vise = a->geste == G_VISE || a->geste == G_GENOU || a->geste == G_VISE_MARCHE; a->visee += ((vise ? borner(vue_tang + .16f, -.50f, .45f) : 0) - a->visee) * borner(dt * 7, 0, 1);
	V3 loin = {joueur_pos.x + sinf(vue_cap) * 12, joueur_pos.y + 1.62f + 12 * tanf(borner(vue_tang + .16f, -.4f, .4f)), joueur_pos.z + cosf(vue_cap) * 12}; acteur_regarder(a, dt, !vise && a->geste != G_SURVEILLE && joueur_vitesse < 3, loin);
	if (acteur_animer(a, dt)) { static int d; d = !d; son_jouer(SON_PAS0 + (int)(alea() * 3.99f), a->geste == G_COURSE ? .55f : accroupi ? .16f : .30f, d ? .15f : -.15f); }      /* pas dans l'herbe */
}

void joueur_camera(float dt, V3 *pos, float *cap, float *tang, float *fov) {
	float k = borner(dt * 4, 0, 1); d_vue += (VUES[joueur_vue].dist - d_vue) * k; h_vue += (VUES[joueur_vue].haut - (accroupi ? .55f : 0) - h_vue) * k; s_vue += (VUES[joueur_vue].cote - s_vue) * k;
	f_vue += (VUES[joueur_vue].fov + (joueur_vitesse > 3.5f ? 3 : 0) - f_vue) * borner(dt * 2.5f, 0, 1);
	V3 p = {joueur_pos.x, joueur_pos.y, joueur_pos.z}; if (!pivot_ok) { pivot = p; pivot_ok = 1; }
	float q = borner(dt * 9, 0, 1); pivot.x += (p.x - pivot.x) * q; pivot.y += (p.y - pivot.y) * borner(dt * 5, 0, 1); pivot.z += (p.z - pivot.z) * q;
	float sc = sinf(vue_cap), cc = cosf(vue_cap), ct = cosf(vue_tang), st = sinf(vue_tang);
	V3 o = {pivot.x - cc * s_vue - sc * ct * d_vue, pivot.y + h_vue - st * d_vue, pivot.z + sc * s_vue - cc * ct * d_vue};
	/* jamais dans l'herbe : près du bord et dans la pente, l'oeil passe au-dessus des grandes herbes et se penche vers le personnage */
	float sol = terrain_y(o.x, o.z) + 1.15f + .80f * adoucir((terrain_bord(o.x, o.z) + 15) / 9), leve = o.y < sol ? sol - o.y : 0; static float dh; dh += (leve - dh) * borner(dt * 7, 0, 1); if (dh < leve - .35f) dh = leve - .35f;
	o.y += dh; *pos = o; *cap = vue_cap; *tang = vue_tang - atan2f(dh * .50f, d_vue); *fov = f_vue;
}
