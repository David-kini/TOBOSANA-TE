extends Node3D
## Captures Forward+ de la carte Kivunda (village + pont + ville), comparables aux images de référence.
## VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --path . --rendering-driver vulkan --rendering-method forward_plus res://TESTS/kivunda_render.tscn -- --only=rue,aerienne --tag=a
func _ready() -> void:
	var profile: String = "PC_ULTRA"
	var tag: String = "a"
	var only: String = ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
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
		print("capture ", s[0], " cellules=", zone.streamer.loaded_count())
	get_tree().quit()
