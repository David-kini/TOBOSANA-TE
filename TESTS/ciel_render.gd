extends Node3D
## Captures du ciel et de l'éclairage à plusieurs heures (Kivunda) :
## xvfb-run godot --path . --rendering-method forward_plus res://TESTS/ciel_render.tscn -- --heures=11,17.9,22 --tag=a
func _ready() -> void:
	var tag: String = "a"
	var heures: Array = [11.0, 17.9, 22.0]
	var look_up: bool = false
	var mode: String = "rue"   # rue | avenue | camps | lune
	var moon_age: float = 11.0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--heures="):
			heures = []
			for s in a.substr(9).split(","):
				heures.append(float(s))
		if a == "--ciel": look_up = true
		if a.begins_with("--mode="): mode = a.substr(7)
		if a.begins_with("--lune="): moon_age = float(a.substr(7))
	var zone: KivundaZone = CampsZone.new() if mode == "camps" else KivundaZone.new()
	add_child(zone)
	zone.setup("PC_ULTRA")
	var env: ForestEnvironment = ForestEnvironment.new()
	env.open_land = true
	add_child(env)
	env.moon_age = moon_age
	env.setup("PC_ULTRA", heures[0])
	var cam: Camera3D = Camera3D.new()
	cam.fov = 75.0
	cam.far = 3000.0
	add_child(cam)
	zone.build_objects()
	env.night_changed.connect(zone.set_night)
	var p: Vector2 = Vector2(246, 528)
	var cam_h: float = 1.75
	var target: Vector3 = Vector3(251, zone.ground(251, 640) + 5.0, 640)
	if mode == "avenue":
		p = Vector2(706, 497.5)
		target = Vector3(900, zone.ground(900, 500) + 5.0, 500)
	elif mode == "camps":
		var best: Vector3 = zone.night_lights.fires[0]
		var bd: float = 1e18
		for f in zone.night_lights.fires:
			var d: float = Vector2(f.x - 300, f.z - 520).length()
			if d < bd:
				bd = d
				best = f
		p = Vector2(best.x + 5.0, best.z + 5.0)
		cam_h = 3.6
		target = best + Vector3(0, 0.3, 0)
	for i in 300:
		zone.streamer.update_streaming(Vector3(p.x, 0, p.y))
	for h in heures:
		env.set_time(h)
		cam.global_position = Vector3(p.x, zone.ground(p.x, p.y) + cam_h, p.y)
		if mode == "lune":
			var md: Vector3 = env.sky_mat.get_shader_parameter("moon_dir")
			cam.look_at(cam.global_position + md * 100.0, Vector3.UP)
		elif look_up:
			cam.look_at(Vector3(p.x + 40, zone.ground(p.x, p.y) + 130.0, p.y + 60), Vector3.UP)
		else:
			cam.look_at(target)
		for i in 14:
			await get_tree().process_frame
		var tf: int = Time.get_ticks_usec()
		for i in 3:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/ciel_%s_%s_%s.png" % [tag, mode, str(h).replace(".", "h")])
		print("capture heure ", h, " ms_image=", snappedf(float(Time.get_ticks_usec() - tf) / 3000.0, 0.1))
	get_tree().quit()
