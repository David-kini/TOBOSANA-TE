class_name CampsZone
extends KivundaZone
## Zone 3 « Sites de déplacés de l'ouest de Goma, vers Sake » (chapitre 2, « Le dernier départ ») :
## route goudronnée Goma–Sake, deux sites de déplacés FICTIFS (abris de bâches serrés sur la lave noire, points d'eau,
## latrines, grandes tentes), village de bord de route, lac Kivu au sud, volcan au nord.

const CAMPS_PLAN: String = "res://PLANS/zone_camps_plan.json"
var shelter_count: int = 0
var lake: MeshInstance3D = null
var lake_level: float = 0.0

func setup(profile: String, world_seed: int = 3305) -> void:
	has_town = false
	has_river = false
	TerrainSector.reset_material()
	plan = JSON.parse_string(FileAccess.get_file_as_string(CAMPS_PLAN))
	streamer = WorldStreamer.new()
	add_child(streamer)
	streamer.setup(profile, "light_forest", world_seed)
	var tp: TerrainParams = streamer.params
	tp.hill_amplitude_m = 2.0
	tp.hill_frequency = 0.003
	tp.valley_depth_m = 0.5
	tp.detail_amplitude_m = 0.6
	tp.base_height_m = 30.0
	tp.farm_height_max_m = 900.0
	tp.forest_weight_bias = 0.15          ## peu de litière : sol de lave nue, poussière
	tp.rock_slope_deg = 30.0
	streamer.generator = TerrainGenerator.new(tp)
	streamer.extra_radius_cells = 2
	var gen: TerrainGenerator = streamer.generator
	var rel: CampsRelief = CampsRelief.new()
	rel.shore_z = float(plan["lac"]["rive_z"])
	gen.relief = rel
	gen.road_laterite = true
	var gm: Material = TerrainSector.get_material()
	if gm is ShaderMaterial:
		# sol de lave : graviers et blocs gris-noir, plaques de terre brune, peu d'herbe
		var sm: ShaderMaterial = gm
		var td: String = "res://ASSETS/textures/terrain/"
		sm.set_shader_parameter("tex_dirt", load(td + "river_small_rocks/river_small_rocks_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_dirt_n", load(td + "river_small_rocks/river_small_rocks_nor_gl_1k.jpg"))
		sm.set_shader_parameter("laterite_tint", Vector3(0.30, 0.29, 0.28))
		sm.set_shader_parameter("tex_dirt2", load(td + "brown_mud_rocks_01/brown_mud_rocks_01_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_dirt2_n", load(td + "brown_mud_rocks_01/brown_mud_rocks_01_nor_gl_1k.jpg"))
		sm.set_shader_parameter("dirt2_amount", 0.3)
		sm.set_shader_parameter("tex_rock", load(td + "mossy_rock/mossy_rock_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_rock_n", load(td + "mossy_rock/mossy_rock_nor_gl_1k.jpg"))
		sm.set_shader_parameter("rock_tex_amount", 1.0)
		sm.set_shader_parameter("tex_grass", load(td + "leafy_grass/leafy_grass_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_grass_n", load(td + "leafy_grass/leafy_grass_nor_gl_1k.jpg"))
		sm.set_shader_parameter("grass_tint", Vector3(0.45, 0.62, 0.32))
		sm.set_shader_parameter("grass_amount", 0.35)
		sm.set_shader_parameter("dry_amount", 0.0)
		# chemins et sol boueux : roche sombre (la boue brune par défaut ne ressemble pas à la lave)
		sm.set_shader_parameter("tex_mud", load(td + "mossy_rock/mossy_rock_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_mud_n", load(td + "mossy_rock/mossy_rock_nor_gl_1k.jpg"))
	# herbes seulement autour du village de bord de route (les sites sont piétinés)
	gen.urban = [Vector3(200, 800, 90), Vector3(520, 780, 90), Vector3(880, 760, 90)] as Array[Vector3]
	gen.urban_keep = 0.7
	var biome: ForestBiome = streamer.biome
	var clears: Array[Vector3] = []
	for c in plan["clairieres_foret"]:
		clears.append(Vector3(float(c["x"]), float(c["z"]), float(c["r"])))
	biome.clearings = clears
	biome.road_clearance_m = 9.0
	biome.spacing_m = 8.0
	biome.grove_strength = 0.9
	biome.real_keep = 0.6
	biome.canopy_threshold = 0.15            ## arbres clairsemés (eucalyptus, bosquets) sur la lave
	biome.canopy_noise_freq = 0.02
	biome.big_tree_scale = 0.55
	biome.real_weights = [0.3, 0.3, 1.0, 0.8, 1.0, 0.4, 0.8, 0.1] as Array[float]
	road = PlanRoad.new()
	road.half_width = float(plan["route"]["largeur_m"]) * 0.5
	road.set_points(_pts(plan["route"]["points"]))
	streamer.set_road(road)
	streets = StreetNet.new()
	for s in plan["rues"]:
		streets.add_polyline(_pts(s["points"]), float(s["largeur_m"]), false)
	gen.streets = streets
	river = RiverSpec.new()   ## pas de cours d'eau : objet vide pour les fonctions communes
	for o in plan["objets"]:
		match String(o["type"]):
			"site":
				var dm: Array = o["demi"]
				gen.add_pad(float(o["x"]), float(o["z"]), maxf(float(dm[0]), float(dm[1])) * 1.1, 40.0)
			"place":
				gen.add_pad(float(o["x"]), float(o["z"]), float(o["rayon"]), 10.0)
			"batiment":
				var e: Array = o.get("emprise", [5.0, 5.0])
				if not String(o["model"]).begins_with("camp/"):
					gen.add_house_pad(float(o["x"]), float(o["z"]), 0.5 * Vector2(float(e[0]), float(e[1])).length() * 0.85, 5.0)
				else:
					shelter_count += 1
	var d: Dictionary = _first("depart")
	start_pos = Vector3(float(d["x"]), 0.0, float(d["z"]))

func build_objects() -> void:
	super.build_objects()
	_build_lake()

## Lac Kivu : grand plan d'eau au sud (sous la rive).
func _build_lake() -> void:
	var shore: float = float(plan["lac"]["rive_z"])
	lake_level = ground(512.0, shore) - 3.0
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(7000.0, 3000.0)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = Color(0.10, 0.17, 0.20)
	mat.roughness = 0.08
	mat.metallic_specular = 0.6
	pm.material = mat
	lake = MeshInstance3D.new()
	lake.name = "LacKivu"
	lake.mesh = pm
	lake.position = Vector3(512.0, lake_level, shore + 1500.0 - 60.0)
	lake.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	objects_node.add_child(lake)
