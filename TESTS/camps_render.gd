extends Node3D
## Captures Forward+ de la zone 3 (sites de déplacés de l'ouest de Goma).
## VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --path . --rendering-driver vulkan --rendering-method forward_plus res://TESTS/camps_render.tscn -- --only=route,allee --tag=a
func _ready() -> void:
	var profile: String = "PC_ULTRA"
	var tag: String = "a"
	var only: String = ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
	var t0: int = Time.get_ticks_msec()
	var zone: CampsZone = CampsZone.new()
	add_child(zone)
	zone.setup(profile)
	var env: ForestEnvironment = ForestEnvironment.new()
	env.open_land = true
	add_child(env)
	env.setup(profile, 10.0)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 70.0
	cam.far = 4500.0
	add_child(cam)
	zone.build_objects()
	print("objets construits en ", Time.get_ticks_msec() - t0, " ms : ", zone.building_count, " bâtiments")
	# vues : route, allée est-ouest du site ouest (z = 465), allée centrale, vue haute, volcan, lac
	var shots: Array = [
		["route", Vector2(300, 788), Vector2(300, 600), 1.75, 4.0, 0],
		["allee", Vector2(190, 465), Vector2(420, 465), 1.75, 1.5, 0],
		["allee_centrale", Vector2(300, 668), Vector2(300, 380), 1.75, 2.0, 0],
		["haut", Vector2(120, 760), Vector2(330, 500), 45.0, 0.0, 1],
		["volcan", Vector2(730, 690), Vector2(560, 100), 6.0, 40.0, 2],
		["lac", Vector2(560, 800), Vector2(700, 1000), 3.0, -2.0, 0],
	]
	for s in shots:
		if only != "" and not (s[0] in only.split(",")):
			continue
		var p: Vector2 = s[1]
		zone.streamer.extra_radius_cells = 2 + int(s[5])
		for i in 300:
			zone.streamer.update_streaming(Vector3(p.x, 0, p.y))
		var t: Vector2 = s[2]
		cam.global_position = Vector3(p.x, zone.ground(p.x, p.y) + float(s[3]), p.y)
		cam.look_at(Vector3(t.x, zone.ground(t.x, t.y) + float(s[4]), t.y))
		for i in 12:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/camps_%s_%s.png" % [s[0], tag])
		var tf: int = Time.get_ticks_usec()
		for i in 5:
			await get_tree().process_frame
		print("capture ", s[0], " ms_image=", snappedf(float(Time.get_ticks_usec() - tf) / 5000.0, 0.1), " objets_rendus=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), " draw_calls=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	get_tree().quit()
