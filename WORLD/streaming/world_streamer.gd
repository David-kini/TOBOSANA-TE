class_name WorldStreamer
extends Node3D
## Monde ouvert par cellules (style GTA, sans écran de chargement) : charge les cellules autour du joueur, décharge celles qu'il laisse derrière.
## Une cellule = un secteur de terrain (128 m) + sa forêt. Générées de façon reproductible à partir de la graine du monde.
## À appeler chaque frame : update_streaming(position_joueur). Le travail est étalé (budgets par appel) pour éviter les saccades.
## Précision flottante : sans souci jusqu'à ~10 km du centre (recentrage du monde à prévoir au-delà).

const Profiles = preload("res://PROFILES/quality_profiles.gd")

signal cell_loaded(c: Vector2i)
signal cell_unloaded(c: Vector2i)

@export var world_seed: int = 4242
@export var biome_name: String = "dense_jungle"
@export var vegetation_radius_cells: int = 3   ## la forêt est chargée moins loin que le terrain
@export var unload_margin_cells: int = 1
@export var extra_radius_cells: int = 0        ## rayon supplémentaire (vues aériennes, captures)       ## hystérésis : on décharge à rayon + marge (évite de charger/décharger en boucle)

var params: TerrainParams
var generator: TerrainGenerator
var profile_name: String = "PC_LIGHT"
var biome: ForestBiome
var road: RoadSpec = null
var cell_m: float = 128.0

var _cells: Dictionary = {}   ## Vector2i -> {"sector": TerrainSector, "veg": ForestScatter or null}
var last_load_ms: float = 0.0
var max_load_ms: float = 0.0
var load_times_ms: Array[float] = []   ## durée de chaque chargement (terrain ou forêt)
var total_loads: int = 0
var total_unloads: int = 0

func setup(profile: String, p_biome_name: String = "dense_jungle", p_seed: int = 4242) -> void:
	profile_name = profile
	biome_name = p_biome_name
	world_seed = p_seed
	params = ForestMap.terrain_params(biome_name, world_seed)
	biome = ForestBiome.by_name(biome_name)
	params.forest_weight_bias = biome.terrain_forest_bias
	cell_m = params.sector_size_m()
	generator = TerrainGenerator.new(params)
	TerrainSector.textured = bool(Profiles.PROFILES[profile]["terrain_textured"])
	TerrainSector.leger = bool((Profiles.PROFILES[profile] as Dictionary).get("sol_leger", false))
	name = "WorldStreamer"

func set_road(r: RoadSpec) -> void:
	road = r
	generator.set_road(r)

func cell_of(p: Vector3) -> Vector2i:
	return Vector2i(int(floor((p.x - params.origin.x) / cell_m)), int(floor((p.z - params.origin.y) / cell_m)))

func loaded_count() -> int:
	return _cells.size()

func vegetation_count() -> int:
	var n: int = 0
	for c in _cells.values():
		if c["veg"] != null:
			n += 1
	return n

func is_loaded(c: Vector2i) -> bool:
	return _cells.has(c)

func tree_count_in(c: Vector2i) -> int:
	if not _cells.has(c) or _cells[c]["veg"] == null:
		return -1
	return (_cells[c]["veg"] as ForestScatter).tree_count

func _ring(c: Vector2i, center: Vector2i) -> int:
	return maxi(absi(c.x - center.x), absi(c.y - center.y))

func _hash_seed(c: Vector2i) -> int:
	return hash(Vector3i(world_seed, c.x, c.y))

func _make_terrain(c: Vector2i, center: Vector2i) -> TerrainSector:
	var pr: Dictionary = Profiles.PROFILES[profile_name]
	var ring: int = _ring(c, center)
	var lod: int = 0 if ring <= int(pr["terrain_lod_near_radius"]) else 1
	var cells: int = maxi(maxi(int(pr["terrain_cells_per_sector"]) >> lod, 2), params.min_cells_per_sector)
	var s: TerrainSector = TerrainSector.new()
	add_child(s)
	s.build(generator, c.x, c.y, cells, ring <= int(pr["terrain_collision_radius"]), lod, params.min_collision_cells)
	return s

func _make_vegetation(c: Vector2i) -> ForestScatter:
	var f: ForestScatter = ForestScatter.new()
	f.area = Rect2(params.origin.x + float(c.x) * cell_m, params.origin.y + float(c.y) * cell_m, cell_m, cell_m)
	f.scatter_seed = _hash_seed(c)
	f.mask_seed = world_seed
	add_child(f)
	f.build(generator, profile_name, biome)
	return f

func _unload(c: Vector2i) -> void:
	var d: Dictionary = _cells[c]
	_cells.erase(c)
	(d["sector"] as TerrainSector).queue_free()
	if d["veg"] != null:
		(d["veg"] as ForestScatter).queue_free()
	total_unloads += 1
	cell_unloaded.emit(c)

## Charge au plus `terrain_max_loads_per_update` cellules de terrain et 1 cellule de forêt par appel (les plus proches d'abord).
func update_streaming(player_pos: Vector3) -> void:
	var pr: Dictionary = Profiles.PROFILES[profile_name]
	var center: Vector2i = cell_of(player_pos)
	var radius: int = int(pr["terrain_load_radius"]) + mini(extra_radius_cells, int(pr.get("terrain_extra_max", 99)))
	for c in _cells.keys():
		if _ring(c, center) > radius + unload_margin_cells:
			_unload(c)
	var todo: Array[Vector2i] = []
	for dz in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			todo.append(center + Vector2i(dx, dz))
	todo.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a - center).length_squared() < (b - center).length_squared())
	var t_budget: int = int(pr["terrain_max_loads_per_update"])
	var v_budget: int = 1
	var vr: int = mini(vegetation_radius_cells, radius)
	for c in todo:
		if not _cells.has(c):
			if t_budget <= 0:
				continue
			var t0: int = Time.get_ticks_usec()
			_cells[c] = {"sector": _make_terrain(c, center), "veg": null}
			t_budget -= 1
			_note(t0)
			total_loads += 1
			cell_loaded.emit(c)
		if _cells[c]["veg"] == null and _ring(c, center) <= vr and v_budget > 0:
			var t1: int = Time.get_ticks_usec()
			_cells[c]["veg"] = _make_vegetation(c)
			v_budget -= 1
			_note(t1)

func _note(t0: int) -> void:
	last_load_ms = float(Time.get_ticks_usec() - t0) / 1000.0
	load_times_ms.append(last_load_ms)
	max_load_ms = maxf(max_load_ms, last_load_ms)
