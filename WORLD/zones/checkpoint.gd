class_name Checkpoint
extends StaticBody3D
## Poste de contrôle FICTIF sur la route : sacs de terre, barrière, abri, panneau vierge. Aucun insigne réel.
## Origine = centre de la route, +Z = sens de la route. Largeur de route traitée : 7 m.

func _ready() -> void:
	var sand: StandardMaterial3D = _mat(Color(0.5, 0.42, 0.28))
	var wood: StandardMaterial3D = _mat(Color(0.32, 0.22, 0.14))
	var metal: StandardMaterial3D = _mat(Color(0.35, 0.35, 0.36))
	var paint_r: StandardMaterial3D = _mat(Color(0.65, 0.12, 0.1))
	var paint_w: StandardMaterial3D = _mat(Color(0.85, 0.85, 0.82))
	for side in [-1.0, 1.0]:
		var x: float = side * 5.0
		_box(Vector3(2.6, 0.9, 0.9), Vector3(x, 0.45, 0.0), sand)          # mur de sacs
		_box(Vector3(2.2, 0.5, 0.7), Vector3(x, 1.15, 0.0), sand)
	_box(Vector3(0.25, 1.6, 0.25), Vector3(-3.3, 0.8, 0.0), metal)         # poteau
	for i in 6:                                                              # barrière rouge et blanche
		_box(Vector3(1.1, 0.14, 0.14), Vector3(-2.7 + float(i) * 1.1, 1.3, 0.0), paint_r if i % 2 == 0 else paint_w)
	_box(Vector3(3.2, 2.4, 3.0), Vector3(-9.0, 1.2, 1.0), wood)           # abri
	var roof: MeshInstance3D = _box(Vector3(3.8, 0.15, 3.6), Vector3(-9.0, 2.55, 1.0), metal)
	roof.rotation_degrees = Vector3(0, 0, 4)
	_box(Vector3(0.12, 2.2, 0.12), Vector3(7.5, 1.1, -4.0), wood)         # panneau
	_box(Vector3(1.6, 0.9, 0.08), Vector3(7.5, 2.1, -4.0), paint_w)
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(4.0, 1.6, 1.0)
	cs.shape = bs
	cs.position = Vector3(-5.0, 0.8, 0.0)
	add_child(cs)
	var cs2: CollisionShape3D = CollisionShape3D.new()
	cs2.shape = bs
	cs2.position = Vector3(5.0, 0.8, 0.0)
	add_child(cs2)

func _mat(c: Color) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.95
	return m

func _box(size: Vector3, pos: Vector3, mat: StandardMaterial3D) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	add_child(mi)
	return mi
