/* Sol de la petite zone : grille de 2 m, teintes calculées (lumière rasante), texture de pieds d'herbe. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include "pr_moteur.h"

typedef struct { float u, v; u32 c; float x, y, z; } SommetSol;
#define CASE 12                         /* un bloc = 12 x 12 carreaux de la grille */
typedef struct { float x, y, z, r; int i0, nb; int pente; } BlocSol;
static int nx, nz; static float x0, z0, pas, per; static float *haut, *bord, *lum; static SommetSol *som; static u16 *idx;
static BlocSol *blocs; static int nb_blocs; static Tex tex; static SommetSol *voile;

int terrain_charger(const char *chemin) {
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; u32 n[2]; float p[4]; u8 vide[4];
	fread(tag, 1, 4, f); if (memcmp(tag, "TER1", 4)) { fclose(f); return -2; }
	fread(n, 4, 2, f); fread(p, 4, 4, f); fread(vide, 1, 4, f); nx = n[0]; nz = n[1]; x0 = p[0]; z0 = p[1]; pas = p[2]; per = p[3];
	if (tex_lire(f, &tex, 1)) { fclose(f); return -3; }
	int N = nx * nz; haut = malloc(4 * N); bord = malloc(4 * N); lum = malloc(4 * N); u32 *col = malloc(4 * N); som = memalign(16, N * sizeof(SommetSol));
	fread(haut, 4, N, f); fread(bord, 4, N, f); fread(col, 4, N, f); fclose(f);
	for (int j = 0; j < nz; j++) for (int i = 0; i < nx; i++) {
		int k = j * nx + i; float x = x0 + i * pas, z = z0 + j * pas;
		som[k] = (SommetSol){x / per, z / per, col[k] | 0xff000000, x, haut[k], z}; lum[k] = (col[k] >> 24) / 255.0f;
	}
	free(col);
	int bx = (nx - 1 + CASE - 1) / CASE, bz = (nz - 1 + CASE - 1) / CASE, o = 0;
	blocs = calloc(bx * bz, sizeof(BlocSol)); idx = memalign(16, 12 * (nx - 1) * (nz - 1));
	for (int b = 0; b < bz; b++) for (int a = 0; a < bx; a++) {
		BlocSol *q = &blocs[nb_blocs]; int i1 = a * CASE, j1 = b * CASE, i2 = i1 + CASE, j2 = j1 + CASE; if (i2 > nx - 1) i2 = nx - 1; if (j2 > nz - 1) j2 = nz - 1;
		float mn = 1e9f, mx = -1e9f, dmin = 1e9f; q->i0 = o;
		for (int j = j1; j <= j2; j++) for (int i = i1; i <= i2; i++) { float h = haut[j * nx + i]; if (h < mn) mn = h; if (h > mx) mx = h; if (bord[j * nx + i] < dmin) dmin = bord[j * nx + i]; }
		if (dmin > 46) continue;        /* trop bas dans la vallée : la brume le cache */
		for (int j = j1; j < j2; j++) for (int i = i1; i < i2; i++) {
			int k = j * nx + i; idx[o++] = k; idx[o++] = k + nx; idx[o++] = k + 1; idx[o++] = k + 1; idx[o++] = k + nx; idx[o++] = k + nx + 1;
		}
		q->nb = o - q->i0; q->x = x0 + (i1 + i2) * .5f * pas; q->z = z0 + (j1 + j2) * .5f * pas; q->y = (mn + mx) / 2;
		float dx = (i2 - i1) * pas / 2, dz = (j2 - j1) * pas / 2, dy = (mx - mn) / 2; q->r = sqrtf(dx * dx + dy * dy + dz * dz); q->pente = mn < -2.5f; nb_blocs++;
	}
	sceKernelDcacheWritebackAll();
	return 0;
}
void terrain_rendre(void) { tex_rendre(&tex); free(haut); free(bord); free(lum); free(som); free(idx); free(blocs); free(voile); haut = bord = lum = 0; som = voile = 0; idx = 0; blocs = 0; nb_blocs = 0; }
static float lire(const float *t, float x, float z) {
	x = borner((x - x0) / pas, 0, nx - 1.001f); z = borner((z - z0) / pas, 0, nz - 1.001f);
	int i = (int)x, j = (int)z; float u = x - i, v = z - j; const float *p = t + j * nx + i;
	return (p[0] * (1 - u) + p[1] * u) * (1 - v) + (p[nx] * (1 - u) + p[nx + 1] * u) * v;
}
float terrain_y(float x, float z) { return !haut ? 0 : lire(haut, x, z); }
float terrain_bord(float x, float z) { return !bord ? 0 : lire(bord, x, z); }
float terrain_soleil(float x, float z) { return !lum ? 0 : lire(lum, x, z); }

void terrain_dessiner(void) {
	tex_mettre(&tex, GU_TFX_MODULATE, GU_REPEAT, GU_REPEAT, 0);
	sceGuDisable(GU_BLEND); sceGuDisable(GU_ALPHA_TEST); sceGuEnable(GU_CULL_FACE); sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(0); sceGuEnable(GU_FOG);
	for (int i = 0; i < nb_blocs; i++) {
		BlocSol *q = &blocs[i]; if (!cam_voit(q->x, q->y, q->z, q->r)) continue;
		sceGuFog(14, 330, decor_brume(q->x - cam.pos.x, q->z - cam.pos.z));
		dessin(GU_TRIANGLES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_INDEX_16BIT | GU_TRANSFORM_3D, q->nb, idx + q->i0, som);
	}
}

/* les pentes se perdent dans la brume : même maillage, couleur de l'air, opacité selon l'altitude (dégradé dans une petite image) */
static u32 __attribute__((aligned(16))) degrade[64];
void terrain_voile(void) {
	if (!voile) {
		int N = nx * nz; voile = memalign(16, N * sizeof(SommetSol)); if (!voile) return;
		for (int i = 0; i < N; i++) { V3 d = {som[i].x, 0, som[i].z}; voile[i] = som[i]; voile[i].u = borner(fmaxf((-2.5f - haut[i]) / 25.0f, (bord[i] - 17) / 12), .01f, .99f);      /* au-delà de l'herbe, la pente disparaît dans la brume */ voile[i].v = .5f; voile[i].y += .03f; voile[i].c = decor_brume(d.x, d.z) | 0xff000000; }
		for (int i = 0; i < 64; i++) { int a = (int)(250 * adoucir((i & 15) / 13.0f)); degrade[i] = (u32)a << 24 | 0xffffff; }
		sceKernelDcacheWritebackAll();
	}
	sceGuEnable(GU_TEXTURE_2D); sceGuTexMode(GU_PSM_8888, 0, 0, 0); sceGuTexImage(0, 16, 4, 16, degrade); sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_CLAMP, GU_CLAMP); sceGuTexScale(1, 1); sceGuTexOffset(0, 0); sceGuTexFlush();
	sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0); sceGuDisable(GU_FOG); sceGuDepthMask(1);
	for (int i = 0; i < nb_blocs; i++) { BlocSol *q = &blocs[i]; if (!q->pente || !cam_voit(q->x, q->y, q->z, q->r)) continue; dessin(GU_TRIANGLES, GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_INDEX_16BIT | GU_TRANSFORM_3D, q->nb, idx + q->i0, voile); }
	sceGuDepthMask(0); sceGuDisable(GU_BLEND);
}
