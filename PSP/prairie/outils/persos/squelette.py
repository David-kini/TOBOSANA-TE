"""Lecture du squelette et des animations d'un .glb (repère glTF : x = gauche du personnage, y = haut, z = devant)."""
import json, struct
import numpy as np

CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def quat_mat(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def mat_quat(m):
    m = np.asarray(m, float); t = m.trace(); q = np.empty(4)
    if t > 0:
        s = np.sqrt(t + 1) * 2; q[:] = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, .25 * s)
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2
        q[i] = .25 * s; q[3] = (m[k, j] - m[j, k]) / s; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s
    return q / np.linalg.norm(q)


def slerp(a, b, u):
    a = np.asarray(a, float); b = np.asarray(b, float); d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.abs(d).clip(0, 1)
    th = np.arccos(d); s = np.sin(th); u = np.asarray(u, float); u = u[..., None] if u.ndim == a.ndim - 1 and a.ndim > 1 else u
    k0 = np.where(s < 1e-5, 1 - u, np.sin((1 - u) * th) / np.where(s < 1e-5, 1, s)); k1 = np.where(s < 1e-5, u, np.sin(u * th) / np.where(s < 1e-5, 1, s))
    q = a * k0 + b * k1; return q / np.linalg.norm(q, axis=-1, keepdims=True)


class Squelette:
    def __init__(s, chemin):
        b = open(chemin, 'rb').read(); lj = struct.unpack('<I', b[12:16])[0]; s.J = J = json.loads(b[20:20 + lj]); s.bin = b[28 + lj:]
        sk = J['skins'][0]; s.noeuds = sk['joints']; s.noms = [J['nodes'][n]['name'] for n in s.noeuds]; s.i = {n: k for k, n in enumerate(s.noms)}
        pere = {}
        for i, n in enumerate(J['nodes']):
            for c in n.get('children', []): pere[c] = i
        ind = {n: k for k, n in enumerate(s.noeuds)}
        s.pere = [ind.get(pere.get(n), -1) for n in s.noeuds]
        # ordre : un os vient toujours après son père
        s.ordre = []
        while len(s.ordre) < len(s.noeuds):
            for k in range(len(s.noeuds)):
                if k not in s.ordre and (s.pere[k] < 0 or s.pere[k] in s.ordre): s.ordre.append(k)
        # au-dessus de la racine : transformation fixe
        def loc(i):
            n = J['nodes'][i]; m = np.eye(4); m[:3, :3] = quat_mat(n.get('rotation', [0, 0, 0, 1])) * np.array(n.get('scale', [1, 1, 1])); m[:3, 3] = n.get('translation', [0, 0, 0]); return m
        s.dessus = np.eye(4); k = pere.get(s.noeuds[s.ordre[0]])
        while k is not None: s.dessus = loc(k) @ s.dessus; k = pere.get(k)
        s.T0 = np.array([J['nodes'][n].get('translation', [0, 0, 0]) for n in s.noeuds], float); s.Q0 = np.array([J['nodes'][n].get('rotation', [0, 0, 0, 1]) for n in s.noeuds], float)
        s.ibm = s.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        s.lie = np.linalg.inv(s.ibm)                       # pose de liaison (repos) : matrices globales
        s.anims = {a['name']: a for a in J.get('animations', [])}

    def acc(s, i):
        x = s.J['accessors'][i]; bv = s.J['bufferViews'][x['bufferView']]; dt = np.dtype(CT[x['componentType']]); n = NC[x['type']]
        off = bv.get('byteOffset', 0) + x.get('byteOffset', 0); st = bv.get('byteStride', 0) or dt.itemsize * n
        brut = np.frombuffer(s.bin, np.uint8, st * (x['count'] - 1) + dt.itemsize * n, off)
        a = np.lib.stride_tricks.as_strided(brut, (x['count'], dt.itemsize * n), (st, 1)).copy().view(dt).reshape(x['count'], n).astype(float)
        if x.get('normalized'): a /= {'u1': 255., 'u2': 65535., 'i1': 127., 'i2': 32767.}[CT[x['componentType']]]
        return a

    def echantillon(s, nom, t):
        """translations et rotations locales (temps, os, 3|4) aux instants t"""
        a = s.anims[nom]; t = np.asarray(t, float); T = np.tile(s.T0, (len(t), 1, 1)); Q = np.tile(s.Q0, (len(t), 1, 1)); ind = {n: k for k, n in enumerate(s.noeuds)}
        for c in a['channels']:
            k = ind.get(c['target']['node']); p = c['target']['path']
            if k is None or p == 'scale': continue
            e = a['samplers'][c['sampler']]; x = s.acc(e['input'])[:, 0]; v = s.acc(e['output'])
            j = np.clip(np.searchsorted(x, t, side='right') - 1, 0, max(len(x) - 2, 0)); j1 = np.minimum(j + 1, len(x) - 1); u = np.clip((t - x[j]) / np.maximum(x[j1] - x[j], 1e-9), 0, 1)
            if p == 'rotation': Q[:, k] = slerp(v[j], v[j1], u)
            elif p == 'translation': T[:, k] = v[j] + (v[j1] - v[j]) * u[:, None]
        return T, Q

    def duree(s, nom): return max(s.J['accessors'][e['input']]['max'][0] for e in s.anims[nom]['samplers'])

    def directe(s, T, Q):
        """cinématique directe : (..., os, 3), (..., os, 4) -> matrices globales (..., os, 4, 4)"""
        T = np.asarray(T, float); Q = np.asarray(Q, float); L = np.zeros(T.shape[:-1] + (4, 4)); L[..., :3, :3] = quat_mat(Q); L[..., :3, 3] = T; L[..., 3, 3] = 1; G = np.empty_like(L)
        for k in s.ordre: G[..., k, :, :] = (s.dessus if s.pere[k] < 0 else G[..., s.pere[k], :, :]) @ L[..., k, :, :]
        return G
