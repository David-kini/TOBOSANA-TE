class_name RiverWater
extends MeshInstance3D
## Surface de la rivière : ruban qui suit la ligne de la rivière au niveau de l'eau.
## Avec une rivière irrégulière (RiverSpec.irregular > 0) : largeur propre à chaque rive, couleur des sommets r = rapide,
## et matériau à shader (profondeur, écume, courant) au lieu du matériau uni.

const SHADER: Shader = preload("res://WORLD/roads/river_water.gdshader")

func build(river: RiverSpec, extra_width: float = 5.0) -> void:
	var fancy: bool = river.irregular > 0.0
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var step: float = 4.0 if fancy else 6.0
	var cols: int = 8 if fancy else 1
	var n: int = int(ceil(river.total_length / step))
	var rows: Array = []
	for i in n + 1:
		var s: float = minf(float(i) * step, river.total_length)
		var p: Vector2 = river.point_at(s)
		var a: Vector2 = river.point_at(s - 3.0)
		var b: Vector2 = river.point_at(s + 3.0)
		var dir: Vector2 = (b - a).normalized()
		var nrm: Vector2 = Vector2(-dir.y, dir.x)
		var y: float = river.level_at_s(s)
		# côté +nrm : même convention que RiverSpec.side_of (produit vectoriel positif)
		var hl: float = river.half_width_at(s, 1.0) + extra_width * 0.5
		var hr: float = river.half_width_at(s, -1.0) + extra_width * 0.5
		var row: Array = []
		for c in cols + 1:
			var u: float = float(c) / float(cols)
			var off: float = lerpf(hl, -hr, u)
			row.append(Vector3(p.x + nrm.x * off, y, p.y + nrm.y * off))
		rows.append([row, s, river.rapid_weight(s)])
	for i in n:
		var r0: Array = rows[i]
		var r1: Array = rows[i + 1]
		for c in cols:
			var v: Array = [r0[0][c], r0[0][c + 1], r1[0][c], r1[0][c + 1]]
			var u0: float = float(c) / float(cols)
			var u1: float = float(c + 1) / float(cols)
			var uv: Array = [Vector2(u0, r0[1] * 0.08), Vector2(u1, r0[1] * 0.08), Vector2(u0, r1[1] * 0.08), Vector2(u1, r1[1] * 0.08)]
			var col: Array = [r0[2], r0[2], r1[2], r1[2]]
			for idx in [0, 2, 1, 1, 2, 3]:
				st.set_uv(uv[idx])
				st.set_color(Color(col[idx], 0, 0))
				st.set_normal(Vector3.UP)
				st.add_vertex(v[idx])
	st.generate_tangents()
	mesh = st.commit()
	if fancy:
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = SHADER
		sm.set_shader_parameter("tex_noise", _noise_tex(false))
		sm.set_shader_parameter("tex_wave_n", _noise_tex(true))
		material_override = sm
	else:
		var m: StandardMaterial3D = StandardMaterial3D.new()
		m.albedo_color = Color(0.16, 0.27, 0.22, 0.82)
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.roughness = 0.06
		m.metallic = 0.25
		m.metallic_specular = 0.9
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	name = "Eau"

## Texture de bruit générée tout de suite (NoiseTexture2D se génère en arrière-plan : vide pendant les premières images).
static func _noise_tex(normal: bool) -> ImageTexture:
	var fn: FastNoiseLite = FastNoiseLite.new()
	fn.frequency = 0.02 if normal else 0.01
	fn.fractal_octaves = 4
	var img: Image = fn.get_seamless_image(512, 512)
	img.convert(Image.FORMAT_RGBA8)
	if normal:
		img.bump_map_to_normal_map(6.0)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)
