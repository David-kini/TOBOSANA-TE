extends Node3D
## Village de test sur KIVUNDA_TILE_001 : xvfb-run godot --path . --rendering-driver opengl3 res://TESTS/village_render_test.tscn -- --profile=PC_LIGHT
func _ready() -> void:
	var profile: String = "PC_LIGHT"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
	var p: TerrainParams = TerrainParams.new()
	var tile: TerrainTile = TerrainTile.new()
	add_child(tile)
	tile.setup(p, profile)
	for i in 40: tile.update_streaming(Vector3(256, 0, 256))
	var village: VillageLayout = VillageLayout.new()
	add_child(village)
	var t0: int = Time.get_ticks_usec()
	var n: int = village.build(tile.generator)
	print("maisons placées: ", n, " en ", float(Time.get_ticks_usec() - t0) / 1000.0, " ms")
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.72, 0.82)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.78, 0.85)
	e.ambient_light_energy = 0.6
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = e
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -35, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var cam: Camera3D = Camera3D.new()
	cam.far = 1500.0
	add_child(cam)
	var c: Vector3 = Vector3(260, tile.generator.height_at(260, 260), 260)
	cam.global_position = c + Vector3(-90, 85, 150)
	cam.look_at(c)
	await get_tree().create_timer(1.0).timeout
	for i in 8: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/kivunda_village_test.png")
	print("static_mem_mb=%.1f draw_calls=%d" % [Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))])
	get_tree().quit()
