/* Fil réseau du mode en ligne : voir lan.h */
#include <pspkernel.h>
#include <psprtc.h>
#ifdef PORTABLE   /* application Android : prise UDP tenue par le téléphone, une étape par image au lieu d'un fil */
#include "portable.h"
#else
#include <pspnet_inet.h>
#include <pspnet_apctl.h>
#include <psputility_sysparam.h>
#include <netinet/in.h>
#include <sys/socket.h>
#endif
#include <stdio.h>
#include <string.h>
#include "lan.h"
#include "reseau.h"

#define SO_NONBLOQUANT 0x1009
#define SO_DIFFUSION 0x0020
#define OUBLI 12000            /* ms : une salle qui ne se montre plus sort de la liste */

static SceUID fil = -1, verrou = -1;
static volatile int etat = LAN_ARRET, erreur, fin_fil;
static int sock = -1, hote; static u32 mon_ip; static char ip_txt[16], mon_nom[SALLE_NOM];
static Salle salle; static Client client; static Annonce liste[LAN_LISTE]; static int nl;
static u32 cherche_ms, balaye_ms; static int balaye, balaye_ici;
#define CONNUS 8
static Adr connus[CONNUS]; static int nb_connus, prochain_connu;   /* téléphones déjà vus depuis que le jeu tourne : redemandés directement */

static u32 ms(void) { return (u32)(sceKernelGetSystemTimeWide() / 1000); }
#ifdef PORTABLE
static void prendre(void) {} static void rendre(void) {}
#else
static void prendre(void) { sceKernelWaitSema(verrou, 1, 0); }
static void rendre(void) { sceKernelSignalSema(verrou, 1); }
#endif
static u32 hasard(void) { u64 t; sceRtcGetCurrentTick(&t); static u32 k; k = k * 1664525u + 1013904223u; u32 v = (u32)(t ^ (t >> 21)) * 2654435761u ^ k ^ mon_ip; return v ? v : 1; }

#ifdef PORTABLE
static void envoyer_ip(u32 ip, u16 port, const u8 *b, int n) { if (sock >= 0) port_udp_envoyer(ip, port, b, n); }
#else
static void envoyer_ip(u32 ip, u16 port, const u8 *b, int n) {
	struct sockaddr_in a; memset(&a, 0, sizeof a); a.sin_len = sizeof a; a.sin_family = AF_INET; a.sin_port = htons(port); a.sin_addr.s_addr = ip;
	sceNetInetSendto(sock, b, n, 0, (struct sockaddr *)&a, sizeof a);
}
#endif
/* adresse 0 = ce téléphone : la salle et son créateur se parlent directement */
static void vers_salle(void *c, Adr a, const u8 *b, int n);
static void vers_client(void *c, Adr a, const u8 *b, int n) { (void)c; if (a.ip) envoyer_ip(a.ip, a.port, b, n); else client_paquet(&client, a, b, n, ms()); }
static void vers_salle(void *c, Adr a, const u8 *b, int n) { (void)c; if (a.ip) envoyer_ip(a.ip, a.port, b, n); else salle_paquet(&salle, a, b, n, ms(), vers_client, 0); }

#ifndef PORTABLE
static int ouvrir_prise(void) {
	sock = sceNetInetSocket(AF_INET, SOCK_DGRAM, 0); if (sock < 0) { sock = -1; return RES_MODULES; }
	int un = 1; sceNetInetSetsockopt(sock, SOL_SOCKET, SO_NONBLOQUANT, &un, sizeof un); sceNetInetSetsockopt(sock, SOL_SOCKET, SO_DIFFUSION, &un, sizeof un);
	struct sockaddr_in a; memset(&a, 0, sizeof a); a.sin_len = sizeof a; a.sin_family = AF_INET; a.sin_port = htons(SALLE_PORT); a.sin_addr.s_addr = 0;
	if (sceNetInetBind(sock, (struct sockaddr *)&a, sizeof a) < 0) { sceNetInetClose(sock); sock = -1; return RES_MODULES; }
	return RES_OK;
}
#endif
/* se faire connaître : diffusion à tout le Wi-Fi, puis une adresse après l'autre (certains téléphones et certaines bornes jettent les diffusions).
   Le réseau du téléphone d'abord, puis les plus courants, au cas où PPSSPP donne l'adresse de la connexion mobile. */
static void se_montrer(u32 t) {
	u8 b[SALLE_PAQUET]; int n = hote ? salle_annonce(&salle, b) : salle_question(b);
	if (t - cherche_ms >= 1000) { cherche_ms = t; envoyer_ip(0xffffffffu, SALLE_PORT, b, n); for (int i = 0; i < nb_connus; i++) envoyer_ip(connus[i].ip, connus[i].port, b, n); }
	static const u8 autres[][3] = {{192, 168, 43}, {192, 168, 1}, {192, 168, 0}, {192, 168, 100}};
	/* une seule adresse à la fois, pas trop vite : un paquet vers une adresse vide reste en attente dans le système et finit par bloquer les vrais messages.
	   Trois envois sur quatre vont au réseau du téléphone : si les diffusions sont jetées, une salle ouverte à l'instant est vue en 9 s au plus (avant le 28/12 : jusqu'à 32 s) */
	if (t - balaye_ms >= (hote ? 100u : 25u)) {
		static int tour; balaye_ms = t; int h; u32 ip;
		if (mon_ip && ++tour % 4) { balaye_ici = balaye_ici % 254 + 1; h = balaye_ici; ip = (mon_ip & 0x00ffffffu) | (u32)h << 24; }
		else { balaye = (balaye + 1) % (4 * 256); const u8 *r = autres[balaye >> 8]; h = balaye & 255; ip = r[0] | r[1] << 8 | r[2] << 16 | (u32)h << 24; }
		if (h && h < 255 && ip != mon_ip) envoyer_ip(ip, SALLE_PORT, b, n);
	}
}
static void connaitre(Adr a) {
	for (int i = 0; i < nb_connus; i++) if (connus[i].ip == a.ip && connus[i].port == a.port) return;
	if (nb_connus < CONNUS) connus[nb_connus++] = a; else { connus[prochain_connu] = a; prochain_connu = (prochain_connu + 1) % CONNUS; }
}
static void noter_annonce(const Annonce *a, u32 t) {
	int k = -1; for (int i = 0; i < nl; i++) if (liste[i].id == a->id) k = i;
	if (k < 0) { if (nl >= LAN_LISTE) return; k = nl++; }
	liste[k] = *a; liste[k].vu = t;
}
static void recevoir(void) {
	for (int i = 0; i < 64; i++) {
#ifdef PORTABLE
		static u8 b[1500]; Adr de; int n = port_udp_recevoir(b, sizeof b, &de.ip, &de.port); if (n < 0) return; Annonce an;
#else
		static u8 b[1500] __attribute__((aligned(16))); struct sockaddr_in a; socklen_t la = sizeof a; memset(&a, 0, sizeof a);
		int n = (int)sceNetInetRecvfrom(sock, b, sizeof b, 0, (struct sockaddr *)&a, &la); if (n < 0) return;
		Adr de = {a.sin_addr.s_addr, ntohs(a.sin_port)}; Annonce an;
#endif
		 u32 t = ms();
		if (n > SALLE_PAQUET || !de.ip) continue;
		prendre(); if (n > 3 && b[0] == 'M' && b[1] == 'K' && de.ip != mon_ip) connaitre(de);
		if (annonce_lire(b, n, &an)) { if (!hote || an.id != salle.id) { an.adr = de; noter_annonce(&an, t); } }
		else if (hote) salle_paquet(&salle, de, b, n, t, vers_client, 0);
		else client_paquet(&client, de, b, n, t);
		rendre();
	}
}
#ifdef PORTABLE
void lan_tour(void) {   /* appelé à chaque image : le tour de boucle du fil de la PSP */
	if (etat != LAN_PRET) return;
	recevoir(); u32 t = ms();
	if (client.phase == CL_REPOS || client.phase == CL_FINI ? !hote : 0) se_montrer(t);
	else if (hote && salle_nombre(&salle) < salle.max) se_montrer(t);
	client_tic(&client, t, vers_salle, 0);
	if (hote) salle_tic(&salle, t, vers_client, 0);
	for (int i = 0; i < nl; i++) if (t - liste[i].vu > OUBLI && (int)(t - liste[i].vu) > 0) { liste[i] = liste[--nl]; i--; }
}
#else
static int boucle(SceSize n, void *p) {
	(void)n; (void)p;
	int r = reseau_ouvrir(); if (!r) r = ouvrir_prise();
	if (r) { reseau_fermer(); erreur = r; etat = LAN_ERREUR; sceKernelExitThread(0); return 0; }
	union SceNetApctlInfo inf; memset(&inf, 0, sizeof inf);
	if (sceNetApctlGetInfo(PSP_NET_APCTL_INFO_IP, &inf) >= 0) { int q[4]; strncpy(ip_txt, inf.ip, 15); if (sscanf(ip_txt, "%d.%d.%d.%d", q, q + 1, q + 2, q + 3) == 4) mon_ip = (q[0] & 255) | (q[1] & 255) << 8 | (q[2] & 255) << 16 | (u32)(q[3] & 255) << 24; }
	etat = LAN_PRET;
	while (!fin_fil) {
		recevoir();
		prendre(); u32 t = ms();
		if (client.phase == CL_REPOS || client.phase == CL_FINI ? !hote : 0) se_montrer(t);
		else if (hote && salle_nombre(&salle) < salle.max) se_montrer(t);
		client_tic(&client, t, vers_salle, 0);
		if (hote) salle_tic(&salle, t, vers_client, 0);
		for (int i = 0; i < nl; i++) if (t - liste[i].vu > OUBLI && (int)(t - liste[i].vu) > 0) { liste[i] = liste[--nl]; i--; }
		rendre();
		sceKernelDelayThread(client.phase == CL_DEDANS ? 4000 : 10000);
	}
	prendre(); client_partir(&client, vers_salle, 0); if (hote) salle_fermer(&salle, vers_client, 0); hote = 0; rendre();
	sceKernelDelayThread(50000); sceNetInetClose(sock); sock = -1; reseau_fermer();
	sceKernelExitThread(0); return 0;
}
#endif

void lan_nommer(const char *nom) {
	char s[64] = ""; strncpy(s, nom, sizeof s - 1); 
#ifndef PORTABLE
	if (!s[0]) sceUtilityGetSystemParamString(PSP_SYSTEMPARAM_ID_STRING_NICKNAME, s, sizeof s - 1);
#endif
	int k = 0; for (int i = 0; s[i] && k < SALLE_NOM - 1; i++) if (s[i] >= 32 && s[i] < 127) mon_nom[k++] = s[i];
	mon_nom[k] = 0; if (!k) strcpy(mon_nom, "Joueur");
}
int lan_ouvrir(void) {
	if (fil >= 0) return 0;
#ifndef PORTABLE
	if (verrou < 0) verrou = sceKernelCreateSema("lan", 0, 1, 1, 0);
#else
	verrou = 0;
#endif
	memset(&client, 0, sizeof client); hote = 0; nl = 0; mon_ip = 0; ip_txt[0] = 0; erreur = 0; fin_fil = 0; balaye = 0; cherche_ms = ms() - 1000; reseau_annuler = 0;
#ifdef PORTABLE
	fil = 0; sock = -1; int r = port_udp_ouvrir(SALLE_PORT, ip_txt, sizeof ip_txt); if (r) { etat = LAN_ERREUR; erreur = r == -2 ? RES_WIFI_COUPE : RES_MODULES; return -1; }
	int q[4]; if (sscanf(ip_txt, "%d.%d.%d.%d", q, q + 1, q + 2, q + 3) == 4) mon_ip = (q[0] & 255) | (q[1] & 255) << 8 | (q[2] & 255) << 16 | (u32)(q[3] & 255) << 24;
	sock = 0; etat = LAN_PRET; return 0;
#else
	etat = LAN_OUVERTURE;
	fil = sceKernelCreateThread("en_ligne", boucle, 0x18, 0x10000, THREAD_ATTR_USER, 0);   /* plus prioritaire que le jeu : il ne fait que de courts travaux */
	if (fil < 0) { etat = LAN_ERREUR; erreur = RES_MODULES; return -1; }
	sceKernelStartThread(fil, 0, 0); return 0;
#endif
}
void lan_fermer(void) {
	if (fil < 0) { etat = LAN_ARRET; return; }
#ifdef PORTABLE
	client_partir(&client, vers_salle, 0); if (hote) salle_fermer(&salle, vers_client, 0); hote = 0; port_udp_fermer(); sock = -1; fil = -1; etat = LAN_ARRET; (void)fin_fil;
#else
	fin_fil = 1; reseau_annuler = 1; sceKernelWaitThreadEnd(fil, 0); sceKernelDeleteThread(fil); fil = -1; reseau_annuler = 0; etat = LAN_ARRET;
#endif
}
void lan_creer(int mode, int ville, uint32_t carte, int equipes, int but) {
	prendre(); hote = 1; balaye = 0; cherche_ms = ms() - 1000; salle_creer(&salle, hasard(), mode == MODE_DUEL ? (equipes > 1 ? equipes * EQUIPE_MAX : 2) : SALLE_GROUPE, mode, ville, carte); if (but > 0) salle.d.but = but;
	client_entrer(&client, (Adr){0, 0}, salle.id, hasard(), mon_nom, ms()); client_tic(&client, ms(), vers_salle, 0); rendre();
}
void lan_entrer(const Annonce *a) { prendre(); hote = 0; client_entrer(&client, a->adr, a->id, hasard(), mon_nom, ms()); rendre(); }
void lan_quitter(void) {
	prendre(); client_partir(&client, vers_salle, 0); if (hote) salle_fermer(&salle, vers_client, 0);
	hote = 0; nl = 0; balaye = 0; cherche_ms = ms() - 1000; rendre();
}
void lan_equipe(int type, int e, const char *nom) { prendre(); client_equipe(&client, type, e, nom); rendre(); }
void lan_lancer(void) { prendre(); if (hote) salle_lancer(&salle); rendre(); }
void lan_touche(int cible, int gen, int tete) { prendre(); client_touche(&client, cible, gen, tete); rendre(); }
void lan_m23_lire(M23 *m, int n) { prendre(); memcpy(m, salle.f.m, n * sizeof *m); rendre(); }
void lan_m23_poser(const M23 *m, int n) { prendre(); if (hote) for (int i = 0; i < n; i++) if (m[i].etat == M23_VIVANT) salle_m23_poser(&salle, i, &m[i]); rendre(); }
void lan_blesser(int k, int degats) { prendre(); if (hote) salle_blesser(&salle, k, degats, ms()); rendre(); }
void lan_position(const Etat *e) { prendre(); client.e = *e; rendre(); }
void lan_lire(LanVue *v) {
	memset(v, 0, sizeof *v); v->etat = etat; v->erreur = erreur; if (verrou < 0) return;
	prendre(); u32 t = ms();
	v->hote = hote; v->phase = client.phase; v->fin = client.fin; v->moi = client.moi; strcpy(v->ip, ip_txt); strcpy(v->nom, mon_nom);
	v->nl = nl; memcpy(v->l, liste, sizeof liste); v->ping = client.ping; v->d = client.d; v->demande = client.dem.type; v->rep = client.dem_rep; v->rep_n = client.dem_n; v->ville = client.ville; v->f = client.f; { u32 fin = client.d.mode == MODE_DEFENSE ? client.f.fin : client.d.fin; v->reste = fin && (int32_t)(fin - t) > 0 ? (fin - t) / 1000.0f : 0; }
	if (client.phase == CL_DEDANS && client.d.mode == MODE_DEFENSE) for (int i = 0; i < DEF_PLACES; i++) if (!client_lire_m23(&client, i, t, &v->m[i])) v->m[i].etat = M23_LIBRE; u32 tot = client.recus + client.perdus; v->pertes = tot ? (int)(client.perdus * 100 / tot) : 0;
	if (client.phase == CL_DEDANS) for (int k = 0; k < SALLE_MAX; k++) if (client.j[k].actif) {
		v->nb++; v->j[k].la = 1; strcpy(v->j[k].nom, client.j[k].nom); v->j[k].visible = client_lire(&client, k, t, &v->j[k].e);
	}
	rendre();
}
