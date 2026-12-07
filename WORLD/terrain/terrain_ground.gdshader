shader_type spatial;
// Sol de forêt : mélange de 3 textures Poly Haven (CC0) par poids de matériaux portés par la couleur des sommets.
// r = terre nue, g = boue / route, b = sol forestier, a = roche. Projection par les coordonnées monde (pas d'UV).
uniform sampler2D tex_forest : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_mud : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D tex_dirt : source_color, filter_linear_mipmap, repeat_enable;
uniform float tile_size = 5.0;
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = wpos.xz / tile_size;
	vec3 forest = texture(tex_forest, uv).rgb;
	vec3 mud = texture(tex_mud, uv * 0.8).rgb;
	vec3 dirt = texture(tex_dirt, uv * 1.1).rgb;
	vec3 rock = vec3(0.36, 0.35, 0.33) * (0.6 + 0.8 * dot(dirt, vec3(0.333)));
	vec4 w = COLOR;
	vec3 col = dirt * w.r + mud * w.g + forest * w.b + rock * w.a;
	float macro = 0.85 + 0.3 * texture(tex_forest, wpos.xz * 0.011).r;
	ALBEDO = col * macro;
	ROUGHNESS = 0.95;
}
