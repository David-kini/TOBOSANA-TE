/* Herbe haute : 152 000 touffes en blocs de 8 m. La puce graphique anime le vent elle-même (os et poids) ;
   le processeur trie les touffes de l'arrière vers l'avant (transparence propre) et écarte l'herbe autour de Patrick. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include "prairie.h"

typedef struct { u8 w[8]; s16 u, v; u32 c; s16 x, y, z, _p; } SommetHerbe;     /* 24 octets */
#define TYPE_HERBE (GU_WEIGHTS(8) | GU_WEIGHT_8BIT | GU_TEXTURE_16BIT | GU_COLOR_8888 | GU_VERTEX_16BIT | GU_INDEX_16BIT | GU_TRANSFORM_3D)
enum { C_PRES, C_MILIEU, C_BANDES };
typedef struct {
	float x, y, z; u16 nb[3]; int total;
	SommetHerbe *s; u16 *index; s16 (*pied)[2];
	u8 *vue, *prise;                                     /* par touffe : opacité selon l'angle de vue ; 1 = confiée à herbe_maj */
	int nb_index, classes, rang; float cap, cx, cz;      /* état du dernier tri */
	float dist, prof;
} Bloc;
static Bloc *blocs; static int nb_blocs; static float cote, ech; static Tex tex;
static Bloc **vus; static int nb_vus;
int herbe_cartes, herbe_tris_refaits; float herbe_qualite = 1;

int herbe_charger(const char *chemin) {
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; u32 n; fread(tag, 1, 4, f); if (memcmp(tag, "HER1", 4)) { fclose(f); return -2; }
	fread(&n, 4, 1, f); fread(&cote, 4, 1, f); fread(&ech, 4, 1, f); nb_blocs = n;
	if (tex_lire(f, &tex, 1)) { fclose(f); return -3; }
	blocs = calloc(n, sizeof(Bloc)); vus = calloc(n, sizeof(Bloc *));
	for (int i = 0; i < nb_blocs; i++) {
		Bloc *b = &blocs[i]; u16 q[4]; u8 vide[12]; fread(&b->x, 4, 3, f); fread(q, 2, 4, f); fread(vide, 1, 12, f);
		for (int k = 0; k < 3; k++) { b->nb[k] = q[k]; b->total += q[k]; }
		b->s = memalign(16, b->total * 4 * sizeof(SommetHerbe)); b->index = memalign(64, b->total * 12 + 64); b->pied = malloc(b->total * 4);
		b->vue = malloc(b->total); b->prise = calloc(b->total, 1); if (!b->s || !b->index || !b->pied || !b->vue || !b->prise) { fclose(f); return -4; }
		memset(b->vue, 255, b->total);
		fread(b->s, sizeof(SommetHerbe), b->total * 4, f); b->classes = -1;
		for (int k = 0; k < b->total; k++) { const SommetHerbe *s = b->s + k * 4; b->pied[k][0] = (s[0].x + s[1].x) / 2; b->pied[k][1] = (s[0].z + s[1].z) / 2; }
	}
	fclose(f); sceKernelDcacheWritebackAll();
	return 0;
}

/* vent : brise d'ouest, vagues qui traversent la prairie. Déplacement du haut des brins, en mètres (poids 0,24). */
V3 herbe_vent(float x, float z, float t) {
	static float ti = -1, p1, p2, p3, raf;
	if (t != ti) { ti = t; p1 = fmodf(t * 1.25f, 2 * PI); p2 = fmodf(t * .71f, 2 * PI); p3 = fmodf(t * 2.3f, 2 * PI); raf = .72f + .28f * sinf(fmodf(t * .23f, 2 * PI)); }
	float a = sinf(fmodf(x * .245f + z * .07f, 2 * PI) - p1), b = sinf(fmodf(x * .13f - z * .19f + 1.3f, 2 * PI) - p2), c = sinf(fmodf(x * .41f + z * .33f + .5f, 2 * PI) - p3);
	float k = raf * (.62f * a + .42f * b * (.6f + .4f * a) + .16f * c);
	return (V3){.62f * k, -.13f * fabsf(k), .16f * raf * b + .10f * c};
}

/* opacité d'une touffe proche : vue par la tranche, elle s'efface (sinon elle ressemble à un bâton) */
static int tranche(const Bloc *b, const SommetHerbe *s, float ex, float ez, float e) {
	float tx = s[1].x - s[0].x, ty = s[1].y - s[0].y, tz = s[1].z - s[0].z, hx = s[3].x - s[0].x, hy = s[3].y - s[0].y, hz = s[3].z - s[0].z;
	float ey = b->y - cam.pos.y + (s[0].y + s[3].y) * .5f * (ech / 32768), nx = ty * hz - tz * hy, ny = tz * hx - tx * hz, nz = tx * hy - ty * hx;
	float si = fabsf(nx * ex + ny * ey + nz * ez) / (sqrtf((nx * nx + ny * ny + nz * nz) * (ex * ex + ey * ey + ez * ez)) + 1);
	int op = (int)(255 * adoucir((si - .12f) / .26f)); return e > 8 ? op + (int)((255 - op) * (e - 8) / 3) : op;
}

/* tri par paquets, du plus loin au plus près de l'oeil : il reste juste quand la caméra tourne, il n'est refait que si elle se déplace */
static u16 ordre[2048]; static u8 cle[2048]; static u16 num[2048];
static void trier(Bloc *b, int classes) {
	int n = 0, c[130], o = 0, ecrit = 0; memset(c, 0, sizeof c);
	float dx = b->x - cam.pos.x, dz = b->z - cam.pos.z, d = sqrtf(dx * dx + dz * dz) + 1e-3f; int pres = d < 14;
	int ax = (int)(dx / d * 256), az = (int)(dz / d * 256); float u = ech / 32768;
	for (int k = 0; k < 3; o += b->nb[k], k++) {
		if (!(classes >> k & 1)) continue;
		for (int i = o; i < o + b->nb[k] && n < 2048; i++) {
			int x = b->pied[i][0], z = b->pied[i][1], p;
			if (pres) {   /* bloc proche : vraie distance ; les touffes collées à l'objectif sont sautées */
				float ex = x * u + dx, ez = z * u + dz, e = sqrtf(ex * ex + ez * ez); if (e < 1.5f && cam.pos.y - b->y < 3.2f) continue;
				p = 127 - (int)(e * 6);
				SommetHerbe *s = b->s + i * 4; int op = e < 11 ? tranche(b, s, ex, ez, e) : 255;
				if (!b->prise[i] && (abs(op - b->vue[i]) > 7 || (op != b->vue[i] && (op == 255 || op == 0)))) { b->vue[i] = op; for (int j = 0; j < 4; j++) s[j].c = (s[j].c & 0xffffff) | (u32)op << 24; ecrit = 1; }
				if (op < 8 && !b->prise[i]) continue;
			} else p = 64 - ((x * ax + z * az) >> 17);
			if (p < 0) p = 0; if (p > 127) p = 127;
			cle[n] = p; num[n++] = i; c[p + 1]++;
		}
	}
	if (ecrit) sceKernelDcacheWritebackRange(b->s, b->total * 4 * sizeof *b->s);
	for (int i = 0; i < 128; i++) c[i + 1] += c[i];
	for (int i = 0; i < n; i++) ordre[c[cle[i]]++] = num[i];
	u16 *q = b->index;
	for (int i = 0; i < n; i++) { u16 v = ordre[i] * 4; q[0] = v; q[1] = v + 1; q[2] = v + 2; q[3] = v; q[4] = v + 2; q[5] = v + 3; q += 6; }
	sceKernelDcacheWritebackRange(b->index, n * 12 + 63);
	b->nb_index = n * 6; b->classes = classes; b->cap = atan2f(dx, dz); b->cx = cam.pos.x; b->cz = cam.pos.z; herbe_tris_refaits++;
}

/* distances d'apparition des trois sortes de touffes (elles sortent du sol au lieu d'apparaître d'un coup) */
#define PRES0 15.0f
#define PRES1 22.0f
#define MIL0 36.0f
#define MIL1 47.0f
#define BANDE0 25.0f
#define BANDE1 35.0f

static void os_translation(int i, float x, float y, float z) {
	ScePspFMatrix4 m; memset(&m, 0, sizeof m); m.x.x = m.y.y = m.z.z = m.w.w = 1; m.w.x = x / ech; m.w.y = y / ech; m.w.z = z / ech; sceGuBoneMatrix(i, &m);
}

/* herbe écartée par Patrick et assombrie par son ombre : les touffes modifiées sont remises en place ensuite */
#define MAX_ACT 640
typedef struct { Bloc *b; u16 c; s16 p[2][3], v; u32 col[4]; float ex, ez, bas, ombre[2]; u8 vu, regard; } Active;
static Active act[MAX_ACT]; static int nb_act;
static Active *chercher(Bloc *b, int c) {
	for (int i = 0; i < nb_act; i++) if (act[i].b == b && act[i].c == c) return &act[i];
	if (nb_act == MAX_ACT) return 0;
	Active *a = &act[nb_act++]; memset(a, 0, sizeof *a); a->b = b; a->c = c;
	for (int k = 0; k < 2; k++) { a->p[k][0] = b->s[c * 4 + 2 + k].x; a->p[k][1] = b->s[c * 4 + 2 + k].y; a->p[k][2] = b->s[c * 4 + 2 + k].z; }
	for (int k = 0; k < 4; k++) a->col[k] = b->s[c * 4 + k].c;
	a->v = b->s[c * 4].v; b->prise[c] = 1; return a;
}
static u32 assombrir(u32 c, float k) { int q = (int)(256 * k); return (c & 0xff000000) | ((((c >> 16 & 255) * q) >> 8) << 16) | ((((c >> 8 & 255) * q) >> 8) << 8) | (((c & 255) * q) >> 8); }

void herbe_maj(float dt, float t, V3 pied, V3 dir, float vit) {
	(void)t;
	const float RAY = .66f, LONG = 1.30f * .9890f / .1478f;                      /* longueur de l'ombre d'un homme debout, sur le haut de l'herbe */
	static float force; force += (.30f + .70f * terrain_soleil(pied.x, pied.z) - force) * borner(dt * 4, 0, 1);      /* à l'ombre d'une bosse, son ombre s'efface */
	float sx = -SOLEIL.x / .9890f, sz = -SOLEIL.z / .9890f;                       /* sens de l'ombre */
	float mx = pied.x + sx * LONG / 2, mz = pied.z + sz * LONG / 2, portee = LONG / 2 + 1.5f + cote * .71f;
	/* couloir du regard : entre l'oeil et la taille de Patrick, l'herbe trop haute se couche pour ne jamais le cacher */
	float rx = cam.pos.x - pied.x, rz = cam.pos.z - pied.z, rl = sqrtf(rx * rx + rz * rz) + .01f; int regard = rl > 1.2f && rl < 16; rx /= rl; rz /= rl;
	for (int i = 0; i < nb_act; i++) act[i].vu = 0;
	for (int i = 0; i < nb_blocs; i++) {
		Bloc *b = &blocs[i]; float ex = b->x - mx, ez = b->z - mz, qx = b->x - pied.x, qz = b->z - pied.z, qa = borner(qx * rx + qz * rz, 0, rl); qx -= rx * qa; qz -= rz * qa;
		if (ex * ex + ez * ez > portee * portee && !(regard && qx * qx + qz * qz < 6.6f * 6.6f)) continue;
		int n = b->nb[C_PRES] + b->nb[C_MILIEU];
		for (int c = 0; c < n; c++) {
			float x = b->x + b->pied[c][0] * (ech / 32768) - pied.x, z = b->z + b->pied[c][1] * (ech / 32768) - pied.z;
			float l = x * sx + z * sz, tr = fabsf(x * sz - z * sx), d2 = x * x + z * z;
			float ra = x * rx + z * rz, bv = 0;
			if (regard && ra > .5f && ra < rl - .6f && fabsf(x * rz - z * rx) < .62f) {
				float q = ra / rl, ligne = (pied.y + (cam.pos.y - pied.y > 1.6f ? .95f : .75f)) * (1 - q) + (cam.pos.y - .25f) * q; const SommetHerbe *h = b->s + c * 4; int ya = -40000;
				for (int k = 0; k < nb_act; k++) if (act[k].b == b && act[k].c == c) { ya = act[k].p[0][1]; break; }
				if (ya == -40000) ya = h[2].y; float haut = b->y + ya * (ech / 32768); bv = borner(haut - ligne + .10f, 0, .85f * (haut - b->y - h[0].y * (ech / 32768)));
			}
			if (d2 > RAY * RAY && !(l > -.6f && l < LONG + .6f && tr < 1.25f) && bv < .03f) continue;
			Active *a = chercher(b, c); if (!a) continue;
			a->vu = 1; float d = sqrtf(d2) + .001f, bx = 0, bz = 0, bas = 0;
			if (d < RAY) { float k = 1 - d / RAY; k = k * (2 - k); bx = x / d * k * .55f + dir.x * k * vit * .05f; bz = z / d * k * .55f + dir.z * k * vit * .05f; bas = k * .30f; }
			a->regard = bv > bas; if (a->regard) bas = bv;
			float v = borner(dt * 11, 0, 1);
			if (bas > a->bas) { a->ex += (bx - a->ex) * v; a->ez += (bz - a->ez) * v; a->bas += (bas - a->bas) * v; }
			else { float r = borner(dt * (a->regard ? 3.0f : .55f), 0, 1); a->ex += (bx - a->ex) * r; a->ez += (bz - a->ez) * r; a->bas += (bas - a->bas) * r; }
			/* ombre calculée à chaque bout de la touffe : étroite aux pieds, plus douce au loin */
			const SommetHerbe *p = b->s + c * 4; float ux = ech / 32768;
			for (int k = 0; k < 2; k++) {
				float px = b->x + p[k].x * ux - pied.x, pz = b->z + p[k].z * ux - pied.z, lo = px * sx + pz * sz, la = fabsf(px * sz - pz * sx), larg = .20f + .020f * lo;
				float om = lo > -.4f ? force * adoucir((larg + .36f + .02f * lo - la) / (.42f + .03f * lo)) * adoucir((LONG - lo) / 3.6f) * adoucir(lo * 2 + .8f) : 0; a->ombre[k] += (om - a->ombre[k]) * borner(dt * 14, 0, 1);
			}
		}
	}
	for (int i = 0; i < nb_act; i++) {
		Active *a = &act[i]; SommetHerbe *s = a->b->s + a->c * 4;
		if (!a->vu) { float r = borner(dt * (a->regard ? 3.0f : .55f), 0, 1); a->ex -= a->ex * r; a->ez -= a->ez * r; a->bas -= a->bas * r; for (int k = 0; k < 2; k++) a->ombre[k] -= a->ombre[k] * borner(dt * 14, 0, 1); }
		int repos = !a->vu && fabsf(a->ex) + fabsf(a->ez) + a->bas < .012f && a->ombre[0] + a->ombre[1] < .02f; if (repos) a->ex = a->ez = a->bas = a->ombre[0] = a->ombre[1] = 0;
		float q = 32768 / ech, km[2] = {1 - .50f * a->ombre[0], 1 - .50f * a->ombre[1]};
		for (int k = 0; k < 2; k++) { s[2 + k].x = a->p[k][0] + (int)(a->ex * q); s[2 + k].y = a->p[k][1] - (int)(a->bas * q); s[2 + k].z = a->p[k][2] + (int)(a->ez * q); }
		for (int k = 0; k < 4; k++) s[k].c = assombrir(a->col[k], km[k == 1 || k == 2]);
		/* touffe couchée : son pied sombre s'enfonce et s'efface, il ne reste que les pointes (sinon elle ressemble à une planche) */
		float pli = borner((a->bas + .45f * sqrtf(a->ex * a->ex + a->ez * a->ez)) * q / (a->p[0][1] - s[0].y + 1) * 1.25f, 0, 1); float ex = a->b->x + (s[0].x + s[1].x) * .5f / q - cam.pos.x, ez = a->b->z + (s[0].z + s[1].z) * .5f / q - cam.pos.z, e = sqrtf(ex * ex + ez * ez);
		int op = e < 11 ? tranche(a->b, s, ex, ez, e) : 255, al = (int)(op * (1 - pli)); a->b->vue[a->c] = op;
		for (int k = 0; k < 2; k++) { s[k].v = a->v + (int)((s[3].v - a->v) * .42f * pli); s[k].c = (s[k].c & 0xffffff) | (u32)al << 24; s[2 + k].c = (s[2 + k].c & 0xffffff) | (u32)op << 24; }
		sceKernelDcacheWritebackRange(s, 4 * sizeof *s);
		if (repos) { a->b->prise[a->c] = 0; act[i] = act[--nb_act]; i--; }
	}
}

void herbe_dessiner(float t) {
	nb_vus = 0; herbe_cartes = 0; herbe_tris_refaits = 0;
	float zoom = cam.tv / .4663f;                                               /* 1 pour un angle de 50 degrés */
	if (zoom < .8f) zoom = .8f;                                                 /* vue serrée : détails gardés plus loin */
	zoom /= herbe_qualite;
	for (int i = 0; i < nb_blocs; i++) {
		Bloc *b = &blocs[i]; if (!cam_voit(b->x, b->y + .4f, b->z, cote * .84f)) continue;
		float dx = b->x - cam.pos.x, dz = b->z - cam.pos.z; b->prof = sqrtf(dx * dx + dz * dz); b->dist = b->prof * zoom;
		int j = nb_vus++; while (j > 0 && vus[j - 1]->prof < b->prof) { vus[j] = vus[j - 1]; j--; } vus[j] = b;   /* du plus loin au plus près */
	}
	/* tris à refaire : d'abord les blocs jamais triés, puis ceux dont le tri est le plus faux */
	int budget = 26;
	for (int i = nb_vus - 1; i >= 0; i--) {
		Bloc *b = vus[i]; int cl = 0;
		if (b->dist < PRES1) cl |= 1 << C_PRES; if (b->dist < MIL1) cl |= 1 << C_MILIEU; if (b->dist > BANDE0) cl |= 1 << C_BANDES;
		float ec = fabsf(fmodf(b->cap - atan2f(b->x - cam.pos.x, b->z - cam.pos.z), 2 * PI)); if (ec > PI) ec = 2 * PI - ec;
		float bouge = (fabsf(b->cx - cam.pos.x) + fabsf(b->cz - cam.pos.z));
		int obligatoire = b->classes != cl, utile = b->prof < 16 ? bouge > .22f : ec > .06f;
		if (obligatoire || (utile && budget > 0)) { trier(b, cl); budget--; }
	}
	tex_mettre(&tex, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, -.35f);
	sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	sceGuEnable(GU_ALPHA_TEST); sceGuAlphaFunc(GU_GREATER, 6, 0xff); sceGuDisable(GU_CULL_FACE);
	sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(1);   /* triée de l'arrière vers l'avant : pas besoin d'écrire la profondeur (aucun liseré) */ sceGuEnable(GU_FOG);
	/* lumière d'ambiance seule : elle multiplie la teinte des touffes, bloc par bloc (herbe dorée à contre-jour) */
	sceGuEnable(GU_LIGHTING); for (int i = 0; i < 4; i++) sceGuDisable(GU_LIGHT0 + i); sceGuColorMaterial(GU_AMBIENT);
	V3 f = {.55f * sinf(fmodf(t * 2.9f, 2 * PI)), 0, .5f * sinf(fmodf(t * 3.7f + 1, 2 * PI))};
	os_translation(0, 0, 0, 0); os_translation(5, f.x, f.y, f.z);
	for (int i = 0; i < nb_vus; i++) {
		Bloc *b = vus[i]; if (!b->nb_index) continue;
		float h = cote / 2; V3 v0 = herbe_vent(b->x - h, b->z - h, t), v1 = herbe_vent(b->x + h, b->z - h, t), v2 = herbe_vent(b->x - h, b->z + h, t), v3 = herbe_vent(b->x + h, b->z + h, t);
		os_translation(1, v0.x, v0.y, v0.z); os_translation(2, v1.x, v1.y, v1.z); os_translation(3, v2.x, v2.y, v2.z); os_translation(4, v3.x, v3.y, v3.z);
		float k6 = b->dist < BANDE0 ? adoucir((b->dist - PRES0) / (PRES1 - PRES0)) : 1 - adoucir((b->dist - BANDE0) / (BANDE1 - BANDE0)), k7 = adoucir((b->dist - MIL0) / (MIL1 - MIL0));
		os_translation(6, 0, -2.6f * k6, 0); os_translation(7, 0, -2.6f * k7, 0);
		float dx = b->x - cam.pos.x, dz = b->z - cam.pos.z, d = sqrtf(dx * dx + dz * dz) + .01f, face = (dx * SOLEIL.x + dz * SOLEIL.z) / d;   /* 1 : vers le soleil */
		float g = borner(face, 0, 1); g = g * g * borner(d / 14, 0, 1);
		int r = (int)(208 + 47 * g), ve = (int)(208 + 26 * g), bl = (int)(208 - 24 * g);
		sceGuAmbient(ABGR(255, bl, ve, r));
		sceGuFog(14, 330, decor_brume(dx, dz));
		sceGumMatrixMode(GU_MODEL); sceGumLoadIdentity(); ScePspFVector3 p = {b->x, b->y, b->z}, e = {ech, ech, ech}; sceGumTranslate(&p); sceGumScale(&e);
		dessin(GU_TRIANGLES, TYPE_HERBE, b->nb_index, b->index, b->s); herbe_cartes += b->nb_index / 6;
	}
	sceGumLoadIdentity(); sceGumUpdateMatrix();
	sceGuDepthMask(0); sceGuDisable(GU_LIGHTING); sceGuDisable(GU_ALPHA_TEST); sceGuDisable(GU_BLEND); sceGuEnable(GU_CULL_FACE); sceGuAmbient(0xffffffff);
}
