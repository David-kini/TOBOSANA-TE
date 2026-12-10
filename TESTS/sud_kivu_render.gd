extends Node3D
## Captures Forward+ de la zone 6 (rive du lac, Minova).
## VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --path . --rendering-driver vulkan --rendering-method forward_plus res://TESTS/sud_kivu_render.tscn -- --only=route,allee --tag=a
func _ready() -> void:
	var profile: String = "PC_ULTRA"
	var tag: String = "a"
	var only: String = ""
	var draw_all: bool = false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
		if a == "--interieurs_partout": draw_all = true
	var t0: int = Time.get_ticks_msec()
	var zone: SudKivuZone = SudKivuZone.new()
	add_child(zone)
	zone.setup(profile)
	if draw_all:
		zone.interior_draw_distance = 0.0
	var env: ForestEnvironment = ForestEnvironment.new()
	env.open_land = true
	add_child(env)
	env.setup(profile, 10.0)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 70.0
	cam.far = 3000.0
	add_child(cam)
	zone.build_objects()
	print("objets construits en ", Time.get_ticks_msec() - t0, " ms : ", zone.building_count, " bâtiments")
	var shots: Array = [
		["route", Vector2(120, 548), Vector2(330, 556), 1.75, 3.0, 0],
		["marche", Vector2(300, 575), Vector2(345, 612), 1.75, 1.5, 0],
		["port", Vector2(440, 650), Vector2(500, 690), 2.0, 0.5, 0],
		["haut", Vector2(300, 480), Vector2(480, 640), 70.0, 0.0, 1],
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
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/sud_kivu_%s_%s.png" % [s[0], tag])
		var tf: int = Time.get_ticks_usec()
		for i in 5:
			await get_tree().process_frame
		print("capture ", s[0], " ms_image=", snappedf(float(Time.get_ticks_usec() - tf) / 5000.0, 0.1), " objets_rendus=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), " draw_calls=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " primitives=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " interieurs=", zone.interior_nodes)
	get_tree().quit()
