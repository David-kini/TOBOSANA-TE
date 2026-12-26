/* gu_ps2.c : l'interface sceGu / sceGum du jeu PSP, refaite pour la PS2.
   L'EE écrit une liste DMA par image (deux tampons : il prépare une image pendant que le VU1 et le GS dessinent la précédente).
   VIF1 (PATH2) porte les registres du GS et les textures ; le VU1 (PATH1) transforme les sommets (vu1.vsm).
   Mémoire du GS (4 Mo) : deux images 512 x 448 en 32 bits, la profondeur en 16 bits, le reste (1,8 Mo) est un cache de textures. */
#include <kernel.h>
#include <malloc.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <graph.h>
#include <pspkernel.h>
#include <pspgu.h>
#include <pspgum.h>
#include "gu_base.h"
#include "gu_ps2.h"

#define LARG 640   /* un point calculé = un point du téléviseur */
#define HAUT 448
#define BLOC_FB (LARG * HAUT / 64)              /* blocs de 256 octets d'une image 32 bits */
#define BLOC_Z (2 * BLOC_FB)
#define BLOC_TEX (BLOC_Z + BLOC_FB / 2)
#define NB_BLOCS 16384
#define TAILLE_LISTE (768 * 1024)
#define TAILLE_MEM (320 * 1024)

extern u32 vu_debut[] __attribute__((section(".vutext"))), vu_fin[] __attribute__((section(".vutext")));
extern u32 vu_decor[] __attribute__((section(".vutext"))), vu_decor8[] __attribute__((section(".vutext"))), vu_dyn[] __attribute__((section(".vutext"))), vu_peau2[] __attribute__((section(".vutext"))), vu_peau4[] __attribute__((section(".vutext")));

#define REG(a) (*(volatile u32 *)(a))
#define D1_CHCR REG(0x10009000)
#define D1_QWC REG(0x10009020)
#define D1_TADR REG(0x10009030)
#define D_CTRL REG(0x1000e000)
#define D_STAT REG(0x1000e010)
#define VIF1_STAT REG(0x10003c00)
#define VIF1_FBRST REG(0x10003c10)
#define VIF1_ERR REG(0x10003c20)
#define GIF_CTRL REG(0x10003000)
#define GS64(a) (*(volatile u64 *)(a))
#define GS_PMODE GS64(0x12000000)
#define GS_DISPFB1 GS64(0x12000070)
#define GS_DISPLAY1 GS64(0x12000080)
#define GS_DISPFB2 GS64(0x12000090)
#define GS_DISPLAY2 GS64(0x120000a0)
#define GS_BGCOLOR GS64(0x120000e0)
#define GS_CSR GS64(0x12001000)

/* codes VIF */
#define V_NOP 0
#define V_STCYCL(cl, wl) (0x01000000 | (wl) << 8 | (cl))
#define V_OFFSET(o) (0x02000000 | (o))
#define V_BASE(b) (0x03000000 | (b))
#define V_ITOP(n) (0x04000000 | (n))
#define V_STMOD 0x05000000
#define V_FLUSHE 0x10000000
#define V_FLUSH 0x11000000
#define V_MSCAL(a) (0x14000000 | (a))
#define V_MSCNT 0x17000000
#define V_MPG(a, n) (0x4a000000 | ((n) & 255) << 16 | (a))
#define V_DIRECT(n) (0x50000000 | (n))
#define V_UNPACK(f, a, n) (0x60000000 | (f) << 24 | ((n) & 255) << 16 | (a))
#define U_TOPS 0x8000
#define U_SANS_SIGNE 0x4000
enum { F_V2_32 = 4, F_V3_32 = 8, F_V4_32 = 12, F_V4_8 = 14 };

/* registres du GS */
enum { R_PRIM, R_RGBAQ, R_ST, R_UV, R_XYZF2, R_XYZ2, R_TEX0, R_CLAMP = 8, R_TEX1 = 0x14, R_XYOFFSET = 0x18, R_PRMODECONT = 0x1a, R_MIPTBP1 = 0x34, R_MIPTBP2 = 0x36, R_TEXA = 0x3b, R_FOGCOL = 0x3d,
       R_TEXFLUSH = 0x3f, R_SCISSOR = 0x40, R_ALPHA = 0x42, R_DTHE = 0x45, R_COLCLAMP = 0x46, R_TEST = 0x47, R_PABE = 0x49, R_FBA = 0x4a, R_FRAME = 0x4c, R_ZBUF = 0x4e, R_BITBLTBUF = 0x50, R_TRXPOS, R_TRXREG, R_TRXDIR, R_FINISH = 0x61 };
#define TAG_AD(n) ((u64)(n) | 0x8000ull | 1ull << 60)          /* PACKED, 1 registre : A+D */

int gu_format_large, gu_pal; float gu_ky = 0.75f;
int gu_stat_chaine, gu_stat_envois, gu_stat_dessins; unsigned int gu_stat_cpu, gu_stat_gpu;
static int n_envois, n_dessins;

/* ------------------------------------------------------------------ liste DMA */
static u32 *listes[2]; static int li; static u32 *w, *tag; static u32 *deb;
static u8 *memoire; static int mem_pos;
static int dispo_a, en_cours;   /* image dessinée par la liste en cours ; une liste est partie */
#define NC(p) ((u32 *)((u32)(p) | 0x30000000))   /* écriture sans cache, accélérée */
#define PHYS(p) ((u32)(p) & 0x0fffffff)

static void tag_ouvrir(u32 v0, u32 v1) { tag = w; w[0] = 0x10000000; w[1] = 0; w[2] = v0; w[3] = v1; w += 4; }
static void aligner(int reste) { while ((((u32)w >> 2) & 3) != (u32)reste) *w++ = V_NOP; }   /* reste : rang du mot dans le quadruple */
static void tag_fermer(void) { aligner(0); u32 q = (w - tag - 4) >> 2; tag[0] = 0x10000000 | q; }
static void tag_ref(const void *p, int qwc, u32 v0, u32 v1) { tag_fermer(); w[0] = 0x30000000 | qwc; w[1] = PHYS(p); w[2] = v0; w[3] = v1; w += 4; tag_ouvrir(0, 0); }
static inline void mot64(u64 v) { w[0] = (u32)v; w[1] = (u32)(v >> 32); w += 2; }
static inline void ad(int r, u64 v) { mot64(v); w[0] = r; w[1] = 0; w += 2; }
static u32 *direct_code;
static void direct_ouvrir(void) { aligner(3); direct_code = w; *w++ = V_NOP; }
static void direct_fermer(void) { *direct_code = V_DIRECT((w - direct_code - 1) >> 2); }
static int place(int octets) { return (u8 *)w - (u8 *)deb + octets < TAILLE_LISTE - 4096; }

/* ------------------------------------------------------------------ état demandé par le jeu */
static u8 etat[GU_NB_ETATS];
static int bl_op = 1, zmasque, zdecal, at_ref = 128, at_f = GU_GREATER; static float fog_a, fog_b; static u32 fog_c;
static struct { int psm, fonc, niv, w[7], h[7]; const void *px[7]; int cc, min, mag, wu, wv; float su, sv, ou, ov, biais; const u32 *clut; } tx = {.su = 1, .sv = 1};
static float dir[3][3], coul[3][3], amb[3];
static ScePspFMatrix4 mats[4]; static int mat_c; static float pv[16]; static int pv_change = 1;   /* pv : colonnes, projection x vue, mise à l'échelle de la bande de garde */
#define GARDE_X 6.2f   /* moins de 2048 / (LARG / 2) = 6,4 */
#define GARDE_Y 8.6f

/* ce que le GS a déjà reçu */
static u64 gs_ant[8]; static int gs_connu;
static int sale = 1;   /* un réglage a changé depuis le dernier dessin 3D */

/* ------------------------------------------------------------------ mémoire de textures */
typedef struct { const void *cle; int bloc, nb, bp[7], bw[7], niv; } EntTex;
#define MAX_ENT 160
static EntTex ent[MAX_ENT]; static int nb_ent, tete;
#define NB_CLUT 64
static const u32 *clut_cle[NB_CLUT]; static int clut_rang; static int bloc_clut, bloc_deb;

void ps2_ecrit(const void *p, unsigned int n) {
	if (!p) { FlushCache(0); return; }
	SyncDCache((void *)p, (u8 *)p + n - 1);
	for (int i = 0; i < NB_CLUT; i++) if ((const u8 *)clut_cle[i] >= (const u8 *)p && (const u8 *)clut_cle[i] < (const u8 *)p + n) clut_cle[i] = 0;   /* palette refaite (climat) */
	for (int i = 0; i < nb_ent; i++) if (ent[i].cle == p) ent[i].cle = (void *)1;
}
void gu_vram_reset(void) { gu_attendre(); nb_ent = 0; tete = bloc_deb; memset(clut_cle, 0, sizeof clut_cle); }
void *gu_vram_texture(unsigned int n) { (void)n; return 0; }
unsigned int gu_vram_libre(void) { return 0; }
void gu_swizzle8(unsigned char *out, const unsigned char *in, unsigned int l, unsigned int h) { memcpy(out, in, l * h); }   /* le GS range lui-même les pixels à l'envoi */

static int blocs_t8(int l, int h) {
	if (l >= 128) return ((l + 127) / 128) * ((h + 63) / 64) * 32;
	if (h <= 64) { int n = l * h / 256; return n < 1 ? 1 : n; }
	return ((h + 63) / 64) * 32;
}
static int blocs_32(int l, int h) { return ((l + 63) / 64) * ((h + 31) / 32) * 32; }

static void envoyer(const void *px, int psm, int bp, int bw, int l, int h, int octets) {   /* image en mémoire principale -> GS, par la liste (l'ordre est respecté) */
	int q = octets >> 4;
	direct_ouvrir();
	mot64(TAG_AD(4)); mot64(0x0e);
	ad(R_BITBLTBUF, (u64)bp << 32 | (u64)bw << 48 | (u64)psm << 56); ad(R_TRXPOS, 0); ad(R_TRXREG, (u64)l | (u64)h << 32); ad(R_TRXDIR, 0);
	mot64((u64)q | 0x8000ull | 2ull << 58); mot64(0);
	direct_fermer();
	if (px) tag_ref(px, q, V_NOP, V_DIRECT(q));
	n_envois += octets;
}
/* clut : 256 couleurs ABGR de la PSP -> ordre CSM1 du GS, alpha 0-128 */
static int clut_charger(const u32 *c) {
	for (int i = 0; i < NB_CLUT; i++) if (clut_cle[i] == c) return bloc_clut + i * 4;
	int k = clut_rang; clut_rang = (clut_rang + 1) % NB_CLUT; clut_cle[k] = c;
	envoyer(0, 0, bloc_clut + k * 4, 1, 16, 16, 1024);
	tag_fermer(); tag_ouvrir(V_NOP, V_DIRECT(64));
	for (int i = 0; i < 256; i++) { int j = (i & 0xe7) | (i & 8) << 1 | (i & 16) >> 1; u32 v = c[j]; *w++ = (v & 0xffffff) | (((v >> 24) + 1) >> 1) << 24; }
	return bloc_clut + k * 4;
}
static const EntTex *tex_charger(void) {
	const void *cle = tx.px[0]; int t8 = tx.psm == GU_PSM_T8, niv = tx.niv + 1;
	for (int i = 0; i < nb_ent; i++) if (ent[i].cle == cle && ent[i].niv >= niv) return &ent[i];
	EntTex e; e.cle = cle; e.niv = niv; e.nb = 0;
	for (int l = 0; l < niv; l++) { e.bp[l] = e.nb; int bw = (tx.w[l] + 63) / 64; if (t8) { if (bw < 2) bw = 2; bw += bw & 1; } e.bw[l] = bw; e.nb += t8 ? blocs_t8(tx.w[l], tx.h[l]) : blocs_32(tx.w[l], tx.h[l]); }
	int al = (tete + 31) & ~31; if (al + e.nb > NB_BLOCS) al = bloc_deb;   /* anneau : la place la plus ancienne est reprise */
	e.bloc = al; tete = al + e.nb;
	int m = 0; for (int i = 0; i < nb_ent; i++) if (ent[i].cle != (void *)1 && ent[i].cle != cle && (ent[i].bloc >= tete || ent[i].bloc + ent[i].nb <= al)) ent[m++] = ent[i];
	nb_ent = m; if (nb_ent == MAX_ENT) { memmove(ent, ent + 1, sizeof(EntTex) * (MAX_ENT - 1)); nb_ent--; }
	for (int l = 0; l < niv; l++) {
		e.bp[l] += al; int n = tx.w[l] * tx.h[l];
		if (t8) envoyer(tx.px[l], 0x13, e.bp[l], e.bw[l], tx.w[l], tx.h[l], n);
		else {   /* 4444, 5650 ou 8888 : convertis en 32 bits dans la liste, par bandes */
			const u16 *s = tx.px[l]; const u32 *s4 = tx.px[l]; int fait = 0;
			envoyer(0, 0, e.bp[l], e.bw[l], tx.w[l], tx.h[l], n * 4);
			while (fait < n) {
				int q = n - fait > 16384 ? 16384 : n - fait; tag_fermer(); tag_ouvrir(V_NOP, V_DIRECT(q / 4));
				for (int i = 0; i < q; i++, fait++) {
					if (tx.psm == GU_PSM_4444) { u32 v = s[fait]; *w++ = (v & 15) * 17 | (v >> 4 & 15) * 17 << 8 | (v >> 8 & 15) * 17 << 16 | (((v >> 12) * 128 + 7) / 15) << 24; }
					else if (tx.psm == GU_PSM_5650) { u32 v = s[fait]; *w++ = (v & 31) << 3 | (v >> 5 & 63) << 10 | (v >> 11) << 19 | 0x80000000; }
					else { u32 v = s4[fait]; *w++ = (v & 0xffffff) | (((v >> 24) + 1) >> 1) << 24; }
				}
			}
		}
	}
	ent[nb_ent++] = e; return &ent[nb_ent - 1];
}

/* ------------------------------------------------------------------ registres du GS : seulement ce qui a changé */
static int log2i(int v) { int n = 0; while ((1 << n) < v) n++; return n; }
/* renvoie les bits TME, FGE et ABE de PRIM */
static int niveau_k(float densite) {   /* niveau de détail = log2(distance) + K, un tiers de niveau plus fin que le calcul (image plus nette) ; K vient du nombre de texels par mètre ; log2 approché, au quart de niveau */
	union { float f; u32 i; } b = {densite * (1 / 300.0f)}; int ex = (int)(b.i >> 23) - 127; b.i = (b.i & 0x7fffff) | 0x3f800000;
	int k = (int)((ex + (b.f - 1) * (1.3465f - 0.3465f * (b.f - 1)) + tx.biais) * 4 + 999.0f) * 4 - 4000; return k < -2047 ? -2047 : k > 2047 ? 2047 : k;
}
static int regler_gs(float densite, int plat) {
	static int prim_av, ki_av, dens_av; int ki = 0, avec = densite > 0; if (!plat && avec && tx.niv > 0) ki = niveau_k(densite);
	if (!sale && !plat && gs_connu && ki == ki_av && avec == dens_av) return prim_av;   /* même matière que le dessin précédent : rien à envoyer, pas d'attente du VU1 */
	u64 r[8]; int prim = 0; static const u8 num[8] = {R_TEX0, R_TEX1, R_CLAMP, R_MIPTBP1, R_TEST, R_ALPHA, R_ZBUF, R_FOGCOL};
	int tex = etat[GU_TEXTURE_2D] && tx.px[0]; memcpy(r, gs_ant, sizeof r); r[1] &= ~0ull;
	int avant = n_envois; tag_fermer(); tag_ouvrir(V_FLUSH, V_NOP);   /* tout ce que le VU1 a envoyé est dessiné avant de changer quoi que ce soit */
	if (tex) {
		const EntTex *e = tex_charger(); int cb = tx.psm == GU_PSM_T8 && tx.clut ? clut_charger(tx.clut) : 0; prim |= 1 << 4;
		int t8 = tx.psm == GU_PSM_T8, mip = tx.niv > 0 && !plat && densite > 0;
		r[0] = (u64)e->bp[0] | (u64)e->bw[0] << 14 | (u64)(t8 ? 0x13 : 0) << 20 | (u64)log2i(tx.w[0]) << 26 | (u64)log2i(tx.h[0]) << 30 | (u64)(tx.cc == GU_TCC_RGBA) << 34 | (u64)(tx.fonc == GU_TFX_REPLACE) << 35 | (u64)cb << 37 | (t8 ? 1ull << 61 : 0);
		int lin = tx.mag == GU_LINEAR; r[1] = (u64)lin << 5 | (u64)lin << 6;
		if (mip) {
			int mx = tx.niv > 3 ? 3 : tx.niv;
			r[1] = (u64)mx << 2 | 1ull << 5 | 4ull << 6 | (u64)(ki & 0xfff) << 32;
			r[3] = 0; for (int l = 1; l <= mx; l++) r[3] |= ((u64)e->bp[l] | (u64)e->bw[l] << 14) << (20 * (l - 1));
		}
		r[2] = (u64)(tx.wu == GU_CLAMP) | (u64)(tx.wv == GU_CLAMP) << 2;
	}
	int zt = etat[GU_DEPTH_TEST] ? 2 : 1;
	r[4] = (etat[GU_ALPHA_TEST] ? 1ull | 6ull << 1 | (u64)(at_ref / 2) << 4 : 0) | 1ull << 16 | (u64)zt << 17;
	if (etat[GU_BLEND]) { prim |= 1 << 6; r[5] = bl_op ? 0x44 : 0x48; }
	r[6] = (u64)(BLOC_Z / 32) | 0xaull << 24 | (u64)(zmasque || !etat[GU_DEPTH_TEST]) << 32;
	if (etat[GU_FOG] && !plat) { prim |= 1 << 5; r[7] = fog_c & 0xffffff; }
	int n = 0; for (int i = 0; i < 8; i++) if (!gs_connu || r[i] != gs_ant[i]) n++;
	int envoi = n_envois != avant;
	if (n || envoi) {
		direct_ouvrir(); mot64(TAG_AD(n + envoi)); mot64(0x0e);
		if (envoi) ad(R_TEXFLUSH, 0);
		for (int i = 0; i < 8; i++) if (!gs_connu || r[i] != gs_ant[i]) ad(num[i], r[i]);
		direct_fermer(); memcpy(gs_ant, r, sizeof r); gs_connu = 1;
	}
	sale = plat; prim_av = prim; ki_av = ki; dens_av = avec; return prim;
}

/* ------------------------------------------------------------------ matrices */
static void mul(ScePspFMatrix4 *r, const ScePspFMatrix4 *a, const ScePspFMatrix4 *b) {
	ScePspFMatrix4 t; const float *A = (const float *)a, *B = (const float *)b; float *T = (float *)&t;
	for (int c = 0; c < 4; c++) for (int l = 0; l < 4; l++) T[c * 4 + l] = A[l] * B[c * 4] + A[4 + l] * B[c * 4 + 1] + A[8 + l] * B[c * 4 + 2] + A[12 + l] * B[c * 4 + 3];
	*r = t;
}
void gumLoadIdentity(ScePspFMatrix4 *m) { memset(m, 0, sizeof *m); m->x.x = m->y.y = m->z.z = m->w.w = 1; }
static int version;   /* change avec les matrices, les lumières et la brume */
static int mod_neutre;   /* la matrice du modèle est l'identité (décor) */
#define TOUCHE() (version++, mat_c != GU_MODEL ? (pv_change = 1) : (mod_neutre = 0))
void sceGumMatrixMode(int m) { mat_c = m; }
void sceGumLoadIdentity(void) { gumLoadIdentity(&mats[mat_c]); TOUCHE(); if (mat_c == GU_MODEL) mod_neutre = 1; }
void sceGumLoadMatrix(const ScePspFMatrix4 *m) { mats[mat_c] = *m; TOUCHE(); }
void sceGumTranslate(const ScePspFVector3 *t) { ScePspFMatrix4 *m = &mats[mat_c]; m->w.x += m->x.x * t->x + m->y.x * t->y + m->z.x * t->z; m->w.y += m->x.y * t->x + m->y.y * t->y + m->z.y * t->z; m->w.z += m->x.z * t->x + m->y.z * t->y + m->z.z * t->z; TOUCHE(); }
void sceGumScale(const ScePspFVector3 *s) { ScePspFMatrix4 *m = &mats[mat_c]; float *f = (float *)m; for (int i = 0; i < 4; i++) { f[i] *= s->x; f[4 + i] *= s->y; f[8 + i] *= s->z; } TOUCHE(); }
static void tourner(int a, int b, float an) { float *f = (float *)&mats[mat_c], c = cosf(an), s = sinf(an); for (int i = 0; i < 4; i++) { float p = f[a * 4 + i], q = f[b * 4 + i]; f[a * 4 + i] = p * c + q * s; f[b * 4 + i] = q * c - p * s; } TOUCHE(); }
void sceGumRotateX(float a) { tourner(1, 2, a); }
void sceGumRotateY(float a) { tourner(2, 0, a); }
void sceGumRotateZ(float a) { tourner(0, 1, a); }
void sceGumPerspective(float fov, float aspect, float pres, float loin) {
	ScePspFMatrix4 p; memset(&p, 0, sizeof p); float f = 1 / tanf(fov * 0.5f * 3.14159265f / 180);
	p.x.x = f / aspect; p.y.y = f * (gu_format_large ? 1 : 0.75f); p.z.z = (loin + pres) / (pres - loin); p.w.z = 2 * loin * pres / (pres - loin); p.z.w = -1;
	mul(&mats[mat_c], &mats[mat_c], &p); TOUCHE();
}
void sceGumLookAt(ScePspFVector3 *o, ScePspFVector3 *v, ScePspFVector3 *h) {
	float f[3] = {v->x - o->x, v->y - o->y, v->z - o->z}, l = 1 / (sqrtf(f[0] * f[0] + f[1] * f[1] + f[2] * f[2]) + 1e-9f); for (int i = 0; i < 3; i++) f[i] *= l;
	float s[3] = {f[1] * h->z - f[2] * h->y, f[2] * h->x - f[0] * h->z, f[0] * h->y - f[1] * h->x}; l = 1 / (sqrtf(s[0] * s[0] + s[1] * s[1] + s[2] * s[2]) + 1e-9f); for (int i = 0; i < 3; i++) s[i] *= l;
	float u[3] = {s[1] * f[2] - s[2] * f[1], s[2] * f[0] - s[0] * f[2], s[0] * f[1] - s[1] * f[0]};
	ScePspFMatrix4 m = {{s[0], u[0], -f[0], 0}, {s[1], u[1], -f[1], 0}, {s[2], u[2], -f[2], 0}, {0, 0, 0, 1}};
	mul(&mats[mat_c], &mats[mat_c], &m); ScePspFVector3 t = {-o->x, -o->y, -o->z}; sceGumTranslate(&t); TOUCHE();
}
static void projeter_vue(void) {   /* projection x vue x modèle, colonnes prêtes pour le VU1 */
	if (pv_change) {
		ScePspFMatrix4 t; mul(&t, &mats[GU_PROJECTION], &mats[GU_VIEW]); memcpy(pv, &t, sizeof pv); pv_change = 0;
		for (int c = 0; c < 4; c++) { pv[c * 4] /= GARDE_X; pv[c * 4 + 1] /= GARDE_Y; }
	}
}
static void projection(float *out) { projeter_vue(); mul((ScePspFMatrix4 *)out, (const ScePspFMatrix4 *)pv, &mats[GU_MODEL]);
}

/* ------------------------------------------------------------------ dessin par le VU1 */
static u32 adr_prog[NB_PROG];
static void vecteur(float a, float b, float c, float d) { float *f = (float *)w; f[0] = a; f[1] = b; f[2] = c; f[3] = d; w += 4; }
/* prim : 1 ligne, 4 bande de triangles ; k_coul : multiplicateur de couleur du microprogramme */
static void constantes(int prog, int prim, const float *m, float eu, float ev, float densite, float k_coul) {
	int p = regler_gs(densite, 0) | prim | 1 << 3;
	/* les morceaux d'un même personnage partagent matrice et lumières : elles restent dans la mémoire du VU1 */
	static int peau_version = -1; static float peau_k; int court = prog >= PROG_PEAU2 && peau_version == version && peau_k == k_coul; if (prog >= PROG_PEAU2) { peau_version = version; peau_k = k_coul; } else peau_version = -1;
	*w++ = V_FLUSHE;   /* le programme précédent lit encore ces constantes */
	if (court) {
		aligner(2); *w++ = V_STCYCL(4, 4); *w++ = V_UNPACK(F_V4_32, 6, 2); vecteur(eu * tx.su, ev * tx.sv, 255, k_coul);
		mot64(0x8000ull | 1ull << 46 | (u64)p << 47 | 3ull << 60); mot64(0x412); *w++ = V_MSCAL(adr_prog[prog]); n_dessins++; return;
	}
	aligner(2); int n = prog >= PROG_PEAU2 ? 16 : 8;
	*w++ = V_STCYCL(4, 4); *w++ = V_UNPACK(F_V4_32, 0, n);
	memcpy(w, m, 64); w += 16;
	vecteur(LARG / 2 * GARDE_X, -HAUT / 2 * GARDE_Y, -32767.5f, etat[GU_FOG] ? -255 * fog_b : 0);
	vecteur(2048, 2048, 32767.5f + zdecal, etat[GU_FOG] ? 255 * fog_a : 255);
	vecteur(eu * tx.su, ev * tx.sv, 255, k_coul);
	mot64(0x8000ull | 1ull << 46 | (u64)p << 47 | 3ull << 60); mot64(0x412);
	if (n == 16) {
		int nl = etat[GU_LIGHTING]; ScePspFMatrix4 *mo = &mats[GU_MODEL]; const float *f = (const float *)mo; float d[3][3];
		for (int i = 0; i < 3; i++) { float s = 0; for (int c = 0; c < 3; c++) { d[i][c] = f[c * 4] * dir[i][0] + f[c * 4 + 1] * dir[i][1] + f[c * 4 + 2] * dir[i][2]; s += d[i][c] * d[i][c]; } s = nl ? 1 / (127.0f * sqrtf(s) + 1e-6f) : 0; for (int c = 0; c < 3; c++) d[i][c] *= s; }   /* lumières ramenées dans le repère du modèle */
		for (int c = 0; c < 3; c++) vecteur(d[0][c], d[1][c], d[2][c], 0);
		for (int i = 0; i < 3; i++) vecteur(coul[i][0] * k_coul, coul[i][1] * k_coul, coul[i][2] * k_coul, 0);
		if (nl) vecteur(amb[0] * k_coul, amb[1] * k_coul, amb[2] * k_coul, 0); else vecteur(k_coul, k_coul, k_coul, 0);
		vecteur(k_coul, 0, 0, 0);
	}
	*w++ = V_MSCAL(adr_prog[prog]); n_dessins++;
}
void gu_decor(int prog, const void *paquet, int qwc, const float centre[3], float s, float eu, float ev, float densite, int prim) {
	if (!qwc || !place(4096)) return;
	if (mod_neutre) {   /* décor : seulement un décalage et une échelle */
		float M[16]; projeter_vue(); for (int l = 0; l < 4; l++) { M[l] = pv[l] * s; M[4 + l] = pv[4 + l] * s; M[8 + l] = pv[8 + l] * s; M[12 + l] = pv[l] * centre[0] + pv[4 + l] * centre[1] + pv[8 + l] * centre[2] + pv[12 + l]; }
		constantes(prog, prim, M, eu, ev, densite, (etat[GU_TEXTURE_2D] ? 128.0f : 255.0f) / 248.0f); tag_ref(paquet, qwc, V_NOP, V_NOP); return;
	}
	ScePspFMatrix4 garde = mats[GU_MODEL], *m = &mats[GU_MODEL]; float M[16]; int mc = mat_c; mat_c = GU_MODEL;
	ScePspFVector3 t = {centre[0], centre[1], centre[2]}, e = {s, s, s}; sceGumTranslate(&t); sceGumScale(&e); projection(M); *m = garde; mat_c = mc;
	constantes(prog, prim, M, eu, ev, densite, (etat[GU_TEXTURE_2D] ? 128.0f : 255.0f) / 248.0f);
	tag_ref(paquet, qwc, V_NOP, V_NOP);
}
void gu_peau(int prog, const void *paquet, int qwc, int nb_os, const float (*os)[12], float s, float euv, float densite) {
	if (!qwc || !place(8192)) return;
	float M[16]; projection(M); constantes(prog, 4, M, euv, euv, densite, (etat[GU_TEXTURE_2D] ? 128.0f : 255.0f) / 248.0f);
	*w++ = V_FLUSHE; *w++ = V_STCYCL(4, 4); *w++ = V_UNPACK(F_V3_32, 16, nb_os * 4);
	float *f = (float *)w; const float kp = 1 / 128.0f, ks = kp * s;   /* les poids vont de 0 à 128, les positions sont des entiers */
	for (int i = 0; i < nb_os; i++) { const float *a = os[i];
		f[0] = a[0] * ks; f[1] = a[4] * ks; f[2] = a[8] * ks; f[3] = a[1] * ks; f[4] = a[5] * ks; f[5] = a[9] * ks; f[6] = a[2] * ks; f[7] = a[6] * ks; f[8] = a[10] * ks; f[9] = a[3] * kp; f[10] = a[7] * kp; f[11] = a[11] * kp; f += 12; }
	w = (u32 *)f; tag_ref(paquet, qwc, V_NOP, V_NOP);
}

/* ------------------------------------------------------------------ sceGuDrawArray : petits dessins préparés à chaque image */
void *sceGuGetMemory(int n) { n = (n + 15) & ~15; if (mem_pos + n > TAILLE_MEM) mem_pos = 0; void *r = memoire + mem_pos; mem_pos += n; return r; }
typedef struct { float u, v; u32 c; float x, y, z; } Som;
static inline u32 coul_gs(u32 c, int tex) { u32 a = ((c >> 24) + 1) >> 1; return tex ? (c >> 1 & 0x7f7f7f) | a << 24 : (c & 0xffffff) | a << 24; }

/* un téléviseur cache le bord de l'image : les écritures et les cadres sont ramenés de 6 % vers le centre ; ce qui touche le bord (fonds, voiles) y reste */
static inline float zone_sure(float v, float max, int petit) { return !petit && (v <= 0 || v >= max) ? v : v * 0.94f + max * 0.03f; }
static void dessin_2d(int prim, const Som *s, int n, int tex) {
	static const u8 gp[] = {0, 1, 2, 3, 4, 5, 6}; int p = regler_gs(0, 1);
	int fait = 0, pas = prim == GU_SPRITES ? 2 : 1, gd = prim == GU_TRIANGLES || prim == GU_TRIANGLE_STRIP || prim == GU_TRIANGLE_FAN;
	const float kx = LARG / 480.0f * 16, ky = HAUT / 272.0f * 16, ox = (2048 - LARG / 2) * 16, oy = (2048 - HAUT / 2) * 16;
	(void)pas;
	while (fait < n) {
		int m = n - fait > 1200 ? 1200 : n - fait; if (!place(m * 24 + 256)) return;
		direct_ouvrir();
		mot64((u64)1 | 1ull << 60); mot64(0x0e); ad(R_PRIM, p | gp[prim] | (gd ? 8 : 0) | (tex ? 1 << 8 : 0));   /* le champ PRIM d'une étiquette ne sert qu'en mode PACKED */
		mot64((u64)m | 0x8000ull | 1ull << 58 | 3ull << 60); mot64(R_RGBAQ | R_UV << 4 | R_XYZ2 << 8);
		for (int i = 0; i < m; i++, fait++) {
			const Som *q = &s[fait], *a = prim == GU_SPRITES ? &s[fait ^ 1] : q; int petit = prim == GU_SPRITES && fabsf(a->x - q->x) < 60 && fabsf(a->y - q->y) < 60;   /* lettres et icônes : jamais étirées */
			mot64((u64)coul_gs(q->c, tex) | (u64)0x3f800000 << 32);
			int u = (int)(q->u * 16), v = (int)(q->v * 16); mot64((u64)(u & 0x3fff) | (u64)(v & 0x3fff) << 16);
			mot64((u64)((int)(zone_sure(q->x, 480, petit) * kx + ox) & 0xffff) | (u64)((int)(zone_sure(q->y, 272, petit) * ky + oy) & 0xffff) << 16);
		}
		aligner(0); direct_fermer();
	}
}
/* un lot de sommets flottants : positions, coordonnées de texture (et drapeau « pas de triangle ici »), couleurs */
static void lot_dyn(const Som *s, const u8 *cache, int n, int tex) {
	int m = (n + 3) & ~3; aligner(0);
	*w++ = V_STCYCL(3, 1); *w++ = V_UNPACK(F_V3_32, U_TOPS | 0, m); float *f = (float *)w;
	for (int i = 0; i < m; i++) { const Som *q = &s[i < n ? i : n - 1]; *f++ = q->x; *f++ = q->y; *f++ = q->z; }
	w = (u32 *)f; *w++ = V_UNPACK(F_V3_32, U_TOPS | 1, m);
	for (int i = 0; i < m; i++) { const Som *q = &s[i < n ? i : n - 1]; ((float *)w)[0] = q->u * tx.su + tx.ou; ((float *)w)[1] = q->v * tx.sv + tx.ov; w[2] = i < n ? cache[i] : 1; w += 3; }
	*w++ = V_UNPACK(F_V4_8, U_TOPS | U_SANS_SIGNE | 2, m);
	for (int i = 0; i < m; i++) *w++ = coul_gs(s[i < n ? i : n - 1].c, tex);
	*w++ = V_ITOP(m); *w++ = V_MSCNT;
}
void gu_bandes(const void *sommets, const unsigned char *cache, int n, float densite) {
	const Som *s = sommets; int tex = etat[GU_TEXTURE_2D] && tx.px[0]; float M[16]; if (!place(16384)) return; projection(M); constantes(PROG_DYN, 4, M, 1, 1, densite, 1);
	for (int i = 0; i + 2 < n; i += 70) { int q = n - i > 72 ? 72 : n - i; u8 c[72]; memcpy(c, cache + i, q); c[0] = c[1] = 1; int vu = 0; for (int k = 2; k < q; k++) vu |= !c[k]; if (vu) { if (!place(8192)) return; lot_dyn(s + i, c, q, tex); } }
}
void sceGuDrawArray(int prim, int type, int n, const void *index, const void *sommets) {
	if (n <= 0) return;
	static Som t[72 + 4]; static u8 ca[76]; const u16 *ix = index; int tf = type & 3, vf = type >> 7 & 3, cf = type >> 2 & 7, tex = tf && etat[GU_TEXTURE_2D] && tx.px[0];
	int o_c = tf == 3 ? 8 : tf == 2 ? 4 : 0, o_v = o_c + (cf == 7 ? 4 : 2), pas = o_v + (vf == 3 ? 12 : 6); if (cf == 7) pas = (pas + 3) & ~3;
	const u8 *b = sommets;
#define LIRE(d, k) { const u8 *p_ = b + pas * (ix ? ix[k] : (k)); Som *d_ = (d); if (tf == 3) { d_->u = ((const float *)p_)[0]; d_->v = ((const float *)p_)[1]; } else d_->u = d_->v = 0; d_->c = *(const u32 *)(p_ + o_c); \
	if (vf == 3) { const float *q_ = (const float *)(p_ + o_v); d_->x = q_[0]; d_->y = q_[1]; d_->z = q_[2]; } else { const s16 *q_ = (const s16 *)(p_ + o_v); d_->x = q_[0]; d_->y = q_[1]; d_->z = q_[2]; } }
	if (type & GU_TRANSFORM_2D) {
		int m = prim == GU_TRIANGLES ? 72 : prim == GU_SPRITES ? 72 : n;
		if (m > 72) { static Som g[256]; if (n > 256) n = 256; for (int i = 0; i < n; i++) LIRE(&g[i], i); dessin_2d(prim, g, n, tex); return; }
		for (int i = 0; i < n; i += m) { int q = n - i < m ? n - i : m; for (int k = 0; k < q; k++) LIRE(&t[k], i + k); dessin_2d(prim, t, q, tex); }
		return;
	}
	if (!place(16384)) return;
	float dens = 0; if (tex && tx.niv) { Som q[2]; LIRE(&q[0], 0); LIRE(&q[1], 1); float du = (q[1].u - q[0].u) * tx.w[0], dv = (q[1].v - q[0].v) * tx.h[0], x = q[1].x - q[0].x, y = q[1].y - q[0].y, z = q[1].z - q[0].z; dens = sqrtf((du * du + dv * dv) / (x * x + y * y + z * z + 1e-6f)); }
	int lignes = prim == GU_LINES || prim == GU_LINE_STRIP; float M[16]; projection(M); constantes(PROG_DYN, lignes ? 2 : 4, M, 1, 1, dens, 1);
	int k = 0;
	if (prim == GU_TRIANGLES || prim == GU_LINES) {
		int c = lignes ? 2 : 3;
		for (int i = 0; i < n - n % c; i++) { LIRE(&t[k], i); ca[k] = i % c < c - 1; if (++k == 72) { if (!place(8192)) return; lot_dyn(t, ca, k, tex); k = 0; } }
	} else if (prim == GU_TRIANGLE_FAN) {
		for (int i = 2; i < n; i++) { LIRE(&t[k], 0); LIRE(&t[k + 1], i - 1); LIRE(&t[k + 2], i); ca[k] = ca[k + 1] = 1; ca[k + 2] = 0; k += 3; if (k == 72) { if (!place(8192)) return; lot_dyn(t, ca, k, tex); k = 0; } }
	} else {
		int d = lignes ? 1 : 2;
		for (int i = 0; i < n; i++) {
			if (k == 72) { lot_dyn(t, ca, k, tex); for (int j = 0; j < d; j++) LIRE(&t[j], i - d + j); ca[0] = ca[1] = 1; k = d; }
			LIRE(&t[k], i); ca[k] = i < d; k++;
		}
	}
	if (k) lot_dyn(t, ca, k, tex);
}

/* ------------------------------------------------------------------ réglages simples */
void sceGuEnable(int e) { if (!etat[e]) { etat[e] = 1; sale = 1; if (e == GU_LIGHTING || e == GU_FOG) version++; } }
void sceGuDisable(int e) { if (etat[e]) { etat[e] = 0; sale = 1; if (e == GU_LIGHTING || e == GU_FOG) version++; } }
void sceGuBlendFunc(int op, int s, int d, unsigned int fs, unsigned int fd) { sale = 1; (void)op; (void)s; (void)fs; (void)fd; bl_op = d == GU_ONE_MINUS_SRC_ALPHA; }
void sceGuAlphaFunc(int f, int r, int m) { sale = 1; (void)m; at_f = f; at_ref = r; }
void sceGuDepthMask(int m) { sale = 1; zmasque = m; }
void sceGuDepthOffset(int o) { sale = 1; version++; zdecal = o; }
void sceGuFog(float p, float l, unsigned int c) { sale = 1; version++; fog_b = 1 / (l - p); fog_a = l * fog_b; fog_c = c; }
void sceGuTexMode(int psm, int niv, int a, int s) { sale = 1; (void)a; (void)s; tx.psm = psm; tx.niv = niv > 6 ? 6 : niv; }
void sceGuTexImage(int l, int lw, int h, int bw, const void *px) { sale = 1; (void)bw; if (l < 7) { tx.w[l] = lw; tx.h[l] = h; tx.px[l] = px; } }
void sceGuTexFunc(int f, int cc) { sale = 1; tx.fonc = f; tx.cc = cc; }
void sceGuTexFilter(int mi, int ma) { sale = 1; tx.min = mi; tx.mag = ma; }
void sceGuTexWrap(int u, int v) { sale = 1; tx.wu = u; tx.wv = v; }
void sceGuTexScale(float u, float v) { sale = 1; tx.su = u; tx.sv = v; }
void sceGuTexOffset(float u, float v) { sale = 1; tx.ou = u; tx.ov = v; }
void sceGuTexLevelMode(int m, float b) { sale = 1; (void)m; tx.biais = b; }
void sceGuClutLoad(int b, const void *c) { sale = 1; (void)b; tx.clut = c; }
static void rgb(float *o, u32 c) { o[0] = (c & 255) / 255.0f; o[1] = (c >> 8 & 255) / 255.0f; o[2] = (c >> 16 & 255) / 255.0f; }
void sceGuLight(int i, int t, int c, const ScePspFVector3 *p) { (void)t; (void)c; version++; if (i > 2) return; float l = 1 / (sqrtf(p->x * p->x + p->y * p->y + p->z * p->z) + 1e-9f); dir[i][0] = p->x * l; dir[i][1] = p->y * l; dir[i][2] = p->z * l; }
void sceGuLightColor(int i, int c, unsigned int v) { version++; if (i < 3 && c == GU_DIFFUSE) rgb(coul[i], v); }
void sceGuAmbient(unsigned int c) { version++; rgb(amb, c); }

/* ------------------------------------------------------------------ images */
static void effacer(int couleur, u32 c) {   /* rectangles de 64 pixels : le GS les remplit plus vite qu'un seul grand */
	direct_ouvrir(); int nb = LARG / 64;
	mot64(TAG_AD(4 + nb * 2 + 2)); mot64(0x0e);
	ad(R_TEST, 1ull << 16 | 1ull << 17); ad(R_ZBUF, (u64)(BLOC_Z / 32) | 0xaull << 24); ad(R_FRAME, (u64)(dispo_a * BLOC_FB / 32) | (u64)(LARG / 64) << 16 | (couleur ? 0 : 0xffffffffull << 32));
	ad(R_PRIM, 6); ad(R_RGBAQ, (c & 0xffffff) | 0x80000000ull);
	for (int i = 0; i < nb; i++) { ad(R_XYZ2, (u64)((2048 - LARG / 2 + i * 64) * 16) | (u64)((2048 - HAUT / 2) * 16) << 16); ad(R_XYZ2, (u64)((2048 - LARG / 2 + i * 64 + 64) * 16) | (u64)((2048 + HAUT / 2) * 16) << 16); }
	ad(R_FRAME, (u64)(dispo_a * BLOC_FB / 32) | (u64)(LARG / 64) << 16);
	direct_fermer(); gs_connu = 0;
}
static u32 ciel_c;
void sceGuClear(int q) { if (q & GU_DEPTH_BUFFER_BIT) { tag_fermer(); tag_ouvrir(V_FLUSH, V_NOP); effacer(q & GU_COLOR_BUFFER_BIT, ciel_c); } }

void gu_attendre(void) { if (!en_cours) return; while (D1_CHCR & 0x100) ; u32 g = 0; while (!(GS_CSR & 2) && ++g < 20000000) ; }

int gu_image_douce;   /* option « Image » */
static void montrer(int k) {
	/* image douce : deux lectures décalées d'une ligne et mélangées à moitié, moins de scintillement sur un vieux téléviseur, mais plus flou ; image nette : la même ligne deux fois */
	u64 fb = (u64)(k * BLOC_FB / 32) | (u64)(LARG / 64) << 9; GS_DISPFB1 = fb | (gu_image_douce ? 1ull << 43 : 0); GS_DISPFB2 = fb;
}

void gu_demarrer(void) {
	for (int i = 0; i < 2; i++) { u8 *p = memalign(64, TAILLE_LISTE); SyncDCache(p, p + TAILLE_LISTE); listes[i] = NC(p); }
	memoire = memalign(64, TAILLE_MEM); bloc_clut = BLOC_TEX; bloc_deb = BLOC_TEX + NB_CLUT * 4; tete = bloc_deb;
	for (int i = 0; i < 4; i++) gumLoadIdentity(&mats[i]);
	/* sortie vidéo : 50 Hz si la console est européenne, sinon 60 Hz ; 448 lignes entrelacées */
	GS_CSR = 0x200; asm volatile("sync.p"); GsPutIMR(0xff00);
	SetGsCrt(1, gu_pal ? 3 : 2, 0);
	GS_PMODE = 3 | 1 << 2 | 1 << 5 | 0x80ull << 8;
	u64 dx = gu_pal ? 656 : 636, dy = gu_pal ? 72 + 32 : 50; GS_DISPLAY1 = GS_DISPLAY2 = dx | dy << 12 | 3ull << 23 | 2559ull << 32 | (u64)(HAUT - 1) << 44;
	GS_BGCOLOR = 0; montrer(1);
	/* DMA, VIF1 et GIF remis à zéro ; microprogrammes envoyés au VU1 */
	D1_CHCR = 0; VIF1_FBRST = 1; VIF1_ERR = 2; GIF_CTRL = 1; asm volatile("sync.l; sync.p"); D_STAT = 2; D_CTRL |= 1;
	w = deb = listes[0]; tag_ouvrir(V_NOP, V_NOP);
	*w++ = V_BASE(64); *w++ = V_OFFSET(480); *w++ = V_STMOD; int total = (vu_fin - vu_debut) / 2; const u32 *src = vu_debut;
	for (int a = 0; a < total; a += 256) { int n = total - a > 256 ? 256 : total - a; aligner(1); *w++ = V_MPG(a, n); for (int i = 0; i < n * 2; i++) *w++ = *src++; }
	adr_prog[0] = (vu_decor - vu_debut) / 2; adr_prog[1] = (vu_decor8 - vu_debut) / 2; adr_prog[2] = (vu_dyn - vu_debut) / 2; adr_prog[3] = (vu_peau2 - vu_debut) / 2; adr_prog[4] = (vu_peau4 - vu_debut) / 2;
	direct_ouvrir(); mot64(TAG_AD(9)); mot64(0x0e);
	ad(R_PRMODECONT, 1); ad(R_XYOFFSET, (u64)((2048 - LARG / 2) * 16) | (u64)((2048 - HAUT / 2) * 16) << 32); ad(R_SCISSOR, (u64)(LARG - 1) << 16 | (u64)(HAUT - 1) << 48);
	ad(R_DTHE, 0); ad(R_COLCLAMP, 1); ad(R_PABE, 0); ad(R_FBA, 0); ad(R_TEXA, 0x80ull << 32 | 0x80); ad(R_MIPTBP2, 0); direct_fermer();
	gu_fin_image();
	etat[GU_DEPTH_TEST] = 1;
}
void gu_debut_image(unsigned int ciel) {
	version++; w = deb = listes[li]; mem_pos = 0; gs_connu = 0; n_envois = n_dessins = 0; tag_ouvrir(V_FLUSH, V_NOP); ciel_c = ciel; effacer(1, ciel); etat[GU_DEPTH_TEST] = 1;
}
static u32 us(void) { return sceKernelGetSystemTimeLow(); }
unsigned int gu_chrono_us[6]; void gu_chrono(int k) { static u32 av; u32 t = us(); if (k >= 0) gu_chrono_us[k] += t - av; av = t; }
void gu_fin_image(void) {
	tag_fermer(); tag_ouvrir(V_FLUSH, V_NOP); direct_ouvrir(); mot64(TAG_AD(1)); mot64(0x0e); ad(R_FINISH, 0); direct_fermer(); tag_fermer(); tag[0] = 0x70000000 | (tag[0] & 0xffff);
	gu_stat_chaine = (u8 *)w - (u8 *)deb; gu_stat_envois = n_envois; gu_stat_dessins = n_dessins;
	asm volatile("sync.l"); static u32 t0; u32 a = us(); gu_stat_cpu = a - t0;
	gu_attendre(); graph_wait_vsync();
	if (en_cours) montrer(!dispo_a);   /* l'image précédente est finie : on la montre pendant que la nouvelle se dessine */
	GS_CSR = 2; D1_QWC = 0; D1_TADR = PHYS(deb); asm volatile("sync.l"); D1_CHCR = 0x145; en_cours = 1;
	li ^= 1; dispo_a ^= 1; t0 = us();
}
