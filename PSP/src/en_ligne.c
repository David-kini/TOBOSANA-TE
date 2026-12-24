/* en_ligne.c (inclus dans main.c après les menus) : JOUER EN LIGNE.
   Étape 1 : des joueurs sur le même Wi-Fi se voient marcher dans Goma, sans tir ni ennemi, pour mesurer le délai et la fluidité.
   Réseau : lan.c ; règles d'une salle : salle.c. La campagne est mise de côté puis rendue telle quelle, comme pour le quartier d'essai. */
static LanVue lv; static Perso *li_autres; static int li_sel, li_menu, li_menu_sel, li_attente; static char li_msg[2][100];

static const char *li_fin(int f) {
	switch (f) {
	case FIN_PLEINE: return "La salle est pleine.";
	case FIN_VERSION: return "Vous n'avez pas la même version du jeu.";
	case FIN_SANS_REPONSE: return "La salle ne répond pas.";
	case FIN_FERMEE: return "La salle a été fermée par son créateur.";
	}
	return "La connexion avec la salle est perdue.";
}
static void li_message(const char *a, const char *b) { snprintf(li_msg[0], 100, "%s", a); snprintf(li_msg[1], 100, "%s", b ? b : ""); }
static void ligne_ouvrir(void) { li_sel = 0; li_attente = 0; li_msg[0][0] = 0; lan_ouvrir(); scene = S_LIGNE; temps_scene = 0; }

static void ligne_entrer(void) {   /* la carte se charge ; le fil réseau garde la place pendant ce temps */
	camp_avant = camp; camp.mission = M_LIGNE; camp.etat_mission = MISSION_EN_COURS; en_ligne = 1; li_menu = 0; k12_etape_depart = 0;
	nouvelle_partie();
	int k = lv.moi; float x0 = patrick->x, z0 = patrick->z;   /* les arrivants se placent devant le créateur, tournés vers lui */
	if (k > 0) { patrick->x = x0 + (k == 1 ? 0 : k == 2 ? 2.5f : -2.5f); patrick->z = z0 + 4.5f; patrick->a = PI; monde_pousser(&patrick->x, &patrick->z, 0.5f); patrick->y = monde_sol(patrick->x, patrick->z); }
	li_autres = &persos[nb_persos];
	for (int i = 0; i < SALLE_MAX; i++) {   /* une place par joueur ; hors de la carte tant qu'il n'est pas là */
		Perso *p = &persos[nb_persos++]; memset(p, 0, sizeof *p); p->type = T_FARDC; p->m = fardc_ok ? &mod_fardc : &mod_m23; p->x = 5000; p->pv = 100; p->k_invuln = 1; p->clip = p->clip_ant = cs_fardc.arme;
	}
	scene = S_JEU; temps_scene = 0;
}
static void ligne_quitter(void) {   /* retour à la liste des salles */
	lan_quitter(); camp = camp_avant; en_ligne = 0; scene = S_LIGNE; temps_scene = 0; li_attente = 0; li_sel = 0;
}
static void ligne_fermer(void) { lan_fermer(); scene = S_TITRE; temps_scene = 0; menu_sous = 0; }

static void ecran_ligne(u32 ap) {   /* choix d'une salle */
	lan_lire(&lv); hud_debut(); fond_sombre(0xd8); hud_texte(240, 16, "JOUER EN LIGNE", 2, ORANGE, 1);
	if (li_msg[0][0]) {
		message_boite(li_msg[0], li_msg[1]);
		if (ap & (PSP_CTRL_CROSS | PSP_CTRL_CIRCLE)) { li_msg[0][0] = 0; if (lv.etat != LAN_PRET) ligne_fermer(); }
		return;
	}
	if (lv.etat == LAN_ERREUR) { const char *suite, *e = mc_erreur(lv.erreur, &suite); int reglage = lv.erreur == RES_WIFI_COUPE || lv.erreur == RES_PROFIL; li_message(e, reglage ? suite : "Vérifiez le Wi-Fi puis réessayez."); lan_fermer(); return; }
	if (ap & PSP_CTRL_CIRCLE) { if (li_attente) { lan_quitter(); li_attente = 0; } else { ligne_fermer(); return; } }
	if (lv.etat != LAN_PRET) { hud_texte(240, 128, "Connexion au Wi-Fi...", 1, 0xffffffff, 1); hud_texte(240, 238, "Rond : retour", 1, 0xffb0b0b0, 1); return; }
	if (li_attente) {
		if (lv.phase == CL_DEDANS) { li_attente = 0; ligne_entrer(); return; }
		if (lv.phase == CL_FINI) { li_attente = 0; li_message(li_fin(lv.fin), lv.fin == FIN_VERSION ? "Installez la même version sur les deux téléphones." : 0); lan_quitter(); return; }
		hud_texte(240, 128, "Entrée dans la salle...", 1, 0xffffffff, 1); hud_texte(240, 238, "Rond : annuler", 1, 0xffb0b0b0, 1); return;
	}
	int n = 1 + lv.nl; if (li_sel >= n) li_sel = n - 1;
	#ifdef TEST_LIGNE   /* essai : ms0:/hote.txt présent = il crée la salle, sinon il entre dans la première qu'il voit */
	{ static int fait; FILE *f = fait ? 0 : fopen("ms0:/hote.txt", "r"); if (f) fclose(f); if (!fait && (f || lv.nl) && temps_scene > 3) { fait = 1; li_sel = f ? 0 : 1; ap |= PSP_CTRL_CROSS; } }
	#endif
	if (ap & PSP_CTRL_UP) { li_sel = (li_sel + n - 1) % n; son_jouer(SON_VIDE, 0.3f, 0); }
	if (ap & PSP_CTRL_DOWN) { li_sel = (li_sel + 1) % n; son_jouer(SON_VIDE, 0.3f, 0); }
	for (int i = 0; i < n; i++) {
		int y = i ? 90 + i * 20 : 54; char b[96]; const Annonce *a = i ? &lv.l[i - 1] : 0;
		hud_rect(70, y - 3, 340, 18, i == li_sel ? 0xb04c54b0 : 0x90101010);
		if (!a) strcpy(b, "CRÉER UNE SALLE"); else sprintf(b, "Salle de %s", a->nom);
		hud_texte(82, y, b, 1, i == li_sel ? 0xffffffff : 0xffc8c8c8, 0);
		if (a) { if (a->version != SALLE_VERSION) strcpy(b, "autre version"); else if (a->nb >= a->max) strcpy(b, "pleine"); else sprintf(b, "%d / %d joueurs", a->nb, a->max); hud_texte(398, y, b, 1, 0xffd0d0d0, 2); }
	}
	hud_texte(70, 84, "Salles ouvertes sur ce Wi-Fi :", 1, ORANGE, 0);
	if (!lv.nl) { char b[24] = "Recherche"; for (int i = (int)(temps_scene * 2) % 4; i > 0; i--) strcat(b, "."); hud_texte(82, 112, b, 1, 0xffb0b0b0, 0); }
	{ char b[80]; sprintf(b, "Vous : %s   Adresse : %s", lv.nom, lv.ip[0] ? lv.ip : "inconnue"); hud_texte(240, 222, b, 1, 0xff909090, 1); }
	hud_texte(240, 238, li_sel ? "Croix : rejoindre   Rond : retour" : "Croix : créer   Rond : retour", 1, 0xffb0b0b0, 1);
	if (ap & (PSP_CTRL_CROSS | PSP_CTRL_START)) { li_attente = 1; if (li_sel) lan_entrer(&lv.l[li_sel - 1]); else lan_creer(); }
}

/* une fois par image, avant les déplacements : donne notre position, place les autres. Renvoie 0 si la partie est finie. */
static int ligne_maj(float dt) {
	Etat e = {patrick->x, patrick->z, patrick->a, tangage, patrick->vit, patrick->vit > 4.5f ? ANIM_COURSE : patrick->vit > 0.3f ? ANIM_MARCHE : ANIM_ARRET, accroupi, 1};
	lan_position(&e); lan_lire(&lv);
	#ifdef TEST_LIGNE
	if (lv.phase != CL_DEDANS) { FILE *f = fopen("ms0:/ligne.txt", "a"); if (f) { fprintf(f, "FIN phase=%d fin=%d hote=%d t=%.1f\n", lv.phase, lv.fin, lv.hote, temps_scene); fclose(f); } }
	#endif
	if (lv.phase != CL_DEDANS) { li_message(li_fin(lv.fin), "La campagne n'a pas changé."); ligne_quitter(); return 0; }
	for (int k = 0; k < SALLE_MAX; k++) {
		Perso *p = &li_autres[k]; if (!lv.j[k].visible) { p->x = 5000; continue; }
		const Etat *q = &lv.j[k].e; float px = p->x, pz = p->z; int neuf = px > 4000;
		p->x = p->ox = q->x; p->z = p->oz = q->z; p->a = q->a; p->vit = q->vit; float h = monde_sol(p->x, p->z);
		if (neuf) { p->y = h; p->acc = q->accroupi; } else { float r = dt * 12 > 1 ? 1 : dt * 12; p->y += (h - p->y) * r; p->acc += ((q->accroupi ? 1.0f : 0.0f) - p->acc) * (dt * 8 > 1 ? 1 : dt * 8); }
		jouer(p, q->anim == ANIM_COURSE ? cs_fardc.course : q->anim == ANIM_MARCHE ? cs_fardc.marche : cs_fardc.arme);
		float v = q->anim == ANIM_COURSE ? q->vit / 5.0f : q->anim == ANIM_MARCHE ? q->vit / 1.6f : 1.0f;
		if (!neuf && q->anim == ANIM_MARCHE && (p->x - px) * sinf(p->a) + (p->z - pz) * cosf(p->a) < -0.002f) v = -v * 0.8f;   /* il recule */
		p->t += dt * v; if (p->t < 0) p->t += clip_duree(p->m, p->clip);
		if (p->melange > 0) { p->melange -= dt * 3.6f; p->t_ant += dt; }
	}
	return 1;
}
#ifdef TEST_LIGNE   /* essai : un pilote marche à la place du joueur (celui de la salle attend 25 s) ; mesures dans ms0:/ligne.txt */
static void ligne_pilote(SceCtrlData *pad, float dt) {
	FILE *f; static float t, saut[SALLE_MAX], ax[SALLE_MAX], az[SALLE_MAX]; static int im, s_ant; static float dt_max;
	if (temps_scene < dt * 1.5f) t = 0;
	t += dt; im++; if (dt > dt_max) dt_max = dt;
	float c = fmodf(t, 16); int bouge = t > (lv.hote ? 25 : 5);
	if (bouge && c < 13) { pad->Ly = c < 6 ? 70 : 0; patrick->a += dt * (c < 6 ? 0.45f : 0.8f); }   /* marche, course, puis arrêt */
	if (bouge) accroupi = c > 14;
	for (int k = 0; k < SALLE_MAX; k++) {   /* accélération d'une image à l'autre des autres joueurs : un à-coup se voit ici */
		Perso *p = &li_autres[k]; if (!lv.j[k].visible) { ax[k] = az[k] = 0; continue; }
		static float px[SALLE_MAX], pz[SALLE_MAX]; float vx = (p->x - px[k]) / dt, vz = (p->z - pz[k]) / dt, d = sqrtf((vx - ax[k]) * (vx - ax[k]) + (vz - az[k]) * (vz - az[k])) * dt;
		px[k] = p->x; pz[k] = p->z; if (ax[k] != 0 || az[k] != 0) if (d > saut[k] && d < 100) saut[k] = d;
		ax[k] = vx; az[k] = vz;
	}
	if ((int)t != s_ant) {
		s_ant = (int)t; f = fopen("ms0:/ligne.txt", "a");
		if (f) {
			fprintf(f, "%3d s moi=%d phase=%d nb=%d images=%d pire_image=%.0fms ping=%.0f pertes=%d moi(%.1f %.1f)", s_ant, lv.moi, lv.phase, lv.nb, im, dt_max * 1000, lv.ping, lv.pertes, patrick->x, patrick->z);
			for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].visible) { fprintf(f, " | j%d(%.1f %.1f) saut=%.2fm", k, li_autres[k].x, li_autres[k].z, saut[k]); saut[k] = 0; }
			fprintf(f, "\n"); fclose(f);
		}
		im = 0; dt_max = 0;
	}
}
#endif
static void ligne_hud(u32 ap) {
	hud_debut(); char b[96];
	int n = 0; for (int k = 0; k < SALLE_MAX; k++) n += lv.j[k].la;
	hud_rect(8, 8, 150, 16 + 13 * n, 0x80101010); hud_rect(8, 8, 2, 16 + 13 * n, ORANGE); hud_texte(16, 10, lv.hote ? "VOTRE SALLE" : "SALLE", 1, ORANGE, 0);
	for (int k = 0, y = 23; k < SALLE_MAX; k++) if (lv.j[k].la) { sprintf(b, "%s%s%s", lv.j[k].nom, k == lv.moi ? " (vous)" : "", k != lv.moi && !lv.j[k].visible ? " : arrive..." : ""); hud_texte(16, y, b, 1, k == lv.moi ? 0xffffffff : 0xff90d8b0, 0); y += 13; }
	if (lv.ping < 0 || lv.hote) sprintf(b, "%.0f images/s", ips_lisse); else sprintf(b, "Délai %.0f ms   Pertes %d %%   %.0f images/s", lv.ping, lv.pertes, ips_lisse);
	hud_texte(472, 10, b, 1, 0xffffffff, 2);
	for (int k = 0; k < SALLE_MAX; k++) if (lv.j[k].visible) {   /* nom au-dessus de la tête */
		Perso *p = &li_autres[k]; int sx, sy; float d = sqrtf((p->x - cam_x) * (p->x - cam_x) + (p->z - cam_z) * (p->z - cam_z)); if (d < 1.2f || !projeter(p->x, p->y + 2.05f - 0.45f * p->acc, p->z, &sx, &sy) || sx < 0 || sx > 480 || sy < 0 || sy > 260) continue;
		if (d < 12) strcpy(b, lv.j[k].nom); else sprintf(b, "%s  %.0f m", lv.j[k].nom, d); hud_texte(sx, sy - 12, b, 1, 0xff90d8b0, 1);
	}
	if (lv.hote && n < 2) { hud_rect(70, 214, 340, 36, 0x90101010); hud_texte(240, 217, "Votre salle est ouverte. En attente d'un ami...", 1, 0xffffffff, 1); hud_texte(240, 232, "Même Wi-Fi, puis : JOUER EN LIGNE, « Salle de ... »", 1, 0xffd0d0d0, 1); }
	else if (temps_scene < 7 && !li_menu) hud_texte(240, 250, "Stick : marcher   Carré / Rond : tourner   START : quitter", 1, 0xffe0e0e0, 1);
	if (li_menu) {   /* la partie continue derrière ce menu */
		static const char *t[2] = {"REPRENDRE", "QUITTER LA SALLE"}; static const int act[2] = {1, 1};
		if (ap & (PSP_CTRL_UP | PSP_CTRL_DOWN)) li_menu_sel ^= 1;
		hud_rect(130, 90, 220, 84, 0xe0201810); hud_rect(130, 90, 220, 2, ORANGE); liste_menu(160, 106, 21, t, act, 2, li_menu_sel, 0);
		if (lv.hote && li_menu_sel) hud_texte(240, 152, "La salle fermera pour tous.", 1, 0xffb0b0b0, 1);
		if (li_menu == 1) li_menu = 2;   /* l'appui qui a ouvert le menu ne compte pas */
		else if (ap & (PSP_CTRL_CIRCLE | PSP_CTRL_START)) li_menu = 0;
		else if (ap & PSP_CTRL_CROSS) { li_menu = 0; if (li_menu_sel) ligne_quitter(); }
	}
}
