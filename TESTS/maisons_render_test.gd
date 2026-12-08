extends Node3D
## Rendu des 10 maisons africaines dans Godot : xvfb-run godot --path . --rendering-driver opengl3 res://TESTS/maisons_render_test.tscn
const DIR: String = "res://ASSETS/models/buildings/maisons_africaines/"
func _ready() -> void:
	var files: PackedStringArray = []
	for f in DirAccess.get_files_at(DIR):
		if f.ends_with(".gltf"):
			files.append(f)
	files.sort()
	var ground: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(120, 120)
	ground.mesh = pm
	var gm: StandardMaterial3D = StandardMaterial3D.new()
	gm.albedo_texture = load("res://ASSETS/textures/terrain/dirt_floor/dirt_floor_Diffuse_1k.jpg")
	gm.albedo_color = Color(0.75, 0.5, 0.38)
	gm.uv1_scale = Vector3(40, 40, 1)
	ground.material_override = gm
	add_child(ground)
	# deux rangées de part et d'autre d'une piste
	for i in files.size():
		var inst: Node3D = (load(DIR + files[i]) as PackedScene).instantiate()
		var row: int = i % 2
		var col: int = i / 2
		inst.position = Vector3(-24.0 + col * 12.0, 0, -9.0 if row == 0 else 9.0)
		inst.rotation.y = 0.0 if row == 0 else PI
		add_child(inst)
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = Sky.new()
	e.sky.sky_material = ProceduralSkyMaterial.new()
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = e
	add_child(we)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, -35, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var cam: Camera3D = Camera3D.new()
	add_child(cam)
	await get_tree().create_timer(0.5).timeout
	cam.position = Vector3(-30, 1.7, 0)
	cam.look_at(Vector3(0, 1.8, 0))
	for i in 6: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/maisons_rue.png")
	cam.position = Vector3(10, 22, -32)
	cam.look_at(Vector3(-2, 0, 0))
	for i in 6: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://REPORTS/screens/maisons_vue_haut.png")
	print("maisons=", files.size(), " draw_calls=", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	get_tree().quit()
