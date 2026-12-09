shader_type spatial;
render_mode cull_disabled, depth_draw_always, specular_schlick_ggx;
// Eau de la Luhoma : couleur selon la profondeur réelle (tampon de profondeur), réfraction du lit,
// écume le long des berges, autour des rochers et dans les rapides, courant qui défile dans le sens de la rivière.
// Couleur des sommets r = rapide (1 au cœur du rapide). UV : u en travers, v = abscisse * 0.08.

uniform sampler2D tex_noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_wave_n : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 shallow_color = vec3(0.24, 0.21, 0.13);   // eau peu profonde : brun (rivière chargée de latérite)
uniform vec3 deep_color = vec3(0.035, 0.065, 0.05);      // fosses : vert-brun sombre
uniform vec3 foam_color = vec3(0.93, 0.93, 0.89);
uniform float clarity = 0.55;          // mètres de visibilité dans l'eau
uniform float flow_speed = 0.35;      // m/s (x3 dans les rapides)
uniform float refraction = 0.03;
uniform int debug_mode = 0;   // 1 = rapide (rouge), 2 = profondeur (gris, 0-3 m), 3 = écume, 4 = bruit

varying float rapid;
varying vec3 wpos;

void vertex() {
	rapid = COLOR.r;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// petites vagues dans les rapides
	float t = TIME * 2.0;
	VERTEX.y += rapid * 0.12 * sin(wpos.x * 1.3 + t) * sin(wpos.z * 1.1 - t * 1.3);
}

void fragment() {
	float speed = flow_speed * (1.0 + 2.5 * rapid);
	vec2 flow = vec2(0.0, -TIME * speed * 0.08);
	vec2 uv_a = vec2(UV.x * 3.0, UV.y) * 1.6 + flow;
	vec2 uv_b = vec2(UV.x * 2.0, UV.y) * 0.9 + flow * 1.4 + vec2(0.37, 0.11);
	vec3 n1 = texture(tex_wave_n, uv_a).rgb;
	vec3 n2 = texture(tex_wave_n, uv_b).rgb;
	vec3 nrm = normalize(mix(n1, n2, 0.5) * 2.0 - 1.0);
	NORMAL_MAP = mix(n1, n2, 0.5);
	NORMAL_MAP_DEPTH = 0.6 + 1.4 * rapid;

	// profondeur de l'eau au pixel : distance entre la surface et le fond opaque derrière
	vec2 ruv = SCREEN_UV + nrm.xy * refraction;
	float d_raw = texture(depth_tex, ruv).r;
	vec4 ndc = vec4(SCREEN_UV * 2.0 - 1.0, d_raw, 1.0);
	vec4 view = INV_PROJECTION_MATRIX * ndc;
	view.xyz /= view.w;
	float water_depth = max(0.0, -view.z - (-VERTEX.z));
	// si le fond réfracté est devant la surface (objet au-dessus), on reprend le pixel non décalé
	if (water_depth <= 0.0) {
		ruv = SCREEN_UV;
		d_raw = texture(depth_tex, ruv).r;
		ndc = vec4(SCREEN_UV * 2.0 - 1.0, d_raw, 1.0);
		view = INV_PROJECTION_MATRIX * ndc;
		view.xyz /= view.w;
		water_depth = max(0.0, -view.z + VERTEX.z);
	}
	// épaisseur traversée en vertical (approximation)
	vec3 up_view = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float vdepth = water_depth * clamp(abs(dot(VIEW, up_view)), 0.15, 1.0);
	vec3 bed = texture(screen_tex, ruv).rgb;
	float absorb = 1.0 - exp(-vdepth / clarity);
	// nuances de profondeur : brun clair au bord, vert-brun à mi-profondeur, sombre dans les fosses
	vec3 mid_color = vec3(0.11, 0.13, 0.08);
	vec3 water = mix(shallow_color, mid_color, smoothstep(0.0, 1.0, vdepth));
	water = mix(water, deep_color, smoothstep(1.0, 3.0, vdepth));
	// distance : au loin, l'angle rasant fait refléter presque tout le ciel (eau « bleu piscine ») ;
	// on atténue ce reflet et on garde la couleur propre de l'eau
	float dist = length(VERTEX);
	// le reflet dépend surtout de l'angle : vue rasante (de loin ou de haut) = presque tout le ciel
	vec3 up_v = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float graze = 1.0 - clamp(abs(dot(VIEW, up_v)), 0.0, 1.0);
	float far_w = max(smoothstep(15.0, 160.0, dist), smoothstep(0.75, 0.97, graze) * 0.8);

	// écume : en traînées allongées dans le sens du courant (rapides) et en collerette autour des rochers et des berges.
	// (avant : un seuil trop bas couvrait TOUT le rapide d'une écume uniforme, qui se lisait comme de l'eau grise)
	float nz = texture(tex_noise, wpos.xz * 0.12 + flow * 3.0).r;
	float nz2 = texture(tex_noise, wpos.xz * 0.45 - flow * 5.0).r;
	float streak = texture(tex_noise, vec2(UV.x * 5.0, UV.y * 0.7) + flow * 2.2).r;   // étiré le long de la rivière
	float streak2 = texture(tex_noise, vec2(UV.x * 11.0, UV.y * 1.6) + flow * 3.1 + vec2(0.5, 0.2)).r;
	float rap = rapid * smoothstep(0.56, 0.72, streak * 0.65 + streak2 * 0.35) * (0.55 + 0.45 * smoothstep(0.4, 0.7, nz2));
	// collerette : faible profondeur devant un rocher ou une berge, découpée par le bruit
	float ring = 1.0 - smoothstep(0.0, 0.10 + 0.25 * rapid, vdepth);
	float shore = ring * smoothstep(0.35, 0.65, nz2) * (0.55 + 0.45 * rapid);
	float foam = clamp(max(rap, shore), 0.0, 1.0);
	float fk = foam * 0.95;
	// le fond vu à travers l'eau est déjà éclairé : il passe en émission ; l'eau elle-même est éclairée normalement
	ALBEDO = mix(water, foam_color, fk) * max(absorb, fk);
	// écume : blanche et mate ; petit apport émissif pour qu'elle reste lisible à l'ombre des berges
	EMISSION = bed * vec3(0.80, 0.78, 0.66) * (1.0 - absorb) * (1.0 - fk) + foam_color * fk * 0.18;
	ROUGHNESS = mix(mix(0.16, 0.28, far_w), 0.5, foam + rapid * 0.3);
	SPECULAR = mix(mix(0.32, 0.22, smoothstep(0.8, 2.5, vdepth)), 0.08, far_w);
	ALBEDO = mix(ALBEDO, ALBEDO + vec3(0.07, 0.06, 0.035), far_w * (1.0 - fk));
	METALLIC = 0.0;
	// fondu au bord : pas de ligne dure entre l'eau et la berge
	ALPHA = clamp(smoothstep(0.0, 0.12, vdepth) + foam, 0.0, 1.0);
	if (debug_mode > 0) {
		vec3 dbg = vec3(nz, nz2, 0.0);
		if (debug_mode == 1) { dbg = vec3(rapid, 0.0, 0.0); }
		if (debug_mode == 2) { dbg = vec3(clamp(vdepth / 3.0, 0.0, 1.0)); }
		if (debug_mode == 3) { dbg = vec3(foam); }
		ALBEDO = vec3(0.0);
		EMISSION = dbg;
		ALPHA = 1.0;
	}
}
