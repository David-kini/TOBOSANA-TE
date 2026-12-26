/* menu_contenu.c (inclus dans main.c après les menus) : écran TÉLÉCHARGER DU CONTENU.
   Affichage et boutons seulement ; tout le travail est dans contenu.c (fil séparé), les règles de mission dans mission_dl.c. */
#define L2(f, l) (langue ? (l) : (f))
enum { MC_ACCUEIL, MC_LISTE };
enum { MB_RIEN, MB_CONFIRMER, MB_PROGRES, MB_ANNULER, MB_MESSAGE, MB_ACTIONS, MB_SUPPRIMER, MB_ATTENTE };
enum { A_JOUER, A_RECOMMENCER, A_MAJ, A_REPARER, A_VERIFIER, A_ACTIVER, A_RETOUR, A_SUPPRIMER };
#define MC_FOND 0xe0201810
#define MC_GRIS 0xffb0b0b0
static int mc_ecran, mc_boite, mc_cat, mc_sel, mc_choix, mc_hors, mc_jouer, mc_neuf, mc_apres, mc_act[8], mc_na, mc_direct;   /* mc_jouer : contenu à lancer ; mc_neuf : depuis le début ; mc_apres : mission installée, à jouer tout de suite */
static char mc_id[32], mc_l[3][100], mc_voulu[32];   /* mc_voulu : ville demandée par le jeu, proposée dès que le catalogue est là */
static int mc_mission, mc_reprise;   /* pourquoi cette ville est demandée : mission à jouer ensuite (mc_reprise : partie en cours), -1 mode en ligne, 0 rien */
static u32 mc_libre; static float mc_t; static int mc_charge;   /* 1 : petit écran de chargement pendant la recherche du catalogue */

static void mc_taille(char *b, u32 o) { if (o < 1024 * 1024) sprintf(b, "%d Ko", (int)((o + 1023) / 1024)); else { int d = (int)((u64)o * 10 / 1048576); sprintf(b, "%d,%d Mo", d / 10, d % 10); } }
static void mc_coupe(int x, int y, const char *t, int w, u32 c) {   /* texte raccourci avec « ... » s'il dépasse */
	if (hud_largeur(t, 1) <= w) { hud_texte(x, y, t, 1, c, 0); return; }
	char b[100]; int n = strlen(t); if (n > 95) n = 95; memcpy(b, t, n);
	do { n--; while (n > 0 && ((u8)b[n] & 0xc0) == 0x80) n--; strcpy(b + n, "..."); } while (n > 0 && hud_largeur(b, 1) > w);
	hud_texte(x, y, b, 1, c, 0);
}
static int mc_paragraphe(int x, int y, const char *t, int w, int lignes, u32 c) {   /* renvoie l'ordonnée suivante */
	char l[128]; int n = 0;
	while (*t && lignes > 0) {
		int m = 0, b = 0; while (t[m]) { int e = m; while (t[e] && t[e] != ' ') e++; if (e > 120) e = 120; memcpy(l, t, e); l[e] = 0; if (hud_largeur(l, 1) > w && b) break; b = e; if (e >= 120) break; m = e; while (t[m] == ' ') m++; }
		memcpy(l, t, b); l[b] = 0; if (lignes == 1 && t[m] && b < 110) strcat(l, "..."); hud_texte(x, y, l, 1, c, 0); y += 13; lignes--; t += b; while (*t == ' ') t++; n++;
	}
	return y;
}
static const char *mc_nom(int k) { return contenus[k].nom[langue ? 1 : 0]; }
static const char *mc_statut(int s) {
	static const char *const f[] = {"Disponible", "Téléchargement en cours", "Téléchargement interrompu", "Téléchargé", "Installation en cours", "Installé", "Mise à jour disponible", "Incompatible", "Verrouillé", "Retiré momentanément", "Endommagé"};
	static const char *const l[] = {"Ezali", "Ezali kokita", "Ekatani na nzela", "Ekiti", "Ezali kotiama", "Etiami", "Ya sika ezali", "Ekoki te", "Ekangami", "Elongwe mwa moke", "Ebebi"};
	return L2(f[s], l[s]);
}
static u32 mc_couleur(int s) { static const u32 c[] = {0xffd0d0d0, 0xff60c8f0, 0xff50a0f0, 0xff60c8f0, 0xff60c8f0, 0xff80c890, 0xff4cc8e8, 0xff6060d0, 0xff909090, 0xff909090, 0xff6060d0}; return c[s]; }
static const char *mc_erreur(int e, const char **suite) {   /* chaque erreur : ce qui s'est passé, puis quoi faire */
	static char b[96]; char t[24]; *suite = L2("Vos missions installées restent jouables.", "Bamission na yo ya kala ekoki kobeta.");
	switch (e) {
	case RES_MODULES: return L2("Le réseau de la PSP n'a pas pu démarrer.", "Réseau ya PSP ebandi te.");
	case RES_WIFI_COUPE: *suite = L2("Activez l'interrupteur Wi-Fi (PPSSPP : Réglages, Réseau, Activer).", "Pelisa Wi-Fi (PPSSPP : Réglages, Réseau, Activer)."); return L2("Le Wi-Fi est coupé.", "Wi-Fi ekangami.");
	case RES_PROFIL: *suite = L2("Créez une connexion dans Paramètres réseau de la PSP.", "Sala connexion na Paramètres réseau ya PSP."); return L2("Aucune connexion Internet enregistrée.", "Connexion moko te ebombami.");
	case RES_CONNEXION: return L2("Connexion au Wi-Fi impossible.", "Kokangama na Wi-Fi ekoki te.");
	case RES_DNS: case RES_SERVEUR: return L2("Le serveur des missions ne répond pas. Réessayez plus tard.", "Serveur ezali koyanola te. Meka lisusu na nsima.");
	case RES_TLS: return L2("Connexion sécurisée impossible.", "Connexion ya libateli ekoki te.");
	case RES_CERTIFICAT: *suite = L2("Vérifiez la date et l'heure de la PSP.", "Tala mokolo mpe ngonga ya PSP."); return L2("Le certificat du serveur n'est pas valable.", "Certificat ya serveur ezali malamu te.");
	case RES_COUPURE: *suite = L2("Ce qui est déjà reçu est gardé : reprenez quand vous voulez.", "Oyo ekiti ebombami : koba ntango olingi."); return L2("La connexion a été coupée.", "Connexion ekatani.");
	case RES_HTTP: sprintf(b, L2("Réponse inattendue du serveur (%d).", "Eyano ya serveur ezali malamu te (%d)."), ct_statut); return b;
	case CTE_CATALOGUE: case CTE_MANIFESTE: return L2("Informations du serveur illisibles.", "Basango ya serveur etangami te.");
	case CTE_ESPACE: mc_taille(t, ct_manque); sprintf(b, L2("Espace insuffisant : il manque %s.", "Esika ekoki te : etikali %s."), t); *suite = L2("Libérez de la place, ou supprimez un contenu depuis ce menu.", "Longola biloko mosusu na carte."); return b;
	case CTE_ECRITURE: *suite = L2("Carte pleine, ou dossier de PPSSPP interdit d'écriture.", "Tala soki carte mémoire etondi te."); return L2("Écriture impossible sur la carte mémoire.", "Kokoma na carte mémoire ekoki te.");
	case CTE_EMPREINTE: *suite = L2("Il a été supprimé. Rien d'autre n'a changé.", "Elongolami. Eloko mosusu ebongwani te."); return L2("Un fichier reçu est abîmé.", "Fichier moko ebebi.");
	case CTE_INCOMPATIBLE: *suite = L2("Installez d'abord la nouvelle version du jeu.", "Tya liboso version ya sika ya lisano."); return L2("Ce contenu demande une version plus récente du jeu.", "Eloko oyo esengi version ya sika.");
	case CTE_DEPENDANCE: snprintf(b, sizeof b, L2("Contenu nécessaire introuvable : %.40s.", "Eloko oyo esengeli ezali te : %.40s."), ct_nom_dep); return b;
	case CTE_RETIRE: return L2("Ce contenu est retiré momentanément.", "Eloko oyo elongwe mwa moke.");
	case CTE_CONFIG: *suite = L2("Fichier data/contenus.cfg à compléter.", "Fichier data/contenus.cfg."); return L2("Aucun serveur de contenus n'est configuré.", "Serveur moko te etiami.");
	case RES_ADRESSE: *suite = L2("Corrigez data/contenus.cfg : elle commence par https://", "Bongisa data/contenus.cfg : https://"); return L2("L'adresse du serveur n'est pas valable.", "Adresse ya serveur ezali malamu te.");
	case CTE_UTILISE: snprintf(b, sizeof b, L2("Encore utilisé par : %.44s.", "Ezali kosalelama na : %.44s."), ct_nom_dep); *suite = L2("Supprimez d'abord ce contenu.", "Longola yango liboso."); return b;
	}
	sprintf(b, L2("Erreur %d.", "Libunga %d."), e); return b;
}
static void mc_cadre(int x, int y, int w, int h) { hud_rect(x, y, w, h, mc_boite ? MC_FOND | 0xff000000 : MC_FOND); hud_rect(x, y, w, 2, ORANGE); }
static void mc_message(const char *a, const char *b, int apres) { snprintf(mc_l[0], 100, "%s", a); snprintf(mc_l[1], 100, "%s", b ? b : ""); mc_boite = MB_MESSAGE; mc_apres = apres; }
static int mc_dans(int k, int cat) { return cat < CT_NB_TYPES ? contenus[k].type == cat : contenus[k].installe || contenus[k].en_attente || contenus[k].abime; }
static int mc_liste(int cat, int *l) { int n = 0; for (int i = 0; i < nb_contenus; i++) if (mc_dans(i, cat)) l[n++] = i; return n; }
static void mc_ouvrir(int k) {   /* k : contenu montré tout de suite (fin de mission), -1 sinon */
	contenu_ouvrir(); mc_ecran = k >= 0 ? MC_LISTE : MC_ACCUEIL; mc_boite = MB_RIEN; mc_cat = 0; mc_sel = 0; mc_hors = 0; mc_t = 0; mc_direct = k >= 0; mc_jouer = -1; mc_voulu[0] = 0; mc_mission = mc_reprise = 0;
	if (k >= 0) strcpy(mc_id, contenus[k].id); else mc_id[0] = 0;
	mc_libre = ct_libre; mc_charge = 1; contenu_actualiser();
}
static void mc_ouvrir_ville(const char *mkw, int mission, int reprise) {   /* mkw : data/goma.mkw -> ville_goma */
	mc_ouvrir(-1); mc_ecran = MC_LISTE; mc_cat = CT_CARTE; mc_direct = 1; mc_mission = mission; mc_reprise = reprise;
	const char *p = strrchr(mkw, '.'); snprintf(mc_voulu, sizeof mc_voulu, "ville_%.*s", p ? (int)(p - mkw - 5) : 0, mkw + 5); strcpy(mc_id, mc_voulu);
}
static const char *mc_etat(int k, int s) { return contenus[k].dans_jeu == 1 && !contenus[k].installe ? L2("Déjà dans le jeu", "Ezali na lisano") : mc_statut(s); }
static void mc_telecharger(int k) { strcpy(mc_id, contenus[k].id); mc_boite = MB_PROGRES; mc_t = 0; contenu_telecharger(k); }
static void mc_vignette(int k, int x, int y) {
	static char vue[65]; const char *c = contenu_image(k); hud_rect(x - 1, y - 1, 130, 66, 0xff403428);
	if (c && strcmp(vue, contenus[k].image.sha)) { if (hud_vignette_charger(c) == 0) strcpy(vue, contenus[k].image.sha); else c = 0; }
	if (c) { hud_vignette(x, y, 128, 64); monde_tex_oublier(); perso_tex_oublier(); }
	else { hud_degrade(x, y, 128, 64, 0xff2c2418, 0xff141008); hud_texte(x + 64, y + 18, "MAKILA", 2, 0x606894b0, 1); }
}
static void mc_fiche(int k, int s) {
	Contenu *c = &contenus[k]; char b[128], t[24]; int x = 236, y;
	mc_cadre(226, 40, 246, 206); mc_vignette(k, x, 50);
	mc_taille(t, c->installe || c->dans_jeu == 1 ? c->place : contenu_reste(k)); hud_texte(372, 50, t, 1, 0xffffffff, 0);   /* pas installé : tout ce qui sera téléchargé, carte comprise */
	sprintf(b, "Version %d.%d", c->version / 1000, c->version % 1000); hud_texte(372, 64, b, 1, MC_GRIS, 0);
	if (c->installe && c->installe != c->version) { sprintf(b, L2("Installé : %d.%d", "Etiami : %d.%d"), c->installe / 1000, c->installe % 1000); hud_texte(372, 78, b, 1, MC_GRIS, 0); }
	static const char *const af[] = {"Gratuit", "Suite de l'histoire", "Supplément"}, *const al[] = {"Ofele", "Lisolo ekobi", "Ya kobakisa"};
	hud_texte(372, 100, L2(af[c->acces], al[c->acces]), 1, ORANGE, 0);
	mc_coupe(x, 118, mc_nom(k), 226, 0xffffffff);
	hud_texte(x, 132, mc_etat(k, s), 1, mc_couleur(s), 0);
	y = mc_paragraphe(x, 149, c->desc[langue ? 1 : 0], 226, 3, 0xffd0d0d0) + 3;
	if (s == ST_VERROUILLE) { if (c->cond_fin[0] && !dl_finie(c->cond_fin)) { int q = contenu_trouver(c->cond_fin); snprintf(b, sizeof b, L2("À débloquer : terminez %.50s", "Mpo na kofungola : silisa %.50s"), q >= 0 ? mc_nom(q) : c->cond_fin); } else sprintf(b, L2("À débloquer : terminez la mission %02d", "Mpo na kofungola : silisa mission %02d"), c->cond_missions); y = mc_paragraphe(x, y, b, 226, 2, 0xff4cc8e8); }
	else if (s == ST_INCOMPATIBLE) { sprintf(b, L2("Demande le jeu version %d.%d (ici %d.%d)", "Esengi lisano version %d.%d (awa %d.%d)"), c->jeu_min / 1000, c->jeu_min % 1000, JEU_VERSION / 1000, JEU_VERSION % 1000); y = mc_paragraphe(x, y, b, 226, 2, 0xff6060d0); }
	else if (s == ST_RETIRE && c->raison[langue ? 1 : 0][0]) y = mc_paragraphe(x, y, c->raison[langue ? 1 : 0], 226, 2, 0xff909090);
	for (int i = 0; i < c->nb_dep && y < 226; i++) { int q = contenu_trouver(c->dep[i].id); snprintf(b, sizeof b, L2("Avec : %s%s", "Elongo na : %s%s"), q >= 0 ? mc_nom(q) : c->dep[i].id, q >= 0 && contenus[q].installe >= c->dep[i].min && contenus[q].installe ? L2(" (déjà là)", " (ezali)") : q < 0 || !contenus[q].en_ligne ? L2(" (introuvable)", " (ezali te)") : ""); mc_coupe(x, y, b, 226, MC_GRIS); y += 13; }
	if (s != ST_VERROUILLE && s != ST_INCOMPATIBLE && c->jeu_min && y < 226) { sprintf(b, L2("Compatible avec votre version (%d.%d)", "Ekoki na version na yo (%d.%d)"), JEU_VERSION / 1000, JEU_VERSION % 1000); mc_coupe(x, y, b, 226, MC_GRIS); }
}
static void mc_ajouter(int a) { mc_act[mc_na++] = a; }
static void mc_actions(int k, int s) {
	Contenu *c = &contenus[k]; mc_na = 0; mc_choix = 0; mc_boite = MB_ACTIONS;
	if (dl_jouable(k)) { mc_ajouter(A_JOUER); if (dl_etat(c->id, dl_reprises)) mc_ajouter(A_RECOMMENCER); }
	if (s == ST_MISE_A_JOUR || (c->installe && c->installe < c->version && c->actif && s == ST_INTERROMPU)) mc_ajouter(A_MAJ);
	if (c->abime) mc_ajouter(A_REPARER);
	if (c->type != CT_MISSION && contenu_remplace(k)) mc_ajouter(A_ACTIVER);
	mc_ajouter(A_VERIFIER); if (c->precedent) mc_ajouter(A_RETOUR); if (!c->livre) mc_ajouter(A_SUPPRIMER);
}
static int mc_oui_non(u32 ap) {   /* 0 attente, 1 oui, 2 non */
	if (ap & (PSP_CTRL_LEFT | PSP_CTRL_RIGHT | PSP_CTRL_UP | PSP_CTRL_DOWN)) { mc_choix ^= 1; son_jouer(SON_VIDE, 0.3f, 0); }
	hud_texte(170, 166, L2("OUI", "IYO"), 2, mc_choix == 0 ? 0xffffffff : 0xff808080, 1); hud_texte(310, 166, L2("NON", "TE"), 2, mc_choix == 1 ? 0xffffffff : 0xff808080, 1); hud_rect(mc_choix == 0 ? 130 : 270, 201, 80, 3, ORANGE);
	return ap & PSP_CTRL_CIRCLE ? 2 : ap & PSP_CTRL_CROSS ? mc_choix + 1 : 0;
}
static void mc_progres(float dt, u32 ap) {
	int k = contenu_trouver(mc_id), ph = ct_phase; char a[24], b[24], l[96]; mc_t += dt;
	static const char *const pf[] = {"", "Connexion à Internet...", "Lecture du catalogue...", "Analyse du contenu...", "Téléchargement...", "Vérification de la partie déjà reçue...", "Décompression...", "Installation des ressources..."};
	static const char *const pl[] = {"", "Kokangama na Internet...", "Kotanga catalogue...", "Kotala biloko...", "Ezali kokita...", "Kotala oyo ekiti...", "Kofungola biloko...", "Kotya biloko..."};
	mc_cadre(40, 62, 400, 148); if (k >= 0) hud_texte(240, 70, mc_nom(k), 1, 0xffffffff, 1);
	hud_texte(240, 88, ph <= PH_INSTALLE ? L2(pf[ph], pl[ph]) : "", 1, ORANGE, 1);
	u32 f = ct_fait, t = ct_total; int pc = t ? (int)((u64)f * 100 / t) : 0; if (pc > 100) pc = 100;
	hud_rect(70, 118, 340, 12, 0xff302820); hud_rect(70, 118, 340 * pc / 100, 12, 0xff6894b0);
	if (!t) { int u = (int)(mc_t * 120) % 300; hud_rect(70 + u, 118, 40, 12, 0x806894b0); }   /* taille pas encore connue : va-et-vient, pas de faux pourcentage */
	else {
		sprintf(l, "%d %%", pc); hud_texte(240, 102, l, 1, 0xffffffff, 1);
		mc_taille(a, f); mc_taille(b, t); sprintf(l, "%s / %s", a, b); hud_texte(70, 136, l, 1, 0xffd0d0d0, 0);
		if (ph == PH_TELECHARGE && ct_vitesse > 0) {
			sprintf(l, "%d Ko/s", (int)(ct_vitesse / 1024)); hud_texte(410, 136, l, 1, 0xffd0d0d0, 2);
			if (mc_t > 4 && ct_vitesse > 2048) { int s = (int)((t - f) / ct_vitesse) + 1; if (s < 90) sprintf(l, L2("Environ %d s", "Pene na %d s"), s); else sprintf(l, L2("Environ %d min", "Pene na miniti %d"), (s + 59) / 60); hud_texte(240, 152, l, 1, MC_GRIS, 1); }
		}
	}
	if (ph != PH_INSTALLE) { hud_rect(180, 176, 120, 18, 0x804c54b0); hud_texte(240, 178, L2("ANNULER", "KOTIKA"), 1, 0xffffffff, 1); }
	hud_texte(240, 196, L2("Croix ou Rond : annuler ou mettre en pause", "Croix to Rond : kotika"), 1, 0x80b0b0b0, 1);
	if (contenu_occupe() && ph != PH_INSTALLE && (ap & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE))) { mc_boite = MB_ANNULER; mc_choix = 0; }
	if (!contenu_occupe() && mc_boite == MB_PROGRES) {   /* terminé : réussite, échec ou pause */
		dl_rafraichir(); const char *s;
		if (ct_phase == PH_FINI) {
			int ville = k >= 0 && mc_mission && contenus[k].type == CT_CARTE, mi = k >= 0 && dl_jouable(k), re = k >= 0 && contenu_remplace(k);
			mc_message(L2("Téléchargement terminé.", "Kokita esili."), ville ? L2("Ville installée.", "Engumba etiami.") : mi ? L2("Mission installée avec succès.", "Mission etiami malamu.") : re ? L2("Installé. Activez-le depuis sa fiche (Croix).", "Etiami. Pelisa yango na lokasa na yango (Croix).") : L2("Contenu installé avec succès.", "Eloko etiami malamu."), mi || ville); son_jouer(SON_RECHARGE, 0.5f, 0);
		} else if (ct_phase == PH_ECHEC) { const char *e = mc_erreur(ct_erreur, &s); mc_message(e, s, 0); }
		else mc_boite = MB_RIEN;
	}
}
static void mc_chargement(float dt) {
	static float t; t += dt; if (t > 100) t = 0; hud_rect(0, 33, 480, 239, 0x90000000); mc_cadre(140, 92, 200, 92);
	for (int i = 0; i < 8; i++) { float a = i * 0.785398f; int q = ((int)(t * 10) - i) & 7; u32 c = (u32)(0xff - q * 28) << 24 | 0x6894b0; hud_disque(240 + (int)(16 * cosf(a)), 124 + (int)(16 * sinf(a)), 3, c, c); }
	hud_texte(240, 150, ct_phase == PH_CATALOGUE ? L2("Lecture du catalogue...", "Kotanga catalogue...") : L2("Chargement...", "Ezali kofungwama..."), 1, 0xffffffff, 1);
	hud_texte(240, 166, L2("Croix : continuer sans attendre", "Croix : koba"), 1, 0xff909090, 1);
}
/* renvoie 0 (rester), 1 (menu principal), 2 (jouer la mission mc_jouer), 3 (la ville demandée est là : reprendre où l'on était, voir mc_mission) */
static int ecran_contenu(float dt, u32 ap) {
	hud_debut(); fond_sombre(0xb0); contenu_maj(); mc_libre = ct_libre; son_musique_pause(ct_muet);
	if (mc_charge && !contenu_occupe()) mc_charge = 0; if (mc_charge && ap) { mc_charge = 0; ap &= ~PSP_CTRL_CROSS; }   /* on peut continuer sans attendre */
	{ static int n_vus = -1; static char d[16]; if (n_vus != nb_contenus || strcmp(d, contenu_date)) { n_vus = nb_contenus; strcpy(d, contenu_date); dl_rafraichir(); } }
	if (!contenu_occupe() && mc_boite == MB_RIEN) mc_hors = ct_hors;
	if (mc_voulu[0] && !contenu_occupe() && mc_boite == MB_RIEN) {   /* le jeu a besoin de cette ville : on propose tout de suite de la prendre */
		int k = contenu_trouver(mc_voulu), s = k >= 0 ? dl_statut(k) : 0; const char *q = "", *e; mc_voulu[0] = 0;
		if (k >= 0 && s == ST_TELECHARGE) mc_telecharger(k);
		else if (ct_hors) { e = mc_erreur(ct_hors, &q); mc_message(e, q, 0); }
		else if (k < 0) mc_message(L2("Cette ville n'est pas encore en ligne.", "Engumba oyo ezali naino te."), L2("Réessayez plus tard.", "Meka lisusu na nsima."), 0);
		else if (s == ST_DISPONIBLE || s == ST_INTERROMPU || s == ST_MISE_A_JOUR || s == ST_ABIME) { strcpy(mc_id, contenus[k].id); mc_boite = MB_CONFIRMER; mc_choix = 0; ap = 0; }
	}
	char b[128], t[24]; int l[CT_MAX], n = mc_liste(mc_cat, l), r = 0; u32 bas = mc_boite ? 0 : ap;   /* une boîte ouverte prend tous les boutons */
	static const char *const cf[] = {"Missions disponibles", "Villes et cartes", "Personnages", "Véhicules", "Armes et équipements", "Packs de ressources", "Mes téléchargements"};
	static const char *const cl[] = {"Bamission", "Bingumba mpe bacarte", "Bato", "Mituka", "Bibundeli mpe bisaleli", "Biloko mosusu", "Biloko na ngai"};
	hud_rect(0, 0, 480, 32, 0xc0101010); hud_rect(0, 32, 480, 1, ORANGE); hud_texte(12, 0, mc_ecran == MC_ACCUEIL ? L2("TÉLÉCHARGER DU CONTENU", "KOKITISA BILOKO") : L2(cf[mc_cat], cl[mc_cat]), 2, ORANGE, 0);
	{   /* état de la connexion, toujours dit */
		int oc = contenu_occupe() && mc_boite != MB_PROGRES && mc_boite != MB_ANNULER; const char *e = oc ? L2("Connexion...", "Kokangama...") : mc_hors ? L2("Hors ligne", "Internet te") : nb_contenus ? L2("À jour", "Ya sika") : ""; hud_texte(470, 3, e, 1, mc_hors && !oc ? 0xff6060d0 : 0xffa0c8a0, 2);
		if (contenu_date[0]) { snprintf(b, sizeof b, L2("Catalogue : %s", "Catalogue : %s"), contenu_date); hud_texte(470, 16, b, 1, 0xff909090, 2); }
	}
	if (mc_libre != 0xffffffffu) { mc_taille(t, mc_libre > 4000000 ? 0xfff00000u : mc_libre * 1024); snprintf(b, sizeof b, mc_libre > 4000000 ? L2("Libre : plus de 4 Go", "Esika : koleka 4 Go") : L2("Libre : %s", "Esika : %s"), t); hud_texte(12, 254, b, 1, 0xff909090, 0); }
	if (mc_ecran == MC_ACCUEIL) {
		if (bas & PSP_CTRL_UP) { mc_cat = (mc_cat + CT_NB_TYPES) % (CT_NB_TYPES + 1); son_jouer(SON_VIDE, 0.3f, 0); }
		if (bas & PSP_CTRL_DOWN) { mc_cat = (mc_cat + 1) % (CT_NB_TYPES + 1); son_jouer(SON_VIDE, 0.3f, 0); }
		mc_cadre(8, 40, 230, 206);
		for (int i = 0; i <= CT_NB_TYPES; i++) {
			int q[CT_MAX], c = mc_liste(i, q), y = 50 + i * 27; if (i == mc_cat) hud_rect(8, y - 5, 230, 24, 0x806894b0 & 0x70ffffff); if (i == mc_cat) hud_rect(8, y - 5, 4, 24, ORANGE);
			hud_texte(22, y, L2(cf[i], cl[i]), 1, i == mc_cat ? 0xffffffff : c ? 0xffd0d0d0 : 0xff808080, 0); sprintf(b, "%d", c); hud_texte(228, y, b, 1, c ? 0xffffffff : 0xff707070, 2);
		}
		mc_cadre(246, 40, 226, 206); int y = 52, nm = 0, ma = 0; for (int i = 0; i < nb_contenus; i++) { int s = dl_statut(i); nm += s == ST_DISPONIBLE; ma += s == ST_MISE_A_JOUR; }
		if (mc_hors) { const char *s, *e = mc_erreur(mc_hors, &s); y = mc_paragraphe(256, y, e, 206, 3, 0xff8080e0) + 4; y = mc_paragraphe(256, y, s, 206, 3, 0xffd0d0d0) + 8; }
		else if (contenu_occupe()) y = mc_paragraphe(256, y, L2("Recherche des nouveautés...", "Koluka biloko ya sika..."), 206, 2, 0xffffffff) + 8;
		if (nm) { sprintf(b, nm > 1 ? L2("%d contenus à découvrir", "Biloko %d ya sika") : L2("%d contenu à découvrir", "Eloko %d ya sika"), nm); y = mc_paragraphe(256, y, b, 206, 1, 0xffffffff) + 2; }
		if (ma) { sprintf(b, ma > 1 ? L2("%d mises à jour", "Bambongwana %d") : L2("%d mise à jour", "Mbongwana %d"), ma); y = mc_paragraphe(256, y, b, 206, 1, 0xff4cc8e8) + 2; }
		mc_paragraphe(256, 176, L2("Seuls les fichiers qui vous manquent sont téléchargés. Le jeu de base et les sauvegardes ne sont jamais modifiés.", "Kaka bafichier oyo ozangi nde ekokita. Lisano mpe basauvegarde ebongwanaka te."), 206, 5, 0xff909090);
		hud_texte(470, 254, L2("Croix : ouvrir   Triangle : actualiser   Rond : retour", "Croix : fungola   Triangle : zongela   Rond : zonga"), 1, MC_GRIS, 2);
		if (bas & PSP_CTRL_CROSS) { mc_ecran = MC_LISTE; mc_sel = 0; mc_id[0] = 0; ap = bas = 0; }
		else if (bas & PSP_CTRL_CIRCLE) r = 1;
	} else {
		if (mc_id[0]) for (int i = 0; i < n; i++) if (!strcmp(contenus[l[i]].id, mc_id)) mc_sel = i;   /* on reste sur le même contenu quand la liste change */
		if (n) { if (bas & PSP_CTRL_UP) { mc_sel = (mc_sel + n - 1) % n; son_jouer(SON_VIDE, 0.3f, 0); } if (bas & PSP_CTRL_DOWN) { mc_sel = (mc_sel + 1) % n; son_jouer(SON_VIDE, 0.3f, 0); } }
		if (mc_sel >= n) mc_sel = n ? n - 1 : 0;
		mc_cadre(8, 40, 212, 206); int first = mc_sel > 4 ? mc_sel - 4 : 0; const char *act = "";
		for (int i = first; i < n && i < first + 6; i++) {
			int s = dl_statut(l[i]), y = 47 + (i - first) * 33; if (i == mc_sel) { hud_rect(8, y - 4, 212, 32, 0x706894b0); hud_rect(8, y - 4, 4, 32, ORANGE); }
			mc_coupe(18, y - 2, mc_nom(l[i]), 196, i == mc_sel ? 0xffffffff : 0xffd0d0d0);
			hud_disque(22, y + 18, 3, mc_couleur(s), mc_couleur(s)); snprintf(b, sizeof b, "%s%s", mc_etat(l[i], s), contenus[l[i]].type == CT_MISSION && dl_finie(contenus[l[i]].id) ? L2(", terminée", ", esili") : contenus[l[i]].active ? L2(", activé", ", epeli") : ""); mc_coupe(30, y + 11, b, 184, mc_couleur(s));
		}
		if (n > 6) { sprintf(b, "%d / %d", mc_sel + 1, n); hud_texte(212, 232, b, 1, 0xff808080, 2); }
		if (!n) { mc_paragraphe(18, 52, mc_cat == CT_NB_TYPES ? L2("Rien n'est encore installé.", "Eloko moko te etiami.") : !nb_contenus && mc_hors ? L2("Le catalogue n'a pas encore été reçu. Triangle : réessayer.", "Liste ekomi naino te. Triangle : meka lisusu.") : L2("Rien dans cette catégorie pour le moment.", "Eloko te awa sikoyo."), 194, 3, 0xffd0d0d0); mc_cadre(226, 40, 246, 206); }
		else {
			int k = l[mc_sel], s = dl_statut(k); strcpy(mc_id, contenus[k].id); mc_fiche(k, s);
			int gerer = s != ST_VERROUILLE && (contenus[k].installe > 0 || contenus[k].abime), prendre = !gerer && (s == ST_DISPONIBLE || s == ST_INTERROMPU || s == ST_TELECHARGE || (s == ST_MISE_A_JOUR && contenus[k].dans_jeu));
			act = gerer ? L2("Croix : choisir   ", "Croix : pona   ") : s == ST_INTERROMPU ? L2("Croix : reprendre   Carré : effacer   ", "Croix : koba   Carré : longola   ") : s == ST_TELECHARGE ? L2("Croix : installer   ", "Croix : tya   ") : prendre ? L2("Croix : télécharger   ", "Croix : kitisa   ") : "";
			if (bas & PSP_CTRL_CROSS) { if (contenu_occupe()) {} else if (gerer) mc_actions(k, s); else if (s == ST_TELECHARGE) mc_telecharger(k); else if (prendre) { mc_boite = MB_CONFIRMER; mc_choix = 0; } ap = 0; }
			else if ((bas & PSP_CTRL_SQUARE) && s == ST_INTERROMPU && !gerer && !contenu_occupe()) { contenu_oublier(k); contenu_libre_revoir(); }
		}
		snprintf(b, sizeof b, "%s%s", act, L2("Triangle : actualiser   Rond : retour", "Triangle : zongela   Rond : zonga")); hud_texte(470, 254, b, 1, MC_GRIS, 2);
		if (bas & PSP_CTRL_CIRCLE) { if (mc_direct) r = 1; else mc_ecran = MC_ACCUEIL; }
	}
	if ((bas & PSP_CTRL_TRIANGLE) && !contenu_occupe()) { contenu_actualiser(); mc_charge = 1; }
	/* ---- boîtes de dialogue */
	int k = contenu_trouver(mc_id), boite0 = mc_boite; if (mc_boite) hud_rect(0, 33, 480, 239, 0x90000000);
	if (mc_boite && mc_boite != MB_MESSAGE && k < 0) mc_boite = MB_RIEN;
	switch (mc_boite) {
	case MB_CONFIRMER: {
		mc_cadre(30, 64, 420, 146); hud_texte(240, 72, mc_mission ? L2("Cette ville n'est pas encore sur votre carte mémoire.", "Engumba oyo ezali naino te na carte mémoire.") : L2("Télécharger ce contenu ?", "Kokitisa eloko oyo ?"), 1, ORANGE, 1); hud_texte(240, 90, mc_nom(k), 1, 0xffffffff, 1);
		u32 v = contenu_reste(k); mc_taille(t, v); sprintf(b, mc_mission ? L2("La télécharger maintenant ? %s", "Kokitisa yango sikoyo ? %s") : L2("À télécharger : %s au plus", "Ekokita : %s"), t); hud_texte(240, 112, b, 1, 0xffffffff, 1);
		if (mc_libre != 0xffffffffu) { if (v / 1024 + 1024 > mc_libre) { hud_texte(240, 128, L2("Attention : la carte mémoire risque d'être trop pleine.", "Keba : carte mémoire ekoki kotonda."), 1, 0xff6060d0, 1); } else hud_texte(240, 128, L2("La place libre suffit.", "Esika ekoki."), 1, 0xffa0c8a0, 1); }
		hud_texte(240, 144, L2("Gardez la PSP allumée et proche du Wi-Fi.", "Tika PSP epela pene ya Wi-Fi."), 1, MC_GRIS, 1);
		int q = mc_oui_non(boite0 == MB_CONFIRMER ? ap : 0); if (q == 1) mc_telecharger(k); else if (q == 2) mc_boite = MB_RIEN; break; }
	case MB_PROGRES: mc_progres(dt, ap); break;
	case MB_ANNULER: {
		const char *o[3] = {L2("Continuer le téléchargement", "Koba"), L2("Mettre en pause (reprendre plus tard)", "Tika mwa moke (kokoba na nsima)"), L2("Annuler et effacer ce qui est reçu", "Tika mpe longola oyo ekiti")}; int act[3] = {1, 1, 1};
		mc_cadre(70, 80, 340, 110); hud_texte(240, 88, L2("Arrêter le téléchargement ?", "Kotika kokitisa ?"), 1, ORANGE, 1);
		if (ap & PSP_CTRL_UP) mc_choix = (mc_choix + 2) % 3; if (ap & PSP_CTRL_DOWN) mc_choix = (mc_choix + 1) % 3; liste_menu(100, 112, 22, o, act, 3, mc_choix, 0);
		if (!contenu_occupe()) mc_boite = MB_PROGRES;   /* fini pendant la question */
		else if (ap & PSP_CTRL_CIRCLE) mc_boite = MB_PROGRES;
		else if (ap & PSP_CTRL_CROSS) { if (mc_choix) contenu_arreter(mc_choix == 2); mc_boite = MB_PROGRES; } break; }
	case MB_MESSAGE:
		mc_cadre(24, 88, 432, 96); hud_texte(240, 100, mc_l[0], 1, 0xffffffff, 1); hud_texte(240, 120, mc_l[1], 1, 0xffd0d0d0, 1);
		hud_texte(240, 160, mc_apres && mc_mission < 0 ? L2("Croix : retour au mode en ligne", "Croix : zonga na en ligne") : mc_apres ? L2("Croix : jouer maintenant   Rond : plus tard", "Croix : beta sikoyo   Rond : na nsima") : L2("Croix ou Rond : retour", "Croix to Rond : zonga"), 1, MC_GRIS, 1);
		if (ap & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE)) { mc_boite = MB_RIEN; if (mc_apres && (ap & PSP_CTRL_CROSS) && k >= 0) { if (mc_mission) r = 3; else { mc_jouer = k; mc_neuf = 0; r = 2; } } } break;
	case MB_ACTIONS: {
		const char *o[8]; int act[8]; for (int i = 0; i < mc_na; i++) { act[i] = 1; switch (mc_act[i]) {
			case A_JOUER: o[i] = dl_etat(contenus[k].id, dl_reprises) ? L2("Reprendre la mission", "Koba mission") : L2("Jouer la mission", "Beta mission"); break; case A_RECOMMENCER: o[i] = L2("Recommencer au début", "Bandela na ebandeli"); break;
			case A_MAJ: o[i] = L2("Installer la mise à jour", "Tya mbongwana ya sika"); break; case A_REPARER: o[i] = L2("Réparer (seulement les fichiers abîmés)", "Bongisa (kaka oyo ebebi)"); break; case A_VERIFIER: o[i] = L2("Vérifier les fichiers", "Tala bafichier"); break;
			case A_ACTIVER: o[i] = contenus[k].active ? L2("Désactiver dans le jeu", "Boma na lisano") : L2("Activer dans le jeu", "Pelisa na lisano"); break; case A_RETOUR: o[i] = L2("Revenir à la version précédente", "Zonga na version ya kala"); break; default: o[i] = L2("Supprimer de la carte mémoire", "Longola na carte mémoire"); } }
		int h = 40 + mc_na * 20; mc_cadre(90, 140 - h / 2, 300, h); mc_coupe(110, 148 - h / 2, mc_nom(k), 260, ORANGE);
		if (boite0 == MB_ACTIONS) { if (ap & PSP_CTRL_UP) mc_choix = (mc_choix + mc_na - 1) % mc_na; if (ap & PSP_CTRL_DOWN) mc_choix = (mc_choix + 1) % mc_na; }
		liste_menu(116, 168 - h / 2, 20, o, act, mc_na, mc_choix, 0);
		if (ap & PSP_CTRL_CIRCLE) mc_boite = MB_RIEN;
		else if (ap & PSP_CTRL_CROSS) { const char *s, *e; int q; mc_boite = MB_RIEN; switch (mc_act[mc_choix]) {
			case A_JOUER: mc_jouer = k; mc_neuf = 0; r = 2; break; case A_RECOMMENCER: mc_jouer = k; mc_neuf = 1; r = 2; break;
			case A_MAJ: case A_REPARER: mc_telecharger(k); break; case A_VERIFIER: mc_boite = MB_ATTENTE; mc_t = 0; break; case A_SUPPRIMER: mc_boite = MB_SUPPRIMER; mc_choix = 1; break;
			case A_ACTIVER: q = contenu_activer(k, !contenus[k].active); if (q) { e = mc_erreur(q, &s); mc_message(e, s, 0); } else mc_message(contenus[k].active ? L2("Activé.", "Epeli.") : L2("Désactivé : les modèles d'origine reviennent.", "Ekufi : oyo ya ebandeli ezongi."), L2("Le changement apparaîtra au prochain lancement du jeu.", "Ekomonana ntango okofungola lisano lisusu."), 0); break;
			case A_RETOUR: q = contenu_retour(k); if (q) { e = mc_erreur(q, &s); mc_message(e, s, 0); } else { sprintf(b, L2("Version %d.%d remise en place.", "Version %d.%d ezongi."), contenus[k].installe / 1000, contenus[k].installe % 1000); mc_message(b, "", 0); } break; } }
		break; }
	case MB_ATTENTE:   /* relecture complète : quelques secondes, l'image se fige, donc on le dit avant */
		mc_cadre(90, 110, 300, 50); hud_texte(240, 126, L2("Vérification des fichiers...", "Kotala bafichier..."), 1, 0xffffffff, 1);
		if ((mc_t += dt) > 0.1f) { int q = contenu_verifier(k); mc_message(q ? L2("Un fichier est abîmé.", "Fichier moko ebebi.") : L2("Tous les fichiers sont intacts.", "Bafichier nyonso ezali malamu."), q ? L2("Choisissez Réparer : seul ce fichier sera repris.", "Pona Bongisa : kaka fichier wana ekokita.") : "", 0); } break;
	case MB_SUPPRIMER: {
		mc_cadre(30, 64, 420, 146); hud_texte(240, 72, L2("Supprimer ce contenu ?", "Kolongola eloko oyo ?"), 1, ORANGE, 1); hud_texte(240, 90, mc_nom(k), 1, 0xffffffff, 1); hud_texte(240, 116, L2("Votre progression est gardée.", "Bokoli na yo ebombami."), 1, 0xffd0d0d0, 1); hud_texte(240, 132, L2("Vous pourrez le télécharger de nouveau.", "Okoki kokitisa yango lisusu."), 1, 0xffd0d0d0, 1);
		int q = mc_oui_non(boite0 == MB_SUPPRIMER ? ap : 0); if (q) mc_boite = MB_RIEN; if (q == 1) { const char *s; int e = contenu_desinstaller(k); contenu_libre_revoir(); dl_rafraichir(); if (e) { const char *m = mc_erreur(e, &s); mc_message(m, s, 0); } else mc_message(L2("Contenu supprimé.", "Eloko elongwe."), "", 0); } break; }
	}
	if (mc_charge && !mc_boite) mc_chargement(dt);
	if (r) son_musique_pause(0);
	return r;
}
/* lance une mission installée ; renvoie 0, ou le message à afficher */
static const char *dl_lancer(int k, int neuf) {
	const char *e = dl_entrer(k); if (e) return e;
	menu_sous = 0; temps_scene = 0;
	if (!neuf && camp.etat_mission != MISSION_TERMINEE && (camp.morts & ~ETAPE_V16) > 0) { restaurer_checkpoint(); scene = S_JEU; char b[64]; sprintf(b, "Partie reprise : point de contrôle %d", camp.cp); annoncer(b, 4); }
	else { intro_mission = M_DL; scene = S_INTRO; }
	return 0;
}
