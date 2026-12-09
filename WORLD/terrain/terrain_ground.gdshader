shader_type spatial;
// Sol texturé (PC) : textures photo Poly Haven (CC0), projection en coordonnées monde (pas d'UV).
// Poids portés par la couleur des sommets : r = terre nue (latérite), g = boue / route, b = sol forestier, a = roche.
// Le sol forestier mélange 3 textures (sol de forêt, feuilles mortes sèches, boue et feuilles) selon un bruit,
// avec des taches de mousse et une humidité variable. Deux échelles d'échantillonnage cassent la répétition.
uniform sampler2D tex_forest : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_forest_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_leaves : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_leaves_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_mudleaves : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_mudleaves_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_mud : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_mud_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_dirt : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_dirt_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_grass : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_grass_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 grass_tint = vec3(1.0);
uniform float grass_amount = 0.0;  // 0 = sol forestier ; 1 = herbe (village, champs) par plaques
uniform float tile_size = 3.0;
// Finition (Kivunda) : galets de rivière pour la roche, seconde terre rouge pour casser la latérite uniforme
uniform sampler2D tex_rock : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_rock_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float rock_tex_amount = 0.0;
uniform sampler2D tex_dirt2 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_dirt2_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float dirt2_amount = 0.0;
uniform sampler2D tex_dry : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float dry_amount = 0.0;
uniform vec3 moss_color = vec3(0.14, 0.19, 0.08);
uniform vec3 laterite_tint = vec3(1.0, 0.78, 0.62);
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// échantillonnage à deux échelles légèrement tournées : casse le motif répété
vec4 tex2(sampler2D t, vec2 uv, float blend) {
	vec2 uv2 = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * uv * 0.37 + vec2(0.31, 0.77);
	return mix(texture(t, uv), texture(t, uv2), blend);
}

void fragment() {
	vec2 uv = wpos.xz / tile_size;
	float n1 = texture(tex_noise, wpos.xz * 0.013).r;
	float n2 = texture(tex_noise, wpos.xz * 0.047 + vec2(0.4, 0.1)).r;
	float n3 = texture(tex_noise, wpos.xz * 0.38 + vec2(0.7, 0.3)).r;
	float b = smoothstep(0.35, 0.65, n2);

	// sol forestier : feuilles mortes / terre et racines / boue feuillue
	vec3 f_ground = tex2(tex_forest, uv, b).rgb;
	vec3 f_leaves = tex2(tex_leaves, uv * 1.3, b).rgb;
	vec3 f_mudl = tex2(tex_mudleaves, uv * 0.9, b).rgb;
	float wl = smoothstep(0.4, 0.7, n1);
	float wm = smoothstep(0.55, 0.8, n2) * (1.0 - wl);
	vec3 forest = mix(mix(f_ground, f_leaves, wl), f_mudl, wm);
	vec3 fn = mix(mix(tex2(tex_forest_n, uv, b).rgb, tex2(tex_leaves_n, uv * 1.3, b).rgb, wl), tex2(tex_mudleaves_n, uv * 0.9, b).rgb, wm);
	// mousse dans les creux humides
	float moss = smoothstep(0.65, 0.80, n3 * 0.55 + n1 * 0.45) * 0.42;
	forest = mix(forest, moss_color * (0.7 + 0.6 * dot(forest, vec3(0.33))), moss);
	// humidité : sol plus sombre par endroits
	forest *= 0.72 + 0.28 * n2;
	if (grass_amount > 0.0) {
		float gm = grass_amount * smoothstep(0.25, 0.55, n1 * 0.6 + n3 * 0.4);
		vec3 g = tex2(tex_grass, uv * 0.7, b).rgb * grass_tint * (0.85 + 0.3 * n2);
		forest = mix(forest, g, gm);
		fn = mix(fn, tex2(tex_grass_n, uv * 0.7, b).rgb, gm);
	}

	vec3 mud = tex2(tex_mud, uv * 0.8, b).rgb;
	vec3 dirt = tex2(tex_dirt, uv * 1.1, b).rgb * laterite_tint;
	vec3 dirt_n = tex2(tex_dirt_n, uv * 1.1, b).rgb;
	if (dirt2_amount > 0.0) {
		// grandes plaques (10-30 m) de terre rouge boueuse / caillouteuse et de sol sec : la latérite n'est plus uniforme
		float pa = smoothstep(0.42, 0.62, texture(tex_noise, wpos.xz * 0.011 + vec2(0.3, 0.8)).r) * dirt2_amount;
		dirt = mix(dirt, tex2(tex_dirt2, uv * 0.8, b).rgb * laterite_tint * 0.92, pa);
		dirt_n = mix(dirt_n, tex2(tex_dirt2_n, uv * 0.8, b).rgb, pa);
	}
	if (dry_amount > 0.0) {
		float pd = smoothstep(0.55, 0.75, texture(tex_noise, wpos.xz * 0.017 + vec2(0.61, 0.15)).r) * dry_amount;
		forest = mix(forest, tex2(tex_dry, uv * 0.9, b).rgb * vec3(1.0, 0.95, 0.85), pd * 0.6);
	}
	vec3 rock = vec3(0.36, 0.35, 0.33) * (0.6 + 0.8 * dot(dirt, vec3(0.333)));
	vec3 rock_n = vec3(0.5, 0.5, 1.0);
	if (rock_tex_amount > 0.0) {
		rock = mix(rock, tex2(tex_rock, uv * 1.4, b).rgb, rock_tex_amount);
		rock_n = mix(rock_n, tex2(tex_rock_n, uv * 1.4, b).rgb, rock_tex_amount);
	}
	vec4 w = COLOR;
	vec3 col = dirt * w.r + mud * w.g + forest * w.b + rock * w.a;
	vec3 nrm = dirt_n * w.r + tex2(tex_mud_n, uv * 0.8, b).rgb * w.g + fn * w.b + rock_n * w.a;
	float macro = 0.82 + 0.36 * n1;
	// au loin, la moyenne des mipmaps de l'herbe paraît paille : on assombrit et on verdit
	float far_k = smoothstep(180.0, 650.0, length(wpos - CAMERA_POSITION_WORLD)) * w.b;
	col = mix(col, col * vec3(0.72, 0.88, 0.62), far_k);
	ALBEDO = col * macro;
	SPECULAR = mix(0.5, 0.15, far_k);
	NORMAL_MAP = nrm;
	NORMAL_MAP_DEPTH = 1.4;
	ROUGHNESS = mix(0.95, 0.78, wm * w.b + w.g * 0.6);
}
