shader_type sky;
// Ciel réaliste, léger : dégradé selon la hauteur du soleil (jour, crépuscule orangé, nuit), disque du soleil,
// lune, étoiles (hachage, sans texture), voie lactée très discrète, une seule couche de nuages (1 lecture de texture
// de bruit + 1 pour l'ombrage). Pas de boucle : coût négligeable. Réglé par WORLD/environment/forest_environment.gd.

uniform vec3 sun_dir = vec3(0.0, 1.0, 0.0);    // direction VERS le soleil
uniform vec3 moon_dir = vec3(0.0, -1.0, 0.0);  // direction VERS la lune
uniform sampler2D cloud_tex : repeat_enable, filter_linear_mipmap;
uniform float cloud_cover : hint_range(0.0, 1.0) = 0.55;  // plus haut = moins de nuages
uniform float cloud_scale = 0.32;
uniform float cloud_drift = 0.0;               // décalage manuel (le script le fait avancer lentement)
uniform float moon_phase : hint_range(0.0, 1.0) = 0.8; // éclairement de la lune (1 = pleine)

float hash13(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

void sky() {
	vec3 d = EYEDIR;
	float sh = sun_dir.y;                                   // hauteur du soleil, -1..1
	float day = smoothstep(-0.14, 0.20, sh);                // 0 nuit, 1 plein jour
	float twi = exp(-pow((sh + 0.02) / 0.16, 2.0));         // 1 au lever / coucher du soleil
	float night = 1.0 - day;
	float h = clamp(d.y, 0.0, 1.0);

	// --- dégradé de base
	vec3 zen_d = vec3(0.10, 0.27, 0.62);
	vec3 hor_d = vec3(0.50, 0.65, 0.84);
	vec3 zen_n = vec3(0.004, 0.008, 0.024);
	vec3 hor_n = vec3(0.030, 0.045, 0.085);
	vec3 zen = mix(zen_n, zen_d, day);
	vec3 hor = mix(hor_n, hor_d, day);
	vec3 col = mix(hor, zen, pow(h, 0.42));

	// --- crépuscule : bande chaude côté soleil, ciel violacé en haut
	vec2 dxz = normalize(d.xz + vec2(1e-5));
	vec2 sxz = normalize(sun_dir.xz + vec2(1e-5));
	float toward = max(dot(dxz, sxz), 0.0);
	float band = pow(1.0 - h, 3.0);
	col = mix(col, vec3(1.0, 0.46, 0.18), twi * band * (0.25 + 0.75 * pow(toward, 3.0)) * 0.9);
	col = mix(col, vec3(0.30, 0.20, 0.38), twi * smoothstep(0.1, 0.8, h) * 0.35);

	// --- sol sous l'horizon (le terrain le cache presque toujours)
	vec3 gcol = mix(vec3(0.015, 0.02, 0.03), vec3(0.28, 0.27, 0.22), day);
	col = mix(col, gcol, smoothstep(0.0, -0.12, d.y));

	// --- étoiles + voie lactée (nuit, au-dessus de l'horizon)
	float vis = smoothstep(0.0, 0.10, d.y);
	if (night > 0.02 && d.y > -0.02) {
		vec3 p = d * 190.0;
		vec3 id = floor(p);
		vec3 f = fract(p) - 0.5;
		float r = hash13(id);
		float star = step(0.987, r) * smoothstep(0.34, 0.0, length(f + (vec3(hash13(id + 7.1), hash13(id + 3.3), hash13(id + 9.7)) - 0.5) * 0.5));
		star *= 0.35 + 3.0 * pow(fract(r * 91.7), 6.0);       // quelques étoiles plus brillantes
		vec3 sc = mix(vec3(0.75, 0.85, 1.0), vec3(1.0, 0.88, 0.72), fract(r * 53.1));
		float mw_axis = dot(d, normalize(vec3(0.35, 0.55, 0.75)));
		float mw = exp(-mw_axis * mw_axis * 14.0);
		float mw_n = texture(cloud_tex, d.xz / (d.y + 0.6) * 0.9 + 0.31).r;
		col += (sc * star * 1.6 + vec3(0.30, 0.34, 0.45) * mw * mw_n * 0.07) * night * night * vis;
	}

	// --- soleil
	float sd = dot(d, sun_dir);
	if (day > 0.02) {
		float disc = smoothstep(0.99955, 0.99975, sd);
		vec3 sun_col = mix(vec3(1.0, 0.55, 0.25), vec3(1.0, 0.96, 0.88), smoothstep(0.0, 0.35, sh));
		col += sun_col * (disc * 7.0 + pow(max(sd, 0.0), 220.0) * 1.2 + pow(max(sd, 0.0), 12.0) * 0.18 * (0.4 + twi)) * smoothstep(-0.05, 0.05, d.y + 0.03);
	}

	// --- lune : disque, léger halo, variations de surface (maria) tirées du bruit
	float md = dot(d, moon_dir);
	float moon_vis = smoothstep(-0.05, 0.12, moon_dir.y) * night;
	if (moon_vis > 0.01 && md > 0.99) {
		float mdisc = smoothstep(0.99962, 0.99978, md);
		vec3 up = abs(moon_dir.y) < 0.99 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
		vec3 tx = normalize(cross(up, moon_dir));
		vec3 ty = cross(moon_dir, tx);
		vec2 muv = vec2(dot(d, tx), dot(d, ty)) * 38.0;
		float maria = texture(cloud_tex, muv * 0.5 + 0.5).r;
		vec3 mcol = vec3(0.86, 0.88, 0.95) * (0.65 + 0.45 * maria);
		// phase : un croissant s'obtient en décalant un second disque noir
		float cut = smoothstep(0.99962, 0.99978, dot(d, normalize(moon_dir + tx * (1.0 - moon_phase) * 0.0016)));
		float lit = mix(mdisc * (1.0 - 0.0), mdisc * cut, 1.0 - step(0.95, moon_phase));
		col += mcol * lit * 1.5 * moon_vis;
	}
	col += vec3(0.35, 0.42, 0.60) * pow(max(md, 0.0), 220.0) * 0.18 * moon_vis * moon_phase;
	col += vec3(0.25, 0.32, 0.5) * pow(max(md, 0.0), 14.0) * 0.015 * moon_vis * moon_phase;

	// --- nuages : un plan à haute altitude projeté, ombrage côté lumière
	if (d.y > 0.015) {
		vec2 uv = d.xz / (d.y + 0.14) * cloud_scale + vec2(cloud_drift, cloud_drift * 0.35);
		float n = texture(cloud_tex, uv).r;
		float cov = smoothstep(cloud_cover, cloud_cover + 0.20, n) * smoothstep(0.015, 0.16, d.y);
		if (cov > 0.002) {
			vec3 ldir = day > 0.3 ? sun_dir : moon_dir;
			float n2 = texture(cloud_tex, uv + normalize(ldir.xz + vec2(1e-5)) * 0.018).r;
			float shade = clamp(0.62 + (n - n2) * 4.5, 0.30, 1.0);
			vec3 ccol_day = mix(vec3(0.50, 0.54, 0.62), vec3(1.0, 0.98, 0.95), shade);
			vec3 ccol_twi = mix(vec3(0.38, 0.28, 0.34), vec3(1.0, 0.62, 0.38), shade) ;
			vec3 ccol_night = vec3(0.010, 0.014, 0.028) + vec3(0.055, 0.068, 0.10) * shade * moon_vis * moon_phase;
			vec3 ccol = mix(ccol_night, ccol_day, day);
			ccol = mix(ccol, ccol_twi, twi * 0.85);
			col = mix(col, ccol, cov * 0.92);
		}
	}
	COLOR = col;
}
