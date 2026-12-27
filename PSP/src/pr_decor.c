/* Ciel et lointains : images calculées hors du jeu (outils/decor_*.py), posées sur des bandes courbes à leur vraie distance.
   Quand on marche, chaque plan glisse donc à sa vitesse. Des nappes de brume et des arbres isolés remplissent la vallée. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include "pr_moteur.h"

typedef struct { float u, v; u32 c; float x, y, z; } SommetD;
#define TYPE_D (GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D)
typedef struct { s16 tex, na, ne, genre; float R, az0, az1, el0, el1, u0, u1, v0, v1, yc; u32 c; } PanFichier;      /* 56 octets */
typedef struct { PanFichier p; SommetD *s; int nb; float azc, demi; } Panneau;
typedef struct { float x, y, z, l, h; u8 image, miroir, pied, _p; u32 c; } Arbre;                                   /* 28 octets */
static Tex *tex; static Panneau *pan; static Arbre *arb; static u16 *arb_ordre; static int nb_tex, nb_pan, nb_arb, tex_arbre = -1, tex_brume = -1;
static u32 brume[64], bas[64], zenith[65]; static SommetD *cap, *jupe; static int nappe_prete, arb_tri; static SommetD *nap;
static struct { SommetD *v; int cap, n; V3 pos, av; float tv; } arb_s[2];      /* bois et lisière : triangles gardés tant que l'oeil bouge peu */

static V3 direction(float az, float el) { float c = cosf(el); return (V3){sinf(az) * c, sinf(el), -cosf(az) * c}; }

int decor_charger(const char *chemin) {
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; s32 n[5]; fread(tag, 1, 4, f); if (memcmp(tag, "DEC1", 4)) { fclose(f); return -2; }
	fread(n, 4, 5, f); nb_tex = n[0]; nb_pan = n[1]; nb_arb = n[2]; tex_arbre = n[3]; tex_brume = n[4];
	fread(brume, 4, 64, f); fread(bas, 4, 64, f); fread(zenith, 4, 65, f);
	tex = calloc(nb_tex + 1, sizeof(Tex)); if (!tex) { fclose(f); return -4; } for (int i = 0; i < nb_tex; i++) if (tex_lire(f, &tex[i], 0)) { fclose(f); return -3; }
	pan = calloc(nb_pan + 1, sizeof(Panneau));
	for (int i = 0; i < nb_pan; i++) {
		Panneau *q = &pan[i]; PanFichier *p = &q->p; fread(p, sizeof *p, 1, f); q->nb = p->na * p->ne * 6; q->s = memalign(16, q->nb * sizeof(SommetD));
		q->azc = (p->az0 + p->az1) / 2; q->demi = fabsf(p->az1 - p->az0) / 2; SommetD *s = q->s;
		for (int j = 0; j < p->ne; j++) for (int k = 0; k < p->na; k++) {
			static const u8 o[6][2] = {{0, 0}, {0, 1}, {1, 0}, {1, 0}, {0, 1}, {1, 1}};
			for (int m = 0; m < 6; m++) {
				float a = (k + o[m][0]) / (float)p->na, b = (j + o[m][1]) / (float)p->ne, az = p->az0 + (p->az1 - p->az0) * a, el = p->el1 + (p->el0 - p->el1) * b;
				V3 d = direction(az, el); s->u = p->u0 + (p->u1 - p->u0) * a; s->v = p->v0 + (p->v1 - p->v0) * b; s->c = p->c;
				if (p->genre == 0) { s->x = d.x * p->R; s->y = d.y * p->R; s->z = d.z * p->R; }
				else { s->x = sinf(az) * p->R; s->y = p->yc + tanf(el) * p->R; s->z = -cosf(az) * p->R; }
				s++;
			}
		}
	}
	arb = malloc((nb_arb + 1) * sizeof(Arbre)); arb_ordre = malloc((nb_arb + 1) * 2); fread(arb, sizeof(Arbre), nb_arb, f); for (int i = 0; i < nb_arb; i++) arb_ordre[i] = i;
	/* le haut du ciel : dégradé sans image, raccordé à la dernière ligne des images */
	float el1 = 0; for (int i = 0; i < nb_pan; i++) if (pan[i].p.genre == 0 && pan[i].p.el1 > el1) el1 = pan[i].p.el1;
	cap = memalign(16, 64 * 3 * 6 * sizeof(SommetD)); SommetD *s = cap;
	for (int j = 0; j < 3; j++) for (int k = 0; k < 64; k++) {
		static const u8 o[6][2] = {{0, 0}, {1, 0}, {0, 1}, {0, 1}, {1, 0}, {1, 1}};
		for (int m = 0; m < 6; m++) {
			int kk = k + o[m][0]; float b = (j + o[m][1]) / 3.0f; V3 d = direction((kk - 32) * PI / 32, el1 - .004f + (PI / 2 - el1 + .004f) * b);
			*s++ = (SommetD){0, 0, meler(zenith[kk & 63], zenith[64], adoucir(b)), d.x * 700, d.y * 700, d.z * 700};
		}
	}
	/* sous l'horizon : la brume de la vallée, sans image */
	jupe = memalign(16, 64 * 2 * 6 * sizeof(SommetD)); s = jupe; static const float hel[3] = {-.02f, -.14f, -1.35f};
	for (int j = 0; j < 2; j++) for (int k = 0; k < 64; k++) {
		static const u8 o[6][2] = {{0, 0}, {1, 0}, {0, 1}, {0, 1}, {1, 0}, {1, 1}};
		for (int m = 0; m < 6; m++) { int kk = k + o[m][0], r = j + o[m][1]; V3 d = direction((kk - 32) * PI / 32, hel[r]); *s++ = (SommetD){0, 0, r ? bas[kk & 63] : brume[kk & 63], d.x * 700, d.y * 700, d.z * 700}; }
	}
	fclose(f); sceKernelDcacheWritebackAll();
	return 0;
}

void decor_rendre(void) {
	for (int i = 0; tex && i < nb_tex; i++) tex_rendre(&tex[i]); for (int i = 0; pan && i < nb_pan; i++) free(pan[i].s);
	free(tex); free(pan); free(arb); free(arb_ordre); free(cap); free(jupe); free(nap); nap = 0; for (int i = 0; i < 2; i++) { free(arb_s[i].v); arb_s[i].v = 0; arb_s[i].cap = arb_s[i].n = 0; } tex = 0; pan = 0; arb = 0; arb_ordre = 0; cap = jupe = 0; nb_tex = nb_pan = nb_arb = 0; tex_arbre = tex_brume = -1; nappe_prete = arb_tri = 0;
}

u32 decor_brume(float dx, float dz) {
	float a = pr_atan2(dx, -dz) * (32 / PI) + 32; int i = (int)a; float k = a - i; return meler(brume[i & 63], brume[(i + 1) & 63], k);
}

static int devant(const Panneau *q) {   /* le panneau est-il dans le champ ? (cap du nord vers l'est) */
	float az = atan2f(cam.av.x, -cam.av.z), d = fmodf(q->azc - az, 2 * PI); if (d > PI) d -= 2 * PI; if (d < -PI) d += 2 * PI;
	float marge = q->p.genre ? atanf(75 / (q->p.R > 80 ? q->p.R : 80)) + .03f : .02f, bas = fabsf(cam.tang) > .5f ? .45f : .10f;
	return fabsf(d) < q->demi + atanf(cam.th) + marge + bas;
}
static void panneau(const Panneau *q) {
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity();
	if (q->p.genre == 0) { ScePspFVector3 t = {cam.pos.x, cam.pos.y, cam.pos.z}; sceGumTranslate(&t); }
	else if (q->p.R > 640) {   /* plan plus loin que la distance d'affichage : réduit autour de l'oeil, même image à l'écran */
		float e = 640 / q->p.R; ScePspFVector3 t = {cam.pos.x * (1 - e), cam.pos.y * (1 - e), cam.pos.z * (1 - e)}, s = {e, e, e}; sceGumTranslate(&t); sceGumScale(&s);
	}
	dessin(GU_TRIANGLES, TYPE_D, q->nb, 0, q->s);
}

void decor_fond(float t) {
	(void)t; int actuelle = -1;
	sceGuDisable(GU_DEPTH_TEST); sceGuDepthMask(1); sceGuDisable(GU_CULL_FACE); sceGuDisable(GU_FOG); sceGuDisable(GU_BLEND); sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_LIGHTING);
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); ScePspFVector3 o = {cam.pos.x, cam.pos.y, cam.pos.z}; sceGumTranslate(&o);
	sceGuDisable(GU_TEXTURE_2D); if (cam.tang + atanf(cam.tv) > .55f) dessin(GU_TRIANGLES, TYPE_D, 64 * 3 * 6, 0, cap);
	dessin(GU_TRIANGLES, TYPE_D, 64 * 2 * 6, 0, jupe);
	sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	for (int i = 0; i < nb_pan; i++) {
		const Panneau *q = &pan[i]; if (!devant(q)) continue;
		if (q->p.tex != actuelle) { actuelle = q->p.tex; tex_mettre(&tex[actuelle], GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, -.3f); }
		if (q->p.genre) sceGuEnable(GU_BLEND); else sceGuDisable(GU_BLEND);
		panneau(q);
	}
	sceGumLoadIdentity(); sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(0);
}

/* nappes de brume couchées dans la vallée : anneaux autour du plateau, image de brume qui glisse lentement */
#define NAP_A 32
#define NAP_R 5
#define NAP_S (NAP_R * (NAP_A + 1) * 2)
/* quatre nappes préparées une fois ; seule l'image glisse (décalage de texture) */
static void nappe(int n, float y, float opac, float dx, float dz, float ech) {
	static const float ray[NAP_R + 1] = {52, 78, 115, 175, 270, 420}, al[NAP_R + 1] = {0, .75f, 1, 1, .8f, 0};
	if (!nap && !(nap = memalign(16, 4 * NAP_S * sizeof(SommetD)))) return;
	SommetD *v = nap + n * NAP_S;
	if (!(nappe_prete >> n & 1)) {
		nappe_prete |= 1 << n; SommetD *s = v;
		for (int r = 0; r < NAP_R; r++) for (int k = 0; k <= NAP_A; k++) for (int m = 0; m < 2; m++) {
			float a = k * 2 * PI / NAP_A, sa = sinf(a), ca = -cosf(a), R = ray[r + m]; u32 c = decor_brume(sa, ca) & 0xffffff;
			*s++ = (SommetD){sa * R / ech, ca * R / ech, c | (u32)(255 * opac * al[r + m]) << 24, sa * R, y, ca * R};
		}
		sceKernelDcacheWritebackRange(v, NAP_S * sizeof(SommetD));
	}
	sceGuTexOffset(fmodf(dx / ech, 1), fmodf(dz / ech, 1));
	for (int r = 0; r < NAP_R; r++) dessin(GU_TRIANGLE_STRIP, TYPE_D, (NAP_A + 1) * 2, 0, v + r * (NAP_A + 1) * 2);
}
/* arbres tournés vers l'oeil, du plus loin au plus près ; leur pied se dissout dans la brume selon l'altitude (aucune ligne d'eau) */
static u8 arb_vu[900]; 
static float densite(float y) { return adoucir((y + 31.0f) / 17.0f); }
void decor_arbres(int lisiere) {
	static float pr[900]; int n = nb_arb < 900 ? nb_arb : 900; if (!n || tex_arbre < 0) return;
	static float ox, oz; float bx = cam.pos.x - ox, bz = cam.pos.z - oz;
	if (!lisiere && (!arb_tri || bx * bx + bz * bz > 1)) {   /* tri par distance : refait quand l'oeil s'est déplacé d'un mètre */
		arb_tri = 1; ox = cam.pos.x; oz = cam.pos.z;
		for (int i = 0; i < n; i++) { float dx = arb[i].x - cam.pos.x, dz = arb[i].z - cam.pos.z; pr[i] = dx * dx + dz * dz; }
		for (int i = 1; i < n; i++) { u16 k = arb_ordre[i]; int j = i; while (j > 0 && pr[arb_ordre[j - 1]] < pr[k]) { arb_ordre[j] = arb_ordre[j - 1]; j--; } arb_ordre[j] = k; }
	}
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDisable(GU_LIGHTING);
	tex_mettre(&tex[tex_arbre + lisiere], GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, -.3f); sceGuEnable(GU_FOG); sceGuEnable(GU_ALPHA_TEST); sceGuAlphaFunc(GU_GREATER, 8, 0xff); sceGuDepthMask(1);
	V3 q = cam.pos, w = cam.av; float ex = q.x - arb_s[lisiere].pos.x, ez = q.z - arb_s[lisiere].pos.z, ey = q.y - arb_s[lisiere].pos.y, co = w.x * arb_s[lisiere].av.x + w.y * arb_s[lisiere].av.y + w.z * arb_s[lisiere].av.z;
	SommetD *v = arb_s[lisiere].v; int m = arb_s[lisiere].n;
	if (!v || ex * ex + ey * ey + ez * ez > 1 || co < .9985f || cam.tv != arb_s[lisiere].tv) {      /* l'oeil a tourné de trois degrés ou bougé d'un mètre */
	int vus = 0; for (int i = 0; i < n; i++) { const Arbre *a = &arb[i]; if ((arb_vu[i] = (a->image > 7) == lisiere && cam_voit(a->x, a->y + a->h / 2, a->z, a->h * .5f + a->l * .3f + .06f * (fabsf(a->x - cam.pos.x) + fabsf(a->z - cam.pos.z))))) vus++; }
	if (vus > arb_s[lisiere].cap) { free(v); arb_s[lisiere].cap = vus + 60; v = arb_s[lisiere].v = memalign(64, arb_s[lisiere].cap * 18 * sizeof(SommetD) + 64); if (!v) { arb_s[lisiere].cap = arb_s[lisiere].n = 0; vus = 0; } }
	m = 0;
	static const float niv[4] = {0, .28f, .60f, 1};
	if (v) for (int i = 0; i < n; i++) {
		const Arbre *a = &arb[arb_ordre[i]]; if (!arb_vu[arb_ordre[i]]) continue;
		float dx = a->x - cam.pos.x, dz = a->z - cam.pos.z, d = sqrtf(dx * dx + dz * dz) + .01f, rx = -dz / d * a->l / 2, rz = dx / d * a->l / 2, pas = lisiere ? .5f : .25f;
		int col = lisiere ? 1 : 3, im = a->image & 7; float u0 = (im & col) * pas + .003f, u1 = u0 + pas - .006f, v0 = (im >> (lisiere ? 1 : 2)) * .5f + .003f, dv = .494f; if (a->miroir) { float w = u0; u0 = u1; u1 = w; }
		SommetD s[4][2]; for (int k = 0; k < 4; k++) { float y = a->y + a->h * niv[k], w = v0 + dv * (1 - niv[k]); u32 c = (a->c & 0xffffff) | (u32)(255 * (k || !a->pied ? densite(y) : 0)) << 24; s[k][0] = (SommetD){u0, w, c, a->x - rx, y, a->z - rz}; s[k][1] = (SommetD){u1, w, c, a->x + rx, y, a->z + rz}; }
		for (int k = 0; k < 3; k++) { v[m++] = s[k][0]; v[m++] = s[k][1]; v[m++] = s[k + 1][1]; v[m++] = s[k][0]; v[m++] = s[k + 1][1]; v[m++] = s[k + 1][0]; }
	}
	if (v) sceKernelDcacheWritebackRange(v, m * sizeof(SommetD) + 63); arb_s[lisiere].n = m; arb_s[lisiere].pos = q; arb_s[lisiere].av = w; arb_s[lisiere].tv = cam.tv;
	}
	sceGuFog(20, lisiere ? 480 : 560, decor_brume(cam.av.x, cam.av.z)); if (m) dessin(GU_TRIANGLES, TYPE_D, m, 0, v);
	sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_FOG); sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE); sceGuDepthMask(0);
}
void decor_vallee(float t) {
	if (tex_brume < 0) return;
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDisable(GU_LIGHTING);
	tex_mettre(&tex[tex_brume], GU_TFX_MODULATE, GU_REPEAT, GU_REPEAT, 0); sceGuDepthMask(1); sceGuDisable(GU_FOG);
	nappe(0, -26, .85f, t * .55f, t * .10f, 120); nappe(1, -21, .60f, -t * .40f, t * .22f, 95); nappe(2, -16.5f, .42f, t * .75f, -t * .16f, 80); nappe(3, -12.5f, .24f, -t * .60f, t * .30f, 64); sceGuTexOffset(0, 0);
	sceGuDepthMask(0); sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE);
}
