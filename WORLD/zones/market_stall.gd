class_name MarketStall
extends StaticBody3D
## Étal de marché : poteaux en bois brut, bâche tendue (bleue, beige, blanche...), table en planches,
## tas de produits (tomates, mangues, bananes, légumes verts, oignons) et bassines en plastique.
## Origine = sol, face vers +Z. Les produits forment un seul maillage à couleurs de sommets (1 appel de dessin).

const TARPS: Array[Color] = [Color(0.13, 0.32, 0.72), Color(0.82, 0.76, 0.60), Color(0.13, 0.32, 0.72), Color(0.88, 0.88, 0.84),
	Color(0.80, 0.45, 0.12), Color(0.82, 0.76, 0.60), Color(0.20, 0.48, 0.30), Color(0.13, 0.32, 0.72)]
const PRODUCE: Array[Color] = [Color(0.62, 0.08, 0.04), Color(0.85, 0.48, 0.05), Color(0.85, 0.72, 0.10), Color(0.16, 0.35, 0.08), Color(0.45, 0.22, 0.25), Color(0.55, 0.40, 0.20)]
static var _wood: StandardMaterial3D
static var _planks: StandardMaterial3D
static var _vc: StandardMaterial3D

func build(variant: int = 0) -> void:
	if _wood == null:
		_wood = TownMaterials.tri("rough_wood", 1.2, Color(0.62, 0.52, 0.42))
		_planks = TownMaterials.tri("weathered_planks", 1.6, Color(0.9, 0.85, 0.78))
		_vc = StandardMaterial3D.new()
		_vc.vertex_color_use_as_albedo = true
		_vc.vertex_color_is_srgb = true
		_vc.roughness = 0.6
		_vc.cull_mode = BaseMaterial3D.CULL_DISABLED
	var tarp: StandardMaterial3D = StandardMaterial3D.new()
	tarp.albedo_color = TARPS[variant % TARPS.size()]
	tarp.roughness = 0.85
	tarp.cull_mode = BaseMaterial3D.CULL_DISABLED
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = variant * 31 + 7
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			var h: float = 2.45 if sz < 0.0 else 2.15
			var mi: MeshInstance3D = _box(Vector3(0.09, h, 0.09), Vector3(sx * 1.35, h * 0.5, sz * 1.05), _wood)
			mi.rotation = Vector3(rng.randf_range(-0.04, 0.04), 0, rng.randf_range(-0.04, 0.04))
	# bâche : légèrement affaissée au milieu (deux pans), débordant à l'avant
	var t1: MeshInstance3D = _box(Vector3(3.2, 0.03, 1.4), Vector3(0, 2.38, -0.55), tarp)
	t1.rotation.x = 0.16
	var t2: MeshInstance3D = _box(Vector3(3.2, 0.03, 1.5), Vector3(0, 2.2, 0.75), tarp)
	t2.rotation.x = 0.10
	_box(Vector3(3.2, 0.5, 0.02), Vector3(0, 1.95, 1.48), tarp).rotation.x = 0.05
	# table en planches sur tréteaux
	_box(Vector3(2.6, 0.06, 1.0), Vector3(0, 0.88, 0.25), _planks)
	for sx in [-1.0, 1.0]:
		_box(Vector3(0.08, 0.85, 0.9), Vector3(sx * 1.1, 0.42, 0.25), _wood)
	# produits en tas + bassines
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n_heaps: int = 5
	for i in n_heaps:
		var c: Color = PRODUCE[(variant + i * 2 + rng.randi_range(0, 1)) % PRODUCE.size()]
		var cx: float = -1.0 + float(i) * 0.5
		var r: float = 0.065 if c.r > 0.6 else 0.08
		_bowl(st, Vector3(cx, 0.91, 0.25), 0.21, Color(0.15, 0.3, 0.7) if i % 2 == 0 else Color(0.85, 0.85, 0.8))
		var layers: Array = [[0.0, 6, 0.13], [r * 1.5, 4, 0.08], [r * 2.8, 1, 0.0]]
		for l in layers:
			for k in int(l[1]):
				var a: float = TAU * float(k) / float(l[1]) + rng.randf()
				var p: Vector3 = Vector3(cx + cos(a) * float(l[2]), 0.97 + float(l[0]), 0.25 + sin(a) * float(l[2]))
				_blob(st, p, r * rng.randf_range(0.85, 1.1), c.darkened(rng.randf_range(0.0, 0.2)), 1.0 if c.g < 0.7 else 0.6)
	# sacs de charbon / de farine au sol
	for k in 2:
		_blob(st, Vector3(-1.6 + k * 3.2, 0.3, 0.6), 0.32, Color(0.75, 0.70, 0.60) if k == 0 else Color(0.12, 0.12, 0.12), 1.6)
	var pm: MeshInstance3D = MeshInstance3D.new()
	pm.mesh = st.commit()
	pm.material_override = _vc
	add_child(pm)
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(2.6, 1.0, 1.0)
	cs.shape = bs
	cs.position = Vector3(0, 0.5, 0.25)
	add_child(cs)
	name = "Etal"

func _blob(st: SurfaceTool, c: Vector3, r: float, col: Color, stretch_y: float) -> void:
	var seg: int = 7
	var rings: int = 4
	var verts: Array = []
	for j in rings + 1:
		var phi: float = PI * float(j) / float(rings)
		var row: Array = []
		for i in seg:
			var th: float = TAU * float(i) / float(seg)
			row.append(c + Vector3(sin(phi) * cos(th) * r, cos(phi) * r * stretch_y, sin(phi) * sin(th) * r))
		verts.append(row)
	st.set_color(col)
	for j in rings:
		for i in seg:
			var a: Vector3 = verts[j][i]
			var b: Vector3 = verts[j][(i + 1) % seg]
			var cc: Vector3 = verts[j + 1][(i + 1) % seg]
			var d: Vector3 = verts[j + 1][i]
			for v in [a, b, cc, a, cc, d]:
				st.set_normal(((v as Vector3) - c).normalized())
				st.add_vertex(v)

func _bowl(st: SurfaceTool, c: Vector3, r: float, col: Color) -> void:
	var seg: int = 10
	st.set_color(col)
	for i in seg:
		var a0: float = TAU * float(i) / float(seg)
		var a1: float = TAU * float(i + 1) / float(seg)
		var p0: Vector3 = c + Vector3(cos(a0) * r * 0.7, 0.0, sin(a0) * r * 0.7)
		var p1: Vector3 = c + Vector3(cos(a1) * r * 0.7, 0.0, sin(a1) * r * 0.7)
		var q0: Vector3 = c + Vector3(cos(a0) * r, 0.09, sin(a0) * r)
		var q1: Vector3 = c + Vector3(cos(a1) * r, 0.09, sin(a1) * r)
		for v in [p0, p1, q1, p0, q1, q0, c, p1, p0]:
			st.set_normal(Vector3.UP)
			st.add_vertex(v)

func _box(size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.position = pos
	mi.material_override = mat
	add_child(mi)
	return mi
