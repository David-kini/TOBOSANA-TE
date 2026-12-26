// convertir_sons : data/sons.bin (s16 mono 44,1 kHz) -> data/sons.adp : ADPCM de la PlayStation, un en-tête « APCM » par son (format d'audsrv).
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <set>
using namespace std;
static const double F[5][2] = {{0, 0}, {60 / 64., 0}, {115 / 64., -52 / 64.}, {98 / 64., -55 / 64.}, {122 / 64., -60 / 64.}};
int main(int c, char **v) {
	if (c < 4) { fprintf(stderr, "convertir_sons sons.bin sons.adp BOUCLE,BOUCLE\n"); return 1; }
	set<int> boucles; for (char *p = strtok(v[3], ","); p; p = strtok(0, ",")) boucles.insert(atoi(p));
	FILE *f = fopen(v[1], "rb"); if (!f) return 1; char tag[4]; uint32_t nb; fread(tag, 1, 4, f); fread(&nb, 4, 1, f);
	vector<vector<uint8_t>> s(nb); double err = 0, sig = 0;
	for (uint32_t i = 0; i < nb; i++) {
		uint32_t n; fread(&n, 4, 1, f); vector<int16_t> e(n + 28, 0); if (n) fread(e.data(), 2, n, f); vector<uint8_t> &o = s[i]; if (!n) continue; int b = boucles.count(i), blocs = (n + 27) / 28;
		uint32_t h[4] = {0, 0, 0, 0}; memcpy(h, "APCM", 4); uint8_t *q = (uint8_t *)h; q[4] = 1; q[5] = 1; q[6] = b; q[7] = 0; h[2] = 44100 * 4096 / 48000; h[3] = n; o.assign((uint8_t *)h, (uint8_t *)h + 16);
		double p1 = 0, p2 = 0; if (!b) { o.insert(o.end(), 16, 0); }
		for (int k = 0; k < blocs; k++) {
			const int16_t *x = &e[k * 28]; double mieux = 1e30, m1 = 0, m2 = 0; uint8_t bloc[16] = {0};
			for (int fi = 0; fi < 5; fi++) for (int sh = 0; sh <= 12; sh++) {
				double a = p1, d = p2, t = 0; uint8_t r[16] = {0}; r[0] = fi << 4 | sh; double pas = 4096 >> sh; pas = ldexp(1.0, 12 - sh);
				for (int j = 0; j < 28; j++) { double pr = a * F[fi][0] + d * F[fi][1]; int z = (int)lround((x[j] - pr) / pas); z = z > 7 ? 7 : z < -8 ? -8 : z; double y = pr + z * pas; if (y > 32767) y = 32767; if (y < -32768) y = -32768; t += (x[j] - y) * (x[j] - y); if (t > mieux) break; r[2 + j / 2] |= (z & 15) << (j & 1 ? 4 : 0); d = a; a = y; }
				if (t < mieux) { mieux = t; m1 = a; m2 = d; memcpy(bloc, r, 16); }
			}
			p1 = m1; p2 = m2; err += mieux; for (int j = 0; j < 28; j++) sig += (double)x[j] * x[j];
			bloc[1] = b ? (k == 0 ? 6 : k == blocs - 1 ? 3 : 2) : k == blocs - 1 ? 1 : 0; o.insert(o.end(), bloc, bloc + 16);
		}
		if (!b) { uint8_t fin[16] = {0, 7}; o.insert(o.end(), fin, fin + 16); }
	}
	fclose(f); f = fopen(v[2], "wb"); uint32_t pos = 8 + nb * 8, tot = 0; pos = (pos + 63) & ~63; fwrite("SADP", 1, 4, f); fwrite(&nb, 4, 1, f);
	uint32_t p = pos; for (auto &o : s) { uint32_t n = o.size(); fwrite(&p, 4, 1, f); fwrite(&n, 4, 1, f); p += (n + 63) & ~63; tot += n; }
	while (ftell(f) < (long)pos) fputc(0, f); for (auto &o : s) { fwrite(o.data(), 1, o.size(), f); while (ftell(f) & 63) fputc(0, f); }
	fclose(f); printf("%u sons, %u octets, bruit %.1f dB sous le signal\n", nb, tot, 10 * log10(sig / err));
}
