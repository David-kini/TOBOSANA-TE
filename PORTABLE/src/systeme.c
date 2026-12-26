/* systeme.c : fichiers, sauvegardes, horloge, commandes, son et attente de l'écran, au-dessus du navigateur (PORTABLE/web/makila.js, objet MK).
   Asyncify laisse le jeu garder sa boucle de console : lire un fichier ou attendre l'écran suspend le programme, la page reste vivante. */
#include <emscripten.h>
#include <emscripten/html5.h>
#include <emscripten/html5_webgl.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>
#include <pspkernel.h>
#include <psprtc.h>
#include <pspctrl.h>
#include <pspaudiolib.h>
#include "portable.h"

int port_vide;
/* ------------------------------------------------------------------ fichiers */
struct Fich_ { u8 *d; long n, p, cap; int ecrit, garde; char nom[96]; };
EM_JS(int, js_existe, (const char *nom), { return MK.liste[UTF8ToString(nom)] ? 1 : 0; });
EM_JS(int, js_taille, (const char *nom), { return MK.liste[UTF8ToString(nom)][0]; });
EM_JS(int, js_pret, (const char *nom), { const f = MK.recus.get(UTF8ToString(nom)); return f instanceof Uint8Array ? f.length : 0; });
EM_ASYNC_JS(int, js_attendre_fichier, (const char *nom), { try { return (await MK.fichier(UTF8ToString(nom))).length; } catch (e) { console.error(e); return 0; } });
EM_JS(void, js_prendre, (const char *nom, void *ou), { const n = UTF8ToString(nom); HEAPU8.set(MK.recus.get(n), ou); MK.recus.delete(n); if (MK.vus) MK.vus.add(n); });
EM_JS(int, js_sauv_taille, (const char *nom), { const s = MK.sauvLire(UTF8ToString(nom)); return s ? s.length : -1; });
EM_JS(void, js_sauv_lire, (const char *nom, void *ou), { HEAPU8.set(MK.sauvLire(UTF8ToString(nom)), ou); });
EM_JS(void, js_sauv_ecrire, (const char *nom, const void *d, int n), { MK.sauvEcrire(UTF8ToString(nom), n < 0 ? null : HEAPU8.slice(d, d + n)); });

int port_fichier_existe(const char *nom) { return js_existe(nom); }
EM_JS(u32, port_empreinte, (const char *nom), { const l = MK.liste[UTF8ToString(nom)]; return l ? l[1] || 0 : 0; });
EM_ASYNC_JS(unsigned int, port_jpeg, (const char *nom), {
	const n = UTF8ToString(nom); if (!MK.liste[n]) return 0;
	try {
		const f = await MK.fichier(n), im = await MK.decoder(new Blob([f], {type: "image/jpeg"})); MK.recus.delete(n);
		const id = GL.getNewId(GL.textures), t = GLctx.createTexture(); t.name = id; GL.textures[id] = t; GLctx.bindTexture(GLctx.TEXTURE_2D, t);
		GLctx.texImage2D(GLctx.TEXTURE_2D, 0, GLctx.RGBA, GLctx.RGBA, GLctx.UNSIGNED_BYTE, im); GLctx.generateMipmap(GLctx.TEXTURE_2D);
		GLctx.texParameteri(GLctx.TEXTURE_2D, GLctx.TEXTURE_MIN_FILTER, GLctx.LINEAR_MIPMAP_LINEAR); GLctx.texParameteri(GLctx.TEXTURE_2D, GLctx.TEXTURE_WRAP_S, GLctx.CLAMP_TO_EDGE); GLctx.texParameteri(GLctx.TEXTURE_2D, GLctx.TEXTURE_WRAP_T, GLctx.CLAMP_TO_EDGE);
		return id;
	} catch (e) { console.error(e); return 0; }
});
static u8 *donnees(const char *nom, long *n) {   /* un fichier de data/ : reçu compressé, rendu entier */
	if (!js_existe(nom)) return 0;
	int z = js_pret(nom); if (!z) z = js_attendre_fichier(nom); if (z <= 0) return 0;
	long t = js_taille(nom); u8 *c = malloc(z), *d; if (!c) return 0; js_prendre(nom, c);
	if (z >= 2 && c[0] == 0x1f && c[1] == 0x8b) {
		d = malloc(t + 1); z_stream s = {0}; s.next_in = c; s.avail_in = z; s.next_out = d; s.avail_out = t; int r = d ? inflateInit2(&s, 31) : -1; if (!r) { r = inflate(&s, Z_FINISH); inflateEnd(&s); }
		free(c); if (r != Z_STREAM_END || s.avail_out) { fprintf(stderr, "fichier abîmé : %s\n", nom); free(d); return 0; }
	} else { d = c; t = z; }
	*n = t; return d;
}
#define GARDES 4
static struct { char nom[64]; u8 *d; long n; } gardes[GARDES];   /* musiques : relues sans cesse, gardées en mémoire */
Fich *f_open(const char *nom, const char *mode) {
	Fich *f = calloc(1, sizeof *f); strncpy(f->nom, nom, sizeof f->nom - 1); f->ecrit = mode[0] != 'r';
	if (!strncmp(nom, "ms0:", 4) || f->ecrit) {
		if (mode[0] != 'w') { int n = js_sauv_taille(nom); if (n < 0) { if (mode[0] == 'r') { free(f); return 0; } } else { f->d = malloc(n + 1); f->n = f->cap = n; js_sauv_lire(nom, f->d); } }
		if (mode[0] == 'a') f->p = f->n; return f;
	}
	int mus = strstr(nom, "musique") != 0; if (mus) for (int i = 0; i < GARDES; i++) if (gardes[i].d && !strcmp(gardes[i].nom, nom)) { f->d = gardes[i].d; f->n = gardes[i].n; f->garde = 1; return f; }
	if (!(f->d = donnees(nom, &f->n))) { free(f); return 0; }
	if (mus) for (int i = 0; i < GARDES; i++) if (!gardes[i].d) { strncpy(gardes[i].nom, nom, 63); gardes[i].d = f->d; gardes[i].n = f->n; f->garde = 1; break; }
	return f;
}
size_t f_read(void *o, size_t s, size_t n, Fich *f) { if (!s) return 0; size_t k = f->p < f->n ? (f->n - f->p) / s : 0; if (k > n) k = n; memcpy(o, f->d + f->p, k * s); f->p += k * s; if (k < n) f->p = f->n; return k; }
int f_seek(Fich *f, long o, int m) { long p = o + (m == SEEK_CUR ? f->p : m == SEEK_END ? f->n : 0); if (p < 0) return -1; f->p = p; return 0; }
long f_tell(Fich *f) { return f->p; }
size_t f_write(const void *o, size_t s, size_t n, Fich *f) {
	long k = s * n; if (f->p + k > f->cap) { f->cap = (f->p + k) * 2 + 64; f->d = realloc(f->d, f->cap); } memcpy(f->d + f->p, o, k); f->p += k; if (f->p > f->n) f->n = f->p; return n;
}
int f_printf(Fich *f, const char *m, ...) { char b[1024]; va_list a; va_start(a, m); int n = vsnprintf(b, sizeof b, m, a); va_end(a); if (n > 1023) n = 1023; f_write(b, 1, n, f); return n; }
char *f_gets(char *o, int n, Fich *f) { int k = 0; while (k < n - 1 && f->p < f->n) { char c = f->d[f->p++]; o[k++] = c; if (c == '\n') break; } if (!k) return 0; o[k] = 0; return o; }
int f_close(Fich *f) { if (f->ecrit) js_sauv_ecrire(f->nom, f->d ? f->d : (u8 *)"", f->n); if (!f->garde) free(f->d); free(f); return 0; }

static Fich *ouverts[16];
int sceIoOpen(const char *nom, int mode, int droits) {
	(void)droits; for (int i = 0; i < 16; i++) if (!ouverts[i]) { ouverts[i] = f_open(nom, mode & PSP_O_WRONLY ? "wb" : "rb"); return ouverts[i] ? i + 1 : -1; } return -1;
}
int sceIoRead(int f, void *b, unsigned int n) { return f_read(b, 1, n, ouverts[f - 1]); }
int sceIoWrite(int f, const void *b, unsigned int n) { return f_write(b, 1, n, ouverts[f - 1]); }
int sceIoClose(int f) { f_close(ouverts[f - 1]); ouverts[f - 1] = 0; return 0; }
int sceIoRemove(const char *f) { js_sauv_ecrire(f, 0, -1); return 0; }
int sceIoRename(const char *a, const char *b) {
	int n = js_sauv_taille(a); if (n < 0) return -1; u8 *d = malloc(n + 1); js_sauv_lire(a, d); js_sauv_ecrire(b, d, n); js_sauv_ecrire(a, 0, -1); free(d); return 0;
}
int sceIoMkdir(const char *f, int droits) { (void)f; (void)droits; return 0; }

/* ------------------------------------------------------------------ horloge, arrêt */
#ifdef TEST_AUTO   /* essais (outils/essai.js) : le temps du jeu avance d'un pas fixe par image, sans attendre l'écran */
EM_JS(double, js_horloge, (void), { return MK.horloge(); });
unsigned long long sceKernelGetSystemTimeWide(void) { return (unsigned long long)(js_horloge() * 1000.0); }
int port_dessiner(void) { return EM_ASM_INT({ return MK.dessiner() ? 1 : 0; }); }
int port_mission(void) { return EM_ASM_INT({ return MK.mission; }); }
#else
unsigned long long sceKernelGetSystemTimeWide(void) { return (unsigned long long)(emscripten_get_now() * 1000.0); }
#endif
unsigned int sceKernelGetSystemTimeLow(void) { return (unsigned int)sceKernelGetSystemTimeWide(); }
int sceRtcGetCurrentTick(u64 *t) { *t = sceKernelGetSystemTimeWide(); return 0; }
EM_JS(void, sceKernelExitGame, (void), { MK.quitter(); });
int running(void) { return 1; } int setupCallbacks(void) { return 0; }

/* ------------------------------------------------------------------ écran */
void port_ecran(void) {
	EmscriptenWebGLContextAttributes a; emscripten_webgl_init_context_attributes(&a); a.alpha = 0; a.depth = 1; a.stencil = 0; a.majorVersion = 2; a.minorVersion = 0; a.powerPreference = EM_WEBGL_POWER_PREFERENCE_HIGH_PERFORMANCE; a.enableExtensionsByDefault = 1;
	a.antialias = EM_ASM_INT({ return MK.lissage ? 1 : 0; }); a.preserveDrawingBuffer = EM_ASM_INT({ return MK.essai ? 1 : 0; });
	EMSCRIPTEN_WEBGL_CONTEXT_HANDLE c = emscripten_webgl_create_context("#ecran", &a);
	if (c <= 0) { EM_ASM({ MK.erreur('Ce navigateur ne propose pas WebGL 2. Mettez-le à jour, ou essayez Chrome, Edge, Firefox ou Safari récents.'); }); emscripten_exit_with_live_runtime(); }
	emscripten_webgl_make_context_current(c);
}
void port_taille(int *l, int *h) { int v = EM_ASM_INT({ return MK.cote(); }); *l = v & 0xffff; *h = v >> 16 & 0xffff; }
int port_anisotropie(void) { return emscripten_webgl_enable_extension(emscripten_webgl_get_current_context(), "EXT_texture_filter_anisotropic"); }
EM_ASYNC_JS(void, js_ecran, (void), { await MK.image(); });
void port_image_finie(void) { lan_tour(); js_ecran(); }

/* ------------------------------------------------------------------ commandes */
static u32 pulses, pulses_ant; static struct { int etat; float x, y; } tape, souris;   /* tape : clic ou doigt de cette image ; x, y : points de la console */
static float reg_x, reg_y; static int reg_libre;
void port_appuyer(unsigned int b) { pulses |= b; }
EM_JS(int, js_commandes, (float *o), { return MK.commandes(HEAPF32, o >> 2); });
int sceCtrlPeekBufferPositive(SceCtrlData *d, int n) {   /* une fois par image */
	(void)n; float o[10]; int b = js_commandes(o); d->TimeStamp = 0; float l = gl_rapport() * 272;
	d->Lx = (u8)(128 + o[0] * 127); d->Ly = (u8)(128 + o[1] * 127); reg_x += o[2]; reg_y += o[3];
	tape.etat = o[4] > 0; tape.x = 240 + (o[5] - 0.5f) * l; tape.y = o[6] * 272; souris.etat = o[7] > 0; souris.x = 240 + (o[8] - 0.5f) * l; souris.y = o[9] * 272;
	reg_libre = b >> 30 & 1; d->Buttons = (b & 0xffffff & ~pulses_ant) | pulses; pulses_ant = pulses; pulses = 0; return 1;   /* un appui simulé est toujours suivi d'un relâchement */
}
int port_regard(float *dx, float *dy) { *dx = reg_x; *dy = reg_y; reg_x = reg_y = 0; return reg_libre; }
int port_appareil(void) { return EM_ASM_INT({ return MK.appareil; }); }
#define DANS(p) ((p).etat && (p).x >= x && (p).x < x + l && (p).y >= y && (p).y < y + h)
int port_touche(int x, int y, int l, int h) { if (!DANS(tape)) return 0; tape.etat = 0; return 1; }
int port_survole(int x, int y, int l, int h) { return DANS(souris); }
static int en_action;   /* pendant l'action, les doigts commandent Patrick : pas de boutons dans les phrases */
void port_posture(int a) { static int av; if (a != av) { av = a; EM_ASM({ document.body.classList.toggle('bas', !!$0); }, a); } }
void port_scene(int s, int en_ligne, int conduite, int cine) { static int av = -1; en_action = s == 2 && !cine; int v = s | en_ligne << 8 | conduite << 9 | cine << 10; if (v != av) { av = v; EM_ASM({ MK.scene($0, $1, $2, $3); }, s, en_ligne, conduite, cine); } }
int port_reglage(int k) { return EM_ASM_INT({ return MK.reglage($0); }, k); } void port_regler(int k, int v) { EM_ASM({ MK.regler($0, $1); }, k, v); }
int port_quitter_possible(void) { return EM_ASM_INT({ return MK.android ? 1 : 0; }); }

/* ------------------------------------------------------------------ aide des boutons */
#include "hud.h"
static const struct { const char *psp, *clavier, *manette; u32 b; int cote; } TOUCHES[] = {   /* cote : 1 = moitié gauche puis moitié droite */
	{"Croix ou Rond", "Entrée", "A", PSP_CTRL_CROSS, 0}, {"X ou START", "Entrée", "A ou Start", PSP_CTRL_CROSS, 0}, {"Croix", "Entrée", "A", PSP_CTRL_CROSS, 0}, {"X", "Entrée", "A", PSP_CTRL_CROSS, 0},
	{"Rond", "Échap", "B", PSP_CTRL_CIRCLE, 0}, {"START", "P", "Start", PSP_CTRL_START, 0}, {"SELECT", "R", "Y", PSP_CTRL_SELECT, 0}, {"Carré", "Retour arrière", "X", PSP_CTRL_SQUARE, 0}, {"Triangle", "V", "Croix haut", PSP_CTRL_TRIANGLE, 0},
	{"Gauche / Droite", "Flèches", "Croix", 0, 1}, {"Gauche / droite", "Flèches", "Croix", 0, 1}, {"R", "Clic gauche", "RT", PSP_CTRL_RTRIGGER, 0}};
int port_aide(int x, int y, const char *t, int e, u32 c, int align) {
	enum { MAX = 6 }; struct { char s[96]; u32 b; int cote; } g[MAX]; int n = 0, app = port_appareil(); const char *p = t; int trouve = 0;
	if (e != 1 || !strstr(t, " ") || strlen(t) > 200) return 0;
	while (*p && n < MAX) {
		while (*p == ' ') p++; if (!*p) break; const char *f = strstr(p, "  "); int l = f ? (int)(f - p) : (int)strlen(p); if (l > 90) return 0;
		char m[96]; memcpy(m, p, l); m[l] = 0; p += l; g[n].b = 0; g[n].cote = 0; strcpy(g[n].s, m);
		for (unsigned i = 0; i < sizeof TOUCHES / sizeof *TOUCHES; i++) {
			int k = strlen(TOUCHES[i].psp); if (strncmp(m, TOUCHES[i].psp, k)) continue; const char *r = m + k; int pour = !strncmp(r, " pour ", 6); if (!pour && strncmp(r, " : ", 3)) continue;
			r += pour ? 6 : 3; trouve = 1; g[n].b = TOUCHES[i].b; g[n].cote = TOUCHES[i].cote;
			if (app == APP_TACTILE) { if (g[n].cote) snprintf(g[n].s, 96, "<   %s   >", r); else if (pour) snprintf(g[n].s, 96, "Toucher pour %s", r); else { snprintf(g[n].s, 96, "%s", r); if (g[n].s[0] >= 'a' && g[n].s[0] <= 'z') g[n].s[0] -= 32; } }
			else snprintf(g[n].s, 96, "%s%s%s", app == APP_MANETTE ? TOUCHES[i].manette : TOUCHES[i].clavier, pour ? " pour " : " : ", r);
			break;
		}
		n++;
	}
	if (!trouve) return 0;
	int bouton = app == APP_TACTILE && !en_action, ec = bouton ? 22 : 14, tot = -ec; for (int i = 0; i < n; i++) tot += hud_largeur(g[i].s, 1) + ec; int gx = align == 1 ? x - tot / 2 : align == 2 ? x - tot : x;
	for (int i = 0; i < n; i++) {
		int l = hud_largeur(g[i].s, 1), my = bouton ? 5 : 2; if (bouton && (g[i].b || g[i].cote)) { hud_rect(gx - 8, y - 3, l + 16, 21, 0xb0302820); hud_rect(gx - 8, y + 17, l + 16, 1, 0xff6894b0); }
		hud_texte_brut(gx, y, g[i].s, 1, c, 0);
		if (g[i].cote) { if (port_touche(gx - 8, y - my, l / 2 + 8, 15 + 2 * my)) port_appuyer(PSP_CTRL_LEFT); else if (port_touche(gx + l / 2, y - my, l / 2 + 8, 15 + 2 * my)) port_appuyer(PSP_CTRL_RIGHT); }
		else if (g[i].b && port_touche(gx - 8, y - my, l + 16, 15 + 2 * my)) port_appuyer(g[i].b);
		gx += l + ec;
	}
	return 1;
}

/* ------------------------------------------------------------------ son : la page demande des échantillons quand sa réserve baisse */
static pspAudioCallback_t son_f; static void *son_u;
int pspAudioInit(void) { EM_ASM({ MK.sonPret(); }); return 0; }
void pspAudioSetChannelCallback(int canal, pspAudioCallback_t f, void *u) { (void)canal; son_f = f; son_u = u; }
EMSCRIPTEN_KEEPALIVE s16 *port_son(int n) { static s16 t[2 * 4096]; if (n > 4096) n = 4096; if (son_f) son_f(t, n, son_u); else memset(t, 0, sizeof t); return t; }

/* ------------------------------------------------------------------ réseau local */
EM_JS(int, js_udp_ouvrir, (int port, char *ip, int n), { if (!window.MakilaUdp) return -1; const a = MakilaUdp.ouvrir(port); if (!a) return -2; stringToUTF8(a, ip, n); return 0; });
int port_udp_ouvrir(int port, char *ip, int n) { return js_udp_ouvrir(port, ip, n); }
EM_JS(void, port_udp_fermer, (void), { if (window.MakilaUdp) MakilaUdp.fermer(); });
EM_JS(void, port_udp_envoyer, (u32 ip, int port, const u8 *b, int n), { let s = ""; for (let i = 0; i < n; i++) s += String.fromCharCode(HEAPU8[b + i]); MakilaUdp.envoyer(ip | 0, port, btoa(s)); });
EM_JS(int, port_udp_recevoir, (u8 *b, int max, u32 *ip, u16 *port), {
	if (!MK.udp || !MK.udp.length) { const s = MakilaUdp.recevoir(); if (!s) return -1; MK.udp = s.split("\n"); }
	const l = MK.udp.shift().split(" "), d = atob(l[2]); if (d.length > max) return 0;
	for (let i = 0; i < d.length; i++) HEAPU8[b + i] = d.charCodeAt(i); HEAP32[ip >> 2] = +l[0]; HEAP16[port >> 1] = +l[1]; return d.length; });
