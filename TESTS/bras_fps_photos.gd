extends Node3D
## Vue à la 1re personne avec le vrai corps de Patrick : décor minimal, quelques poses.
## godot --path . res://TESTS/bras_fps_photos.tscn --resolution 1600x720 -- --photos=DOSSIER [--decalage=x,y,z]

var dossier: String = "user://photos_bras"

func _ready() -> void:
	var dec: String = ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--photos="):
			dossier = a.substr(9)
		elif a.begins_with("--decalage="):
			dec = a.substr(11)
	DirAccess.make_dir_recursive_absolute(dossier)
	var env: WorldEnvironment = WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_SKY
	env.environment.sky = Sky.new()
	env.environment.sky.sky_material = ProceduralSkyMaterial.new()
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	add_child(env)
	var sol: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(200, 200)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = Color(0.55, 0.3, 0.18)
	pm.material = mat
	sol.mesh = pm
	add_child(sol)
	var corps: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	cs.shape = WorldBoundaryShape3D.new()
	corps.add_child(cs)
	add_child(corps)
	var soleil: DirectionalLight3D = DirectionalLight3D.new()
	soleil.rotation_degrees = Vector3(-40, 30, 0)
	soleil.shadow_enabled = true
	add_child(soleil)
	var j: Joueur = Joueur.new()
	add_child(j)
	await get_tree().process_frame
	await get_tree().process_frame
	if dec != "" and j.bras_fps != null:
		var v: PackedStringArray = dec.split(",")
		j.bras_fps.position = Vector3(float(v[0]), float(v[1]), float(v[2]))
	await attendre(1.0)
	var sk: Skeleton3D = j.bras_fps.find_children("*", "Skeleton3D", true, false)[0]
	for i in sk.get_bone_count():
		var nm: String = sk.get_bone_name(i)
		if nm.containsn("head") or nm.containsn("hand") or nm.containsn("neck") or nm.containsn("shoulder") or nm.containsn("forearm") or nm.containsn("lowerarm"):
			var g: Vector3 = j.cam.global_transform.affine_inverse() * (sk.global_transform * sk.get_bone_global_pose(i).origin)
			print("OS ", nm, " ", g)
	print("BOUCHE ", j.cam.global_transform.affine_inverse() * j.bras_fps.bouche(), " anim ", j.bras_fps.animator.current())
	await photo("1_ak")
	j.pitch = -0.35
	j.cam.rotation.x = j.pitch
	await attendre(0.5)
	await photo("2_ak_bas")
	j.pitch = 0.0
	j.cam.rotation.x = 0.0
	j.vise = true
	await attendre(0.8)
	await photo("3_ak_vise")
	j.vise = false
	j.choisir_arme("machette")
	await attendre(0.8)
	await photo("4_machette")
	if OS.get_cmdline_user_args().has("--debug-corps"):
		var b: Node3D = j.bras_fps
		j.set_physics_process(false)
		b.reparent(self)
		b.global_transform = Transform3D(Basis(Vector3.UP, PI * 0.8), j.cam.global_position + Vector3(0.0, -1.6, -2.2))
		await attendre(0.5)
		await photo("5_corps_machette")
	get_tree().quit(0)

func attendre(s: float) -> void:
	await get_tree().create_timer(s).timeout

func photo(nom: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dossier.path_join(nom + ".png"))
	print("photo ", nom)
