class_name GomaZone
extends KivundaZone
## Zone 4 « Goma » (chapitre 4, « La ville sous tension ») : quartiers inventés sur sol de lave, avenues goudronnées
## avec trottoirs, rues en terre en damier, parcelles murées, marché central, hôpital, école Saint-Joseph et hôtel de
## ville (fictifs), lac Kivu au sud, volcan au nord. Réutilise la construction de KivundaZone (bâtiments, parcelles,
## étals, véhicules, poteaux électriques) avec son propre plan, son relief et son sol.

const GOMA_PLAN: String = "res://PLANS/zone_goma_plan.json"
var lake: MeshInstance3D = null
var lake_level: float = 0.0

func setup(profile: String, world_seed: int = 2025) -> void:
	has_river = false
	TerrainSector.reset_material()
	plan = JSON.parse_string(FileAccess.get_file_as_string(GOMA_PLAN))
	streamer = WorldStreamer.new()
	add_child(streamer)
	streamer.setup(profile, "light_forest", world_seed)
	var tp: TerrainParams = streamer.params
	tp.hill_amplitude_m = 1.5
	tp.hill_frequency = 0.003
	tp.valley_depth_m = 0.5
	tp.detail_amplitude_m = 0.4
	tp.base_height_m = 30.0
	tp.farm_height_max_m = 900.0
	tp.forest_weight_bias = 0.15        ## la lave nue domine (sinon la litière brune de forêt recouvre tout)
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
		# poussière et graviers de lave (gris-noir), plaques de terre brune, herbe rare
		var sm: ShaderMaterial = gm
		var td: String = "res://ASSETS/textures/terrain/"
		sm.set_shader_parameter("tex_dirt", load(td + "river_small_rocks/river_small_rocks_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_dirt_n", load(td + "river_small_rocks/river_small_rocks_nor_gl_1k.jpg"))
		sm.set_shader_parameter("laterite_tint", Vector3(0.34, 0.33, 0.31))
		sm.set_shader_parameter("tex_dirt2", load(td + "brown_mud_rocks_01/brown_mud_rocks_01_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_dirt2_n", load(td + "brown_mud_rocks_01/brown_mud_rocks_01_nor_gl_1k.jpg"))
		sm.set_shader_parameter("dirt2_amount", 0.3)
		sm.set_shader_parameter("tex_rock", load(td + "mossy_rock/mossy_rock_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_rock_n", load(td + "mossy_rock/mossy_rock_nor_gl_1k.jpg"))
		sm.set_shader_parameter("rock_tex_amount", 1.0)
		sm.set_shader_parameter("tex_grass", load(td + "leafy_grass/leafy_grass_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_grass_n", load(td + "leafy_grass/leafy_grass_nor_gl_1k.jpg"))
		sm.set_shader_parameter("grass_tint", Vector3(0.45, 0.62, 0.32))
		sm.set_shader_parameter("grass_amount", 0.3)
		sm.set_shader_parameter("dry_amount", 0.0)
		# chemins et sol boueux : roche sombre (la boue brune par défaut ne ressemble pas à la lave)
		sm.set_shader_parameter("tex_mud", load(td + "mossy_rock/mossy_rock_Diffuse_1k.jpg"))
		sm.set_shader_parameter("tex_mud_n", load(td + "mossy_rock/mossy_rock_nor_gl_1k.jpg"))
	gen.urban = [Vector3(520, 570, 400)] as Array[Vector3]
	gen.urban_keep = 0.9
	var biome: ForestBiome = streamer.biome
	var clears: Array[Vector3] = []
	for c in plan["clairieres_foret"]:
		clears.append(Vector3(float(c["x"]), float(c["z"]), float(c["r"])))
	biome.clearings = clears
	biome.road_clearance_m = 9.0
	biome.spacing_m = 8.0
	biome.grove_strength = 0.9
	biome.real_keep = 0.6
	biome.canopy_threshold = -0.3   ## arbres clairsemés en ville (plus bas = moins d arbres)
	biome.canopy_noise_freq = 0.02
	biome.big_tree_scale = 0.55
	biome.real_weights = [0.3, 0.3, 1.0, 0.8, 1.0, 0.4, 1.2, 0.1] as Array[float]
	road = PlanRoad.new()
	road.half_width = float(plan["route"]["largeur_m"]) * 0.5
	road.set_points(_pts(plan["route"]["points"]))
	streamer.set_road(road)
	streets = StreetNet.new()
	for s in plan["rues"]:
		streets.add_polyline(_pts(s["points"]), float(s["largeur_m"]), String(s["revetement"]) == "goudron")
	gen.streets = streets
	river = RiverSpec.new()
	gen.add_pad(520.0, 580.0, 320.0, 50.0)   ## ville à peu près plane
	for o in plan["objets"]:
		match String(o["type"]):
			"place":
				if float(o.get("rayon", 0)) > 0.0:
					gen.add_pad(float(o["x"]), float(o["z"]), float(o["rayon"]), 14.0)
			"batiment":
				var e: Array = o.get("emprise", [8.0, 8.0])
				gen.add_house_pad(float(o["x"]), float(o["z"]), 0.5 * Vector2(float(e[0]), float(e[1])).length() * 0.85, 6.0)
			"parcelle":
				gen.add_house_pad(float(o["x"]), float(o["z"]), 0.5 * Vector2(float(o["largeur"]), float(o["profondeur"])).length() * 0.8, 5.0)
	var d: Dictionary = _first("depart")
	start_pos = Vector3(float(d["x"]), 0.0, float(d["z"]))

func build_objects() -> void:
	super.build_objects()
	_build_lake()

func _build_bridge() -> void:
	pass   ## pas de pont en arc à Goma

## Toutes les avenues goudronnées (route principale + rues « goudron »), trottoirs dans le centre.
func _build_paving() -> void:
	var asphalt: StandardMaterial3D = TownMaterials.tri("asphalt_02", 4.0, Color(0.70, 0.69, 0.68), 0.95)
	var walk: StandardMaterial3D = TownMaterials.tri("concrete_pavers", 2.5, Color(0.72, 0.70, 0.66))
	var lines: Array = [[_pts(plan["route"]["points"]), float(plan["route"]["largeur_m"]) * 0.5, Vector2(180, 860)]]
	for s in plan["rues"]:
		if String(s["revetement"]) == "goudron":
			lines.append([_pts(s["points"]), float(s["largeur_m"]) * 0.5, Vector2(-INF, INF)])
	for l in lines:
		var pts: PackedVector2Array = l[0]
		var hw: float = l[1]
		_ribbon(pts, -hw, hw, 0.05, asphalt, Vector2(-INF, INF), false)
		for side in [-1.0, 1.0]:
			_ribbon(pts, side * hw, side * (hw + 3.0), 0.2, walk, l[2], true)

## Lac Kivu au sud.
func _build_lake() -> void:
	var shore: float = float(plan["lac"]["rive_z"])
	lake_level = ground(512.0, shore + 100.0) + 6.0   ## au-dessus du fond du lac, sous la rive (la ville est nivelée jusqu'au bord)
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
