class_name ForestScatter
extends Node3D
## Forêt tropicale simplifiée en instances (MultiMesh) : troncs + houppiers, hors route, sur pente modérée.
## Nombre d'arbres = max_trees * densité du profil. Modèles provisoires construits par code.

@export var max_trees: int = 1400
@export var scatter_seed: int = 77
@export var area: Rect2 = Rect2(0, 0, 512, 512)
@export var road_clearance_m: float = 7.0
@export var max_slope_deg: float = 30.0

var tree_count: int = 0

func build(gen: TerrainGenerator, density: float) -> int:
	var target: int = int(float(max_trees) * clampf(density, 0.0, 1.0))
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = scatter_seed
	var spots: Array[Transform3D] = []
	var crowns: Array[Transform3D] = []
	var tries: int = 0
	while spots.size() < target and tries < target * 6 + 100:
		tries += 1
		var x: float = rng.randf_range(area.position.x, area.end.x)
		var z: float = rng.randf_range(area.position.y, area.end.y)
		if gen.road != null and gen.road.distance_to_road(x, z) < road_clearance_m:
			continue
		var n: Vector3 = gen.normal_at(x, z)
		if rad_to_deg(acos(clampf(n.y, 0.0, 1.0))) > max_slope_deg:
			continue
		var h: float = gen.height_at(x, z)
		var s: float = rng.randf_range(0.7, 1.5)
		var yaw: float = rng.randf_range(0.0, TAU)
		var b: Basis = Basis(Vector3.UP, yaw).scaled(Vector3(s, s, s))
		spots.append(Transform3D(b, Vector3(x, h + 2.0 * s, z)))      # centre du tronc (hauteur 4 m)
		crowns.append(Transform3D(b, Vector3(x, h + 5.2 * s, z)))     # centre du houppier
	var trunk: CylinderMesh = CylinderMesh.new()
	trunk.top_radius = 0.18
	trunk.bottom_radius = 0.3
	trunk.height = 4.0
	trunk.radial_segments = 5
	trunk.rings = 1
	var crown: SphereMesh = SphereMesh.new()
	crown.radius = 2.4
	crown.height = 3.6
	crown.radial_segments = 6
	crown.rings = 3
	var mt: StandardMaterial3D = StandardMaterial3D.new()
	mt.albedo_color = Color(0.25, 0.17, 0.11)
	mt.roughness = 1.0
	var mc: StandardMaterial3D = StandardMaterial3D.new()
	mc.albedo_color = Color(0.12, 0.3, 0.1)
	mc.roughness = 1.0
	add_child(_multimesh(trunk, mt, spots))
	add_child(_multimesh(crown, mc, crowns))
	tree_count = spots.size()
	return tree_count

func _multimesh(mesh: Mesh, mat: Material, transforms: Array[Transform3D]) -> MultiMeshInstance3D:
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i in transforms.size():
		mm.set_instance_transform(i, transforms[i])
	var inst: MultiMeshInstance3D = MultiMeshInstance3D.new()
	inst.multimesh = mm
	inst.material_override = mat
	return inst
