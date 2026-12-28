/* hud_formes.c (inclus par main.c) : 28/12, demande de dev : l'affichage du jeu, en trois formes au choix de chaque joueur.
     A « Le drapeau »       : sans cadre, tout penché comme la bande du drapeau ;
     B « Les deux cadrans » : la vie autour du radar, les balles en rond ;
     C « Les plaques »      : plaques sombres à coins coupés.
   Options, page « HUD » : la forme, et chaque pièce affichée ou cachée (hud_forme et hud_pieces, gardés dans OPTIONS.BIN).
   Ici, seulement le dessin : une pièce reçoit ses valeurs dans une HudVue, celles du jeu ou celles de l'exemple de la page des options.
   Images et lettres : data/hud.bin et hud_atlas.h (outils/hud_formes.py), deux points d'image par point d'écran. Sans ce fichier, il reste les textes. */
#include "hud_atlas.h"

#define HC_CREME 0xffe1eef6
#define HC_OR    0xff3cc9ff
#define HC_ROUGE 0xff3c4bff
#define HC_BLEU  0xffffb45b
#define HC_VERT  0xff4fbf96
#define HC_NOIR  0xff07090b
#define HC_BLANC 0xffffffff
enum { HUD_DRAPEAU, HUD_CADRANS, HUD_PLAQUES, HUD_NB_FORMES };
enum { PIECE_VIE = 1, PIECE_BUT = 2, PIECE_COMBAT = 4, PIECE_RADAR = 8, PIECE_ARME = 16, PIECE_VISEUR = 32, PIECE_ETOILE = 64, PIECE_DIALOGUES = 128 };
#define HUD_PIECES_DEPART (255 & ~PIECE_ETOILE)   /* 28/12, dev : « laisse l'objectif dans la carte en jaune » : l'étoile dans le décor est cachée au départ */
static int hud_forme = HUD_DRAPEAU, hud_pieces = HUD_PIECES_DEPART;
static int hud_montre(int piece) { return (hud_pieces & piece) != 0; }

typedef struct {
	float pv, pv_avant, bat; int posture, dessous; const char *abri;                       /* vie ; pv_avant : la perte qu'on voit encore en blanc ; bat : 0 à 1, elle bat quand elle est basse ; dessous : posture sous la barre, pas à côté */
	const char *but, *plus; int etapes, fini; float dist, porte;                  /* objectif ; plus : « 4/9 à l'abri » ; etapes : -1 = pas de cases ; dist, porte : -1 = rien */
	const char *camp; int reste, vague, vagues, perdus, perdus_max; float forces; /* combat ; forces : part de la RDC dans la bataille, -1 = rien */
	int arme, feu, balles, chargeur, stock, grenades, bombes, sans_fin, pose; float recharge; const char *nom, *aide;   /* arme ; recharge : 0 à 1, -1 = non */
} HudVue;

/* ------------------------------------------------------------------ dessin */
typedef struct { float u, v; u32 c; float x, y, z; } HfT;
typedef struct { u32 c; float x, y, z; } HfC;
#define HF_FT (GU_TEXTURE_32BITF | GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D)
#define HF_FC (GU_COLOR_8888 | GU_VERTEX_32BITF | GU_TRANSFORM_2D)
#define HF_RAD (PI / 180)
static u8 *hf_mem; static float hf_op = 1, hf_ecart;   /* opacité de tout ce qui suit ; espace en plus entre les lettres */
static int hf_noir;                                    /* l'affichage est posé sur le noir de la lunette : les cases vides s'éclaircissent */
enum { HF_TEXTE, HF_CHIFFRE, HF_GROS };
static const struct { const HfGlyphe *g; int n; float em; } hf_polices[3] = {{hf_texte, HF_TEXTE_NB, 25}, {hf_chiffre, HF_CHIFFRE_NB, 30}, {hf_gros, HF_GROS_NB, 42}};
static unsigned char hf_ascii[3][128];

static void hf_charger(const char *chemin) {
	for (int p = 0; p < 3; p++) { int q = 0; for (int i = 0; i < hf_polices[p].n; i++) if (hf_polices[p].g[i].code == '?') q = i; memset(hf_ascii[p], q, 128); for (int i = 0; i < hf_polices[p].n; i++) if (hf_polices[p].g[i].code < 128) hf_ascii[p][hf_polices[p].g[i].code] = i; }
	FILE *f = fopen(chemin, "rb"); if (!f) return; hf_mem = memalign(64, HF_TAILLE);
	if (hf_mem && (fread(hf_mem, 1, HF_TAILLE, f) != HF_TAILLE || memcmp(hf_mem, "HUD1", 4))) { free(hf_mem); hf_mem = 0; }
	fclose(f); if (hf_mem) sceKernelDcacheWritebackRange(hf_mem, HF_TAILLE);
}
static u32 hf_c(u32 c, float k) { k *= hf_op; k = k < 0 ? 0 : k > 1 ? 1 : k; return (u32)((c >> 24) * k) << 24 | (c & 0xffffff); }
static void hf_tex(int photos) {   /* 0 : lettres et pictogrammes (16 couleurs) ; 1 : armes, camion, drapeau (256 couleurs) */
	hud_appels++; sceGuEnable(GU_TEXTURE_2D); sceGuClutMode(GU_PSM_8888, 0, photos ? 255 : 15, 0); sceGuClutLoad(photos ? 32 : 2, hf_mem + (photos ? 80 : 16));
	sceGuTexMode(photos ? GU_PSM_T8 : GU_PSM_T4, 0, 0, 1); if (photos) sceGuTexImage(0, 256, 128, 256, hf_mem + HF_PHOTOS); else sceGuTexImage(0, 512, 256, 512, hf_mem + HF_LETTRES);
	sceGuTexFunc(GU_TFX_MODULATE, GU_TCC_RGBA); sceGuTexFilter(GU_LINEAR, GU_LINEAR); sceGuTexWrap(GU_CLAMP, GU_CLAMP);
}
static void hf_uni(int forme, int n, HfC *v) { hud_appels++; sceGuDisable(GU_TEXTURE_2D); sceGuDrawArray(forme, HF_FC, n, 0, v); }
static void hf_rect(float x, float y, float l, float h, u32 c) { HfC *v = sceGuGetMemory(2 * sizeof *v); c = hf_c(c, 1); v[0] = (HfC){c, x, y, 0}; v[1] = (HfC){c, x + l, y + h, 0}; hf_uni(GU_SPRITES, 2, v); }
static void hf_poly(const float (*p)[2], int n, u32 c) { HfC *v = sceGuGetMemory(n * sizeof *v); c = hf_c(c, 1); for (int i = 0; i < n; i++) v[i] = (HfC){c, p[i][0], p[i][1], 0}; hf_uni(GU_TRIANGLE_FAN, n, v); }
static void hf_para(float x, float y, float l, float h, u32 c) { const float d = h * 0.5f, p[4][2] = {{x + d, y}, {x + l + d, y}, {x + l, y + h}, {x, y + h}}; hf_poly(p, 4, c); }   /* penché comme le drapeau */
static void hf_ombre(float x, float y, float rx, float ry, float op) {   /* ombre douce : elle remplace les cases noires */
	const int N = 20; const u32 c0 = hf_c(HC_NOIR, op), c1 = hf_c(HC_NOIR, op * 0.55f), c2 = HC_NOIR & 0xffffff; HfC *v = sceGuGetMemory((N + 2 + 2 * (N + 1)) * sizeof *v), *w = v + N + 2;
	v[0] = (HfC){c0, x, y, 0};
	for (int i = 0; i <= N; i++) { const float a = i * 2 * PI / N, ca = cosf(a) * rx, sa = sinf(a) * ry; v[i + 1] = w[2 * i] = (HfC){c1, x + ca * 0.55f, y + sa * 0.55f, 0}; w[2 * i + 1] = (HfC){c2, x + ca, y + sa, 0}; }
	hf_uni(GU_TRIANGLE_FAN, N + 2, v); hf_uni(GU_TRIANGLE_STRIP, 2 * (N + 1), w);
}
static void hf_image(int i, float x, float y, float k, u32 c) {   /* (x, y) : coin haut gauche ; k = 1 : taille de la maquette */
	if (!hf_mem) return; const HfImage *g = &hf_images[i]; HfT *v = sceGuGetMemory(2 * sizeof *v); c = hf_c(c, 1); k *= 0.5f; hf_tex(0);
	v[0] = (HfT){g->u, g->v, c, x, y, 0}; v[1] = (HfT){g->u + g->l, g->v + g->h, c, x + g->l * k, y + g->h * k, 0}; sceGuDrawArray(GU_SPRITES, HF_FT, 2, 0, v);
}
static void hf_centre(int i, float x, float y, float k, float a, u32 c) {   /* (x, y) : centre ; a : tourné de cet angle */
	if (!hf_mem) return; const HfImage *g = &hf_images[i]; k *= 0.25f; if (a == 0) { hf_image(i, x - g->l * k, y - g->h * k, 4 * k, c); return; }
	const float l = g->l * k, h = g->h * k, ca = cosf(a), sa = sinf(a); HfT *v = sceGuGetMemory(4 * sizeof *v); c = hf_c(c, 1); hf_tex(0);
	for (int j = 0; j < 4; j++) { const float px = j & 1 ? l : -l, py = j & 2 ? h : -h; v[j] = (HfT){g->u + (j & 1 ? g->l : 0), g->v + (j & 2 ? g->h : 0), c, x + px * ca - py * sa, y + px * sa + py * ca, 0}; }
	sceGuDrawArray(GU_TRIANGLE_STRIP, HF_FT, 4, 0, v);
}
static float hf_photo(int i, float x, float y, float l, u32 c, int ombre) {   /* arme, camion ou drapeau, l points de large ; renvoie sa hauteur */
	const HfImage *g = &hf_photos[i]; const float h = l * g->h / g->l; if (!hf_mem) return h; hf_tex(1);
	for (int p = ombre ? 0 : 1; p < 2; p++) {
		const float dx = p ? 0 : 0.7f, dy = p ? 0 : 0.9f; const u32 q = p ? hf_c(c, 1) : hf_c(HC_NOIR, 0.6f); HfT *v = sceGuGetMemory(2 * sizeof *v);
		v[0] = (HfT){g->u, g->v, q, x + dx, y + dy, 0}; v[1] = (HfT){g->u + g->l, g->v + g->h, q, x + l + dx, y + h + dy, 0}; sceGuDrawArray(GU_SPRITES, HF_FT, 2, 0, v);
	}
	return h;
}
/* rangée de cases penchées, de la case a à la case b ; une fraction coupe la case dans le biais */
typedef struct { int image; float pas, l, h; } HfRangee;
static const HfRangee HF_VIE = {HI_CASES_VIE, 9.7f, 8, 6.2f}, HF_ETAPE = {HI_CASES_ETAPE, 13, 9.8f, 4.4f}, HF_BALLES[3] = {{HI_BALLES_30, 2.8f, 1.904f, 3.8f}, {HI_BALLES_20, 4.2f, 2.856f, 3.8f}, {HI_BALLES_10, 8.4f, 7, 3.8f}};
static void hf_cases(const HfRangee *r, float x, float y, float k, float a, float b, u32 c) {
	if (!hf_mem || b <= a) return; const HfImage *g = &hf_images[r->image]; HfT *v = sceGuGetMemory(4 * sizeof *v); c = hf_c(c, 1); hf_tex(0);
	for (int i = 0; i < 2; i++) {
		const float q = i ? b : a; const int e = (int)q; const float t = q <= 0 ? -0.9f : q - e < 0.001f ? e * r->pas - (r->pas - r->l) * 0.5f : e * r->pas + (q - e) * r->l;
		for (int j = 0; j < 2; j++) { const float px = t + (j ? -0.5f : (r->h + 1) * 0.5f), py = j ? r->h + 1 : -1; v[2 * j + i] = (HfT){g->u + 2 * (px + 1), g->v + 2 * (py + 1), c, x + px * k, y + py * k, 0}; }
	}
	sceGuDrawArray(GU_TRIANGLE_STRIP, HF_FT, 4, 0, v);
}
/* trait courbe à bords lissés, de l'angle a0 à l'angle a1 (0 = en haut, sens de la montre) ; hf_tex(0) d'abord */
static void hf_arc(int image, float x, float y, float r, float k, float a0, float a1, u32 c) {
	const HfImage *g = &hf_images[image]; const float e = g->h * 0.25f * k, m = 1.5f * k / r; int n = 1 + (int)((a1 - a0) / 0.17f); HfT *v = sceGuGetMemory(2 * (n + 3) * sizeof *v); c = hf_c(c, 1);
	for (int i = 0; i < n + 3; i++) {
		const float t = (float)(i - 1) / n, a = !i ? a0 - m : i == n + 2 ? a1 + m : a0 + m + (a1 - a0 - 2 * m) * t, u = g->u + (!i ? 0 : i == n + 2 ? g->l : 6 + (g->l - 12) * t), s = sinf(a), w = -cosf(a);
		v[2 * i] = (HfT){u, g->v, c, x + s * (r + e), y + w * (r + e), 0}; v[2 * i + 1] = (HfT){u, g->v + g->h, c, x + s * (r - e), y + w * (r - e), 0};
	}
	sceGuDrawArray(GU_TRIANGLE_STRIP, HF_FT, 2 * (n + 3), 0, v);
}
static void hf_ligne(float x0, float y0, float x1, float y1, float k, u32 c) {
	if (!hf_mem) return; const HfImage *g = &hf_images[HI_TRAIT]; const float l = sqrtf((x1 - x0) * (x1 - x0) + (y1 - y0) * (y1 - y0)) + 0.001f, e = g->h * 0.25f * k, nx = (y1 - y0) / l * e, ny = (x0 - x1) / l * e; HfT *v = sceGuGetMemory(4 * sizeof *v); c = hf_c(c, 1); hf_tex(0);
	v[0] = (HfT){g->u + 8, g->v, c, x0 + nx, y0 + ny, 0}; v[1] = (HfT){g->u + 20, g->v, c, x1 + nx, y1 + ny, 0}; v[2] = (HfT){g->u + 8, g->v + g->h, c, x0 - nx, y0 - ny, 0}; v[3] = (HfT){g->u + 20, g->v + g->h, c, x1 - nx, y1 - ny, 0};
	sceGuDrawArray(GU_TRIANGLE_STRIP, HF_FT, 4, 0, v);
}

/* ------------------------------------------------------------------ textes : y = ligne d'écriture, taille en points d'écran */
static int hf_suivant(const unsigned char **p) {
	int c = *(*p)++; if (c >= 0xc0 && c < 0xe0 && **p) c = (c & 0x1f) << 6 | (*(*p)++ & 0x3f); else if (c >= 0xe0 && c < 0xf0 && (*p)[0] && (*p)[1]) { c = (c & 0x0f) << 12 | ((*p)[0] & 0x3f) << 6 | ((*p)[1] & 0x3f); *p += 2; }
	return c == 0xa0 ? ' ' : c;
}
static const HfGlyphe *hf_glyphe(int pol, int c) { const HfGlyphe *g = hf_polices[pol].g; if (c >= 128) for (int i = hf_polices[pol].n - 1; i >= 0 && g[i].code >= 128; i--) if (g[i].code == c) return &g[i]; return &g[hf_ascii[pol][c < 128 ? c : '?']]; }
static float hf_largeur(const char *t, float taille, int pol) { const unsigned char *p = (const unsigned char *)t; float l = 0; const float k = taille / hf_polices[pol].em; while (*p) l += hf_glyphe(pol, hf_suivant(&p))->av * k + hf_ecart; return l; }
static float hf_ecrire(float x, float y, const char *t, float taille, u32 c, int align, int pol) {   /* align : 0 gauche, 1 centre, 2 droite ; renvoie la largeur */
	const float l = hf_largeur(t, taille, pol), k = taille / hf_polices[pol].em; if (align) x -= align == 1 ? l * 0.5f : l;
	if (!hf_mem) { hud_texte((int)x, (int)y - (taille > 17 ? 22 : 12), t, taille > 17 ? 2 : 1, hf_c(c, 1), 0); return l; }
	const int n = strlen(t); if (!n) return 0; HfT *v = sceGuGetMemory(2 * n * sizeof *v); int m = 0; const unsigned char *p = (const unsigned char *)t; c = hf_c(c, 1); y = floorf(y * 2 + 0.5f) * 0.5f; hf_tex(0);
	while (*p) {
		const HfGlyphe *g = hf_glyphe(pol, hf_suivant(&p));
		if (g->l) { const float px = floorf(x * 2 + 0.5f) * 0.5f + g->dx * k, py = y + g->dy * k; v[m++] = (HfT){g->u, g->v, c, px, py, 0}; v[m++] = (HfT){g->u + g->l, g->v + g->h, c, px + g->l * k, py + g->h * k, 0}; }
		x += g->av * k + hf_ecart;
	}
	if (m) sceGuDrawArray(GU_SPRITES, HF_FT, m, 0, v);
	return l;
}
static float hf_nombre(float x, float y, int n, float taille, u32 c, int align) { char b[16]; sprintf(b, "%d", n); return hf_ecrire(x, y, b, taille, c, align, taille > 17 ? HF_GROS : HF_CHIFFRE); }

/* ------------------------------------------------------------------ morceaux communs */
static u32 hf_vie_couleur(float pv) { return pv > 60 ? HC_VERT : pv > 25 ? HC_OR : HC_ROUGE; }
static u32 hf_vide(void) { return hf_noir ? HUD_ALPHA(HC_CREME, 0x2c) : HUD_ALPHA(HC_NOIR, 0x8c); }
static void hf_goutte(float x, float y, float h, float pv, u32 c) {   /* makila, le sang : la goutte se vide avec la vie ; (x, y) = la pointe */
	const float k = h / 14, niv = 1.3f + 14 * (1 - pv * 0.0094f); hf_image(HI_GOUTTE_FOND, x - 6.5f * k, y - 1.3f * k, k, HC_CREME); if (!hf_mem || pv <= 0) return;
	const HfImage *g = &hf_images[HI_GOUTTE_PLEIN]; HfT *v = sceGuGetMemory(2 * sizeof *v); c = hf_c(c, 1);
	v[0] = (HfT){g->u, g->v + niv * 2, c, x - 6.5f * k, y + (niv - 1.3f) * k, 0}; v[1] = (HfT){g->u + g->l, g->v + g->h, c, x + (g->l * 0.5f - 6.5f) * k, y + (g->h * 0.5f - 1.3f) * k, 0}; sceGuDrawArray(GU_SPRITES, HF_FT, 2, 0, v);
}
static float hf_case_de(float pv) { return pv * 0.1f; }
static void hf_posture(float x, float y, int p, u32 c) { if (p == 1) hf_image(HI_ACCROUPI, x, y - 13.5f, 1, c); else if (p == 2) hf_image(HI_COUCHE, x, y - 8.6f, 1.25f, c); }
static void hf_plaque(float x, float y, float l, float h, int gauche, u32 accent) {   /* coins coupés ; gauche : le grand côté droit est à gauche */
	const float q = 6, p[2][6][2] = {{{x, y}, {x + l - q, y}, {x + l, y + q}, {x + l, y + h}, {x + q, y + h}, {x, y + h - q}}, {{x + q, y}, {x + l, y}, {x + l, y + h - q}, {x + l - q, y + h}, {x, y + h}, {x, y + q}}}; const float (*o)[2] = p[gauche != 0];
	hf_poly(o, 6, HUD_ALPHA(HC_NOIR, 0x82)); for (int i = 0; i < 6; i++) hf_ligne(o[i][0], o[i][1], o[(i + 1) % 6][0], o[(i + 1) % 6][1], 0.7f, HUD_ALPHA(HC_CREME, 0x6c));
	if (accent) hf_rect(gauche ? x + l - 2 : x, y, 2, h - q, accent);
}

/* ------------------------------------------------------------------ 1. la vie */
static void hf_vie(const HudVue *v, int forme) {
	const float pv = v->pv, av = v->pv_avant > pv ? v->pv_avant : pv; const u32 c = hf_c(hf_vie_couleur(pv), v->bat), cn = pv <= 25 ? c : HC_CREME; float x, y;
	if (forme == HUD_CADRANS) {   /* vingt cases autour du radar */
		x = 52; y = 217; if (hf_mem) { hf_tex(0); hf_arc(HI_BANDE, x, y, 37.5f, 1.12f, -141 * HF_RAD, 141 * HF_RAD, HUD_ALPHA(HC_NOIR, 0x90));
		for (int i = 0; i < 20; i++) { const float p = (i + 1) * 5; hf_arc(HI_BANDE, x, y, 37.5f, 1, (-140 + i * 14 + 1.1f) * HF_RAD, (-140 + i * 14 + 12.9f) * HF_RAD, p <= pv + 2 ? c : p <= av + 2 ? HC_BLANC : HUD_ALPHA(HC_CREME, 0x38)); } }
		hf_ombre(x, y + 43, 24, 10, 0.7f); hf_goutte(x - 14, y + 36, 11.5f, pv, c); x += hf_nombre(x - 6.5f, y + 47.4f, (int)pv, 14, cn, 0) + 2; y += 47.4f;
	} else if (forme == HUD_PLAQUES) {
		hf_plaque(10, 8, 146, 20, 0, 0); hf_centre(HI_CROIX, 19.3f, 18.4f, 1, 0, c); hf_rect(28, 14.6f, 92, 7, HUD_ALPHA(HC_CREME, 0x2a)); hf_rect(28, 14.6f, 0.92f * av, 7, HUD_ALPHA(HC_BLANC, 0xea)); hf_rect(28, 14.6f, 0.92f * pv, 7, c);
		for (int i = 1; i < 10; i++) hf_rect(28 + 9.2f * i - 0.5f, 14.6f, 1, 7, HUD_ALPHA(HC_NOIR, 0x8c)); hf_nombre(149, 23.6f, (int)pv, 15, cn, 2); x = 160; y = 23.6f;
	} else {
		hf_goutte(16.8f, 9, 14, pv, c); hf_cases(&HF_VIE, 27, 13.6f, 1, 0, 10, hf_vide()); hf_cases(&HF_VIE, 27, 13.6f, 1, hf_case_de(pv), hf_case_de(av), HC_BLANC); hf_cases(&HF_VIE, 27, 13.6f, 1, 0, hf_case_de(pv), c);
		x = 129.5f + hf_nombre(129.5f, 22.1f, (int)pv, 15, cn, 0) + 3; y = 22.1f;
	}
	if (v->dessous) { x = 13; y = forme == HUD_PLAQUES ? 45 : 40; }
	if (v->posture) { hf_posture(x, y, v->posture, HC_CREME); x += v->posture == 2 ? 28 : 17; }
	if (v->abri) hf_ecrire(x + 2, y - 0.6f, v->abri, 10, HC_CREME, 0, HF_TEXTE);
}

/* ------------------------------------------------------------------ 2. l'objectif : en jaune, points de contrôle, habitants à l'abri, porte à tenir */
static float hf_bas_but;   /* où finit ce bloc : la ligne « point de contrôle » se met dessous */
static float hf_but_y(int forme) { return forme == HUD_CADRANS ? 22 : 38; }
static void hf_but(const HudVue *v, int forme) {
	const int plaque = forme == HUD_PLAQUES; const float y = plaque ? 44.2f : hf_but_y(forme), x = plaque ? 18 : 27; const u32 c = v->fini ? HC_VERT : HC_OR; char d[16] = "";
	float T = 12.5f, l = hf_largeur(v->but, T, HF_TEXTE); if (l > 318) { T *= 318 / l; l = 318; } if (v->dist >= 0) sprintf(d, "%d m", (int)v->dist);
	float yy = y + 7.2f, xx = x + (v->etapes >= 0 ? 45 : 0); const float lp = v->plus ? 12.5f + hf_largeur(v->plus, 10, HF_TEXTE) : 0, ld = d[0] ? 7 + hf_largeur(d, 11, HF_TEXTE) : 0;
	if (plaque) { float w = l + ld + 18; if (xx - 10 + lp + 8 > w) w = xx - 10 + lp + 8; if (w < 146) w = 146; hf_plaque(10, 32, w, v->porte >= 0 ? 42 : 31, 0, c); } else hf_centre(HI_ETOILE, 16.9f, y - 4, 0.8f, 0, c);
	hf_ecrire(x, y, v->but, T, c, 0, HF_TEXTE); if (d[0]) hf_ecrire(x + l + 7, y, d, 11, HC_CREME, 0, HF_TEXTE);
	if (v->etapes >= 0) { hf_cases(&HF_ETAPE, x, yy, 1, 0, 3, plaque ? HUD_ALPHA(HC_CREME, 0x40) : hf_vide()); hf_cases(&HF_ETAPE, x, yy, 1, 0, v->fini ? 3 : v->etapes, c); }
	if (v->plus) { hf_image(HI_MAISON, xx - 1, yy - 3.2f, 1, HC_CREME); hf_ecrire(xx + 12.5f, yy + 5.8f, v->plus, 10, HC_CREME, 0, HF_TEXTE); }
	hf_bas_but = yy + (v->etapes >= 0 || v->plus ? 6 : -4);
	if (v->porte >= 0) { yy = hf_bas_but + 4; const float w = hf_ecrire(x, yy + 6.4f, "PORTE", 10, HC_CREME, 0, HF_TEXTE) + 5; hf_cases(&HF_VIE, x + w, yy + 1.2f, 0.75f, 0, 10, hf_vide()); hf_cases(&HF_VIE, x + w, yy + 1.2f, 0.75f, 0, v->porte * 0.1f, v->porte < 40 ? HC_ROUGE : HC_OR); hf_bas_but = yy + 7; }
}
/* « NOUVEL OBJECTIF » : le drapeau, puis le texte ; k : 0 à 1, il entre par la gauche */
static void hf_avis(const char *titre, const char *t, float y, u32 c, float k) {
	const float o = hf_op, x = 12 - (1 - k) * 26; hf_ecart = 1.2f; float l = hf_largeur(titre, 10, HF_TEXTE); hf_ecart = 0; float T = 14, lt = hf_largeur(t, T, HF_TEXTE); if (lt > 252) { T = 12.5f; lt *= T / 14; } if (lt > l) l = lt; l += 46; hf_op *= k;
	{ const float h = 29, X = x + 38; HfC *v = sceGuGetMemory(6 * sizeof *v); const float f[3] = {0, 0.7f, 1}, a[3] = {0.78f, 0.62f, 0}; for (int i = 0; i < 3; i++) { const u32 q = hf_c(HC_NOIR, a[i]); v[2 * i] = (HfC){q, X + h * 0.5f + l * f[i], y, 0}; v[2 * i + 1] = (HfC){q, X + l * f[i], y + h, 0}; } hf_uni(GU_TRIANGLE_STRIP, 6, v); }
	hf_photo(HP_DRAPEAU, x - 2, y - 2, 57, HC_BLANC, 0); hf_ecart = 1.2f; hf_ecrire(x + 61, y + 10.8f, titre, 10, c, 0, HF_TEXTE); hf_ecart = 0; hf_ecrire(x + 60, y + 24.8f, t, T, HC_CREME, 0, HF_TEXTE); hf_bas_but = y + 31; hf_op = o;
}
static void hf_etape(const char *t, float a) {   /* petite ligne : point de contrôle enregistré */
	const float o = hf_op, y = hf_bas_but + 15, l = hf_largeur(t, 10.5f, HF_TEXTE) + 20; hf_op *= a; hf_ombre(12 + l * 0.5f, y - 3.5f, l * 0.8f, 13, 0.5f); hf_cases(&HF_ETAPE, 14, y - 6.2f, 1, 0, 1, HC_OR); hf_ecrire(31, y, t, 10.5f, HC_CREME, 0, HF_TEXTE); hf_op = o;
}

/* ------------------------------------------------------------------ 3. le combat : M23 restants, vague, habitants */
static void hf_combat(const HudVue *v, int forme) {
	const int plaque = forme == HUD_PLAQUES, vg = v->vagues > 0 && v->vagues <= 6, hb = v->perdus_max > 0; const int zero = v->reste <= 0 && v->forces < 0;   /* plus personne ; dans la grande bataille, le nombre est celui des abattus */ const u32 cm = zero ? HC_VERT : HC_CREME, cl = zero ? HC_VERT : HC_ROUGE; const float x = plaque ? 463 : 468; float yy;
	if (plaque) {
		hf_plaque(350, 8, 120, 23 + 12 * vg + 16 * hb + (v->forces >= 0 ? 14 : 0), 1, HC_ROUGE); hf_ecart = 0.4f; hf_ecrire(360, 24.4f, v->camp, 12.5f, HC_CREME, 0, HF_TEXTE); hf_ecart = 0;
		const float w = hf_nombre(x, 27.4f, v->reste, 20, cm, 2); hf_centre(HI_LOSANGE, x - w - 9, 20, 0.92f, 0, cl); yy = 34.6f;
	} else {
		const float w = hf_nombre(x, 27.2f, v->reste, 22, cm, 2); hf_centre(HI_LOSANGE, x - w - 10, 19, 1, 0, cl); hf_ecart = 0.4f; hf_ecrire(x - w - 19.5f, 23.2f, v->camp, 12.5f, HC_CREME, 2, HF_TEXTE); hf_ecart = 0; yy = 35.5f;
	}
	if (vg) {
		const float X = x + 0.4f - 13 * v->vagues; hf_cases(&HF_ETAPE, X, yy, 1, 0, v->vagues, plaque ? HUD_ALPHA(HC_CREME, 0x38) : hf_vide()); hf_cases(&HF_ETAPE, X, yy, 1, 0, v->vague, HC_CREME);
		hf_ecart = 0.5f; if (plaque) hf_ecrire(360, yy + 5.8f, "VAGUE", 9.6f, HC_CREME, 0, HF_TEXTE); else hf_ecrire(X - 5, yy + 5.8f, "VAGUE", 10, HC_CREME, 2, HF_TEXTE); hf_ecart = 0; yy += 10.5f;
	}
	if (hb) {
		const int n = v->perdus_max > 8 ? 8 : v->perdus_max; for (int i = 0; i < n; i++) { const float cx = x - 5 - (n - 1 - i) * 12.2f; const int p = i >= n - v->perdus; hf_image(HI_PERSONNE, cx - 6, yy - 1, 1, p ? HC_ROUGE : HC_CREME); if (p) hf_image(HI_BARRE, cx - 6, yy - 1, 1, HC_BLANC); }
		const float X = x - n * 12.2f - 4; hf_ecart = 0.5f; if (!plaque) hf_ecrire(X, yy + 9.4f, "HABITANTS", 10, HC_CREME, 2, HF_TEXTE); else hf_ecrire(360, yy + 9.4f, n > 3 ? "HAB." : "HABITANTS", 9.6f, HC_CREME, 0, HF_TEXTE); hf_ecart = 0; yy += 15;
	}
	if (v->forces >= 0) {   /* grande bataille : la part de chaque camp */
		const float X = x - 104, k = 78 * v->forces; yy += 1; hf_ecrire(X - 5, yy + 6.8f, "RDC", 10, HC_BLEU, 2, HF_TEXTE); hf_ecrire(x, yy + 6.8f, "M23", 10, HC_ROUGE, 2, HF_TEXTE);
		hf_para(X - 1, yy - 0.9f, 80, 8.4f, HUD_ALPHA(HC_NOIR, 0x90)); hf_para(X, yy, k - 1.2f, 6.6f, HC_BLEU); hf_para(X + k + 1.2f, yy, 78 - k - 1.2f, 6.6f, HC_ROUGE); hf_para(X + k - 2, yy - 2.2f, 2.4f, 11, HC_CREME);
	}
}

/* ------------------------------------------------------------------ 4. le radar : haut = devant, portée 50 m */
typedef struct { float x, y, R; int forme; } HfRadar;
static HfRadar hf_radar_lieu(int forme) { return forme == HUD_CADRANS ? (HfRadar){52, 217, 30, forme} : forme == HUD_PLAQUES ? (HfRadar){43, 230, 31, forme} : (HfRadar){43, 229, 31, forme}; }
static int hf_radar_pt(const HfRadar *r, float droite, float devant, float *sx, float *sy) {   /* mètres -> écran ; 0 : hors de portée, ramené sur le bord */
	const float k = r->R / 50, u = droite * k, w = devant * k, d = r->forme == HUD_PLAQUES ? (fabsf(u) > fabsf(w) ? fabsf(u) : fabsf(w)) : sqrtf(u * u + w * w), q = d > r->R - 4 ? (r->R - 4) / d : 1; *sx = r->x + u * q; *sy = r->y - w * q; return q >= 1;
}
static void hf_radar_fond(const HfRadar *r, float nord, int alerte) {   /* nord : son angle à l'écran */
	const float x = r->x, y = r->y, R = r->R; const u32 bord = alerte ? HC_ROUGE : HC_CREME;
	if (r->forme == HUD_PLAQUES) {
		const float q = 7, p[8][2] = {{x - R + q, y - R}, {x + R - q, y - R}, {x + R, y - R + q}, {x + R, y + R - q}, {x + R - q, y + R}, {x - R + q, y + R}, {x - R, y + R - q}, {x - R, y - R + q}}; hf_poly(p, 8, HUD_ALPHA(HC_NOIR, 0x82));
		const float cone[3][2] = {{x, y}, {x - 20, y - R}, {x + 20, y - R}}; hf_poly(cone, 3, HUD_ALPHA(HC_CREME, 0x22)); hf_ligne(x - R, y, x + R, y, 0.45f, HUD_ALPHA(HC_CREME, 0x40)); hf_ligne(x, y - R, x, y + R, 0.45f, HUD_ALPHA(HC_CREME, 0x40));
		for (int i = 0; i < 8; i++) hf_ligne(p[i][0], p[i][1], p[(i + 1) % 8][0], p[(i + 1) % 8][1], 0.8f, alerte ? HC_ROUGE : HUD_ALPHA(HC_CREME, 0x90));
		if (hf_mem) { hf_tex(0); hf_arc(HI_TRAIT, x, y, 15.5f, 0.5f, 0, 2 * PI, HUD_ALPHA(HC_CREME, 0x70)); }
	} else {
		hud_disque(x, y, R, hf_c(HC_NOIR, 0.30f), hf_c(HC_NOIR, 0.58f)); { HfC *v = sceGuGetMemory(8 * sizeof *v); const u32 c = hf_c(HC_CREME, 0.17f); v[0] = (HfC){c, x, y, 0}; for (int i = 0; i < 7; i++) { const float a = (i - 3) * 11 * HF_RAD; v[i + 1] = (HfC){c, x + sinf(a) * R, y - cosf(a) * R, 0}; } hf_uni(GU_TRIANGLE_FAN, 8, v); }
		if (hf_mem) { hf_tex(0); hf_arc(HI_TRAIT, x, y, R * 0.52f, 0.5f, 0, 2 * PI, HUD_ALPHA(HC_CREME, 0x60)); hf_arc(HI_TRAIT, x, y, R, 1, 0, 2 * PI, HUD_ALPHA(bord, 0xe6)); }
		for (int i = 0; i < 4; i++) { const float a = nord + i * PI / 2, s = sinf(a), w = -cosf(a); hf_ligne(x + s * (R - 3.4f), y + w * (R - 3.4f), x + s * R, y + w * R, 0.9f, HUD_ALPHA(HC_CREME, 0xe6)); }
	}
	float s = sinf(nord), w = -cosf(nord), k = r->forme == HUD_PLAQUES ? 1 / (fabsf(s) > fabsf(w) ? fabsf(s) : fabsf(w)) : 1; if (k > 1.25f) k = 1.25f; s *= R * k; w *= R * k;
	hud_disque(x + s, y + w, 4.6f, hf_c(HC_NOIR, 0.85f), hf_c(HC_NOIR, 0.85f)); hf_ecrire(x + s, y + w + 3, "N", 8.8f, HC_CREME, 1, HF_TEXTE);
}
/* points du radar : habitants, alliés, ennemis, engins ; dessinés d'un seul coup */
typedef struct { signed char image; float x, y, k; u32 c; } HfPoint;
static void hf_radar_points(const HfPoint *p, int n) {
	if (!hf_mem || n <= 0) return; HfT *v = sceGuGetMemory(2 * n * sizeof *v); hf_tex(0);
	for (int i = 0; i < n; i++) { const HfImage *g = &hf_images[p[i].image]; const float l = g->l * 0.25f * p[i].k, h = g->h * 0.25f * p[i].k; const u32 c = hf_c(p[i].c, 1); v[2 * i] = (HfT){g->u, g->v, c, p[i].x - l, p[i].y - h, 0}; v[2 * i + 1] = (HfT){g->u + g->l, g->v + g->h, c, p[i].x + l, p[i].y + h, 0}; }
	sceGuDrawArray(GU_SPRITES, HF_FT, 2 * n, 0, v);
}
/* l'objectif, en jaune : étoile dans le radar, flèche au bord s'il est plus loin ; et sa distance au-dessus */
static void hf_radar_but(const HfRadar *r, float droite, float devant, u32 c, const char *t) {
	float sx, sy; if (hf_radar_pt(r, droite, devant, &sx, &sy)) hf_centre(c == HC_OR ? HI_ETOILE : HI_LOSANGE, sx, sy, c == HC_OR ? 0.72f : 0.85f, 0, c); else hf_centre(HI_POINTE, sx, sy, 0.95f, atan2f(droite, devant), c);
	const float y = r->y - r->R - (r->forme == HUD_CADRANS ? 16 : 8), w = hf_largeur(t, 10.5f, HF_TEXTE); hf_ecrire(r->x - w * 0.5f < 8 ? 8 : r->x - w * 0.5f, y, t, 10.5f, c, 0, HF_TEXTE);
}
static void hf_radar_moi(const HfRadar *r) { hf_centre(HI_MOI, r->x, r->y, 1, 0, HC_BLANC); }

/* ------------------------------------------------------------------ 5. l'arme : serrée dans le coin (28/12, dev : « essaie de réduire ça un peu, tu le mets à coin ») */
static const signed char HF_ARME[NB_ARMES] = {[A_AK] = HP_ARME_AK, [A_MACHETTE] = HP_ARME_MACHETTE, [A_GRENADE] = -1, [A_SVD] = HP_ARME_SVD, [A_VSS] = HP_ARME_VSS, [A_POMPE] = HP_ARME_POMPE, [A_PM] = HP_ARME_SCORPION, [A_PISTOLET] = HP_ARME_PISTOLET, [A_BOMBE] = -1, [A_LASER] = HP_ARME_AK, [A_MITR] = HP_ARME_PKP};
static void hf_silhouette(const HudVue *v, float droite, float milieu, float l) {   /* l : largeur d'un fusil ; droite : bord droit, milieu : hauteur du milieu */
	const int p = HF_ARME[v->arme]; if (p < 0) { const int i = v->arme == A_GRENADE ? HI_GRENADE_G : v->pose ? HI_DETONATEUR : HI_BOMBE_G; const float k = l / 50; hf_image(i, droite - hf_images[i].l * 0.5f * k, milieu - hf_images[i].h * 0.25f * k, k, HC_CREME); return; }
	if (p == HP_ARME_SCORPION || p == HP_ARME_PISTOLET) l *= 0.44f; hf_photo(p, droite - l, milieu - l * hf_photos[p].h / hf_photos[p].l * 0.5f, l, HC_CREME, 1);
}
static float hf_reste(const HudVue *v, float x, float y) {   /* grenades et charges qui restent */
	if (v->grenades > 0 && v->arme != A_GRENADE) { hf_image(HI_GRENADE, x, y - 8.6f, 0.86f, HC_CREME); x += 9 + hf_nombre(x + 8.6f, y, v->grenades, 10.5f, HC_CREME, 0) + 3.5f; }
	if (v->bombes > 0 && v->arme != A_BOMBE) { hf_image(HI_BOMBE, x, y - 8.6f, 0.86f, HC_CREME); x += 9.4f + hf_nombre(x + 9, y, v->bombes, 10.5f, HC_CREME, 0) + 3.5f; }
	return x;
}
static void hf_nom(const HudVue *v, float x0, float x, float y) { float T = 9, l = hf_largeur(v->nom, T, HF_TEXTE); if (l > x - x0) { T *= (x - x0) / l; if (T < 7) return; } hf_ecrire(x, y, v->nom, T, HC_CREME, 2, HF_TEXTE); }   /* entre x0 et x, plus petit s'il le faut */
static void hf_arme(const HudVue *v, int forme) {
	char b[16]; const int bas = v->feu && v->recharge < 0 && v->balles <= v->chargeur / 4; const u32 c = bas ? HC_ROUGE : HC_CREME; const float part = v->recharge;
	if (v->sans_fin) { const float l = hf_ecrire(472, 266.5f, "sans fin", 9, HC_CREME, 2, HF_TEXTE); hf_ecrire(466 - l, 266.5f, v->nom, 10.5f, HC_CREME, 2, HF_TEXTE); return; }   /* à bord de l'hélicoptère : une ligne, pour ne pas cacher la mitrailleuse */
	if (forme == HUD_CADRANS) {   /* le chargeur en rond : une case par balle */
		const float X = 443, Y = 235, r = 26.2f, A0 = -140, k = 0.78f; hf_ombre(450, 240, 62, 58, 0.36f); hud_disque(X, Y, 23.6f, hf_c(HC_NOIR, 0.42f), hf_c(HC_NOIR, 0.42f));
		if (hf_mem && v->feu) {
			hf_tex(0); hf_arc(HI_BANDE, X, Y, r, k * 1.1f, -141 * HF_RAD, 141 * HF_RAD, HUD_ALPHA(HC_NOIR, 0x90)); const float pas = 280.0f / v->chargeur, e = 1.1f;
			if (part >= 0) hf_arc(HI_BANDE, X, Y, r, k, A0 * HF_RAD, (A0 + 4 + 276 * part) * HF_RAD, HC_OR);
			else for (int i = 0; i < v->chargeur; i++) hf_arc(HI_BANDE, X, Y, r, k, (A0 + i * pas + e) * HF_RAD, (A0 + (i + 1) * pas - e) * HF_RAD, i < v->balles ? c : HUD_ALPHA(HC_CREME, 0x34));
		} else if (hf_mem) { hf_tex(0); hf_arc(HI_TRAIT, X, Y, 24, 0.9f, 0, 2 * PI, HUD_ALPHA(HC_CREME, 0xb0)); }
		if (v->feu) { hf_nombre(X, Y + 5.5f, v->balles, 21, c, 1); hf_nombre(X, Y + 15.5f, v->stock, 10, HUD_ALPHA(HC_CREME, 0xdc), 1); hf_silhouette(v, HF_ARME[v->arme] == HP_ARME_SCORPION || HF_ARME[v->arme] == HP_ARME_PISTOLET ? X + 9 : X + 21, Y - 38, 42); }
		else if (v->arme == A_MACHETTE) hf_silhouette(v, X + 20, Y, 40); else { hf_silhouette(v, X + 1, Y, 46); hf_nombre(X + 5, Y + 7, v->arme == A_GRENADE ? v->grenades : v->bombes, 20, HC_CREME, 0); }
		{ HudVue w = *v; float x = X - (w.grenades > 0 && w.arme != A_GRENADE && w.bombes > 0 && w.arme != A_BOMBE ? 18 : 8); hf_reste(&w, x, Y + 31.5f); }
		hf_ecrire(X - 24, 266.5f, v->nom, 9, HC_CREME, 2, HF_TEXTE); if (v->aide) hf_ecrire(X - 31, 256, v->aide, 9, v->pose ? HC_OR : HC_CREME, 2, HF_TEXTE); return;
	}
	const int plaque = forme == HUD_PLAQUES; const float D = plaque ? 469 : 472, G = plaque ? 380 : 385, y1 = plaque ? 248 : 250.5f, y3 = plaque ? 263.6f : 266.5f, mil = plaque ? 241 : 242.4f;
	if (plaque) hf_plaque(374, 231, 101, 36, 1, 0); else hf_ombre(436, 250, 66, 34, 0.38f);
	hf_silhouette(v, D, mil, plaque ? 45 : 48); const float bord = D - (plaque ? 45 : 48) - 4;   /* le nombre se colle à l'arme */
	if (v->feu) {
		sprintf(b, "/%d", v->stock); const float l = hf_ecrire(bord, y1, b, 10, HUD_ALPHA(HC_CREME, 0xdc), 2, HF_CHIFFRE); hf_nombre(bord - l - 2, y1, v->balles, plaque ? 18.5f : 20, c, 2);
		if (plaque) {
			const float w = 88.0f / v->chargeur, e = w > 6 ? 1.6f : w > 4 ? 1.3f : 1; if (part >= 0) { hf_rect(G, 250.6f, 88, 3.6f, HUD_ALPHA(HC_CREME, 0x33)); hf_rect(G, 250.6f, 88 * part, 3.6f, HC_OR); }
			else for (int i = 0; i < v->chargeur; i++) hf_rect(G + i * w, 250.6f, w - e, 3.6f, i < v->balles ? c : HUD_ALPHA(HC_CREME, 0x33));
		} else {
			const HfRangee *r = &HF_BALLES[v->chargeur > 20 ? 0 : v->chargeur > 10 ? 1 : 2]; const float n = v->chargeur, x = D - 1.9f - (n * r->pas - (r->pas - r->l)), y = 253.4f; hf_cases(r, x, y, 1, 0, n, hf_vide());
			if (part >= 0) hf_para(x, y, (n * r->pas - (r->pas - r->l)) * part, 3.8f, HC_OR); else hf_cases(r, x, y, 1, 0, v->balles, c);
		}
	} else if (v->arme == A_GRENADE || v->arme == A_BOMBE) hf_nombre(D - 18, y1, v->arme == A_GRENADE ? v->grenades : v->bombes, 20, (v->arme == A_GRENADE ? v->grenades : v->bombes) ? HC_CREME : HC_ROUGE, 2);
	if (v->aide) hf_ecrire(v->arme == A_MACHETTE ? D : D - 32, v->arme == A_MACHETTE ? y3 - 8.5f : y1 - 4, v->aide, 9, v->pose ? HC_OR : HC_CREME, 2, HF_TEXTE);
	hf_nom(v, hf_reste(v, G, y3) + 2, D, y3);
}
/* au volant, le camion prend la place de l'arme */
static void hf_camion(float kmh, float pv, int forme) {
	const u32 c = hf_vie_couleur(pv); const int plaque = forme == HUD_PLAQUES; const float D = plaque ? 469 : 472; if (plaque) hf_plaque(374, 231, 101, 36, 1, 0); else hf_ombre(436, 250, 66, 34, 0.38f);
	hf_photo(HP_CAMION, D - 46, 232, 46, HC_CREME, 1); const float l = hf_ecrire(D - 50, 249, "km/h", 9, HC_CREME, 2, HF_TEXTE); hf_nombre(D - 52 - l, 249, (int)kmh, 18.5f, HC_CREME, 2);
	hf_cases(&HF_VIE, D - 85, 251.8f, 0.86f, 0, 10, hf_vide()); hf_cases(&HF_VIE, D - 85, 251.8f, 0.86f, 0, pv * 0.1f, c); hf_ecrire(D, 266.5f, "CAMION", 9, HC_CREME, 2, HF_TEXTE); hf_nombre(D - 85, 266.5f, (int)pv, 10.5f, pv <= 25 ? c : HC_CREME, 0);
}

/* ------------------------------------------------------------------ 6 et 7. au centre et dans le décor */
static void hf_touche(int mort) {   /* une balle a touché : croix blanche ; rouge si l'ennemi tombe */
	const u32 c = mort ? HC_ROUGE : HC_BLANC; for (int i = 0; i < 4; i++) { const float sx = i & 1 ? 1 : -1, sy = i & 2 ? 1 : -1; hf_ligne(240 + sx * 5, 136 + sy * 5, 240 + sx * 11, 136 + sy * 11, 1.5f, c); }
}
static void hf_tir_recu(float a, float op) {   /* arc rouge du côté d'où vient le tir : 0 = devant, à droite positif */
	enum { N = 14 }; HfC *v = sceGuGetMemory(4 * (N + 1) * sizeof *v), *w = v + 2 * (N + 1); const u32 c = hf_c(HC_ROUGE, op), z = HC_ROUGE & 0xffffff;
	for (int i = 0; i <= N; i++) { const float t = i * 2.0f / N - 1, b = a + t * 30 * HF_RAD, e = 7.5f * powf(1 - t * t, 0.8f) + 0.4f, s = sinf(b), q = -cosf(b); v[2 * i] = (HfC){c, 240 + s * 52, 136 + q * 52, 0}; v[2 * i + 1] = w[2 * i] = (HfC){c, 240 + s * (52 + e), 136 + q * (52 + e), 0}; w[2 * i + 1] = (HfC){z, 240 + s * (54 + e * 1.4f), 136 + q * (54 + e * 1.4f), 0}; }
	hf_uni(GU_TRIANGLE_STRIP, 2 * (N + 1), v); hf_uni(GU_TRIANGLE_STRIP, 2 * (N + 1), w);
}
static void hf_sang(float force) {   /* bords de l'écran rouges ; le centre reste clair */
	enum { N = 24 }; static const float R[4] = {0.5f, 0.8f, 1, 1.5f}, A[4] = {0, 0.42f, 1, 1}; static const u32 C[4] = {0xff060ab0, 0xff0508a8, 0xff02036d, 0xff02036d};
	for (int k = 0; k < 3; k++) { HfC *v = sceGuGetMemory(2 * (N + 1) * sizeof *v); for (int i = 0; i <= N; i++) { const float a = i * 2 * PI / N, x = cosf(a) * 345, y = sinf(a) * 196; for (int j = 0; j < 2; j++) v[2 * i + j] = (HfC){hf_c(C[k + j], A[k + j] * force), 240 + x * R[k + j], 136 + y * R[k + j], 0}; } hf_uni(GU_TRIANGLE_STRIP, 2 * (N + 1), v); }
}
/* l'objectif dans le décor (caché au départ, page « HUD » des options) ; cote : -1 ou 1 quand il est hors de l'écran */
static void hf_etoile(float x, float y, float dist, int cote) { char b[16]; sprintf(b, "%d m", (int)dist); hf_centre(HI_ETOILE, x, y, cote ? 0.92f : 1.05f, 0, HC_OR); if (cote) hf_centre(HI_POINTE, x + cote * 13, y, 0.9f, cote * PI / 2, HC_OR); hf_ecrire(x, y + 17, b, 10.5f, HC_OR, 1, HF_TEXTE); }

/* ------------------------------------------------------------------ 8. les dialogues : en bas, entre le radar et l'arme */
#define HF_LIGNES 4
static int hf_couper(const char *qui, const char *t, float T, float larg, char l[HF_LIGNES][128]) {   /* coupe aux espaces, jamais devant « ! ? : ; » ; -1 : ne tient pas */
	const float e = hf_largeur(" ", T, HF_TEXTE); float x = qui[0] ? hf_largeur(qui, T, HF_TEXTE) + 3 : 0; int n = 0, m = 0; l[0][0] = 0;
	while (*t) {
		int k = 0; while (t[k] && !(t[k] == ' ' && !strchr("!?:;", t[k + 1]))) k++; char mot[64]; const int q = k > 63 ? 63 : k; memcpy(mot, t, q); mot[q] = 0; const float w = hf_largeur(mot, T, HF_TEXTE);
		if (m && x + e + w > larg) { if (++n >= HF_LIGNES) return -1; m = 0; x = 0; l[n][0] = 0; }
		if (m) { l[n][m++] = ' '; x += e; } if (m + q > 126) return -1; memcpy(l[n] + m, mot, q); m += q; l[n][m] = 0; x += w; t += k; while (*t == ' ') t++;
	}
	return n + 1;
}
static void hf_dialogue(const char *qui, const char *t, u32 c, float y, float a, int forme) {
	static char avant[240], l[HF_LIGNES][128], nom[48]; static int n; const float T = 12.5f, X = 240, L = 274; char ici[240]; snprintf(ici, sizeof ici, "%s|%s", qui ? qui : "", t);
	if (strcmp(ici, avant)) {   /* nouvelle réplique : coupée une fois, en lignes de longueurs proches */
		strcpy(avant, ici); if (qui && qui[0]) snprintf(nom, sizeof nom, "%s :", qui); else nom[0] = 0; float k = L; n = hf_couper(nom, t, T, k, l); char s[HF_LIGNES][128];
		if (n < 0) n = hf_couper(nom, t, T, 420, l); else while (n > 1 && k > 90 && hf_couper(nom, t, T, k - 6, s) == n) { k -= 6; memcpy(l, s, sizeof l); } if (n < 0) n = 0;
	}
	const float o = hf_op; hf_op *= a; float w[HF_LIGNES], m = 0; for (int i = 0; i < n; i++) { w[i] = hf_largeur(l[i], T, HF_TEXTE) + (i || !nom[0] ? 0 : hf_largeur(nom, T, HF_TEXTE) + 3); if (w[i] > m) m = w[i]; }
	if (forme == HUD_PLAQUES && n) hf_plaque(X - m * 0.5f - 9, y - 13 - (n - 1) * 13.5f, m + 18, 18 + (n - 1) * 13.5f, 0, 0); else if (n) hf_ombre(X, y - 4 - (n - 1) * 6.8f, m * 0.66f + 34, 15 + n * 9, 0.62f);
	for (int i = 0; i < n; i++) { float x = X - w[i] * 0.5f; const float yy = y - (n - 1 - i) * 13.5f; if (!i && nom[0]) x += hf_ecrire(x, yy, nom, T, c, 0, HF_TEXTE) + 3; hf_ecrire(x, yy, l[i], T, HC_CREME, 0, HF_TEXTE); }
	hf_op = o;
}
static void hf_message(const char *t, float y, float a) { const float o = hf_op, l = hf_largeur(t, 12.5f, HF_TEXTE); hf_op *= a; hf_ombre(240, y - 4, l * 0.62f + 26, 17, 0.62f); hf_ecrire(240, y, t, 12.5f, HC_CREME, 1, HF_TEXTE); hf_op = o; }   /* une ligne au centre */
static void hf_progres(const char *t, float k) { hf_message(t, 186, 1); hf_cases(&HF_VIE, 240 - 48, 191, 1, 0, 10, hf_vide()); hf_cases(&HF_VIE, 240 - 48, 191, 1, 0, k > 1 ? 10 : k * 10, HC_VERT); }   /* une action qui dure : relever un blessé */

/* ------------------------------------------------------------------ camp assiégé : le plan des quatre portes, nord en haut, et le temps à tenir */
static void hf_portes(const float *etat, const int *actif, const float *reste, float mx, float mz, int forme) {
	const float C = 42, x = 413, y = forme == HUD_PLAQUES ? 44 : 43; static const char *const NOM[4] = {"NORD", "EST", "SUD", "OUEST"}; char b[16]; const float P[4][6] = {{x, y, x + C, y, 0, -1}, {x + C, y, x + C, y + C, 1, 0}, {x + C, y + C, x, y + C, 0, 1}, {x, y + C, x, y, -1, 0}}; int n = 0;
	hf_ombre(x + C / 2 - 14, y + C / 2, C * 1.7f, C * 1.05f, 0.46f); hf_rect(x, y, C, C, HUD_ALPHA(HC_NOIR, 0x60));
	for (int g = 0; g < 4; g++) {
		const float *p = P[g], e = etat[g] * 0.01f, cx = (p[0] + p[2]) * 0.5f, cy = (p[1] + p[3]) * 0.5f, ux = (p[2] - p[0]) / C, uy = (p[3] - p[1]) / C, q = C * 0.5f - 4.5f, l = actif[g] ? 2.5f : 1.7f; const u32 c = etat[g] <= 40 ? HC_ROUGE : etat[g] <= 70 ? HC_OR : HC_VERT; char lettre[2] = {NOM[g][0], 0};
		#define HF_COTE(d, h, k) { const float ax = cx - ux * (d) - fabsf(uy) * (h), ay = cy - uy * (d) - fabsf(ux) * (h), bx = cx + ux * (d) + fabsf(uy) * (h), by = cy + uy * (d) + fabsf(ux) * (h); hf_rect(ax < bx ? ax : bx, ay < by ? ay : by, fabsf(bx - ax), fabsf(by - ay), k); }
		HF_COTE(q + 1, l + 1.2f, HUD_ALPHA(HC_NOIR, 0xcc)) HF_COTE(q, l * 0.45f, HUD_ALPHA(HC_CREME, 0x50)) HF_COTE(q * e, l, c)
		#undef HF_COTE
		if (!actif[g]) { hf_ecrire(cx - p[4] * 8.2f, cy - p[5] * 8.2f + 3.4f, lettre, 9.4f, HC_CREME, 1, HF_TEXTE); continue; }
		for (int k = -1; k < 2; k++) hf_centre(HI_LOSANGE_P, cx + p[4] * 8 + ux * k * 8.5f, cy + p[5] * 8 + uy * k * 8.5f, 0.85f, 0, HC_ROUGE);
		const float yy = y + 10 + 24 * n++; const int s = (int)reste[g] + 1; char d[24]; sprintf(d, "PORTE %s", NOM[g]); hf_ecrire(x - 13, yy, d, 10, HC_CREME, 2, HF_TEXTE); sprintf(b, "%d:%02d", s / 60, s % 60); hf_ecrire(x - 13, yy + 14, b, 15, etat[g] <= 40 ? HC_ROUGE : HC_OR, 2, HF_CHIFFRE);
	}
	hf_centre(HI_MOI, x + C / 2 + mx * (C / 2 - 8), y + C / 2 - mz * (C / 2 - 8), 0.85f, 0, HC_BLANC);
}
