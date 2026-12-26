/* gu_gl.c : sceGu / sceGum de la PSP refaits sur WebGL 2 (OpenGL ES 3). Le code du jeu (PSP/src) dessine comme sur la console, à la définition de l'écran.

   Chaque sceGuDrawArray est noté dans une liste, exécutée à la fin de l'image :
   - géométrie fabriquée pendant l'image (sceGuGetMemory : ombres, HUD, effets) : mise en triangles, regroupée quand rien ne change, envoyée en une fois ;
   - géométrie fixe (carte, personnages) : envoyée une fois à la carte graphique et gardée, retrouvée par son adresse.
   Quand le jeu signale des données modifiées (sceKernelDcacheWriteback*, chargement), une empreinte dit ce qui doit être renvoyé. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdio.h>
#include <GLES3/gl3.h>
#include <pspkernel.h>
#include <pspgu.h>
#include <pspgum.h>
#include "gu_base.h"
#include "portable.h"

#define EL 480.0f
#define EH 272.0f

/* ------------------------------------------------------------------ état */
typedef struct {
	GLuint tex; float biais, us, vs, uo, vo;          /* us.. : échelle et décalage des UV (géométrie fixe) */
	u8 texture, lisse, bord_u, bord_v, remplace, alpha_tex, melange, test_alpha;   /* melange : 0 non, 1 normal, 2 additif */
	u8 dos, prof, prof_ecrit, brume, lumiere, deux_d; s16 decal;
	float b_pres, b_loin; u32 b_coul;
} Etat;
typedef struct { float dir[3][3], coul[3][3], amb[4], spec[3], brillance; } Lumieres;
typedef struct { float m[16]; } Mat;
typedef struct { float v[8 * 12]; } Os;
typedef struct { const void *v; const u16 *ix; int n, type, nb_v; u32 empreinte, revue; GLuint vao, vbo, ibo; int vu; } Maille;
typedef struct { Etat e; int genre, mvp, mod, os, lum; Maille *g; int debut, n; } Cmd;   /* genre : 0 libre, 1 maille, 2 effacer la profondeur, 3 effacer tout */
typedef struct { float u, v; u32 c; float x, y, z; } Som;   /* sommet commun de la géométrie libre */

static Etat e; static Lumieres lum; static Os os; static u8 actif[GU_NB_ETATS], comp0;
static const void *t_px[8]; static int t_w, t_h, t_psm, t_niv, t_swz; static const u32 *t_clut; static int t_sale; static u32 brume_c, clair_c;
static float spec_mat[3], spec_lum[3];
static Mat m_proj, m_vue, m_mod; static int mode_m, sale_m = 1, sale_o = 1, sale_l = 1;

#define MAX_CMD 6000
static Cmd cmds[MAX_CMD]; static int nc;
static Mat *mats; static int nm, cm_; static Os *oss; static int no, co_; static Lumieres lums[256]; static int nl;
static Som *libres; static int ns, cs_;
#define ARENE (6 << 20)
static u8 *arene; static int arene_n;
static int image_no; static u32 revue = 1;
int gl_stat_appels, gl_stat_tris;

void gl_a_revoir(void) { revue++; }
static u32 empreinte(const void *p, size_t n, u32 h) {   /* quatre voies, rapide : comparée seulement après un signalement */
	const u32 *q = p; size_t k = n / 16; u32 a = h ^ 0x9e3779b1u, b = h + 0x85ebca77u, c = h ^ 0xc2b2ae3du, d = h + 0x27d4eb2fu;
	for (; k--; q += 4) { a = (a ^ q[0]) * 0x9e3779b1u; b = (b ^ q[1]) * 0x85ebca77u; c = (c ^ q[2]) * 0xc2b2ae3du; d = (d ^ q[3]) * 0x27d4eb2fu; a ^= a >> 15; c ^= c >> 13; }
	const u8 *r = (const u8 *)q; for (size_t i = 0; i < (n & 15); i++) a = (a ^ r[i]) * 16777619u;
	return a ^ (b << 7 | b >> 25) ^ (c << 13 | c >> 19) ^ (d << 19 | d >> 13);
}

/* ------------------------------------------------------------------ programmes */
static const char *VS_COMMUN = "#version 300 es\nprecision highp float; precision highp int;\n"
	"uniform mat4 u_mvp; uniform vec4 u_uv; uniform float u_decal; out vec4 v_c; out vec2 v_t; out float v_w;\n";
static const char *VS_SIMPLE = "layout(location=0) in vec3 a_p; layout(location=1) in vec2 a_t; layout(location=2) in vec4 a_c;\n"
	"void main() { gl_Position = u_mvp * vec4(a_p, 1.0); v_w = gl_Position.w; gl_Position.z -= u_decal * gl_Position.w; v_c = a_c; v_t = a_t * u_uv.xy + u_uv.zw; }\n";
static const char *VS_PEAU = "layout(location=0) in vec3 a_p; layout(location=1) in vec2 a_t; layout(location=2) in vec4 a_c; layout(location=3) in vec3 a_n; layout(location=4) in vec4 a_w0; layout(location=5) in vec4 a_w1;\n"
	"uniform vec4 u_os[24]; uniform mat3 u_mod; uniform vec3 u_ld[3]; uniform vec3 u_lc[3]; uniform vec4 u_amb; uniform vec4 u_spec; uniform float u_lum;\n"
	"void main() {\n"
	" vec4 A = vec4(0.0), B = vec4(0.0), C = vec4(0.0);\n"
	" for (int i = 0; i < 4; i++) { float w = a_w0[i], q = a_w1[i]; A += u_os[i*3]*w + u_os[i*3+12]*q; B += u_os[i*3+1]*w + u_os[i*3+13]*q; C += u_os[i*3+2]*w + u_os[i*3+14]*q; }\n"
	" vec4 p = vec4(a_p, 1.0); vec4 m = vec4(dot(A, p), dot(B, p), dot(C, p), 1.0);\n"
	" gl_Position = u_mvp * m; v_w = gl_Position.w; gl_Position.z -= u_decal * gl_Position.w; v_t = a_t * u_uv.xy + u_uv.zw;\n"
	" if (u_lum > 0.5) {\n"
	"  vec3 n = u_mod * vec3(dot(A.xyz, a_n), dot(B.xyz, a_n), dot(C.xyz, a_n)); float l = length(n); n = l > 0.0 ? n / l : vec3(0.0, 1.0, 0.0);\n"
	"  vec3 s = u_amb.rgb; for (int i = 0; i < 3; i++) s += u_lc[i] * max(dot(n, u_ld[i]), 0.0);\n"
	"  vec3 c = a_c.rgb * s; if (u_spec.w > 0.0) { float h = dot(n, normalize(u_ld[0] + vec3(0.0, 0.0, 1.0))); if (h > 0.0) c += u_spec.rgb * pow(h, u_spec.w); }\n"
	"  v_c = vec4(min(c, 1.0), a_c.a * u_amb.a);\n"
	" } else v_c = a_c; }\n";
static const char *FS = "precision mediump float; uniform sampler2D u_tex; uniform vec4 u_bc; uniform highp vec2 u_bd; uniform vec4 u_f; in vec4 v_c; in vec2 v_t; in highp float v_w; out vec4 o_c;\n"
	/* u_f : x biais de niveau, y seuil alpha, z 1 = la texture remplace la couleur, w 1 = alpha de la texture ; u_bc.a : 1 = brume */
	"void main() { vec4 c = v_c;\n"
	"#ifdef TEXTURE\n vec4 t = texture(u_tex, v_t, u_f.x); float a = mix(1.0, t.a, u_f.w); c = u_f.z > 0.5 ? vec4(t.rgb, mix(v_c.a, t.a, u_f.w)) : vec4(c.rgb * t.rgb, c.a * a);\n#endif\n"
	"#ifdef SEUIL\n if (c.a <= u_f.y) discard;\n#endif\n"
	" highp float k = clamp((u_bd.y - v_w) * u_bd.x, 0.0, 1.0); o_c = vec4(mix(c.rgb, mix(u_bc.rgb, c.rgb, k), u_bc.a), c.a); }\n";
typedef struct { GLuint p; GLint mvp, uv, decal, os, mod, ld, lc, amb, spec, lum, bc, bd, f; int c_mvp, c_mod, c_os, c_lum; float d_uv[4], d_f[4], d_b[6], d_decal, d_lum; } Prog;
static Prog progs[2][3];   /* [peau][sans texture, texture, texture + seuil] */
static GLuint compiler(GLenum t, const char *a, const char *b, const char *c) {
	const char *s[3] = {a, b, c}; GLuint o = glCreateShader(t); glShaderSource(o, 3, s, 0); glCompileShader(o); GLint ok; glGetShaderiv(o, GL_COMPILE_STATUS, &ok);
	if (!ok) { char l[800]; glGetShaderInfoLog(o, sizeof l, 0, l); fprintf(stderr, "shader : %s\n", l); } return o;
}
static void programmes(void) {
	static const char *def[3] = {"", "#define TEXTURE\n", "#define TEXTURE\n#define SEUIL\n"};
	for (int k = 0; k < 2; k++) for (int f = 0; f < 3; f++) {
		Prog *p = &progs[k][f]; p->p = glCreateProgram();
		glAttachShader(p->p, compiler(GL_VERTEX_SHADER, VS_COMMUN, k ? VS_PEAU : VS_SIMPLE, "")); glAttachShader(p->p, compiler(GL_FRAGMENT_SHADER, "#version 300 es\n", def[f], FS)); glLinkProgram(p->p);
		GLint ok; glGetProgramiv(p->p, GL_LINK_STATUS, &ok); if (!ok) { char l[800]; glGetProgramInfoLog(p->p, sizeof l, 0, l); fprintf(stderr, "programme : %s\n", l); }
#define U(c, n) p->c = glGetUniformLocation(p->p, n)
		U(mvp, "u_mvp"); U(uv, "u_uv"); U(decal, "u_decal"); U(os, "u_os[0]"); U(mod, "u_mod"); U(ld, "u_ld[0]"); U(lc, "u_lc[0]"); U(amb, "u_amb"); U(spec, "u_spec"); U(lum, "u_lum"); U(bc, "u_bc"); U(bd, "u_bd"); U(f, "u_f");
		glUseProgram(p->p); glUniform1i(glGetUniformLocation(p->p, "u_tex"), 0); p->c_mvp = p->c_mod = p->c_os = p->c_lum = -1; memset(p->d_uv, 0x7f, sizeof p->d_uv + sizeof p->d_f + sizeof p->d_b + 8);
	}
}

/* ------------------------------------------------------------------ textures */
typedef struct { const void *px; const u32 *clut; int w, h, psm, niv; u32 empreinte, revue; GLuint t; int vu; u8 lisse, bu, bv; } Texture;
#define MAX_TEX_GL 512
static Texture texs[MAX_TEX_GL]; static int nt; static GLuint blanche; static float aniso;
static u32 *travail; static size_t travail_n;
static void lire_niveau(const Texture *t, int l, u32 *o) {
	int w = t->w >> l, h = t->h >> l; const void *px = t_px[l];
	if (t->psm == GU_PSM_T8) {
		const u8 *s = px;
		if (t_swz && w >= 16 && h >= 8) { for (int by = 0; by < h; by += 8) for (int bx = 0; bx < w; bx += 16) for (int j = 0; j < 8; j++) { u32 *d = o + (by + j) * w + bx; for (int i = 0; i < 16; i++) d[i] = t->clut[*s++]; } }
		else for (int i = 0; i < w * h; i++) o[i] = t->clut[s[i]];
	} else if (t->psm == GU_PSM_8888) memcpy(o, px, w * h * 4);
	else { const u16 *s = px; for (int i = 0; i < w * h; i++) { u32 c = s[i], r, v, b, a = 255;
		if (t->psm == GU_PSM_4444) { r = (c & 15) * 17; v = (c >> 4 & 15) * 17; b = (c >> 8 & 15) * 17; a = (c >> 12) * 17; }
		else if (t->psm == GU_PSM_5551) { r = (c & 31) * 255 / 31; v = (c >> 5 & 31) * 255 / 31; b = (c >> 10 & 31) * 255 / 31; a = c >> 15 ? 255 : 0; }
		else { r = (c & 31) * 255 / 31; v = (c >> 5 & 63) * 255 / 63; b = (c >> 11) * 255 / 31; }
		o[i] = a << 24 | b << 16 | v << 8 | r; } }
}
static GLuint tex_courante;
static void lier(GLuint t) { if (t != tex_courante) { glBindTexture(GL_TEXTURE_2D, t); tex_courante = t; } }
static void envoyer_tex(Texture *t) {
	size_t n = (size_t)t->w * t->h; if (n > travail_n) { free(travail); travail = malloc(n * 4); travail_n = n; }
	if (!t->t) { glGenTextures(1, &t->t); } lier(t->t);
	for (int l = 0; l < t->niv; l++) { lire_niveau(t, l, travail); glTexImage2D(GL_TEXTURE_2D, l, GL_RGBA8, t->w >> l, t->h >> l, 0, GL_RGBA, GL_UNSIGNED_BYTE, travail); }
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_LEVEL, t->niv - 1);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, t->niv > 1 ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
	if (aniso > 1 && t->niv > 1) glTexParameterf(GL_TEXTURE_2D, 0x84FE, aniso);
	t->bu = t->bv = 255;
}
static GLuint texture_voulue(void) {   /* la texture décrite par sceGuTexMode / TexImage / ClutLoad */
	static int derniere = -1; if (!t_px[0]) return blanche;
	Texture *t = 0; const u32 *cl = t_psm == GU_PSM_T8 ? t_clut : 0;
#define PAREIL(q) ((q)->t && (q)->px == t_px[0] && (q)->clut == cl && (q)->w == t_w && (q)->h == t_h && (q)->psm == t_psm && (q)->niv == t_niv)
	if (derniere >= 0 && derniere < nt && PAREIL(&texs[derniere])) t = &texs[derniere];
	else for (int i = 0; i < nt; i++) if (PAREIL(&texs[i])) { t = &texs[i]; derniere = i; break; }
	if (t && t->revue == revue) { t->vu = image_no; return t->t; }
	int oct = t_psm == GU_PSM_T8 ? 1 : t_psm == GU_PSM_8888 ? 4 : 2; u32 h = cl ? empreinte(cl, 1024, 1) : 1; for (int l = 0; l < t_niv; l++) h = empreinte(t_px[l], (size_t)(t_w >> l) * (t_h >> l) * oct, h);
	if (!t) { int k = -1; for (int i = 0; i < nt && k < 0; i++) if (!texs[i].t) k = i; if (k < 0) { if (nt >= MAX_TEX_GL) return blanche; k = nt++; } t = &texs[k]; memset(t, 0, sizeof *t); t->px = t_px[0]; t->clut = cl; t->w = t_w; t->h = t_h; t->psm = t_psm; t->niv = t_niv; t->empreinte = ~h; derniere = k; }
	if (t->empreinte != h) { envoyer_tex(t); t->empreinte = h; }
	t->revue = revue; t->vu = image_no; return t->t;
}
/* image en haute définition décodée par le navigateur (affiches des menus) */
GLuint gl_image(int w, int h, const void *rgba) {
	GLuint t; glGenTextures(1, &t); lier(t); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, rgba); glGenerateMipmap(GL_TEXTURE_2D);
	glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
	return t;
}
static GLuint t_directe; void gl_texture_directe(unsigned int t) { t_directe = t; t_w = 512; t_h = 256; t_sale = 1; tex_courante = 0; }

/* ------------------------------------------------------------------ mailles gardées sur la carte graphique */
#define MAX_MAILLES 8192
static Maille *tas[MAX_MAILLES * 2]; static int nb_mailles;
static u32 cle(const void *v, const void *ix, int n) { u32 h = (u32)(uintptr_t)v * 2654435761u ^ (u32)(uintptr_t)ix * 40503u ^ (u32)n * 97u; return (h ^ h >> 15) & (MAX_MAILLES * 2 - 1); }
static int taille_sommet(int type) {
	int c = type >> 2 & 7, t = type & 3, v = type >> 7 & 3, n = 0; if (type & GU_WEIGHT_8BIT) n += 8; n += t == 3 ? 8 : t == 2 ? 4 : 0; n += c == 7 ? 4 : c ? 2 : 0; if (type & GU_NORMAL_32BITF) n += 12; n += v == 3 ? 12 : 6;
	return n;
}
#define ATT(i, n, t, norme, pas, d) (glEnableVertexAttribArray(i), glVertexAttribPointer(i, n, t, norme, pas, (void *)(uintptr_t)(d)))
static void envoyer_maille(Maille *g) {
	if (!g->vao) { glGenVertexArrays(1, &g->vao); glGenBuffers(1, &g->vbo); if (g->ix) glGenBuffers(1, &g->ibo); }
	glBindVertexArray(g->vao); glBindBuffer(GL_ARRAY_BUFFER, g->vbo); int ts = taille_sommet(g->type), d = 0;
	if ((g->type >> 7 & 3) == 2) {   /* sommets compacts (12 octets : uv, couleur 5650, position) : couleur élargie */
		typedef struct { s16 u, v; u32 c; s16 x, y, z, _; } S16; S16 *o = malloc(g->nb_v * sizeof *o); const u16 *q = g->v;
		for (int i = 0; i < g->nb_v; i++, q += 6) { u32 c = q[2]; o[i] = (S16){(s16)q[0], (s16)q[1], 0xff000000u | (c >> 11) * 255 / 31 << 16 | (c >> 5 & 63) * 255 / 63 << 8 | (c & 31) * 255 / 31, (s16)q[3], (s16)q[4], (s16)q[5], 0}; }
		glBufferData(GL_ARRAY_BUFFER, g->nb_v * sizeof *o, o, GL_STATIC_DRAW); free(o); ATT(1, 2, GL_SHORT, 1, 16, 0); ATT(2, 4, GL_UNSIGNED_BYTE, 1, 16, 4); ATT(0, 3, GL_SHORT, 1, 16, 8);
	} else {
		glBufferData(GL_ARRAY_BUFFER, (size_t)g->nb_v * ts, g->v, GL_STATIC_DRAW);
		if (g->type & GU_WEIGHT_8BIT) { ATT(4, 4, GL_UNSIGNED_BYTE, 0, ts, 0); ATT(5, 4, GL_UNSIGNED_BYTE, 0, ts, 4); d = 8; }
		if ((g->type & 3) == 3) { ATT(1, 2, GL_FLOAT, 0, ts, d); d += 8; }
		ATT(2, 4, GL_UNSIGNED_BYTE, 1, ts, d); d += 4; if (g->type & GU_NORMAL_32BITF) { ATT(3, 3, GL_FLOAT, 0, ts, d); d += 12; } ATT(0, 3, GL_FLOAT, 0, ts, d);
	}
	if (g->ix) { glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, g->ibo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, g->n * 2, g->ix, GL_STATIC_DRAW); }
	glBindVertexArray(0);
}
static Maille *maille(int type, int n, const u16 *ix, const void *v) {
	u32 k = cle(v, ix, n); Maille *g = 0; while (tas[k]) { if (tas[k]->v == v && tas[k]->ix == ix && tas[k]->n == n && tas[k]->type == type) { g = tas[k]; break; } k = (k + 1) & (MAX_MAILLES * 2 - 1); }
	if (g && g->revue == revue) { g->vu = image_no; return g; }
	int nv = n; if (ix) { nv = 0; for (int i = 0; i < n; i++) if (ix[i] >= nv) nv = ix[i] + 1; }
	u32 h = empreinte(v, (size_t)nv * taille_sommet(type), 7); if (ix) h = empreinte(ix, n * 2, h);
	if (!g) { if (nb_mailles >= MAX_MAILLES) return 0; g = calloc(1, sizeof *g); g->v = v; g->ix = ix; g->n = n; g->type = type; g->empreinte = ~h; tas[k] = g; nb_mailles++; }
	if (g->empreinte != h) { g->nb_v = nv; envoyer_maille(g); g->empreinte = h; }
	g->revue = revue; g->vu = image_no; return g;
}
static void nettoyer(void) {   /* ce qui n'a pas été dessiné depuis longtemps (ancienne carte) est rendu */
	static Maille *garde[MAX_MAILLES]; int n = 0;
	for (int i = 0; i < MAX_MAILLES * 2; i++) if (tas[i]) { Maille *g = tas[i]; tas[i] = 0; if (image_no - g->vu > 900) { glDeleteVertexArrays(1, &g->vao); glDeleteBuffers(1, &g->vbo); if (g->ibo) glDeleteBuffers(1, &g->ibo); free(g); nb_mailles--; } else garde[n++] = g; }
	for (int i = 0; i < n; i++) { u32 k = cle(garde[i]->v, garde[i]->ix, garde[i]->n); while (tas[k]) k = (k + 1) & (MAX_MAILLES * 2 - 1); tas[k] = garde[i]; }
	for (int i = 0; i < nt; i++) if (texs[i].t && image_no - texs[i].vu > 900) { glDeleteTextures(1, &texs[i].t); if (tex_courante == texs[i].t) tex_courante = 0; memset(&texs[i], 0, sizeof texs[i]); }
}

/* ------------------------------------------------------------------ sceGu : état */
void sceGuEnable(int k) { actif[k] = 1; } void sceGuDisable(int k) { actif[k] = 0; }
void sceGuBlendFunc(int op, int src, int dst, unsigned int fs, unsigned int fd) { (void)op; (void)src; (void)fs; (void)fd; e.melange = dst == GU_FIX ? 2 : 1; }
static u8 seuil_a; void sceGuAlphaFunc(int f, int ref, int masque) { (void)f; (void)masque; seuil_a = ref; }
static u8 masque_z; void sceGuDepthMask(int m) { masque_z = m; }
void sceGuDepthOffset(int o) { e.decal = o; }
void sceGuFog(float pres, float loin, unsigned int c) { e.b_pres = pres; e.b_loin = loin; brume_c = c; }
void sceGuTexMode(int psm, int niv, int a, int s) { (void)a; t_psm = psm; t_niv = niv + 1; t_swz = s; t_sale = 1; t_directe = 0; }
void sceGuTexImage(int l, int w, int h, int bw, const void *px) { (void)bw; if (!l) { t_w = w; t_h = h; } t_px[l] = px; t_sale = 1; }
void sceGuClutLoad(int blocs, const void *c) { (void)blocs; t_clut = c; t_sale = 1; }
void sceGuTexFunc(int f, int cc) { e.remplace = f == GU_TFX_REPLACE; e.alpha_tex = cc == GU_TCC_RGBA; }
void sceGuTexFilter(int a, int b) { (void)a; (void)b; e.lisse = 1; }   /* écran bien plus fin que celui de la console : toujours lissé */
void sceGuTexWrap(int u, int v) { e.bord_u = u; e.bord_v = v; }
void sceGuTexScale(float u, float v) { e.us = u; e.vs = v; } void sceGuTexOffset(float u, float v) { e.uo = u; e.vo = v; }
void sceGuTexLevelMode(int m, float b) { (void)m; e.biais = b; }
#define C3(o, c) ((o)[0] = ((c) & 255) / 255.0f, (o)[1] = ((c) >> 8 & 255) / 255.0f, (o)[2] = ((c) >> 16 & 255) / 255.0f)
void sceGuLight(int i, int type, int comp, const ScePspFVector3 *p) { (void)type; float l = sqrtf(p->x * p->x + p->y * p->y + p->z * p->z) + 1e-9f; lum.dir[i][0] = p->x / l; lum.dir[i][1] = p->y / l; lum.dir[i][2] = p->z / l; if (!i) comp0 = comp; sale_l = 1; }
void sceGuLightColor(int i, int comp, unsigned int c) { if (comp & GU_DIFFUSE) C3(lum.coul[i], c); if ((comp & GU_SPECULAR) && !i) C3(spec_lum, c); sale_l = 1; }
void sceGuAmbient(unsigned int c) { C3(lum.amb, c); lum.amb[3] = (c >> 24) / 255.0f; sale_l = 1; }
void sceGuMaterial(int comp, unsigned int c) { if (comp & GU_SPECULAR) C3(spec_mat, c); sale_l = 1; } void sceGuSpecular(float p) { lum.brillance = p; sale_l = 1; }
void sceGuBoneMatrix(unsigned int i, const ScePspFMatrix4 *m) {
	float *o = &os.v[i * 12], n[12] = {m->x.x, m->y.x, m->z.x, m->w.x, m->x.y, m->y.y, m->z.y, m->w.y, m->x.z, m->y.z, m->z.z, m->w.z};
	for (int k = 0; k < 12; k++) o[k] = n[k] * (1 / 128.0f); sale_o = 1;   /* poids sur 8 bits : 128 = 1 */
}
void sceGuClear(int quoi) { if (nc < MAX_CMD) { cmds[nc].genre = quoi & GU_COLOR_BUFFER_BIT ? 3 : 2; nc++; } }
void *sceGuGetMemory(int n) { n = (n + 15) & ~15; if (arene_n + n > ARENE) { fprintf(stderr, "arène pleine\n"); arene_n = 0; } void *r = arene + arene_n; arene_n += n; return r; }

/* ------------------------------------------------------------------ sceGum */
static Mat *cour(void) { sale_m = 1; return mode_m == GU_PROJECTION ? &m_proj : mode_m == GU_VIEW ? &m_vue : &m_mod; }
static void mul(Mat *o, const Mat *a, const Mat *b) { Mat r; for (int c = 0; c < 4; c++) for (int l = 0; l < 4; l++) r.m[c * 4 + l] = a->m[l] * b->m[c * 4] + a->m[4 + l] * b->m[c * 4 + 1] + a->m[8 + l] * b->m[c * 4 + 2] + a->m[12 + l] * b->m[c * 4 + 3]; *o = r; }
static const Mat ident = {{1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1}};
static void par(const Mat *b) { Mat *m = cour(); mul(m, m, b); }
void sceGumMatrixMode(int m) { mode_m = m; } void sceGumLoadIdentity(void) { *cour() = ident; } void sceGumLoadMatrix(const ScePspFMatrix4 *m) { memcpy(cour(), m, 64); } void gumLoadIdentity(ScePspFMatrix4 *m) { memcpy(m, &ident, 64); }
void sceGumTranslate(const ScePspFVector3 *t) { Mat b = ident; b.m[12] = t->x; b.m[13] = t->y; b.m[14] = t->z; par(&b); }
void sceGumScale(const ScePspFVector3 *s) { Mat b = ident; b.m[0] = s->x; b.m[5] = s->y; b.m[10] = s->z; par(&b); }
void sceGumRotateX(float a) { Mat b = ident; float c = cosf(a), s = sinf(a); b.m[5] = c; b.m[6] = s; b.m[9] = -s; b.m[10] = c; par(&b); }
void sceGumRotateY(float a) { Mat b = ident; float c = cosf(a), s = sinf(a); b.m[0] = c; b.m[2] = -s; b.m[8] = s; b.m[10] = c; par(&b); }
void sceGumRotateZ(float a) { Mat b = ident; float c = cosf(a), s = sinf(a); b.m[0] = c; b.m[1] = s; b.m[4] = -s; b.m[5] = c; par(&b); }
static float vl = EL;   /* largeur virtuelle : 480 sur un écran 16/9, plus sur un téléphone allongé (le décor continue sur les côtés) */
float gl_marge(void) { return (vl - EL) * 0.5f; }
float gl_rapport(void) { return vl / EH; }
void sceGumPerspective(float fov, float aspect, float p, float l) { float f = 1 / tanf(fov * 0.5f * 0.017453292f); Mat b = {{0}}; b.m[0] = f / (aspect * vl / EL); b.m[5] = f; b.m[10] = (l + p) / (p - l); b.m[11] = -1; b.m[14] = 2 * l * p / (p - l); par(&b); }
void sceGumLookAt(ScePspFVector3 *o, ScePspFVector3 *v, ScePspFVector3 *h) {
	float f[3] = {v->x - o->x, v->y - o->y, v->z - o->z}, l = 1 / (sqrtf(f[0] * f[0] + f[1] * f[1] + f[2] * f[2]) + 1e-9f); for (int i = 0; i < 3; i++) f[i] *= l;
	float s[3] = {f[1] * h->z - f[2] * h->y, f[2] * h->x - f[0] * h->z, f[0] * h->y - f[1] * h->x}; l = 1 / (sqrtf(s[0] * s[0] + s[1] * s[1] + s[2] * s[2]) + 1e-9f); for (int i = 0; i < 3; i++) s[i] *= l;
	float u[3] = {s[1] * f[2] - s[2] * f[1], s[2] * f[0] - s[0] * f[2], s[0] * f[1] - s[1] * f[0]};
	Mat b = {{s[0], u[0], -f[0], 0, s[1], u[1], -f[1], 0, s[2], u[2], -f[2], 0, 0, 0, 0, 1}}; par(&b); ScePspFVector3 t = {-o->x, -o->y, -o->z}; sceGumTranslate(&t);
}

/* ------------------------------------------------------------------ dessin */
static int i_mvp, i_mod, i_os, i_lum;
static void matrices(void) {
	if (!sale_m) return; if (nm + 2 > cm_) { cm_ = cm_ ? cm_ * 2 : 1024; mats = realloc(mats, cm_ * sizeof *mats); }
	Mat a; mul(&a, &m_proj, &m_vue); mul(&mats[nm], &a, &m_mod); mats[nm + 1] = m_mod; i_mvp = nm; i_mod = nm + 1; nm += 2; sale_m = 0;
}
static Som *place(int n) { if (ns + n > cs_) { cs_ = cs_ ? cs_ * 2 : 65536; while (ns + n > cs_) cs_ *= 2; libres = realloc(libres, cs_ * sizeof *libres); } Som *r = libres + ns; ns += n; return r; }
static Som lire(int type, const u8 *p, int i) {
	Som o = {0, 0, 0xffffffff, 0, 0, 0}; if (type & GU_TRANSFORM_2D && (type >> 7 & 3) == 2) { p += i * ((type & 3) == 3 ? 20 : 12); }   /* 2D en entiers : sommets alignés sur 4 octets */
	else p += i * taille_sommet(type);
	if ((type & 3) == 3) { memcpy(&o.u, p, 8); p += 8; } if ((type >> 2 & 7) == 7) { memcpy(&o.c, p, 4); p += 4; }
	if ((type >> 7 & 3) == 3) memcpy(&o.x, p, 12); else { s16 q[3]; memcpy(q, p, 6); o.x = q[0]; o.y = q[1]; o.z = q[2]; }
	return o;
}
static void etat_final(int type) {
	e.deux_d = (type & GU_TRANSFORM_2D) != 0; e.texture = actif[GU_TEXTURE_2D] && (type & 3); e.dos = actif[GU_CULL_FACE] && !e.deux_d; e.prof = actif[GU_DEPTH_TEST] && !e.deux_d; e.prof_ecrit = e.prof && !masque_z; e.brume = actif[GU_FOG] && !e.deux_d;
	e.lumiere = actif[GU_LIGHTING]; e.test_alpha = actif[GU_ALPHA_TEST] ? seuil_a : 0; e.b_coul = e.brume ? brume_c : 0;
	if (e.texture) { if (t_sale) { static GLuint der; der = t_directe ? t_directe : texture_voulue(); e.tex = der; t_sale = 0; } } else t_sale = 1;
}
static Cmd *commande(int genre) {
	if (nc >= MAX_CMD) return 0; Cmd *c = &cmds[nc++]; c->genre = genre; c->e = e; if (!actif[GU_BLEND]) c->e.melange = 0;
	if (!c->e.texture) { c->e.tex = 0; c->e.biais = 0; c->e.us = c->e.vs = 1; c->e.uo = c->e.vo = 0; c->e.bord_u = c->e.bord_v = c->e.remplace = c->e.alpha_tex = 0; } if (!c->e.brume) c->e.b_pres = c->e.b_loin = 0;
	return c;
}
static void libre(int prim, int type, int n, const u16 *ix, const u8 *v) {
	int k0 = ns, d2 = (type & GU_TRANSFORM_2D) != 0; float us = 1, vs = 1, uo = 0, vo = 0;
	if (d2) { if (e.texture && t_w) { us = 1.0f / t_w; vs = 1.0f / t_h; } } else { us = e.us; vs = e.vs; uo = e.uo; vo = e.vo; }
#define L(i) lire(type, v, ix ? ix[i] : (i))
	if (prim == GU_TRIANGLES) { Som *o = place(n); for (int i = 0; i < n; i++) o[i] = L(i); }
	else if (prim == GU_TRIANGLE_STRIP) { if (n < 3) return; Som *o = place((n - 2) * 3); for (int i = 0; i + 2 < n; i++) { *o++ = L(i); *o++ = L(i + 1 + (i & 1)); *o++ = L(i + 2 - (i & 1)); } }
	else if (prim == GU_TRIANGLE_FAN) { if (n < 3) return; Som *o = place((n - 2) * 3); for (int i = 1; i + 1 < n; i++) { *o++ = L(0); *o++ = L(i); *o++ = L(i + 1); } }
	else if (prim == GU_SPRITES) { Som *o = place(n / 2 * 6); for (int i = 0; i + 1 < n; i += 2) { Som a = L(i), b = L(i + 1), c = b, d = b; a.c = b.c; c.y = a.y; c.v = a.v; d.x = a.x; d.u = a.u; *o++ = a; *o++ = c; *o++ = b; *o++ = a; *o++ = b; *o++ = d; } }
	else if (prim == GU_LINES) {   /* un trait d'un point de console : un ruban */
		Som *o = place(n / 2 * 6); Mat t; if (!d2) { mul(&t, &m_proj, &m_vue); mul(&t, &t, &m_mod); }
		for (int i = 0; i + 1 < n; i += 2) { Som a = L(i), b = L(i + 1); float dx, dy, dz = 0;
			if (d2) { dx = -(b.y - a.y); dy = b.x - a.x; float l = sqrtf(dx * dx + dy * dy) + 1e-6f; dx *= 0.5f / l; dy *= 0.5f / l; a.x += 0.5f; a.y += 0.5f; b.x += 0.5f; b.y += 0.5f; }
			else {   /* largeur dans le monde, perpendiculaire au trait et au regard */
				const float *V = m_vue.m; float ex = -(V[0] * V[12] + V[1] * V[13] + V[2] * V[14]), ey = -(V[4] * V[12] + V[5] * V[13] + V[6] * V[14]), ez = -(V[8] * V[12] + V[9] * V[13] + V[10] * V[14]);
				float tx = b.x - a.x, ty = b.y - a.y, tz = b.z - a.z, rx = a.x - ex, ry = a.y - ey, rz = a.z - ez; dx = ty * rz - tz * ry; dy = tz * rx - tx * rz; dz = tx * ry - ty * rx; float l = sqrtf(dx * dx + dy * dy + dz * dz) + 1e-6f, w = 0.012f; dx *= w / l; dy *= w / l; dz *= w / l; }
			Som q[4] = {a, a, b, b}; q[0].x -= dx; q[0].y -= dy; q[0].z -= dz; q[1].x += dx; q[1].y += dy; q[1].z += dz; q[2].x += dx; q[2].y += dy; q[2].z += dz; q[3].x -= dx; q[3].y -= dy; q[3].z -= dz;
			*o++ = q[0]; *o++ = q[1]; *o++ = q[2]; *o++ = q[0]; *o++ = q[2]; *o++ = q[3]; }
	} else return;
#undef L
	int m = ns - k0; if (m <= 0) return; Som *s = libres + k0;
	if (us != 1 || vs != 1 || uo != 0 || vo != 0) for (int i = 0; i < m; i++) { s[i].u = s[i].u * us + uo; s[i].v = s[i].v * vs + vo; }
	if (d2) {
		if (vl > EL + 0.5f && m <= 24) {   /* fond plein écran : continué jusqu'aux bords d'un écran plus large */
			float mg = gl_marge(), x0 = 1e9f, x1 = -1e9f; for (int i = 0; i < m; i++) { if (s[i].x < x0) x0 = s[i].x; if (s[i].x > x1) x1 = s[i].x; }
			if (x0 <= 0.5f && x1 >= EL - 0.5f) {
				if (e.texture) { float k = vl / EL; for (int i = 0; i < m; i++) { s[i].x = EL / 2 + (s[i].x - EL / 2) * k; s[i].y = EH / 2 + (s[i].y - EH / 2) * k; } }
				else for (int i = 0; i < m; i++) { if (s[i].x <= 0.5f) s[i].x -= mg; else if (s[i].x >= EL - 0.5f) s[i].x += mg; }
			}
		}
		for (int i = 0; i < m; i++) { s[i].x = (s[i].x - EL / 2) * (2 / vl); s[i].y = 1 - s[i].y * (2 / EH); s[i].z = 0; }
	}
	Etat garde = e; e.us = e.vs = 1; e.uo = e.vo = 0; Cmd *c = commande(0); e = garde; if (!c) return;
	if (!d2) matrices(); c->mvp = d2 ? -2 : i_mvp; c->debut = k0; c->n = m;
	Cmd *p = nc > 1 ? c - 1 : 0; if (p && !p->genre && p->mvp == c->mvp && p->debut + p->n == k0 && !memcmp(&p->e, &c->e, sizeof(Etat))) { p->n += m; nc--; }
}
void sceGuDrawArray(int prim, int type, int n, const void *ix, const void *v) {
	if (n <= 0) return; etat_final(type); const u8 *p = v;
	if ((p >= arene && p < arene + ARENE) || (type & GU_TRANSFORM_2D) || prim != GU_TRIANGLES) { libre(prim, type, n, ix, v); return; }
	Maille *g = maille(type & ~GU_INDEX_16BIT, n, ix, v); if (!g) return;
	Cmd *c = commande(1); if (!c) return; c->g = g; c->n = n; matrices(); c->mvp = i_mvp; c->mod = i_mod;
	if (type & GU_WEIGHT_8BIT) {
		if (sale_o) { if (no >= co_) { co_ = co_ ? co_ * 2 : 512; oss = realloc(oss, co_ * sizeof *oss); } oss[no] = os; i_os = no++; sale_o = 0; } c->os = i_os;
		if (sale_l) { Lumieres q = lum; for (int i = 0; i < 3; i++) { q.spec[i] = spec_mat[i] * spec_lum[i]; if (!actif[GU_LIGHT0 + i]) q.coul[i][0] = q.coul[i][1] = q.coul[i][2] = 0; } if (!(comp0 & GU_SPECULAR)) q.brillance = 0; if (nl < 256) nl++; lums[nl - 1] = q; i_lum = nl - 1; sale_l = 0; } c->lum = i_lum;
	}
}

/* ------------------------------------------------------------------ exécution */
static GLuint vao_l, vbo_l; static int el, eh;   /* taille de l'écran en points */
static void executer(void) {
	port_taille(&el, &eh); if (el < 1) el = 1; if (eh < 1) eh = 1;
	float r = (float)el / eh; int vx = 0, vy = 0, vw = el, vh = eh; if (r < EL / EH) { vh = (int)(el * EH / EL + 0.5f); vy = (eh - vh) / 2; }
	glViewport(0, 0, el, eh); glDisable(GL_SCISSOR_TEST); glDepthMask(1); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
	glViewport(vx, vy, vw, vh); if (vh < eh) { glEnable(GL_SCISSOR_TEST); glScissor(vx, vy, vw, vh); }
	if (ns) { glBindBuffer(GL_ARRAY_BUFFER, vbo_l); glBufferData(GL_ARRAY_BUFFER, ns * sizeof(Som), libres, GL_STREAM_DRAW); }
	glDepthFunc(GL_LEQUAL); glFrontFace(GL_CCW); glCullFace(GL_BACK); glBlendEquation(GL_FUNC_ADD);
	int a_mel = -1, a_dos = -1, a_prof = -1, a_ecr = 1; Prog *pr = 0; GLuint a_vao = 0; glBindVertexArray(0); tex_courante = 0; gl_stat_appels = gl_stat_tris = 0;
	glDisable(GL_BLEND); glDisable(GL_CULL_FACE); glDisable(GL_DEPTH_TEST);
	for (int i = 0; i < nc; i++) {
		Cmd *c = &cmds[i]; const Etat *q = &c->e;
		if (c->genre >= 2) { if (!a_ecr) { glDepthMask(1); a_ecr = 1; } if (c->genre == 3) glClearColor((clair_c & 255) / 255.0f, (clair_c >> 8 & 255) / 255.0f, (clair_c >> 16 & 255) / 255.0f, 1); glClear(c->genre == 3 ? GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT : GL_DEPTH_BUFFER_BIT); continue; }
		if (q->melange != a_mel) { a_mel = q->melange; if (a_mel) { glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, a_mel == 2 ? GL_ONE : GL_ONE_MINUS_SRC_ALPHA); } else glDisable(GL_BLEND); }
		if (q->dos != a_dos) { a_dos = q->dos; if (a_dos) glEnable(GL_CULL_FACE); else glDisable(GL_CULL_FACE); }
		if (q->prof != a_prof) { a_prof = q->prof; if (a_prof) glEnable(GL_DEPTH_TEST); else glDisable(GL_DEPTH_TEST); }
		if (q->prof_ecrit != a_ecr) { a_ecr = q->prof_ecrit; glDepthMask(a_ecr); }
		int peau = c->genre && (c->g->type & GU_WEIGHT_8BIT); Prog *p = &progs[peau][q->texture ? q->test_alpha ? 2 : 1 : 0]; if (p != pr) { glUseProgram(p->p); pr = p; }
		if (q->texture) {
			lier(q->tex); for (int k = 0; k < nt; k++) if (texs[k].t == q->tex) { Texture *t = &texs[k]; if (t->bu != q->bord_u) { t->bu = q->bord_u; glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, q->bord_u ? GL_CLAMP_TO_EDGE : GL_REPEAT); } if (t->bv != q->bord_v) { t->bv = q->bord_v; glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, q->bord_v ? GL_CLAMP_TO_EDGE : GL_REPEAT); } break; }
		}
		if (c->mvp != p->c_mvp) { p->c_mvp = c->mvp; glUniformMatrix4fv(p->mvp, 1, 0, c->mvp < 0 ? ident.m : mats[c->mvp].m); }
		float uv[4] = {q->us, q->vs, q->uo, q->vo}, f[4] = {q->biais, q->test_alpha / 255.0f, q->remplace, q->alpha_tex}, b[6] = {(q->b_coul & 255) / 255.0f, (q->b_coul >> 8 & 255) / 255.0f, (q->b_coul >> 16 & 255) / 255.0f, q->brume, q->brume ? 1 / (q->b_loin - q->b_pres) : 0, q->b_loin}, dc = q->decal * (2.0f / 65536);
		if (memcmp(uv, p->d_uv, 16)) { memcpy(p->d_uv, uv, 16); glUniform4fv(p->uv, 1, uv); }
		if (memcmp(f, p->d_f, 16)) { memcpy(p->d_f, f, 16); glUniform4fv(p->f, 1, f); }
		if (memcmp(b, p->d_b, 24)) { memcpy(p->d_b, b, 24); glUniform4fv(p->bc, 1, b); glUniform2fv(p->bd, 1, b + 4); }
		if (dc != p->d_decal) { p->d_decal = dc; glUniform1f(p->decal, dc); }
		if (peau) {
			if (c->os != p->c_os) { p->c_os = c->os; glUniform4fv(p->os, 24, oss[c->os].v); }
			if (c->mod != p->c_mod) { p->c_mod = c->mod; const float *m = mats[c->mod].m; float t[9] = {m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10]}; glUniformMatrix3fv(p->mod, 1, 0, t); }
			if (q->lumiere != p->d_lum) { p->d_lum = q->lumiere; glUniform1f(p->lum, q->lumiere); }
			if (q->lumiere && c->lum != p->c_lum) { p->c_lum = c->lum; Lumieres *l = &lums[c->lum]; glUniform3fv(p->ld, 3, l->dir[0]); glUniform3fv(p->lc, 3, l->coul[0]); glUniform4fv(p->amb, 1, l->amb); glUniform4f(p->spec, l->spec[0], l->spec[1], l->spec[2], l->brillance); }
		}
		GLuint va = c->genre ? c->g->vao : vao_l; if (va != a_vao) { glBindVertexArray(va); a_vao = va; }
		if (c->genre && c->g->ix) glDrawElements(GL_TRIANGLES, c->n, GL_UNSIGNED_SHORT, 0); else glDrawArrays(GL_TRIANGLES, c->genre ? 0 : c->debut, c->n);
		gl_stat_appels++; gl_stat_tris += c->n / 3;
	}
	glBindVertexArray(0); for (int k = 0; k < 6; k++) { Prog *p = &progs[k / 3][k % 3]; p->c_mvp = p->c_mod = p->c_os = p->c_lum = -1; }
	if (!a_ecr) glDepthMask(1);
}

/* ------------------------------------------------------------------ gu_base.h */
void *gu_vram_texture(unsigned int t) { (void)t; return 0; }   /* pas de mémoire vidéo adressable : le jeu garde ses textures en mémoire vive */
unsigned int gu_vram_libre(void) { return 0; } void gu_vram_reset(void) {}
void gu_swizzle8(unsigned char *o, const unsigned char *in, unsigned int w, unsigned int h) { for (unsigned by = 0; by < h; by += 8) for (unsigned bx = 0; bx < w; bx += 16) for (int j = 0; j < 8; j++, o += 16) memcpy(o, in + (by + j) * w + bx, 16); }
void gu_demarrer(void) {
	port_ecran(); programmes(); arene = malloc(ARENE); glGenVertexArrays(1, &vao_l); glGenBuffers(1, &vbo_l); glBindVertexArray(vao_l); glBindBuffer(GL_ARRAY_BUFFER, vbo_l); ATT(1, 2, GL_FLOAT, 0, 24, 0); ATT(2, 4, GL_UNSIGNED_BYTE, 1, 24, 8); ATT(0, 3, GL_FLOAT, 0, 24, 12); glBindVertexArray(0);
	u32 b = 0xffffffff; blanche = gl_image(1, 1, &b); if (port_anisotropie()) { GLfloat m = 1; glGetFloatv(0x84FF, &m); aniso = m > 8 ? 8 : m; }
	e.us = e.vs = 1; m_proj = m_vue = m_mod = ident;
}
void gu_debut_image(unsigned int ciel) {
	port_taille(&el, &eh); float r = (float)el / (eh > 0 ? eh : 1); vl = r > 2.4f ? 2.4f * EH : r * EH; if (vl < EL) vl = EL;
	clair_c = ciel; nc = nm = no = nl = ns = arene_n = 0; sale_m = sale_o = sale_l = 1; t_sale = 1; image_no++; if (image_no % 300 == 0) nettoyer(); sceGuClear(GU_COLOR_BUFFER_BIT | GU_DEPTH_BUFFER_BIT);
}
#ifdef TEST_AUTO
int port_dessiner(void);
#else
#define port_dessiner() 1
#endif
void gu_fin_image(void) { if (port_dessiner()) executer(); port_image_finie(); }
