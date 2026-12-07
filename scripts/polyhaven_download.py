#!/usr/bin/env python3
"""Télécharge des assets Poly Haven (CC0) listés dans un fichier id|type, vérifie les MD5.
Modèles : glTF 1k + .bin + textures. Textures : Diffuse, nor_gl, arm (jpg 1k).
Usage : python3 scripts/polyhaven_download.py liste.txt dossier_sortie"""
import sys, os, json, hashlib, urllib.request

UA = {'User-Agent': 'MAKILA-asset-download/1.0 (GitHub Actions)'}
API = 'https://api.polyhaven.com'

def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=120).read()

def save(url: str, md5: str, path: str, log: list) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url)
    got = hashlib.md5(data).hexdigest()
    ok = (md5 is None) or (got == md5)
    open(path, 'wb').write(data)
    log.append('%s | %d octets | md5 %s' % (path, len(data), 'OK' if ok else 'ECART'))
    if not ok:
        raise RuntimeError('MD5 différent pour ' + path)

def main(listfile: str, out: str) -> None:
    log: list = []
    for line in open(listfile, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        aid, typ = line.split('|')
        try:
            info = json.loads(get('%s/info/%s' % (API, aid)))
            files = json.loads(get('%s/files/%s' % (API, aid)))
            lic = 'CC0'
            if typ == 'model':
                g = files['gltf']['1k']['gltf']
                base = os.path.join(out, 'models', aid)
                save(g['url'], g.get('md5'), os.path.join(base, os.path.basename(g['url'])), log)
                for rel, inc in g.get('include', {}).items():
                    save(inc['url'], inc.get('md5'), os.path.join(base, rel), log)
            else:
                base = os.path.join(out, 'textures', aid)
                for key in ('Diffuse', 'nor_gl', 'arm'):
                    if key in files and '1k' in files[key] and 'jpg' in files[key]['1k']:
                        f = files[key]['1k']['jpg']
                        save(f['url'], f.get('md5'), os.path.join(base, '%s_%s_1k.jpg' % (aid, key)), log)
            log.append('# %s | %s | auteurs %s | licence %s' % (aid, info.get('name'), ','.join(info.get('authors', {}).keys()), lic))
        except Exception as e:
            log.append('# ECHEC %s : %s' % (aid, e))
    open(os.path.join(out, 'SOURCES.txt'), 'w', encoding='utf-8').write('\n'.join(log) + '\n')
    print('\n'.join(log))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
