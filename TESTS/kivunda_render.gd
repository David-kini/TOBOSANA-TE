extends Node3D
## Captures Forward+ de la carte Kivunda (village + pont + ville), comparables aux images de référence.
## VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --path . --rendering-driver vulkan --rendering-method forward_plus res://TESTS/kivunda_render.tscn -- --only=rue,aerienne --tag=a
func _ready() -> void:
	var profile: String = "PC_ULTRA"
	var tag: String = "a"
	var only: String = ""
	var water_debug: Array = []  ## modes de débogage de l'eau à capturer en plus (ex. --water_debug=1,2,3)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
		if a.begins_with("--water_debug="): water_debug = Array(a.substr(14).split(","))
	var t0: int = Time.get_ticks_msec()
	var zone: KivundaZone = KivundaZone.new()
	add_child(zone)
	zone.setup(profile)
	var env: ForestEnvironment = ForestEnvironment.new()
	env.open_land = true
	add_child(env)
	env.setup(profile, 10.0)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 70.0
	cam.far = 2000.0
	add_child(cam)
	zone.build_objects()
	print("objets construits en ", Time.get_ticks_msec() - t0, " ms : ", zone.building_count, " bâtiments, ", zone.vehicle_count, " véhicules")
	var water_mat: ShaderMaterial = null
	for n in zone.objects_node.get_children():
		if n is RiverWater and (n as RiverWater).material_override is ShaderMaterial:
			water_mat = (n as RiverWater).material_override
	var bc: Vector2 = zone.bridge_center
	var rs: float = zone.river.nearest(bc.x, bc.y).y + 75.0
	var rp: Vector2 = zone.river.point_at(rs)
	var rd: Vector2 = (zone.river.point_at(rs + 2.0) - zone.river.point_at(rs - 2.0)).normalized()
	var bank: Vector2 = rp + Vector2(-rd.y, rd.x) * (zone.river.width * 0.5 + 9.0)
	var r2: float = zone.river.nearest(bc.x, bc.y).y + 150.0
	var rp2: Vector2 = zone.river.point_at(r2)
	var rd2: Vector2 = (zone.river.point_at(r2 + 2.0) - zone.river.point_at(r2 - 2.0)).normalized()
	var bank2: Vector2 = rp2 + Vector2(-rd2.y, rd2.x) * (zone.river.width * 0.5 + 6.0)
	var rap_t: Vector2 = zone.river.point_at(r2 - 70.0)
	# vues des trois rapides : de près (berge, 3 m) et de loin (25 m de haut, 120 m en aval)
	var rap_shots: Array = []
	for ri in zone.river.rapids.size():
		var rr: Vector2 = zone.river.rapids[ri]
		var mid: float = (rr.x + rr.y) * 0.5
		var pm: Vector2 = zone.river.point_at(mid + 25.0)
		var dm: Vector2 = (zone.river.point_at(mid + 27.0) - zone.river.point_at(mid + 23.0)).normalized()
		var near_cam: Vector2 = pm + Vector2(-dm.y, dm.x) * (zone.river.half_width_at(mid + 25.0, 1.0) + 3.0)
		rap_shots.append(["rapide%d_proche" % (ri + 1), near_cam, zone.river.point_at(mid - 5.0), 3.0, 0.0, 0])
		var far_cam: Vector2 = zone.river.point_at(rr.y + 110.0) + Vector2(-dm.y, dm.x) * 30.0
		rap_shots.append(["rapide%d_loin" % (ri + 1), far_cam, zone.river.point_at(mid), 25.0, 0.0, 0])
	# nom, position caméra (x, z), cible (x, z), hauteur caméra, hauteur cible, rayon supplémentaire
	var shots: Array = [
		["rue", Vector2(246, 528), Vector2(251, 640), 1.75, 5.0, 0],
		["carrefour", Vector2(236, 548), Vector2(292, 598), 1.75, 4.0, 0],
		["aerienne", Vector2(300, 440), Vector2(760, 545), 75.0, 0.0, 2],
		["pont", bank, Vector2(bc.x, bc.y), 2.5, 2.0, 0],
		["rapides", bank2, rap_t, 7.0, 0.0, 0],
		["avenue", Vector2(706, 497.5), Vector2(900, 500), 1.75, 5.0, 0],
		["ville_haut", Vector2(720, 400), Vector2(880, 560), 55.0, 0.0, 1],
		["marche_ville", Vector2(812, 380), Vector2(840, 420), 1.75, 2.0, 0],
	]
	shots.append_array(rap_shots)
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
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/kivunda_%s_%s.png" % [s[0], tag])
		if water_mat != null:
			for dm in water_debug:
				water_mat.set_shader_parameter("debug_mode", int(dm))
				for i in 4:
					await get_tree().process_frame
				get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/kivunda_%s_%s_debug%s.png" % [s[0], tag, dm])
			water_mat.set_shader_parameter("debug_mode", 0)
		# temps d'image (rendu logiciel lavapipe : sert à comparer avant/après, pas à mesurer les FPS réels)
		var tf: int = Time.get_ticks_usec()
		for i in 5:
			await get_tree().process_frame
		var ms: float = float(Time.get_ticks_usec() - tf) / 5000.0
		print("capture ", s[0], " cellules=", zone.streamer.loaded_count(), " ms_image=", snappedf(ms, 0.1), " objets_rendus=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), " primitives=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " draw_calls=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	get_tree().quit()
