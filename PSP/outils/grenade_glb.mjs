// Génère une grenade à main (corps olive, col, levier et goupille en métal gris) dans le repère du nœud « Fusil » du soldat v9
// (+z vers l'avant, +y vers le haut) : posée dans la main, centrée sur le point de prise.  node grenade_glb.mjs sortie.glb
import { Document, NodeIO } from '@gltf-transform/core';
const GRIP = [0.0, -0.058, 0.178], C = [GRIP[0], GRIP[1] + 0.012, GRIP[2] + 0.005];
const doc = new Document(); const buf = doc.createBuffer();
function mat(nom, c, rug) { return doc.createMaterial(nom).setBaseColorFactor(c).setRoughnessFactor(rug).setMetallicFactor(0).setDoubleSided(true); }
const corps = mat('grenade_olive', [0.22, 0.27, 0.12, 1], 0.7), metal = mat('grenade_metal', [0.45, 0.45, 0.42, 1], 0.4);
function maillage(nom, m, pts, nrm, idx) {
  const P = doc.createPrimitive().setMaterial(m)
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(pts)).setBuffer(buf))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(nrm)).setBuffer(buf))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint16Array(idx)).setBuffer(buf));
  return P;
}
// corps : ellipsoïde (rayon 0,034 m, demi-hauteur 0,048 m) avec côtes en relief (quadrillage des vieilles grenades)
const pc = [], nc = [], ic = []; const NA = 16, NB = 10;
for (let j = 0; j <= NB; j++) for (let i = 0; i <= NA; i++) {
  const th = Math.PI * j / NB, ph = 2 * Math.PI * i / NA, rb = 0.034 * (1 + 0.06 * Math.cos(ph * 2) * Math.sin(th));
  const x = rb * Math.sin(th) * Math.cos(ph), y = 0.048 * Math.cos(th), z = rb * Math.sin(th) * Math.sin(ph);
  pc.push(C[0] + x, C[1] + y, C[2] + z); const l = Math.hypot(x / 0.034, y / 0.048, z / 0.034) || 1; nc.push(x / 0.034 / l, y / 0.048 / l, z / 0.034 / l);
}
for (let j = 0; j < NB; j++) for (let i = 0; i < NA; i++) { const a = j * (NA + 1) + i, b = a + 1, c = a + NA + 1, d = c + 1; ic.push(a, c, b, b, c, d); }
// métal : col (cylindre), levier (plaque courbe le long du corps), goupille (anneau)
const pm = [], nm = [], im = [];
function cyl(r, y0, y1, n, cx = C[0], cz = C[2]) {
  const b = pm.length / 3;
  for (let i = 0; i <= n; i++) { const a = 2 * Math.PI * i / n, x = Math.cos(a), z = Math.sin(a);
    pm.push(cx + r * x, C[1] + y0, cz + r * z, cx + r * x, C[1] + y1, cz + r * z); nm.push(x, 0, z, x, 0, z); }
  for (let i = 0; i < n; i++) { const a = b + 2 * i; im.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); }
  const t = pm.length / 3; pm.push(cx, C[1] + y1, cz); nm.push(0, 1, 0);
  for (let i = 0; i < n; i++) im.push(t, b + 2 * i + 1, b + 2 * (i + 1) + 1);
}
cyl(0.013, 0.044, 0.062, 10);
function plaque(x0, x1, y0, y1, e) {   // levier : bande qui épouse le corps côté +x
  const b = pm.length / 3, N = 6;
  for (let k = 0; k <= N; k++) { const y = y0 + (y1 - y0) * k / N, th = Math.acos(Math.max(-1, Math.min(1, y / 0.048))), r = 0.034 * Math.sin(th) + e;
    for (const dz of [-0.011, 0.011]) { pm.push(C[0] + r, C[1] + y, C[2] + dz); nm.push(1, 0, 0); } }
  for (let k = 0; k < N; k++) { const a = b + 2 * k; im.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); }
}
plaque(0, 0, -0.025, 0.060, 0.003);
cyl(0.004, 0.058, 0.066, 6, C[0] + 0.02, C[2]);   // goupille
const m = doc.createMesh('grenade').addPrimitive(maillage('c', corps, pc, nc, ic)).addPrimitive(maillage('m', metal, pm, nm, im));
const n = doc.createNode('Fusil').setMesh(m); doc.createScene('s').addChild(n);
await new NodeIO().write(process.argv[2], doc);
console.log('grenade :', (ic.length + im.length) / 3, 'triangles');
