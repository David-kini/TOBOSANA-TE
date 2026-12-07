class_name MabilaZone
extends Node3D
## Zone 2 : Forêt de Mabila (route des disparus). Tuile 512 m avec route de terre, forêt, poste de contrôle fictif et convoi.
## Tout est paramétré par la graine et le profil graphique.

const Profiles = preload("res://PROFILES/quality_profiles.gd")
const TRUCK: String = "res://ASSETS/models/vehicles/camion_soldats_remorque.tscn"
const ARMOURED: String = "res://ASSETS/models/vehicles/voiture_guerre.tscn"

var tile: TerrainTile
var road: RoadSpec
var forest: ForestScatter
var checkpoint: Checkpoint
var vehicles: Array[Node3D] = []

static func make_params() -> TerrainParams:
	var p: TerrainParams = TerrainParams.new()
	p.seed_value = 9001
	p.origin = Vector2(0.0, 0.0)
	p.hill_amplitude_m = 24.0
	p.hill_frequency = 0.003
	p.valley_depth_m = 8.0
	p.detail_amplitude_m = 2.5
	p.base_height_m = 12.0
	p.min_cells_per_sector = 16        ## 8 m de maille minimum : la route (7 m) reste lisible en Android Ultra Light
	p.min_collision_cells = 32         ## collisions à 4 m : la chaussée reste plate pour le joueur
	p.farm_height_max_m = -4.0  ## forêt : sol vert, terre nue seulement sur la route
	return p

func build(profile: String) -> void:
	var p: TerrainParams = make_params()
	tile = TerrainTile.new()
	add_child(tile)
	tile.setup(p, profile)
	road = RoadSpec.new()
	tile.generator.set_road(road)
	forest = ForestScatter.new()
	add_child(forest)
	var biome: ForestBiome = ForestBiome.dense_jungle()
	biome.clearings = [Vector3(road.center_x(330.0), 330.0, 16.0)]  ## dégagement autour du poste de contrôle
	forest.build(tile.generator, profile, biome)
	checkpoint = Checkpoint.new()
	add_child(checkpoint)
	place_on_road(checkpoint, 330.0)
	var truck: Node3D = (load(TRUCK) as PackedScene).instantiate()
	add_child(truck)
	place_on_road(truck, 150.0, 1.8)
	vehicles.append(truck)
	var car: Node3D = (load(ARMOURED) as PackedScene).instantiate()
	add_child(car)
	place_on_road(car, 205.0, 1.8)
	vehicles.append(car)
	var car2: Node3D = (load(ARMOURED) as PackedScene).instantiate()
	add_child(car2)
	place_on_road(car2, 100.0, 1.8)
	vehicles.append(car2)

## Pose un objet sur la route à l'abscisse z, avec un décalage latéral, orienté dans le sens de la route.
func place_on_road(n: Node3D, z: float, lateral: float = 0.0) -> void:
	var yaw: float = road.tangent_yaw(z)
	var x: float = road.center_x(z) + lateral * cos(yaw)
	var zz: float = z - lateral * sin(yaw)
	n.position = Vector3(x, tile.generator.height_at(x, zz), zz)  ## la zone est à l'origine
	n.rotation.y = yaw
