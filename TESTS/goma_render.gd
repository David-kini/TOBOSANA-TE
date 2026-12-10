extends Node3D
## Captures Forward+ de la zone 4 (Goma).
## VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --path . --rendering-driver vulkan --rendering-method forward_plus res://TESTS/goma_render.tscn -- --only=route,allee --tag=a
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
	var zone: GomaZone = GomaZone.new()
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
	cam.far = 4500.0
	add_child(cam)
	zone.build_objects()
	print("objets construits en ", Time.get_ticks_msec() - t0, " ms : ", zone.building_count, " bâtiments")
	var shots: Array = [
		["entree", Vector2(70, 640), Vector2(300, 621), 1.75, 4.0, 0],
		["avenue", Vector2(300, 617), Vector2(520, 619), 1.75, 5.0, 0],
		["marche", Vector2(372, 505), Vector2(420, 492), 1.75, 1.5, 0],
		["hopital", Vector2(700, 541), Vector2(722, 505), 1.75, 4.0, 0],
		["haut", Vector2(300, 860), Vector2(560, 560), 60.0, 0.0, 1],
		["volcan", Vector2(520, 700), Vector2(520, 0), 4.0, 80.0, 2],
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
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/goma_%s_%s.png" % [s[0], tag])
		var tf: int = Time.get_ticks_usec()
		for i in 5:
			await get_tree().process_frame
		print("capture ", s[0], " ms_image=", snappedf(float(Time.get_ticks_usec() - tf) / 5000.0, 0.1), " objets_rendus=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), " draw_calls=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " primitives=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " interieurs=", zone.interior_nodes)
	get_tree().quit()
