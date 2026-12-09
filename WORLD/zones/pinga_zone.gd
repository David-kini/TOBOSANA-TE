class_name PingaZone
extends KivundaZone
## Zone 5 « Hauteurs de Pinga » (chapitre 6, « L'espoir ») : petit centre sur la crête et hameaux FICTIFS
## de cases de chaume, champs en pente, ruisseau sans nom et passerelle. Réutilise la construction de KivundaZone
## (bâtiments en MultiMesh + collisions, champs, bananiers, herbes, rochers de berge) avec un autre plan et un autre relief.

const PINGA_PLAN: String = "res://PLANS/zone_pinga_plan.json"
var hamlet_count: int = 0
var footbridge: PlankBridge = null

func setup(profile: String, world_seed: int = 5150) -> void:
	has_town = false
	TerrainSector.reset_material()
	plan = JSON.parse_string(FileAccess.get_file_as_string(PINGA_PLAN))
	streamer = WorldStreamer.new()
	add_child(streamer)
	streamer.setup(profile, "light_forest", world_seed)
	var tp: TerrainParams = streamer.params
	tp.hill_amplitude_m = 9.0          ## hauteurs : relief plus marqué que Kivunda
	tp.hill_frequency = 0.004
	tp.valley_depth_m = 3.0
	tp.detail_amplitude_m = 1.0
	tp.base_height_m = 30.0
	tp.farm_height_max_m = 400.0
	tp.forest_weight_bias = 0.95
	tp.rock_slope_deg = 32.0
	streamer.generator = TerrainGenerator.new(tp)
	streamer.extra_radius_cells = 2
	var gen: TerrainGenerator = streamer.generator
	gen.relief = PingaRelief.new()
	gen.road_laterite = true
	gen.slope_red = true
	var gm: Material = TerrainSector.get_material()
	if gm is ShaderMaterial:
		var sm: ShaderMaterial = gm
		var td: String = "res://ASSETS/textures/terrain/"
		sm.set_shader_parameter("tex_dirt", load(td + "red_laterite_soil_stones/red_laterite_soil_stones_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_dirt_n", load(td + "red_laterite_soil_stones/red_laterite_soil_stones_nor_gl_1k.jpg"))
		sm.set_shader_parameter("laterite_tint", Vector3(1.2, 1.0, 0.92))
		sm.set_shader_parameter("tex_grass", load(td + "leafy_grass/leafy_grass_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_grass_n", load(td + "leafy_grass/leafy_grass_nor_gl_1k.jpg"))
		sm.set_shader_parameter("grass_tint", Vector3(0.58, 1.05, 0.40))
		sm.set_shader_parameter("grass_amount", 0.95)
		sm.set_shader_parameter("tex_rock", load(td + "river_small_rocks/river_small_rocks_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_rock_n", load(td + "river_small_rocks/river_small_rocks_nor_gl_1k.jpg"))
		sm.set_shader_parameter("rock_tex_amount", 1.0)
		sm.set_shader_parameter("tex_mud", load(td + "brown_mud_rocks_01/brown_mud_rocks_01_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_mud_n", load(td + "brown_mud_rocks_01/brown_mud_rocks_01_nor_gl_1k.jpg"))
		sm.set_shader_parameter("tex_dirt2", load(td + "red_mud_stones/red_mud_stones_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_dirt2_n", load(td + "red_mud_stones/red_mud_stones_nor_gl_1k.jpg"))
		sm.set_shader_parameter("dirt2_amount", 0.75)
		sm.set_shader_parameter("tex_dry", load(td + "dry_ground_01/dry_ground_01_Diffuse_1k.jpg"))
		sm.set_shader_parameter("dry_amount", 0.5)
	# zones habitées : centre + hameaux (herbes et plantes basses autour des cases, latérite des cours)
	var urb: Array[Vector3] = [Vector3(530, 470, 110)]
	for o in plan["objets"]:
		if o["type"] == "hameau":
			urb.append(Vector3(float(o["x"]), float(o["z"]), 70.0))
			hamlet_count += 1
	gen.urban = urb
	gen.urban_keep = 0.85
	var biome: ForestBiome = streamer.biome
	var clears: Array[Vector3] = []
	for c in plan["clairieres_foret"]:
		clears.append(Vector3(float(c["x"]), float(c["z"]), float(c["r"])))
	biome.clearings = clears
	biome.road_clearance_m = 7.0
	biome.spacing_m = 4.8
	biome.grove_strength = 0.45              ## forêt continue (territoire de Walikale), peu de trouées
	biome.real_keep = 0.85
	biome.canopy_threshold = 0.35       ## forêt dense hors des hameaux et des champs (plus haut = PLUS d arbres)
	biome.canopy_noise_freq = 0.018
	biome.big_tree_scale = 0.7
	biome.real_weights = [0.6, 0.5, 1.0, 0.8, 1.0, 0.55, 1.0, 0.1] as Array[float]
	road = PlanRoad.new()
	road.half_width = float(plan["route"]["largeur_m"]) * 0.5
	road.set_points(_pts(plan["route"]["points"]))
	streamer.set_road(road)
	streets = StreetNet.new()
	for s in plan["rues"]:
		streets.add_polyline(_pts(s["points"]), float(s["largeur_m"]), false)
	gen.streets = streets
	river = RiverSpec.new()
	river.width = float(plan["riviere"]["largeur_m"])
	river.depth = float(plan["riviere"]["profondeur_m"])
	river.bank = 7.0
	river.set_points(_pts(plan["riviere"]["points"]))
	river.irregular = 1.0
	var pb: Dictionary = plan["passerelle"]
	var ps: float = river.nearest(float(pb["x"]), float(pb["z"])).y
	river.calm = Vector2(ps - 20.0, ps + 20.0)
	river.rapids = [Vector2(ps + 60.0, ps + 110.0), Vector2(ps - 260.0, ps - 225.0)]
	river.rapids_drop = 0.8
	gen.set_river(river)
	# plateformes : place du marché, cours des enclos, terrasses sous chaque case
	for o in plan["objets"]:
		match String(o["type"]):
			"place":
				var r: float = float(o.get("rayon", 0))
				gen.add_pad(float(o["x"]), float(o["z"]), r if r > 0.0 else 7.0, 10.0)
			"batiment":
				var e: Array = o.get("emprise", [6.0, 6.0])
				gen.add_house_pad(float(o["x"]), float(o["z"]), 0.5 * Vector2(float(e[0]), float(e[1])).length() * 0.85, 5.0)
	var d: Dictionary = _first("depart")
	start_pos = Vector3(float(d["x"]), 0.0, float(d["z"]))

func build_objects() -> void:
	super.build_objects()
	_build_footbridge()

## Passerelle en bois sur le ruisseau (chemin de la vallée vers le hameau sud).
func _build_footbridge() -> void:
	var pb: Dictionary = plan["passerelle"]
	var x: float = float(pb["x"])
	var z: float = float(pb["z"])
	var length: float = float(pb.get("longueur_m", 22.0))
	var a0: Vector2 = Vector2(x, z - length * 0.5)
	var a1: Vector2 = Vector2(x, z + length * 0.5)
	var deck_y: float = maxf(ground(a0.x, a0.y), ground(a1.x, a1.y)) + 0.1
	var br: PlankBridge = PlankBridge.new()
	footbridge = br
	br.length = length
	br.width = float(pb.get("largeur_m", 3.2))
	br.name = "Passerelle"
	objects_node.add_child(br)
	var lvl: float = river.level_at_s(river.nearest(x, z).y)
	br.build(maxf(deck_y - (lvl - river.depth), 1.0))
	br.position = Vector3(x, deck_y, z)
