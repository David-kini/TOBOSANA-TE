/* Salle de jeu en ligne : voir salle.h. Tout ce qui arrive du réseau est contrôlé avant d'être utilisé. */
#include <math.h>
#include <string.h>
#include "salle.h"

enum { M_QUESTION = 1, M_ANNONCE, M_ENTRER, M_ACCEPTE, M_REFUS, M_ETAT, M_MONDE, M_NOMS, M_PARTIR };
#define DEUX_PI 6.2831853f
#define LIMITE 160.0f          /* demi-côté des cartes, en mètres */
#define ETAT_OCTETS 9

/* ---- écriture et lecture des messages (petit-boutien, 4 octets d'en-tête : M K version type) */
typedef struct { uint8_t *b; int n; } Ecr;
typedef struct { const uint8_t *b; int n, i, faux; } Lec;
static void e8(Ecr *w, uint32_t v) { if (w->n < SALLE_PAQUET) w->b[w->n++] = v & 255; }
static void e16(Ecr *w, uint32_t v) { e8(w, v); e8(w, v >> 8); }
static void e32(Ecr *w, uint32_t v) { e16(w, v); e16(w, v >> 16); }
static uint32_t l8(Lec *r) { if (r->i >= r->n) { r->faux = 1; return 0; } return r->b[r->i++]; }
static uint32_t l16(Lec *r) { uint32_t a = l8(r); return a | l8(r) << 8; }
static uint32_t l32(Lec *r) { uint32_t a = l16(r); return a | l16(r) << 16; }
static Ecr debut(uint8_t *b, int type) { Ecr w = {b, 0}; e8(&w, 'M'); e8(&w, 'K'); e8(&w, SALLE_VERSION); e8(&w, type); return w; }
static int entete(Lec *r, const uint8_t *b, int n, int *version) {   /* renvoie le type, 0 si ce n'est pas un message du jeu */
	*r = (Lec){b, n, 0, 0}; if (n < 4 || n > SALLE_PAQUET || b[0] != 'M' || b[1] != 'K') return 0;
	*version = b[2]; r->i = 4; return b[3];
}
static void e_nom(Ecr *w, const char *s) { int fini = 0; for (int i = 0; i < SALLE_NOM - 1; i++) { if (!s[i]) fini = 1; e8(w, fini ? 0 : (uint8_t)s[i]); } }
static void l_nom(Lec *r, char *s) {   /* seulement des caractères affichables */
	int k = 0; for (int i = 0; i < SALLE_NOM - 1; i++) { int c = l8(r); if (c >= 32 && c < 127) s[k++] = c; }
	while (k > 0 && s[k - 1] == ' ') k--;
	s[k] = 0; if (!k) strcpy(s, "Joueur");
}
static float borne(float v, float a, float b) { return v >= a && v <= b ? v : v > b ? b : a; }   /* NaN donne a */
static void e_etat(Ecr *w, const Etat *e) {
	float a = fmodf(e->a, DEUX_PI); if (!(a >= 0)) a += DEUX_PI;
	if (!(a >= 0 && a <= DEUX_PI)) a = 0;
	e16(w, (uint16_t)(int16_t)(borne(e->x, -LIMITE, LIMITE) * 200)); e16(w, (uint16_t)(int16_t)(borne(e->z, -LIMITE, LIMITE) * 200));
	e16(w, (uint32_t)(a / DEUX_PI * 65535)); e8(w, (uint8_t)(int8_t)(borne(e->regard, -1.2f, 1.2f) * 100)); e8(w, (uint32_t)(borne(e->vit, 0, 12) * 20));
	e8(w, (e->anim & 3) | (e->accroupi ? 4 : 0) | (e->pret ? 8 : 0));
}
static void l_etat(Lec *r, Etat *e) {
	e->x = borne((int16_t)l16(r) / 200.0f, -LIMITE, LIMITE); e->z = borne((int16_t)l16(r) / 200.0f, -LIMITE, LIMITE);
	e->a = l16(r) * DEUX_PI / 65535; e->regard = (int8_t)l8(r) / 100.0f; e->vit = l8(r) / 20.0f;
	uint32_t d = l8(r); e->anim = (d & 3) > ANIM_COURSE ? ANIM_ARRET : d & 3; e->accroupi = d >> 2 & 1; e->pret = d >> 3 & 1;
}
static int meme(Adr a, Adr b) { return a.ip == b.ip && a.port == b.port; }

/* ------------------------------------------------------------------ la salle */
void salle_creer(Salle *s, uint32_t id, int max) { memset(s, 0, sizeof *s); s->id = id; s->max = max < 2 ? 2 : max > SALLE_MAX ? SALLE_MAX : max; }
int salle_nombre(const Salle *s) { int n = 0; for (int i = 0; i < SALLE_MAX; i++) n += s->j[i].actif; return n; }
int salle_question(uint8_t *b) { Ecr w = debut(b, M_QUESTION); return w.n; }
int salle_annonce(const Salle *s, uint8_t *b) {
	Ecr w = debut(b, M_ANNONCE); e32(&w, s->id); e8(&w, salle_nombre(s)); e8(&w, s->max); e_nom(&w, s->j[0].nom); return w.n;
}
int annonce_lire(const uint8_t *b, int n, Annonce *a) {
	Lec r; int v, t = entete(&r, b, n, &v); if (t != M_ANNONCE) return 0;
	a->version = v; a->id = l32(&r); a->nb = l8(&r); a->max = l8(&r); l_nom(&r, a->nom); return !r.faux;
}
static void envoyer_noms(const Salle *s, Adr a, Envoi f, void *ctx) {
	uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_NOMS); e32(&w, s->id); e8(&w, salle_nombre(s));
	for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif) { e8(&w, i); e_nom(&w, s->j[i].nom); }
	f(ctx, a, b, w.n);
}
static void refuser(const Salle *s, Adr a, int raison, Envoi f, void *ctx) { uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_REFUS); e32(&w, s->id); e8(&w, raison); f(ctx, a, b, w.n); }
static void nom_unique(Salle *s, int k) {   /* deux joueurs du même nom : « Nom 2 » */
	char base[SALLE_NOM]; strcpy(base, s->j[k].nom); if (strlen(base) > SALLE_NOM - 3) base[SALLE_NOM - 3] = 0;
	for (int essai = 2; essai <= SALLE_MAX; essai++) {
		int pris = 0; for (int i = 0; i < SALLE_MAX; i++) if (i != k && s->j[i].actif && !strcmp(s->j[i].nom, s->j[k].nom)) pris = 1;
		if (!pris) return;
		int n = strlen(base); memcpy(s->j[k].nom, base, n); s->j[k].nom[n] = ' '; s->j[k].nom[n + 1] = '0' + essai; s->j[k].nom[n + 2] = 0;
	}
}
void salle_paquet(Salle *s, Adr de, const uint8_t *b, int n, uint32_t ms, Envoi f, void *ctx) {
	Lec r; int v, t = entete(&r, b, n, &v); if (!t) return;
	if (t == M_QUESTION) { uint8_t o[SALLE_PAQUET]; f(ctx, de, o, salle_annonce(s, o)); return; }
	uint32_t id = l32(&r), cle = l32(&r); if (r.faux || id != s->id) return;
	int k = -1; for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif && s->j[i].cle == cle && meme(s->j[i].adr, de)) k = i;
	if (t == M_ENTRER) {
		char nom[SALLE_NOM]; if (v != SALLE_VERSION) { refuser(s, de, FIN_VERSION, f, ctx); return; }
		l_nom(&r, nom); if (r.faux) return;
		if (k < 0) {
			for (int i = 0; i < s->max && k < 0; i++) if (!s->j[i].actif && (i > 0) == (de.ip != 0)) k = i;   /* la place 0 est celle du créateur */
			if (k < 0) { refuser(s, de, FIN_PLEINE, f, ctx); return; }
			Joueur *j = &s->j[k]; memset(j, 0, sizeof *j); j->actif = 1; j->adr = de; j->cle = cle; strcpy(j->nom, nom); nom_unique(s, k);
		}
		s->j[k].vu = ms;
		uint8_t o[SALLE_PAQUET]; Ecr w = debut(o, M_ACCEPTE); e32(&w, s->id); e32(&w, cle); e8(&w, k); f(ctx, de, o, w.n);
		for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif) envoyer_noms(s, s->j[i].adr, f, ctx);
		return;
	}
	if (k < 0 || v != SALLE_VERSION) return;
	Joueur *j = &s->j[k];
	if (t == M_PARTIR) { j->actif = 0; for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif) envoyer_noms(s, s->j[i].adr, f, ctx); }
	else if (t == M_ETAT) {
		uint16_t seq = l16(&r), h = l16(&r); Etat e; l_etat(&r, &e); if (r.faux) return;
		j->vu = ms; if (j->etat_ms && (int16_t)(seq - j->seq) <= 0) return;   /* arrivé en retard ou en double */
		j->seq = seq; j->t = h; j->e = e; j->etat_ms = ms ? ms : 1;
	}
}
/* âge d'une heure notée ; un message peut avoir été noté une milliseconde APRÈS le « maintenant » de l'appelant : âge 0, surtout pas 49 jours */
static uint32_t age(uint32_t ms, uint32_t t) { return (int32_t)(ms - t) < 0 ? 0 : ms - t; }
void salle_tic(Salle *s, uint32_t ms, Envoi f, void *ctx) {
	if (s->tic && ms - s->tic < SALLE_PERIODE) return;
	s->tic = s->tic && ms - s->tic < 2 * SALLE_PERIODE ? s->tic + SALLE_PERIODE : ms ? ms : 1; s->seq++;
	int parti = 0;
	for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif && age(ms, s->j[i].vu) > SALLE_SILENCE) { s->j[i].actif = 0; parti = 1; }
	for (int d = 0; d < SALLE_MAX; d++) {
		Joueur *q = &s->j[d]; if (!q->actif) continue;
		uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_MONDE); int garde = age(ms, q->etat_ms) > 255 ? 255 : (int)age(ms, q->etat_ms), n = 0;
		e32(&w, s->id); e32(&w, ms); e16(&w, s->seq); e8(&w, q->etat_ms != 0); e16(&w, q->t); e8(&w, garde);
		int pn = w.n; e8(&w, 0);
		for (int i = 0; i < SALLE_MAX; i++) {
			Joueur *j = &s->j[i]; if (i == d || !j->actif || !j->etat_ms) continue;
			e8(&w, i); e8(&w, age(ms, j->etat_ms) > 255 ? 255 : age(ms, j->etat_ms)); e_etat(&w, &j->e); n++;
		}
		b[pn] = n; f(ctx, q->adr, b, w.n);
		if (parti || s->seq % 20 == d) envoyer_noms(s, q->adr, f, ctx);   /* répété chaque seconde : un message perdu se rattrape */
	}
}
void salle_fermer(Salle *s, Envoi f, void *ctx) {
	uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_REFUS); e32(&w, s->id); e8(&w, FIN_FERMEE);
	for (int e = 0; e < 3; e++) for (int i = 0; i < SALLE_MAX; i++) if (s->j[i].actif) f(ctx, s->j[i].adr, b, w.n);   /* trois fois : le Wi-Fi peut en perdre */
}

/* ------------------------------------------------------------------ un joueur dans la salle */
void client_entrer(Client *c, Adr serveur, uint32_t salle, uint32_t cle, const char *nom, uint32_t ms) {
	memset(c, 0, sizeof *c); c->phase = CL_DEMANDE; c->serveur = serveur; c->salle = salle; c->cle = cle; c->vu = ms; c->prochain = ms; c->ping = -1;
	strncpy(c->nom, nom, SALLE_NOM - 1);
}
static void finir(Client *c, int raison) { c->phase = CL_FINI; c->fin = raison; }
void client_paquet(Client *c, Adr de, const uint8_t *b, int n, uint32_t ms) {
	if ((c->phase != CL_DEMANDE && c->phase != CL_DEDANS) || !meme(de, c->serveur)) return;
	Lec r; int v, t = entete(&r, b, n, &v); if (!t || l32(&r) != c->salle || r.faux) return;
	if (t == M_REFUS) { int q = l8(&r); if (!r.faux) finir(c, q >= FIN_PLEINE && q <= FIN_FERMEE ? q : FIN_FERMEE); return; }
	if (v != SALLE_VERSION) return;
	if (t == M_ACCEPTE) {
		uint32_t cle = l32(&r); int k = l8(&r); if (r.faux || cle != c->cle || k >= SALLE_MAX) return;
		c->moi = k; c->vu = ms; if (c->phase == CL_DEMANDE) { c->phase = CL_DEDANS; c->prochain = ms; }
		return;
	}
	if (c->phase != CL_DEDANS) return;
	if (t == M_NOMS) {
		int nb = l8(&r); char nom[SALLE_MAX][SALLE_NOM]; int la[SALLE_MAX] = {0};
		for (int i = 0; i < nb; i++) { uint32_t k = l8(&r); if (k >= SALLE_MAX) return; l_nom(&r, nom[k]); la[k] = 1; }
		if (r.faux) return;
		c->vu = ms;
		for (int k = 0; k < SALLE_MAX; k++) { Autre *o = &c->j[k]; if (la[k]) { if (!o->actif) o->n = 0; strcpy(o->nom, nom[k]); } o->actif = la[k]; }
	} else if (t == M_MONDE) {
		uint32_t heure = l32(&r); uint16_t seq = l16(&r); int echo = l8(&r); uint16_t h = l16(&r); int garde = l8(&r), nb = l8(&r); if (r.faux) return;
		c->vu = ms;
		if (c->a_seq) { int16_t d = seq - c->seq_recu; if (d <= 0) return; c->perdus += d - 1; }
		c->a_seq = 1; c->seq_recu = seq; c->recus++;
		if (c->recus + c->perdus >= 400) { c->recus /= 2; c->perdus /= 2; }   /* les 10 à 20 dernières secondes */
		if (echo && garde < 255) { float p = (float)(uint16_t)((uint16_t)ms - h) - garde; if (p >= 0 && p < 20000) c->ping = c->ping < 0 ? p : c->ping + (p - c->ping) * 0.1f; }
		uint32_t dec = heure - ms; int32_t plus = (int32_t)(dec - c->decalage);   /* le message arrivé le plus vite donne la meilleure heure ; on se laisse corriger lentement (1 ms par message) */
		if (!c->decale || plus > 0 || plus < -1000) { c->decalage = dec; c->decale = 1; } else if (plus < 0) c->decalage--;
		for (int i = 0; i < nb; i++) {
			uint32_t k = l8(&r), vieux = l8(&r); Etat e; l_etat(&r, &e); if (r.faux || k >= SALLE_MAX) return;
			Autre *o = &c->j[k]; uint32_t q = heure - vieux; if (vieux == 255 || !o->actif) continue;
			if (o->n && (int32_t)(q - o->h[o->n - 1].t) <= 0) continue;   /* déjà connu */
			if (o->n == SALLE_HISTO) { memmove(o->h, o->h + 1, sizeof(Instant) * (SALLE_HISTO - 1)); o->n--; }
			o->h[o->n++] = (Instant){q, e};
		}
	}
}
void client_tic(Client *c, uint32_t ms, Envoi f, void *ctx) {
	if (c->phase != CL_DEMANDE && c->phase != CL_DEDANS) return;
	if (ms - c->vu > SALLE_SILENCE && (int32_t)(ms - c->vu) > 0) { finir(c, c->phase == CL_DEMANDE ? FIN_SANS_REPONSE : FIN_PERDUE); return; }
	if ((int32_t)(ms - c->prochain) < 0) return;
	uint8_t b[SALLE_PAQUET]; Ecr w;
	if (c->phase == CL_DEMANDE) { w = debut(b, M_ENTRER); e32(&w, c->salle); e32(&w, c->cle); e_nom(&w, c->nom); c->prochain = ms + 400; }
	else {
		w = debut(b, M_ETAT); e32(&w, c->salle); e32(&w, c->cle); e16(&w, ++c->seq); e16(&w, ms); e_etat(&w, &c->e);
		c->prochain = (int32_t)(ms - c->prochain) > SALLE_PERIODE ? ms + SALLE_PERIODE : c->prochain + SALLE_PERIODE;
	}
	f(ctx, c->serveur, b, w.n);
}
void client_partir(Client *c, Envoi f, void *ctx) {
	if (c->phase == CL_DEDANS || c->phase == CL_DEMANDE) { uint8_t b[SALLE_PAQUET]; Ecr w = debut(b, M_PARTIR); e32(&w, c->salle); e32(&w, c->cle); for (int i = 0; i < 3; i++) f(ctx, c->serveur, b, w.n); }
	c->phase = CL_REPOS;
}
static float vers(float a, float b, float k) { float d = fmodf(b - a + 3 * DEUX_PI / 2, DEUX_PI) - DEUX_PI / 2; return a + d * k; }
int client_lire(const Client *c, int k, uint32_t ms, Etat *e) {
	const Autre *o = &c->j[k]; if (c->phase != CL_DEDANS || k == c->moi || !o->actif || !o->n) return 0;
	uint32_t t = ms + c->decalage - SALLE_RETARD; const Instant *h = o->h; int n = o->n;
	if (n == 1 || (int32_t)(t - h[0].t) <= 0) { *e = h[0].e; return e->pret; }
	int i = 0; while (i < n - 2 && (int32_t)(t - h[i + 1].t) > 0) i++;
	uint32_t ecart = h[i + 1].t - h[i].t; float u = ecart ? (float)(int32_t)(t - h[i].t) / ecart : 1;
	const Etat *a = &h[i].e, *b = &h[i + 1].e;
	float max = 1 + (ecart ? 150.0f / ecart : 0); if (u > max) u = max;   /* message en retard : il continue tout droit 0,15 s au plus, puis s'arrête */
	*e = *b; float dx = b->x - a->x, dz = b->z - a->z; if (dx * dx + dz * dz > 25) return e->pret;   /* apparu ailleurs : pas de glissade */
	e->x = a->x + dx * u; e->z = a->z + dz * u; float ur = u > 1 ? 1 : u; e->a = vers(a->a, b->a, ur); e->regard = a->regard + (b->regard - a->regard) * ur;
	return e->pret;
}
