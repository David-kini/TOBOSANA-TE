class_name ForestMap
extends Node3D
## Carte de forêt réutilisable pour tous les chapitres : une graine + un biome (+ route et clairières facultatives).
## Réutilise le terrain par secteurs (TerrainTile) et la forêt (ForestScatter).

var tile: TerrainTile
var forest: ForestScatter
var road: RoadSpec = null
var biome: ForestBiome

static func terrain_params(biome_name: String, map_seed: int) -> TerrainParams:
	var p: TerrainParams = TerrainParams.new()
	p.seed_value = map_seed
	p.base_height_m = 14.0
	p.farm_height_max_m = -4.0         ## sol forestier partout, terre nue seulement sur les routes
	p.min_cells_per_sector = 16
	p.min_collision_cells = 32
	match biome_name:
		"mountain_forest":
			p.hill_amplitude_m = 60.0
			p.hill_frequency = 0.004
			p.valley_depth_m = 16.0
		"light_forest":
			p.hill_amplitude_m = 16.0
			p.hill_frequency = 0.0025
			p.valley_depth_m = 6.0
		_:
			p.hill_amplitude_m = 26.0
			p.hill_frequency = 0.003
			p.valley_depth_m = 9.0
	return p

func build(profile: String, biome_name: String, map_seed: int, with_road: bool = false, clearings: Array[Vector3] = []) -> void:
	biome = ForestBiome.by_name(biome_name)
	biome.clearings = clearings
	tile = TerrainTile.new()
	add_child(tile)
	tile.setup(terrain_params(biome_name, map_seed), profile)
	if with_road:
		road = RoadSpec.new()
		road.base_x = 256.0
		tile.generator.set_road(road)
	forest = ForestScatter.new()
	forest.scatter_seed = map_seed + 11
	add_child(forest)
	forest.build(tile.generator, profile, biome)
