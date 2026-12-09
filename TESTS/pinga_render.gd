extends Node3D
## Captures Forward+ de la carte « Hauteurs de Pinga » (hameaux de chaume, centre, passerelle).
## VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --path . --rendering-driver vulkan --rendering-method forward_plus res://TESTS/pinga_render.tscn -- --only=hameau,centre --tag=a
func _ready() -> void:
	var profile: String = "PC_ULTRA"
	var tag: String = "a"
	var only: String = ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
	var t0: int = Time.get_ticks_msec()
	var zone: PingaZone = PingaZone.new()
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
	print("objets construits en ", Time.get_ticks_msec() - t0, " ms : ", zone.building_count, " bâtiments")
	# cour d'un enclos du hameau de l'ouest et d'un enclos du hameau abandonné
	var yard_w: Vector2 = _yard(zone, Vector2(175, 590))
	var yard_s: Vector2 = _yard(zone, Vector2(640, 905))
	var pb: Dictionary = zone.plan["passerelle"]
	var fb: Vector2 = Vector2(float(pb["x"]), float(pb["z"]))
	# centre : caméra sur l'axe de la piste (jamais dans une maison), regard vers le carrefour
	var rs: float = zone.road.nearest(430.0, 478.0).y
	var rc0: Vector2 = zone.road.point_at(rs)
	var rc1: Vector2 = zone.road.point_at(rs + 110.0)
	var shots: Array = [
		["entree", Vector2(186, 512), Vector2(178, 600), 1.75, 2.0, 0],
		["cour", yard_w + Vector2(-2.0, 1.5), yard_w + Vector2(12, -6), 1.75, 2.5, 0],
		["hameau_haut", yard_w + Vector2(-40, -35), yard_w, 22.0, 0.0, 0],
		["centre", rc0, rc1, 1.75, 4.0, 0],
		["aerienne", Vector2(260, 760), Vector2(520, 450), 80.0, 0.0, 2],
		["passerelle", fb + Vector2(-22, -18), fb, 3.0, 0.0, 0],
		["abandonne", yard_s + Vector2(3, -3), yard_s + Vector2(-10, 10), 1.75, 2.0, 0],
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
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/pinga_%s_%s.png" % [s[0], tag])
		var tf: int = Time.get_ticks_usec()
		for i in 5:
			await get_tree().process_frame
		print("capture ", s[0], " ms_image=", snappedf(float(Time.get_ticks_usec() - tf) / 5000.0, 0.1), " objets_rendus=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), " draw_calls=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
	get_tree().quit()

## Cour d'enclos (place de rayon 0) la plus proche d'un point.
func _yard(zone: PingaZone, near: Vector2) -> Vector2:
	var best: Vector2 = near
	var bd: float = INF
	for o in zone.plan["objets"]:
		if o["type"] == "place" and float(o.get("rayon", 0)) == 0.0:
			var q: Vector2 = Vector2(float(o["x"]), float(o["z"]))
			if q.distance_to(near) < bd:
				bd = q.distance_to(near)
				best = q
	return best
