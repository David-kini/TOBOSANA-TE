/* makila.js : le côté page de la version portable. L'objet MK rend au jeu (src/systeme.c) les fichiers, les sauvegardes, les commandes, le son et l'écran. */
'use strict';
const MK = (() => {
	const $ = i => document.getElementById(i), P = new URLSearchParams(location.search);
	const mk = { liste: {}, recus: new Map(), android: !!window.MakilaApp, tactile: matchMedia('(pointer: coarse)').matches || P.has('tactile'), essai: P.has('essai'), udp: null };
	mk.lissage = !mk.tactile && !P.has('sanslissage'); mk.appareil = mk.tactile ? 1 : 0;
	let infos = null, pret = false;
	mk.erreur = t => { $('erreur').textContent = t; $('erreur').hidden = false; $('charge').hidden = true; };

	/* ---------------------------------------------------------------- fichiers */
	const base = 'donnees/', enCours = new Map(); let cache = null, octets = 0, attendus = 0;
	async function reseau(nom, suivi) {   /* un fichier compressé, gardé par le navigateur d'une visite à l'autre */
		const url = base + infos.fichiers[nom][2] + '?' + infos.version; let r = null;
		if (cache) r = await cache.match(url).catch(() => null);
		if (!r) {
			for (let essai = 0; ; essai++) {
				try { r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status); if (cache) { const c = r.clone(); cache.put(url, c).catch(() => {}); } break; }
				catch (e) { if (essai >= 4) throw e; await new Promise(f => setTimeout(f, 800 * (essai + 1))); }
			}
		}
		if (!r.body) { const d = new Uint8Array(await r.arrayBuffer()); suivi(d.length); return d; }
		const l = r.body.getReader(), m = []; let n = 0; for (;;) { const { done, value } = await l.read(); if (done) break; m.push(value); n += value.length; suivi(value.length); }
		const d = new Uint8Array(n); let p = 0; for (const x of m) { d.set(x, p); p += x.length; } return d;
	}
	async function musique(d) {   /* mp3 -> échantillons 16 bits à 22 050 Hz, le format du jeu */
		const C = window.OfflineAudioContext || window.webkitOfflineAudioContext, b = await new C(1, 1, 22050).decodeAudioData(d.buffer), s = b.getChannelData(0), k = b.sampleRate / 22050, n = Math.floor(s.length / k), o = new Int16Array(n);
		for (let i = 0; i < n; i++) { const v = s[Math.floor(i * k)]; o[i] = v < -1 ? -32768 : v > 1 ? 32767 : v * 32767; } return new Uint8Array(o.buffer);
	}
	mk.fichier = nom => {
		if (mk.recus.has(nom)) return Promise.resolve(mk.recus.get(nom));
		if (!enCours.has(nom)) enCours.set(nom, (async () => { try { let d = await reseau(nom, n => { octets += n; }); if (infos.fichiers[nom][2].endsWith('.mp3')) d = await musique(d); mk.recus.set(nom, d); return d; } finally { enCours.delete(nom); } })());
		if (pret) { const t = infos.fichiers[nom][3], d0 = octets, m = setInterval(() => { $('attente').hidden = false; $('attente-b').style.width = Math.min(100, (octets - d0) / t * 100) + '%'; }, 200), p = enCours.get(nom); p.catch(() => { $('attente-t').textContent = 'Connexion perdue. Vérifiez Internet, puis rechargez la page.'; }); return p.then(d => { clearInterval(m); $('attente').hidden = true; return d; }); }
		return enCours.get(nom);
	};
	mk.decoder = b => window.createImageBitmap ? createImageBitmap(b) : new Promise((f, r) => { const i = new Image(); i.onload = () => f(i); i.onerror = r; i.src = URL.createObjectURL(b); });

	/* ---------------------------------------------------------------- sauvegardes : ms0:/PSP/SAVEDATA/... dans le navigateur */
	const sauv = new Map(), CLE = 'makila:';
	try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k.startsWith(CLE + 'ms0:')) sauv.set(k.slice(CLE.length), Uint8Array.from(atob(localStorage.getItem(k)), c => c.charCodeAt(0))); } } catch (e) { console.warn('sauvegardes illisibles', e); }
	mk.sauvLire = n => sauv.get(n); mk.sauv = sauv;
	mk.sauvEcrire = (n, d) => {
		if (d) sauv.set(n, d); else sauv.delete(n); if (!n.includes('/SAVEDATA/')) return;
		try { if (d) localStorage.setItem(CLE + n, btoa(String.fromCharCode(...d))); else localStorage.removeItem(CLE + n); } catch (e) { console.warn('sauvegarde refusée', e); }
	};
	const regl = [10, 0]; try { const r = JSON.parse(localStorage.getItem(CLE + 'reglages')); if (r) r.forEach((v, i) => { regl[i] = v; }); } catch (e) { /* premier lancement */ }
	mk.reglage = k => regl[k]; mk.regler = (k, v) => { regl[k] = v; try { localStorage.setItem(CLE + 'reglages', JSON.stringify(regl)); } catch (e) { /* navigation privée */ } if (k === 1) echelle = 1; };

	/* ---------------------------------------------------------------- écran */
	let echelle = 1, avant = 0, moyenne = 16.7, lentes = 0, bonnes = 0; const toile = $('ecran'); mk.ips = 60; mk.images = 0;
	mk.cote = () => {   /* taille de l'image : la définition de l'écran, réduite si l'appareil ne suit pas */
		const l = toile.clientWidth || 1, h = toile.clientHeight || 1, d = window.devicePixelRatio || 1, haut = regl[1] === 1 ? 2160 : regl[1] === 2 ? 480 : mk.tactile ? 720 : 1080;
		const plein = Math.min(d, haut / h), k = Math.max(plein * echelle, Math.min(plein, 330 / h));   /* sous 330 lignes les textes ne se lisent plus */
		 const lp = Math.max(2, Math.round(l * k)), hp = Math.max(2, Math.round(h * k));
		if (toile.width !== lp || toile.height !== hp) { toile.width = lp; toile.height = hp; } return lp | hp << 16;
	};
	mk.cpu = 0;
	mk.image = () => { mk.cpu += (performance.now() - reprise - mk.cpu) * 0.05; return new Promise(f => {   /* attend le prochain rafraîchissement ; un écran à 120 ou 144 Hz est ramené vers 60 à 72 images par seconde */
		const vu = t => {
			if (avant && t - avant < 10.5) { requestAnimationFrame(vu); return; }
			const e = t - avant; avant = t; mk.images++;
			if (e > 0 && e < 250) {
				moyenne += (e - moyenne) * 0.05; mk.ips = 1000 / moyenne;
				if (regl[1] === 0 && !mk.essai && scene === 2) {   /* réglage automatique */
					if (moyenne > 24) { bonnes = 0; if (++lentes > 90 && echelle > 0.5) { echelle = Math.max(0.5, echelle * 0.84); lentes = 0; moyenne = 18; } } else { lentes = 0; if (moyenne < 17.6 && echelle < 1) { if (++bonnes > 1800) { echelle = Math.min(1, echelle * 1.1); bonnes = 0; } } else bonnes = 0; }
				}
			}
			reprise = performance.now(); f();
		}; requestAnimationFrame(vu);
	}); }; let reprise = 0;
	mk.etat = () => ({ scene, ips: mk.ips, cpu: mk.cpu, echelle, images: mk.images, l: toile.width, h: toile.height });

	/* ---------------------------------------------------------------- commandes */
	const B = { SELECT: 1, START: 8, HAUT: 0x10, DROITE: 0x20, BAS: 0x40, GAUCHE: 0x80, L: 0x100, R: 0x200, TRIANGLE: 0x1000, ROND: 0x2000, CROIX: 0x4000, CARRE: 0x8000 };
	const touches = new Set(); let scene = 0, enLigne = 0, conduite = 0, cine = 0, coups = 0, rx = 0, ry = 0, souris = 0, tape = null, survol = null, doigts = 0, dernierT = 0;
	const enJeu = () => scene === 2 && !cine; mk.appuyer = b => { coups |= b; }; mk.retour = () => { if (pret) coups |= enJeu() ? B.START : B.ROND; };
	const pointe = e => { const r = toile.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, yv((e.clientY - r.top) / r.height, r)]; };
	const yv = (y, r) => { const h = Math.min(r.height, r.width * 272 / 480); return (y * r.height - (r.height - h) / 2) / h; };   /* bandes noires si l'écran est plus haut que 16/9 */
	addEventListener('keydown', e => {
		if (e.metaKey || e.altKey || (e.ctrlKey && e.code !== 'ControlLeft')) return; if (!pret) return; mk.appareil = 0; if (/^(Arrow|Space|Tab|Backspace|Enter|Key|Quote)/.test(e.code)) e.preventDefault();
		if (!e.repeat) { touches.add(e.code); if (e.code === 'Escape') coups |= enJeu() ? B.START : B.ROND; if (e.code === 'KeyP') coups |= B.START; }
		else if (!enJeu() && e.code.startsWith('Arrow')) coups |= { ArrowUp: B.HAUT, ArrowDown: B.BAS, ArrowLeft: B.GAUCHE, ArrowRight: B.DROITE }[e.code];
	});
	addEventListener('keyup', e => touches.delete(e.code)); addEventListener('blur', () => { touches.clear(); souris = 0; });
	const jeu = $('jeu'); let vientDuDoigt = 0;
	jeu.addEventListener('mousedown', e => {
		if (performance.now() - vientDuDoigt < 800) return; mk.appareil = 0; e.preventDefault(); sonReveil();
		if (enJeu()) { if (document.pointerLockElement !== toile) capturer(); else souris |= 1 << e.button; } else if (e.button === 0) tape = pointe(e); else if (e.button === 2) coups |= B.ROND;
	});
	addEventListener('mouseup', e => { souris &= ~(1 << e.button); }); jeu.addEventListener('contextmenu', e => e.preventDefault());
	addEventListener('mousemove', e => {
		if (performance.now() - vientDuDoigt < 800) return;
		if (document.pointerLockElement === toile) { if (Math.abs(e.movementX) < 400) { const k = 0.0022 * regl[0] / 10; rx += e.movementX * k; ry += e.movementY * k; } } else if (e.target === toile || jeu.contains(e.target)) survol = pointe(e);
	});
	addEventListener('wheel', e => { if (!pret) return; const t = performance.now(); if (t - dernierT < 220) return; dernierT = t; if (enJeu()) coups |= B.HAUT; else coups |= e.deltaY > 0 ? B.BAS : B.HAUT; }, { passive: true });
	function capturer() { if (mk.tactile || mk.essai) return; try { const p = toile.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* le prochain clic réessaiera */ } }
	document.addEventListener('pointerlockchange', () => { if (document.pointerLockElement !== toile && enJeu() && !quitteMoi) coups |= B.START; quitteMoi = false; }); let quitteMoi = false;
	mk.scene = (s, l, c, k) => {
		const av = enJeu(); scene = s; enLigne = l; conduite = c; cine = k; const b = document.body; b.classList.toggle('en-jeu', enJeu()); b.classList.toggle('conduite', !!c); b.classList.toggle('en-ligne', !!l);
		if (enJeu() && !av && mk.appareil === 0) capturer(); if (!enJeu() && document.pointerLockElement === toile && !(scene === 2)) { quitteMoi = true; document.exitPointerLock(); }
		if (!enJeu()) relacher();
	};

	/* --- doigts : pouce gauche = marcher, pouce droit = regarder, boutons (le bouton de tir laisse aussi tourner) */
	const stick = { id: null, x: 0, y: 0, dx: 0, dy: 0 }, vues = new Map(), tenus = new Map();
	const BOUTONS = { 'b-tir': B.R, 'b-visee': B.L, 'b-recharge': B.SELECT, 'b-accroupi': B.BAS, 'b-arme': B.HAUT, 'b-fiche': B.DROITE, 'b-pause': B.START, 'b-gaz': B.R, 'b-frein': B.L };
	function relacher() { stick.id = null; stick.dx = stick.dy = 0; vues.clear(); tenus.clear(); $('stick').hidden = true; for (const n of Object.keys(BOUTONS)) $(n).classList.remove('tenu'); }
	function sous(t) { let m = null; for (const n of Object.keys(BOUTONS)) { const e = $(n); if (!e.offsetParent && getComputedStyle(e).display === 'none') continue; const r = e.getBoundingClientRect(); if (!r.width) continue; const d = Math.hypot(t.clientX - r.left - r.width / 2, t.clientY - r.top - r.height / 2) - r.width / 2; if (d < 9 && (!m || d < m[1])) m = [n, d]; } return m && m[0]; }
	const placer = () => { const s = $('stick'), R = s.offsetWidth / 2; s.style.left = stick.x - R + 'px'; s.style.top = stick.y - R + 'px'; s.firstElementChild.style.transform = `translate(${stick.dx * R * 0.8}px,${stick.dy * R * 0.8}px)`; };
	jeu.addEventListener('touchstart', e => {
		e.preventDefault(); vientDuDoigt = performance.now(); mk.appareil = 1; mk.tactile = true; document.body.classList.add('tactile'); sonReveil(); if (!mk.essai) pleinEcran();
		for (const t of e.changedTouches) {
			if (!enJeu()) { tape = pointe(t); continue; }
			const b = sous(t); if (b) { tenus.set(t.identifier, b); $(b).classList.add('tenu'); if (b !== 'b-tir' && b !== 'b-visee' && b !== 'b-gaz' && b !== 'b-frein') coups |= BOUTONS[b]; if (b === 'b-tir') vues.set(t.identifier, [t.clientX, t.clientY]); if (navigator.vibrate) navigator.vibrate(8); continue; }
			if (t.clientX < innerWidth * 0.45 && stick.id === null) { stick.id = t.identifier; const m = $('stick').offsetWidth / 2 || 60; stick.x = Math.max(m, t.clientX); stick.y = Math.min(innerHeight - m, t.clientY); stick.dx = stick.dy = 0; $('stick').hidden = false; placer(); }
			else vues.set(t.identifier, [t.clientX, t.clientY]);
		}
	}, { passive: false });
	jeu.addEventListener('touchmove', e => {
		e.preventDefault(); vientDuDoigt = performance.now();
		for (const t of e.changedTouches) {
			if (t.identifier === stick.id) { const R = ($('stick').offsetWidth || 120) * 0.4; let x = (t.clientX - stick.x) / R, y = (t.clientY - stick.y) / R; const n = Math.hypot(x, y); if (n > 1) { x /= n; y /= n; } stick.dx = x; stick.dy = y; placer(); }
			const v = vues.get(t.identifier); if (v) { const k = 2.6 / innerHeight * regl[0] / 10; rx += (t.clientX - v[0]) * k; ry += (t.clientY - v[1]) * k * 0.8; v[0] = t.clientX; v[1] = t.clientY; }
		}
	}, { passive: false });
	const fin = e => { vientDuDoigt = performance.now(); for (const t of e.changedTouches) { if (t.identifier === stick.id) { stick.id = null; stick.dx = stick.dy = 0; $('stick').hidden = true; } vues.delete(t.identifier); const b = tenus.get(t.identifier); if (b) { tenus.delete(t.identifier); if (![...tenus.values()].includes(b)) $(b).classList.remove('tenu'); } } };
	addEventListener('touchend', fin); addEventListener('touchcancel', fin);

	/* --- manette (disposition standard) */
	let padAv = 0; const mort = v => Math.abs(v) < 0.16 ? 0 : (v - Math.sign(v) * 0.16) / 0.84;
	mk.commandes = (H, o) => {
		let b = coups, x = 0, y = 0; coups = 0; const t = c => touches.has(c), ej = enJeu(), now = performance.now(), dt = Math.min(0.05, (now - (mk.t0 || now)) / 1000); mk.t0 = now;
		if (ej) {
			x = (t('KeyD') ? 1 : 0) - (t('KeyA') ? 1 : 0); y = (t('KeyS') ? 1 : 0) - (t('KeyW') ? 1 : 0); if (!conduite && !t('ShiftLeft') && !t('ShiftRight')) y *= 0.84;
			if (t('KeyR')) b |= B.SELECT; if (t('KeyC')) b |= B.BAS; if (t('KeyQ') || t('KeyE')) b |= B.HAUT; if (t('KeyF')) b |= B.DROITE; if (t('KeyV')) b |= B.TRIANGLE; if (t('Space')) b |= conduite ? B.L : B.R;
			if (souris & 1) b |= B.R; if (souris & 4) b |= B.L;
			const v = 2.2 * dt * regl[0] / 10; rx += ((t('ArrowRight') ? 1 : 0) - (t('ArrowLeft') ? 1 : 0)) * v; ry += ((t('ArrowDown') ? 1 : 0) - (t('ArrowUp') ? 1 : 0)) * v * 0.6;
			for (const n of tenus.values()) if (BOUTONS[n] === B.R || BOUTONS[n] === B.L) b |= BOUTONS[n];
			if (stick.id !== null) { x = stick.dx; y = stick.dy; }
		} else {
			if (t('ArrowUp') || t('KeyW')) b |= B.HAUT; if (t('ArrowDown') || t('KeyS')) b |= B.BAS; if (t('ArrowLeft') || t('KeyA')) b |= B.GAUCHE; if (t('ArrowRight') || t('KeyD')) b |= B.DROITE;
			if (t('Enter') || t('Space') || t('NumpadEnter')) b |= B.CROIX; if (t('Backspace')) b |= B.CARRE; if (t('KeyV')) b |= B.TRIANGLE;
		}
		const g = navigator.getGamepads ? [...navigator.getGamepads()].find(q => q && q.connected && q.mapping === 'standard') : null;
		if (g) {
			const p = i => g.buttons[i] && g.buttons[i].value > 0.35; let q = 0, gx = mort(g.axes[0]), gy = mort(g.axes[1]);
			if (p(9)) q |= B.START; if (p(12)) q |= B.HAUT; if (p(13)) q |= B.BAS; if (p(14)) q |= B.GAUCHE; if (p(15)) q |= B.DROITE; if (p(7) || p(5)) q |= B.R; if (p(6) || p(4)) q |= B.L; if (p(8)) q |= B.START;
			if (ej) { if (p(2)) q |= B.SELECT; if (p(1)) q |= B.BAS; if (p(3)) q |= B.HAUT; if (p(0) && conduite) q |= B.R; const vx = mort(g.axes[2]), vy = mort(g.axes[3]), v = 3.0 * dt * regl[0] / 10; rx += vx * (0.35 + 0.65 * Math.abs(vx)) * v; ry += vy * (0.35 + 0.65 * Math.abs(vy)) * v * 0.65; if (gx || gy) { x = gx; y = gy; } if (vx || vy) mk.appareil = 2; }
			else { if (p(0)) q |= B.CROIX; if (p(1)) q |= B.ROND; if (p(2)) q |= B.CARRE; if (p(3)) q |= B.TRIANGLE; if (Math.abs(gy) > 0.5) q |= gy < 0 ? B.HAUT : B.BAS; else if (Math.abs(gx) > 0.5) q |= gx < 0 ? B.GAUCHE : B.DROITE; }
			if (q || gx || gy) mk.appareil = 2; if (q && !padAv) sonReveil(); padAv = q; b |= q;
		}
		H[o] = x; H[o + 1] = y; H[o + 2] = rx; H[o + 3] = ry; rx = ry = 0;
		H[o + 4] = tape ? 1 : 0; if (tape) { H[o + 5] = tape[0]; H[o + 6] = tape[1]; } tape = null; H[o + 7] = survol ? 1 : 0; if (survol) { H[o + 8] = survol[0]; H[o + 9] = survol[1]; } survol = null;
		return b | 1 << 30;
	};

	/* ---------------------------------------------------------------- son */
	let ctx = null, noeud = null; const RESERVE = 5120;
	const OUVRIER = `registerProcessor('makila', class extends AudioWorkletProcessor {
		constructor() { super(); this.t = new Int16Array(65536); this.e = 0; this.l = 0; this.d = 0; this.port.onmessage = m => { const s = m.data; for (let i = 0; i < s.length; i++) this.t[(this.e + i) & 65535] = s[i]; this.e += s.length; this.d = Math.max(0, this.d - s.length / 2); }; }
		process(_, s) { const g = s[0][0], d = s[0][1] || g, n = g.length; for (let i = 0; i < n; i++) if (this.l < this.e) { g[i] = this.t[this.l & 65535] / 32768; d[i] = this.t[(this.l + 1) & 65535] / 32768; this.l += 2; } else g[i] = d[i] = 0;
			const la = (this.e - this.l) / 2 + this.d; if (la < ${RESERVE}) { const k = Math.min(4096, ${RESERVE} - la + 512); this.d += k; this.port.postMessage(k); } return true; } });`;
	const echantillons = n => { const a = Module._port_son(n) >> 1; return HEAP16.slice(a, a + 2 * n); };
	mk.sonPret = async () => {
		try {
			const C = window.AudioContext || window.webkitAudioContext; ctx = new C({ sampleRate: 44100, latencyHint: 'interactive' });
			if (ctx.audioWorklet) {
				const u = URL.createObjectURL(new Blob([OUVRIER], { type: 'text/javascript' })); await ctx.audioWorklet.addModule(u); noeud = new AudioWorkletNode(ctx, 'makila', { numberOfInputs: 0, outputChannelCount: [2] });
				noeud.port.onmessage = m => { const s = echantillons(m.data | 0); noeud.port.postMessage(s, [s.buffer]); };
			} else { noeud = ctx.createScriptProcessor(4096, 0, 2); noeud.onaudioprocess = e => { const s = echantillons(4096), g = e.outputBuffer.getChannelData(0), d = e.outputBuffer.getChannelData(1); for (let i = 0; i < 4096; i++) { g[i] = s[2 * i] / 32768; d[i] = s[2 * i + 1] / 32768; } }; }
			noeud.connect(ctx.destination); if (touche) sonReveil();
		} catch (e) { console.warn('son indisponible', e); }
	};
	let touche = false; function sonReveil() { touche = true; if (ctx && ctx.state !== 'running' && !document.hidden) ctx.resume().catch(() => {}); } mk.son = () => ctx && ctx.state;
	document.addEventListener('visibilitychange', () => { if (document.hidden) { if (enJeu() && !enLigne) coups |= B.START; touches.clear(); relacher(); if (ctx) ctx.suspend(); } else if (touche) sonReveil(); });
	addEventListener('keydown', () => { if (pret) sonReveil(); });

	/* ---------------------------------------------------------------- démarrage */
	function pleinEcran() { if (mk.android || document.fullscreenElement || !document.documentElement.requestFullscreen) return; document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => screen.orientation && screen.orientation.lock && screen.orientation.lock('landscape')).catch(() => {}); }
	$('b-plein').addEventListener('click', () => { if (document.fullscreenElement) document.exitFullscreen(); else pleinEcran(); });
	mk.quitter = () => { if (window.MakilaApp) window.MakilaApp.quitter(); else location.reload(); };
	mk.lancer = async () => {
		if (mk.tactile) document.body.classList.add('tactile'); if (mk.android) document.body.classList.add('android');
		try {
			infos = await (await fetch(base + 'liste.json', { cache: 'no-cache' })).json(); mk.liste = infos.fichiers;
			if (window.caches && !mk.android && !mk.essai) try { const n = 'makila-' + infos.version; for (const k of await caches.keys()) if (k.startsWith('makila-') && k !== n) await caches.delete(k); cache = await caches.open(n); } catch (e) { cache = null; }
			const file = infos.demarrage.slice(); attendus = file.reduce((a, n) => a + infos.fichiers[n][3], 0); const t = setInterval(() => { const p = Math.min(1, octets / attendus); $('charge-b').style.width = p * 100 + '%'; $('charge-t').textContent = p < 1 ? `Chargement : ${(octets / 1e6).toFixed(0)} sur ${(attendus / 1e6).toFixed(0)} Mo` : 'Préparation'; }, 120);
			const prets = new Promise((f, r) => { const s = document.createElement('script'); window.Module.onRuntimeInitialized = f; s.onerror = r; s.src = 'jeu.js?' + infos.version; document.body.append(s); }); await Promise.all([1, 2, 3, 4, 5, 6].map(async () => { while (file.length) await mk.fichier(file.shift()); }));
			clearInterval(t); $('charge-b').style.width = '100%'; $('charge-t').textContent = 'Préparation';
			const debut = async () => { $('accueil').classList.add('parti'); setTimeout(() => { $('accueil').hidden = true; }, 500); $('jeu').focus(); };
			await prets; pret = true;
			if (mk.essai || mk.android) { touche = mk.android; callMain([]); debut(); return; }
			$('charge').hidden = true; const j = $('jouer'); j.hidden = false; j.focus();
			const go = e => { e.preventDefault(); j.removeEventListener('click', go); touche = true; if (mk.tactile) pleinEcran(); callMain([]); sonReveil(); debut(); }; j.addEventListener('click', go);
		} catch (e) { console.error(e); mk.erreur('Le chargement a échoué. Vérifiez la connexion, puis rechargez la page.'); }
	};
	return mk;
})();
window.MK = MK;
var Module = { noInitialRun: true, print: t => console.log(t), printErr: t => console.warn(t), locateFile: f => f, onAbort: r => MK.erreur('Le jeu s\'est arrêté (' + r + '). Rechargez la page.') };
