#!/usr/bin/env python3
"""Allège un arbre Poly Haven (glTF 1k + .bin) pour le jeu.
Tronc : simplification quadrique. Feuilles : on garde 1 feuille sur N (composantes connexes) et on l'agrandit autour de son centre.
Branches : même éclaircissement par composantes, sans agrandissement. Écrit un .gltf + .bin dans le dossier de sortie (textures liées par ../originals).
Usage : python3 -I lighten_tree.py dossier_arbre sortie.gltf leaf_keep(ex 0.06) leaf_scale(ex 2.2) branch_keep(ex 0.1) trunk_keep(ex 0.3)"""
import sys, os, json, struct
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
import fast_simplification as fs

CT = {5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def read(g, b, i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
    n = NC[a['type']]
    arr = np.frombuffer(b, CT[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0))
    return arr.reshape(-1, n) if n > 1 else arr

def simplify(pos, nrm, uv, idx, keep):
    tri = idx.reshape(-1, 3).astype(np.int32)
    target = max(0.0, 1.0 - keep)
    p2, f2 = fs.simplify(pos.astype(np.float32), tri, target_reduction=target, agg=5)
    # normales / uv par plus proche voisin
    from scipy.spatial import cKDTree
    _, nn = cKDTree(pos).query(p2)
    return p2, nrm[nn], uv[nn], f2.astype(np.uint32).reshape(-1)

def thin_leaves(pos, nrm, uv, idx, keep, scale, seed=1):
    tri = idx.reshape(-1, 3).astype(np.int64)
    n = len(pos)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]]])
    m = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    nc, lab = connected_components(m, directed=False)
    rng = np.random.default_rng(seed)
    keepc = rng.random(nc) < keep
    tk = keepc[lab[tri[:, 0]]]
    tri = tri[tk]
    used = np.unique(tri)
    remap = -np.ones(n, np.int64); remap[used] = np.arange(len(used))
    p = pos[used].copy(); l = lab[used]
    cen = np.zeros((nc, 3)); cnt = np.bincount(l, minlength=nc)
    for k in range(3): cen[:, k] = np.bincount(l, p[:, k], minlength=nc)
    cen /= np.maximum(cnt, 1)[:, None]
    p = cen[l] + (p - cen[l]) * scale
    return p.astype(np.float32), nrm[used], uv[used], remap[tri].astype(np.uint32).reshape(-1), nc

def main():
    d, out, lk, ls, bk, tk = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
    name = os.path.basename(d.rstrip('/'))
    g = json.load(open(os.path.join(d, name + '_1k.gltf')))
    b = open(os.path.join(d, name + '.bin'), 'rb').read()
    prims = g['meshes'][0]['primitives']
    blob = bytearray(); views = []; accs = []; newprims = []
    def add(arr, target, typ, comp, mn=None, mx=None):
        while len(blob) % 4: blob.append(0)
        arr = np.ascontiguousarray(arr, dtype={5126: np.float32, 5125: np.uint32}[comp])
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': arr.nbytes, 'target': target})
        blob.extend(arr.tobytes())
        a = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(arr) if typ != 'SCALAR' else len(arr), 'type': typ}
        if mn is not None: a['min'] = mn; a['max'] = mx
        accs.append(a); return len(accs) - 1
    tris = []
    for pr in prims:
        mat = g['materials'][pr['material']]['name']
        pos = read(g, b, pr['attributes']['POSITION']).astype(np.float32)
        nrm = read(g, b, pr['attributes']['NORMAL']).astype(np.float32)
        uv = read(g, b, pr['attributes']['TEXCOORD_0']).astype(np.float32)
        idx = read(g, b, pr['indices'])
        if mat.endswith('leaves'): P, N, U, I, nc = thin_leaves(pos, nrm, uv, idx, lk, ls); print('feuilles: %d composantes, gardées %d tris' % (nc, len(I) // 3))
        elif mat.endswith('branches'): P, N, U, I, nc = thin_leaves(pos, nrm, uv, idx, bk, 1.0, 7); print('branches: %d composantes' % nc)
        else:
            # tronc : on retire le fond plat (disque clair visible au pied de l'arbre) avant de simplifier
            tri = idx.reshape(-1, 3)
            keep = pos[tri][:, :, 1].max(axis=1) > 0.03
            idx = tri[keep].reshape(-1)
            P, N, U, I = simplify(pos, nrm, uv, idx, tk)
        print(mat, len(idx) // 3, '->', len(I) // 3); tris.append(len(I) // 3)
        ai = add(P, 34962, 'VEC3', 5126, P.min(0).tolist(), P.max(0).tolist())
        an = add(N.astype(np.float32), 34962, 'VEC3', 5126)
        au = add(U.astype(np.float32), 34962, 'VEC2', 5126)
        ax = add(I.astype(np.uint32), 34963, 'SCALAR', 5125)
        newprims.append({'attributes': {'POSITION': ai, 'NORMAL': an, 'TEXCOORD_0': au}, 'indices': ax, 'material': pr['material']})
    g['meshes'][0]['primitives'] = newprims
    g['accessors'] = accs; g['bufferViews'] = views
    binname = os.path.splitext(os.path.basename(out))[0] + '.bin'
    g['buffers'] = [{'byteLength': len(blob), 'uri': binname}]
    for im in g['images']: im['uri'] = 'textures/' + os.path.basename(im['uri'])
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    json.dump(g, open(out, 'w'))
    open(os.path.join(os.path.dirname(out), binname), 'wb').write(bytes(blob))
    print('total triangles', sum(tris))

main()
