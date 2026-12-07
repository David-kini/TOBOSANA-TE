extends Node3D
## Rendu de la Zone 2 : xvfb-run godot --path . --rendering-driver opengl3 res://TESTS/mabila_render_test.tscn -- --profile=PC_LIGHT
func _ready() -> void:
	var profile: String = "PC_LIGHT"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
	var zone: MabilaZone = MabilaZone.new()
	add_child(zone)
	var t0: int = Time.get_ticks_usec()
	zone.build(profile)
	for i in 60: zone.tile.update_streaming(Vector3(zone.road.center_x(250.0), 0, 250.0))
	print("construction ms: ", float(Time.get_ticks_usec() - t0) / 1000.0, " arbres: ", zone.forest.tree_count, " secteurs: ", zone.tile.loaded_count())
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_SKY
	var sm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	sm.ground_bottom_color = Color(0.3, 0.33, 0.28)
	sm.ground_horizon_color = Color(0.55, 0.6, 0.6)
	e.sky = Sky.new()
	e.sky.sky_material = sm
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.fog_enabled = true
	e.fog_density = 0.0012
	e.fog_light_color = Color(0.7, 0.75, 0.8)
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = e
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38, -40, 0)
	sun.shadow_enabled = profile != "ANDROID_ULTRA_LIGHT"
	add_child(sun)
	var cam: Camera3D = Camera3D.new()
	cam.far = 1500.0
	add_child(cam)
	await get_tree().create_timer(1.0).timeout
	# Vue 1 : survol de la route
	var z1: float = 200.0
	var c1: Vector3 = Vector3(zone.road.center_x(z1), zone.tile.generator.height_at(zone.road.center_x(z1), z1), z1)
	cam.global_position = _above(c1 + Vector3(-40.0, 0.0, -70.0), zone, 30.0)
	cam.look_at(c1 + Vector3(0, 2, 60))
	for i in 8: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/mabila_route_%s.png" % profile)
	# Vue 2 : au sol, devant le poste de contrôle
	var z2: float = 330.0
	var c2: Vector3 = Vector3(zone.road.center_x(z2), zone.tile.generator.height_at(zone.road.center_x(z2), z2), z2)
	cam.global_position = _above(c2 + Vector3(2.0, 0.0, -24.0), zone, 13.0)
	cam.look_at(c2 + Vector3(-2, 0.5, 0))
	for i in 8: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/mabila_poste_%s.png" % profile)
	# Vue 3 : le convoi
	var z3: float = 150.0
	var c3: Vector3 = Vector3(zone.road.center_x(z3), zone.tile.generator.height_at(zone.road.center_x(z3), z3), z3)
	cam.global_position = _above(c3 + Vector3(-9.0, 0.0, -24.0), zone, 3.5)
	cam.look_at(c3 + Vector3(2, 1.5, 0))
	for i in 8: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/mabila_convoi_%s.png" % profile)
	print("static_mem_mb=%.1f draw_calls=%d" % [Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))])
	get_tree().quit()

func _above(p: Vector3, zone: MabilaZone, h: float) -> Vector3:
	return Vector3(p.x, zone.tile.generator.height_at(p.x, p.z) + h, p.z)
