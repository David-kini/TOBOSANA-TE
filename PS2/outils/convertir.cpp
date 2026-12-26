/* convertir.cpp : fichiers du jeu PSP -> fichiers PS2. Les triangles deviennent des bandes, rangées en paquets que le contrôleur DMA envoie tels quels au VU1.
   convertir carte entree.mkw sortie.mkv ; convertir modele entree.mkm dossier_sortie (modele + clips + textures, nommés par leur contenu : rien n'est en double) */
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>
#include <unordered_map>
#include <vector>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef int16_t s16; typedef uint64_t u64;
using std::vector; using std::string;
static vector<u8> D; static size_t O;
template <class T> static T lire() { T t; memcpy(&t, &D[O], sizeof t); O += sizeof t; return t; }
static const u8 *sauter(size_t n) { const u8 *p = &D[O]; O += n; return p; }
static void ouvrir(const char *c) { FILE *f = fopen(c, "rb"); if (!f) { perror(c); exit(1); } fseek(f, 0, SEEK_END); D.resize(ftell(f)); rewind(f); if (fread(D.data(), 1, D.size(), f) != D.size()) exit(1); fclose(f); O = 0; }
struct Sortie { vector<u8> b;
	template <class T> void ecrire(const T &t) { const u8 *p = (const u8 *)&t; b.insert(b.end(), p, p + sizeof t); }
	void octets(const void *p, size_t n) { b.insert(b.end(), (const u8 *)p, (const u8 *)p + n); }
	void aligner(size_t a) { while (b.size() % a) b.push_back(0); }
	template <class T> void poser(size_t o, const T &t) { memcpy(&b[o], &t, sizeof t); }
	void garder(const string &c) { FILE *f = fopen(c.c_str(), "wb"); if (!f) { perror(c.c_str()); exit(1); } fwrite(b.data(), 1, b.size(), f); fclose(f); } };

/* ---- bandes de triangles : le sens n'a pas d'importance (la PS2 dessine les deux côtés) */
struct Som { s16 p[3]; s16 uv[2]; u32 c; signed char n[4]; u8 w[4], os[4]; bool operator==(const Som &o) const { return !memcmp(this, &o, sizeof(Som)); } };
struct HSom { size_t operator()(const Som &s) const { u64 h = 1469598103934665603ull; const u8 *p = (const u8 *)&s; for (size_t i = 0; i < sizeof s; i++) h = (h ^ p[i]) * 1099511628211ull; return h; } };
struct Bandes { vector<Som> s; vector<u8> cache; };   /* cache : 1 = ce sommet ne ferme pas de triangle */
static long st_tris, st_soms;
static Bandes bander(const vector<Som> &tri) {
	std::unordered_map<Som, int, HSom> idx; vector<Som> v; vector<int> t; 
	for (size_t i = 0; i + 2 < tri.size(); i += 3) { int k[3]; for (int j = 0; j < 3; j++) { auto r = idx.emplace(tri[i + j], (int)v.size()); if (r.second) v.push_back(tri[i + j]); k[j] = r.first->second; }
		if (!memcmp(v[k[0]].p, v[k[1]].p, 6) || !memcmp(v[k[1]].p, v[k[2]].p, 6) || !memcmp(v[k[0]].p, v[k[2]].p, 6)) continue;
		t.insert(t.end(), k, k + 3); }
	int nt = t.size() / 3; st_tris += nt; std::unordered_map<u64, vector<int>> ar; auto cle = [](int a, int b) { return a < b ? (u64)a << 32 | b : (u64)b << 32 | a; };
	vector<vector<int>> par(v.size());
	for (int i = 0; i < nt; i++) for (int j = 0; j < 3; j++) { ar[cle(t[i * 3 + j], t[i * 3 + (j + 1) % 3])].push_back(i); par[t[i * 3 + j]].push_back(i); }
	vector<u8> pris(nt, 0); vector<int> marque(nt, 0); int tour = 0; Bandes r;
	auto suivre = [&](int a, int b, vector<int> &o) { int n = 0; for (;;) { auto it = ar.find(cle(a, b)); int q = -1, md = 99; for (int x : it->second) if (!pris[x] && marque[x] != tour) { int d = 0; for (int j = 0; j < 3; j++) for (int y : ar[cle(t[x * 3 + j], t[x * 3 + (j + 1) % 3])]) d += !pris[y]; if (d < md) { md = d; q = x; } }
			if (q < 0) return n; marque[q] = tour; int c = t[q * 3] ^ t[q * 3 + 1] ^ t[q * 3 + 2] ^ a ^ b; o.push_back(c); a = b; b = c; n++; } };
	int reste = nt, fin = -1; vector<int> ordre(nt); for (int i = 0; i < nt; i++) ordre[i] = i;
	auto libres = [&](int x) { int d = 0; for (int j = 0; j < 3; j++) for (int y : ar[cle(t[x * 3 + j], t[x * 3 + (j + 1) % 3])]) d += y != x && !pris[y]; return d; };
	int cur = 0;
	while (reste) {
		int dep = -1, impose = 0;
		if (fin >= 0) for (int x : par[fin]) if (!pris[x]) { dep = x; impose = 1; break; }
		if (dep < 0) { while (pris[ordre[cur]]) cur++; int md = 99; for (int i = cur, vu = 0; i < nt && vu < 64; i++) if (!pris[ordre[i]]) { vu++; int d = libres(ordre[i]); if (d < md) { md = d; dep = ordre[i]; if (!d) break; } } }
		vector<int> meilleur; int *q = &t[dep * 3];
		for (int m = 0; m < 3; m++) for (int inv = 0; inv < 2; inv++) {
			int a = q[(m + 1) % 3], b = q[m], c = q[(m + 2) % 3]; if (inv) std::swap(a, c); if (impose && a != fin) continue;
			tour++; marque[dep] = tour; vector<int> av = {a, b, c}, ar2; suivre(b, c, av); if (!impose) suivre(b, a, ar2);
			vector<int> tout(ar2.rbegin(), ar2.rend()); tout.insert(tout.end(), av.begin(), av.end()); if (tout.size() > meilleur.size()) meilleur = tout; }
		/* marquer les triangles de la bande retenue */
		for (size_t i = 2; i < meilleur.size(); i++) { int a = meilleur[i - 2], b = meilleur[i - 1], c = meilleur[i]; int ok = 0; for (int x : ar[cle(a, b)]) if (!pris[x] && (t[x * 3] ^ t[x * 3 + 1] ^ t[x * 3 + 2] ^ a ^ b) == c) { pris[x] = 1; reste--; ok = 1; break; } if (!ok) { fprintf(stderr, "bande incohérente\n"); exit(1); } }
		for (size_t i = impose ? 1 : 0; i < meilleur.size(); i++) { r.s.push_back(v[meilleur[i]]); r.cache.push_back(i < 2); }
		fin = meilleur.back();
	}
	return r;
}
enum { F_V2_16 = 5, F_V3_16 = 9, F_V4_8 = 14, F_V4_5 = 15 };
static u16 c5551(u32 c) { auto q = [](int v) { v = (v * 31 + 127) / 255; return v; }; return q(c & 255) | q(c >> 8 & 255) << 5 | q(c >> 16 & 255) << 10 | 0x8000; }
/* genre 0 : décor 5551 ; 1 : décor 8888 (couleurs déjà à l'échelle du GS) ; 2 : peau 2 poids ; 3 : peau 4 poids */
static int empaqueter(Sortie &o, const vector<Som> &tri, int genre) {   /* renvoie le nombre de quadruples */
	Bandes b = bander(tri); o.aligner(16); size_t deb = o.b.size(); int max = genre < 2 ? 76 : genre == 2 ? 56 : 52, wl = genre < 2 ? 3 : genre == 2 ? 5 : 6; size_t i = 0;
	while (i < b.s.size()) {
		vector<Som> s; vector<u8> k; if (!b.cache[i]) { s.push_back(b.s[i - 2]); s.push_back(b.s[i - 1]); k = {1, 1}; } else if (i && i + 1 < b.s.size() && b.cache[i] && !b.cache[i + 1]) { s.push_back(b.s[i - 1]); k = {1}; }   /* bande coupée entre deux lots */
		while (i < b.s.size() && (int)s.size() < max) { s.push_back(b.s[i]); k.push_back(b.cache[i]); i++; }
		while ((int)k.size() > 0 && k.back() && i < b.s.size() && (int)s.size() == max) { s.pop_back(); k.pop_back(); i--; }   /* pas de début de bande perdu en fin de lot */
		while (s.size() & 3) { s.push_back(s.back()); k.push_back(1); }
		int n = s.size(); st_soms += n;
		auto un = [&](int f, int a, int ns) { o.ecrire<u32>(0x60000000 | f << 24 | n << 16 | 0x8000 | (ns ? 0x4000 : 0) | a); };
		o.ecrire<u32>(0x01000100 | wl); un(F_V3_16, 0, 0); for (auto &x : s) o.octets(x.p, 6);
		int a = 1; if (genre >= 2) { un(F_V4_8, a++, 0); for (auto &x : s) o.octets(x.n, 4); }
		un(F_V2_16, a++, 0); for (int j = 0; j < n; j++) { o.ecrire<s16>((s[j].uv[0] & ~1) | k[j]); o.ecrire<s16>(s[j].uv[1]); }
		if (genre == 1) { un(F_V4_8, a++, 1); for (auto &x : s) o.ecrire<u32>(x.c); } else { un(F_V4_5, a++, 0); for (auto &x : s) o.ecrire<u16>(c5551(x.c)); }
		if (genre >= 2) { un(F_V4_8, a++, 1); for (auto &x : s) { u8 w[4] = {x.w[0], x.w[1], x.w[2], x.w[3]}; if (genre == 2) { w[2] = 16 + 4 * x.os[0]; w[3] = 16 + 4 * x.os[1]; } o.octets(w, 4); } }
		if (genre == 3) { un(F_V4_8, a++, 1); for (auto &x : s) { u8 w[4]; for (int j = 0; j < 4; j++) w[j] = 16 + 4 * x.os[j]; o.octets(w, 4); } }
		o.ecrire<u32>(0x04000000 | n); o.ecrire<u32>(0x17000000);
	}
	o.aligner(16); return (o.b.size() - deb) / 16;
}
static s16 q16(float v) { float r = roundf(v); if (r > 32767) r = 32767; if (r < -32767) r = -32767; return (s16)r; }

/* ---- textures */
struct Texture { int w, h, niv, dr; const u8 *clut, *px; int taille; };
static Texture lire_tex(int carree) { Texture t; t.w = lire<u16>(); t.h = lire<u16>(); t.niv = lire<u16>(); t.dr = lire<u16>(); if (carree) t.h = t.w; t.clut = sauter(1024); t.px = &D[O]; t.taille = 0; for (int l = 0; l < t.niv; l++) t.taille += (t.w >> l) * (t.h >> l); O += t.taille; return t; }
static int niveaux(const Texture &t, int &taille) { int n = t.niv; while (n > 1 && ((t.w >> (n - 1)) < 16 || (t.h >> (n - 1)) < 16)) n--; if (n > 4) n = 4; taille = 0; for (int l = 0; l < n; l++) taille += (t.w >> l) * (t.h >> l); return n; }

/* ---- cartes */
struct Vf { float u, v; u32 c; float p[3]; };
static void carte(const char *e, const char *s) {
	ouvrir(e); char tag[4]; memcpy(tag, sauter(4), 4); int v4 = !memcmp(tag, "MKW4", 4), v3 = v4 || !memcmp(tag, "MKW3", 4);
	u32 nm = lire<u32>(); float x0 = lire<float>(), z0 = lire<float>(), pas = lire<float>(); u32 n = lire<u32>(), cm = 8, mh = 0; if (v4) { cm = lire<u32>(); mh = lire<u32>(); }
	const float *haut = (const float *)sauter(4 * n * n); const u8 *herbe = v4 ? sauter((n - 1) * (n - 1)) : 0;
	vector<Texture> tx(lire<u32>()); for (auto &t : tx) t = lire_tex(0);
	/* en-tête : 32 mots, positions des tableaux dans le fichier */
	Sortie o; enum { H_NM = 1, H_X0, H_Z0, H_PAS, H_N, H_CM, H_MH, H_V4, H_NTEX, H_HAUT, H_HERBE, H_COUL, H_TEX, H_MORC, H_GROUPES, H_NG, H_NHOR, H_HOR, H_NBOI, H_BOI, H_NCER, H_CER, H_NPT, H_PT, H_TAILLE };
	o.b.resize(128); auto H = [&](int i, auto v) { o.poser(i * 4, v); }; memcpy(&o.b[0], "MKV1", 4);
	H(H_NM, nm); H(H_X0, x0); H(H_Z0, z0); H(H_PAS, pas); H(H_N, n); H(H_CM, cm); H(H_MH, mh); H(H_V4, v4); H(H_NTEX, (u32)tx.size());
	/* hauteurs en 16 bits au cinquantième de centimètre près si possible : on garde les flottants, ils servent partout */
	o.aligner(16); H(H_HAUT, (u32)o.b.size()); o.octets(haut, 4 * n * n); if (herbe) { H(H_HERBE, (u32)o.b.size()); o.octets(herbe, (n - 1) * (n - 1)); }
	o.aligner(16); H(H_TEX, (u32)o.b.size()); size_t ot = o.b.size(); o.b.resize(ot + 16 * tx.size());
	for (size_t i = 0; i < tx.size(); i++) { o.aligner(64); int ta, nv = niveaux(tx[i], ta); u16 h[4] = {(u16)tx[i].w, (u16)tx[i].h, (u16)nv, (u16)tx[i].dr}; memcpy(&o.b[ot + 16 * i], h, 8); o.poser(ot + 16 * i + 8, (u32)o.b.size()); o.octets(tx[i].clut, 1024); o.octets(tx[i].px, ta); }
	int nmc = (int)(sqrtf((float)nm) + 0.5f); vector<u32> coul(n * n, 0xff808080);
	struct M { float c[4]; u32 g0, ng; u32 sol[4]; u32 solq[4]; float ech; u32 r; }; struct G { s16 mat, lod; u32 paq, qwc; float eu, dens; float gx, gz; u32 genre; };
	vector<M> ms(nm); vector<G> gs; o.aligner(16); float extmax = 0;
	long ov = 0, onv = 0;
	for (u32 i = 0; i < nm; i++) {
		M &m = ms[i]; memcpy(m.c, sauter(16), 16); int nsv = lire<u16>(), nsi = lire<u16>(); u32 ng = lire<u32>(); u16 part[4] = {}; if (v4) memcpy(part, sauter(8), 8);
		const Vf *sv = (const Vf *)sauter(sizeof(Vf) * nsv); const u16 *si = (const u16 *)sauter(2 * nsi + (nsi & 1 ? 2 : 0));
		struct Gr { vector<Vf> v; }; std::map<std::pair<int, int>, Gr> gr; vector<std::pair<int, int>> ordre;
		for (u32 k = 0; k < ng; k++) { u32 h = lire<u32>(), nb = lire<u32>(); int mat = h & 0xffff, lod = v3 ? h >> 16 & 0x7fff : 0; auto cl = std::make_pair(mat, lod); if (!gr.count(cl)) ordre.push_back(cl); auto &g = gr[cl];
			if (v3 && h & 0x80000000) { float uv = lire<float>(); struct C { s16 u, v; u16 c; s16 p[3]; }; const C *c = (const C *)sauter(sizeof(C) * nb); float s = m.c[3] / 32768.0f;
				for (u32 j = 0; j < nb; j++) { u32 q = c[j].c; g.v.push_back({c[j].u / 32768.0f * uv, c[j].v / 32768.0f * uv, 0xff000000 | (q & 31) * 255 / 31 | (q >> 5 & 63) * 255 / 63 << 8 | (q >> 11) * 255 / 31 << 16, {m.c[0] + c[j].p[0] * s, m.c[1] + c[j].p[1] * s, m.c[2] + c[j].p[2] * s}}); } }
			else { const Vf *v = (const Vf *)sauter(sizeof(Vf) * nb); g.v.insert(g.v.end(), v, v + nb); } }
		/* une grille commune pour toute la carte : deux morceaux voisins se touchent exactement */
		float ext = 0; for (auto &g : gr) for (auto &v : g.second.v) for (int k = 0; k < 3; k++) ext = std::max(ext, fabsf(v.p[k] - m.c[k])); for (int j = 0; j < nsv; j++) for (int k = 0; k < 3; k++) ext = std::max(ext, fabsf(sv[j].p[k] - m.c[k]));
		float ech = 1 / 1024.0f; while (ext + 1 > ech * 32767) ech *= 2; extmax = std::max(extmax, ext); float ce[3] = {roundf(m.c[0]), roundf(m.c[1]), roundf(m.c[2])};
		auto faire = [&](const vector<Vf> &v, int mat, int genre, G &g) {
			double um = 0, vm = 0; for (auto &x : v) { um += x.u; vm += x.v; } um = round(um / v.size()); vm = round(vm / v.size()); double mx = 1e-6, a3 = 0, a2 = 0; for (auto &x : v) mx = std::max({mx, fabs(x.u - um), fabs(x.v - vm)}); float eu = mx / 32700;
			vector<Som> t; for (auto &x : v) { Som q; memset(&q, 0, sizeof q); for (int k = 0; k < 3; k++) q.p[k] = q16((x.p[k] - ce[k]) / ech); q.uv[0] = q16((x.u - um) / eu) & ~1; q.uv[1] = q16((x.v - vm) / eu); if (!mat) q.uv[0] = q.uv[1] = 0;
				u32 a = ((x.c >> 24) + 1) >> 1; q.c = genre == 1 ? (mat ? (x.c >> 1 & 0x7f7f7f) : (x.c & 0xffffff)) | a << 24 : (u32)c5551(x.c), q.c = genre == 1 ? q.c : ((q.c & 31) * 255 / 31 | (q.c >> 5 & 31) * 255 / 31 << 8 | (q.c >> 10 & 31) * 255 / 31 << 16); t.push_back(q); }
			for (size_t j = 0; j + 2 < v.size(); j += 3) { const Vf *q = &v[j]; double a[3], b[3], c[3]; for (int k = 0; k < 3; k++) { a[k] = q[1].p[k] - q[0].p[k]; b[k] = q[2].p[k] - q[0].p[k]; } c[0] = a[1] * b[2] - a[2] * b[1]; c[1] = a[2] * b[0] - a[0] * b[2]; c[2] = a[0] * b[1] - a[1] * b[0]; a3 += sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]); a2 += fabs((q[1].u - q[0].u) * (q[2].v - q[0].v) - (q[2].u - q[0].u) * (q[1].v - q[0].v)); }
			g.mat = mat; g.eu = eu; g.gx = um; g.gz = vm; g.genre = genre; g.dens = mat && mat <= (int)tx.size() && a3 > 0 ? sqrt(a2 * tx[mat - 1].w * tx[mat - 1].h / a3) : 0; if (mat && g.dens < 1) g.dens = 1;
			o.aligner(16); g.paq = o.b.size(); g.qwc = empaqueter(o, t, genre); };
		m.g0 = gs.size(); m.ech = ech; m.r = 0;
		/* sol : près terre, près herbe, loin terre, loin herbe (cartes MKW4) ; sinon près = sol à 2 m, loin = grille du fichier */
		vector<Vf> so[4]; if (v4) { int d = 0; for (int k = 0; k < 4; k++) { for (int j = 0; j < part[k]; j++) so[k].push_back(sv[si[d + j]]); d += part[k]; } }
		else { for (int j = 0; j < nsi; j++) so[2].push_back(sv[si[j]]); const int F = 17; vector<Vf> f(F * F); auto sol = [&](float x, float z) { float fx = (x - x0) / pas, fz = (z - z0) / pas; int i = std::min(std::max((int)fx, 0), (int)n - 2), j = std::min(std::max((int)fz, 0), (int)n - 2); float u = std::min(std::max(fx - i, 0.f), 1.f), v = std::min(std::max(fz - j, 0.f), 1.f), a = haut[j * n + i], b = haut[j * n + i + 1], c = haut[(j + 1) * n + i], d = haut[(j + 1) * n + i + 1]; return u + v <= 1 ? a + (b - a) * u + (c - a) * v : d + (c - d) * (1 - u) + (b - d) * (1 - v); };
			for (int j = 0; j < F; j++) for (int i2 = 0; i2 < F; i2++) { const Vf *a = &sv[j / 2 * 9 + i2 / 2], *b = &sv[j / 2 * 9 + (i2 + 1) / 2], *c = &sv[(j + 1) / 2 * 9 + i2 / 2], *d = &sv[(j + 1) / 2 * 9 + (i2 + 1) / 2]; Vf &q = f[j * F + i2]; q.p[0] = (a->p[0] + b->p[0]) / 2; q.p[2] = (a->p[2] + c->p[2]) / 2; q.p[1] = sol(q.p[0], q.p[2]); q.u = q.p[0] / 2.5f; q.v = q.p[2] / 2.5f; q.c = 0xff000000; for (int ch = 0; ch < 24; ch += 8) q.c |= (((a->c >> ch & 255) + (b->c >> ch & 255) + (c->c >> ch & 255) + (d->c >> ch & 255)) / 4) << ch; }
			for (int j = 0; j < 16; j++) for (int i2 = 0; i2 < 16; i2++) { int a = j * F + i2, b = a + 1, c = a + F, d = c + 1; for (int k : {a, c, b, d, b, c}) so[0].push_back(f[k]); } }
		for (int k = 0; k < 4; k++) { G g = {}; if (!so[k].empty()) { faire(so[k], k & 1 ? mh : 1, 1, g); g.lod = 100 + k; gs.push_back(g); } }
		int mi = i % nmc, mj = i / nmc, L = cm + 1; for (int j = 0; j < L && (int)nsv >= L * L; j++) for (int k = 0; k < L; k++) coul[(mj * cm + j) * n + mi * cm + k] = sv[j * L + k].c;
		for (auto &cl : ordre) { auto &v = gr[cl].v; if (v.empty()) continue; int opaque = 1; for (auto &x : v) if (x.c >> 24 != 255) opaque = 0; ov += v.size(); if (!opaque) onv += v.size(); G g = {}; faire(v, cl.first, opaque ? 0 : 1, g); g.lod = cl.second; gs.push_back(g); }
		m.ng = gs.size() - m.g0; for (int k = 0; k < 3; k++) m.c[k] = m.c[k]; m.sol[0] = 0; memcpy(m.sol, ce, 12);
	}
	o.aligner(16); H(H_MORC, (u32)o.b.size()); for (auto &m : ms) { o.octets(m.c, 16); o.octets(m.sol, 12); o.ecrire(m.ech); o.ecrire(m.g0); o.ecrire(m.ng); o.ecrire<u64>(0); }
	H(H_GROUPES, (u32)o.b.size()); H(H_NG, (u32)gs.size()); for (auto &g : gs) { o.ecrire(g.mat); o.ecrire(g.lod); o.ecrire(g.paq); o.ecrire<u16>(g.qwc); o.ecrire<u16>(g.genre); if (g.qwc > 65535) exit(2); o.ecrire(g.eu); o.ecrire(g.dens); o.ecrire(g.gx); o.ecrire(g.gz); o.ecrire<u32>(0); }
	vector<u16> c16(n * n); for (size_t i = 0; i < coul.size(); i++) { u32 c = coul[i]; c16[i] = (c & 255) >> 3 | (c >> 8 & 255) >> 2 << 5 | (c >> 16 & 255) >> 3 << 11; } o.aligner(16); H(H_COUL, (u32)o.b.size()); o.octets(c16.data(), 2 * n * n);
	auto tab = [&](int hn, int hp, int t) { u32 q = lire<u32>(); o.aligner(16); H(hn, q); H(hp, (u32)o.b.size()); o.octets(sauter(q * t), q * t); }; tab(H_NHOR, H_HOR, 16); tab(H_NBOI, H_BOI, 28); tab(H_NCER, H_CER, 12); tab(H_NPT, H_PT, 16);
	o.aligner(64); H(H_TAILLE, (u32)o.b.size()); if (O != D.size()) { fprintf(stderr, "reste %zu\n", D.size() - O); exit(1); } o.garder(s);
	printf("%-32s %6.2f Mo -> %6.2f Mo  tris %ld sommets %ld (%.2f)  groupes %zu  étendue %.1f  8888 %.1f %%\n", e, D.size() / 1e6, o.b.size() / 1e6, st_tris, st_soms, (double)st_soms / st_tris, gs.size(), extmax, 100.0 * onv / (ov + 1));
}

/* ---- personnages, véhicules, armes */
static u64 empreinte(const vector<u8> &b) { u64 h = 1469598103934665603ull; for (u8 x : b) h = (h ^ x) * 1099511628211ull; return h; }
static u32 ranger(const string &d, const char *pre, Sortie &o) { u32 h = (u32)(empreinte(o.b) >> 16); char n[64]; snprintf(n, sizeof n, "/%s_%08x", pre, h); o.garder(d + n); return h; }
static void modele(const char *e, const char *nom, const string &dossier) {
	ouvrir(e); int m3 = !memcmp(sauter(4), "MKM3", 4); u32 np = lire<u32>(), nos = lire<u32>(), ncl = lire<u32>(), ntex = lire<u32>(); if (!m3) ntex = 0;
	Sortie o; o.b.resize(64); memcpy(&o.b[0], "MKP1", 4); o.poser(4, np); o.poser(8, nos); o.poser(12, ncl); o.poser(16, ntex); o.poser(20, (u32)m3); vector<int> tw;
	size_t ot = o.b.size(); long toct = 0;
	for (u32 i = 0; i < ntex; i++) { Texture t = lire_tex(1); int ta, nv = niveaux(t, ta); Sortie q; u32 h[4] = {(u32)t.w, (u32)nv, 0, 0}; q.octets(h, 16); q.b.resize(64); q.octets(t.clut, 1024); q.octets(t.px, ta); q.aligner(64); o.ecrire(ranger(dossier, "t", q)); o.ecrire((u32)q.b.size()); toct += q.b.size(); tw.push_back(t.w); }
	struct P { u8 os[8]; u16 a, ns, ni; s16 tex; const u8 *v; const u16 *ix; }; vector<P> p(np); int tv = m3 ? 44 : 36; float mx = 1e-6f, mu = 1e-6f;
	for (auto &q : p) { memcpy(q.os, sauter(8), 8); q.a = lire<u16>(); q.ns = lire<u16>(); q.ni = lire<u16>(); q.tex = lire<s16>(); if (!m3) q.tex = -1; q.v = sauter(tv * q.ns); q.ix = (const u16 *)sauter(2 * q.ni + (q.ni & 1 ? 2 : 0));
		for (int i = 0; i < q.ns; i++) { const float *f = (const float *)(q.v + tv * i + tv - 12); for (int k = 0; k < 3; k++) mx = std::max(mx, fabsf(f[k])); if (m3) { f = (const float *)(q.v + tv * i + 8); mu = std::max({mu, fabsf(f[0]), fabsf(f[1])}); } } }
	float ep = mx / 32767, eu = mu / 32700; o.poser(24, ep); o.poser(28, eu); size_t op = o.b.size(); o.poser(32, (u32)op); o.b.resize(op + 32 * np); o.aligner(16); double a3t = 0; int q4 = 0;
	for (u32 i = 0; i < np; i++) { P &q = p[i]; vector<Som> t; int quatre = 0; double a2 = 0, a3 = 0;
		for (int j = 0; j < q.ni; j++) { const u8 *v = q.v + tv * q.ix[j]; Som s; memset(&s, 0, sizeof s); const float *f = (const float *)(v + tv - 24); for (int k = 0; k < 3; k++) { s.p[k] = q16(f[3 + k] / ep); s.n[k] = (signed char)std::max(-127.f, std::min(127.f, roundf(f[k] * 127))); }
			u32 c = *(const u32 *)(v + tv - 28); c = c5551(c); s.c = (c & 31) * 255 / 31 | (c >> 5 & 31) * 255 / 31 << 8 | (c >> 10 & 31) * 255 / 31 << 16;
			if (m3) { const float *uv = (const float *)(v + 8); s.uv[0] = q16(uv[0] / eu) & ~1; s.uv[1] = q16(uv[1] / eu); }
			vector<std::pair<int, int>> w; for (int k = 0; k < 8; k++) if (v[k]) w.push_back({v[k], k}); std::sort(w.rbegin(), w.rend()); if (w.size() > 4) w.resize(4); int so = 0; for (auto &x : w) so += x.first; if (!so) { w = {{128, 0}}; so = 128; }
			if (w.size() > 2 && w[2].first > 6) quatre = 1; int r = 128; for (size_t k = 0; k < w.size(); k++) { int z = (int)roundf(w[k].first * 128.0f / so); s.w[k] = z; s.os[k] = w[k].second; r -= z; } s.w[0] += r; t.push_back(s); }
		if (!quatre) for (auto &s : t) { int so = s.w[0] + s.w[1]; s.w[0] = (int)roundf(s.w[0] * 128.0f / so); s.w[1] = 128 - s.w[0]; s.w[2] = s.w[3] = 0; s.os[2] = s.os[3] = 0; }
		for (size_t j = 0; j + 2 < t.size(); j += 3) { double a[3], b[3], c[3]; for (int k = 0; k < 3; k++) { a[k] = (t[j + 1].p[k] - t[j].p[k]) * (double)ep; b[k] = (t[j + 2].p[k] - t[j].p[k]) * (double)ep; } c[0] = a[1] * b[2] - a[2] * b[1]; c[1] = a[2] * b[0] - a[0] * b[2]; c[2] = a[0] * b[1] - a[1] * b[0]; a3 += sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]); a2 += fabs((t[j + 1].uv[0] - t[j].uv[0]) * (double)(t[j + 2].uv[1] - t[j].uv[1]) - (t[j + 2].uv[0] - t[j].uv[0]) * (double)(t[j + 1].uv[1] - t[j].uv[1])) * eu * eu; }
		a3t += a3; q4 += quatre; o.aligner(16); u32 deb = o.b.size(); u16 qw = empaqueter(o, t, quatre ? 3 : 2); float dens = q.tex >= 0 && q.tex < (int)tw.size() && a3 > 0 ? sqrt(a2 / a3) * tw[q.tex] : 0; if (q.tex >= 0 && dens < 1) dens = 1;
		size_t w = op + 32 * i; memcpy(&o.b[w], q.os, 8); o.b[w + 8] = q.a & 255; o.b[w + 9] = q.a >> 8; o.poser<s16>(w + 10, q.tex); o.poser(w + 12, deb); o.poser(w + 16, qw); o.poser<u16>(w + 18, quatre); o.poser<u32>(w + 20, q.ni / 3); o.poser(w + 24, dens); }
	long clo = 0; o.aligner(16); o.poser(36, (u32)o.b.size());
	for (u32 i = 0; i < ncl; i++) { const char *cn = (const char *)sauter(16); u16 h[4]; memcpy(h, sauter(8), 8); const float *m = (const float *)sauter(48ul * nos * h[0]); size_t nb = (size_t)nos * h[0]; float mr = 1e-6f, mt = 1e-6f;
		for (size_t j = 0; j < nb * 12; j++) { float a = fabsf(m[j]); if (j % 4 == 3) mt = std::max(mt, a); else mr = std::max(mr, a); }
		Sortie q; float er = mr / 32767, et = mt / 32767; q.ecrire(er); q.ecrire(et); q.ecrire<u64>(0); for (size_t j = 0; j < nb * 12; j++) q.ecrire(q16(m[j] / (j % 4 == 3 ? et : er))); q.aligner(64); clo += q.b.size();
		o.octets(cn, 16); o.octets(h, 8); o.ecrire(ranger(dossier, "c", q)); o.ecrire((u32)q.b.size()); }
	o.aligner(64); o.poser(40, (u32)o.b.size()); if (O != D.size()) { fprintf(stderr, "%s : reste %zu\n", nom, D.size() - O); exit(1); } o.garder(dossier + "/" + nom);
	printf("%-30s %7zu -> géo %7zu  clips %7ld (%u)  tex %6ld  tris %6ld sommets %6ld (%.2f) 4 poids %d/%u os %u\n", nom, D.size(), o.b.size(), clo, ncl, toct, st_tris, st_soms, (double)st_soms / st_tris, q4, np, nos);
}
int main(int c, char **v) { if (c == 4 && !strcmp(v[1], "carte")) carte(v[2], v[3]); else if (c == 5 && !strcmp(v[1], "modele")) modele(v[2], v[3], v[4]); else return 1; return 0; }
