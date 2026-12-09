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
uniform vec3 foam_color = vec3(0.86, 0.86, 0.80);
uniform float clarity = 0.55;          // mètres de visibilité dans l'eau
uniform float flow_speed = 0.35;      // m/s (x3 dans les rapides)
uniform float refraction = 0.03;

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
	vec3 water = mix(shallow_color, deep_color, smoothstep(0.0, 2.5, vdepth));

	// écume : bord de l'eau, autour des rochers (faible profondeur), rapides
	float nz = texture(tex_noise, wpos.xz * 0.12 + flow * 3.0).r;
	float nz2 = texture(tex_noise, wpos.xz * 0.45 - flow * 5.0).r;
	float shore = (1.0 - smoothstep(0.0, 0.18 + 0.15 * nz, vdepth)) * 0.6;
	float rap = rapid * smoothstep(0.30, 0.55, nz2 * 0.6 + nz * 0.6) * 1.2;
	float foam = clamp(shore * smoothstep(0.35, 0.6, nz2) + rap, 0.0, 1.0);
	float fk = foam * 0.85;
	// le fond vu à travers l'eau est déjà éclairé : il passe en émission ; l'eau elle-même est éclairée normalement
	ALBEDO = mix(water, foam_color, fk) * max(absorb, fk);
	EMISSION = bed * vec3(0.80, 0.78, 0.66) * (1.0 - absorb) * (1.0 - fk);
	ROUGHNESS = mix(0.16, 0.45, foam + rapid * 0.3);
	SPECULAR = 0.32;
	METALLIC = 0.0;
	// fondu au bord : pas de ligne dure entre l'eau et la berge
	ALPHA = clamp(smoothstep(0.0, 0.12, vdepth) + foam, 0.0, 1.0);
}
