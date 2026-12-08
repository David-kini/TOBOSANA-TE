class_name HidingSpots
extends Node3D
## Fourrés où le joueur peut se cacher en s'accroupissant : touffes denses de buissons, zone de détection par sphère.
## Chaque cachette est dans le groupe "hiding_spot" ; `spots` donne les positions pour les tests et l'IA.

const VEG: String = "res://ASSETS/models/vegetation/"
const MODELS: Array[String] = ["shrub_03", "shrub_04", "fern_02"]
var spots: Array[Vector3] = []
var radius: float = 2.6

var _seed: int = 0

## Choisit les emplacements (à faire AVANT le chargement de la forêt pour que les arbres s'écartent des fourrés).
func plan(gen: TerrainGenerator, road: PlanRoad, river: RiverSpec, clearings: Array[Vector3], count: int, seed_value: int, min_road: float = 14.0, max_road: float = 70.0) -> void:
	_seed = seed_value
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_value
	var tries: int = 0
	while spots.size() < count and tries < count * 40:
		tries += 1
		var s: float = rng.randf_range(0.0, road.total_length)
		var q: Vector2 = road.point_at(s)
		var a: float = rng.randf_range(0.0, TAU)
		var d: float = rng.randf_range(min_road, max_road)
		var x: float = q.x + cos(a) * d
		var z: float = q.y + sin(a) * d
		if road.distance_to_road(x, z) < min_road or river.distance_to(x, z) < river.width * 0.5 + 8.0:
			continue
		var blocked: bool = false
		for c in clearings:
			if Vector2(x - c.x, z - c.y).length() < c.z + 3.0:
				blocked = true
				break
		if blocked or rad_to_deg(acos(clampf(gen.normal_at(x, z).y, 0.0, 1.0))) > 20.0:
			continue
		var close: bool = false
		for o in spots:
			if Vector2(o.x - x, o.z - z).length() < 20.0:
				close = true
				break
		if close:
			continue
		spots.append(Vector3(x, gen.height_at(x, z), z))

## Pose les buissons et les zones de détection.
func build(gen: TerrainGenerator) -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = _seed + 1
	for k in MODELS.size():
		var plist: Array[Dictionary] = ModelBatch.parts("%s%s/%s_1k.gltf" % [VEG, MODELS[k], MODELS[k]])
		var tr: Array = []
		for sp in spots:
			var n: int = 9 if k < 2 else 6
			for i in n:
				var ang: float = rng.randf_range(0.0, TAU)
				var r: float = rng.randf_range(0.0, radius * 0.85)
				var x: float = sp.x + cos(ang) * r
				var z: float = sp.z + sin(ang) * r
				var sc: float = rng.randf_range(4.5, 6.5) if k < 2 else rng.randf_range(3.0, 4.5)
				tr.append(Transform3D(Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(sc, sc * rng.randf_range(0.9, 1.3), sc)), Vector3(x, gen.height_at(x, z) - 0.1, z)))
		for pi in plist.size():
			var mm: MultiMesh = MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = plist[pi]["mesh"]
			mm.instance_count = tr.size()
			for i in tr.size():
				mm.set_instance_transform(i, (tr[i] as Transform3D) * (plist[pi]["xform"] as Transform3D))
			var inst: MultiMeshInstance3D = MultiMeshInstance3D.new()
			inst.multimesh = mm
			inst.name = "Fourre_%s_%d" % [MODELS[k], pi]
			add_child(inst)
	for sp in spots:
		var area: Area3D = Area3D.new()
		area.position = sp + Vector3(0, 0.8, 0)
		var cs: CollisionShape3D = CollisionShape3D.new()
		var sh: SphereShape3D = SphereShape3D.new()
		sh.radius = radius
		cs.shape = sh
		area.add_child(cs)
		area.add_to_group("hiding_spot")
		area.name = "Cachette"
		add_child(area)

func is_hidden_at(p: Vector3) -> bool:
	for s in spots:
		if Vector2(p.x - s.x, p.z - s.z).length() < radius:
			return true
	return false
