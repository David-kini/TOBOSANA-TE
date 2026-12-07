extends Node3D
## Aperçu d'un modèle : xvfb-run godot --path . res://TESTS/asset_preview.tscn -- --scene=res://... --out=REPORTS/screens/x.png
func _ready() -> void:
	var scene_path: String = ""
	var out: String = "res://REPORTS/screens/preview.png"
	var yaw: float = 35.0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--scene="): scene_path = a.substr(8)
		if a.begins_with("--out="): out = a.substr(6)
		if a.begins_with("--yaw="): yaw = float(a.substr(6))
	var inst: Node3D = (load(scene_path) as PackedScene).instantiate()
	add_child(inst)
	var env: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.72, 0.82)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.78, 0.85)
	e.ambient_light_energy = 0.6
	env.environment = e
	add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, -35, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var ground: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(60, 60)
	ground.mesh = pm
	var gm: StandardMaterial3D = StandardMaterial3D.new()
	gm.albedo_color = Color(0.45, 0.22, 0.13)
	ground.material_override = gm
	add_child(ground)
	var aabb: AABB = _aabb(inst)
	var c: Vector3 = aabb.get_center()
	var r: float = aabb.size.length()
	var cam: Camera3D = Camera3D.new()
	add_child(cam)
	var d: Vector3 = Vector3(sin(deg_to_rad(yaw)), 0.45, cos(deg_to_rad(yaw))).normalized() * r * 1.3
	cam.global_position = c + d
	cam.look_at(c)
	await get_tree().create_timer(1.0).timeout
	for i in 8: await get_tree().process_frame
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(out)
	print("AABB size ", aabb.size, " pos ", aabb.position)
	get_tree().quit()

func _aabb(n: Node3D) -> AABB:
	var res: AABB = AABB()
	var first: bool = true
	for m in n.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = m
		var b: AABB = mi.global_transform * mi.get_aabb()
		res = b if first else res.merge(b)
		first = false
	return res
