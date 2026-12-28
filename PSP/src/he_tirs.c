/* Les tirs et les coups de lame de Patrick, repris de la prairie d'essai (prairie/src/tirs.c) : flammes, lueur, fumée, traçantes, douilles, impacts au sol, brins coupés, sillage.
   Ce qui change ici : le jeu calcule lui-même ce que la balle touche (tir_patrick) et donne le point d'arrivée ; l'herbe ne vole que sur la prairie, ailleurs c'est de la terre ; la lame prévient quand elle arrive. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <pspkernel.h>
#include "he_moteur.h"

typedef struct { float u, v; u32 c; float x, y, z; } SommetE;
typedef struct { u32 c; float x, y, z; } SommetC;
#define TYPE_E (GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D)
#define TYPE_C (GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D)
typedef struct { V3 p, d; float age, taille, tourne; u8 image; } Flamme;
typedef struct { V3 p, v; float t, dt, a, age, vie; u32 c; u8 image, mir; } Nuage;
typedef struct { V3 p, v, ax, tour; float age, l, r; u8 sorte, pose; } Etui;
typedef struct { V3 p, d; float s, fin; } Trait;
typedef struct { V3 p, v, ax, tour; float age, vie, l, r; u32 c; } Brin;
typedef struct { V3 p; float t, k, dist; } Impact;
typedef struct { V3 a, b; float age, k; } Lame;
#define NB_F 4
#define NB_N 44
#define NB_ET 30
#define NB_T 8
#define NB_B 90
#define NB_I 24
#define NB_L 14
static Flamme fl[NB_F]; static Nuage nu[NB_N]; static Etui et[NB_ET]; static Trait tr[NB_T]; static Brin br[NB_B]; static Impact im[NB_I]; static Lame la[NB_L];
static int i_fl, i_nu, i_et, i_tr, i_br, i_im, nb_la, pret; static Tex tex, fx[3];      /* fx : halo, fumée, lueur douce (data/prairie_effets.bin, dans le même ordre que prairie/src/effets.c) */
#define effets_tex(k) (&fx[k])
static float pas = 1 / 60.0f; float tirs_secousse;

int tirs_charger(const char *chemin, const char *effets) {
	FILE *f = fopen(chemin, "rb"); if (!f) return -1; int r = tex_lire(f, &tex, 0); fclose(f); if (r) return -2;
	f = fopen(effets, "rb"); if (!f) return -1; for (int k = 0; k < 3 && !r; k++) r = tex_lire(f, &fx[k], 0); fclose(f); sceKernelDcacheWritebackAll(); pret = !r; return r ? -2 : 0;
}
void tirs_vider(void) { memset(fl, 0, sizeof fl); memset(nu, 0, sizeof nu); memset(et, 0, sizeof et); memset(tr, 0, sizeof tr); memset(br, 0, sizeof br); memset(im, 0, sizeof im); nb_la = 0; tirs_secousse = 0; }

/* ---- petits calculs ---- */
static V3 plus(V3 a, V3 b, float k) { return (V3){a.x + b.x * k, a.y + b.y * k, a.z + b.z * k}; }
static float scal(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V3 croix(V3 a, V3 b) { return (V3){a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static V3 norme(V3 a) { float l = 1 / sqrtf(scal(a, a) + 1e-12f); return (V3){a.x * l, a.y * l, a.z * l}; }
static float hasard(void) { return alea() * 2 - 1; }
static V3 autour(void) { return norme((V3){hasard(), hasard(), hasard() + .01f}); }
/* distance où une droite touche le sol (300 m au plus) */
float tirs_rayon(V3 p, V3 d) {
	float s = 0, e = .6f; for (int i = 0; i < 90 && s < 300; i++) { s += e; V3 q = plus(p, d, s); if (q.y < terrain_y(q.x, q.z)) { float a = s - e, b = s; for (int k = 0; k < 7; k++) { float m = (a + b) / 2; q = plus(p, d, m); if (q.y < terrain_y(q.x, q.z)) b = m; else a = m; } return b; } e = .6f + s * .045f; }
	return 300;
}

/* ---- naissances ---- */
static void nuage(V3 p, V3 v, float t, float dt, float a, float vie, u32 c) { nu[i_nu] = (Nuage){p, v, t, dt, a, 0, vie * (.8f + .4f * alea()), c, (u8)(alea() * 3.99f), alea() < .5f}; i_nu = (i_nu + 1) % NB_N; }
static void brin(V3 p, V3 v, float l, float r, float vie, u32 c) { br[i_br] = (Brin){p, v, autour(), autour(), 0, vie * (.7f + .6f * alea()), l, r, c}; i_br = (i_br + 1) % NB_B; }
static const u32 VERTS[5] = {0x46829a, 0x3a7088, 0x5a96b0, 0x34647a, 0x68a4bc};      /* herbe dorée du soir */
static const u32 TERRES[3] = {0x2c4058, 0x38506c, 0x24344a};
static void impact(const Impact *i) {
	float k = i->k; V3 h = {0, 1, 0}; for (int j = 0; j < 3; j++) nuage(plus(i->p, h, .04f + .10f * j), (V3){hasard() * .35f, (.75f + .8f * j) * k, hasard() * .35f}, .07f + .05f * j * k, .75f * k, .40f, .75f, 0x66809c);
	int n = 4 + (int)(4 * k); for (int j = 0; j < n; j++) { int motte = (j & 1) || !pr_active; brin(plus(i->p, h, .05f), (V3){hasard() * 1.5f, 1.4f + 2.6f * alea() * k, hasard() * 1.5f}, motte ? .014f + .02f * alea() : .07f + .10f * alea(), motte ? .011f : .0045f, .8f, motte ? TERRES[j % 3] : VERTS[j % 5]); }
	float pan = ((i->p.x - cam.pos.x) * cam.dr.x + (i->p.z - cam.pos.z) * cam.dr.z) / (i->dist + 1); if (i->dist < 70) son_jouer(SON_IMPACT, .34f * k * (1 - i->dist / 75), borner(pan, -.8f, .8f));
}
static void douille(const Acteur *a, V3 p, V3 dr, V3 av, int sorte) {
	static const float L[4] = {0, .021f, .028f, .034f}, R[4] = {0, .0052f, .0062f, .0105f}; V3 v = {a->vitesse * sinf(a->cap), 0, a->vitesse * cosf(a->cap)}; float k = 1.7f + .9f * alea();
	v = plus(plus(plus(v, dr, k), av, -.35f + .4f * hasard()), (V3){0, 1, 0}, 1.25f + .8f * alea()); et[i_et] = (Etui){p, v, av, plus(autour(), dr, .5f), 0, L[sorte], R[sorte], sorte, 0}; i_et = (i_et + 1) % NB_ET;
}
/* repère de l'arme dans la prairie : bouche du canon, sens du tir, sortie des douilles, droite */
static void reperes(const Acteur *a, V3 *bouche, V3 *canon, V3 *sortie, V3 *dr) {
	const Arme *r = &armes[a->arme]; V3 l[4] = {r->bout, {r->bout.x, r->bout.y + .2f, r->bout.z}, r->milieu, {r->milieu.x + .2f, r->milieu.y, r->milieu.z + .06f}}, p[4]; acteur_arme(a, l, p, 4); *bouche = p[0]; *canon = norme(plus(p[1], p[0], -1)); *sortie = p[2]; *dr = norme(plus(p[3], p[2], -1));
}
V3 tir_bouche(const Acteur *a, V3 *canon) { V3 p, c, s, dr; reperes(a, &p, &c, &s, &dr); if (canon) *canon = c; return p; }
void tir_feu(Acteur *a, V3 fin, int sol) {
	const Arme *r = &armes[a->arme]; V3 p, c, s, dr; reperes(a, &p, &c, &s, &dr); V3 d = plus(fin, p, -1); float L0 = sqrtf(scal(d, d)); d = norme(d); const int joueur = 1;
	static int compte; compte++; float ec = r->ecart;
	int n = r->tir == 2 ? 8 : 1; V3 u = norme(croix(d, (V3){0, 1, 0})), w = croix(u, d);
	for (int i = 0; i < n; i++) {
		float an = alea() * 2 * PI, q = n > 1 ? ec * sqrtf(alea()) : 0; V3 e = norme(plus(plus(d, u, cosf(an) * q), w, sinf(an) * q)); float L = n > 1 && sol ? fminf(tirs_rayon(p, e), L0 * 1.3f) : L0;
		if (sol && L < 280) { im[i_im] = (Impact){plus(p, e, L), .015f + L / 480, r->impact * (n > 1 ? .55f : 1), L}; i_im = (i_im + 1) % NB_I; }
		if (n == 1 && r->tir == 1 && r->flamme > 0 && compte % 4 == 0 && L > 18) { tr[i_tr] = (Trait){p, e, 1.5f, L}; i_tr = (i_tr + 1) % NB_T; }
	}
	if (r->flamme > 0) { fl[i_fl] = (Flamme){p, c, 0, r->flamme * (.85f + .3f * alea()), alea() * 6.28f, (u8)(alea() * 1.99f)}; i_fl = (i_fl + 1) % NB_F; }
	int f = r->fumee > 1.4f ? 3 : 2; for (int i = 0; i < f; i++) nuage(plus(p, c, .05f + .08f * i), plus((V3){hasard() * .12f, .20f + .15f * alea(), hasard() * .12f}, c, (1.5f - .4f * i) * r->fumee), .040f + .02f * i, .46f * r->fumee, .26f, .75f, 0xb0a8b0);
	if (r->tir != 2) douille(a, s, dr, c, r->douille);
	/* recul : l'arme recule dans l'épaule, le canon se relève */
	float k = joueur ? 1 : .8f, app = a->geste == G_COUCHE ? .55f : a->geste == G_GENOU ? .8f : 1; a->recul_v += 26 * r->recul * k; a->recul_av += .95f * r->monte * k * app * (.8f + .4f * alea()); a->eclair = r->flamme > 0 ? fminf(r->flamme, 1.3f) : 0; if (r->tir == 2) a->glisse_t = .001f;
	if (joueur) { tirs_secousse = fmaxf(tirs_secousse, .30f * r->recul * app); son_jouer(r->son, r->volume, .06f); }
}
/* la pompe jette la cartouche vide (src/armes.c) */
void tir_douille(const Acteur *a) { V3 p, c, s, dr; reperes(a, &p, &c, &s, &dr); douille(a, s, dr, c, armes[a->arme].douille); }

/* un coup de lame, image par image : sillage, sifflement, herbe tranchée ; rend 1 au moment où la lame arrive */
int tir_lame(const Acteur *a) {
	static const Acteur *qui; static V3 av[3]; static float t0; static int siffle, coupe; const Arme *r = &armes[a->arme]; V3 l[3] = {r->fil, r->milieu, r->bout}, p[3]; acteur_arme(a, l, p, 3);
	int arrive = 0, debut = qui != a || a->coup_t < t0 || a->coup_t > t0 + .12f; t0 = a->coup_t; qui = a; if (debut) { siffle = coupe = 0; nb_la = 0; memcpy(av, p, sizeof av); return 0; }
	V3 m = plus(p[2], av[2], -1); float v = sqrtf(scal(m, m)) / (pas + 1e-4f), k = borner((v - 3.0f) / 5.0f, 0, 1);
	if (k > 0 || nb_la) { if (nb_la == NB_L) { memmove(la, la + 1, (NB_L - 1) * sizeof(Lame)); nb_la--; } la[nb_la++] = (Lame){p[0], p[2], 0, k}; }
	if (!siffle && v > 5.0f) { siffle = arrive = 1; son_jouer(SON_SWISH, r->famille == F_MACHETTE ? .60f : .36f, .1f); }
	if (v > 3.2f) for (int i = 0; i < 8; i++) {      /* quatre points de la lame, à cette image et à mi-chemin de la précédente */
		int z = i & 3; V3 q = z < 3 ? p[z] : plus(p[1], plus(p[2], p[1], -1), .5f), w = z < 3 ? av[z] : plus(av[1], plus(av[2], av[1], -1), .5f); if (i > 3) q = plus(q, plus(w, q, -1), .5f); int n = herbe_couper(q, r->famille == F_MACHETTE ? .30f : .20f); if (!n) continue;
		V3 e = plus((V3){0, .7f, 0}, m, .16f / (pas + 1e-4f)); for (int j = 0; j < n + 2 && j < 6; j++) brin(plus(q, autour(), .12f), plus(e, autour(), .9f), .10f + .17f * alea(), .004f + .003f * alea(), 1.5f, VERTS[(int)(alea() * 4.99f)]);
		if (!coupe) { coupe = 1; son_jouer(SONP_COUPE, .55f, .1f); }
	}
	memcpy(av, p, sizeof av); return arrive;
}

void tirs_maj(float dt, float t) {
	pas = dt; tirs_secousse *= 1 - borner(dt * 11, 0, 1); if (tirs_secousse < .004f) tirs_secousse = 0;
	for (int i = 0; i < NB_F; i++) if (fl[i].taille > 0) { fl[i].age += dt; if (fl[i].age > .042f) fl[i].taille = 0; }
	for (int i = 0; i < NB_N; i++) if (nu[i].vie > 0) { Nuage *n = &nu[i]; V3 w = herbe_vent(n->p.x, n->p.z, t); n->age += dt; float f = 1 - borner(dt * 2.6f, 0, 1); n->v.x *= f; n->v.y *= f; n->v.z *= f; n->p = plus(plus(n->p, n->v, dt), w, .55f * dt); n->t += n->dt * dt; if (n->age > n->vie) n->vie = 0; }
	for (int i = 0; i < NB_ET; i++) if (et[i].sorte) {
		Etui *e = &et[i]; e->age += dt; if (e->age > 7) { e->sorte = 0; continue; } if (e->pose) continue;
		e->v.y -= 9.81f * dt; e->p = plus(e->p, e->v, dt); e->ax = norme(plus(e->ax, croix(e->tour, e->ax), 19 * dt)); float s = terrain_y(e->p.x, e->p.z) + e->r;
		if (e->p.y < s) { e->p.y = s; if (e->v.y > -1.1f) { e->pose = 1; e->ax.y = 0; e->ax = norme(e->ax); } e->v.y *= -.32f; e->v.x *= .5f; e->v.z *= .5f; }
	}
	for (int i = 0; i < NB_T; i++) if (tr[i].fin > 0) { tr[i].s += 310 * dt; if (tr[i].s > tr[i].fin) tr[i].fin = 0; }
	for (int i = 0; i < NB_B; i++) if (br[i].vie > 0) {
		Brin *b = &br[i]; b->age += dt; if (b->age > b->vie) { b->vie = 0; continue; } V3 w = herbe_vent(b->p.x, b->p.z, t); float f = borner(dt * (b->l > .05f ? 3.0f : .8f), 0, 1); b->v.x += (w.x * .8f - b->v.x) * f; b->v.y += (0 - b->v.y) * f - (b->l > .05f ? 3.4f : 9.0f) * dt; b->v.z += (w.z * .8f - b->v.z) * f; b->p = plus(b->p, b->v, dt);
		b->ax = norme(plus(b->ax, croix(b->tour, b->ax), 7 * dt)); if (b->p.y < terrain_y(b->p.x, b->p.z)) b->vie = 0;
	}
	for (int i = 0; i < NB_I; i++) if (im[i].t > 0) { im[i].t -= dt; if (im[i].t <= 0) impact(&im[i]); }
	int k = 0; for (int i = 0; i < nb_la; i++) { la[i].age += dt; if (la[i].age < .10f) la[k++] = la[i]; } nb_la = k;
}

/* ---- dessin ---- */
static SommetE *plaque(SommetE *s, V3 p, V3 a, V3 b, float u0, float v0, float u1, float v1, u32 c) {
	SommetE A = {u0, v1, c, p.x - a.x - b.x, p.y - a.y - b.y, p.z - a.z - b.z}, B = {u1, v1, c, p.x + a.x - b.x, p.y + a.y - b.y, p.z + a.z - b.z}, C = {u1, v0, c, p.x + a.x + b.x, p.y + a.y + b.y, p.z + a.z + b.z}, D = {u0, v0, c, p.x - a.x + b.x, p.y - a.y + b.y, p.z - a.z + b.z};
	s[0] = A; s[1] = B; s[2] = C; s[3] = A; s[4] = C; s[5] = D; return s + 6;
}
static V3 fois(V3 a, float k) { return (V3){a.x * k, a.y * k, a.z * k}; }
static u32 gris(float r, float g, float b, float k) { return ABGR(255, (int)(255 * borner(b * k, 0, 1)), (int)(255 * borner(g * k, 0, 1)), (int)(255 * borner(r * k, 0, 1))); }
/* taille d'un point de l'image à cette distance, en mètres */
static float point(V3 p) { V3 d = plus(p, cam.pos, -1); return fmaxf(scal(d, cam.av), .3f) * cam.tv / 136; }

/* place de la base (0) ou de la pointe (1) de la lame entre deux images */
static V3 courbe(int i, float u, int pointe) {
	V3 p[4]; for (int k = 0; k < 4; k++) { int j = i + k - 1; j = j < 0 ? 0 : j >= nb_la ? nb_la - 1 : j; p[k] = pointe ? la[j].b : la[j].a; }
	float a = u * u, b = a * u, q[4] = {-.5f * b + a - .5f * u, 1.5f * b - 2.5f * a + 1, -1.5f * b + 2 * a + .5f * u, .5f * b - .5f * a}; V3 r = {0, 0, 0}; for (int k = 0; k < 4; k++) r = plus(r, p[k], q[k]); return r;
}
void tirs_dessiner(void) {
	int a = 0; for (int i = 0; i < NB_F; i++) a |= fl[i].taille > 0; for (int i = 0; i < NB_N; i++) a |= nu[i].vie > 0; for (int i = 0; i < NB_ET; i++) a |= et[i].sorte; for (int i = 0; i < NB_T; i++) a |= tr[i].fin > 0; for (int i = 0; i < NB_B; i++) a |= br[i].vie > 0; if (!a && !nb_la) return;
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_DEPTH_TEST); sceGuDisable(GU_FOG); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_TEXTURE_2D); sceGuDisable(GU_BLEND); sceGuDepthMask(0);
	/* douilles : laiton, ou carton rouge à culot de laiton ; brins d'herbe et mottes */
	SommetC *v = sceGuGetMemory((NB_ET * 12 + NB_B * 3) * sizeof(SommetC)), *s = v;
	for (int i = 0; i < NB_ET; i++) {
		const Etui *e = &et[i]; if (!e->sorte || !cam_voit(e->p.x, e->p.y, e->p.z, .1f)) continue; V3 o = plus(e->p, cam.pos, -1); float px = point(e->p); if (px > .016f) continue; V3 c = norme(croix(e->ax, o)); float r = fmaxf(e->r, px * .62f), l = fmaxf(e->l, px * 1.1f), ec = .55f + .45f * borner(.5f - .5f * (c.x * SOLEIL.x + c.y * SOLEIL.y + c.z * SOLEIL.z) + .3f * e->ax.y, 0, 1);
		u32 hv = 0xff000000 | (gris(1.0f, .78f, .42f, ec) & 0xffffff), bv = 0xff000000 | (gris(.52f, .34f, .16f, ec) & 0xffffff), h2 = gris(.78f, .16f, .10f, ec), b2 = gris(.34f, .06f, .05f, ec);
		for (int q = 0; q < (e->sorte == 3 ? 2 : 1); q++) { float d0 = e->sorte == 3 ? (q ? -.35f : -1) : -1, d1 = e->sorte == 3 ? (q ? 1 : -.35f) : 1; u32 h = q ? h2 : hv, b = q ? b2 : bv; V3 p0 = plus(e->p, e->ax, l * d0), p1 = plus(e->p, e->ax, l * d1), A = plus(p0, c, r), B = plus(p1, c, r), C = plus(p0, c, -r), D = plus(p1, c, -r); SommetC w[4] = {{h, A.x, A.y, A.z}, {h, B.x, B.y, B.z}, {b, C.x, C.y, C.z}, {b, D.x, D.y, D.z}}; s[0] = w[0]; s[1] = w[1]; s[2] = w[2]; s[3] = w[1]; s[4] = w[3]; s[5] = w[2]; s += 6; }
	}
	for (int i = 0; i < NB_B; i++) {
		const Brin *b = &br[i]; if (b->vie <= 0 || !cam_voit(b->p.x, b->p.y, b->p.z, .2f)) continue; float px = point(b->p), r = fmaxf(b->r, px * .55f), l = b->l * borner((b->vie - b->age) * 5, 0, 1) + px * .6f; if (px > .05f) continue; V3 c = norme(croix(b->ax, plus(b->p, cam.pos, -1))), A = plus(b->p, b->ax, -l * .5f), B = plus(b->p, b->ax, l * .5f), C = plus(b->p, c, r); u32 k = 0xff000000 | b->c, f = meler(k, 0xff000000, .35f);
		s[0] = (SommetC){k, A.x, A.y, A.z}; s[1] = (SommetC){f, B.x, B.y, B.z}; s[2] = (SommetC){k, C.x, C.y, C.z}; s += 3;
	}
	if (s != v) dessin(GU_TRIANGLES, TYPE_C, s - v, 0, v);
	sceGuEnable(GU_BLEND); sceGuDepthMask(1);
	/* sillage de la lame : un voile clair entre la base et la pointe */
	if (nb_la > 1) {
		v = s = sceGuGetMemory((nb_la * 5 + 1) * 2 * sizeof(SommetC));
		for (int i = 0; i < nb_la; i++) for (int j = 0; j < (i < nb_la - 1 ? 5 : 1); j++) {   /* courbe qui passe par chaque place de la lame : pas d'angles */
			float u = j * .2f, a0 = (la[i].age + (la[i < nb_la - 1 ? i + 1 : i].age - la[i].age) * u) / .10f, k = (1 - a0) * (la[i].k + (la[i < nb_la - 1 ? i + 1 : i].k - la[i].k) * u) * (i ? 1 : u); V3 p = courbe(i, u, 0), q = courbe(i, u, 1); u32 c = 0xe8dce4; *s++ = (SommetC){(u32)(16 * k) << 24 | c, p.x, p.y, p.z}; *s++ = (SommetC){(u32)(92 * k) << 24 | c, q.x, q.y, q.z};
		}
		sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); dessin(GU_TRIANGLE_STRIP, TYPE_C, s - v, 0, v);
	}
	sceGuEnable(GU_TEXTURE_2D);
	/* fumée et poussière */
	SommetE *e0 = sceGuGetMemory(NB_N * 6 * sizeof(SommetE)), *e = e0;
	for (int i = 0; i < NB_N; i++) {
		const Nuage *n = &nu[i]; if (n->vie <= 0 || !cam_voit(n->p.x, n->p.y, n->p.z, n->t)) continue; float u = n->age / n->vie, al = n->a * adoucir(u * 7) * (1 - u) * (1 - .4f * u); V3 o = plus(n->p, cam.pos, -1); float d = sqrtf(scal(o, o)); al *= borner((d - .5f) / 1.2f, 0, 1); int q = (int)(255 * al); if (q < 3) continue;
		float x = (n->image & 1) * .5f + .002f, y = (n->image >> 1) * .5f + .002f, x2 = x + .496f; if (n->mir) { float z = x; x = x2; x2 = z; } u32 c = meler(n->c | 0xff000000, decor_brume(o.x, o.z), borner(d / 150, 0, .7f)); e = plaque(e, n->p, fois(cam.dr, n->t), fois(cam.ht, n->t * .85f), x, y, x2, y + .496f, (c & 0xffffff) | (u32)q << 24);
	}
	if (e != e0) { tex_mettre(effets_tex(1), GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); dessin(GU_TRIANGLES, TYPE_E, e - e0, 0, e0); }
	/* flammes, balles traçantes : elles s'ajoutent à l'image */
	sceGuBlendFunc(GU_ADD, GU_ONE_MINUS_DST_COLOR, GU_FIX, 0, 0xffffff); e = e0 = sceGuGetMemory(NB_F * 12 * sizeof(SommetE));
	for (int i = 0; i < NB_F && pret; i++) {
		const Flamme *f = &fl[i]; if (f->taille <= 0) continue; float k = f->age < .02f ? 1 : .55f, t = f->taille; V3 o = norme(plus(f->p, cam.pos, -1)); float face = fabsf(scal(o, f->d)), c = cosf(f->tourne), z = sinf(f->tourne), r = t * (.085f + .055f * face); V3 A = plus(fois(cam.dr, r * c), cam.ht, r * z), B = plus(fois(cam.ht, r * c), cam.dr, -r * z);
		e = plaque(e, plus(f->p, f->d, .02f), A, B, f->image * .5f + .004f, .004f, f->image * .5f + .496f, .496f, gris(1, .96f, .9f, k));
		float co = 1 - face * face; if (co > .05f) { float L = .15f * t, H = .075f * t; V3 h = norme(croix(f->d, o)); e = plaque(e, plus(f->p, f->d, L * .96f), fois(f->d, L), fois(h, H), f->image * .5f + .004f, .504f, f->image * .5f + .496f, .996f, gris(1, .92f, .82f, k * borner(co * 1.6f, 0, 1))); }
	}
	if (e != e0) { tex_mettre(&tex, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); dessin(GU_TRIANGLES, TYPE_E, e - e0, 0, e0); }
	e = e0 = sceGuGetMemory(NB_F * 6 * sizeof(SommetE));
	for (int i = 0; i < NB_F; i++) { const Flamme *f = &fl[i]; if (f->taille <= 0) continue; float r = 1.7f * f->taille; e = plaque(e, plus(f->p, f->d, .15f), fois(cam.dr, r), fois(cam.ht, r), 0, 0, 1, 1, gris(1, .58f, .26f, f->age < .02f ? .62f : .34f)); }      /* lueur sur l'herbe et sur lui, sans bord visible */
	if (e != e0) { tex_mettre(effets_tex(2), GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); dessin(GU_TRIANGLES, TYPE_E, e - e0, 0, e0); }
	e = e0 = sceGuGetMemory(NB_T * 6 * sizeof(SommetE));
	for (int i = 0; i < NB_T; i++) {
		const Trait *q = &tr[i]; if (q->fin <= 0) continue; float l = fminf(5.5f, q->s * .5f); V3 m = plus(q->p, q->d, q->s - l), o = plus(m, cam.pos, -1), h = norme(croix(q->d, o)); float r = fmaxf(.016f, point(m) * 1.5f), k = borner(1.15f - q->s / 260, 0, 1); e = plaque(e, m, fois(q->d, l), fois(h, r), 0, 0, 1, 1, gris(1, .66f, .30f, .85f * k));
	}
	if (e != e0) { tex_mettre(effets_tex(0), GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, 0); dessin(GU_TRIANGLES, TYPE_E, e - e0, 0, e0); }
	sceGuDepthMask(0); sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
}
