class_name Watchtower
extends StaticBody3D
## Mirador en bois fictif : quatre pieds, plateforme, garde-corps, toit de tôle, échelle, drapeau uni (insigne à décider). Origine = pied, au sol.

var height: float = 8.0

func build(h: float = 8.0) -> void:
	height = h
	var wood: StandardMaterial3D = StandardMaterial3D.new()
	wood.albedo_color = Color(0.36, 0.26, 0.17)
	wood.roughness = 0.9
	var tin: StandardMaterial3D = StandardMaterial3D.new()
	tin.albedo_color = Color(0.5, 0.36, 0.28)
	tin.metallic = 0.5
	tin.roughness = 0.6
	var cloth: StandardMaterial3D = StandardMaterial3D.new()
	cloth.albedo_color = Color(0.1, 0.3, 0.65)
	cloth.cull_mode = BaseMaterial3D.CULL_DISABLED
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			var leg: MeshInstance3D = _box(Vector3(0.22, height + 1.5, 0.22), Vector3(sx * 1.6, (height - 1.5) * 0.5, sz * 1.6), wood)
			leg.rotation = Vector3(-sz * 0.03, 0, sx * 0.03)
	for k in 3:
		var y: float = 1.5 + float(k) * (height - 2.0) / 3.0
		for sx in [-1.0, 1.0]:
			_box(Vector3(0.1, 0.1, 3.4), Vector3(sx * 1.6, y, 0), wood)
		for sz in [-1.0, 1.0]:
			_box(Vector3(3.4, 0.1, 0.1), Vector3(0, y + 0.4, sz * 1.6), wood)
	_box(Vector3(3.8, 0.18, 3.8), Vector3(0, height, 0), wood)
	for sx in [-1.0, 1.0]:
		_box(Vector3(0.08, 1.0, 3.8), Vector3(sx * 1.85, height + 0.6, 0), wood)
	for sz in [-1.0, 1.0]:
		_box(Vector3(3.8, 1.0, 0.08), Vector3(0, height + 0.6, sz * 1.85), wood)
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			_box(Vector3(0.12, 2.2, 0.12), Vector3(sx * 1.85, height + 1.1, sz * 1.85), wood)
	var roof: MeshInstance3D = _box(Vector3(4.6, 0.1, 4.6), Vector3(0, height + 2.3, 0), tin)
	roof.rotation = Vector3(0.12, 0, 0)
	var ladder: MeshInstance3D = _box(Vector3(0.7, height + 1.0, 0.08), Vector3(0, height * 0.5, 1.72), wood)
	ladder.rotation = Vector3(0.0, 0, 0)
	_box(Vector3(0.06, 2.6, 0.06), Vector3(1.85, height + 2.0, -1.85), wood)
	_box(Vector3(1.3, 0.8, 0.02), Vector3(2.5, height + 3.0, -1.85), cloth)
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			var cs: CollisionShape3D = CollisionShape3D.new()
			var bs: BoxShape3D = BoxShape3D.new()
			bs.size = Vector3(0.3, height, 0.3)
			cs.shape = bs
			cs.position = Vector3(sx * 1.6, height * 0.5, sz * 1.6)
			add_child(cs)
	name = "Mirador"

func _box(size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.position = pos
	mi.material_override = mat
	add_child(mi)
	return mi
