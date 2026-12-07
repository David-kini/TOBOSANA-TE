class_name TerrainTile
extends Node3D
## Tuile de terrain (KIVUNDA_TILE_001) : 16 secteurs indépendants chargés/déchargés selon la position du joueur.

const Profiles = preload("res://PROFILES/quality_profiles.gd")

signal sector_loaded(ix: int, iz: int)
signal sector_unloaded(ix: int, iz: int)

var params: TerrainParams
var generator: TerrainGenerator
var profile_name: String = "PC_LIGHT"
var _sectors: Dictionary = {}  ## Vector2i -> TerrainSector

func setup(p: TerrainParams, profile: String) -> void:
	params = p
	generator = TerrainGenerator.new(p)
	profile_name = profile
	TerrainSector.textured = bool(Profiles.PROFILES[profile]["terrain_textured"])
	name = "KIVUNDA_TILE_001"

func profile() -> Dictionary:
	return Profiles.PROFILES[profile_name]

func loaded_count() -> int:
	return _sectors.size()

func is_loaded(ix: int, iz: int) -> bool:
	return _sectors.has(Vector2i(ix, iz))

func get_sector(ix: int, iz: int) -> TerrainSector:
	return _sectors.get(Vector2i(ix, iz)) as TerrainSector

func sector_of(world_pos: Vector3) -> Vector2i:
	var size: float = params.sector_size_m()
	var lx: float = world_pos.x - params.origin.x
	var lz: float = world_pos.z - params.origin.y
	return Vector2i(clampi(int(floor(lx / size)), 0, params.sectors_per_side - 1), clampi(int(floor(lz / size)), 0, params.sectors_per_side - 1))

func load_sector(ix: int, iz: int, center: Vector2i) -> TerrainSector:
	var key: Vector2i = Vector2i(ix, iz)
	if _sectors.has(key):
		return _sectors[key]
	var pr: Dictionary = profile()
	var ring: int = maxi(absi(ix - center.x), absi(iz - center.y))
	var lod: int = 0 if ring <= int(pr["terrain_lod_near_radius"]) else 1
	var cells: int = maxi(maxi(int(pr["terrain_cells_per_sector"]) >> lod, 2), params.min_cells_per_sector)
	var with_col: bool = ring <= int(pr["terrain_collision_radius"])
	var s: TerrainSector = TerrainSector.new()
	add_child(s)
	s.build(generator, ix, iz, cells, with_col, lod, params.min_collision_cells)
	_sectors[key] = s
	sector_loaded.emit(ix, iz)
	return s

func unload_sector(ix: int, iz: int) -> void:
	var key: Vector2i = Vector2i(ix, iz)
	if not _sectors.has(key):
		return
	var s: TerrainSector = _sectors[key]
	_sectors.erase(key)
	remove_child(s)
	s.queue_free()
	sector_unloaded.emit(ix, iz)

## À appeler régulièrement avec la position du joueur. Charge au plus `terrain_max_loads_per_update` secteurs par appel.
func update_streaming(player_pos: Vector3) -> void:
	var center: Vector2i = sector_of(player_pos)
	var pr: Dictionary = profile()
	var radius: int = int(pr["terrain_load_radius"])
	var wanted: Dictionary = {}
	for dz in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			var ix: int = center.x + dx
			var iz: int = center.y + dz
			if ix >= 0 and iz >= 0 and ix < params.sectors_per_side and iz < params.sectors_per_side:
				wanted[Vector2i(ix, iz)] = true
	for key in _sectors.keys():
		if not wanted.has(key):
			unload_sector((key as Vector2i).x, (key as Vector2i).y)
	var budget: int = int(pr["terrain_max_loads_per_update"])
	# Les plus proches d'abord.
	var todo: Array = wanted.keys()
	todo.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a - center).length_squared() < (b - center).length_squared())
	for key in todo:
		if budget <= 0:
			break
		if not _sectors.has(key):
			load_sector((key as Vector2i).x, (key as Vector2i).y, center)
			budget -= 1
	# Mise à jour de la collision/LOD des secteurs déjà chargés si l'anneau a changé.
	for key in _sectors.keys():
		var s: TerrainSector = _sectors[key]
		var ring: int = maxi(absi((key as Vector2i).x - center.x), absi((key as Vector2i).y - center.y))
		var want_lod: int = 0 if ring <= int(pr["terrain_lod_near_radius"]) else 1
		var want_col: bool = ring <= int(pr["terrain_collision_radius"])
		if want_lod != s.lod_level or want_col != s.has_collision:
			unload_sector((key as Vector2i).x, (key as Vector2i).y)
			load_sector((key as Vector2i).x, (key as Vector2i).y, center)

func set_profile(new_profile: String, player_pos: Vector3) -> void:
	profile_name = new_profile
	TerrainSector.textured = bool(Profiles.PROFILES[new_profile]["terrain_textured"])
	for key in _sectors.keys():
		unload_sector((key as Vector2i).x, (key as Vector2i).y)
	for i in 20:
		update_streaming(player_pos)

func total_vertex_count() -> int:
	var t: int = 0
	for s in _sectors.values():
		t += (s as TerrainSector).vertex_count
	return t

func total_heightmap_bytes() -> int:
	var t: int = 0
	for s in _sectors.values():
		t += (s as TerrainSector).heightmap_bytes
	return t
