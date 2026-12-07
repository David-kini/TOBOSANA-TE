extends Node3D
## Rendu réel (nécessite un écran ou Xvfb). Charge la tuile selon le profil donné par --profile=NOM,
## mesure FPS et mémoire, enregistre une capture dans REPORTS/screens/. Quitte à la fin.
## Lancer : xvfb-run godot --path . --rendering-driver opengl3 res://TESTS/terrain_render_test.tscn -- --profile=PC_LIGHT

var tile: TerrainTile
var cam: Camera3D
var frames: int = 0
var t_start: int = 0
var profile: String = "PC_LIGHT"
var phase_frames: int = 0
var fps_samples: Array = []

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="):
			profile = a.substr(10)
	var p: TerrainParams = TerrainParams.new()
	tile = TerrainTile.new()
	add_child(tile)
	tile.setup(p, profile)
	var t0: int = Time.get_ticks_usec()
	var start: Vector3 = Vector3(256.0, 0.0, 256.0)
	for i in 40:
		tile.update_streaming(start)
	print("chargement initial ms: ", float(Time.get_ticks_usec() - t0) / 1000.0)
	var env: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = Sky.new()
	var sm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sm.ground_bottom_color = Color(0.3, 0.33, 0.28)
	sm.ground_horizon_color = Color(0.55, 0.6, 0.6)
	e.sky.sky_material = sm
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.fog_enabled = true
	e.fog_density = 0.0015
	env.environment = e
	add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, -30, 0)
	sun.shadow_enabled = profile != "ANDROID_ULTRA_LIGHT"
	add_child(sun)
	cam = Camera3D.new()
	cam.far = float(tile.profile()["view_distance"])
	add_child(cam)
	var h: float = tile.generator.height_at(256.0, 256.0)
	cam.global_position = Vector3(256.0, h + 60.0, 256.0 + 120.0)
	cam.look_at(Vector3(256.0, h, 256.0 - 100.0))
	t_start = Time.get_ticks_usec()

func _process(_d: float) -> void:
	frames += 1
	if frames == 5:
		var img: Image = get_viewport().get_texture().get_image()
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://REPORTS/screens"))
		img.save_png("res://REPORTS/screens/kivunda_tile_001_%s.png" % profile)
	if frames == 30:
		t_start = Time.get_ticks_usec()
	if frames == 330:
		var secs: float = float(Time.get_ticks_usec() - t_start) / 1e6
		print("RESULT profile=%s fps=%.1f static_mem_mb=%.1f vram_mb=%.1f draw_calls=%d primitives=%d sectors=%d" % [
			profile, 300.0 / secs, Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
			Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
			int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
			int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)), tile.loaded_count()])
		get_tree().quit()
