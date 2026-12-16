shader_type spatial;
// Sol LÉGER (profil WEB, 16/12) : même rendu de principe que terrain_ground.gdshader (latérite, boue, herbe, roche
// mélangées par les poids de sommets COLOR) mais 5 lectures de texture par pixel au lieu d'environ 35, sans normal map.
// Le sol couvre la plus grande partie de l'écran : c'est lui qui coûtait le plus sur les cartes graphiques intégrées.
uniform sampler2D tex_forest : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_mud : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_dirt : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_grass : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_noise : filter_linear_mipmap, repeat_enable;
uniform vec3 grass_tint = vec3(1.0);
uniform float grass_amount = 0.0;
uniform float tile_size = 3.0;
uniform vec3 laterite_tint = vec3(1.0, 0.78, 0.62);
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = wpos.xz / tile_size;
	float n1 = texture(tex_noise, wpos.xz * 0.013).r;
	vec3 forest = texture(tex_forest, uv).rgb;
	if (grass_amount > 0.0) {
		vec3 g = texture(tex_grass, uv * 0.7).rgb * grass_tint;
		forest = mix(forest, g, grass_amount * smoothstep(0.3, 0.6, n1));
	}
	vec3 dirt = texture(tex_dirt, uv * 1.1).rgb * laterite_tint;
	vec3 mud = texture(tex_mud, uv * 0.8).rgb;
	vec3 rock = vec3(0.36, 0.35, 0.33) * (0.6 + 0.8 * dot(dirt, vec3(0.333)));
	vec4 w = COLOR;
	ALBEDO = (dirt * w.r + mud * w.g + forest * w.b + rock * w.a) * (0.82 + 0.36 * n1);
	SPECULAR = 0.3;
	ROUGHNESS = 0.92;
}
