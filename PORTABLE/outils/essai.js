/* essai.js DOSSIER_WEB SORTIE MISSION SECONDES_DE_JEU [TAILLE] : fait jouer une compilation d'essai (-DTEST_AUTO '-DTEST_MISSION=port_mission()' -DTEST_INVULN) dans Chrome sans écran, bien plus vite que le temps réel :
   le jeu avance de 1/30 s par image, seules les images photographiées sont dessinées. Écrit des captures, le journal du pilote automatique et la liste des fichiers ouverts. */
const { chromium } = require(process.env.PW || 'playwright'), http = require('http'), fs = require('fs'), path = require('path');
const [,, racine, sortie, mission, duree, taille = '640x360'] = process.argv, [L, H] = taille.split('x').map(Number), T = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json', '.jpg': 'image/jpeg' };
(async () => {
	const srv = http.createServer((q, r) => fs.readFile(path.join(racine, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')), (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(q.url.split('?')[0]) || '.html'] || 'application/octet-stream' }); r.end(d); })).listen(0);
	const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] }), p = await (await b.newContext({ viewport: { width: L, height: H } })).newPage(), j = [];
	p.on('console', m => { if (!/GPU stall/.test(m.text())) j.push(m.text().slice(0, 300)); }); p.on('pageerror', e => j.push('ERREUR ' + e.message + ' ' + (e.stack || '').slice(0, 600)));
	fs.mkdirSync(sortie, { recursive: true });
	await p.addInitScript(mission => {
		addEventListener('DOMContentLoaded', () => {
			let n = 0, pause = null; const c = new MessageChannel(); let suite = null; c.port1.onmessage = () => { const f = suite; suite = null; f(); };
			MK.vus = new Set(); MK.mission = mission; MK.horloge = () => 1000 + n * 33.333; MK.voir = false; MK.dessiner = () => MK.voir; MK.nbImages = () => n;
			MK.image = () => new Promise(f => { n++; if (MK.voir) { MK.voir = false; MK.vu = true; pause = f; return; } suite = f; c.port2.postMessage(0); });
			MK.reprendre = () => { const f = pause; pause = null; MK.vu = false; if (f) f(); }; MK.sonPret = () => {};
			const cmd = MK.commandes; let k = 0; MK.commandes = (h, o) => { k++; const e = MK.etat().scene; if (e !== 2 && k % 40 === 0) MK.appuyer(0x4000); if (e === 7 && k % 40 === 20) MK.appuyer(8); return cmd(h, o); };
		});
	}, +mission);
	await p.goto(`http://localhost:${srv.address().port}/?essai`); const t0 = Date.now(); let k = 0, fini = '';
	for (; !fini && Date.now() - t0 < 75000;) {
		await p.waitForTimeout(k < 1 ? 1500 : +process.env.ECART || 400); const e = await p.evaluate(() => { MK.voir = true; const d = MK.sauv.get('ms0:/auto.txt'), q = d ? new TextDecoder().decode(d).trim().split('\n').pop() : ''; return { t: MK.nbImages() / 30, s: MK.etat().scene, q }; });
		try { await p.waitForFunction(() => MK.vu, null, { timeout: 15000, polling: 30 }); } catch (x) { fini = 'figé'; } await p.screenshot({ path: `${sortie}/${String(k++).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 80 });
		await p.evaluate(() => MK.reprendre()); j.push(`capture ${k - 1} t=${e.t.toFixed(0)} scene=${e.s} ${e.q.slice(0, 150)}`); if (e.t > +duree) fini = 'durée atteinte'; if (e.s === 5 || e.s === 8) fini = 'mission terminée'; if (e.s === 4) j.push('mort'); if (j.some(x => x.startsWith('ERREUR'))) fini = 'erreur';
	}
	const r = await p.evaluate(() => ({ vus: [...MK.vus], auto: MK.sauv.get('ms0:/auto.txt') ? new TextDecoder().decode(MK.sauv.get('ms0:/auto.txt')) : '', mem: HEAP8.length / 1048576 })); fs.writeFileSync(sortie + '/fichiers.txt', r.vus.join('\n')); fs.writeFileSync(sortie + '/auto.txt', r.auto);
	fs.writeFileSync(sortie + '/journal.txt', j.join('\n')); console.log(path.basename(sortie), fini || 'temps écoulé', 'mémoire', r.mem, 'Mo', k, 'captures', j.filter(x => /^capture|ERREUR/.test(x)).pop()); await b.close(); srv.close();
})().catch(e => { console.error(e); process.exit(1); });
