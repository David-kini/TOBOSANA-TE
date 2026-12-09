class_name SudKivuZone
extends KivundaZone
## Zone 6 « Rive du lac Kivu : Minova–Kalehe » (chapitre 5, « Les témoins ») : petite ville de bord de lac, plage-port
## avec pirogues et barques, route du lac, collines en terrasses et hameaux FICTIFS. Même construction que PingaZone.

const SK_PLAN: String = "res://PLANS/zone_sud_kivu_plan.json"
const BOAT_DIR: String = "res://ASSETS/models/vehicles/"
var hamlet_count: int = 0
var boat_count: int = 0
var lake: MeshInstance3D = null
var lake_level: float = 0.0

func setup(profile: String, world_seed: int = 6060) -> void:
	has_town = false
	has_river = false
	TerrainSector.reset_material()
	plan = JSON.parse_string(FileAccess.get_file_as_string(SK_PLAN))
	streamer = WorldStreamer.new()
	add_child(streamer)
	streamer.setup(profile, "light_forest", world_seed)
	var tp: TerrainParams = streamer.params
	tp.hill_amplitude_m = 6.0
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
	gen.relief = SudKivuRelief.new()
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
	var urb: Array[Vector3] = [Vector3(470, 575, 160)]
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
	biome.spacing_m = 5.5
	biome.grove_strength = 0.7               ## forêt plus continue que Kivunda (territoire de Walikale)
	biome.real_keep = 0.85
	biome.canopy_threshold = -0.25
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
	river = RiverSpec.new()   ## pas de rivière : le lac est un plan d'eau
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
	_build_lake()
	for o in plan["objets"]:
		if o["type"] == "bateau":
			_boat(String(o["model"]), float(o["x"]), float(o["z"]), float(o["yaw"]), bool(o.get("echoue", false)))

## Lac Kivu : plan d'eau sous la plage.
func _build_lake() -> void:
	lake_level = ground(512.0, SudKivuRelief.shore_z(512.0) + 8.0) - 0.4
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
	lake.position = Vector3(512.0, lake_level, 700.0 + 1500.0 - 20.0)
	lake.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	objects_node.add_child(lake)

## Embarcation : tirée sur la plage (posée au sol) ou à flot (posée sur l'eau, légèrement enfoncée).
func _boat(model: String, x: float, z: float, yaw_deg: float, beached: bool) -> void:
	var ps: PackedScene = load(BOAT_DIR + model + ".gltf")
	if ps == null:
		return
	var n: Node3D = ps.instantiate()
	var y: float = ground(x, z) + 0.02 if beached else lake_level - 0.18
	if not beached:
		y = maxf(y, ground(x, z) + 0.05)
	n.position = Vector3(x, y, z)
	n.rotation.y = deg_to_rad(yaw_deg)
	if beached:
		n.rotation.z = 0.08
	objects_node.add_child(n)
	boat_count += 1
