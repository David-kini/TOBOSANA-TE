class_name BananaFactory
extends RefCounted
## Bananier procédural (aucun modèle libre CC0 trouvé) : faux-tronc conique, 7 à 9 grandes feuilles arquées
## et retombantes, déchirées en lanières (comme les vrais bananiers), 1 à 2 feuilles sèches pendantes.
## Un seul maillage à couleurs de sommets (1 appel de dessin par variante via MultiMesh).

static var _mat: StandardMaterial3D
static var _cache: Dictionary = {}

static func material() -> StandardMaterial3D:
	if _mat == null:
		_mat = StandardMaterial3D.new()
		_mat.vertex_color_use_as_albedo = true
		_mat.vertex_color_is_srgb = true
		_mat.roughness = 0.55
		_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return _mat

static func make(variant: int) -> ArrayMesh:
	if _cache.has(variant):
		return _cache[variant]
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 9100 + variant * 17
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var H: float = rng.randf_range(2.0, 2.9)
	# faux-tronc
	var seg: int = 9
	var rings: int = 5
	for j in rings:
		var y0: float = H * float(j) / float(rings)
		var y1: float = H * float(j + 1) / float(rings)
		var r0: float = lerpf(0.16, 0.09, float(j) / float(rings))
		var r1: float = lerpf(0.16, 0.09, float(j + 1) / float(rings))
		for i in seg:
			var a0: float = TAU * float(i) / float(seg)
			var a1: float = TAU * float(i + 1) / float(seg)
			var streak: float = 0.75 + 0.25 * sin(a0 * 3.0 + float(j))
			var col: Color = Color(0.36, 0.40, 0.17).lerp(Color(0.30, 0.22, 0.12), 0.5 if j == 0 else 0.15) * streak
			col.a = 1.0
			st.set_color(col)
			var v: Array = [Vector3(cos(a0) * r0, y0, sin(a0) * r0), Vector3(cos(a1) * r0, y0, sin(a1) * r0), Vector3(cos(a1) * r1, y1, sin(a1) * r1), Vector3(cos(a0) * r1, y1, sin(a0) * r1)]
			for k in [0, 1, 2, 0, 2, 3]:
				st.set_normal(Vector3((v[k] as Vector3).x, 0.0, (v[k] as Vector3).z).normalized())
				st.add_vertex(v[k])
	# feuilles
	var n_leaves: int = rng.randi_range(9, 12)
	var top: Vector3 = Vector3(0, H, 0)
	for l in n_leaves:
		var az: float = TAU * float(l) / float(n_leaves) + rng.randf_range(-0.3, 0.3)
		var young: bool = l == 0
		var dry: bool = l >= n_leaves - rng.randi_range(1, 2)
		var L: float = rng.randf_range(2.2, 2.9) * (0.75 if young else 1.0)
		var W: float = rng.randf_range(0.75, 0.95)
		var lift: float = 1.1 if young else (rng.randf_range(0.45, 0.8) if not dry else -0.6)
		var col: Color = Color(0.16, 0.36, 0.06).lerp(Color(0.30, 0.50, 0.10), rng.randf())
		if dry:
			col = Color(0.42, 0.33, 0.17)
		_leaf(st, top + Vector3(0, rng.randf_range(-0.25, 0.1), 0), az, L, W, lift, col, rng, dry)
	var m: ArrayMesh = st.commit()
	_cache[variant] = m
	return m

static func _leaf(st: SurfaceTool, base: Vector3, az: float, L: float, W: float, lift: float, col: Color, rng: RandomNumberGenerator, dry: bool) -> void:
	var d: Vector3 = Vector3(cos(az), 0, sin(az))
	var side: Vector3 = d.cross(Vector3.UP).normalized()
	var n: int = 16
	var pts: Array = []
	for k in n + 1:
		var t: float = float(k) / float(n)
		var p: Vector3 = base + d * (L * t * 0.92) + Vector3.UP * (L * (lift * 0.9 * t - (0.95 if not dry else 0.3) * t * t))
		if dry:
			p = base + d * (0.35 * L * t) + Vector3.UP * (-L * 0.85 * t)
		var w: float = W * smoothstep(0.04, 0.22, t) * (1.0 - pow(t, 3.0)) * (0.4 if dry else 1.0)
		pts.append([p, w])
	for k in n:
		var tear_l: bool = k > 3 and rng.randf() < 0.28
		var tear_r: bool = k > 3 and rng.randf() < 0.28
		var p0: Vector3 = pts[k][0]
		var p1: Vector3 = pts[k + 1][0]
		var w0: float = pts[k][1]
		var w1: float = pts[k + 1][1]
		var nrm: Vector3 = (p1 - p0).cross(side).normalized()
		if nrm.y < 0.0:
			nrm = -nrm
		var shade: Color = col * (0.85 + 0.3 * float(k) / float(n))
		shade.a = 1.0
		for s in [-1.0, 1.0]:
			if (s < 0.0 and tear_l) or (s > 0.0 and tear_r):
				continue
			var droop0: Vector3 = Vector3.DOWN * w0 * 0.18
			var droop1: Vector3 = Vector3.DOWN * w1 * 0.18
			var e0: Vector3 = p0 + side * (s * w0 * 0.5) + droop0
			var e1: Vector3 = p1 + side * (s * w1 * 0.5) + droop1
			# petit jour entre les lanières (déchirures fines)
			var g: float = 0.012 if k > 2 else 0.0
			var q0: Vector3 = p0 + (p1 - p0) * g
			var q1: Vector3 = p1 - (p1 - p0) * g
			st.set_color(shade)
			for v in [q0, q1, e1, q0, e1, e0]:
				st.set_normal(nrm)
				st.add_vertex(v)
		# nervure centrale
		st.set_color(Color(0.55, 0.60, 0.30) if not dry else Color(0.35, 0.27, 0.15))
		var rib: Vector3 = side * 0.02
		for v in [p0 - rib, p1 - rib, p1 + rib + Vector3(0, 0.01, 0), p0 - rib, p1 + rib + Vector3(0, 0.01, 0), p0 + rib + Vector3(0, 0.01, 0)]:
			st.set_normal(nrm)
			st.add_vertex(v)
