#!/usr/bin/env python3
"""silhouettes_mkm.py (27/12) : version très légère d'un personnage pour plus de 30 m (environ 25 pixels de haut), tirée de sa version « _loin ».
   Garde les mêmes sommets, poids et textures, seulement moins de triangles (meshoptimizer, bibliothèque libre MIT, par node). Pas d'animations dans le fichier : le jeu reprend celles du modèle.
   silhouettes_mkm.py DOSSIER_NODE entree_loin.mkm sortie.mkm triangles     (DOSSIER_NODE : dossier où « npm i meshoptimizer » a été fait)"""
import json, os, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mkm
JS = """const fs=require('fs');(async()=>{const m=await import(process.argv[2]+'/node_modules/meshoptimizer/index.js');const S=m.MeshoptSimplifier;await S.ready;const d=process.argv[3];
const i=new Uint32Array(new Uint8Array(fs.readFileSync(d+'/i')).buffer),p=new Float32Array(new Uint8Array(fs.readFileSync(d+'/p')).buffer);const n=Math.min(+process.argv[4]*3,i.length);
let r=S.simplify(i,p,3,n,1.0,[])[0];if(r.length>n*1.15)r=S.simplifySloppy(i,p,3,null,n,1.0)[0];fs.writeFileSync(d+'/o',Buffer.from(r.buffer,r.byteOffset,r.byteLength));})()"""
def alleger(node, src, dst, cible):
    M = mkm.lire(src); P = np.concatenate([q['s']['p'] for q in M['parts']]).astype('<f4'); b = np.cumsum([0] + [len(q['s']) for q in M['parts']]); I = np.concatenate([q['i'].astype('<u4') + b[k] for k, q in enumerate(M['parts'])]); avant = len(I) // 3
    # soudure par position entre morceaux de même texture et de même arme : les coutures n'empêchent plus de simplifier (invisibles à cette distance)
    part = np.repeat(np.arange(len(M['parts'])), np.diff(b)); vus = {}; rep = np.zeros(len(P), 'i8')
    for v in range(len(P)): q = M['parts'][part[v]]; rep[v] = vus.setdefault((q['tex'], q['arme'], *np.round(P[v], 4)), v)
    I = rep[I].astype('<u4').reshape(-1, 3); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
    cle = [(M['parts'][part[t[0]]]['tex'], M['parts'][part[t[0]]]['arme']) for t in I]; O = []
    for c in sorted(set(cle)):            # chaque texture et chaque arme à part : une simplification forte ne mélange pas les images
        J = I[[k == c for k in cle]]
        with tempfile.TemporaryDirectory() as d:
            P.tofile(d + '/p'); J.tofile(d + '/i'); open(d + '/s.js', 'w').write(JS); subprocess.run(['node', d + '/s.js', os.path.abspath(node), d, str(max(12, round(cible * len(J) / len(I))))], check=True); O.append(np.fromfile(d + '/o', '<u4').reshape(-1, 3))
    O = np.concatenate(O)
    # nouveaux morceaux : une texture, une arme et huit os au plus
    V = np.concatenate([q['s'] for q in M['parts']]); os_v = {}
    def os_de(v): 
        if v not in os_v: q = M['parts'][part[v]]; os_v[v] = {q['os'][k]: int(V['w'][v][k]) for k in range(len(q['os'])) if V['w'][v][k]}
        return os_v[v]
    grp = []
    for t in O:
        q = M['parts'][part[t[0]]]; B = set().union(*(os_de(v) for v in t)); 
        if len(B) > 8: continue
        c = [g for g in grp if g[0] == (q['tex'], q['arme']) and len(g[1] | B) <= 8]
        g = min(c, key=lambda g: len(g[1] | B) - len(g[1])) if c else None
        if g is None: g = [(q['tex'], q['arme']), set(), []]; grp.append(g)
        g[1] |= B; g[2].append(t)
    parts = []
    for (tex, arme), B, T in grp:
        l = sorted(B); u, i = np.unique(np.array(T), return_inverse=True); s2 = V[u].copy(); s2['w'] = 0
        for n, v in enumerate(u):
            for o, w in os_de(v).items(): s2['w'][n][l.index(o)] = w
        parts.append(dict(os=l, arme=arme, tex=tex, s=s2, i=i.reshape(-1).astype('<u2')))
    M['parts'] = parts; M['clips'] = []; mkm.ecrire(dst, M); print(os.path.basename(dst), avant, '->', sum(len(q['i']) for q in parts) // 3, 'triangles', len(parts), 'morceaux', os.path.getsize(dst) // 1024, 'Ko')
if __name__ == '__main__': alleger(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
