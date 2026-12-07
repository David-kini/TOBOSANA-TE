extends Node3D
## Rendu des forêts : xvfb-run godot --path . --rendering-driver opengl3 res://TESTS/forest_render_test.tscn -- --profile=PC_LIGHT --biome=dense_jungle
func _ready() -> void:
	var profile: String = "PC_LIGHT"
	var biome: String = "dense_jungle"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--profile="): profile = a.substr(10)
		if a.begins_with("--biome="): biome = a.substr(8)
	var m: ForestMap = ForestMap.new()
	add_child(m)
	var clearing: Array[Vector3] = [Vector3(256.0, 256.0, 30.0)]
	m.build(profile, biome, 4242, false, clearing)
	for i in 60: m.tile.update_streaming(Vector3(256, 0, 256))
	print("arbres=", m.forest.tree_count, " sous-bois=", m.forest.understory_count, " bois mort=", m.forest.deadfall_count)
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_SKY
	var sm: ProceduralSkyMaterial = ProceduralSkyMaterial.new()
	e.sky = Sky.new()
	e.sky.sky_material = sm
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.fog_enabled = true
	e.fog_density = 0.006
	e.fog_light_color = Color(0.62, 0.68, 0.66)
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = e
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -35, 0)
	sun.shadow_enabled = profile != "ANDROID_ULTRA_LIGHT"
	add_child(sun)
	var cam: Camera3D = Camera3D.new()
	cam.far = 1200.0
	add_child(cam)
	await get_tree().create_timer(1.0).timeout
	var g: TerrainGenerator = m.tile.generator
	# Vue 1 : aérienne
	cam.global_position = Vector3(256, g.height_at(256, 256) + 150.0, 120.0)
	cam.look_at(Vector3(256, g.height_at(256, 256), 280.0))
	for i in 8: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/foret_%s_%s_aerienne.png" % [biome, profile])
	# Vue 2 : au sol, dans la forêt, regard à hauteur d'homme
	var p: Vector3 = Vector3(200, 0, 190)
	cam.global_position = Vector3(p.x, g.height_at(p.x, p.z) + 1.7, p.z)
	cam.look_at(Vector3(p.x + 25, g.height_at(p.x + 25, p.z + 30) + 1.0, p.z + 30))
	for i in 8: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/foret_%s_%s_sol.png" % [biome, profile])
	# Vue 3 : à la lisière de la clairière
	var q: Vector3 = Vector3(256, 0, 215)
	cam.global_position = Vector3(q.x, g.height_at(q.x, q.z) + 1.7, q.z)
	cam.look_at(Vector3(256, g.height_at(256, 300) + 2.0, 300))
	for i in 8: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/foret_%s_%s_clairiere.png" % [biome, profile])
	get_tree().quit()
