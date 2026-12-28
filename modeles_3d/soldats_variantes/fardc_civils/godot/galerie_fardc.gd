extends Node3D
## Captures : compagnons FARDC de Patrick à côté de soldats M23.  -- DOSSIER [modele]
var out: String = "/tmp/shots_fardc"
var cam: Camera3D
var fardc: Array = []
var m23: Array = []

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	if a.size() > 0: out = a[0]
	var modele: String = a[1] if a.size() > 1 else "soldat_complet_v9"
	DirAccess.make_dir_recursive_absolute(out)
	var env: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.68, 0.74)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.75, 0.8)
	e.ambient_light_energy = 0.35
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e
	add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 30, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var fl: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(40, 40)
	fl.mesh = pm
	fl.material_override = StandardMaterial3D.new()
	(fl.material_override as StandardMaterial3D).albedo_color = Color(0.45, 0.38, 0.28)
	add_child(fl)
	var sb: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	cs.shape = WorldBoundaryShape3D.new()
	sb.add_child(cs)
	add_child(sb)
	cam = Camera3D.new()
	cam.fov = 40
	add_child(cam)
	var camp: String = a[2] if a.size() > 2 else "FARDC"
	var noms: Array = SoldatFardc.noms("CIVIL") + SoldatFardc.noms("FARDC")
	for i in noms.size():
		var s: Soldat = Soldat.new()
		s.model_path = "res://ASSETS/models/characters/soldat/%s.glb" % modele
		s.fardc = noms[i]
		s.position = Vector3(-9.6 + i * 1.0 + (0.8 if i >= 6 else 0.0), 0.0, 0.0)
		s.set_meta("camp", SoldatFardc.PROFILS[noms[i]].get("camp", "FARDC"))
		s.set_meta("montrer", camp == "TOUS" or s.get_meta("camp") == camp)
		add_child(s)
		s.rotation.y = PI
		fardc.append(s)
	var vs: Array = [3, 7, 12, 18, 25]
	for i in vs.size():
		var s: Soldat = Soldat.new()
		s.model_path = "res://ASSETS/models/characters/soldat/%s.glb" % modele
		s.variant = vs[i]
		s.position = Vector3(4.0 + i * 1.0, 0.0, 0.0)
		add_child(s)
		s.rotation.y = PI
		m23.append(s)
	_run.call_deferred()

func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, name])
	print("SHOT ", name)

func _run() -> void:
	for s in fardc + m23:
		s.animator.go("debout_arme" if s.animator.has_hand_anims else "Move")
	await get_tree().create_timer(1.2).timeout
	cam.position = Vector3(-1.7, 1.5, 17.0)
	cam.look_at(Vector3(-1.7, 0.95, 0))
	await _shot("00_civils_fardc_m23")
	cam.position = Vector3(0.6, 1.4, 10.5)
	cam.look_at(Vector3(0.6, 0.95, 0))
	await _shot("00b_fardc_gauche_m23_droite")
	cam.position = Vector3(-6.4, 1.4, 8.0)
	cam.look_at(Vector3(-6.4, 0.95, 0))
	await _shot("00c_civils_2012")
	cam.position = Vector3(-1.7, 1.5, -17.0)
	cam.look_at(Vector3(-1.7, 0.95, 0))
	await _shot("01_dos")
	var k: int = 1
	for s in fardc:
		if not s.get_meta("montrer"):
			continue
		k += 1
		var p: Vector3 = s.global_position
		cam.position = p + Vector3(0.0, 1.45, 2.3)
		cam.look_at(p + Vector3(0, 1.0, 0))
		await _shot("%02d_%s_face" % [k, s.fardc])
		cam.position = p + Vector3(0.55, 1.65, 0.75)
		cam.look_at(p + Vector3(0, 1.45, 0))
		await _shot("%02d_%s_buste" % [k, s.fardc])
		cam.position = p + Vector3(1.4, 1.5, -1.6)
		cam.look_at(p + Vector3(0, 1.1, 0))
		await _shot("%02d_%s_dos" % [k, s.fardc])
		cam.position = p + Vector3(0.15, 1.62, 0.75)
		cam.look_at(p + Vector3(0, 1.58, 0))
		await _shot("%02d_%s_visage" % [k, s.fardc])
	get_tree().quit()
