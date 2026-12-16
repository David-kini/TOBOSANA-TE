class_name ForestEnvironment
extends Node3D
## Ambiance PC d'une forêt tropicale de l'Est (Forward+) : ciel, soleil, brume humide volumétrique, occlusion ambiante,
## éclairage indirect écran, bloom léger, étalonnage chaud. À ajouter une fois dans la scène de jeu.
## Les réglages lourds (volumétrique, SSIL) ne s'activent que sur PC_ULTRA / PC_LIGHT.

signal night_changed(night: float)   ## 0 = jour, 1 = nuit : les cartes allument fenêtres, feux et lampadaires

var sun: DirectionalLight3D
var world_env: WorldEnvironment
var sky_mat: ShaderMaterial
var env_res: Environment
var hour: float = 10.5
var cloud_cover: float = 0.55   ## 0 = très nuageux, 1 = ciel dégagé
var moon_age: float = 11.0       ## jours depuis la nouvelle lune (0 à 29,5) : 14,8 = pleine lune
var cycle_minutes: float = 0.0   ## > 0 : le jour dure autant de minutes réelles (cycle automatique) ; 0 = heure fixe
var _clouds_t: float = 0.0
var _cycle_acc: float = 0.0
var _pc: bool = true
var _open: bool = false
var _profile: String = "PC_LIGHT"
var _ombres: bool = true   ## faux pour le profil WEB (réglage « ombres » du profil)

var open_land: bool = false  ## village / ville à découvert : lumière ambiante neutre (pas le vert renvoyé par la canopée)

func setup(profile: String = "PC_ULTRA", time_of_day: float = 9.5) -> void:
	var pc: bool = profile.begins_with("PC") and profile != "PC_MODESTE"   # (WEB ne commence pas par PC : pas d'effets lourds non plus)   # PC_MODESTE : pas d'effets lourds (lueur, SSAO, brume volumétrique)
	var pr: Dictionary = (load("res://PROFILES/quality_profiles.gd").PROFILES as Dictionary).get(profile, {})
	var e: Environment = Environment.new()
	sky_mat = ShaderMaterial.new()
	sky_mat.shader = load("res://WORLD/environment/sky_realiste.gdshader")
	sky_mat.set_shader_parameter("cloud_tex", _cloud_texture())
	e.background_mode = Environment.BG_SKY
	e.sky = Sky.new()
	e.sky.sky_material = sky_mat
	# radiance (éclairage ambiant) recalculée seulement quand l'heure change, en petite résolution : coût nul
	e.sky.process_mode = Sky.PROCESS_MODE_QUALITY
	e.sky.radiance_size = Sky.RADIANCE_SIZE_64
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_color = Color(0.42, 0.50, 0.32)  # lumière renvoyée par les feuilles sous la canopée
	e.ambient_light_sky_contribution = 0.35
	e.ambient_light_energy = 1.4
	_open = open_land
	if open_land:
		e.ambient_light_color = Color(0.62, 0.62, 0.66)
		e.ambient_light_sky_contribution = 0.6
		e.ambient_light_energy = 1.1
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	# étalonnage « cinéma » (15/12, demande du dev : moins clair, plus réaliste) : exposition plus basse,
	# contraste plus fort, couleurs un peu désaturées, ombres légèrement bleutées et hautes lumières chaudes
	e.tonemap_exposure = 0.9
	e.tonemap_white = 6.0
	e.adjustment_enabled = true
	e.adjustment_saturation = 0.86
	e.adjustment_contrast = 1.16
	e.adjustment_color_correction = _etalonnage()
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
		e.fog_density = 0.0011   # brume de chaleur : le lointain se fond, le ciel est moins bleu vif
		e.fog_light_color = Color(0.76, 0.74, 0.68)
		e.fog_aerial_perspective = 0.45
		e.fog_sky_affect = 0.42
	if bool(pr.get("brume_loin", false)):
		# vue courte : la brume cache le loin (la caméra ne dessine plus au-delà de camera_loin)
		e.fog_density = 0.0034
		e.fog_aerial_perspective = 0.35
		e.fog_sky_affect = 0.25
	world_env = WorldEnvironment.new()
	world_env.environment = e
	add_child(world_env)
	sun = DirectionalLight3D.new()
	env_res = e
	_pc = pc
	_profile = profile
	sun.light_volumetric_fog_energy = 1.4
	sun.shadow_enabled = profile != "ANDROID_ULTRA_LIGHT"
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 140.0 if pc else 60.0
	if pr.has("ombres_tranches"):
		# ombres seulement près du joueur, en 1 ou 2 tranches (4 tranches = la scène redessinée 4 fois)
		sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL if int(pr["ombres_tranches"]) <= 1 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		sun.directional_shadow_max_distance = float(pr["shadow_distance"])
	_ombres = bool(pr.get("ombres", true))
	if not _ombres:   # profil WEB : aucune ombre (la scène n'est dessinée qu'une fois)
		sun.shadow_enabled = false
	sun.shadow_blur = 1.5
	add_child(sun)
	set_time(time_of_day)

## Courbe d'étalonnage par canal (0 → 1) : noirs relevés vers le bleu-vert, blancs un peu chauds.
func _etalonnage() -> GradientTexture1D:
	var g: Gradient = Gradient.new()
	g.set_color(0, Color(0.025, 0.045, 0.06))
	g.set_color(1, Color(1.0, 0.96, 0.88))
	g.add_point(0.5, Color(0.5, 0.49, 0.46))
	var t: GradientTexture1D = GradientTexture1D.new()
	t.gradient = g
	t.width = 256
	return t

## Image de bruit continue (nuages, lune, voie lactée) : fabriquée une fois, 256 x 256, lecture en shader.
func _cloud_texture() -> ImageTexture:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = 0.012
	n.fractal_type = FastNoiseLite.FRACTAL_FBM
	n.fractal_octaves = 5
	n.fractal_gain = 0.55
	var img: Image = n.get_seamless_image(256, 256, false, true, 0.2)
	img.convert(Image.FORMAT_L8)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

## Règle l'heure (0 à 24) : soleil ou lune, couleur et puissance de la lumière, ambiance, brume, exposition.
func set_time(t: float) -> void:
	hour = fposmod(t, 24.0)
	var elev_sun: float = sin((hour - 6.0) / 12.0 * PI)          # -1..1 (1 à midi)
	var elev_moon: float = sin((fposmod(hour - 18.0, 24.0)) / 12.0 * PI)   # >0 de 18 h à 6 h
	var yaw_sun: float = -35.0 + (hour - 12.0) * 12.0
	# la lune est à l'opposé du soleil quand elle est pleine, et se rapproche de lui (en azimut) vers la nouvelle lune
	var yaw_moon: float = yaw_sun + 180.0 - (1.0 - 0.5 * (1.0 - cos(TAU * moon_age / 29.53))) * 150.0
	var sun_vec: Vector3 = Vector3(sin(deg_to_rad(yaw_sun)) * cos(asin(elev_sun * 0.94)), elev_sun * 0.94, cos(deg_to_rad(yaw_sun)) * cos(asin(elev_sun * 0.94))).normalized()
	var moon_e: float = maxf(elev_moon, -0.3) * 0.85 + 0.0
	var moon_vec: Vector3 = Vector3(sin(deg_to_rad(yaw_moon)) * cos(asin(moon_e)), moon_e, cos(deg_to_rad(yaw_moon)) * cos(asin(moon_e))).normalized()
	if elev_moon < 0.0:
		moon_vec.y = minf(moon_vec.y, -0.05)
	var day: float = smoothstep(-0.14, 0.20, elev_sun * 0.94)
	var night: float = 1.0 - day
	var twi: float = exp(-pow((elev_sun * 0.94 + 0.02) / 0.16, 2.0))
	sky_mat.set_shader_parameter("sun_dir", sun_vec)
	sky_mat.set_shader_parameter("moon_dir", moon_vec)
	sky_mat.set_shader_parameter("cloud_cover", cloud_cover)
	var phase: float = 0.5 * (1.0 - cos(TAU * moon_age / 29.53))   # 0 nouvelle lune, 1 pleine lune
	sky_mat.set_shader_parameter("moon_phase", phase)
	# une seule lumière directionnelle (ombres : un seul passage) : soleil le jour, lune la nuit
	var use_sun: bool = elev_sun > -0.06
	var dir_to_light: Vector3 = sun_vec if use_sun else moon_vec
	sun.look_at_from_position(Vector3.ZERO, -dir_to_light, Vector3.UP if absf(dir_to_light.y) < 0.99 else Vector3.RIGHT)
	var sun_k: float = smoothstep(-0.06, 0.16, elev_sun * 0.94)
	var moon_k: float = smoothstep(-0.05, 0.25, moon_vec.y) * night
	var warm: Color = Color(1.0, 0.91, 0.78).lerp(Color(1.0, 0.62, 0.34), twi)
	if use_sun:
		sun.light_color = warm
		sun.light_energy = 2.4 * sun_k
	else:
		sun.light_color = Color(0.55, 0.65, 0.95)
		sun.light_energy = 0.9 * moon_k * (0.30 + 0.70 * phase)
	sun.light_volumetric_fog_energy = 1.4 if use_sun else 0.5
	sun.shadow_enabled = _profile != "ANDROID_ULTRA_LIGHT" and _ombres and sun.light_energy > 0.02
	# ambiance : le jour comme avant, la nuit bleu sombre (la lune éclaire un peu le sol)
	var e: Environment = env_res
	var day_amb: Color = Color(0.62, 0.62, 0.66) if _open else Color(0.42, 0.50, 0.32)
	var night_amb: Color = Color(0.26, 0.30, 0.42)
	e.ambient_light_color = day_amb.lerp(night_amb, night)
	e.ambient_light_energy = lerpf(0.82 if _open else 1.2, 1.35 + 0.45 * moon_k * (0.4 + 0.6 * phase), night)
	e.ambient_light_sky_contribution = lerpf(0.6 if _open else 0.35, 0.5, night)
	e.tonemap_exposure = lerpf(0.9, 1.85, night)
	var day_fog: Color = Color(0.76, 0.74, 0.68) if _open else Color(0.72, 0.76, 0.64)
	e.fog_light_color = day_fog.lerp(Color(0.025, 0.035, 0.07), night).lerp(Color(0.80, 0.55, 0.42), twi * 0.5)
	e.volumetric_fog_albedo = Color(0.90, 0.92, 0.84).lerp(Color(0.08, 0.10, 0.18), night)
	e.glow_intensity = lerpf(0.35, 0.55, night)
	night_changed.emit(night)

func _process(dt: float) -> void:
	if cycle_minutes > 0.0 and env_res != null:
		# cycle automatique : l'heure avance en continu ; le ciel et la lumière sont recalculés une fois par seconde
		var adv: float = dt * 24.0 / (cycle_minutes * 60.0)
		hour += adv
		moon_age = fposmod(moon_age + adv / 24.0, 29.53)
		_cycle_acc += dt
		if _cycle_acc >= 1.0:
			_cycle_acc = 0.0
			set_time(hour)
	# nuages : dérive très lente, un simple paramètre de shader (ciel dessiné de toute façon)
	_clouds_t += dt * 0.0015
	if sky_mat != null:
		sky_mat.set_shader_parameter("cloud_drift", _clouds_t)
