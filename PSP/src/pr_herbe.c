/* Herbe haute : 152 000 touffes en blocs de 8 m. La puce graphique anime le vent elle-même (os et poids) ;
   le processeur trie les touffes de l'arrière vers l'avant (transparence propre) et écarte l'herbe autour des personnages. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <malloc.h>
#include <pspkernel.h>
#include "pr_moteur.h"

typedef struct { u8 w[8]; s16 u, v; u32 c; s16 x, y, z, _p; } SommetHerbe;     /* 24 octets */
#define TYPE_HERBE (GU_WEIGHTS(8) | GU_WEIGHT_8BIT | GU_TEXTURE_16BIT | GU_COLOR_8888 | GU_VERTEX_16BIT | GU_INDEX_16BIT | GU_TRANSFORM_3D)
enum { C_PRES, C_MILIEU, C_BANDES };
typedef struct {
	float x, y, z; u16 nb[3]; int total;
	SommetHerbe *s; u16 *index; s16 (*pied)[2];
	u8 *vue; u16 *prise;                                 /* par touffe : opacité selon l'angle de vue ; numéro + 1 dans la liste de herbe_maj (0 : libre) */
	u16 *rangees, cases[65];                             /* touffes proches rangées par carreaux de 1 m : on ne regarde que celles qui entourent un personnage */
	int nb_index, classes, rang; float cap, cx, cz;      /* état du dernier tri */
	float dist, prof;
} Bloc;
#define MAX_ACT 3000
typedef struct { float bx, bz, but, om[2]; u8 regard; } Cible;      /* ce que la touffe doit devenir : écart, enfoncement, ombre à chaque bout */
typedef struct { Bloc *b; u16 c; s16 p[2][3], v; u32 col[4]; float ex, ez, bas, ombre[2]; Cible q[2]; u8 vu, pose, regard; } Active;      /* q : ceux qui bougent, ceux qui sont immobiles (bits 1 et 2 de vu) */
static Bloc *blocs; static int nb_blocs; static float cote, ech; static Tex tex;
static Active *act; static int nb_act; static Bloc **vus; static int nb_vus;      /* touffes suivies : en mémoire seulement pendant la bataille */
int herbe_cartes; float herbe_qualite = 1;

static int carreau(const Bloc *b, int c) { int x = (int)((b->pied[c][0] * (ech / 32768) + cote / 2) * 8 / cote), z = (int)((b->pied[c][1] * (ech / 32768) + cote / 2) * 8 / cote); x = x < 0 ? 0 : x > 7 ? 7 : x; z = z < 0 ? 0 : z > 7 ? 7 : z; return z * 8 + x; }
int herbe_charger(const char *chemin) {
	FILE *f = fopen(chemin, "rb"); if (!f) return -1;
	char tag[4]; u32 n; fread(tag, 1, 4, f); if (memcmp(tag, "HER1", 4)) { fclose(f); return -2; }
	fread(&n, 4, 1, f); fread(&cote, 4, 1, f); fread(&ech, 4, 1, f); nb_blocs = n;
	if (tex_lire(f, &tex, 1)) { fclose(f); return -3; }
	blocs = calloc(n, sizeof(Bloc)); vus = calloc(n, sizeof(Bloc *)); act = malloc(MAX_ACT * sizeof(Active)); if (!blocs || !vus || !act) { fclose(f); return -4; }
	for (int i = 0; i < nb_blocs; i++) {
		Bloc *b = &blocs[i]; u16 q[4]; u8 vide[12]; fread(&b->x, 4, 3, f); fread(q, 2, 4, f); fread(vide, 1, 12, f);
		for (int k = 0; k < 3; k++) { b->nb[k] = q[k]; b->total += q[k]; }
		b->s = memalign(16, b->total * 4 * sizeof(SommetHerbe)); b->index = memalign(64, b->total * 12 + 64); b->pied = malloc(b->total * 4);
		b->vue = malloc(b->total); b->prise = calloc(b->total, 2); b->rangees = malloc((b->nb[C_PRES] + b->nb[C_MILIEU]) * 2 + 2); if (!b->s || !b->index || !b->pied || !b->vue || !b->prise || !b->rangees) { fclose(f); return -4; }
		memset(b->vue, 255, b->total);
		fread(b->s, sizeof(SommetHerbe), b->total * 4, f); b->classes = -1;
		for (int k = 0; k < b->total; k++) { const SommetHerbe *s = b->s + k * 4; b->pied[k][0] = (s[0].x + s[1].x) / 2; b->pied[k][1] = (s[0].z + s[1].z) / 2; }
		int m = b->nb[C_PRES] + b->nb[C_MILIEU], q0[65] = {0}; for (int k = 0; k < m; k++) q0[carreau(b, k) + 1]++;
		for (int k = 0; k < 64; k++) q0[k + 1] += q0[k]; for (int k = 0; k < 65; k++) b->cases[k] = q0[k]; for (int k = 0; k < m; k++) b->rangees[q0[carreau(b, k)]++] = k;
	}
	fclose(f); sceKernelDcacheWritebackAll();
	return 0;
}

void herbe_rendre(void) {
	for (int i = 0; blocs && i < nb_blocs; i++) { Bloc *b = &blocs[i]; free(b->s); free(b->index); free(b->pied); free(b->vue); free(b->prise); free(b->rangees); }
	free(blocs); free(vus); free(act); blocs = 0; vus = 0; act = 0; nb_act = nb_vus = nb_blocs = 0; tex_rendre(&tex);
}

/* vent : brise d'ouest, vagues qui traversent la prairie. Déplacement du haut des brins, en mètres (poids 0,24). */
V3 herbe_vent(float x, float z, float t) {
	static float ti = -1, p1, p2, p3, raf;
	if (t != ti) { ti = t; p1 = fmodf(t * 1.25f, 2 * PI); p2 = fmodf(t * .71f, 2 * PI); p3 = fmodf(t * 2.3f, 2 * PI); raf = .72f + .28f * sinf(fmodf(t * .23f, 2 * PI)); }
	float a = sinf(fmodf(x * .245f + z * .07f, 2 * PI) - p1), b = sinf(fmodf(x * .13f - z * .19f + 1.3f, 2 * PI) - p2), c = sinf(fmodf(x * .41f + z * .33f + .5f, 2 * PI) - p3);
	float k = raf * (.62f * a + .42f * b * (.6f + .4f * a) + .16f * c);
	return (V3){.62f * k, -.13f * fabsf(k), .16f * raf * b + .10f * c};
}

/* le vent au coin d'un bloc : quatre blocs partagent chaque coin, il n'est calculé qu'une fois par image */
#define NC 32
static struct { int x, z, image; V3 v; } coins[NC * NC]; static int image_vent;
static V3 vent_coin(float x, float z, float t) {
	int i = (int)floorf(x / cote + .5f), j = (int)floorf(z / cote + .5f), k = (j & (NC - 1)) * NC + (i & (NC - 1));
	if (coins[k].image != image_vent || coins[k].x != i || coins[k].z != j) { coins[k].image = image_vent; coins[k].x = i; coins[k].z = j; coins[k].v = herbe_vent(x, z, t); }
	return coins[k].v;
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
	b->nb_index = n * 6; b->classes = classes; b->cap = pr_atan2(dx, dz); b->cx = cam.pos.x; b->cz = cam.pos.z;
}

/* distances d'apparition des trois sortes de touffes (elles sortent du sol au lieu d'apparaître d'un coup) */
#define PRES0 15.0f
#define PRES1 22.0f
#define MIL0 36.0f
#define MIL1 47.0f
#define BANDE0 25.0f
#define BANDE1 35.0f

static void os_translation(int i, float x, float y, float z) {
	static ScePspFMatrix4 m = {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}, {0, 0, 0, 1}}; m.w.x = x / ech; m.w.y = y / ech; m.w.z = z / ech; sceGuBoneMatrix(i, &m);
}

/* herbe écartée par les personnages et assombrie par leurs ombres : les touffes modifiées sont remises en place ensuite.
   Celui qui ne bouge plus ne coûte plus rien : ses touffes sont figées dès qu'elles ont pris leur place */
static Active *chercher(Bloc *b, int c) {
	if (b->prise[c]) return &act[b->prise[c] - 1];
	if (nb_act == MAX_ACT) return 0;
	Active *a = &act[nb_act++]; memset(a, 0, sizeof *a); a->b = b; a->c = c;
	for (int k = 0; k < 2; k++) { a->p[k][0] = b->s[c * 4 + 2 + k].x; a->p[k][1] = b->s[c * 4 + 2 + k].y; a->p[k][2] = b->s[c * 4 + 2 + k].z; }
	for (int k = 0; k < 4; k++) a->col[k] = b->s[c * 4 + k].c;
	a->v = b->s[c * 4].v; b->prise[c] = nb_act; return a;
}
static u32 assombrir(u32 c, float k) { int q = (int)(256 * k); return (c & 0xff000000) | ((((c >> 16 & 255) * q) >> 8) << 16) | ((((c >> 8 & 255) * q) >> 8) << 8) | (((c & 255) * q) >> 8); }

#define RAY .66f
#define LONG (1.30f * .9890f / .1478f)                      /* longueur de l'ombre d'un homme debout, sur le haut de l'herbe */
/* ce qu'un marcheur fait à l'herbe : elle se couche autour de lui, son ombre s'allonge dessus, et (regard) elle laisse voir le personnage du joueur */
static void fouler(const Foulee *f, float force, int fixe) {
	const float cou = f->couche, ray = RAY * (1 + .30f * cou), larg_r = .62f + .22f * cou;      /* allongé : l'herbe est écrasée plus large et plus bas */
	V3 pied = f->pied, dir = f->dir; float vit = f->vitesse, sx = -SOLEIL.x / .9890f, sz = -SOLEIL.z / .9890f, lg = force > .02f ? LONG : -.6f;      /* sens de l'ombre, longueur */
	float mx = pied.x + sx * fmaxf(lg, 0) / 2, mz = pied.z + sz * fmaxf(lg, 0) / 2, portee = fmaxf(lg, 0) / 2 + 1.5f + cote * .71f;
	/* couloir du regard : entre l'oeil et la taille du personnage, l'herbe trop haute se couche pour ne jamais le cacher */
	float rx = cam.pos.x - pied.x, rz = cam.pos.z - pied.z, rl = sqrtf(rx * rx + rz * rz) + .01f; int regard = f->regard && rl > 1.2f && rl < 16; rx /= rl; rz /= rl;
	for (int i = 0; i < nb_blocs; i++) {
		Bloc *b = &blocs[i]; float ex = b->x - mx, ez = b->z - mz, qx = b->x - pied.x, qz = b->z - pied.z, qa = borner(qx * rx + qz * rz, 0, rl); qx -= rx * qa; qz -= rz * qa;
		if (ex * ex + ez * ez > portee * portee && !(regard && qx * qx + qz * qz < 6.6f * 6.6f)) continue;
		for (int m = 0; m < 64; m++) {
			if (b->cases[m] == b->cases[m + 1]) continue;
			float cx = b->x + ((m & 7) + .5f - 4) * cote / 8 - pied.x, cz = b->z + ((m >> 3) + .5f - 4) * cote / 8 - pied.z, cl = cx * sx + cz * sz, ca = cx * rx + cz * rz;      /* carreau trop loin de tout : sauté */
			if (cx * cx + cz * cz > (ray + .72f) * (ray + .72f) && !(cl > -1.32f && cl < lg + 1.32f && fabsf(cx * sz - cz * sx) < 1.97f) && !(regard && ca > -.3f && ca < rl + .1f && fabsf(cx * rz - cz * rx) < larg_r + .72f)) continue;
			for (int j = b->cases[m]; j < b->cases[m + 1]; j++) {
				int c = b->rangees[j]; float x = b->x + b->pied[c][0] * (ech / 32768) - pied.x, z = b->z + b->pied[c][1] * (ech / 32768) - pied.z;
				float l = x * sx + z * sz, tr = fabsf(x * sz - z * sx), d2 = x * x + z * z, ra = x * rx + z * rz, bv = 0;
				if (regard && ra > .5f && ra < rl - .6f && fabsf(x * rz - z * rx) < larg_r) {
					float q = ra / rl, ligne = (pied.y + (cam.pos.y - pied.y > 1.6f ? .95f : .75f) * (1 - cou) + .10f * cou) * (1 - q) + (cam.pos.y - .25f) * q; const SommetHerbe *h = b->s + c * 4; int ya = b->prise[c] ? act[b->prise[c] - 1].p[0][1] : h[2].y;
					float haut = b->y + ya * (ech / 32768); bv = borner(haut - ligne + .10f, 0, (.85f + .10f * cou) * (haut - b->y - h[0].y * (ech / 32768)));
				}
				if (d2 > ray * ray && !(l > -.6f && l < lg + .6f && tr < .92f + .04f * l) && bv < .03f) continue;
				Active *a = chercher(b, c); if (!a) continue;
				float d = sqrtf(d2) + .001f, bx = 0, bz = 0, bas = 0; Cible *t = &a->q[fixe]; int vu = a->vu >> fixe & 1;
				if (d < ray) { float k = 1 - d / ray; k = k * (2 - k); bx = x / d * k * .55f + dir.x * k * vit * .05f; bz = z / d * k * .55f + dir.z * k * vit * .05f; bas = k * (.30f + .62f * cou); }
				int re = bv > bas; if (re) bas = bv;
				if (!vu || bas > t->but) { t->bx = bx; t->bz = bz; t->but = bas; t->regard = re; }      /* plusieurs personnages : le plus appuyé l'emporte */
				/* ombre calculée à chaque bout de la touffe : étroite aux pieds, plus douce au loin */
				const SommetHerbe *p = b->s + c * 4; float ux = ech / 32768;
				for (int k = 0; k < 2; k++) {
					float px = b->x + p[k].x * ux - pied.x, pz = b->z + p[k].z * ux - pied.z, lo = px * sx + pz * sz, la = fabsf(px * sz - pz * sx), larg = .20f + .020f * lo;
					float om = lo > -.4f && lg > 0 ? force * adoucir((larg + .36f + .02f * lo - la) / (.42f + .03f * lo)) * adoucir((LONG - lo) / 3.6f) * adoucir(lo * 2 + .8f) : 0; t->om[k] = vu ? fmaxf(t->om[k], om) : om;
				}
				a->vu |= 1 << fixe;
			}
		}
	}
}

/* place une touffe suivie : position, couleur, opacité */
static void appliquer(Active *a, int tout) {
	SommetHerbe *s = a->b->s + a->c * 4; float q = 32768 / ech;
	if (tout) {
		float km[2] = {1 - .50f * a->ombre[0], 1 - .50f * a->ombre[1]};
		for (int k = 0; k < 2; k++) { s[2 + k].x = a->p[k][0] + (int)(a->ex * q); s[2 + k].y = a->p[k][1] - (int)(a->bas * q); s[2 + k].z = a->p[k][2] + (int)(a->ez * q); }
		for (int k = 0; k < 4; k++) s[k].c = assombrir(a->col[k], km[k == 1 || k == 2]);
	}
	/* touffe couchée : son pied sombre s'enfonce et s'efface, il ne reste que les pointes (sinon elle ressemble à une planche) */
	float pli = borner((a->bas + .45f * sqrtf(a->ex * a->ex + a->ez * a->ez)) * q / (a->p[0][1] - s[0].y + 1) * 1.25f, 0, 1); float ex = a->b->x + (s[0].x + s[1].x) * .5f / q - cam.pos.x, ez = a->b->z + (s[0].z + s[1].z) * .5f / q - cam.pos.z, e = sqrtf(ex * ex + ez * ez);
	int op = e < 11 ? tranche(a->b, s, ex, ez, e) : 255, al = (int)(op * (1 - pli)); a->b->vue[a->c] = op;
	for (int k = 0; k < 2; k++) { s[k].v = a->v + (int)((s[3].v - a->v) * .42f * pli); s[k].c = (s[k].c & 0xffffff) | (u32)al << 24; s[2 + k].c = (s[2 + k].c & 0xffffff) | (u32)op << 24; }
}

/* une lame passe en q : les touffes dont le pied est à moins de rayon mètres sont tranchées à cette hauteur, pour de bon. Rend leur nombre */
int herbe_couper(V3 q, float rayon) {
	int n = 0; const float k = 32768 / ech, m = cote / 16;
	for (int i = 0; i < nb_blocs; i++) {
		Bloc *b = &blocs[i]; if (fabsf(q.x - b->x) > cote / 2 + rayon || fabsf(q.z - b->z) > cote / 2 + rayon) continue;
		for (int g = 0; g < 64; g++) {
			if (b->cases[g] == b->cases[g + 1] || fabsf(b->x + ((g & 7) + .5f - 4) * cote / 8 - q.x) > m + rayon || fabsf(b->z + ((g >> 3) + .5f - 4) * cote / 8 - q.z) > m + rayon) continue;
			for (int j = b->cases[g]; j < b->cases[g + 1]; j++) {
				int c = b->rangees[j]; float x = b->x + b->pied[c][0] / k - q.x, z = b->z + b->pied[c][1] / k - q.z; if (x * x + z * z > rayon * rayon) continue;
				SommetHerbe *s = b->s + c * 4; Active *a = b->prise[c] ? &act[b->prise[c] - 1] : 0; float h = q.y - (b->y + s[0].y / k), H = ((a ? a->p[0][1] : s[2].y) - s[0].y) / k - (a ? a->bas : 0); if (h < .12f) h = .12f; if (h > H - .06f) continue; float f = h / H;
				for (int t = 0; t < 2; t++) {   /* s[2] est au-dessus de s[1], s[3] au-dessus de s[0] */
					SommetHerbe *p = &s[2 + t]; const SommetHerbe *o = &s[1 - t]; int vb = a ? a->v : o->v, d = 0; p->v = vb + (int)((p->v - vb) * f); for (int w = 1; w < 6; w++) { int e = (int)(p->w[w] * (1 - f)); p->w[w] -= e; d += e; } p->w[0] += d;      /* plus courte, elle bouge moins au vent */
					if (a) { a->p[t][0] = o->x + (int)((a->p[t][0] - o->x) * f); a->p[t][1] = o->y + (int)((a->p[t][1] - o->y) * f); a->p[t][2] = o->z + (int)((a->p[t][2] - o->z) * f); a->pose = 0; } else { p->x = o->x + (int)((p->x - o->x) * f); p->y = o->y + (int)((p->y - o->y) * f); p->z = o->z + (int)((p->z - o->z) * f); }
				}
				sceKernelDcacheWritebackRange(s, 4 * sizeof *s); n++;
			}
		}
	}
	return n;
}

#ifdef TEST_VILLE   /* essais : temps passé à écarter, trier et dessiner l'herbe (microsecondes) */
float pr_us[3]; static u32 pr_t0;
#define MESURE(i) { u32 z = sceKernelGetSystemTimeLow(); pr_us[i] += ((float)(z - pr_t0) - pr_us[i]) * .05f; pr_t0 = z; }
#else
#define MESURE(i)
#endif
static int herbe_reprises;
void herbe_maj(float dt, const Foulee *l, int n) {
#ifdef TEST_VILLE
	pr_t0 = sceKernelGetSystemTimeLow();
#endif
	static struct { V3 pied, oeil; float dir, force, vue, calme; int fige, la; } etat[PR_MARCHEURS]; static int image; image++;
	int change = 0; for (int i = 0; i < PR_MARCHEURS; i++) etat[i].la = 0;
	/* qui bouge, qui est immobile depuis un moment ? */
	for (int i = 0; i < n; i++) {
		const Foulee *f = &l[i]; int q = f->qui; float dir = atan2f(f->dir.x, f->dir.z); etat[q].la = 1;
		etat[q].force += (f->ombre * (.30f + .70f * terrain_soleil(f->pied.x, f->pied.z)) - etat[q].force) * borner(dt * 4, 0, 1); if (f->ombre <= 0 && etat[q].force < .02f) etat[q].force = 0;      /* à l'ombre d'une bosse, son ombre s'efface */
		float dx = f->pied.x - etat[q].pied.x, dz = f->pied.z - etat[q].pied.z, cx = cam.pos.x - etat[q].oeil.x, cy = cam.pos.y - etat[q].oeil.y, cz = cam.pos.z - etat[q].oeil.z;
		if (dx * dx + dz * dz > .0006f || f->vitesse > .06f || fabsf(etat[q].force - etat[q].vue) > .02f || (f->regard && cx * cx + cy * cy + cz * cz > .0009f)) { etat[q].calme = 0; etat[q].pied = f->pied; etat[q].dir = dir; etat[q].vue = etat[q].force; etat[q].oeil = cam.pos; } else etat[q].calme += dt;
		int fige = etat[q].calme > .5f; if (fige != etat[q].fige) { etat[q].fige = fige; change = 1; }
	}
	for (int i = 0; i < PR_MARCHEURS; i++) if (!etat[i].la) { if (etat[i].fige) change = 1; etat[i].fige = 0; etat[i].calme = 0; }
	for (int i = 0; i < nb_act; i++) { if (change) act[i].vu = act[i].pose = 0; else act[i].vu &= 2; }
	for (int i = 0; i < n; i++) {
		int fixe = etat[l[i].qui].fige; float force = etat[l[i].qui].force; if (fixe && !change) continue; if (l[i].couche < .05f) { fouler(&l[i], force, fixe); continue; }
		for (int k = -1; k <= 1; k++) { Foulee f = l[i]; float d = (k < 0 ? -.72f : k * .66f) * f.couche; f.pied.x += f.dir.x * d; f.pied.z += f.dir.z * d; f.pied.y = terrain_y(f.pied.x, f.pied.z); fouler(&f, k ? force * .45f : force * (1 - .5f * f.couche), fixe); }      /* pieds, bassin, tête */
	}
	/* l'herbe se couche vite et se relève lentement */
	herbe_reprises = 0; float vite = borner(dt * 11, 0, 1), ombre = borner(dt * 14, 0, 1);
	for (int i = 0; i < nb_act; i++) {
		Active *a = &act[i]; Cible c = {0, 0, 0, {0, 0}, 0};
		if (a->vu == 2 && a->pose) { if (((i ^ image) & 3) == 0) { float ex = a->b->x - cam.pos.x, ez = a->b->z - cam.pos.z; if (ex * ex + ez * ez < 17 * 17) { appliquer(a, 0); herbe_reprises++; } } continue; }      /* figée : seule son opacité suit la caméra */
		if (!a->vu && a->bas > .02f && ((i ^ image) & 1)) { continue; }                      /* elle se relève lentement : une image sur deux suffit */
		if (a->vu) { const Cible *u = &a->q[0], *v = &a->q[1]; c = a->vu == 1 || (a->vu == 3 && u->but > v->but) ? *u : *v; if (a->vu == 3) for (int k = 0; k < 2; k++) c.om[k] = fmaxf(u->om[k], v->om[k]); a->regard = c.regard; }
		float r = !a->vu ? borner(dt * (a->regard ? 3.0f : .55f) * (a->bas > .02f ? 2 : 1), 0, 1) : c.but > a->bas ? vite : borner(dt * (a->regard ? 3.0f : .55f), 0, 1);
		a->ex += (c.bx - a->ex) * r; a->ez += (c.bz - a->ez) * r; a->bas += (c.but - a->bas) * r; for (int k = 0; k < 2; k++) a->ombre[k] += (c.om[k] - a->ombre[k]) * ombre;
		int repos = !a->vu && fabsf(a->ex) + fabsf(a->ez) + a->bas < .012f && a->ombre[0] + a->ombre[1] < .02f; if (repos) a->ex = a->ez = a->bas = a->ombre[0] = a->ombre[1] = 0;
		a->pose = a->vu == 2 && fabsf(a->ex - c.bx) + fabsf(a->ez - c.bz) + fabsf(a->bas - c.but) < .008f && fabsf(a->ombre[0] - c.om[0]) + fabsf(a->ombre[1] - c.om[1]) < .012f;
		appliquer(a, 1); herbe_reprises++;
		if (repos) { a->b->prise[a->c] = 0; if (i != --nb_act) { act[i] = act[nb_act]; act[i].b->prise[act[i].c] = i + 1; } i--; }
	}
	if (herbe_reprises) sceKernelDcacheWritebackAll();
	MESURE(0)
}

void herbe_dessiner(float t) {
	nb_vus = 0; herbe_cartes = 0; image_vent++;
	float zoom = cam.tv / .4663f;                                               /* 1 pour un angle de 50 degrés */
	if (zoom < .8f) zoom = .8f;                                                 /* vue serrée : détails gardés plus loin */
	zoom /= herbe_qualite;
	for (int i = 0; i < nb_blocs; i++) {
		Bloc *b = &blocs[i]; if (!cam_voit(b->x, b->y + .4f, b->z, cote * .84f)) continue;
		float dx = b->x - cam.pos.x, dz = b->z - cam.pos.z; b->prof = sqrtf(dx * dx + dz * dz); b->dist = b->prof * zoom;
		int j = nb_vus++; while (j > 0 && vus[j - 1]->prof < b->prof) { vus[j] = vus[j - 1]; j--; } vus[j] = b;   /* du plus loin au plus près */
	}
	/* tris à refaire : d'abord les blocs jamais triés, puis ceux dont le tri est le plus faux */
	int haut = cam.pos.y - terrain_y(cam.pos.x, cam.pos.z) > 7, budget = haut ? 7 : 26;      /* vue d'hélicoptère : on regarde l'herbe d'en haut, l'ordre des touffes se voit moins */
	for (int i = nb_vus - 1; i >= 0; i--) {
		Bloc *b = vus[i]; int cl = 0;
		if (b->dist < PRES1) cl |= 1 << C_PRES; if (b->dist < MIL1) cl |= 1 << C_MILIEU; if (b->dist > BANDE0) cl |= 1 << C_BANDES;
		float ec = fabsf(b->cap - pr_atan2(b->x - cam.pos.x, b->z - cam.pos.z)); if (ec > PI) ec = 2 * PI - ec;
		float bouge = (fabsf(b->cx - cam.pos.x) + fabsf(b->cz - cam.pos.z));
		int obligatoire = b->classes != cl, utile = b->prof < 16 ? bouge > .22f : ec > (haut ? .16f : .06f);
		if (obligatoire || (utile && budget > 0)) { trier(b, cl); budget--; }
	}
	MESURE(1)
	tex_mettre(&tex, GU_TFX_MODULATE, GU_CLAMP, GU_CLAMP, -.35f);
	sceGuEnable(GU_BLEND); sceGuBlendFunc(GU_ADD, GU_SRC_ALPHA, GU_ONE_MINUS_SRC_ALPHA, 0, 0);
	sceGuEnable(GU_ALPHA_TEST); sceGuAlphaFunc(GU_GREATER, 6, 0xff); sceGuDisable(GU_CULL_FACE);
	sceGuEnable(GU_DEPTH_TEST); sceGuDepthMask(1);   /* triée de l'arrière vers l'avant : pas besoin d'écrire la profondeur (aucun liseré) */ sceGuEnable(GU_FOG);
	/* lumière d'ambiance seule : elle multiplie la teinte des touffes, bloc par bloc (herbe dorée à contre-jour) */
	sceGuEnable(GU_LIGHTING); for (int i = 0; i < 4; i++) sceGuDisable(GU_LIGHT0 + i); sceGuColorMaterial(GU_AMBIENT);
	V3 f = {.55f * sinf(fmodf(t * 2.9f, 2 * PI)), 0, .5f * sinf(fmodf(t * 3.7f + 1, 2 * PI))};
	os_translation(0, 0, 0, 0); os_translation(5, f.x, f.y, f.z);
	float a6 = -1, a7 = -1;
	for (int i = 0; i < nb_vus; i++) {
		Bloc *b = vus[i]; if (!b->nb_index) continue;
		float h = cote / 2; V3 v0 = vent_coin(b->x - h, b->z - h, t), v1 = vent_coin(b->x + h, b->z - h, t), v2 = vent_coin(b->x - h, b->z + h, t), v3 = vent_coin(b->x + h, b->z + h, t);
		os_translation(1, v0.x, v0.y, v0.z); os_translation(2, v1.x, v1.y, v1.z); os_translation(3, v2.x, v2.y, v2.z); os_translation(4, v3.x, v3.y, v3.z);
		float k6 = b->dist < BANDE0 ? adoucir((b->dist - PRES0) / (PRES1 - PRES0)) : 1 - adoucir((b->dist - BANDE0) / (BANDE1 - BANDE0)), k7 = adoucir((b->dist - MIL0) / (MIL1 - MIL0));
		if (k6 != a6) os_translation(6, 0, -2.6f * (a6 = k6), 0); if (k7 != a7) os_translation(7, 0, -2.6f * (a7 = k7), 0);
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
	MESURE(2)
}
