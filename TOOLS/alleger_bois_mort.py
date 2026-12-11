#!/usr/bin/env python3
"""Version allégée (~3 000 triangles) des gros troncs morts et souches Poly Haven, ajoutée À CÔTÉ de l'original (rien n'est supprimé).
Usage : python3 -I TOOLS/alleger_bois_mort.py dossier_vegetation  [triangles_cible=3000]
Écrit <id>_leger/<id>_leger_1k.gltf + .bin ; les textures restent celles de l'original (../<id>/textures)."""
import sys, os, json
import numpy as np
import fast_simplification as fs
from scipy.spatial import cKDTree

CT = {5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def read(g, b, i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
    n = NC[a['type']]
    arr = np.frombuffer(b, CT[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0))
    return arr.reshape(-1, n) if n > 1 else arr

def alleger(root, mid, cible):
    src = os.path.join(root, mid, mid + "_1k.gltf")
    g = json.load(open(src))
    b = open(os.path.join(root, mid, g['buffers'][0]['uri']), 'rb').read()
    prim = g['meshes'][0]['primitives'][0]
    at = prim['attributes']
    pos = read(g, b, at['POSITION']).astype(np.float32)
    nrm = read(g, b, at['NORMAL']).astype(np.float32)
    uv = read(g, b, at['TEXCOORD_0']).astype(np.float32)
    tri = read(g, b, prim['indices']).astype(np.int32).reshape(-1, 3)
    red = max(0.0, 1.0 - cible / len(tri))
    p2, f2 = fs.simplify(pos, tri, target_reduction=red, agg=7)
    _, nn = cKDTree(pos).query(p2)
    n2 = nrm[nn]; u2 = uv[nn]
    idx = f2.astype(np.uint32).reshape(-1)
    out = os.path.join(root, mid + "_leger"); os.makedirs(out, exist_ok=True)
    blob = b""; views = []; accs = []

    def add(data, typ, ctype, target, mm=None):
        nonlocal blob
        while len(blob) % 4:
            blob += b"\0"
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": data.nbytes, "target": target})
        a = {"bufferView": len(views) - 1, "componentType": ctype, "count": int(len(data)), "type": typ}
        if mm:
            a["min"], a["max"] = mm
        accs.append(a); blob += data.tobytes()
        return len(accs) - 1
    ip = add(idx, "SCALAR", 5125, 34963)
    ap = add(p2.astype(np.float32), "VEC3", 5126, 34962, (p2.min(0).tolist(), p2.max(0).tolist()))
    an = add(n2.astype(np.float32), "VEC3", 5126, 34962)
    au = add(u2.astype(np.float32), "VEC2", 5126, 34962)
    g2 = json.loads(json.dumps(g))
    g2['accessors'] = accs; g2['bufferViews'] = views
    g2['buffers'] = [{"uri": mid + "_leger.bin", "byteLength": len(blob)}]
    g2['meshes'][0]['primitives'][0]['attributes'] = {"POSITION": ap, "NORMAL": an, "TEXCOORD_0": au}
    g2['meshes'][0]['primitives'][0]['indices'] = ip
    for im in g2.get('images', []):
        im['uri'] = "../" + mid + "/" + im['uri']
    open(os.path.join(out, mid + "_leger.bin"), "wb").write(blob)
    json.dump(g2, open(os.path.join(out, mid + "_leger_1k.gltf"), "w"))
    print(mid, len(tri), "->", len(idx) // 3, "triangles")

if __name__ == "__main__":
    root = sys.argv[1]; cible = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
    for mid in ["dead_tree_trunk", "dead_tree_trunk_02", "tree_stump_01", "tree_stump_02"]:
        alleger(root, mid, cible)
