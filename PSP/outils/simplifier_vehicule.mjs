// Allège un véhicule (glb statique) pour la PSP : soude les sommets, simplifie (meshoptimizer).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { simplify, weld, prune, dedup } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
const [inp, out, ratio, err] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(inp);
const n = () => doc.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().reduce((t, p) => t + (p.getIndices() ? p.getIndices().getCount() : p.getAttribute('POSITION').getCount()) / 3, 0), 0);
const ex = process.env.EXCLURE ? new RegExp(process.env.EXCLURE) : null;   // ex. intérieur caché par les vitres opaques
if (ex) for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) { const mt = p.getMaterial(); if (mt && ex.test(mt.getName())) { m.removePrimitive(p); p.dispose(); } }
console.log('avant', n());
await MeshoptSimplifier.ready;
for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) { const nn = p.getAttribute('NORMAL'); if (nn) p.setAttribute('NORMAL', null); }
await doc.transform(dedup(), weld(), simplify({ simplifier: MeshoptSimplifier, ratio: parseFloat(ratio), error: parseFloat(err || '0.01'), lockBorder: false }), prune({ keepLeaves: true }));
console.log('apres', n());
await io.write(out, doc);
