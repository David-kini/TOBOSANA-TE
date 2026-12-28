/* Contenus téléchargeables : voir contenu.h.
   Dossiers (à côté de EBOOT.PBP, jamais dans data/) :
     telech/installes.json          contenus installés ; écrit en dernier, donc un contenu absent d'ici n'existe pas pour le jeu
     telech/catalogue.json          dernier catalogue reçu (consultable hors ligne)
     telech/manifestes/ID@V.json    manifeste de chaque version installée
     telech/objets/SHA256           fichiers vérifiés, nommés par leur empreinte : communs à plusieurs contenus et versions
                                    SHA.part = morceau reçu ; SHA.dec = en cours de décompression ; SHA.ok = fichier complet et vérifié, pas encore installé
                                    (même dossier exprès : sceIoRename ne sait pas changer un fichier de dossier)
     telech/temp/                   ID.json = téléchargement commencé
     telech/images/SHA              vignettes
   Un seul fil écrit sur la carte pendant un téléchargement ; le menu n'appelle les fonctions qui modifient l'installation que si contenu_occupe() vaut 0. */
#include <pspkernel.h>
#include <pspiofilemgr.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <unistd.h>
#include <mbedtls/sha256.h>
#include <zlib.h>
#include <cjson/cJSON.h>
#include "contenu.h"
#include "reseau.h"

#define TAILLE_JSON 98304
#define TAILLE_FICHIER_MAX (64u << 20)
#define MARGE_LIBRE (1u << 20)        /* place laissée libre sur la carte après l'installation */
#define ESSAIS 4

Contenu *contenus; int nb_contenus; char contenu_date[16]; int contenu_securite;
volatile int ct_phase, ct_erreur, ct_statut, ct_hors; volatile u32 ct_fait, ct_total, ct_vitesse, ct_manque; char ct_nom_dep[64];
/* Où ranger les téléchargements. D'abord à côté du jeu ; mais sur Android ce dossier peut être interdit d'écriture (copié par une autre application) :
   on essaie alors les suivants. Le troisième est celui des sauvegardes. Chemins absolus, fixés par contenu_init. */
static char places[4][96] = {"telech"}, jeu[96]; static int nb_places = 1, nb_livres;
static const char *volatile racine = places[0];
static char serveurs[2][128]; static int nb_serveurs;

typedef struct { char id[32]; int version, precedent, active, livre; } Installe;   /* livre : fourni avec le jeu dans data/livre/, en lecture seule (version complète) */
static Installe inst[CT_MAX]; static int nb_inst, inst_ok = 1;

/* ------------------------------------------------------------------ fichiers */
/* Sur téléphone, chaque accès au dossier du jeu arrête PPSSPP quelques millisecondes : le fil de téléchargement laisse donc passer une image entre deux accès. */
static SceUID fil = -1;
static void respirer(void) { if (fil >= 0 && sceKernelGetThreadId() == fil) sceKernelDelayThread(4000); }
static const char *chem(char *b, const char *sous, const char *nom, const char *ext) { snprintf(b, 224, "%s/%s%s%s%s", racine, sous, *sous ? "/" : "", nom, ext); return b; }
static long taille_de(const char *c) { SceIoStat s; memset(&s, 0, sizeof s); respirer(); return sceIoGetstat(c, &s) < 0 ? -1 : (long)s.st_size; }
static char *lire_texte(const char *c, int max) {   /* à libérer ; 0 si absent ou trop gros */
	long n = taille_de(c); if (n < 2 || n > max) return 0;
	SceUID f = sceIoOpen(c, PSP_O_RDONLY, 0); if (f < 0) return 0;
	char *b = malloc(n + 1); int r = b ? sceIoRead(f, b, n) : -1; sceIoClose(f);
	if (r != n) { free(b); return 0; }
	b[n] = 0; return b;
}
static const char *lire_ou_livre(char *c, const char *sous, const char *nom, const char *ext) {   /* fichier téléchargé, sinon celui fourni avec le jeu */
	chem(c, sous, nom, ext); if (nb_livres && taille_de(c) < 0) { char d[224]; snprintf(d, sizeof d, "%s/data/livre/%s%s", jeu, nom, ext); if (taille_de(d) >= 0) strcpy(c, d); }
	return c;
}
static int ecrire(const char *c, const void *b, int n) {
	respirer();
	SceUID f = sceIoOpen(c, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777); if (f < 0) return -1;
	int w = sceIoWrite(f, b, n), r = sceIoClose(f); respirer(); if (w != n || r < 0) { sceIoRemove(c); return -1; }
	return 0;
}
static int remplacer(const char *c, const char *b, int n) {   /* même principe que la sauvegarde : écrit à côté, relu, puis échangé */
	char neuf[232], vieux[232]; snprintf(neuf, sizeof neuf, "%s.new", c); snprintf(vieux, sizeof vieux, "%s.old", c);
	if (ecrire(neuf, b, n)) return -1;
	char *v = lire_texte(neuf, n); int ok = v && !memcmp(v, b, n); free(v); if (!ok) { sceIoRemove(neuf); return -1; }
	if (taille_de(c) >= 0) { sceIoRemove(vieux); if (sceIoRename(c, vieux) < 0) { sceIoRemove(neuf); return -1; } }
	if (sceIoRename(neuf, c) < 0) { sceIoRename(vieux, c); return -1; }
	sceIoRemove(vieux); return 0;
}
static void hexa(const u8 *h, char *o) { static const char x[] = "0123456789abcdef"; for (int i = 0; i < 32; i++) { o[2 * i] = x[h[i] >> 4]; o[2 * i + 1] = x[h[i] & 15]; } o[64] = 0; }
static void sha_de(const void *b, int n, char *o) { u8 h[32]; mbedtls_sha256_ret(b, n, h, 0); hexa(h, o); }
static int sha_fichier(const char *c, mbedtls_sha256_context *ctx) {   /* ajoute tout le fichier à ctx ; octets lus, -1 si erreur ou annulation */
	SceUID f = sceIoOpen(c, PSP_O_RDONLY, 0); if (f < 0) return -1;
	u8 *b = malloc(32768); int t = 0, r = -1; u32 t0 = sceKernelGetSystemTimeLow();
	while (b && !reseau_annuler && (r = sceIoRead(f, b, 32768)) > 0) { mbedtls_sha256_update_ret(ctx, b, r); t += r; reseau_souffler(&t0); }
	free(b); sceIoClose(f); return r == 0 ? t : -1;
}
volatile u32 ct_libre = 0xffffffffu; volatile int ct_muet; int contenu_modifie = 1; static volatile int libre_vieux = 1, images_a_trier;
void contenu_libre_revoir(void) { libre_vieux = 1; }
static u32 contenu_libre_ko(void) {
#ifdef TEST_LIBRE_KO   /* essai « espace insuffisant » : PPSSPP annonce toujours environ 1 Go libre */
	return TEST_LIBRE_KO;
#endif
	struct { u32 max, libres, maxs, octets, secteurs; } d; memset(&d, 0, sizeof d); void *p = &d; char dev[8] = "ms0:";
	const char *q = strchr(racine, ':'); if (q && q - racine < 6) { memcpy(dev, racine, q - racine + 1); dev[q - racine + 1] = 0; }
	if (sceIoDevctl(dev, 0x02425818, &p, sizeof p, 0, 0) < 0) return 0xffffffffu;   /* inconnu : l'écriture dira s'il manque de la place */
	return (u32)((u64)d.libres * d.octets * d.secteurs / 1024);
}
/* parcourt un dossier : fn renvoie 1 pour supprimer le fichier */
static void balayer(const char *sous, int (*fn)(const char *nom)) {
	char c[224]; snprintf(c, sizeof c, "%s/%s", racine, sous);
	static char noms[64][80]; int n;
	do {   /* par lots : on ne supprime pas pendant la lecture du dossier */
		SceUID d = sceIoDopen(c); if (d < 0) return;
		SceIoDirent e; n = 0; memset(&e, 0, sizeof e);
		while (n < 64 && sceIoDread(d, &e) > 0) { if (e.d_name[0] != '.' && strlen(e.d_name) < 80 && fn(e.d_name)) strcpy(noms[n++], e.d_name); memset(&e, 0, sizeof e); }
		sceIoDclose(d);
		for (int i = 0; i < n; i++) { char f[224]; sceIoRemove(chem(f, sous, noms[i], "")); }
	} while (n == 64);
}

/* ------------------------------------------------------------------ lecture stricte des JSON : tout champ hors limites est refusé */
static int bon_id(const char *s) { int n = strlen(s); if (n < 1 || n > 31) return 0; for (; *s; s++) if (!((*s >= 'a' && *s <= 'z') || (*s >= '0' && *s <= '9') || *s == '_')) return 0; return 1; }
static int bon_chemin(const char *s, int max) {   /* relatif, sans « .. », sans caractère spécial */
	if (!*s || *s == '/' || (int)strlen(s) >= max || strstr(s, "..")) return 0;
	for (; *s; s++) if (!((*s >= 'a' && *s <= 'z') || (*s >= 'A' && *s <= 'Z') || (*s >= '0' && *s <= '9') || strchr("_-./", *s))) return 0;
	return 1;
}
static const char *txt(const cJSON *o, const char *k) { const cJSON *v = cJSON_GetObjectItemCaseSensitive(o, k); return cJSON_IsString(v) ? v->valuestring : ""; }
static double nbre(const cJSON *o, const char *k, double def) { const cJSON *v = cJSON_GetObjectItemCaseSensitive(o, k); return cJSON_IsNumber(v) ? v->valuedouble : def; }
static void copie(char *d, const char *s, int max) {   /* coupe sans casser un caractère UTF-8 ; retours à la ligne neutralisés */
	int n = strlen(s); if (n >= max) { n = max - 1; while (n > 0 && ((u8)s[n] & 0xc0) == 0x80) n--; }
	memcpy(d, s, n); d[n] = 0; for (; *d; d++) if ((u8)*d < 32) *d = ' ';
}
static void deux(const cJSON *o, const char *k, char (*d)[64], int max) {   /* {"fr": ..., "ln": ...} ; sans lingala, le français sert */
	const cJSON *v = cJSON_GetObjectItemCaseSensitive(o, k); const char *f = txt(v, "fr"), *l = txt(v, "ln");
	copie((char *)d, f, max); copie((char *)d + max, *l ? l : f, max);
}
static int version_de(const char *s) { int a = 0, b = 0; if (sscanf(s, "%d.%d", &a, &b) != 2 || a < 0 || a > 99 || b < 0 || b > 999) return 0; return a * 1000 + b; }
static int lire_web(const cJSON *o, FichierWeb *f) {
	double t = nbre(o, "taille", 0); const char *u = txt(o, "url"), *s = txt(o, "sha256");
	if (!bon_chemin(u, sizeof f->url) || strlen(s) != 64 || strspn(s, "0123456789abcdef") != 64 || t < 1 || t > TAILLE_FICHIER_MAX) return 0;
	strcpy(f->url, u); strcpy(f->sha, s); f->taille = (u32)t; return 1;
}
static const char *const TYPES[CT_NB_TYPES] = {"mission", "carte", "personnage", "vehicule", "arme", "ressource"};
static int type_de(const char *s) { for (int i = 0; i < CT_NB_TYPES; i++) if (!strcmp(s, TYPES[i])) return i; return -1; }
static int lire_deps(const cJSON *o, Dependance *d, int *n) {
	const cJSON *a = cJSON_GetObjectItemCaseSensitive(o, "dependances"), *e; *n = 0;
	cJSON_ArrayForEach(e, a) { if (*n >= CT_DEP || !bon_id(txt(e, "id"))) return 0; strcpy(d[*n].id, txt(e, "id")); d[*n].min = version_de(txt(e, "min")); (*n)++; }
	return 1;
}
static int lire_contenu(const cJSON *e, Contenu *c) {
	memset(c, 0, sizeof *c);
	if (!bon_id(txt(e, "id")) || (c->type = type_de(txt(e, "type"))) < 0 || !(c->version = version_de(txt(e, "version"))) || !lire_deps(e, c->dep, &c->nb_dep)) return 0;
	strcpy(c->id, txt(e, "id")); c->jeu_min = version_de(txt(e, "jeu_min")); c->ordre = (int)nbre(e, "ordre", 999); c->taille = (u32)nbre(e, "taille", 0); c->place = (u32)nbre(e, "place", c->taille);
	deux(e, "nom", c->nom, 64); deux(e, "description", (char (*)[64])c->desc, 240); deux(e, "raison", (char (*)[64])c->raison, 96);
	if (!c->nom[0][0] || !lire_web(cJSON_GetObjectItemCaseSensitive(e, "manifeste"), &c->manifeste)) return 0;
	if (!lire_web(cJSON_GetObjectItemCaseSensitive(e, "image"), &c->image)) memset(&c->image, 0, sizeof c->image);   /* image facultative */
	const char *a = txt(e, "acces"); c->acces = !strcmp(a, "progression") ? CT_PROGRESSION : !strcmp(a, "supplement") ? CT_SUPPLEMENT : CT_GRATUIT;
	const cJSON *q = cJSON_GetObjectItemCaseSensitive(e, "condition"); c->cond_missions = (int)nbre(q, "missions", 0); if (bon_id(txt(q, "terminer"))) strcpy(c->cond_fin, txt(q, "terminer"));
	const cJSON *act = cJSON_GetObjectItemCaseSensitive(e, "actif"); c->actif = !cJSON_IsFalse(act); c->en_ligne = 1;
	return 1;
}
static int lire_catalogue(const char *t, Contenu *l, char *date) {   /* nombre de contenus, -1 si illisible ; une entrée fautive est ignorée, pas tout le catalogue */
	cJSON *j = cJSON_Parse(t); int n = -1;
	if (j && nbre(j, "format", 0) == 1) {
		const cJSON *a = cJSON_GetObjectItemCaseSensitive(j, "contenus"), *e;
		if (cJSON_IsArray(a)) { n = 0; copie(date, txt(j, "date"), 16); cJSON_ArrayForEach(e, a) if (n < CT_MAX && lire_contenu(e, &l[n])) { int d = 0; for (int i = 0; i < n; i++) d |= !strcmp(l[i].id, l[n].id); if (!d) n++; } }
	}
	cJSON_Delete(j); return n;
}
static int lire_manifeste(const char *t, Manifeste *m) {
	memset(m, 0, sizeof *m); cJSON *j = cJSON_Parse(t); int ok = 0; const cJSON *e;
	if (!j || nbre(j, "format", 0) != 1 || !bon_id(txt(j, "id")) || (m->type = type_de(txt(j, "type"))) < 0 || !(m->version = version_de(txt(j, "version"))) || !lire_deps(j, m->dep, &m->nb_dep)) goto fin;
	strcpy(m->id, txt(j, "id")); m->jeu_min = version_de(txt(j, "jeu_min")); m->ordre = (int)nbre(j, "ordre", 999); deux(j, "nom", m->nom, 64); deux(j, "description", (char (*)[64])m->desc, 240);
	cJSON_ArrayForEach(e, cJSON_GetObjectItemCaseSensitive(j, "fichiers")) {
		if (m->nf >= CT_FICH || !bon_chemin(txt(e, "nom"), 48) || !lire_web(e, &m->f[m->nf].f)) goto fin;
		FichierPack *p = &m->f[m->nf++]; strcpy(p->nom, txt(e, "nom")); const cJSON *z = cJSON_GetObjectItemCaseSensitive(e, "compresse");
		if (z) { double t = nbre(z, "taille", 0); const char *s = txt(z, "sha256"); if (strlen(s) != 64 || strspn(s, "0123456789abcdef") != 64 || t < 1 || t > TAILLE_FICHIER_MAX) goto fin; p->zt = (u32)t; strcpy(p->zsha, s); }
	}
	cJSON_ArrayForEach(e, cJSON_GetObjectItemCaseSensitive(j, "remplace")) {   /* seulement des modèles de data/ */
		const char *b = txt(e, "base"), *f = txt(e, "fichier"); int k = -1, lb = strlen(b); for (int i = 0; i < m->nf; i++) if (!strcmp(m->f[i].nom, f)) k = i;
		if (m->nr >= CT_REMP || k < 0 || !bon_chemin(b, 48) || strncmp(b, "data/", 5) || lb < 5 || strcmp(b + lb - 4, ".mkm")) goto fin;
		strcpy(m->r[m->nr].base, b); m->r[m->nr++].fichier = k;
	}
	copie(m->entree, txt(j, "entree"), 48);
	if (m->type == CT_MISSION) { for (int i = 0; i < m->nf; i++) ok |= !strcmp(m->f[i].nom, m->entree); } else ok = m->nf > 0;
fin:
	cJSON_Delete(j); return ok;
}

static u32 poids(const FichierPack *p) { return p->zt ? p->zt : p->f.taille; }   /* octets à recevoir */

/* ------------------------------------------------------------------ contenus installés */
static Installe *inst_de(const char *id) { for (int i = 0; i < nb_inst; i++) if (!strcmp(inst[i].id, id)) return &inst[i]; return 0; }
static int manifeste_disque(const char *id, int version, Manifeste *m) {
	char n[48], c[224]; snprintf(n, sizeof n, "%s@%d", id, version); char *t = lire_texte(lire_ou_livre(c, "manifestes", n, ".json"), TAILLE_JSON);
	int ok = t && lire_manifeste(t, m) && !strcmp(m->id, id) && m->version == version; free(t); return ok;
}
static int inst_ecrire(void) {
	contenu_modifie = 1;
	cJSON *j = cJSON_CreateObject(), *a = cJSON_AddArrayToObject(j, "contenus"); cJSON_AddNumberToObject(j, "format", 1);
	for (int i = 0; i < nb_inst; i++) if (!inst[i].livre) { cJSON *e = cJSON_CreateObject(); cJSON_AddStringToObject(e, "id", inst[i].id); cJSON_AddNumberToObject(e, "version", inst[i].version); cJSON_AddNumberToObject(e, "precedent", inst[i].precedent); cJSON_AddNumberToObject(e, "active", inst[i].active); cJSON_AddItemToArray(a, e); }
	char *t = cJSON_PrintUnformatted(j), c[224]; cJSON_Delete(j); if (!t) return -1;
	int r = remplacer(chem(c, "", "installes", ".json"), t, strlen(t)); free(t); return r;
}
static int inst_lire(const char *c) {   /* 1 lu, 0 absent, -1 illisible */
	if (taille_de(c) < 0) return 0;
	char *t = lire_texte(c, TAILLE_JSON); cJSON *j = t ? cJSON_Parse(t) : 0; free(t); const cJSON *a = cJSON_GetObjectItemCaseSensitive(j, "contenus"), *e; int ok = nbre(j, "format", 0) == 1 && cJSON_IsArray(a);
	nb_inst = 0;
	if (ok) cJSON_ArrayForEach(e, a) if (nb_inst < CT_MAX && bon_id(txt(e, "id")) && nbre(e, "version", 0) > 0) { Installe *i = &inst[nb_inst++]; memset(i, 0, sizeof *i); strcpy(i->id, txt(e, "id")); i->version = (int)nbre(e, "version", 0); i->precedent = (int)nbre(e, "precedent", 0); i->active = (int)nbre(e, "active", 0) != 0; }
	cJSON_Delete(j); return ok ? 1 : -1;
}
static int fichiers_presents(const Manifeste *m) { char c[224]; for (int i = 0; i < m->nf; i++) if (taille_de(lire_ou_livre(c, "objets", m->f[i].f.sha, "")) != (long)m->f[i].f.taille) return 0; return 1; }
static int reconstruire_un(const char *nom) {   /* liste perdue : on la refait à partir des manifestes dont tous les fichiers sont là */
	char id[48]; int v; const char *a = strchr(nom, '@'); if (!a || a - nom > 31 || nb_inst >= CT_MAX) return 0;
	memcpy(id, nom, a - nom); id[a - nom] = 0; v = atoi(a + 1); static Manifeste m;
	if (!bon_id(id) || !manifeste_disque(id, v, &m) || !fichiers_presents(&m)) return 0;
	Installe *i = inst_de(id); if (!i) { i = &inst[nb_inst++]; memset(i, 0, sizeof *i); strcpy(i->id, id); }
	if (v > i->version) { i->precedent = i->version; i->version = v; } else i->precedent = v;
	return 0;
}
/* fichiers utiles : ceux des versions installées et des versions précédentes gardées */
static char (*utiles)[65]; static int nb_utiles;
static char (*attendus)[65]; static int nb_attendus;   /* fichiers des téléchargements commencés : leurs .part et .ok sont gardés pour la reprise */
static int noter_attente(const char *nom) {
	char c[224]; static Manifeste m; char *t = lire_texte(chem(c, "temp", nom, ""), TAILLE_JSON); int ok = t && lire_manifeste(t, &m); free(t);
	if (ok) for (int i = 0; i < m.nf && nb_attendus < CT_MAX * CT_FICH; i++) strcpy(attendus[nb_attendus++], m.f[i].f.sha);
	return !ok;   /* illisible : on le supprime, le téléchargement repartira */
}
static int inutile_objet(const char *nom) {
	if (strchr(nom, '.')) { for (int i = 0; i < nb_attendus; i++) if (!strncmp(attendus[i], nom, 64)) return 0; return 1; }
	for (int i = 0; i < nb_utiles; i++) if (!strcmp(utiles[i], nom)) return 0;
	return 1;
}
static int inutile_manifeste(const char *nom) { char id[48]; int v; const char *a = strchr(nom, '@'); if (!a || a - nom > 31) return 1; memcpy(id, nom, a - nom); id[a - nom] = 0; v = atoi(a + 1); Installe *i = inst_de(id); return !i || (v != i->version && v != i->precedent); }
static void nettoyer(void) {
	if (!inst_ok) return;
	utiles = malloc(CT_MAX * 2 * CT_FICH * 65); attendus = malloc(CT_MAX * CT_FICH * 65); static Manifeste m; nb_utiles = nb_attendus = 0; int sur = 1;
	if (!utiles || !attendus) { free(utiles); free(attendus); utiles = attendus = 0; return; }
	balayer("temp", noter_attente);
	for (int i = 0; i < nb_inst; i++) for (int k = 0; k < 2; k++) { int v = k ? inst[i].precedent : inst[i].version; if (!v) continue; if (!manifeste_disque(inst[i].id, v, &m)) { if (!k) sur = 0; continue; } for (int q = 0; q < m.nf; q++) strcpy(utiles[nb_utiles++], m.f[q].f.sha); }
	if (sur) { balayer("objets", inutile_objet); balayer("manifestes", inutile_manifeste); }   /* un manifeste illisible : dans le doute, on ne supprime rien */
	free(utiles); free(attendus); utiles = attendus = 0;
}
static int complet(const char *id, int v, int prof) {   /* tous les fichiers sont là, dépendances comprises (taille seulement : l'empreinte est relue par « Vérifier ») */
	Manifeste *m = malloc(sizeof *m); if (!m) return 1;
	int ok = manifeste_disque(id, v, m) && fichiers_presents(m);
	for (int i = 0; ok && prof < 4 && i < m->nb_dep; i++) { Installe *s = inst_de(m->dep[i].id); ok = s && s->version >= m->dep[i].min && complet(s->id, s->version, prof + 1); }
	free(m); return ok;
}
static int manifeste_attente(const char *id, Manifeste *m);
static int tout_recu(const char *id, int prof, const Contenu *l, int n) {   /* tout est sur la carte et vérifié : il ne reste qu'à installer, sans Internet */
	Manifeste *m = malloc(sizeof *m); char f[224]; int ok = m && prof < 5 && manifeste_attente(id, m), k = 0; while (k < n && strcmp(l[k].id, id)) k++; if (ok && (k == n || l[k].version != m->version)) ok = 0;
	for (int i = 0; ok && i < m->nf; i++) ok = taille_de(chem(f, "objets", m->f[i].f.sha, ".ok")) == (long)m->f[i].f.taille || taille_de(lire_ou_livre(f, "objets", m->f[i].f.sha, "")) == (long)m->f[i].f.taille;
	for (int i = 0; ok && i < m->nb_dep; i++) { Installe *s = inst_de(m->dep[i].id); if (!s || s->version < m->dep[i].min) ok = tout_recu(m->dep[i].id, prof + 1, l, n); }
	free(m); return ok;
}
static u32 deja_recu(const char *id) {   /* octets de ce contenu déjà sur la carte */
	Manifeste *m = malloc(sizeof *m); char c[224]; u32 t = 0;
	if (m && manifeste_attente(id, m)) for (int i = 0; i < m->nf; i++) { const FichierWeb *w = &m->f[i].f; u32 p = poids(&m->f[i]); if (taille_de(lire_ou_livre(c, "objets", w->sha, "")) >= 0 || taille_de(chem(c, "objets", w->sha, ".ok")) >= 0) t += p; else { long d = taille_de(chem(c, "objets", w->sha, ".part")); if (d > 0 && d <= (long)p) t += d; } }
	free(m); return t;
}
/* Villes livrées avec ce jeu, version écrite dans data/catalogue_depart.json. Après une mise à jour du jeu, la carte mémoire peut garder une ville téléchargée
   avant : si elle est plus ancienne que celle du jeu, c'est celle du jeu qui sert (rien n'est effacé). */
static struct { char id[32]; int version; } fournies[CT_MAX]; static int nb_fournies;
static int fournie(const char *id) { for (int i = 0; i < nb_fournies; i++) if (!strcmp(fournies[i].id, id)) return fournies[i].version; return 0; }
static int livree(const Contenu *k) {   /* « ville_goma » : data/goma.mkw et ses fichiers sont-ils livrés avec le jeu ? 0 non, 1 les mêmes ou plus récents, 2 une autre version */
	if (strncmp(k->id, "ville_", 6)) return 0;
	int v = fournie(k->id); if (v && v >= k->version) return 1;
	static const char *const f[] = {".mkw", "_feux.bin", "_voies.bin"}; u32 t = 0;
	for (int i = 0; i < 3; i++) { char c[224]; snprintf(c, sizeof c, "%s/data/%s%s", jeu, k->id + 6, f[i]);   /* chemin complet : le fil de téléchargement n'a pas le même dossier courant */
	 long n = taille_de(c); if (n < 0 && !i) return 0; if (n > 8) t += n; }   /* 8 octets : fichier de feux vide, laissé hors des contenus */
	return t == k->place ? 1 : 2;
}
static void etat_local(Contenu *l, int n) {   /* reporte l'état de la carte sur la liste affichée */
	char c[224];
	for (int i = 0; i < n; i++) { Installe *s = inst_de(l[i].id); l[i].installe = s ? s->version : 0; l[i].livre = s && s->livre; l[i].precedent = s ? s->precedent : 0; l[i].active = s ? s->active : 0; l[i].en_attente = taille_de(chem(c, "temp", l[i].id, ".json")) > 0; l[i].abime = s && !complet(s->id, s->version, 0); l[i].dans_jeu = livree(&l[i]); l[i].image_la = l[i].image.taille && taille_de(chem(c, "images", l[i].image.sha, "")) == (long)l[i].image.taille; l[i].recu = l[i].en_attente ? deja_recu(l[i].id) : 0; }
	for (int i = 0; i < n; i++) if (l[i].en_attente && tout_recu(l[i].id, 0, l, n)) l[i].en_attente = 2;   /* calculé ici, pas à chaque image : la carte mémoire est lente */
}
static int completer(Contenu *l, int n) {   /* contenus installés que le catalogue ne montre plus : toujours jouables */
	static Manifeste m;
	for (int i = 0; i < nb_inst && n < CT_MAX; i++) {
		int vu = 0; for (int k = 0; k < n; k++) vu |= !strcmp(l[k].id, inst[i].id); if (vu || !manifeste_disque(inst[i].id, inst[i].version, &m)) continue;
		Contenu *c = &l[n++]; memset(c, 0, sizeof *c); strcpy(c->id, m.id); c->type = m.type; c->ordre = m.ordre; c->version = m.version; c->jeu_min = m.jeu_min; c->actif = 1;
		memcpy(c->nom, m.nom, sizeof c->nom); memcpy(c->desc, m.desc, sizeof c->desc); memcpy(c->dep, m.dep, sizeof c->dep); c->nb_dep = m.nb_dep; for (int f = 0; f < m.nf; f++) { c->taille += poids(&m.f[f]); c->place += m.f[f].f.taille; }
	}
	for (int i = 1; i < n; i++) for (int k = i; k > 0 && l[k].ordre < l[k - 1].ordre; k--) { Contenu t = l[k]; l[k] = l[k - 1]; l[k - 1] = t; }
	return n;
}
int contenu_trouver(const char *id) { for (int i = 0; i < nb_contenus; i++) if (!strcmp(contenus[i].id, id)) return i; return -1; }

/* ------------------------------------------------------------------ remplacement de modèles */
static struct { char base[48], obj[65]; } remp[CT_REMP * 3]; static int nb_remp;
static int meme_squelette(const char *a, const char *b) {   /* en-tête .mkm : 4 octets, parties, os, animations */
	u32 x[4] = {0}, y[4] = {1}; SceUID f = sceIoOpen(a, PSP_O_RDONLY, 0); if (f < 0) return 0; sceIoRead(f, x, 16); sceIoClose(f);
	f = sceIoOpen(b, PSP_O_RDONLY, 0); if (f < 0) return 0; sceIoRead(f, y, 16); sceIoClose(f);
	return x[0] == y[0] && x[2] == y[2] && x[3] == y[3];
}
const char *contenu_chemin(const char *base) {
	static char c[224];
	for (int i = 0; i < nb_remp; i++) if (!strcmp(remp[i].base, base)) { chem(c, "objets", remp[i].obj, ""); if (meme_squelette(c, base)) return c; }
	return base;
}
int contenu_remplace(int k) { static Manifeste m; return contenus[k].installe && manifeste_disque(contenus[k].id, contenus[k].installe, &m) && m.nr > 0; }
int contenu_manifeste(int k, Manifeste *m) { return k >= 0 && k < nb_contenus && contenus[k].installe && manifeste_disque(contenus[k].id, contenus[k].installe, m); }
const char *contenu_objet(const char *sha) { static char c[224]; return *sha ? lire_ou_livre(c, "objets", sha, "") : ""; }
const char *contenu_fichier(int k, const char *nom) {
	static char c[224]; static Manifeste m, d; if (!contenu_manifeste(k, &m)) return 0;
	for (int i = 0; i < m.nf; i++) if (!strcmp(m.f[i].nom, nom)) return lire_ou_livre(c, "objets", m.f[i].f.sha, "");
	for (int j = 0; j < m.nb_dep; j++) { Installe *s = inst_de(m.dep[j].id); if (s && manifeste_disque(s->id, s->version, &d)) for (int i = 0; i < d.nf; i++) if (!strcmp(d.f[i].nom, nom)) return lire_ou_livre(c, "objets", d.f[i].f.sha, ""); }
	return 0;
}

/* ------------------------------------------------------------------ villes */
static struct { char nom[48], sha[65]; } villes[CT_MAX]; static int nb_villes;
void contenu_villes(void) {
	static Manifeste m; nb_villes = 0;
	for (int i = 0; i < nb_inst; i++) if (inst[i].version >= fournie(inst[i].id) && manifeste_disque(inst[i].id, inst[i].version, &m) && m.type == CT_CARTE && fichiers_presents(&m))   /* une ville incomplète, ou plus ancienne que celle du jeu, ne compte pas : celle de data/ reste */
		for (int f = 0; f < m.nf && nb_villes < CT_MAX; f++) { strcpy(villes[nb_villes].nom, m.f[f].nom); strcpy(villes[nb_villes++].sha, m.f[f].f.sha); }
}
const char *contenu_data(const char *base) {
	static char c[224]; if (strncmp(base, "data/", 5)) return base;
	for (int i = 0; i < nb_villes; i++) if (!strcmp(villes[i].nom, base + 5)) return lire_ou_livre(c, "objets", villes[i].sha, "");
	return base;
}
int contenu_present(const char *base) { return taille_de(contenu_data(base)) > 0; }
int contenu_ville(const char *mkw) {
	char id[48]; const char *p = strrchr(mkw, '.'); if (strncmp(mkw, "data/", 5) || !p || p - mkw > 28) return -1;
	snprintf(id, sizeof id, "ville_%.*s", (int)(p - mkw - 5), mkw + 5); return contenu_trouver(id);
}
u32 contenu_empreinte(const char *base) {   /* taille et 256 morceaux répartis dans tout le fichier : quelques centièmes de seconde au lieu d'une lecture complète */
	const char *c = contenu_data(base); long n = taille_de(c); SceUID f = sceIoOpen(c, PSP_O_RDONLY, 0); if (f < 0) return 0;
	u8 b[256]; u32 h = 2166136261u ^ (u32)n;
	for (int i = 0; i < 256; i++) { sceIoLseek32(f, (int)((s64)n * i / 256), PSP_SEEK_SET); int r = sceIoRead(f, b, sizeof b); for (int k = 0; k < r; k++) h = (h ^ b[k]) * 16777619u; }
	sceIoClose(f); return h ? h : 1;
}

/* ------------------------------------------------------------------ lancement du jeu */
static int dossiers_ici(void) {
	char c[224]; const char *d = strchr(racine, '/');
	for (const char *p = d ? strchr(d + 1, '/') : 0; p; p = strchr(p + 1, '/')) { snprintf(c, sizeof c, "%.*s", (int)(p - racine), racine); sceIoMkdir(c, 0777); }   /* parents */
	sceIoMkdir(racine, 0777); static const char *s[] = {"manifestes", "objets", "temp", "images"};
	for (int i = 0; i < 4; i++) { snprintf(c, sizeof c, "%s/%s", racine, s[i]); sceIoMkdir(c, 0777); }
	for (int i = 0; i < 4; i++) {   /* écrire ET renommer : l'installation a besoin des deux, dans chaque dossier */
		char a[224], b[224]; chem(a, s[i], "essai", ".new"); chem(b, s[i], "essai", ""); sceIoRemove(b);
		int ok = ecrire(a, "ok", 2) == 0 && sceIoRename(a, b) >= 0 && taille_de(b) == 2; sceIoRemove(a); sceIoRemove(b); if (!ok) return 0;
	}
	return 1;
}
static int dossiers(void) {
	static int sur; if (sur) return 1;   /* une seule fois par partie : c'est long sur téléphone */
	if (dossiers_ici()) return sur = 1;
	for (int i = 0; i < nb_inst; i++) if (!inst[i].livre) return 0;   /* des contenus sont déjà installés là : on ne les abandonne pas pour un autre dossier */
	const char *avant = racine;
	for (int i = 0; i < nb_places; i++) if (places[i] != avant) { racine = places[i]; if (dossiers_ici()) return sur = 1; }
	racine = avant; return 0;
}
static void ajouter_livres(void) {   /* data/livre/installes.json : contenus fournis avec la version complète du jeu */
	char c[224]; snprintf(c, sizeof c, "%s/data/livre/installes.json", jeu); char *t = lire_texte(c, TAILLE_JSON); if (!t) return;
	cJSON *j = cJSON_Parse(t); free(t); const cJSON *e; nb_livres = 0;
	cJSON_ArrayForEach(e, cJSON_GetObjectItemCaseSensitive(j, "contenus")) {
		const char *id = txt(e, "id"); int v = (int)nbre(e, "version", 0); if (!bon_id(id) || v <= 0) continue; nb_livres++;
		Installe *s = inst_de(id); if (s && s->version >= v) continue;   /* une version téléchargée, égale ou plus récente, passe devant */
		if (!s) { if (nb_inst >= CT_MAX) break; s = &inst[nb_inst++]; }
		memset(s, 0, sizeof *s); strcpy(s->id, id); s->version = v; s->livre = 1;
	}
	cJSON_Delete(j);
}
static void choisir_place(void) {   /* au démarrage : là où des contenus sont installés, sinon là où un catalogue a été reçu, sinon à côté du jeu */
	char c[224]; static const char *f[] = {"installes", "installes.json", "catalogue"};
	for (int q = 0; q < 3; q++) for (int i = 0; i < nb_places; i++) { racine = places[i]; if (taille_de(chem(c, "", f[q], q == 1 ? ".old" : ".json")) > 0) return; }
	racine = places[0];
}
static void configurer(void) {   /* seul endroit où l'adresse du serveur est écrite : data/contenus.cfg */
	char *t = lire_texte("data/contenus.cfg", 2048), *l = t; nb_serveurs = 0;
	while (l && *l && nb_serveurs < 2) {
		char v[128]; if (sscanf(l, "serveur=%127[^\r\n ]", v) == 1) { int n = strlen(v); while (n && v[n - 1] == '/') v[--n] = 0; if (n) strcpy(serveurs[nb_serveurs++], v); }
		l = strchr(l, '\n'); if (l) l++;
	}
	free(t);
}
void contenu_init(void) {
	char d[88], c[224]; if (!getcwd(d, sizeof d) || !strchr(d, ':')) strcpy(d, "ms0:/PSP/GAME/MAKILA");
	{ int n = strlen(d); if (n && d[n - 1] == '/') d[n - 1] = 0; } strcpy(jeu, d); nb_places = 0;
	int ms = !strncmp(d, "ms0:", 4) || !strncmp(d, "ef0:", 4); if (ms) snprintf(places[nb_places++], sizeof places[0], "%s/telech", d);
	if (strcmp(d, "ms0:/PSP/GAME/MAKILA")) strcpy(places[nb_places++], "ms0:/PSP/GAME/MAKILA/telech");
	strcpy(places[nb_places++], "ms0:/PSP/SAVEDATA/MAKILA00000/telech");
	if (!strncmp(d, "umd0:", 5)) snprintf(places[nb_places++], sizeof places[0], "%s/telech", d);   /* PPSSPP, jeu lancé hors de sa carte mémoire */
	choisir_place();
	configurer();
	contenus = calloc(CT_MAX, sizeof(Contenu)); if (!contenus) return;
	{ char *t = lire_texte("data/catalogue_depart.json", TAILLE_JSON); if (t) { int n = lire_catalogue(t, contenus, contenu_date); nb_contenus = n < 0 ? 0 : n; contenu_date[0] = 0; free(t); ajouter_livres(); etat_local(contenus, nb_contenus);
		for (int i = 0; i < nb_contenus; i++) if (contenus[i].dans_jeu == 1) { strcpy(fournies[nb_fournies].id, contenus[i].id); fournies[nb_fournies++].version = contenus[i].version; } } }   /* livré avec le jeu : nom et taille des villes connus avant la première connexion */
	if (taille_de(chem(c, "", "installes", ".json")) < 0 && taille_de(chem(c, "", "catalogue", ".json")) < 0) { snprintf(c, sizeof c, "%s/temp", racine); SceUID t = sceIoDopen(c); if (t < 0) return; sceIoDclose(t); }   /* jamais utilisé : on ne crée rien */
	int r = inst_lire(chem(c, "", "installes", ".json"));
	if (r != 1) { char v[232]; snprintf(v, sizeof v, "%s.old", c); int r2 = inst_lire(v); if (r2 == 1) r = 1; else if (r2 < 0) r = -1; }   /* coupure entre les deux renommages */
	if (r < 0) { nb_inst = 0; balayer("manifestes", reconstruire_un); inst_ecrire(); }
	ajouter_livres();
	nettoyer();
	/* packs de remplacement : si le démarrage précédent s'est arrêté en route, on les coupe tous */
	int actifs = 0; for (int i = 0; i < nb_inst; i++) actifs |= inst[i].active;
	if (actifs && taille_de(chem(c, "", "demarrage", ".txt")) > 0) { for (int i = 0; i < nb_inst; i++) inst[i].active = 0; inst_ecrire(); contenu_securite = 1; actifs = 0; }
	if (actifs) {
		static Manifeste m; ecrire(chem(c, "", "demarrage", ".txt"), "en cours", 8);
		for (int i = 0; i < nb_inst; i++) if (inst[i].active && manifeste_disque(inst[i].id, inst[i].version, &m)) for (int q = 0; q < m.nr && nb_remp < CT_REMP * 3; q++) { strcpy(remp[nb_remp].base, m.r[q].base); strcpy(remp[nb_remp++].obj, m.f[m.r[q].fichier].f.sha); }
	} else sceIoRemove(chem(c, "", "demarrage", ".txt"));
	char *t = lire_texte(chem(c, "", "catalogue", ".json"), TAILLE_JSON); if (t) { char d2[16] = ""; Contenu *l = calloc(CT_MAX, sizeof(Contenu)); int n = l ? lire_catalogue(t, l, d2) : -1; if (n >= 0) { memcpy(contenus, l, CT_MAX * sizeof(Contenu)); nb_contenus = n; strcpy(contenu_date, d2); } free(l); free(t); }
	nb_contenus = completer(contenus, nb_contenus); etat_local(contenus, nb_contenus); contenu_villes();
}
void contenu_demarrage_ok(void) { char c[224]; if (nb_remp) sceIoRemove(chem(c, "", "demarrage", ".txt")); }

/* ------------------------------------------------------------------ fil de téléchargement */
enum { CMD_RIEN, CMD_CATALOGUE, CMD_TELECHARGER, CMD_FIN };
static volatile int cmd, occupe, effacer_apres; static char cmd_id[32];
static Contenu *neufs; static volatile int nb_neufs = -1; static char neufs_date[16];
static int serveur_ok;   /* serveur qui a répondu en dernier : essayé d'abord */

typedef struct { char *b; int n, max; } Memoire;
static int vers_memoire(void *x, u32 pos, const u8 *b, int n) { Memoire *m = x; if (pos != (u32)m->n || m->n + n > m->max) return 1; memcpy(m->b + m->n, b, n); m->n += n; return 0; }
static int passer(int essai) { for (int i = 0; i < (10 << essai) && !reseau_annuler; i++) sceKernelDelayThread(100000); return reseau_annuler ? RES_ANNULE : RES_OK; }   /* 1, 2, 4 s */
static void url_de(char *u, int s, const char *rel) { snprintf(u, 256, "%s/%s", serveurs[s], rel); }
/* petit fichier en mémoire ; essaie le serveur, puis le secours */
static int prendre_texte(const char *rel, char **t, int max, const FichierWeb *attendu) {
	Memoire m = {malloc(max + 1), 0, max}; int r = CTE_CONFIG; *t = 0; if (!m.b) return CTE_ECRITURE;
	for (int essai = 0; essai < 2; essai++) for (int k = 0; k < nb_serveurs; k++) {
		int s = (serveur_ok + k) % nb_serveurs, st = 0; char u[256], h[65]; url_de(u, s, rel); m.n = 0; r = reseau_get(u, 0, vers_memoire, &m, &st); ct_statut = st;
		if (r == RES_ANNULE) goto fin;
		if (!r) { m.b[m.n] = 0; if (attendu) { sha_de(m.b, m.n, h); if ((u32)m.n != attendu->taille || strcmp(h, attendu->sha)) { r = CTE_EMPREINTE; continue; } } serveur_ok = s; *t = m.b; return RES_OK; }
	}
fin:
	free(m.b); return r;
}
/* un fichier vers temp/SHA.part, avec reprise ; à la fin il devient temp/SHA.ok */
typedef struct { SceUID f; u32 pos, max; mbedtls_sha256_context sha; int erreur; u32 t0, base; } Recu;
static int vers_fichier(void *x, u32 pos, const u8 *b, int n) {
	Recu *q = x;
	if (pos == 0 && q->pos > 0) {   /* le serveur ne sait pas reprendre : ce fichier seulement repart du début */
		ct_fait -= q->pos; q->pos = 0; q->t0 = sceKernelGetSystemTimeLow(); q->base = ct_fait; sceIoLseek32(q->f, 0, PSP_SEEK_SET); mbedtls_sha256_starts_ret(&q->sha, 0);
	}
	if (pos != q->pos || q->pos + n > q->max) { q->erreur = CTE_EMPREINTE; return 1; }
	if (sceIoWrite(q->f, b, n) != n) { q->erreur = CTE_ECRITURE; return 1; }
	mbedtls_sha256_update_ret(&q->sha, b, n); q->pos += n; ct_fait += n;
	u32 dt = sceKernelGetSystemTimeLow() - q->t0; if (dt > 1000000u) { ct_vitesse = (u32)((u64)(ct_fait - q->base) * 1000000u / dt); if (dt > 5000000u) { q->t0 += dt; q->base = ct_fait; } }
	return 0;
}
static int deballer(const char *z, const char *sortie, const FichierWeb *w) {   /* décompresse z et contrôle le résultat : taille et empreinte du fichier d'origine */
	u8 *in = malloc(16384), *out = malloc(32768); SceUID a = sceIoOpen(z, PSP_O_RDONLY, 0), b = sceIoOpen(sortie, PSP_O_WRONLY | PSP_O_CREAT | PSP_O_TRUNC, 0777);
	z_stream s; memset(&s, 0, sizeof s); int pret = inflateInit(&s) == Z_OK, r = in && out && a >= 0 && b >= 0 && pret ? RES_OK : CTE_ECRITURE, q = Z_OK; u32 n = 0, t0 = sceKernelGetSystemTimeLow();
	mbedtls_sha256_context h; mbedtls_sha256_init(&h); mbedtls_sha256_starts_ret(&h, 0);
	while (!r && q != Z_STREAM_END) {
		if (reseau_annuler) { r = RES_ANNULE; break; }
		if (!s.avail_in) { int l = sceIoRead(a, in, 16384); if (l <= 0) { r = CTE_EMPREINTE; break; } s.next_in = in; s.avail_in = l; }
		s.next_out = out; s.avail_out = 32768; q = inflate(&s, Z_NO_FLUSH); if (q != Z_OK && q != Z_STREAM_END) { r = CTE_EMPREINTE; break; }
		int l = 32768 - s.avail_out; if (n + l > w->taille) { r = CTE_EMPREINTE; break; }
		if (l && sceIoWrite(b, out, l) != l) { r = CTE_ECRITURE; break; }
		mbedtls_sha256_update_ret(&h, out, l); n += l; reseau_souffler(&t0);
	}
	u8 e[32]; char x[65]; mbedtls_sha256_finish_ret(&h, e); mbedtls_sha256_free(&h); hexa(e, x); if (!r && (n != w->taille || strcmp(x, w->sha))) r = CTE_EMPREINTE;
	if (pret) inflateEnd(&s); if (a >= 0) sceIoClose(a); if (b >= 0 && sceIoClose(b) < 0 && !r) r = CTE_ECRITURE; free(in); free(out); if (r) sceIoRemove(sortie); return r;
}
static int prendre_fichier(const FichierPack *p) {   /* ce qui voyage (w) est peut-être compressé ; les noms sur la carte sont ceux du fichier final */
	const FichierWeb *fin = &p->f; static FichierWeb voyage; voyage = *fin; if (p->zt) { voyage.taille = p->zt; strcpy(voyage.sha, p->zsha); } const FichierWeb *w = &voyage;
	char part[224], ok[224], obj[224]; chem(part, "objets", fin->sha, ".part"); chem(ok, "objets", fin->sha, ".ok"); lire_ou_livre(obj, "objets", fin->sha, "");
	if (taille_de(ok) == (long)fin->taille || taille_de(obj) == (long)fin->taille) { ct_fait += w->taille; return RES_OK; }
	int r = CTE_CONFIG, faux = 0;
	for (int essai = 0; essai < ESSAIS; essai++) {
		Recu q; memset(&q, 0, sizeof q); q.max = w->taille; mbedtls_sha256_init(&q.sha); mbedtls_sha256_starts_ret(&q.sha, 0);
		long deja = taille_de(part); if (deja > (long)w->taille) { sceIoRemove(part); deja = 0; }
		if (deja > 0) { ct_phase = PH_VERIFIE; int n = sha_fichier(part, &q.sha); ct_phase = PH_TELECHARGE; if (reseau_annuler) { mbedtls_sha256_free(&q.sha); return RES_ANNULE; } if (n != deja) { sceIoRemove(part); mbedtls_sha256_starts_ret(&q.sha, 0); deja = 0; } }
		q.pos = deja > 0 ? deja : 0; u32 avant = ct_fait; ct_fait += q.pos;
		q.f = sceIoOpen(part, PSP_O_WRONLY | PSP_O_CREAT, 0777);
		if (q.f < 0) { mbedtls_sha256_free(&q.sha); ct_fait = avant; return CTE_ECRITURE; }
		sceIoLseek32(q.f, q.pos, PSP_SEEK_SET); q.t0 = sceKernelGetSystemTimeLow(); q.base = ct_fait; r = RES_OK;
		if (q.pos < w->taille) { int s = (serveur_ok + (essai & 1)) % nb_serveurs, st = 0; char u[256]; url_de(u, s, w->url); r = reseau_get(u, q.pos, vers_fichier, &q, &st); ct_statut = st; if (!r) serveur_ok = s; }
		if (sceIoClose(q.f) < 0 && !r) r = CTE_ECRITURE;
		if (r == RES_REFUS) r = q.erreur;
		if (!r && q.pos != w->taille) r = RES_COUPURE;
		if (!r) { u8 h[32]; char x[65]; mbedtls_sha256_finish_ret(&q.sha, h); hexa(h, x); if (strcmp(x, w->sha)) r = CTE_EMPREINTE; }
		mbedtls_sha256_free(&q.sha);
		if (!r && p->zt) {
			char dec[224]; ct_phase = PH_DEBALLE; r = deballer(part, chem(dec, "objets", fin->sha, ".dec"), fin); ct_phase = PH_TELECHARGE;
			if (!r) { sceIoRemove(ok); if (sceIoRename(dec, ok) < 0) return CTE_ECRITURE; sceIoRemove(part); return RES_OK; }
		} else if (!r) { sceIoRemove(ok); return sceIoRename(part, ok) < 0 ? CTE_ECRITURE : RES_OK; }
		ct_fait = avant; ct_vitesse = 0;
		if (r == RES_ANNULE || r == CTE_ECRITURE) return r;
		if (r == CTE_EMPREINTE) { sceIoRemove(part); if (faux++) return r; continue; }   /* fichier faux : jamais gardé ; un seul nouvel essai complet */
		if (!reseau_temporaire(r) && r != RES_HTTP) return r;
		if (essai < ESSAIS - 1) { int p = passer(essai); if (p) return p; if ((p = reseau_ouvrir())) { r = p; if (p == RES_ANNULE) return p; } }
	}
	return r;
}
/* plan d'installation : dépendances d'abord */
static char plan[CT_MAX][32]; static int nb_plan; static Manifeste *man_plan; 
static int manifeste_attente(const char *id, Manifeste *m) { char c[224]; char *t = lire_texte(chem(c, "temp", id, ".json"), TAILLE_JSON); int ok = t && lire_manifeste(t, m) && !strcmp(m->id, id); free(t); return ok; }
static int preparer(const char *id, int min, int prof) {
	int k = contenu_trouver(id); Installe *s = inst_de(id);
	if (prof && s && s->version >= min) { static Manifeste v; if (manifeste_disque(id, s->version, &v) && fichiers_presents(&v)) return RES_OK; }   /* dépendance déjà là et complète */
	for (int i = 0; i < nb_plan; i++) if (!strcmp(plan[i], id)) return RES_OK;
	if (k < 0 || !contenus[k].en_ligne || contenus[k].version < min || prof > 4) { copie(ct_nom_dep, k < 0 ? id : contenus[k].nom[0], 64); return CTE_DEPENDANCE; }
	Contenu *c = &contenus[k];
	if (!c->actif) { if (prof) { copie(ct_nom_dep, c->nom[0], 64); return CTE_DEPENDANCE; } return CTE_RETIRE; }
	if (c->jeu_min > JEU_VERSION) return CTE_INCOMPATIBLE;
	char *t, x[224], h[65]; int r = RES_OK;
	if ((t = lire_texte(chem(x, "temp", id, ".json"), TAILLE_JSON))) { sha_de(t, strlen(t), h); if (strcmp(h, c->manifeste.sha)) { free(t); t = 0; } }   /* déjà reçu lors d'un essai précédent */
	if (!t && (r = prendre_texte(c->manifeste.url, &t, TAILLE_JSON, &c->manifeste))) return r;
	r = lire_manifeste(t, man_plan) && !strcmp(man_plan->id, id) && man_plan->version == c->version ? RES_OK : CTE_MANIFESTE;
	if (!r && man_plan->jeu_min > JEU_VERSION) r = CTE_INCOMPATIBLE;
	if (!r && ecrire(chem(x, "temp", id, ".json"), t, strlen(t))) r = CTE_ECRITURE;
	free(t); if (r) return r;
	Dependance d[CT_DEP]; int nd = man_plan->nb_dep; memcpy(d, man_plan->dep, sizeof d);   /* man_plan est réutilisé par l'appel suivant */
	for (int i = 0; i < nd; i++) if ((r = preparer(d[i].id, d[i].min, prof + 1))) return r;
	if (nb_plan >= CT_MAX) return CTE_MANIFESTE;
	strcpy(plan[nb_plan++], id); return RES_OK;
}
static int installer(const Manifeste *m) {   /* tous les fichiers sont vérifiés : rangement, puis la liste, d'un seul coup */
	char a[224], b[224], n[48];
	for (int i = 0; i < m->nf; i++) {
		const FichierWeb *w = &m->f[i].f; chem(a, "objets", w->sha, ".ok"); chem(b, "objets", w->sha, "");
		if (taille_de(a) == (long)w->taille) { sceIoRemove(b); if (sceIoRename(a, b) < 0) return CTE_ECRITURE; }
		if (taille_de(lire_ou_livre(b, "objets", w->sha, "")) != (long)w->taille) return CTE_ECRITURE;
	}
	snprintf(n, sizeof n, "%s@%d", m->id, m->version); char *t = lire_texte(chem(a, "temp", m->id, ".json"), TAILLE_JSON); if (!t) return CTE_ECRITURE;
	int r = remplacer(chem(b, "manifestes", n, ".json"), t, strlen(t)); free(t); if (r) return CTE_ECRITURE;
	Installe avant[CT_MAX]; int nb_avant = nb_inst; memcpy(avant, inst, sizeof avant);
	Installe *s = inst_de(m->id);
	if (!s) { if (nb_inst >= CT_MAX) return CTE_ECRITURE; s = &inst[nb_inst++]; memset(s, 0, sizeof *s); strcpy(s->id, m->id); }
	if (s->version != m->version) { s->precedent = s->livre ? 0 : s->version; s->version = m->version; s->livre = 0; }
	if (inst_ecrire()) { memcpy(inst, avant, sizeof avant); nb_inst = nb_avant; return CTE_ECRITURE; }
	sceIoRemove(a);   /* le téléchargement n'est plus « en attente » */
	return RES_OK;
}
static int parts_de(const char *id, int effacer) {   /* effacer les fichiers temporaires d'un contenu (et de ses dépendances en attente), sauf ceux qu'un autre téléchargement en attente partage */
	Manifeste *m = malloc(sizeof *m), *o = malloc(sizeof *o); if (!m || !o) { free(m); free(o); return 0; } char c[224];
	if (manifeste_attente(id, m)) {
		sceIoRemove(chem(c, "temp", id, ".json"));
		for (int i = 0; i < m->nf; i++) {
			int partage = 0; for (int k = 0; k < nb_contenus && !partage; k++) if (contenus[k].en_attente && strcmp(contenus[k].id, id) && manifeste_attente(contenus[k].id, o)) for (int q = 0; q < o->nf; q++) partage |= !strcmp(o->f[q].f.sha, m->f[i].f.sha);
			if (!partage) { sceIoRemove(chem(c, "objets", m->f[i].f.sha, ".part")); sceIoRemove(chem(c, "objets", m->f[i].f.sha, ".dec")); sceIoRemove(chem(c, "objets", m->f[i].f.sha, ".ok")); }
		}
		for (int i = 0; i < m->nb_dep; i++) parts_de(m->dep[i].id, effacer);
	} else sceIoRemove(chem(c, "temp", id, ".json"));
	free(m); free(o); return 0;
}
static int commence(const char *id, int prof) {   /* au moins un morceau reçu ? */
	Manifeste *m = malloc(sizeof *m); char f[224]; int oui = 0; if (!m || prof > 4 || !manifeste_attente(id, m)) { free(m); return 0; }
	for (int i = 0; !oui && i < m->nf; i++) oui = taille_de(chem(f, "objets", m->f[i].f.sha, ".part")) > 0 || taille_de(chem(f, "objets", m->f[i].f.sha, ".ok")) > 0;
	for (int i = 0; !oui && i < m->nb_dep; i++) oui = commence(m->dep[i].id, prof + 1);
	free(m); return oui;
}
static int faire_telechargement(const char *id) {
	ct_phase = PH_ANALYSE; ct_fait = ct_total = ct_vitesse = 0; nb_plan = 0;
	int r = preparer(id, 0, 0); if (r) return r;
	u64 besoin = 0, total = 0; u32 plus_gros = 0;   /* le fichier compressé et le fichier final existent un moment ensemble */ char c[224], vus[1][65]; (void)vus;
	static char sha[CT_FICH * 6][65]; int ns = 0;
	for (int p = 0; p < nb_plan; p++) {
		if (!manifeste_attente(plan[p], man_plan)) return CTE_MANIFESTE;
		for (int i = 0; i < man_plan->nf; i++) {
			const FichierWeb *w = &man_plan->f[i].f; u32 v = poids(&man_plan->f[i]); total += v; int vu = 0; for (int q = 0; q < ns; q++) vu |= !strcmp(sha[q], w->sha); if (vu) continue; if (ns < CT_FICH * 6) strcpy(sha[ns++], w->sha);
			if (taille_de(lire_ou_livre(c, "objets", w->sha, "")) == (long)w->taille || taille_de(chem(c, "objets", w->sha, ".ok")) == (long)w->taille) continue;
			long d = taille_de(chem(c, "objets", w->sha, ".part")); if (d < 0 || d > (long)v) d = 0;
			if (man_plan->f[i].zt) { besoin += w->taille; if (v - d > plus_gros) plus_gros = v - d; } else besoin += v - d;
		}
	}
	besoin += plus_gros; u32 libre = contenu_libre_ko();
	if (libre != 0xffffffffu && (besoin + MARGE_LIBRE) / 1024 > libre) { ct_manque = (u32)((besoin + MARGE_LIBRE) / 1024 - libre) * 1024; return CTE_ESPACE; }
	ct_total = (u32)total; ct_phase = PH_TELECHARGE;
	for (int p = 0; p < nb_plan; p++) {
		if (!manifeste_attente(plan[p], man_plan)) return CTE_MANIFESTE;
		for (int i = 0; i < man_plan->nf; i++) if ((r = prendre_fichier(&man_plan->f[i]))) return r;
	}
	ct_phase = PH_INSTALLE;   /* à partir d'ici, plus de réseau : quelques renommages */
	for (int p = 0; p < nb_plan; p++) { if (!manifeste_attente(plan[p], man_plan)) return CTE_MANIFESTE; if ((r = installer(man_plan))) return r; }
	nettoyer(); return RES_OK;
}
static int faire_catalogue(void) {
	ct_phase = PH_CATALOGUE; char *t, c[224]; int r = prendre_texte("catalog.json", &t, TAILLE_JSON, 0); if (r) return r;
	int n = lire_catalogue(t, neufs, neufs_date); if (n < 0) { free(t); return CTE_CATALOGUE; }
	remplacer(chem(c, "", "catalogue", ".json"), t, strlen(t)); free(t);
	n = completer(neufs, n); etat_local(neufs, n); nb_neufs = n; return RES_OK;
}
const char *contenu_image(int k) { static char c[224]; return contenus[k].image_la ? chem(c, "images", contenus[k].image.sha, "") : 0; }
static int image_inutile(const char *nom) { for (int i = 0; i < nb_contenus; i++) if (!strcmp(contenus[i].image.sha, nom)) return 0; return 1; }
static void une_image(void) {   /* temps libre : les vignettes qui manquent, une par une ; un échec attend la prochaine actualisation */
	static char ratee[65]; char c[224], *t;
	for (int i = 0; i < nb_contenus && cmd == CMD_RIEN; i++) { FichierWeb w = contenus[i].image; if (!w.taille || w.taille > 65536 || !strcmp(ratee, w.sha) || contenus[i].image_la) continue;
		if (!prendre_texte(w.url, &t, 65536, &w)) { if (!ecrire(chem(c, "images", w.sha, ""), t, w.taille)) contenus[i].image_la = 1; else strcpy(ratee, w.sha); free(t); } else strcpy(ratee, w.sha); return; }
}
static int boucle(SceSize a, void *p) {
	(void)a; (void)p; int relie = 0;
	for (;;) {
		int q = cmd; if (q == CMD_FIN) break;
		if (q == CMD_RIEN) {
			if (libre_vieux) { libre_vieux = 0; ct_libre = contenu_libre_ko(); }
			else if (images_a_trier && nb_neufs < 0) { images_a_trier = 0; balayer("images", image_inutile); }
			else if (relie && nb_neufs < 0) une_image();
			sceKernelDelayThread(50000); continue;
		}
		if (!relie) { ct_muet = 1; sceKernelDelayThread(250000); }   /* l'écran de chargement est affiché et la musique éteinte avant ce qui peut figer le téléphone */
		cmd = CMD_RIEN; ct_erreur = 0; ct_statut = 0; effacer_apres = 0; int r = RES_OK;
		if (!nb_serveurs) r = CTE_CONFIG; else if (!dossiers()) r = CTE_ECRITURE;
		else if (q != CMD_TELECHARGER || !tout_recu(cmd_id, 0, contenus, nb_contenus)) { ct_phase = PH_CONNEXION; r = reseau_ouvrir(); relie = !r; }
		if (!r) r = q == CMD_CATALOGUE ? faire_catalogue() : faire_telechargement(cmd_id);
		if (q == CMD_TELECHARGER && r && ((r == RES_ANNULE && effacer_apres) || !commence(cmd_id, 0))) parts_de(cmd_id, 1);   /* rien reçu : le contenu redevient simplement « disponible » */
		if (q == CMD_TELECHARGER) etat_local(contenus, nb_contenus);   /* entiers seulement : lisible par le menu à tout moment */
		ct_erreur = r == RES_ANNULE ? 0 : r; ct_phase = r == RES_ANNULE ? PH_ANNULE : r ? PH_ECHEC : q == CMD_CATALOGUE ? PH_REPOS : PH_FINI; ct_vitesse = 0; if (q == CMD_CATALOGUE) ct_hors = ct_erreur; else if (relie) ct_hors = 0;
		libre_vieux = 1; ct_muet = 0; reseau_annuler = 0; occupe = 0;
	}
	ct_muet = 0; reseau_fermer(); sceKernelExitDeleteThread(0); return 0;
}
void contenu_ouvrir(void) {
	if (fil >= 0 || !contenus) return;
	neufs = calloc(CT_MAX, sizeof(Contenu)); man_plan = malloc(sizeof(Manifeste)); if (!neufs || !man_plan) { free(neufs); free(man_plan); neufs = 0; man_plan = 0; return; }
	nb_neufs = -1; cmd = CMD_RIEN; occupe = 0; reseau_annuler = 0; ct_phase = PH_REPOS; ct_erreur = ct_hors = 0;
	fil = sceKernelCreateThread("telechargement", boucle, 0x30, 0x20000, THREAD_ATTR_USER, 0);   /* moins prioritaire que le jeu : l'affichage reste fluide */
	if (fil >= 0) sceKernelStartThread(fil, 0, 0);
}
void contenu_fermer(void) {
	if (fil < 0) return;
	reseau_annuler = 1; cmd = CMD_FIN; sceKernelWaitThreadEnd(fil, 0); fil = -1; reseau_annuler = 0; occupe = 0;
	contenu_maj(); free(neufs); free(man_plan); neufs = 0; man_plan = 0; ct_phase = PH_REPOS;
}
void contenu_maj(void) {
	if (nb_neufs < 0 || !neufs) return;
	memcpy(contenus, neufs, CT_MAX * sizeof(Contenu)); nb_contenus = nb_neufs; strcpy(contenu_date, neufs_date); images_a_trier = 1; nb_neufs = -1;
}
int contenu_occupe(void) { return occupe; }
static void demander(int c) { if (fil < 0 || occupe) return; reseau_annuler = 0; occupe = 1; ct_phase = PH_CONNEXION; ct_fait = ct_total = ct_vitesse = 0; cmd = c; }
void contenu_actualiser(void) { demander(CMD_CATALOGUE); }
void contenu_telecharger(int k) { if (occupe) return; strcpy(cmd_id, contenus[k].id); demander(CMD_TELECHARGER); }
void contenu_arreter(int effacer) { if (!occupe) return; effacer_apres = effacer; reseau_annuler = 1; }
void contenu_oublier(int k) { if (occupe) return; parts_de(contenus[k].id, 1); etat_local(contenus, nb_contenus); }

/* ------------------------------------------------------------------ état et gestion */
static u32 reste_de(int k, int min, int prof) {
	if (k < 0 || prof > 4) return 0; Contenu *c = &contenus[k]; if (prof && c->installe && c->installe >= min) return 0;
	u32 t = c->taille - (c->recu < c->taille ? c->recu : c->taille); for (int i = 0; i < c->nb_dep; i++) t += reste_de(contenu_trouver(c->dep[i].id), c->dep[i].min, prof + 1); return t;
}
u32 contenu_reste(int k) { return reste_de(k, 0, 0); }
int contenu_statut(int k, int terminees, int (*finie)(const char *id)) {
	Contenu *c = &contenus[k];
	if (occupe && !strcmp(cmd_id, c->id) && ct_phase >= PH_ANALYSE && ct_phase <= PH_INSTALLE) return ct_phase == PH_INSTALLE ? ST_INSTALLATION : ST_EN_COURS;
	if (c->abime) return ST_ABIME;
	int ferme = c->acces == CT_PROGRESSION && ((c->cond_missions > 0 && c->cond_missions <= 13 && (terminees & ((1 << c->cond_missions) - 1)) != (1 << c->cond_missions) - 1) || (c->cond_fin[0] && !(finie && finie(c->cond_fin))));
	if (c->livre && ferme) return ST_VERROUILLE;   /* fournie avec le jeu, mais la suite de l'histoire se mérite */
	if (c->installe && c->installe >= c->version) return ST_INSTALLE;
	if (!c->actif) return c->installe ? ST_INSTALLE : ST_RETIRE;
	if (c->jeu_min > JEU_VERSION) return c->installe ? ST_INSTALLE : ST_INCOMPATIBLE;
	if (c->en_attente) return c->en_attente == 2 ? ST_TELECHARGE : ST_INTERROMPU;

	if (c->dans_jeu == 2 || (c->installe && !(c->dans_jeu && fournie(c->id) >= c->version))) return ST_MISE_A_JOUR;
	if (c->dans_jeu) return ST_INSTALLE;
	if (ferme) return ST_VERROUILLE;
	return ST_DISPONIBLE;
}
int contenu_desinstaller(int k) {
	static Manifeste m; Contenu *c = &contenus[k]; if (occupe) return CTE_ECRITURE;
	for (int i = 0; i < nb_inst; i++) if (strcmp(inst[i].id, c->id) && manifeste_disque(inst[i].id, inst[i].version, &m)) for (int d = 0; d < m.nb_dep; d++) if (!strcmp(m.dep[d].id, c->id)) { copie(ct_nom_dep, m.nom[0], 64); return CTE_UTILISE; }
	Installe *s = inst_de(c->id); if (!s) return 0; if (s->livre) return CTE_UTILISE;
	Installe garde = *s; int n = s - inst; memmove(s, s + 1, (nb_inst - n - 1) * sizeof *s); nb_inst--;
	if (inst_ecrire()) { memmove(&inst[n + 1], &inst[n], (nb_inst - n) * sizeof *s); inst[n] = garde; nb_inst++; return CTE_ECRITURE; }
	nettoyer(); etat_local(contenus, nb_contenus); c->abime = 0; return 0;
}
int contenu_retour(int k) {
	static Manifeste m; Installe *s = occupe ? 0 : inst_de(contenus[k].id); if (!s || !s->precedent) return CTE_ECRITURE;
	if (!manifeste_disque(s->id, s->precedent, &m) || !fichiers_presents(&m)) return CTE_EMPREINTE;
	int v = s->version; s->version = s->precedent; s->precedent = v; if (inst_ecrire()) { s->precedent = s->version; s->version = v; return CTE_ECRITURE; }
	etat_local(contenus, nb_contenus); return 0;
}
int contenu_activer(int k, int oui) {
	Installe *s = occupe ? 0 : inst_de(contenus[k].id); if (!s) return CTE_ECRITURE;
	int a = s->active; s->active = oui; if (inst_ecrire()) { s->active = a; return CTE_ECRITURE; } etat_local(contenus, nb_contenus); return 0;
}
int contenu_verifier(int k) {   /* relecture complète : un fichier faux est supprimé, « Réparer » ne reprendra que lui */
	static Manifeste m; if (occupe) return CTE_ECRITURE; if (!contenu_manifeste(k, &m)) { contenus[k].abime = 1; return CTE_EMPREINTE; }
	int mauvais = 0; char c[224], x[65];
	for (int i = 0; i < m.nf; i++) { mbedtls_sha256_context s; u8 h[32]; mbedtls_sha256_init(&s); mbedtls_sha256_starts_ret(&s, 0); int n = sha_fichier(lire_ou_livre(c, "objets", m.f[i].f.sha, ""), &s); mbedtls_sha256_finish_ret(&s, h); mbedtls_sha256_free(&s); hexa(h, x); if (n != (int)m.f[i].f.taille || strcmp(x, m.f[i].f.sha)) { sceIoRemove(c); mauvais++; contenu_modifie = 1; } }
	contenus[k].abime = mauvais > 0; return mauvais ? CTE_EMPREINTE : 0;
}
