/* Le personnage que l'on fait marcher (Patrick ou un des neuf autres), avec les boutons du jeu : stick pour marcher (à fond : courir), Carré et Rond pour tourner, Triangle et Croix pour regarder haut et bas,
   L pour viser, R pour tirer ou frapper, SELECT pour recharger, croix du bas : debout, accroupi, couché ; croix du haut : arme suivante, ou le menu des armes si on la maintient. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <pspctrl.h>
#include "prairie.h"
#include "son.h"

Acteur acteurs[MAX_ACTEURS]; int moi;
V3 joueur_pos; float joueur_cap = PI, joueur_vitesse, joueur_arme_vue; int joueur_vue = 0, joueur_arme, joueur_geste = -1, joueur_posture; float vue_cap = PI, vue_tang = -.12f;
static int corps, passage, pivot_ok, tient_l, coup_n; static V3 vitesse, pivot, cible, oeil, regard; static float manuel, d_vue = 3.6f, h_vue = 1.75f, s_vue = .62f, f_vue = 49, vise_t, feu_t, feu_cd, tampon, haut_t, course_t, monte, cible_d = 40;      /* corps : posture prise ; passage : 1 il se couche, 2 il se relève ; feu_t : l'arme reste levée après un tir */

static void recopier(void) { Acteur *a = &acteurs[moi]; a->pos = joueur_pos; a->cap = joueur_cap; a->vitesse = joueur_vitesse; }
void joueur_poser(float x, float z, float cap) { joueur_pos = (V3){x, terrain_y(x, z), z}; joueur_cap = vue_cap = cap; vitesse = (V3){0, 0, 0}; joueur_vitesse = 0; pivot_ok = 0; recopier(); }
void joueur_changer(int p) {
	if (p == moi || p < 0 || p >= nb_persos) return;
	Acteur a = acteurs[moi]; acteurs[p] = a; acteurs[p].perso = p; groupe_echanger(moi, p); moi = p; acteur_prendre(&acteurs[p], groupe_arme[p], 1); feu_t = tampon = 0; joueur_arme_vue = 3; recopier();      /* même endroit, même posture, mais avec sa propre arme */
}
void joueur_prendre(int i) { groupe_arme[moi] = i; acteur_prendre(&acteurs[moi], i, 0); feu_t = tampon = 0; joueur_arme_vue = 3; }
int joueur_vise(void) { return armes[acteurs[moi].arme].famille <= F_COURT && (joueur_arme || feu_t > 0) && !passage; }

#define LIMITE 6.0f            /* mètres au-delà du bord du plateau */
static const struct { float dist, haut, cote, tang, fov; } VUES[4] = {{3.3f, 1.72f, .62f, -.10f, 50}, {5.4f, 1.95f, .85f, -.20f, 45}, {13.0f, 2.3f, 1.6f, -.235f, 37}, {2.15f, 1.60f, .50f, -.05f, 46}};
static float ecart(float a) { a = fmodf(a, 2 * PI); return a > PI ? a - 2 * PI : a < -PI ? a + 2 * PI : a; }

/* tirer, frapper, recharger */
static void se_battre(Acteur *a, float dt, u32 t, u32 n, float ec) {
	const Arme *r = &armes[a->arme]; int pret = !a->vide && a->suivante == a->arme && a->change <= 0 && !passage; feu_t -= dt; feu_cd -= dt; tampon = (n & PSP_CTRL_RTRIGGER) ? .30f : tampon - dt;
	if ((n & PSP_CTRL_SELECT) && pret) acteur_recharger(a);
	if (r->famille >= F_MACHETTE) {      /* une lame : trois coups qui s'enchaînent ; couché, il se relève d'abord */
		if (corps == 2) { if (n & PSP_CTRL_RTRIGGER) joueur_posture = 1; return; }
		if (tampon > 0 && pret && (a->coup < 0 || a->coup_t > coup_duree(a->famille, a->coup) * .62f)) { acteur_frapper(a, coup_n); coup_n = (coup_n + 1) % NB_COUPS; feu_t = 1.5f; tampon = 0; }
		if (a->coup < 0 && feu_t < .6f) coup_n = 0; return;
	}
	int veut = r->tir == 1 ? (t & PSP_CTRL_RTRIGGER) != 0 : tampon > 0; if (!veut || !pret) return;
	if (a->recharge_t > 0) { if (r->tir == 2 && balles[a->arme] > 0 && (n & PSP_CTRL_RTRIGGER)) a->recharge_t = 0; return; }
	feu_t = fmaxf(feu_t, 1.1f); if (balles[a->arme] <= 0) { if (n & PSP_CTRL_RTRIGGER) son_jouer(SON_VIDE, .6f, 0); tampon = 0; acteur_recharger(a); return; }
	int leve = (a->geste == G_VISE || a->geste == G_VISE_MARCHE || a->geste == G_GENOU || a->geste == G_COUCHE) && a->melange < .30f && fabsf(ec) < .22f && (r->famille != F_LONG || a->epaule > .55f);
	if (!leve || feu_cd > 0 || a->glisse_t > 0) return;
	tir_feu(a, cible, 1); balles[a->arme]--; feu_cd = 1 / r->cadence; tampon = 0; monte += .0075f * r->monte * (corps == 2 ? .55f : corps ? .8f : 1); vue_cap += (alea() - .5f) * .006f * r->monte;
	if (!balles[a->arme]) feu_cd = .35f;
}

void joueur_maj(float dt, u32 t, u32 n, float ax, float ay) {
	Acteur *a = &acteurs[moi]; const Arme *r = &armes[a->arme]; int lame = r->famille >= F_MACHETTE, lunette = (a->arme == A_SVD || a->arme == A_VSS) && joueur_arme; joueur_arme_vue -= dt;
	/* caméra : Carré et Rond tournent la vue, Triangle et Croix la lèvent et la baissent ; plus lente en visant */
	float tour = ((t & PSP_CTRL_CIRCLE) ? 1 : 0) - ((t & PSP_CTRL_SQUARE) ? 1 : 0), leve = ((t & PSP_CTRL_TRIANGLE) ? 1 : 0) - ((t & PSP_CTRL_CROSS) ? 1 : 0), lent = lunette ? .30f : joueur_arme && !lame ? .55f : 1;
	static float vt, vl; vt += (tour * 2.3f * lent - vt) * borner(dt * 10, 0, 1); vl += (leve * 1.2f * lent - vl) * borner(dt * 10, 0, 1);
	vue_cap -= vt * dt; vue_tang = borner(vue_tang + vl * dt, -.72f, .42f); monte -= monte * borner(dt * 7, 0, 1);
	if (tour || leve) manuel = 1.6f; else manuel -= dt;
	/* L : viser tant qu'on appuie ; un appui bref garde la visée */
	if (n & PSP_CTRL_LTRIGGER) { joueur_arme = !joueur_arme; tient_l = joueur_arme; vise_t = 0; } else if (tient_l) { vise_t += dt; if (!(t & PSP_CTRL_LTRIGGER)) { tient_l = 0; if (vise_t > .28f) joueur_arme = 0; } }
	/* croix du bas : debout, accroupi, couché, debout ; croix du haut : arme suivante, menu si on la maintient */
	if ((n & PSP_CTRL_DOWN) && !passage) joueur_posture = (joueur_posture + 1) % 3;
	if (t & PSP_CTRL_UP) { haut_t += dt; if (haut_t > .36f && haut_t < 9) { haut_t = 10; menu_armes_ouvrir(a->suivante); } } else { if (haut_t > 0 && haut_t < 9) joueur_prendre((a->suivante + 1) % NB_ARMES); haut_t = 0; }
	if (!passage && corps != joueur_posture) {
		if (joueur_posture == 2) { passage = 1; acteur_changer(a, a->famille, G_SE_COUCHER, corps == 1 ? .40f : 0); } else if (corps == 2) { passage = 2; acteur_changer(a, a->famille, G_SE_LEVER, 0); } else corps = joueur_posture;
	} else if (passage == 1 && a->geste == G_SE_COUCHER && acteur_fini(a)) { passage = 0; corps = 2; }
	else if (passage == 2 && a->geste == G_SE_LEVER && (acteur_fini(a) || (joueur_posture == 1 && a->temps > .84f))) { passage = 0; corps = joueur_posture; }
	/* déplacement voulu */
	float l = sqrtf(ax * ax + ay * ay); if (l > 1) { ax /= l; ay /= l; l = 1; }
	int tire = (t & PSP_CTRL_RTRIGGER) && !lame, vise = (joueur_arme || feu_t > 0) && !passage; course_t = l > .93f && !corps && !passage && !(vise && !lame) ? course_t + dt : 0; int court = course_t > .45f && !(lame && joueur_arme);
	float sx = sinf(vue_cap), cx = cosf(vue_cap), dx = sx * -ay - cx * ax, dz = cx * -ay + sx * ax;     /* avant = (s, c), droite = (-c, s) */
	float vmax = passage ? 0 : corps == 2 ? (tire ? 0 : .42f) : corps == 1 ? (tire || (feu_t > .7f && !lame) ? 0 : 1.0f) : court ? 5.4f : vise && !lame ? 1.35f : 1.80f; if (l > .02f && !court) vmax *= .55f + .45f * l;
	V3 but = {l > .02f ? dx / l * vmax : 0, 0, l > .02f ? dz / l * vmax : 0};
	if (corps == 2 && vmax > 0 && l > .02f) { float v = vmax * fmaxf(0, cosf(ecart(atan2f(dx, dz) - joueur_cap))); but = (V3){sinf(joueur_cap) * v, 0, cosf(joueur_cap) * v}; }      /* il rampe dans le sens du corps */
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
	joueur_vitesse = sqrtf(vitesse.x * vitesse.x + vitesse.z * vitesse.z); int bouge = joueur_vitesse > (corps == 2 ? .12f : .35f);
	/* ce que l'on vise : le point du sol au milieu de l'image */
	float s0 = d_vue + 1; V3 av = regard, o = {oeil.x + av.x * s0, oeil.y + av.y * s0, oeil.z + av.z * s0}; float cd = s0 + borner(tirs_rayon(o, av), 1.5f, 160); cible_d += (cd - cible_d) * borner(dt * 12, 0, 1);
	cible = (V3){oeil.x + av.x * cible_d, oeil.y + av.y * cible_d, oeil.z + av.z * cible_d}; float hx = cible.x - joueur_pos.x, hz = cible.z - joueur_pos.z, hh = joueur_pos.y + (corps == 2 ? .30f : corps ? 1.02f : 1.46f), hd = fmaxf(sqrtf(hx * hx + hz * hz), 1.5f), vers = lame ? vue_cap : atan2f(hx, hz);
	/* le corps se tourne vers sa marche ; en visant, le buste reste vers la cible et les jambes vont où il marche, en reculant s'il le faut */
	float avant = joueur_cap, sens = 1, tors = 0; int feu = vise && !lame;
	if (corps == 2) { if (l > .02f && !tire && !passage) joueur_cap = vers_angle(joueur_cap, atan2f(dx, dz), dt * 1.5f); else if (feu) joueur_cap = vers_angle(joueur_cap, vers, dt * 1.7f * borner(fabsf(ecart(vers - joueur_cap)) * 4, .1f, 1)); if (feu) tors = borner(ecart(vers - joueur_cap), -.38f, .38f); }
	else if (feu && (!court || !bouge)) {
		float c = vers; if (bouge) { float m = atan2f(vitesse.x, vitesse.z), e = ecart(m - vers); if (fabsf(e) > 1.85f) { sens = -1; e = ecart(m + PI - vers); } c = vers + borner(e, -1.1f, 1.1f); }
		float e = fabsf(ecart(c - joueur_cap)); joueur_cap = vers_angle(joueur_cap, c, dt * (bouge ? 7 : 6.5f * borner(e * 2.5f, 0, 1))); tors = borner(ecart(vers - joueur_cap), -1.25f, 1.25f);
	} else if (joueur_vitesse > .25f && l > .02f) { float c = atan2f(vitesse.x, vitesse.z), e = fabsf(ecart(c - joueur_cap)); joueur_cap = vers_angle(joueur_cap, c, dt * (2.5f + 5.5f * e)); }
	else if (vise && !bouge) { float e = fabsf(ecart(vue_cap - joueur_cap)); joueur_cap = vers_angle(joueur_cap, vue_cap, dt * 5 * borner(e * 2, 0, 1)); }
	float tv = borner((joueur_cap - avant) / (dt + 1e-4f), -4, 4) * joueur_vitesse; a->penche += ((feu ? 0 : borner(-tv * .010f, -.13f, .13f)) - a->penche) * borner(dt * 6, 0, 1); a->torsion += (tors - a->torsion) * borner(dt * 14, 0, 1);
	/* la caméra revient doucement derrière lui quand on ne la tourne pas */
	if (manuel <= 0 && joueur_vitesse > .6f && !feu) { float e = ecart(joueur_cap - vue_cap); vue_cap += sinf(e) * borner(joueur_vitesse / 4, .25f, 1) * .95f * dt; }
	/* couché, le corps suit la pente */
	if (corps == 2 || passage) { float s = sinf(joueur_cap), c = cosf(joueur_cap), pa = atanf((terrain_y(nx + s * .8f, nz + c * .8f) - terrain_y(nx - s * .8f, nz - c * .8f)) / 1.6f), pc = atanf((terrain_y(nx + c * .35f, nz - s * .35f) - terrain_y(nx - c * .35f, nz + s * .35f)) / .7f), q = borner(dt * 7, 0, 1); a->pente_av += (pa - a->pente_av) * q; a->pente_cote += (pc - a->pente_cote) * q; }
	/* gestes ; laissé seul un moment, il surveille les alentours */
	static float attente; attente = bouge || tour || leve || n || vise || corps || passage || a->change > 0 || attente > 9 + geste_duree(G_SURVEILLE) ? 0 : attente + dt;
	recopier(); a->vitesse = joueur_vitesse * sens;
	if (!passage) acteur_geste(a, joueur_geste >= 0 ? joueur_geste : corps == 2 ? (bouge ? G_RAMPE : G_COUCHE) : corps ? (bouge ? G_ACC_MARCHE : vise ? G_GENOU : G_ACCROUPI) : bouge ? (joueur_vitesse > 3.1f ? G_COURSE : vise ? G_VISE_MARCHE : G_MARCHE) : vise ? G_VISE : attente > 9 ? G_SURVEILLE : G_CALME);
	float tang = atan2f(cible.y - hh, hd); a->visee += ((feu ? borner(tang, -.55f, .50f) : 0) - a->visee) * borner(dt * 12, 0, 1);
	V3 loin = {joueur_pos.x + sinf(vue_cap) * 12, joueur_pos.y + 1.62f + 12 * tanf(borner(vue_tang + .16f, -.4f, .4f)), joueur_pos.z + cosf(vue_cap) * 12}; acteur_regarder(a, dt, !vise && !passage && a->geste != G_SURVEILLE && joueur_vitesse < 3, loin);
	se_battre(a, dt, t, n, ecart(vers - joueur_cap - a->torsion)); acteur_armes_maj(a, dt);
	if (acteur_animer(a, dt)) { static int d; d = !d; son_jouer(SON_PAS0 + (int)(alea() * 3.99f), a->geste == G_COURSE ? .55f : corps ? .16f : .30f, d ? .15f : -.15f); }      /* pas dans l'herbe */
	{ static float froisse; froisse = a->geste == G_RAMPE || passage ? froisse + dt : .4f; if (froisse > .62f) { froisse = 0; son_jouer(SON_PAS0 + (int)(alea() * 3.99f), .20f, 0); } }      /* l'herbe froissée sous le corps */
	if (a->coup >= 0) tir_lame(a);
}

void joueur_camera(float dt, V3 *pos, float *cap, float *tang, float *fov) {
	const Acteur *a = &acteurs[moi]; int v = joueur_arme && armes[a->arme].famille <= F_COURT && !passage, lunette = a->arme == A_SVD || a->arme == A_VSS; float k = borner(dt * (v ? 7 : 4), 0, 1), bas = joueur_posture == 2 ? .62f : joueur_posture ? .42f : 0;
	d_vue += ((v ? (joueur_posture == 2 ? 3.3f : 2.15f) : VUES[joueur_vue].dist) - d_vue) * k; h_vue += ((v ? 1.68f : VUES[joueur_vue].haut) - bas - h_vue) * k; s_vue += ((v ? .56f : VUES[joueur_vue].cote) - s_vue) * k;
	f_vue += ((v ? (lunette ? 21 : joueur_posture == 2 ? 46 : 40) : VUES[joueur_vue].fov + (joueur_vitesse > 3.5f ? 3 : 0)) - f_vue) * borner(dt * (v ? 7 : 3), 0, 1);
	V3 p = {joueur_pos.x, joueur_pos.y, joueur_pos.z}; if (!pivot_ok) { pivot = p; pivot_ok = 1; }
	float q = borner(dt * 9, 0, 1); pivot.x += (p.x - pivot.x) * q; pivot.y += (p.y - pivot.y) * borner(dt * 5, 0, 1); pivot.z += (p.z - pivot.z) * q;
	float ta = vue_tang + monte, sc = sinf(vue_cap), cc = cosf(vue_cap), ct = cosf(ta), st = sinf(ta);
	V3 o = {pivot.x - cc * s_vue - sc * ct * d_vue, pivot.y + h_vue - st * d_vue, pivot.z + sc * s_vue - cc * ct * d_vue};
	/* jamais dans l'herbe : près du bord et dans la pente, l'oeil passe au-dessus des grandes herbes et se penche vers le personnage */
	float sol = terrain_y(o.x, o.z) + 1.15f + .80f * adoucir((terrain_bord(o.x, o.z) + 15) / 9), leve = o.y < sol ? sol - o.y : 0; static float dh; dh += (leve - dh) * borner(dt * 7, 0, 1); if (dh < leve - .35f) dh = leve - .35f;
	float s = tirs_secousse * .010f; o.y += dh; *pos = o; *cap = vue_cap + s * (alea() - .5f); *tang = ta - (v ? 0 : atan2f(dh * .50f, d_vue)) + s * (alea() - .5f); *fov = f_vue; oeil = o; regard = (V3){sinf(vue_cap) * cosf(*tang), sinf(*tang), cosf(vue_cap) * cosf(*tang)};
}
