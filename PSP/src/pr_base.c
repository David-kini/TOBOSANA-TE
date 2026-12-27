/* La prairie au crépuscule dans le jeu : textures, caméra, ordre du dessin (repris de prairie/src/base.c et main.c). */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include "pr_moteur.h"

const V3 SOLEIL = {-0.9674f, 0.1478f, -0.2056f};   /* ouest, un peu au nord, 8,5 degrés au-dessus de l'horizon (prairie/outils/carte.py) */
Camera cam; int stat_tris, stat_appels, pr_active;

int tex_lire(FILE *f, Tex *t, int vram) {
	u16 e[8]; memset(t, 0, sizeof *t);
	if (fread(e, 2, 8, f) != 8) return -1;
	if (e[2] < 1 || e[2] > 8 || e[0] > 512 || e[1] > 512) return -2;
	t->l = e[0]; t->h = e[1]; t->niv = e[2]; t->fmt = e[3];
	if (t->fmt == 0) { t->clut = memalign(16, 1024); if (!t->clut || fread(t->clut, 1, 1024, f) != 1024) return -3; }
	for (int i = 0; i < t->niv; i++) {
		int h = t->h >> i; if (h < 8) h = 8;
		int o = (t->l >> i) * h * (t->fmt ? 4 : 1);
		if (vram) t->px[i] = gu_vram_texture(o);
		if (t->px[i]) t->vram[i] = 1; else t->px[i] = memalign(16, o);
		if (!t->px[i] || (int)fread(t->px[i], 1, o, f) != o) return -4;
	}
	return 0;
}
void tex_rendre(Tex *t) { free(t->clut); for (int i = 0; i < t->niv; i++) if (!t->vram[i]) free(t->px[i]); memset(t, 0, sizeof *t); }
void tex_mettre(const Tex *t, int fonction, int bu, int bv, float biais) {
	sceGuEnable(GU_TEXTURE_2D);
	if (t->fmt == 0) { sceGuClutMode(GU_PSM_8888, 0, 0xff, 0); sceGuClutLoad(256 / 8, t->clut); }
	sceGuTexMode(t->fmt ? GU_PSM_8888 : GU_PSM_T8, t->niv - 1, 0, 1);
	for (int i = 0; i < t->niv; i++) { int h = t->h >> i; sceGuTexImage(i, t->l >> i, h < 1 ? 1 : h, t->l >> i, t->px[i]); }
	sceGuTexFunc(fonction, GU_TCC_RGBA);
	sceGuTexFilter(t->niv > 1 ? GU_LINEAR_MIPMAP_LINEAR : GU_LINEAR, GU_LINEAR);
	sceGuTexLevelMode(GU_TEXTURE_AUTO, biais);
	sceGuTexWrap(bu, bv); sceGuTexScale(1, 1); sceGuTexOffset(0, 0);
	sceGuTexFlush();
}
static float cam_mh, cam_mv;      /* marges d'une sphère, calculées une fois par image */
int cam_voit(float x, float y, float z, float r) {
	x -= cam.pos.x; y -= cam.pos.y; z -= cam.pos.z;
	float d = x * cam.av.x + y * cam.av.y + z * cam.av.z;
	if (d < -r || d > PLAN_LOIN + r) return 0;
	float a = fabsf(x * cam.dr.x + y * cam.dr.y + z * cam.dr.z), b = fabsf(x * cam.ht.x + y * cam.ht.y + z * cam.ht.z);
	return a <= d * cam.th + r * cam_mh && b <= d * cam.tv + r * cam_mv;
}
float pr_atan2(float y, float x) {      /* rapide, à 0,3 degré près : couleur de la brume et ordre de l'herbe, des centaines de fois par image */
	float ax = fabsf(x), ay = fabsf(y), a, r; if (ax + ay < 1e-9f) return 0;
	if (ax > ay) { a = ay / ax; r = a * (.7853982f + .273f * (1 - a)); } else { a = ax / ay; r = PI / 2 - a * (.7853982f + .273f * (1 - a)); }
	if (x < 0) r = PI - r; return y < 0 ? -r : r;
}
static u32 graine = 12345;
float alea(void) { graine = graine * 1664525u + 1013904223u; return (graine >> 8) * (1.0f / 16777216.0f); }
float borner(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
float adoucir(float x) { x = borner(x, 0, 1); return x * x * (3 - 2 * x); }
u32 meler(u32 a, u32 b, float k) {
	int q = (int)(borner(k, 0, 1) * 256); u32 o = 0;
	for (int i = 0; i < 32; i += 8) { int x = a >> i & 255, y = b >> i & 255; o |= (u32)(x + (((y - x) * q) >> 8)) << i; }
	return o;
}
void dessin(int prim, int type, int nb, const void *index, const void *sommets) {
	stat_appels++; stat_tris += prim == GU_TRIANGLES ? nb / 3 : prim == GU_TRIANGLE_STRIP ? nb - 2 : nb;
	sceGumDrawArray(prim, type, nb, index, sommets);
}

/* ---- ce que le jeu appelle ---- */
int pr_charger(void) {
	if (pr_active) return 0; int r = terrain_charger("data/prairie_sol.bin");      /* d'abord ce qui doit tenir en mémoire vidéo */
	if (!r) r = herbe_charger("data/prairie_herbe.bin"); if (!r) r = decor_charger("data/prairie_decor.bin"); if (!r) r = effets_charger("data/prairie_effets.bin");
	sceKernelDcacheWritebackAll(); if (r) { pr_liberer(); return r; } pr_active = 1; return 0;
}
void pr_liberer(void) { pr_active = 0; effets_rendre(); decor_rendre(); herbe_rendre(); terrain_rendre(); }
void pr_camera(float ex, float ey, float ez, float cx, float cy, float cz, float fov) {
	float x = cx - ex, y = cy - ey, z = cz - ez, h = sqrtf(x * x + z * z) + 1e-5f, l = sqrtf(h * h + y * y); cam.pos = (V3){ex, ey, ez}; cam.av = (V3){x / l, y / l, z / l}; cam.cap = atan2f(x, z); cam.tang = atan2f(y, h); cam.fov = fov;
	cam.dr = (V3){-z / h, 0, x / h}; cam.ht = (V3){-x / h * y / l, h / l, -z / h * y / l}; cam.tv = tanf(fov * PI / 360); cam.th = cam.tv * SCR_WIDTH / SCR_HEIGHT; cam_mh = sqrtf(1 + cam.th * cam.th); cam_mv = sqrtf(1 + cam.tv * cam.tv); stat_tris = stat_appels = 0;
}
void pr_fond(float t) { decor_fond(t); terrain_dessiner(); terrain_voile(); }
void pr_vallee(float t) { decor_vallee(t); decor_arbres(0); effets_vallee(t); decor_arbres(1); }
void pr_herbe(float dt, float t, const Foulee *l, int n) {      /* beaucoup de monde dans l'herbe : elle s'écarte une image sur deux */
	static float reste; static int image; reste += dt; if (n < 4 || (++image & 1)) { herbe_maj(reste, l, n); reste = 0; } herbe_dessiner(t);
}
void pr_air(float dt, float t) { effets_maj(dt, t); effets_dessiner(t); }
void pr_image(int lueur) { effets_image(lueur); }
u32 pr_brume(float dx, float dz) { return decor_brume(dx, dz); }
float pr_bord(float x, float z) { return terrain_bord(x, z); }
float pr_soleil(float x, float z) { return terrain_soleil(x, z); }
