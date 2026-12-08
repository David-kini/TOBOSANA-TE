class_name PlankBridge
extends StaticBody3D
## Pont en bois fictif. Origine = milieu du tablier (face supérieure), +Z = sens de la traversée.

const WOOD_TEX: String = "res://ASSETS/models/buildings/maisons_africaines/textures/weathered_planks_Diffuse_1k.jpg"
var length: float = 18.0
var width: float = 7.4
var pier_depth: float = 5.0

func build(abutment_depth: float = 2.0) -> void:
	var wood: StandardMaterial3D = StandardMaterial3D.new()
	wood.albedo_texture = load(WOOD_TEX)
	wood.albedo_color = Color(0.72, 0.6, 0.5)
	wood.uv1_triplanar = true
	wood.uv1_scale = Vector3(0.7, 0.7, 0.7)
	wood.roughness = 0.9
	var dark: StandardMaterial3D = wood.duplicate()
	dark.albedo_color = Color(0.42, 0.34, 0.28)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 77
	var planks: int = int(length / 0.42)
	for i in planks:
		var z: float = -length * 0.5 + (float(i) + 0.5) * length / float(planks)
		_box(Vector3(width, 0.1, length / float(planks) - 0.02), Vector3(0, -0.05 + rng.randf_range(-0.008, 0.008), z), wood)
	for sx in [-1.0, 1.0]:
		var x: float = sx * (width * 0.5 - 0.15)
		_box(Vector3(0.3, 0.35, length + 1.0), Vector3(x, -0.3, 0), dark)
		_box(Vector3(0.1, 0.1, length), Vector3(x, 1.0, 0), dark)
		_box(Vector3(0.08, 0.08, length), Vector3(x, 0.5, 0), dark)
		var posts: int = int(length / 2.0) + 1
		for i in posts:
			var z: float = -length * 0.5 + float(i) * length / float(posts - 1)
			_box(Vector3(0.14, 1.15, 0.14), Vector3(x, 0.45, z), dark)
	for k in range(-2, 3):
		var z: float = float(k) * length * 0.2
		for sx in [-1.0, 1.0]:
			_box(Vector3(0.4, pier_depth, 0.4), Vector3(sx * (width * 0.5 - 0.6), -pier_depth * 0.5 - 0.1, z), dark)
		_box(Vector3(width, 0.25, 0.3), Vector3(0, -0.45, z), dark)
	for sz in [-1.0, 1.0]:
		_box(Vector3(width + 0.6, abutment_depth, 1.4), Vector3(0, -abutment_depth * 0.5 - 0.1, sz * (length * 0.5 + 0.2)), dark)
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(width, 0.3, length + 1.4)
	cs.shape = bs
	cs.position = Vector3(0, -0.15, 0)
	add_child(cs)
	for sx in [-1.0, 1.0]:
		var rc: CollisionShape3D = CollisionShape3D.new()
		var rs: BoxShape3D = BoxShape3D.new()
		rs.size = Vector3(0.2, 1.2, length)
		rc.shape = rs
		rc.position = Vector3(sx * (width * 0.5 - 0.15), 0.6, 0)
		add_child(rc)
	name = "PontEnBois"

func _box(size: Vector3, pos: Vector3, mat: Material) -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.position = pos
	mi.material_override = mat
	add_child(mi)
