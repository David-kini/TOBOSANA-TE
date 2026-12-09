class_name FarBackdrop
extends MeshInstance3D
## Relief lointain (collines boisées, montagnes du Plateau de Mulenge) au-delà du terrain chargé : un seul maillage
## grossier (pas de 48 m) sur 7 x 7 km, sans collision, légèrement sous le terrain détaillé. Couleurs de sommets :
## forêt sombre sur les pentes, savane plus claire en bas, roche et herbe rase vers les sommets.

func build(gen: TerrainGenerator, center: Vector2, half: float = 3500.0, step: float = 48.0) -> void:
	var n: int = int(half * 2.0 / step)
	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.seed = 991
	noise.frequency = 0.0009
	noise.fractal_octaves = 5
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hs: Array = []
	for j in n + 1:
		var row: PackedFloat32Array = PackedFloat32Array()
		for i in n + 1:
			var x: float = center.x - half + float(i) * step
			var z: float = center.y - half + float(j) * step
			var d: float = maxf(absf(x - center.x), absf(z - center.y))
			var far_t: float = smoothstep(700.0, 2200.0, d)
			# au loin : grandes collines et montagnes ajoutées au relief du jeu
			var h: float = gen.natural_height_at(x, z) - 1.5
			if d < 760.0:
				# sous la carte jouable : toujours sous le terrain détaillé (rivière, plateformes comprises)
				var lo: float = INF
				for o in [Vector2.ZERO, Vector2(step * 0.5, 0), Vector2(-step * 0.5, 0), Vector2(0, step * 0.5), Vector2(0, -step * 0.5)]:
					lo = minf(lo, gen.height_at(x + o.x, z + o.y))
				h = minf(h, lo - 3.0)
			h += far_t * (noise.get_noise_2d(x, z) * 0.5 + 0.5) * 260.0
			row.append(h)
		hs.append(row)
	for j in n:
		for i in n:
			var v: Array = []
			for q in [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]]:
				var x: float = center.x - half + float(q[0]) * step
				var z: float = center.y - half + float(q[1]) * step
				v.append(Vector3(x, (hs[q[1]] as PackedFloat32Array)[q[0]], z))
			for tri in [[0, 2, 1], [0, 3, 2]]:
				var a: Vector3 = v[tri[0]]
				var b: Vector3 = v[tri[1]]
				var c: Vector3 = v[tri[2]]
				var nrm: Vector3 = (b - a).cross(c - a).normalized()
				if nrm.y < 0.0:
					nrm = -nrm
				for k in 3:
					var p: Vector3 = v[tri[k]]
					st.set_normal(nrm)
					st.set_color(_color(p, nrm, noise))
					st.add_vertex(p)
	mesh = st.commit()
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = 1.0
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	name = "ReliefLointain"

func _color(p: Vector3, n: Vector3, noise: FastNoiseLite) -> Color:
	var forest: Color = Color(0.13, 0.22, 0.08)
	var savanna: Color = Color(0.36, 0.42, 0.20)
	var high: Color = Color(0.32, 0.36, 0.24)
	var v: float = noise.get_noise_2d(p.x * 3.1, p.z * 3.1) * 0.5 + 0.5
	var c: Color = forest.lerp(savanna, smoothstep(0.45, 0.75, v))
	c = c.lerp(high, smoothstep(180.0, 300.0, p.y))
	c = c.lerp(Color(0.40, 0.34, 0.28), smoothstep(0.55, 0.35, n.y) * 0.6)
	return c
