extends Node3D
## Rendu PC (Forward+) de la forêt en monde ouvert :
## VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run godot --path . --rendering-driver vulkan --rendering-method forward_plus res://TESTS/foret_pc_render.tscn -- --profile=PC_LIGHT --biome=dense_jungle --tag=v1
func _ready() -> void:
	var profile: String = "PC_LIGHT"
	var biome: String = "dense_jungle"
	var tag: String = "v7"
	var only: String = ""
	var fog: String = "on"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--biome="): biome = a.substr(8)
		if a.begins_with("--tag="): tag = a.substr(6)
		if a.begins_with("--only="): only = a.substr(7)
		if a.begins_with("--fog="): fog = a.substr(6)
	var ws: WorldStreamer = WorldStreamer.new()
	add_child(ws)
	ws.setup(profile, biome, 4242)
	var env: ForestEnvironment = ForestEnvironment.new()
	add_child(env)
	env.setup(profile, 10.5)
	if fog == "off" or fog == "novol":
		env.world_env.environment.volumetric_fog_enabled = false
	if fog == "off":
		env.world_env.environment.fog_enabled = false
	var cam: Camera3D = Camera3D.new()
	cam.fov = 80.0
	cam.far = 900.0
	add_child(cam)
	var g: TerrainGenerator = ws.generator
	var shots: Array = [
		["sol", Vector3(60, 0, 70), Vector3(95, 0, 110), 1.7],
		["sous_bois", Vector3(140, 0, 40), Vector3(110, 0, 80), 1.6],
		["colline", Vector3(30, 0, 30), Vector3(140, 0, 160), 9.0],
		["vue_haute", Vector3(-40, 0, -40), Vector3(120, 0, 120), 45.0],
		["sentier", Vector3(200, 0, 150), Vector3(160, 0, 200), 1.7],
		["lisiere", Vector3(10, 0, 180), Vector3(80, 0, 140), 1.7],
	]
	for s in shots:
		if only != "" and not (s[0] in only.split(",")):
			continue
		var p: Vector3 = s[1]
		for i in 200:
			ws.update_streaming(p)
		var t: Vector3 = s[2]
		cam.global_position = Vector3(p.x, g.height_at(p.x, p.z) + float(s[3]), p.z)
		cam.look_at(Vector3(t.x, g.height_at(t.x, t.z) + 2.0, t.z))
		for i in 12:
			await get_tree().process_frame
		get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/foret_pc_%s_%s_%s.png" % [biome, s[0], tag])
		print("capture ", s[0], " cellules=", ws.loaded_count(), " draw_calls=", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), " prims=", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()
