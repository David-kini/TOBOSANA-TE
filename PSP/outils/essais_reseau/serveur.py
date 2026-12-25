#!/usr/bin/env python3
"""Serveur d'essai du téléchargement (jamais en ligne). serveur.py DOSSIER PORT [options]
  --debit KO        débit maximal en Ko/s
  --couper URL:N    ferme la connexion après N octets de cette adresse (une seule fois)
  --couper-toujours URL:N   ... à chaque fois
  --abimer URL      change un octet dans le corps (toujours)
  --sans-reprise    ignore Range et répond 200
  --rediriger BASE  comme une Release GitHub : chaque fichier renvoie (302) vers BASE/fichier?... avec une signature de 1 000 caractères
  --tls CERT,CLE    HTTPS
Journal sur la sortie standard : code, adresse, Range."""
import argparse, http.server, os, ssl, sys, time
a = argparse.ArgumentParser(); a.add_argument('dossier'); a.add_argument('port', type=int); a.add_argument('--debit', type=int, default=0); a.add_argument('--couper'); a.add_argument('--couper-toujours'); a.add_argument('--abimer'); a.add_argument('--sans-reprise', action='store_true'); a.add_argument('--tls'); a.add_argument('--rediriger'); o = a.parse_args()
coupe = (o.couper or o.couper_toujours or ':0').rsplit(':', 1); reste = [1 if o.couper else 10 ** 9 if o.couper_toujours else 0]
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *x): pass
    def do_GET(self):
        if o.rediriger and '?' not in self.path: print(302, self.path, flush=True); self.send_response(302); self.send_header('Location', o.rediriger + self.path + '?sig=' + 'a' * 1000); self.send_header('Content-Length', '0'); self.end_headers(); return
        r = self.headers.get('Range', ''); p = os.path.normpath(os.path.join(o.dossier, self.path.split('?')[0].lstrip('/'))); ok = p.startswith(os.path.abspath(o.dossier)) and os.path.isfile(p); b = open(p, 'rb').read() if ok else b'absent'; d = 0; code = 200 if ok else 404
        if ok and r.startswith('bytes=') and not o.sans_reprise: d = int(r[6:].split('-')[0]); code = 206 if d < len(b) else 416
        if o.abimer and self.path.endswith(o.abimer): b = b[:-1] + bytes([b[-1] ^ 1])
        print(code, self.path, r, flush=True); self.send_response(code); self.send_header('Content-Length', str(len(b) - d if code != 416 else 0))
        if code == 206: self.send_header('Content-Range', f'bytes {d}-{len(b) - 1}/{len(b)}')
        self.end_headers(); envoye = 0; t0 = time.time()
        if code == 416: return
        while d < len(b):
            n = 16384
            if reste[0] and coupe[0] and self.path.endswith(coupe[0]): n = min(n, int(coupe[1]) - envoye)
            if n <= 0: reste[0] -= 1; print('COUPE', self.path, 'après', envoye, flush=True); self.wfile.flush(); self.connection.close(); self.close_connection = True; return
            try: self.wfile.write(b[d:d + n])
            except OSError: print('CLIENT PARTI', self.path, 'après', envoye, flush=True); self.close_connection = True; return
            d += n; envoye += n
            if o.debit: time.sleep(max(0, envoye / 1024 / o.debit - (time.time() - t0)))
s = http.server.ThreadingHTTPServer(('127.0.0.1', o.port), H)
if o.tls: c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.minimum_version = ssl.TLSVersion.TLSv1_2; c.load_cert_chain(*o.tls.split(',')); s.socket = c.wrap_socket(s.socket, server_side=True)
s.serve_forever()
