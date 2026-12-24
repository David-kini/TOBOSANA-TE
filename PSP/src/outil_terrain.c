/* outil_terrain.c (inclus par main.c avec -DTEST_ARENE) : où l'on peut aller à pied dans chaque ville du mode en ligne.
   Une case = 2 m ; un signe hexadécimal par case : passages ouverts vers +x (1), -x (2), +z (4), -z (8) ; 0 = jamais atteinte depuis le départ.
   Résultat : ms0:/terrain_<ville>.txt, lu par outils/essais_salle/terrains.py (terrains de duel, quartiers et data/goma_voies.bin). */
static void outil_terrain(void) {
	static u8 pas[160][160], vu[160][160]; static short file[25600][2]; static const int d[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
	camp.mission = M_LIGNE; en_ligne = 1;
	for (int v = 0; v < NB_VILLES; v++) {
		ville_choisir(v); nouvelle_partie(); if (li_villes[v].mission == 13) k12_lac = 1;
		memset(vu, 0, sizeof vu); memset(pas, 0, sizeof pas); int a = 0, b = 0, i0 = (int)(patrick->x / 2) + 80, j0 = (int)(patrick->z / 2) + 80;
		for (int r = 0; r < 60 && !b; r++) for (int q = 0; q < 8 && !b; q++) {   /* première case libre autour du départ */
			int i = i0 + (int)(sinf(q * PI / 4) * r), j = j0 + (int)(cosf(q * PI / 4) * r); float x = (i - 80) * 2, z = (j - 80) * 2, px = x, pz = z; monde_pousser(&px, &pz, 0.5f);
			if (fabsf(px - x) + fabsf(pz - z) < 0.02f) { vu[j][i] = 1; file[b][0] = i; file[b++][1] = j; }
		}
		while (a < b) { int i = file[a][0], j = file[a++][1];
			for (int q = 0; q < 4; q++) { int u = i + d[q][0], w = j + d[q][1]; if (u < 0 || w < 0 || u > 159 || w > 159) continue;
				int ok = 1; for (int s = 1; s <= 4 && ok; s++) { float x = ((i - 80) + d[q][0] * s / 4.0f) * 2, z = ((j - 80) + d[q][1] * s / 4.0f) * 2, px = x, pz = z; monde_pousser(&px, &pz, 0.5f); if (fabsf(px - x) + fabsf(pz - z) > 0.02f || (k12_lac && monde_sol(x, z) < LAC_Y - 0.4f)) ok = 0; }
				if (!ok) continue;
				pas[j][i] |= 1 << q; if (!vu[w][u]) { vu[w][u] = 1; file[b][0] = u; file[b++][1] = w; } } }
		char n[64]; sprintf(n, "ms0:/terrain_%d.txt", v); FILE *f = fopen(n, "w"); if (!f) return;
		fprintf(f, "ville %s %s depart %.1f %.1f cases %d\n", li_villes[v].nom, info[M_LIGNE].mkw, patrick->x, patrick->z, b);
		for (int j = 0; j < 160; j++) { for (int i = 0; i < 160; i++) fputc("0123456789abcdef"[pas[j][i]], f); fputc('\n', f); }
		Boite q; int nb = monde_boite(0, &q); for (int k = 0; k < nb; k++) { monde_boite(k, &q); fprintf(f, "B %.2f %.2f %.2f %.2f %.3f %.3f %.2f\n", q.cx, q.cz, q.hx, q.hz, q.c, q.s, q.h); }
		for (int j = 0; j < 160; j += 4) for (int i = 0; i < 160; i += 4) { int t = monde_troncs((i - 80) * 2, (j - 80) * 2, 8); if (t) fprintf(f, "T %d %d %d\n", (i - 80) * 2, (j - 80) * 2, t); }
		fprintf(f, "FIN\n"); fclose(f);
	}
	camp.mission = 1; en_ligne = 0; nouvelle_partie(); scene = S_TITRE;
}
