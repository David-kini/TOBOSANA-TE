/* realisme.c : voir realisme.h. L'œil vient de pr_camera (cam). */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include <pspge.h>
#include "pr_moteur.h"
#include "monde.h"
#include "climat.h"
#include "graphismes.h"
#include "realisme.h"

int rl_actif = 1;
static unsigned r1, r2, r3;   /* mémoire vidéo : 256x128 en 16 bits (demi-image), deux fois 128x68 en 32 bits */
void rl_reserver(void) {
	r1 = r2 = r3 = 0; if (pr_active) return;
	void *a = gu_vram_texture(256 * 128 * 2), *b = gu_vram_texture(128 * 68 * 4), *c = gu_vram_texture(128 * 68 * 4); unsigned o = (unsigned)sceGeEdramGetAddr();
	if (a && b && c) { r1 = (unsigned)a - o; r2 = (unsigned)b - o; r3 = (unsigned)c - o; }
}
void rl_oublier(void) { r1 = r2 = r3 = 0; }
static int permis(void) { return rl_actif && gfx->realisme && r1 && climat && !pr_active; }

/* ---------------------------------------------------------------- au chargement */
/* La lumière vient d'en haut à gauche de la texture. Chaque point est remplacé par la couleur de la palette la plus proche de sa version éclaircie ou assombrie. */
void rl_relief(u8 *px, int l, int h, const u32 *clut, int force) {   /* force : écart de lumière entre deux crans, sur 256 */
	enum { N = 9 }; static u8 table[N][256]; u8 lu[256]; if (!rl_actif) return;
	u8 *src = malloc(l * h); if (!src) return; memcpy(src, px, l * h);
	for (int i = 0; i < 256; i++) { u32 c = clut[i]; lu[i] = ((c & 255) * 5 + (c >> 8 & 255) * 9 + (c >> 16 & 255) * 2) >> 4; }
	/* palette rangée par clarté : on ne cherche qu'autour de la clarté voulue */
	static struct { short r, v, b, a, i; } o[256]; u8 lt[256]; int nbr[257] = {0}; for (int i = 0; i < 256; i++) nbr[lu[i] + 1]++; for (int i = 0; i < 256; i++) nbr[i + 1] += nbr[i];
	for (int i = 0; i < 256; i++) lt[i] = nbr[i] > 255 ? 255 : nbr[i];
	for (int i = 0; i < 256; i++) { u32 d = clut[i]; int q = nbr[lu[i]]++; o[q].r = d & 255; o[q].v = d >> 8 & 255; o[q].b = d >> 16 & 255; o[q].a = d >> 24; o[q].i = i; }
	for (int n = 0; n < N; n++) for (int i = 0; i < 256; i++) {
		if (n == N / 2) { table[n][i] = i; continue; }
		u32 c = clut[i]; int k = 256 + (n - N / 2) * force, R = (c & 255) * k >> 8, V = (c >> 8 & 255) * k >> 8, B = (c >> 16 & 255) * k >> 8, A = c >> 24, m = 1 << 30, q = i;
		int L = lu[i] * k >> 8, c0 = lt[L > 255 ? 255 : L]; for (int j = c0 > 20 ? c0 - 20 : 0; j < 256 && j < c0 + 28; j++) { int r = o[j].r - R, v = o[j].v - V, b = o[j].b - B, a = o[j].a - A, e = r * r * 3 + v * v * 6 + b * b + a * a * 40; if (e < m) { m = e; q = o[j].i; } }
		table[n][i] = q;
	}
	for (int y = 0; y < h; y++) {
		const u8 *p = src + y * l, *hp = src + ((y + h - 1) & (h - 1)) * l, *bp = src + ((y + 1) & (h - 1)) * l;
		for (int x = 0; x < l; x++) { int g = (x + l - 1) & (l - 1), d = (x + 1) & (l - 1), e = (lu[p[d]] - lu[p[g]]) + (lu[bp[x]] - lu[hp[x]]) * 2;   /* pente : ce qui monte vers le bas et la droite fait face à la lumière */
			int n = N / 2 + (e >= 0 ? (e + 9) / 18 : -((9 - e) / 18)); px[y * l + x] = table[n < 0 ? 0 : n >= N ? N - 1 : n][p[x]]; }
	}
	free(src);
}
static float hache(int x, int z) { u32 h = (u32)x * 374761393u + (u32)z * 668265263u; h = (h ^ h >> 13) * 1274126177u; return ((h ^ h >> 16) & 0xffff) * (1.0f / 65535); }
static float bruit(float x, float z) {
	int i = (int)floorf(x), j = (int)floorf(z); float u = adoucir(x - i), v = adoucir(z - j);
	return (hache(i, j) * (1 - u) + hache(i + 1, j) * u) * (1 - v) + (hache(i, j + 1) * (1 - u) + hache(i + 1, j + 1) * u) * v;
}
u32 rl_bruit_sol(u32 c, float x, float z) {
	if (!rl_actif) return c;
	float a = bruit(x * .043f, z * .043f) * .55f + bruit(x * .11f + 40, z * .11f) * .30f + bruit(x * .31f, z * .31f + 90) * .15f, t = bruit(x * .06f + 17, z * .06f + 5) - .5f;
	float k = 1 + (a - .52f) * .42f, g[3] = {k * (1 + t * .06f), k, k * (1 - t * .10f)}; u32 r = c & 0xff000000;
	for (int s = 0; s < 3; s++) { int v = (int)((c >> s * 8 & 255) * g[s]); r |= (u32)(v > 255 ? 255 : v) << s * 8; }
	return r;
}

/* ---------------------------------------------------------------- image déjà dessinée, relue en plus petit */
typedef struct { float u, v, x, y, z; } P2;
typedef struct { u32 c; float x, y, z; } C2;
#define F_P2 (GU_TEXTURE_32BITF | GU_VERTEX_32BITF | GU_TRANSFORM_2D)
#define F_C2 (GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D)
static void cible(int fmt, unsigned o, int pas, int l, int h) { sceGuDrawBufferList(fmt, (void *)o, pas); sceGuOffset(2048 - l / 2, 2048 - h / 2); sceGuViewport(2048, 2048, l, h); sceGuScissor(0, 0, l, h); }
static void source(int fmt, unsigned o, int pas, int l, int h) {
	sceGuTexMode(fmt, 0, 0, 0); sceGuTexImage(0, l, h, pas, (void *)((unsigned)sceGeEdramGetAddr() + o)); sceGuTexFunc(GU_TFX_REPLACE, GU_TCC_RGB);
	sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_CLAMP, GU_CLAMP); sceGuTexFlush(); sceGuTexSync();
}
static void bande(float u0, float v0, float u1, float v1, float x0, float y0, float x1, float y1) {   /* par colonnes : lecture plus rapide sur la PSP */
	int n = ((int)(x1 - x0) + 31) / 32; if (n < 1) return; P2 *v = sceGuGetMemory(2 * n * sizeof(P2));
	for (int i = 0; i < n; i++) { float a = (float)i / n, b = (float)(i + 1) / n; v[2 * i] = (P2){u0 + (u1 - u0) * a, v0, x0 + (x1 - x0) * a, y0, 0}; v[2 * i + 1] = (P2){u0 + (u1 - u0) * b, v1, x0 + (x1 - x0) * b, y1, 0}; }
	sceGuDrawArray(GU_SPRITES, F_P2, 2 * n, 0, v);
}
static void aplat(int l, int h, u32 c) { C2 *v = sceGuGetMemory(2 * sizeof(C2)); v[0] = (C2){c, 0, 0, 0}; v[1] = (C2){c, l, h, 0}; sceGuDisable(GU_TEXTURE_2D); sceGuDrawArray(GU_SPRITES, F_C2, 2, 0, v); sceGuEnable(GU_TEXTURE_2D); }
static void ecran_plein(void) {
	sceGuDisable(GU_DEPTH_TEST); sceGuDepthMask(1); sceGuDisable(GU_CULL_FACE); sceGuDisable(GU_FOG); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_BLEND);
	sceGuEnable(GU_TEXTURE_2D); sceGuTexLevelMode(GU_TEXTURE_CONST, 0); sceGuTexScale(1, 1); sceGuTexOffset(0, 0);
}
static void haut_ciel(void) {   /* haut de l'image fondu dans la couleur du ciel : un reflet qui sort par le haut n'étire plus un arbre ou un mur */
	C2 *v = sceGuGetMemory(4 * sizeof(C2)); u32 c = climat_abgr(climat->milieu) & 0xffffff; v[0] = (C2){c | 0xff000000, 0, 0, 0}; v[1] = (C2){c | 0xff000000, 256, 0, 0}; v[2] = (C2){c, 0, 34, 0}; v[3] = (C2){c, 256, 34, 0};
	sceGuDisable(GU_TEXTURE_2D); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDrawArray(GU_TRIANGLE_STRIP, F_C2, 4, 0, v); sceGuEnable(GU_TEXTURE_2D);
}
static void demi_image(void) { cible(GU_PSM_5650, r1, 256, 256, 128); source(GU_PSM_8888, gu_tampon, 512, 512, 512); bande(0, 0, 480, 272, 0, 0, 256, 128); }

int rl_soleil(float *d) {
	d[0] = .4497f; d[1] = .7995f; d[2] = .3998f;
	if (climat && climat->dir[1] > 0) { float l = 1 / sqrtf(climat->dir[0] * climat->dir[0] + climat->dir[1] * climat->dir[1] + climat->dir[2] * climat->dir[2]); for (int i = 0; i < 3; i++) d[i] = climat->dir[i] * l; }
	return climat && climat->g_ombre > .80f;
}

/* ---------------------------------------------------------------- eau : reflet plan, Fresnel, rides, caustiques */
/* Le reflet est l'image déjà dessinée (ciel, collines, rive), relue dans la direction du regard renvoyée par l'eau : (dx, dy, dz) devient (dx, -dy, dz). Exact pour ce qui est loin. */
static void matrice_reflet(const ScePspFMatrix4 *k) {
	sceGumMatrixMode(GU_TEXTURE); sceGumLoadMatrix(k); sceGumUpdateMatrix(); sceGumMatrixMode(GU_MODEL); sceGuTexMapMode(GU_TEXTURE_MATRIX, 0, 0);
}
static void vers_image(float o[3][3]) {   /* o[axe] = (s, t, q) pour un vecteur renvoyé (x, y, z) */
	const float d[3] = {cam.dr.x, cam.dr.y, cam.dr.z}, h[3] = {cam.ht.x, cam.ht.y, cam.ht.z}, a[3] = {cam.av.x, cam.av.y, cam.av.z};
	for (int i = 0; i < 3; i++) { o[i][0] = .5f * a[i] + .5f * d[i] / cam.th; o[i][1] = .5f * a[i] - .5f * h[i] / cam.tv; o[i][2] = a[i]; }
}
int rl_reflet_debut(int saisir) {
	if (!permis()) return 0;
	if (saisir) { ecran_plein(); demi_image(); haut_ciel(); cible(GU_PSM_8888, gu_tampon, 512, 480, 272); }
	else { sceGuEnable(GU_TEXTURE_2D); sceGuTexLevelMode(GU_TEXTURE_CONST, 0); sceGuTexScale(1, 1); sceGuTexOffset(0, 0); }
	source(GU_PSM_5650, r1, 256, 256, 128); sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGB);
	sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(1); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_FOG);
	return 1;
}
void rl_reflet_carte(float px, float py, float pz, float s) {
	float m[3][3]; vers_image(m); ScePspFMatrix4 k; memset(&k, 0, sizeof k); const float e[3] = {px - cam.pos.x, py - cam.pos.y, pz - cam.pos.z};
	float *c[4] = {&k.x.x, &k.y.x, &k.z.x, &k.w.x};
	for (int j = 0; j < 3; j++) { for (int i = 0; i < 3; i++) { float g = i == 1 ? -1 : 1; c[i][j] = m[i][j] * s * g; c[3][j] += m[i][j] * e[i] * g; } }
	k.w.w = 1; matrice_reflet(&k); sceGuTexProjMapMode(GU_POSITION);
}
void rl_reflet_fin(void) { sceGuTexMapMode(GU_TEXTURE_COORDS, 0, 0); sceGuTexProjMapMode(GU_UV); sceGuDepthMask(0); sceGuDisable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDisable(GU_TEXTURE_2D); sceGuEnable(GU_CULL_FACE); monde_tex_oublier(); }

typedef struct { u32 c; float nx, ny, nz, x, y, z; } VR;   /* la « normale » porte la direction renvoyée, avec les rides */
#define F_VR (GU_COLOR_8888 | GU_NORMAL_32BITF | GU_VERTEX_32BITF | GU_TRANSFORM_3D)
typedef struct { float u, v; u32 c; float x, y, z; } VT;
#define F_VT (GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D)
static void matrice_normale(void) { float m[3][3]; vers_image(m); ScePspFMatrix4 k; memset(&k, 0, sizeof k); float *c[3] = {&k.x.x, &k.y.x, &k.z.x}; for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) c[i][j] = m[i][j]; k.w.w = 1; matrice_reflet(&k); sceGuTexProjMapMode(GU_NORMAL); }
static float fresnel(float c) { float a = 1 - borner(c, 0, 1), b = a * a; return .05f + .95f * b * b * a; }   /* c : cosinus entre le regard et la verticale */

/* filets de lumière du fond de l'eau : lignes claires entre des cellules (64 x 64, se répète) */
static u8 *filets, *rides; static u32 filets_clut[256] __attribute__((aligned(16)));
static void faire_filets(void) {
	if (filets) return; u8 *b = memalign(16, 64 * 64), *s = memalign(16, 64 * 64); if (!b || !s) { free(b); free(s); return; }
	enum { G = 5 }; float cx[G * G], cy[G * G]; for (int i = 0; i < G * G; i++) { cx[i] = (i % G + .15f + .7f * hache(i, 3)) / G; cy[i] = (i / G + .15f + .7f * hache(i, 8)) / G; }
	for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++) {
		float a = 9, c = 9, u = x / 64.0f + .02f * sinf(y * 2 * PI / 32), v = y / 64.0f + .02f * sinf(x * 2 * PI / 32);
		for (int i = 0; i < G * G; i++) { float p = fabsf(u - cx[i]), q = fabsf(v - cy[i]); p = fabsf(p - floorf(p + .5f)); q = fabsf(q - floorf(q + .5f)); float d = sqrtf(p * p + q * q); if (d < a) { c = a; a = d; } else if (d < c) c = d; }
		float e = borner(1 - (c - a) * G * 1.9f, 0, 1); b[y * 64 + x] = (u8)(255 * e * e * e);
	}
	gu_swizzle8(s, b, 64, 64); u8 *r = memalign(16, 64 * 64);
	if (r) {   /* rides : petits éclats allongés, sans dessin régulier */
		for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++) { float w = 0; for (int o = 0; o < 2; o++) { int px = 5 << o, pz = 14 << o; float X = x * px / 64.0f + .5f * sinf(y * 2 * PI / 64 + o), Z = y * pz / 64.0f + .35f * sinf(x * 2 * PI / 64); int i = (int)floorf(X), j = (int)floorf(Z); float u = adoucir(X - i), v = adoucir(Z - j);
#define HT(a, b) hache(((a) + 4 * px) % px + 50 * o, ((b) + 4 * pz) % pz + 20)
			w += ((HT(i, j) * (1 - u) + HT(i + 1, j) * u) * (1 - v) + (HT(i, j + 1) * (1 - u) + HT(i + 1, j + 1) * u) * v) * (o ? .4f : .6f); }
			b[y * 64 + x] = (u8)(255 * adoucir((w - .52f) / .34f)); }
		gu_swizzle8(r, b, 64, 64); sceKernelDcacheWritebackRange(r, 64 * 64); rides = r;
	}
	free(b); for (int i = 0; i < 256; i++) filets_clut[i] = (u32)i << 24 | 0xffffff;
	sceKernelDcacheWritebackRange(s, 64 * 64); sceKernelDcacheWritebackRange(filets_clut, sizeof filets_clut); filets = s;
}
#define SEC 20
static const float ANNEAU[] = {0, 1.2f, 2.2f, 3.4f, 5, 7, 9.5f, 12.5f, 16, 21, 28, 38, 54, 80, 130, 240, 560};
#define NAN_ ((int)(sizeof ANNEAU / sizeof *ANNEAU))
static void grille(int fmt, const void *v, int de, int a) {   /* triangles de l'anneau « de » à l'anneau « a » */
	u16 *ix = sceGuGetMemory((a - de) * SEC * 6 * 2); int k = 0;
	for (int j = de; j < a; j++) for (int i = 0; i < SEC; i++) { u16 p = j * (SEC + 1) + i, q = p + SEC + 1; ix[k++] = p; ix[k++] = q; ix[k++] = p + 1; ix[k++] = p + 1; ix[k++] = q; ix[k++] = q + 1; }
	sceGuDrawArray(GU_TRIANGLES, fmt | GU_INDEX_16BIT, k, ix, v);
}
static float tsin[512];   /* sinus par table : la fonction de la bibliothèque coûte trop cher pour des centaines de points d'eau par image */
static inline float si(float x) { return tsin[(int)(x * 81.4873f + 40960) & 511]; }
static inline float co(float x) { return tsin[(int)(x * 81.4873f + 41088) & 511]; }
void rl_lac(float t, float niveau, float bord_z, float clair) {
	faire_filets(); if (tsin[128] == 0) for (int i = 0; i < 512; i++) tsin[i] = sinf(i * 2 * PI / 512);
	enum { NV = NAN_ * (SEC + 1) }; float so[3], sa[SEC + 1], ca[SEC + 1], eclat[SEC + 1]; int plein = rl_soleil(so) && clair > .9f; t = fmodf(t, 3600);
	const float oeil = fmaxf(cam.pos.y - niveau, .1f), ouv = atanf(cam.th) * 1.15f + .12f + .9f * fabsf(cam.av.y), az = atan2f(so[0], so[2]); float nord = -1;
	for (int i = 0; i <= SEC; i++) { float a = cam.cap - ouv + 2 * ouv * i / SEC, e = borner(cosf(a - az), 0, 1); sa[i] = sinf(a); ca[i] = cosf(a); eclat[i] = plein ? .10f + .55f * e * e : .07f; if (ca[i] > nord) nord = ca[i]; }
	/* la nappe commence à bord_z : rien à faire si l'on regarde de l'autre côté, et pas d'anneaux avant elle */
	const float loin = bord_z - cam.pos.z; int j0 = 0; if (loin > 0) { if (nord < .02f || loin > 560 * nord) return; while (j0 < NAN_ - 2 && ANNEAU[j0 + 1] * nord < loin) j0++; }
	const u32 ho = climat_abgr(climat->horizon), mi = climat_abgr(climat->milieu), teinte = meler(0xffffffff, meler(ho, mi, .5f), .18f) & 0xffffff, eclair = climat_abgr(plein ? 0xfff0d0 : climat->horizon) & 0xffffff; const float dz_ = monde_demi;
	C2 *f = sceGuGetMemory(NV * sizeof(C2)); VR *r = sceGuGetMemory(NV * sizeof(VR)); VT *g = sceGuGetMemory(NV * sizeof(VT)), *q = sceGuGetMemory(NV * sizeof(VT));
	const float cr = clair * .75f + .25f; int caust = 0;
	for (int j = j0; j < NAN_; j++) { int n = j * (SEC + 1); const float d = ANNEAU[j], am = .040f * borner(1 - d / 70, .12f, 1), kd = borner(1.1f - d / 46, 0, 1), kc = plein ? .34f * borner(1.1f - d / 24, 0, 1) : 0;
	for (int i = 0; i <= SEC; i++, n++) {
		float x = cam.pos.x + sa[i] * d, z = cam.pos.z + ca[i] * d; if (z < bord_z) z = bord_z;
		float dx = x - cam.pos.x, dz = z - cam.pos.z, l = sqrtf(dx * dx + dz * dz + oeil * oeil), F = fresnel(oeil / l), prof = d > 60 || fabsf(x) > dz_ || fabsf(z) > dz_ ? 9 : niveau - monde_sol(x, z), vu = borner(prof / 1.5f, 0, 1);
		float p1 = x * .83f + z * .41f + t * 1.7f, p2 = x * -.37f + z * 1.13f + t * 1.35f, y = niveau;
		u32 fond = ABGR(0, (int)((52 + 26 * (1 - vu)) * cr), (int)((64 + 34 * (1 - vu)) * clair), (int)((34 + 44 * (1 - vu)) * clair));   /* bleu-vert sombre au large, plus clair là où l'on voit le fond */
		float rx = 0, rz = 0; if (kd > 0 || d < 70) { rx = co(p1 * 1.9f) + .6f * si(p2 * 2.3f); rz = si(p2 * 1.7f) + .6f * co(p1 * 2.1f); y += (si(p1) + co(p2)) * .012f; }
		f[n] = (C2){fond | (u32)(255 * (.42f + .54f * vu) * borner(prof / .12f + .25f, 0, 1)) << 24, x, y, z};
		float alp = borner(F * 1.15f + .10f, 0, .92f) * borner(prof / .15f + .3f, 0, 1);
		r[n] = (VR){(u32)(255 * alp) << 24 | teinte, dx + rx * am * l, oeil + fabsf(rz) * am * l, dz + rz * am * l, x, y, z};
		/* rides brillantes, surtout vers le soleil ; filets de lumière là où l'eau est peu profonde */
		if (j <= 12) { float br = eclat[i] * kd * (.35f + 1.3f * F); g[n] = (VT){x * .16f + t * .03f + .04f * si(z * .7f + t), z * .22f - t * .05f, (u32)(255 * borner(br, 0, .7f)) << 24 | eclair, x, y, z}; }
		if (j <= 10) { float cau = kc * borner(prof / .15f, 0, 1) * borner(1 - prof / 1.1f, 0, 1) * (1 - F); if (cau > .01f) caust = 1; q[n] = (VT){x * .47f - t * .05f + .09f * si(t * 1.1f + z * 1.7f), z * .47f + t * .04f + .09f * si(t * .9f + x * 1.5f), (u32)(255 * cau) << 24 | 0xc0f0ff, x, y, z}; }
	} }
	sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDisable(GU_LIGHTING);
	int reflet = rl_reflet_debut(1);   /* saisie AVANT de peindre l'eau */
	sceGuDisable(GU_TEXTURE_2D); sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDisable(GU_CULL_FACE); sceGuEnable(GU_FOG); sceGuDepthMask(0);
	grille(GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_3D, f, j0, NAN_ - 1);
	sceGuDepthMask(1); sceGuDepthOffset(8);
	sceGuEnable(GU_TEXTURE_2D);
	if (filets) for (int p = 0; p < 2; p++) {   /* 0 : caustiques sous le reflet ; 1 : rides par-dessus */
		if (p && reflet) { rl_reflet_debut(0); matrice_normale(); grille(F_VR, r, j0, NAN_ - 1); sceGuTexMapMode(GU_TEXTURE_COORDS, 0, 0); sceGuTexProjMapMode(GU_UV); }
		int fin = p ? 12 : 10; if (j0 >= fin || (!p && !caust)) continue;
		sceGuClutMode(GU_PSM_8888, 0, 0xff, 0); sceGuClutLoad(32, filets_clut); sceGuTexMode(GU_PSM_T8, 0, 0, 1); sceGuTexImage(0, 64, 64, 64, p && rides ? rides : filets); sceGuTexFlush(); sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_REPEAT, GU_REPEAT);
		sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_FIX, 0, 0xffffff); sceGuDisable(GU_FOG); grille(F_VT, p ? g : q, j0, fin); sceGuEnable(GU_FOG);
	}
	sceGuDepthOffset(0); rl_reflet_fin();
}
void rl_riviere(float t, float ex, float (*centre)(float), float demi) {   /* reflet posé sur le ruban déjà dessiné */
	if (!rl_reflet_debut(1)) return; matrice_normale(); sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); sceGumUpdateMatrix(); sceGuDepthOffset(16);
	for (int k = 0; k < 4; k++) {
		VR *v = sceGuGetMemory(2 * 61 * sizeof(VR)); int n = 0;
		for (int i = 0; i <= 60; i++) for (int c = 0; c < 2; c++) {
			float x = floorf(ex / 3) * 3 - 90 + i * 3, z = centre(x) + demi * (-1 + (k + c) * .5f), y = monde_sol(x, z) + .12f, dx = x - cam.pos.x, dy = fmaxf(cam.pos.y - y, .1f), dz = z - cam.pos.z, l = sqrtf(dx * dx + dy * dy + dz * dz);
			float w = .05f * l * borner(1 - l / 70, .2f, 1), al = borner(fresnel(dy / l) * 1.0f + .10f, 0, .75f);
			v[n++] = (VR){(u32)(255 * al) << 24 | 0xd8e8f0, dx + w * sinf(t * 1.9f + x * 1.3f), dy + w * fabsf(cosf(t * 1.6f + z + x)), dz, x, y, z};
		}
		sceGuDrawArray(GU_TRIANGLE_STRIP, F_VR, n, 0, v);
	}
	sceGuDepthOffset(0); rl_reflet_fin();
}

/* ---------------------------------------------------------------- image entière : rayons du soleil, halo, courbe de cinéma, bords */
static void flou(unsigned *a, unsigned *b, int passes) {   /* quatre copies décalées, en s'écartant ; résultat dans *a */
	for (int p = 0; p < passes; p++) {
		cible(GU_PSM_8888, *b, 128, 120, 68); source(GU_PSM_8888, *a, 128, 128, 128); sceGuDisable(GU_BLEND); bande(0, 0, 120, 68, 0, 0, 120, 68); sceGuEnable(GU_BLEND);
		static const s8 d[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}; static const u32 q[4] = {0x808080, 0x555555, 0x404040, 0x333333}; int e = 1 + p * 2;
		for (int i = 0; i < 4; i++) { int X = d[i][0] * e, Y = d[i][1] * e; sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, q[i], 0xffffff - q[i]); bande(X > 0 ? X : 0, Y > 0 ? Y : 0, 120 + (X < 0 ? X : 0), 68 + (Y < 0 ? Y : 0), X < 0 ? -X : 0, Y < 0 ? -Y : 0, 120 - (X > 0 ? X : 0), 68 - (Y > 0 ? Y : 0)); }
		unsigned t = *a; *a = *b; *b = t;
	}
}
static u32 gris(float r, float v, float b) { return ABGR(255, (int)(255 * b), (int)(255 * v), (int)(255 * r)); }
void rl_image(void) {
	if (!permis()) return;
	float so[3]; int plein = rl_soleil(so); const int nuit = climat->g_mur[0] < .5f, sombre = nuit || climat->vue < 60;
	ecran_plein(); demi_image(); unsigned a = r2, b = r3;
	/* rayons : le ciel clair autour du soleil, coupé par les feuillages et les toits, étiré en s'éloignant de lui */
	float f = so[0] * cam.av.x + so[1] * cam.av.y + so[2] * cam.av.z, sx = 0, sy = 0, kr = 0; int bas = SOLEIL_BAS(climat);
	if (plein && f > .30f) { sx = 60 + (so[0] * cam.dr.x + so[2] * cam.dr.z) / f / cam.th * 60; sy = 34 - (so[0] * cam.ht.x + so[1] * cam.ht.y + so[2] * cam.ht.z) / f / cam.tv * 34; kr = borner((f - .30f) * 2.2f, 0, 1) * borner((200 - fabsf(sx - 60)) / 120, 0, 1) * borner((170 - fabsf(sy - 34)) / 110, 0, 1); }
	if (kr > .03f) {
		cible(GU_PSM_8888, a, 128, 120, 68); source(GU_PSM_5650, r1, 256, 256, 128); bande(0, 0, 256, 128, 0, 0, 120, 68);
		sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_REVERSE_SUBTRACT, GU_FIX, GU_FIX, 0xffffff, 0xffffff); aplat(120, 68, gris(.56f, .60f, .66f));
		sceGuBlendFunc(GU_ADD, GU_DST_COLOR, GU_FIX, 0, 0); sceGuDisable(GU_TEXTURE_2D);   /* seulement près du soleil */
		{ enum { N = 24 }; C2 *v = sceGuGetMemory((N + 2) * sizeof(C2)); v[0] = (C2){0xffffffff, sx, sy, 0}; for (int i = 0; i <= N; i++) { float w = i * 2 * PI / N; v[i + 1] = (C2){0xff101010, sx + 230 * cosf(w), sy + 230 * sinf(w), 0}; } sceGuDrawArray(GU_TRIANGLE_FAN, F_C2, N + 2, 0, v); }
		sceGuEnable(GU_TEXTURE_2D);
		static const float E[4] = {.93f, .86f, .74f, .56f};
		for (int p = 0; p < 4; p++) {
			float s = E[p], x0 = fmaxf(0, -sx * (1 - s) / s), x1 = fminf(120, (120 - sx * (1 - s)) / s), y0 = fmaxf(0, -sy * (1 - s) / s), y1 = fminf(68, (68 - sy * (1 - s)) / s);
			cible(GU_PSM_8888, b, 128, 120, 68); source(GU_PSM_8888, a, 128, 128, 128); sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, 0x808080, 0); bande(0, 0, 120, 68, 0, 0, 120, 68);
			if (x1 > x0 && y1 > y0) { sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, 0x808080, 0xffffff); bande(sx * (1 - s) + x0 * s, sy * (1 - s) + y0 * s, sx * (1 - s) + x1 * s, sy * (1 - s) + y1 * s, x0, y0, x1, y1); }
			unsigned t = a; a = b; b = t;
		}
		cible(GU_PSM_8888, gu_tampon, 512, 480, 272); source(GU_PSM_8888, a, 128, 128, 128); float q = kr * (bas ? .60f : .50f); sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, gris(q, q * .95f, q * .86f) & 0xffffff, 0xffffff); bande(0, 0, 120, 68, 0, 0, 480, 272); sceGuDisable(GU_BLEND);
	}
	/* halo : ce qui dépasse le seuil déborde sur ses voisins ; la nuit, seuls les feux, les lampes et les tirs dépassent */
	cible(GU_PSM_8888, a, 128, 120, 68); source(GU_PSM_5650, r1, 256, 256, 128); sceGuDisable(GU_BLEND); bande(0, 0, 256, 128, 0, 0, 120, 68);
	float se = sombre ? .34f : .70f; sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_REVERSE_SUBTRACT, GU_FIX, GU_FIX, 0xffffff, 0xffffff); aplat(120, 68, gris(se, se, se)); flou(&a, &b, 3);
	/* courbe de cinéma (imitation d'ACES) : hautes lumières retenues là où l'image est claire, tons moyens relevés, noirs plus denses et un peu froids */
	cible(GU_PSM_8888, gu_tampon, 512, 480, 272); source(GU_PSM_8888, a, 128, 128, 128); sceGuEnable(GU_BLEND);
	if (!sombre) { sceGuBlendFunc(GU_ADD, GU_FIX, GU_ONE_MINUS_SRC_COLOR, 0, 0); sceGuTexFunc(GU_TFX_REPLACE, GU_TCC_RGB); bande(0, 0, 120, 68, 0, 0, 480, 272); }
	float no = sombre ? .008f : .038f, ga = sombre ? .06f : .17f;
	sceGuBlendFunc(GU_REVERSE_SUBTRACT, GU_FIX, GU_FIX, 0xffffff, 0xffffff); aplat(480, 272, gris(no * 1.05f, no, no * .90f)); sceGuBlendFunc(GU_ADD, GU_DST_COLOR, GU_FIX, 0, 0xffffff); aplat(480, 272, gris(ga * 1.03f, ga, ga));
	source(GU_PSM_8888, a, 128, 128, 128); float ha = sombre ? .75f : .70f; sceGuBlendFunc(GU_ADD, GU_FIX, GU_FIX, gris(ha, ha * .98f, ha * .94f) & 0xffffff, 0xffffff); bande(0, 0, 120, 68, 0, 0, 480, 272);
	/* bords un peu plus sombres */
	enum { NX = 8, NY = 5 }; sceGuDisable(GU_TEXTURE_2D); sceGuBlendFunc(GU_ADD, GU_DST_COLOR, GU_FIX, 0, 0);
	for (int j = 0; j < NY; j++) { C2 *v = sceGuGetMemory((NX + 1) * 2 * sizeof(C2)), *s = v; for (int i = 0; i <= NX; i++) for (int m = 0; m < 2; m++) { float x = i / (float)NX, y = (j + m) / (float)NY, X = (x - .5f) * 1.8f, Y = (y - .5f) * 1.6f, k = 1 - .20f * adoucir((X * X + Y * Y - .30f) / 1.2f); *s++ = (C2){gris(k, k, k), x * 480, y * 272, 0}; } sceGuDrawArray(GU_TRIANGLE_STRIP, F_C2, (NX + 1) * 2, 0, v); }
	sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDisable(GU_BLEND); sceGuDepthMask(0); sceGuEnable(GU_DEPTH_TEST); sceGuEnable(GU_CULL_FACE); sceGuDisable(GU_TEXTURE_2D); monde_tex_oublier();
}
