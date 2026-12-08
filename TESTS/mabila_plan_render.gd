extends Node3D
## Rendu Forward+ de la zone du plan : VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run godot --path . --rendering-driver vulkan --rendering-method forward_plus res://TESTS/mabila_plan_render.tscn -- --only=pont,village --tag=a
func _ready() -> void:
	var profile: String = "PC_LIGHT"
	var tag: String = "a"
	var only: String = ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
	var zone: MabilaPlanZone = MabilaPlanZone.new()
	add_child(zone)
	zone.setup(profile)
	var env: ForestEnvironment = ForestEnvironment.new()
	add_child(env)
	env.setup(profile, 10.5)
	var cam: Camera3D = Camera3D.new()
	cam.fov = 75.0
	cam.far = 1200.0
	add_child(cam)
	zone.build_objects()
	var sp0: Vector3 = zone.hiding.spots[0]
	var sb: float = zone.road.nearest(452.0, 538.0).y
	var sv: float = zone.road.nearest(540.0, 650.0).y
	var shots: Array = [
		["route", zone.road.point_at(30.0), zone.road.point_at(130.0), 1.7],
		["pont", zone.road.point_at(sb - 38.0), zone.road.point_at(sb + 10.0), 2.0],
		["village", zone.road.point_at(sv), zone.road.point_at(sv + 70.0), 1.7],
		["aerienne", Vector2(380, 380), Vector2(520, 700), 95.0],
		["ville", zone.road.point_at(zone.road.nearest(760.0, 1160.0).y), zone.road.point_at(zone.road.nearest(760.0, 1160.0).y + 80.0), 1.7],
		["ville_haut", Vector2(640, 1180), Vector2(760, 1400), 70.0],
		["arbres", zone.road.point_at(120.0), zone.road.point_at(30.0), 1.7],
		["cachette", Vector2(sp0.x - 7.0, sp0.z - 5.0), Vector2(sp0.x, sp0.z), 1.2],
		["poste", zone.road.point_at(zone.road.nearest(350.0, 300.0).y - 30.0), zone.road.point_at(zone.road.nearest(350.0, 300.0).y), 1.8],
	]
	var built: bool = true
	for s in shots:
		if only != "" and not (s[0] in only.split(",")):
			continue
		var p: Vector2 = s[1]
		for i in 250:
			zone.streamer.update_streaming(Vector3(p.x, 0, p.y))
		if not built:
			zone.build_objects()
			built = true
		var t: Vector2 = s[2]
		cam.global_position = Vector3(p.x, zone.ground(p.x, p.y) + float(s[3]), p.y)
		cam.look_at(Vector3(t.x, zone.ground(t.x, t.y) + (2.0 if float(s[3]) < 20.0 else 0.0), t.y))
		for i in 12:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/mabila_plan_%s_%s.png" % [s[0], tag])
		print("capture ", s[0], " cellules=", zone.streamer.loaded_count())
	get_tree().quit()
