/* mission_dl.c (inclus dans kivunda2012.c, avant l'aiguillage) : missions téléchargées.
   Une mission téléchargée est un texte (mission.dat) lu ligne par ligne : aucune instruction exécutable, seulement des valeurs contrôlées.
   Elle se joue avec le moteur de scénario existant (points de contrôle, habitants protégés, objectifs, sous-titres) dans la case M_DL ;
   la campagne est mise de côté pendant ce temps et la progression de la mission a son propre fichier (SAVEDATA/MAKILA00000/DL_xxxxxxxx.BIN).
   Format : PSP/contenus/LISEZMOI.md. */
#define DL_ETAPES 12
#define DL_APPARITIONS 40
#define DL_CIVILS 14
#define DL_ALLIES 6
#define DL_REPLIQUES 48
#define DL_NOMS 6
#define DL_HORS_HISTOIRE 100   /* « ordre » à partir duquel une mission n'est pas la suite de l'histoire (pas de numéro affiché) */
enum { DE_ELIMINER, DE_ATTEINDRE, DE_TENIR, DE_ESCORTER };
typedef struct { int type, obj, dit0, ndit, app0, napp; float x, z, r, t; } DlEtape;
typedef struct { float t, x, z; u8 n, alerte, mach; } DlApparition;
typedef struct { float x, z; u8 modele, suit, depuis, nom; } DlCivil;   /* suit : 0 caché sur place, 1 rejoint Patrick à l'étape « depuis », 2 reste debout sur place */
typedef struct { float x, z; u8 suit, nom; } DlAllie;
static struct {
	int ne, na, nc, nf, nr, nn; DlEtape e[DL_ETAPES]; DlApparition a[DL_APPARITIONS]; DlCivil c[DL_CIVILS]; DlAllie f[DL_ALLIES];
	char rep[DL_REPLIQUES][2][112]; u8 rep_nom[DL_REPLIQUES];   /* répliques et objectifs, français puis lingala */
	float x, z, cap; int balles, reserve, grenades, perdus_max, climat;
	char lieu[64], titre[2][64], fin[2][64], carte_nom[48], feux_nom[48];
} dl;
static char dl_id[32], dl_carte[224], dl_feux[224], dl_voix[DL_REPLIQUES][2][72]; static int dl_num, dl_version, dl_ligne_err;
static u8 dl_apparu[DL_APPARITIONS]; static Perso *dl_civ[DL_CIVILS];
static u8 dl_finies[CT_MAX], dl_reprises[CT_MAX]; static char dl_ids[CT_MAX][32]; static int dl_nids;

/* ---- lecture de mission.dat */
static int dl_borne(float v, float a, float b) { return v >= a && v <= b; }
static int dl_deux(const char *s, char (*d)[64], int max) {   /* « français | lingala » ; sans lingala, le français sert */
	const char *b = strchr(s, '|'); int n = b ? (int)(b - s) : (int)strlen(s); while (n > 0 && s[n - 1] == ' ') n--;
	if (n < 1 || n >= max) return 0;
	char *f = (char *)d, *l = f + max; memcpy(f, s, n); f[n] = 0;
	if (b) { b++; while (*b == ' ') b++; } if (!b || !*b) { strcpy(l, f); return 1; }
	if ((int)strlen(b) >= max) return 0; strcpy(l, b); return 1;
}
static int dl_nom(const char *s) {   /* nom affiché : ceux du jeu, sinon ajouté à la suite */
	for (int i = 1; i < K12_NOMS + dl.nn; i++) if (!strcmp(k12_noms[i], s)) return i;
	if (!*s || dl.nn >= DL_NOMS || strlen(s) >= 24) return 0;
	static char noms[DL_NOMS][24]; strcpy(noms[dl.nn], s); k12_noms[K12_NOMS + dl.nn] = noms[dl.nn]; return K12_NOMS + dl.nn++;
}
static int dl_replique(const char *s, int nom) { if (dl.nr >= DL_REPLIQUES || !dl_deux(s, (char (*)[64])dl.rep[dl.nr], 112)) return -1; dl.rep_nom[dl.nr] = nom; return dl.nr++; }
static int dl_ligne(char *l) {   /* 1 si la ligne est correcte */
	static const char *const mods[] = {"homme", "femme", "garcon", "vendeuse", "fillette"};
	char k[16], m[16], n[32] = ""; int q = 0; float x, z, r, t; int v; if (sscanf(l, "%15s %n", k, &q) != 1) return 1; const char *s = l + q; DlEtape *e = dl.ne ? &dl.e[dl.ne - 1] : 0;
	#define ICI(x, z) (dl_borne(x, -160, 160) && dl_borne(z, -160, 160))
	if (!strcmp(k, "carte")) return sscanf(s, "%47s", dl.carte_nom) == 1;
	if (!strcmp(k, "feux")) return sscanf(s, "%47s", dl.feux_nom) == 1;
	if (!strcmp(k, "climat")) return (dl.climat = climat_nomme(s)) >= 0;
	if (!strcmp(k, "lieu")) { if (strlen(s) >= 64) return 0; strcpy(dl.lieu, s); return 1; }
	if (!strcmp(k, "titre")) return dl_deux(s, dl.titre, 64);
	if (!strcmp(k, "fin")) return dl_deux(s, dl.fin, 64);
	if (!strcmp(k, "depart")) return sscanf(s, "%f %f %f", &dl.x, &dl.z, &dl.cap) == 3 && ICI(dl.x, dl.z) && dl_borne(dl.cap, -7, 7);
	if (!strcmp(k, "arme")) return sscanf(s, "%d %d %d", &dl.balles, &dl.reserve, &dl.grenades) == 3 && dl.balles >= 0 && dl.balles <= 30 && dl.reserve >= 0 && dl.reserve <= 300 && dl.grenades >= 0 && dl.grenades <= 6;
	if (!strcmp(k, "perdus_max")) return sscanf(s, "%d", &dl.perdus_max) == 1 && dl.perdus_max >= 1 && dl.perdus_max <= DL_CIVILS;
	if (!strcmp(k, "civil")) {   /* civil MODELE x z abri|debout|suivre[N] [Nom] */
		char ro[16]; if (dl.nc >= DL_CIVILS || sscanf(s, "%15s %f %f %15s %31[^\n]", m, &x, &z, ro, n) < 4 || !ICI(x, z)) return 0;
		DlCivil *c = &dl.c[dl.nc]; for (v = 0; v < 5 && strcmp(m, mods[v]); v++) {} if (v == 5) return 0;
		*c = (DlCivil){x, z, v, 0, 0, 0}; if (!strncmp(ro, "suivre", 6)) { c->suit = 1; v = atoi(ro + 6); if (v < 0 || v > DL_ETAPES) return 0; c->depuis = v ? v - 1 : 0; } else if (!strcmp(ro, "debout")) c->suit = 2; else if (strcmp(ro, "abri")) return 0;
		if (*n && !(c->nom = dl_nom(n))) return 0; dl.nc++; return 1;
	}
	if (!strcmp(k, "allie")) {   /* allie x z suivre|garde [Nom] */
		if (dl.nf >= DL_ALLIES || sscanf(s, "%f %f %15s %31[^\n]", &x, &z, m, n) < 3 || !ICI(x, z)) return 0;
		dl.f[dl.nf] = (DlAllie){x, z, !strcmp(m, "suivre"), 0}; if (*n && !(dl.f[dl.nf].nom = dl_nom(n))) return 0; dl.nf++; return 1;
	}
	if (!strcmp(k, "etape")) {
		if (dl.ne >= DL_ETAPES || sscanf(s, "%15s %n", m, &q) != 1) return 0; s += q; e = &dl.e[dl.ne]; memset(e, 0, sizeof *e); e->obj = -1; e->dit0 = -1; e->app0 = dl.na;
		if (!strcmp(m, "eliminer")) e->type = DE_ELIMINER;
		else if (!strcmp(m, "tenir")) { e->type = DE_TENIR; if (sscanf(s, "%f", &e->t) != 1 || !dl_borne(e->t, 5, 600)) return 0; }
		else if (!strcmp(m, "atteindre") || !strcmp(m, "escorter")) { e->type = m[0] == 'a' ? DE_ATTEINDRE : DE_ESCORTER; if (sscanf(s, "%f %f %f", &e->x, &e->z, &e->r) != 3 || !ICI(e->x, e->z) || !dl_borne(e->r, 2, 30)) return 0; }
		else return 0;
		dl.ne++; return 1;
	}
	if (!e) return 0;   /* tout ce qui suit appartient à une étape */
	if (!strcmp(k, "objectif")) return (e->obj = dl_replique(s, 0)) >= 0;
	if (!strcmp(k, "dit")) {   /* dit Nom : français | lingala */
		const char *d = strstr(s, " : "); if (!d || d - s > 30 || e->ndit >= 6) return 0; memcpy(n, s, d - s); n[d - s] = 0; v = dl_nom(n); if (!v && strcmp(n, "Patrick")) return 0;
		v = dl_replique(d + 3, v ? v : 255); if (v < 0 || (e->ndit && v != e->dit0 + e->ndit)) return 0; if (!e->ndit) e->dit0 = v; e->ndit++; return 1;
	}
	if (!strcmp(k, "m23")) {   /* m23 x z [alerte] [machette] */
		if (dl.na >= DL_APPARITIONS || sscanf(s, "%f %f %31[^\n]", &x, &z, n) < 2 || !ICI(x, z)) return 0;
		dl.a[dl.na++] = (DlApparition){0, x, z, 1, strstr(n, "alerte") != 0, strstr(n, "machette") != 0}; e->napp++; return 1;
	}
	if (!strcmp(k, "vague")) {   /* vague SECONDES NOMBRE x z */
		if (dl.na >= DL_APPARITIONS || sscanf(s, "%f %d %f %f", &t, &v, &x, &z) != 4 || !ICI(x, z) || !dl_borne(t, 0, 600) || v < 1 || v > 8) return 0;
		dl.a[dl.na++] = (DlApparition){t, x, z, v, 1, 0}; e->napp++; return 1;
	}
	(void)r; return 0;   /* mot inconnu : la mission est refusée plutôt que jouée à moitié */
	#undef ICI
}
static int dl_lire(const char *chemin) {
	FILE *f = fopen(chemin, "rb"); if (!f) return 0;
	char l[300]; int ok = 0; memset(&dl, 0, sizeof dl); dl.balles = 30; dl.reserve = 150; dl.grenades = 3; dl.perdus_max = 3; dl_ligne_err = 0;
	while (fgets(l, sizeof l, f)) {
		dl_ligne_err++; int n = strlen(l); while (n > 0 && (u8)l[n - 1] <= ' ') l[--n] = 0;
		if (dl_ligne_err == 1) { if (strcmp(l, "MAKILA-MISSION 1")) break; ok = 1; continue; }
		if (l[0] == '#' || !l[0]) continue;
		if (dl_ligne_err > 400 || !dl_ligne(l)) { ok = 0; break; }
	}
	fclose(f); return ok && dl.ne > 0 && dl.carte_nom[0] && dl.titre[0][0];
}

/* ---- textes : les répliques 1000 et suivantes sont celles de la mission téléchargée */
static const char *dl_texte(int id) { id -= 1000; return id < dl.nr ? dl.rep[id][langue ? 1 : 0] : ""; }
static const char *dl_qui(int id) { id -= 1000; int n = id < dl.nr ? dl.rep_nom[id] : 0; return n == 255 ? "Patrick" : k12_noms[n]; }
static const char *dl_voix_de(int id) { id -= 1000; return id < dl.nr ? contenu_objet(dl_voix[id][langue ? 1 : 0]) : ""; }

/* ---- déroulement */
static void dl_etape(int e) {
	DlEtape *s = &dl.e[e]; memset(dl_apparu, 0, sizeof dl_apparu); k12_tp = 0;
	k12_objectif(s->obj >= 0 ? 1000 + s->obj : -1); k12_minuteur = s->type == DE_TENIR ? s->t : -1;
	if (s->type == DE_ATTEINDRE || s->type == DE_ESCORTER) k12_but(s->x, s->z, s->r); else k12_but_r = 0;
	for (int i = 0; i < s->ndit; i++) k12_dire_ensuite(1000 + s->dit0 + i);
	int rang = 1; for (int i = 0; i < dl.nc; i++) if (dl_civ[i] && dl_civ[i]->etat != E_MORT && dl.c[i].suit == 1 && e >= dl.c[i].depuis) k12_suivre(dl_civ[i], rang++);
}
static void dl_peupler(int e) {
	if (e >= dl.ne) e = k12_etape = dl.ne - 1;
	armer(dl.balles, dl.reserve, dl.grenades); if (dl.nf > 0) armes_donner(1);   /* des FARDC sont là : leurs armes aussi */ k12_prot_max = dl.perdus_max; p2_danger_t = 5;
	if (e == 0) { patrick->x = dl.x; patrick->z = dl.z; patrick->a = dl.cap; } else { patrick->x = camp.x; patrick->z = camp.z; patrick->a = camp.a; }
	int rang = 0;
	for (int i = 0; i < dl.nf; i++) { DlAllie *f = &dl.f[i]; int avec = f->suit && e > 0; Perso *p = k12_fardc(avec ? patrick->x + (i & 1 ? 1.6f : -1.6f) : f->x, avec ? patrick->z - 2 - i : f->z, dl.cap, f->nom ? f->nom : N_FARDC, f->nom != 0); if (p && f->suit) p->k_suit = dl.nc + 1 + rang++; if (p) p->bx = dl.cap; }
	for (int i = 0; i < dl.nc; i++) {
		DlCivil *c = &dl.c[i]; int avec = c->suit == 1 && e > c->depuis;
		Perso *p = dl_civ[i] = k12_civil(c->modele, avec ? patrick->x + (i % 3 - 1) * 1.1f : c->x, avec ? patrick->z - 1.5f - (i / 3) * 1.1f : c->z, alea() * 6, 1); if (!p) continue;
		p->k_nom = c->nom; if (c->suit != 2) { p->etat = E_ABRI; p->bx = p->x; p->bz = p->z; p->cote = p->a; }
	}
	fil_reset(); fil_maj(); dl_etape(e);
}
static void dl_maj(float dt) {
	int e = k12_etape; DlEtape *s = &dl.e[e]; int reste = 0;
	for (int i = s->app0; i < s->app0 + s->napp; i++) {
		DlApparition *a = &dl.a[i]; if (dl_apparu[i]) continue; if (k12_tp < a->t) { reste++; continue; } dl_apparu[i] = 1;
		float p[1][2] = {{a->x, a->z}}; if (a->n > 1) vague((const float (*)[2])p, 1, a->n, 5); else { Perso *q = k12_m23(a->x, a->z, angle_vers(patrick->x - a->x, patrick->z - a->z) + (a->alerte ? 0 : alea() * 6), a->alerte); if (q && a->mach) a_la_machette(q); }
	}
	Perso *v = 0; for (int i = 0; i < dl.nc && !v; i++) if (dl_civ[i] && dl_civ[i]->etat != E_MORT) v = dl_civ[i];
	if (v) p2_danger(dt, v->x, v->z, 28);
	int fini = 0;
	switch (s->type) {
	case DE_ELIMINER: fini = !reste && k12_tp > 1 && k12_m23_vivants() == 0; break;
	case DE_ATTEINDRE: fini = zone(s->x, s->z, s->r); break;
	case DE_TENIR: k12_minuteur = s->t - k12_tp; fini = k12_minuteur <= 0; break;
	case DE_ESCORTER: fini = zone(s->x, s->z, s->r); for (int i = 0; fini && i < dl.nc; i++) if (dl.c[i].suit == 1 && e >= dl.c[i].depuis && dl_civ[i] && dl_civ[i]->etat != E_MORT) { float dx = dl_civ[i]->x - s->x, dz = dl_civ[i]->z - s->z, r = s->r + 9; if (dx * dx + dz * dz > r * r) fini = 0; } break;
	}
	if (!fini || k12_tp < 0.5f) return;
	if (e + 1 >= dl.ne) { k12_minuteur = -1; k12_terminer(); return; }
	k12_point(e + 1); dl_etape(e + 1);
}

/* ---- progression : un fichier par mission, jamais celui de la campagne */
static const char *dl_fichier(const char *id) { static char b[16]; sprintf(b, "DL_%08X", (unsigned)camp_somme(id, strlen(id))); return b; }
static int dl_charger_sauv(const char *id, Campagne *c) { camp_emplacement(dl_fichier(id)); int r = camp_charger(c); camp_emplacement(0); return r == SAUV_OK; }
static void dl_rafraichir(void) {   /* relit ce qui est terminé ou commencé ; à appeler quand la liste change */
	dl_nids = 0;
	for (int i = 0; i < nb_contenus; i++) if (contenus[i].type == CT_MISSION) { Campagne c; strcpy(dl_ids[dl_nids], contenus[i].id); int ok = dl_charger_sauv(contenus[i].id, &c);
		dl_finies[dl_nids] = ok && (c.terminees >> (M_DL - 1) & 1); dl_reprises[dl_nids++] = ok && c.etat_mission != MISSION_TERMINEE && (c.morts & ~ETAPE_V16) > 0; }
}
static int dl_etat(const char *id, const u8 *t) { for (int i = 0; i < dl_nids; i++) if (!strcmp(dl_ids[i], id)) return t[i]; return 0; }
static int dl_finie(const char *id) { return dl_etat(id, dl_finies); }
static u16 dl_terminees(void) { return dl_en_cours ? camp_avant.terminees : camp.terminees; }
static int dl_statut(int k) { return contenu_statut(k, dl_terminees(), dl_finie); }
#ifdef PORTABLE   /* déjà là, mais proposée seulement quand l'histoire y arrive */
static int dl_jouable(int k) { return contenus[k].type == CT_MISSION && dl_statut(k) == ST_INSTALLE; }
#else
static int dl_jouable(int k) { return contenus[k].type == CT_MISSION && contenus[k].installe > 0 && !contenus[k].abime && dl_statut(k) != ST_VERROUILLE; }
#endif
static int dl_suivante(void) {   /* première mission installée pas encore terminée, dans l'ordre de l'histoire ; -1 si aucune */
	for (int i = 0; i < nb_contenus; i++) if (contenus[i].ordre < DL_HORS_HISTOIRE && dl_jouable(i) && !dl_finie(contenus[i].id) && !(dl_en_cours && !strcmp(contenus[i].id, dl_id))) return i;   /* pas celle qu'on vient de finir */
	return -1;
}
static int dl_a_telecharger(void) {   /* le dernier catalogue reçu montre-t-il une mission accessible et pas installée ? */
	for (int i = 0; i < nb_contenus; i++) if (contenus[i].type == CT_MISSION) { int s = dl_statut(i); if (s == ST_DISPONIBLE || s == ST_INTERROMPU || s == ST_TELECHARGE) return i; }
	return -1;
}
/* prépare la mission k (textes, carte) et met la campagne de côté ; 0 si elle est jouable, sinon un message */
static const char *dl_entrer(int k) {
	static Manifeste m; static char msg[80]; if (!contenu_manifeste(k, &m)) return "Un fichier manque. Réparez dans TÉLÉCHARGER DU CONTENU.";
	if (m.jeu_min > JEU_VERSION) return "Cette mission demande une version plus récente du jeu.";
	if (contenus[k].abime || (contenus[k].taille < 1 << 19 && contenu_verifier(k) == CTE_EMPREINTE)) return "Un fichier est abîmé. Réparez-le dans TÉLÉCHARGER DU CONTENU.";   /* la carte, trop longue à relire, est contrôlée par monde_charger */
	const char *c = contenu_fichier(k, m.entree); if (!c) return "Un fichier manque. Réparez dans TÉLÉCHARGER DU CONTENU.";
	if (!dl_lire(c)) { sprintf(msg, "Mission illisible (ligne %d).", dl_ligne_err); return msg; }
	if (!(c = contenu_fichier(k, dl.carte_nom))) return "La carte de cette mission n'est pas installée.";
	strcpy(dl_carte, c);
#ifndef PORTABLE
	FILE *f = fopen(dl_carte, "rb"); if (!f) return "Un fichier manque. Réparez dans TÉLÉCHARGER DU CONTENU."; fclose(f);
#endif
	dl_feux[0] = 0; if (dl.feux_nom[0] && (c = contenu_fichier(k, dl.feux_nom))) strcpy(dl_feux, c);
	memset(dl_voix, 0, sizeof dl_voix);   /* voix facultatives : fr_00.raw, ln_00.raw... (numéro de la réplique dans mission.dat) */
	for (int i = 0; i < m.nf; i++) { int n, ln = !strncmp(m.f[i].nom, "ln_", 3); if ((ln || !strncmp(m.f[i].nom, "fr_", 3)) && sscanf(m.f[i].nom + 3, "%d.raw", &n) == 1 && n >= 0 && n < DL_REPLIQUES) strcpy(dl_voix[n][ln], m.f[i].f.sha); }
	strcpy(dl_id, m.id); dl_num = m.ordre; dl_version = m.version; climat_dl = dl.climat;
	InfoMission *o = &info[M_DL]; const char *titre = dl.titre[langue ? 1 : 0];
	o->mkw = dl_carte; o->feux = dl_feux; o->chargement = "Chargement de la mission..."; o->texte = titre; o->objectif = titre; o->libere = dl.fin[langue ? 1 : 0]; o->brume = 0xffa69e96; o->civils_max = 0; mission_ok[M_DL] = 1;
	if (!dl_en_cours) { camp_avant = camp; dl_sauv_avant = sauv_etat; } dl_en_cours = 1;
	camp_emplacement(dl_fichier(dl_id));
	Campagne s; if (camp_charger(&s) != SAUV_OK) camp_nouvelle(&s, 0, 0);
	if ((int)s.id != dl_version) { u16 t = s.terminees; camp_nouvelle(&s, dl_version, t); }   /* mission mise à jour : les étapes ont pu changer, elle reprend au début, mais « terminée » reste acquis */
	camp = s; camp.mission = M_DL; return 0;
}
static void dl_sortir(void) {   /* retour au menu : la campagne est rendue telle quelle */
	if (!dl_en_cours) return;
	camp = camp_avant; sauv_etat = dl_sauv_avant; dl_en_cours = 0; camp_emplacement(0); dl_rafraichir();
}
static void ecran_mission_dl(float t) { hud_tape(40, 70, dl.lieu, t * 22, 1, 0xff6894b0, 0); hud_tape(40, 92, dl.titre[langue ? 1 : 0], (t - 1.2f) * 22, 2, 0xffe8e8e8, 0); }
