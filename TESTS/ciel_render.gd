extends Node3D
## Captures du ciel et de l'éclairage à plusieurs heures (Kivunda) :
## xvfb-run godot --path . --rendering-method forward_plus res://TESTS/ciel_render.tscn -- --heures=11,17.9,22 --tag=a
func _ready() -> void:
	var tag: String = "a"
	var heures: Array = [11.0, 17.9, 22.0]
	var look_up: bool = false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--heures="):
			heures = []
			for s in a.substr(9).split(","):
				heures.append(float(s))
		if a == "--ciel": look_up = true
	var zone: KivundaZone = KivundaZone.new()
	add_child(zone)
	zone.setup("PC_ULTRA")
	var env: ForestEnvironment = ForestEnvironment.new()
	env.open_land = true
	add_child(env)
	env.setup("PC_ULTRA", heures[0])
	var cam: Camera3D = Camera3D.new()
	cam.fov = 75.0
	cam.far = 3000.0
	add_child(cam)
	zone.build_objects()
	var p: Vector2 = Vector2(246, 528)
	for i in 300:
		zone.streamer.update_streaming(Vector3(p.x, 0, p.y))
	for h in heures:
		env.set_time(h)
		cam.global_position = Vector3(p.x, zone.ground(p.x, p.y) + 1.75, p.y)
		if look_up:
			cam.look_at(Vector3(p.x + 40, zone.ground(p.x, p.y) + 130.0, p.y + 60), Vector3.UP)
		else:
			cam.look_at(Vector3(251, zone.ground(251, 640) + 5.0, 640))
		for i in 14:
			await get_tree().process_frame
		var tf: int = Time.get_ticks_usec()
		for i in 3:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/ciel_%s_%s%s.png" % [tag, str(h).replace(".", "h"), "_haut" if look_up else ""])
		print("capture heure ", h, " ms_image=", snappedf(float(Time.get_ticks_usec() - tf) / 3000.0, 0.1))
	get_tree().quit()
