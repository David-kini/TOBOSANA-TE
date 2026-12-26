/* Réseau : voir reseau.h.
   Vercel et GitHub n'acceptent que HTTPS avec TLS 1.2 ou 1.3 : le module SSL de la PSP est trop ancien, on utilise mbedTLS (livré avec pspdev).
   Sockets non bloquants : une coupure ou une annulation est toujours vue, le jeu ne reste jamais figé. */
#include <pspkernel.h>
#include <pspnet.h>
#include <pspnet_inet.h>
#include <pspnet_apctl.h>
#include <pspnet_resolver.h>
#include <psputility_netmodules.h>
#include <psputility_netparam.h>
#include <pspwlan.h>
#include <psprtc.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <mbedtls/ssl.h>
#include <mbedtls/entropy.h>
#include <mbedtls/ctr_drbg.h>
#include <mbedtls/x509_crt.h>
#include "reseau.h"
#include "racines_ca.h"

#define ATTENTE_MAX 20000000u      /* µs sans un seul octet : coupure */
#define SO_NONBLOQUANT 0x1009
#define E_REESSAYER 11
#define E_EN_COURS 119
#define E_DEJA 120
#define E_CONNECTE 127
#define DATE_MINI 1796083200       /* 01/12/2026 : une horloge plus ancienne est forcément fausse (pile vide), l'expiration des certificats n'est alors pas jugée */

volatile int reseau_annuler;
static int ouvert, tls_pret;
static mbedtls_entropy_context entropie; static mbedtls_ctr_drbg_context alea_tls; static mbedtls_x509_crt racines; static mbedtls_ssl_config conf;
/* deux connexions gardées ouvertes : le site répond toujours par une redirection vers un second serveur, et chaque négociation TLS coûte des secondes sur PSP */
static struct Lien { int sock, tls, vivant; char hote[96]; int port; u32 usage; mbedtls_ssl_context ssl; } liens[2] = {{ .sock = -1 }, { .sock = -1 }}, *lien = liens;
#define cx (*lien)   /* connexion en cours d'emploi */
/* adresses déjà trouvées : dans PPSSPP, chaque recherche arrête tout l'émulateur, musique comprise */
static struct { char hote[96]; struct in_addr ip; } noms[4]; static int nb_noms;

static u32 maintenant(void) { return sceKernelGetSystemTimeLow(); }
/* après un travail de calcul, se reposer autant de temps (4 ms au plus) : le jeu et la musique restent fluides, surtout sur téléphone */
void reseau_souffler(u32 *depuis) { u32 d = maintenant() - *depuis; sceKernelDelayThread(d < 500 ? 500 : d > 4000 ? 4000 : d); *depuis = maintenant(); }

/* ------------------------------------------------------------------ Wi-Fi */
static int connecter_profil(int k) {
	if (sceNetApctlConnect(k) < 0) return 0;
	u32 t0 = maintenant(); int bouge = 0;
	while (maintenant() - t0 < 25000000u) {
		int e = 0; if (sceNetApctlGetState(&e) < 0) return 0;
		if (e == PSP_NET_APCTL_STATE_GOT_IP) return 1;
		if (e != PSP_NET_APCTL_STATE_DISCONNECTED) bouge = 1; else if (bouge || maintenant() - t0 > 6000000u) return 0;   /* refusé par la borne */
		if (reseau_annuler) return -1;
		sceKernelDelayThread(50000);
	}
	return 0;
}
static int couches;   /* couches réseau initialisées, pour les refermer dans l'ordre */
static int demonter(int code) {
	if (couches >= 6) { sceNetApctlDisconnect(); sceKernelDelayThread(100000); sceNetApctlTerm(); }
	if (couches >= 5) sceNetResolverTerm();
	if (couches >= 4) sceNetInetTerm();
	if (couches >= 3) sceNetTerm();
	if (couches >= 2) sceUtilityUnloadNetModule(PSP_NET_MODULE_INET);
	if (couches >= 1) sceUtilityUnloadNetModule(PSP_NET_MODULE_COMMON);
	couches = 0; return code;
}
static int entropie_psp(void *d, unsigned char *o, size_t n, size_t *fait) {   /* s'ajoute à celle de la bibliothèque */
	(void)d; u64 t; sceRtcGetCurrentTick(&t);
	for (size_t i = 0; i < n; i++) { u32 m = maintenant(); if (i % 8 == 0) sceKernelDelayThread(37); t = t * 6364136223846793005ull + m + 1442695040888963407ull; o[i] = t >> 33; }
	*fait = n; return 0;
}
/* date fausse : on ne garde que les vrais défauts (autorité inconnue, mauvais nom, signature) */
static int verifier_cert(void *d, mbedtls_x509_crt *c, int prof, uint32_t *f) {
	(void)d; (void)c; (void)prof;
	if (time(0) < DATE_MINI) *f &= ~(uint32_t)(MBEDTLS_X509_BADCERT_EXPIRED | MBEDTLS_X509_BADCERT_FUTURE);
	return 0;
}
static int preparer_tls(void) {
	if (tls_pret) return RES_OK;
	mbedtls_entropy_init(&entropie); mbedtls_ctr_drbg_init(&alea_tls); mbedtls_x509_crt_init(&racines); mbedtls_ssl_config_init(&conf);
	mbedtls_entropy_add_source(&entropie, entropie_psp, 0, 32, MBEDTLS_ENTROPY_SOURCE_STRONG);
	int r = mbedtls_ctr_drbg_seed(&alea_tls, mbedtls_entropy_func, &entropie, (const unsigned char *)"MAKILA", 6);
	if (!r) r = mbedtls_x509_crt_parse(&racines, (const unsigned char *)RACINES_CA, sizeof RACINES_CA);
	if (!r) r = mbedtls_ssl_config_defaults(&conf, MBEDTLS_SSL_IS_CLIENT, MBEDTLS_SSL_TRANSPORT_STREAM, MBEDTLS_SSL_PRESET_DEFAULT);
	if (r) { mbedtls_ssl_config_free(&conf); mbedtls_x509_crt_free(&racines); mbedtls_ctr_drbg_free(&alea_tls); mbedtls_entropy_free(&entropie); return RES_TLS; }
	static const int suites[] = {   /* ChaCha20 d'abord : plus rapide qu'AES sans circuit dédié */
		MBEDTLS_TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256, MBEDTLS_TLS_ECDHE_RSA_WITH_CHACHA20_POLY1305_SHA256,
		MBEDTLS_TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256, MBEDTLS_TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256,
		MBEDTLS_TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384, MBEDTLS_TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384, 0};
	mbedtls_ssl_conf_ciphersuites(&conf, suites);
	mbedtls_ssl_conf_min_version(&conf, MBEDTLS_SSL_MAJOR_VERSION_3, MBEDTLS_SSL_MINOR_VERSION_3);
	mbedtls_ssl_conf_authmode(&conf, MBEDTLS_SSL_VERIFY_REQUIRED); mbedtls_ssl_conf_ca_chain(&conf, &racines, 0); mbedtls_ssl_conf_verify(&conf, verifier_cert, 0);
	mbedtls_ssl_conf_rng(&conf, mbedtls_ctr_drbg_random, &alea_tls);
	tls_pret = 1; return RES_OK;
}
int reseau_ouvrir(void) {
	if (ouvert) { int e = 0; if (sceNetApctlGetState(&e) >= 0 && e == PSP_NET_APCTL_STATE_GOT_IP) return RES_OK; reseau_fermer(); }
	if (sceWlanGetSwitchState() != 1) return RES_WIFI_COUPE;
	if (sceUtilityLoadNetModule(PSP_NET_MODULE_COMMON) < 0) return RES_MODULES; couches = 1;
	if (sceUtilityLoadNetModule(PSP_NET_MODULE_INET) < 0) return demonter(RES_MODULES); couches = 2;
	if (sceNetInit(0x20000, 0x20, 0x1000, 0x20, 0x1000) < 0) return demonter(RES_MODULES); couches = 3;
	if (sceNetInetInit() < 0) return demonter(RES_MODULES); couches = 4;
	if (sceNetResolverInit() < 0) return demonter(RES_MODULES); couches = 5;
	if (sceNetApctlInit(0x1800, 0x30) < 0) return demonter(RES_MODULES); couches = 6;
	int profils = 0, ok = 0;
	for (int k = 1; k <= 10 && ok == 0; k++) { if (sceUtilityCheckNetParam(k) != 0) continue; profils++; ok = connecter_profil(k); if (ok == 0) { sceNetApctlDisconnect(); sceKernelDelayThread(200000); } }
	if (ok < 0) return demonter(RES_ANNULE);
	if (!ok) return demonter(profils ? RES_CONNEXION : RES_PROFIL);
	int r = preparer_tls(); if (r) return demonter(r);
	ouvert = 1; return RES_OK;
}

/* ------------------------------------------------------------------ connexion au serveur */
static int bio_envoyer(void *c, const unsigned char *b, size_t n) {
	(void)c; int r = (int)sceNetInetSend(cx.sock, b, n, 0);
	if (r >= 0) return r;
	return sceNetInetGetErrno() == E_REESSAYER ? MBEDTLS_ERR_SSL_WANT_WRITE : MBEDTLS_ERR_SSL_CONN_EOF;
}
static int bio_recevoir(void *c, unsigned char *b, size_t n) {
	(void)c; int r = (int)sceNetInetRecv(cx.sock, b, n, 0);
	if (r >= 0) return r;
	return sceNetInetGetErrno() == E_REESSAYER ? MBEDTLS_ERR_SSL_WANT_READ : MBEDTLS_ERR_SSL_CONN_EOF;
}
static void raccrocher(void) {
	if (cx.sock < 0) return;
	if (cx.tls) { if (cx.vivant) mbedtls_ssl_close_notify(&cx.ssl); mbedtls_ssl_free(&cx.ssl); }
	sceNetInetClose(cx.sock); cx.sock = -1; cx.tls = cx.vivant = 0;
}
void reseau_fermer(void) {
	for (int i = 0; i < 2; i++) { lien = &liens[i]; raccrocher(); }
	nb_noms = 0;
	if (tls_pret) { mbedtls_ssl_config_free(&conf); mbedtls_x509_crt_free(&racines); mbedtls_ctr_drbg_free(&alea_tls); mbedtls_entropy_free(&entropie); tls_pret = 0; }
	demonter(0); ouvert = 0;
}
static int attendre(u32 t0) {   /* laisse respirer le jeu entre deux essais ; code d'arrêt éventuel */
	if (reseau_annuler) return RES_ANNULE;
	if (maintenant() - t0 > ATTENTE_MAX) return RES_COUPURE;
	sceKernelDelayThread(2000); return RES_OK;
}
static int lien_garde;   /* la connexion en cours servait déjà */
static int joindre(const char *hote, int port, int tls) {
	static u32 tour; struct Lien *v = &liens[liens[1].usage < liens[0].usage];   /* sinon : la moins récente */
	for (int i = 0; i < 2; i++) if (liens[i].sock < 0) v = &liens[i];
	for (int i = 0; i < 2; i++) { struct Lien *q = &liens[i]; if (q->sock >= 0 && q->vivant && q->tls == tls && q->port == port && !strcmp(q->hote, hote)) { lien = q; q->usage = ++tour; lien_garde = 1; return RES_OK; } }
	lien = v; raccrocher(); cx.usage = ++tour; lien_garde = 0;
	struct in_addr ip; int r = -1; for (int i = 0; i < nb_noms; i++) if (!strcmp(noms[i].hote, hote)) { ip = noms[i].ip; r = i; }
	if (r < 0) {
		static char tampon[1024]; int rid = -1;
		if (sceNetResolverCreate(&rid, tampon, sizeof tampon) < 0) return RES_DNS;
		r = sceNetResolverStartNtoA(rid, hote, &ip, 5, 3); sceNetResolverDelete(rid);
		if (r < 0) return RES_DNS;
		if (nb_noms < 4) { strcpy(noms[nb_noms].hote, hote); noms[nb_noms++].ip = ip; }
	}
	if (reseau_annuler) return RES_ANNULE;
	cx.sock = sceNetInetSocket(AF_INET, SOCK_STREAM, 0); if (cx.sock < 0) { cx.sock = -1; return RES_SERVEUR; }
	int un = 1, taille = 32768; sceNetInetSetsockopt(cx.sock, SOL_SOCKET, SO_NONBLOQUANT, &un, sizeof un); sceNetInetSetsockopt(cx.sock, SOL_SOCKET, SO_RCVBUF, &taille, sizeof taille);
	struct sockaddr_in a; memset(&a, 0, sizeof a); a.sin_len = sizeof a; a.sin_family = AF_INET; a.sin_port = htons(port); a.sin_addr = ip;
	u32 t0 = maintenant();
	while (sceNetInetConnect(cx.sock, (struct sockaddr *)&a, sizeof a) != 0) {   /* connect répété : « déjà connecté » = réussi */
		int e = sceNetInetGetErrno(); if (e == E_CONNECTE) break;
		if (e != E_EN_COURS && e != E_DEJA && e != E_REESSAYER) { nb_noms = 0; raccrocher(); return RES_SERVEUR; }
		if (reseau_annuler || maintenant() - t0 > 15000000u) { nb_noms = 0; raccrocher(); return reseau_annuler ? RES_ANNULE : RES_SERVEUR; }
		sceKernelDelayThread(20000);
	}
	strcpy(cx.hote, hote); cx.port = port;   /* même taille, contrôlée par decouper() */
	if (tls) {
		mbedtls_ssl_init(&cx.ssl); cx.tls = 1;
		if (mbedtls_ssl_setup(&cx.ssl, &conf) || mbedtls_ssl_set_hostname(&cx.ssl, hote)) { raccrocher(); return RES_TLS; }
		mbedtls_ssl_set_bio(&cx.ssl, 0, bio_envoyer, bio_recevoir, 0);
		t0 = maintenant();
		while ((r = mbedtls_ssl_handshake(&cx.ssl)) != 0) {
			if (r == MBEDTLS_ERR_SSL_WANT_READ || r == MBEDTLS_ERR_SSL_WANT_WRITE) { int s = attendre(t0); if (s) { raccrocher(); return s; } continue; }
			uint32_t v = mbedtls_ssl_get_verify_result(&cx.ssl); int cert = r == MBEDTLS_ERR_X509_CERT_VERIFY_FAILED || (v && v != 0xffffffffu);   /* 0xffffffff : certificat pas encore reçu */
			raccrocher(); return cert ? RES_CERTIFICAT : r == MBEDTLS_ERR_SSL_CONN_EOF ? RES_COUPURE : RES_TLS;
		}
	}
	cx.vivant = 1; return RES_OK;
}
static int ecrire_tout(const char *b, int n) {
	u32 t0 = maintenant();
	while (n > 0) {
		int r = cx.tls ? mbedtls_ssl_write(&cx.ssl, (const unsigned char *)b, n) : bio_envoyer(0, (const unsigned char *)b, n);
		if (r > 0) { b += r; n -= r; t0 = maintenant(); continue; }
		if (r != MBEDTLS_ERR_SSL_WANT_READ && r != MBEDTLS_ERR_SSL_WANT_WRITE) return RES_COUPURE;
		int s = attendre(t0); if (s) return s;
	}
	return RES_OK;
}
/* tampon de lecture : en-têtes et corps passent par lui */
static u8 tl[16384]; static int tl_i, tl_n;
static int remplir(void) {   /* RES_OK et tl_n > 0, ou une erreur ; tl_n = 0 : le serveur a fermé proprement */
	u32 t0 = maintenant(); static u32 travail; tl_i = tl_n = 0;
	if (t0 - travail > 1000000u) travail = t0;
	for (;;) {
		if (reseau_annuler) return RES_ANNULE;
		int r = cx.tls ? mbedtls_ssl_read(&cx.ssl, tl, sizeof tl) : bio_recevoir(0, tl, sizeof tl);
		if (r > 0) { tl_n = r; reseau_souffler(&travail); return RES_OK; }
		if (r == 0 || r == MBEDTLS_ERR_SSL_PEER_CLOSE_NOTIFY) { cx.vivant = 0; return RES_OK; }
		if (r != MBEDTLS_ERR_SSL_WANT_READ && r != MBEDTLS_ERR_SSL_WANT_WRITE) { cx.vivant = 0; return RES_COUPURE; }
		int s = attendre(t0); if (s) return s;
		travail = maintenant();
	}
}
static int lire_ligne(char *b, int max) {   /* sans \r\n ; une ligne trop longue est coupée */
	int n = 0;
	for (;;) {
		if (tl_i >= tl_n) { int r = remplir(); if (r) return r; if (!tl_n) return RES_COUPURE; }
		char c = tl[tl_i++]; if (c == '\n') break; if (c != '\r' && n < max - 1) b[n++] = c;
	}
	b[n] = 0; return RES_OK;
}
static int entete(const char *l, const char *nom, const char **v) {
	int n = strlen(nom); if (strncasecmp(l, nom, n) || l[n] != ':') return 0;
	l += n + 1; while (*l == ' ') l++; *v = l; return 1;
}
static int decouper(const char *url, char *hote, int mh, int *port, int *tls, const char **chemin) {
	if (!strncmp(url, "https://", 8)) { *tls = 1; *port = 443; url += 8; }
#ifdef TEST_HTTP   /* essais sur un serveur local seulement : le jeu livré refuse http:// */
	else if (!strncmp(url, "http://", 7)) { *tls = 0; *port = 80; url += 7; }
#endif
	else return 0;
	int n = strcspn(url, ":/"); if (n < 1 || n >= mh) return 0;
	memcpy(hote, url, n); hote[n] = 0; url += n;
	if (*url == ':') { *port = atoi(url + 1); url += strcspn(url, "/"); }
	*chemin = *url ? url : "/"; return 1;
}
#define ADRESSE_MAX 2048   /* une Release GitHub renvoie vers une adresse signée de près de 1 000 caractères */
static int une_requete(const char *url, u32 depuis, ReseauRecu fn, void *ctx, int *statut, char *vers, int mv) {
	char hote[96]; int port, tls; const char *chemin; *statut = 0; vers[0] = 0;
	if (!decouper(url, hote, sizeof hote, &port, &tls, &chemin)) return RES_ADRESSE;
	static char l[ADRESSE_MAX + 256]; int r;
	for (;;) {
		r = joindre(hote, port, tls); if (r) return r;
		int n = snprintf(l, sizeof l, "GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: MAKILA-PSP\r\nAccept: */*\r\nAccept-Encoding: identity\r\nConnection: keep-alive\r\n", chemin, hote);
		if (n > (int)sizeof l - 48) return RES_ADRESSE;
		if (depuis) n += sprintf(l + n, "Range: bytes=%u-\r\n", (unsigned)depuis);
		n += sprintf(l + n, "\r\n");
		r = ecrire_tout(l, n); tl_i = tl_n = 0;
		if (!r) r = lire_ligne(l, sizeof l);
		if (r == RES_COUPURE && lien_garde) { raccrocher(); continue; }   /* le serveur avait fermé la connexion gardée : une nouvelle, une seule fois */
		if (r) { raccrocher(); return r; }
		break;
	}
	if (strncmp(l, "HTTP/1.", 7)) { raccrocher(); return RES_HTTP; }
	*statut = atoi(l + 8 + strspn(l + 8, " "));
	long long reste = -1; int morceaux = 0, fermer = l[7] == '0'; u32 pos = 0; const char *v;
	for (;;) {
		if ((r = lire_ligne(l, sizeof l))) { raccrocher(); return r; }
		if (!l[0]) break;
		if (entete(l, "Content-Length", &v)) reste = strtoll(v, 0, 10);
		else if (entete(l, "Transfer-Encoding", &v)) morceaux = !strncasecmp(v, "chunked", 7);
		else if (entete(l, "Connection", &v)) fermer |= !strncasecmp(v, "close", 5);
		else if (entete(l, "Location", &v)) { if ((int)strlen(v) < mv) strcpy(vers, v); else vers[0] = 0; }
		else if (entete(l, "Content-Range", &v) && !strncasecmp(v, "bytes ", 6)) pos = strtoul(v + 6, 0, 10);
	}
	int suite = *statut >= 301 && *statut <= 308 && *statut != 304 && vers[0];   /* redirection : son petit corps est lu et jeté, pour garder la connexion */
	if (suite && (fermer || (!morceaux && (reste < 0 || reste > 4096)))) { raccrocher(); return RES_HTTP; }
	if (!suite && *statut != 200 && *statut != 206) { raccrocher(); return RES_HTTP; }   /* corps d'erreur : inutile */
	if (suite || *statut == 200) pos = 0; else if (pos != depuis) { raccrocher(); return RES_HTTP; }
	/* corps */
	for (;;) {
		if (morceaux && reste <= 0) {
			if (reste == 0 && (r = lire_ligne(l, sizeof l))) break;   /* fin du morceau précédent */
			if ((r = lire_ligne(l, sizeof l))) break;
			reste = strtoll(l, 0, 16); if (reste < 0) { r = RES_HTTP; break; }
			if (reste == 0) { do r = lire_ligne(l, sizeof l); while (!r && l[0]); break; }
		}
		if (!morceaux && reste == 0) { r = RES_OK; break; }
		if (tl_i >= tl_n) { if ((r = remplir())) break; if (!tl_n) { r = reste < 0 && !morceaux ? RES_OK : RES_COUPURE; break; } }
		int n = tl_n - tl_i; if (reste >= 0 && n > reste) n = (int)reste;
		if (suite ? pos + n > 4096 : fn(ctx, pos, tl + tl_i, n)) { r = RES_REFUS; break; }
		pos += n; tl_i += n; if (reste >= 0) reste -= n;
	}
	if (r || fermer || reste < 0 || !cx.vivant) raccrocher();
	return suite ? RES_HTTP : r;
}
int reseau_get(const char *url, u32 depuis, ReseauRecu fn, void *ctx, int *statut) {
	static char cible[ADRESSE_MAX], vers[ADRESSE_MAX]; strncpy(cible, url, sizeof cible - 1); cible[sizeof cible - 1] = 0;
	for (int saut = 0; saut < 4; saut++) {
		int r = une_requete(cible, depuis, fn, ctx, statut, vers, sizeof vers);
		if (r != RES_HTTP || *statut < 301 || *statut > 308 || *statut == 304) return r;
#ifndef TEST_HTTP
		if (strncmp(vers, "https://", 8)) return RES_ADRESSE;   /* jamais vers une adresse non sécurisée */
#endif
		strcpy(cible, vers);
	}
	return RES_HTTP;
}
int reseau_temporaire(int c) { return c == RES_CONNEXION || c == RES_DNS || c == RES_SERVEUR || c == RES_COUPURE || c == RES_TLS; }
