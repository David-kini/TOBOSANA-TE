class_name ForestEnvironment
extends Node3D
## Ambiance PC d'une forêt tropicale de l'Est (Forward+) : ciel, soleil, brume humide volumétrique, occlusion ambiante,
## éclairage indirect écran, bloom léger, étalonnage chaud. À ajouter une fois dans la scène de jeu.
## Les réglages lourds (volumétrique, SSIL) ne s'activent que sur PC_ULTRA / PC_LIGHT.

var sun: DirectionalLight3D
var world_env: WorldEnvironment

var open_land: bool = false  ## village / ville à découvert : lumière ambiante neutre (pas le vert renvoyé par la canopée)

func setup(profile: String = "PC_ULTRA", time_of_day: float = 9.5) -> void:
	var pc: bool = profile.begins_with("PC")
	var e: Environment = Environment.new()
	var sky_mat: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.18, 0.38, 0.72)
	sky_mat.sky_horizon_color = Color(0.74, 0.70, 0.56)
	sky_mat.ground_horizon_color = Color(0.42, 0.44, 0.32)
	sky_mat.ground_bottom_color = Color(0.10, 0.14, 0.08)
	sky_mat.sun_angle_max = 20.0
	e.background_mode = Environment.BG_SKY
	e.sky = Sky.new()
	e.sky.sky_material = sky_mat
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_color = Color(0.42, 0.50, 0.32)  # lumière renvoyée par les feuilles sous la canopée
	e.ambient_light_sky_contribution = 0.35
	e.ambient_light_energy = 1.4
	if open_land:
		e.ambient_light_color = Color(0.62, 0.62, 0.66)
		e.ambient_light_sky_contribution = 0.6
		e.ambient_light_energy = 1.1
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	e.tonemap_exposure = 1.15
	e.tonemap_white = 6.0
	e.adjustment_enabled = true
	e.adjustment_saturation = 1.04
	e.adjustment_contrast = 1.10
	e.glow_enabled = pc
	e.glow_intensity = 0.35
	e.glow_bloom = 0.04
	e.ssao_enabled = pc
	e.ssao_radius = 1.4
	e.ssao_intensity = 1.2
	e.ssil_enabled = profile == "PC_ULTRA"
	e.ssil_intensity = 0.8
	# brume : volumétrique sur PC (lumière qui traverse la canopée), brouillard simple sinon
	e.fog_enabled = true
	e.fog_light_color = Color(0.72, 0.76, 0.64)
	e.fog_density = 0.0015
	e.fog_aerial_perspective = 0.22
	e.fog_sky_affect = 0.30
	# pas de brume de hauteur : le terrain est entre 20 et 60 m, la caméra serait toujours dedans
	e.fog_height_density = 0.0
	if pc:
		e.volumetric_fog_enabled = true
		e.volumetric_fog_density = 0.006
		e.volumetric_fog_albedo = Color(0.90, 0.92, 0.84)
		e.volumetric_fog_anisotropy = 0.60
		e.volumetric_fog_length = 65.0
		e.volumetric_fog_ambient_inject = 0.0  # brume éclairée seulement par le soleil : rayons, pas de voile
		if open_land:
			e.volumetric_fog_density = 0.0015
	if open_land:
		# à découvert : air plus clair (vue lointaine nette comme sur la photo aérienne), brume légèrement bleutée
		e.fog_density = 0.00055
		e.fog_light_color = Color(0.70, 0.78, 0.90)
		e.fog_aerial_perspective = 0.35
	world_env = WorldEnvironment.new()
	world_env.environment = e
	add_child(world_env)
	sun = DirectionalLight3D.new()
	var elev: float = clampf(sin((time_of_day - 6.0) / 12.0 * PI), 0.05, 1.0) * 70.0
	sun.rotation_degrees = Vector3(-elev, -35.0 + (time_of_day - 12.0) * 12.0, 0)
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.light_energy = 2.4
	sun.light_volumetric_fog_energy = 1.4
	sun.shadow_enabled = profile != "ANDROID_ULTRA_LIGHT"
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 140.0 if pc else 60.0
	sun.shadow_blur = 1.5
	add_child(sun)
