// Allège un véhicule (glb statique) pour la PSP : soude les sommets, simplifie (meshoptimizer).
// node simplifier_vehicule.mjs entree.glb sortie.glb ratio erreur
//   EXCLURE=regex : matériaux retirés (ex. intérieur caché derrière les vitres opaques)
//   GARDER=regex  : matériaux jamais simplifiés (ex. vitres : simplifiées, elles se trouent = voiture « transparente »)
//   BORDS=oui     : garde les bords de chaque pièce (évite les fentes entre pièces)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { simplifyPrimitive, weld, prune, dedup } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
const [inp, out, ratio, err] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(inp);
const n = () => doc.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().reduce((t, p) => t + (p.getIndices() ? p.getIndices().getCount() : p.getAttribute('POSITION').getCount()) / 3, 0), 0);
const ex = process.env.EXCLURE ? new RegExp(process.env.EXCLURE) : null;
const garder = process.env.GARDER ? new RegExp(process.env.GARDER) : null;
if (ex) for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) { const mt = p.getMaterial(); if (mt && ex.test(mt.getName())) { m.removePrimitive(p); p.dispose(); } }
console.log('avant', n());
await MeshoptSimplifier.ready;
for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) if (p.getAttribute('NORMAL')) p.setAttribute('NORMAL', null);
await doc.transform(dedup(), weld());
for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
  const mt = p.getMaterial();
  if (garder && mt && garder.test(mt.getName())) continue;
  simplifyPrimitive(p, { simplifier: MeshoptSimplifier, ratio: parseFloat(ratio), error: parseFloat(err || '0.01'), lockBorder: process.env.BORDS === 'oui' });
}
await doc.transform(prune({ keepLeaves: true }));
console.log('apres', n());
await io.write(out, doc);
