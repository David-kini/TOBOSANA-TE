class_name VillageLayout
extends Node3D
## Place des maisons sur le terrain : seulement sur sol quasi plat, avec distance minimale, de façon reproductible (graine).

const HOUSE_SCENE: String = "res://ASSETS/models/buildings/maison_village.tscn"

@export var house_count: int = 12
@export var min_spacing_m: float = 16.0
@export var max_height_diff_m: float = 1.0  ## écart de hauteur toléré sous l'emprise de la maison
@export var area: Rect2 = Rect2(150.0, 150.0, 220.0, 220.0)
@export var layout_seed: int = 4242

var placed: Array[Vector3] = []

func build(gen: TerrainGenerator) -> int:
	var scene: PackedScene = load(HOUSE_SCENE)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = layout_seed
	var tries: int = 0
	while placed.size() < house_count and tries < 4000:
		tries += 1
		var x: float = rng.randf_range(area.position.x, area.end.x)
		var z: float = rng.randf_range(area.position.y, area.end.y)
		var yaw: float = rng.randi_range(0, 3) * (PI * 0.5) + rng.randf_range(-0.15, 0.15)
		var hmin: float = INF
		var hmax: float = -INF
		for dx in [-3.6, 0.0, 3.6]:
			for dz in [-3.0, 0.0, 3.0]:
				var h: float = gen.height_at(x + dx, z + dz)
				hmin = minf(hmin, h)
				hmax = maxf(hmax, h)
		if hmax - hmin > max_height_diff_m:
			continue
		var ok: bool = true
		for p in placed:
			if Vector2(p.x - x, p.z - z).length() < min_spacing_m:
				ok = false
				break
		if not ok:
			continue
		var house: Node3D = scene.instantiate()
		add_child(house)
		house.global_position = Vector3(x, hmax - 0.1, z)
		house.rotation.y = yaw
		placed.append(house.global_position)
	return placed.size()
