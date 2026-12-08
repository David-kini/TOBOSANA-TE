class_name MarketStall
extends StaticBody3D
## Étal de marché : quatre poteaux, table, bâche colorée et quelques caisses. Origine = sol, face vers +Z.

const TARPS: Array[Color] = [Color(0.75, 0.3, 0.2), Color(0.2, 0.45, 0.7), Color(0.85, 0.7, 0.2), Color(0.3, 0.55, 0.3), Color(0.8, 0.8, 0.75)]

func build(variant: int = 0) -> void:
	var wood: StandardMaterial3D = StandardMaterial3D.new()
	wood.albedo_color = Color(0.4, 0.29, 0.18)
	wood.roughness = 0.9
	var tarp: StandardMaterial3D = StandardMaterial3D.new()
	tarp.albedo_color = TARPS[variant % TARPS.size()]
	tarp.roughness = 0.8
	tarp.cull_mode = BaseMaterial3D.CULL_DISABLED
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			_box(Vector3(0.08, 2.3, 0.08), Vector3(sx * 1.3, 1.15, sz * 1.0), wood)
	_box(Vector3(2.8, 0.06, 2.4), Vector3(0, 2.35, 0), tarp).rotation.x = 0.12
	_box(Vector3(2.4, 0.08, 0.9), Vector3(0, 0.85, 0.2), wood)
	for sx in [-0.9, 0.9]:
		_box(Vector3(0.1, 0.85, 0.7), Vector3(sx, 0.42, 0.2), wood)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = variant * 31 + 7
	for i in 5:
		var c: StandardMaterial3D = StandardMaterial3D.new()
		c.albedo_color = Color.from_hsv(rng.randf(), 0.6, 0.7)
		_box(Vector3(0.3, 0.14, 0.3), Vector3(-0.9 + i * 0.45, 0.96, 0.2), c)
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(2.4, 1.0, 0.9)
	cs.shape = bs
	cs.position = Vector3(0, 0.5, 0.2)
	add_child(cs)
	name = "Etal"

func _box(size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.position = pos
	mi.material_override = mat
	add_child(mi)
	return mi
