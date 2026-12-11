extends Node3D
## Rendu de contrôle : N soldats habillés différemment.  godot --path . res://outils/galerie_variantes.tscn -- DOSSIER
var out: String = "/tmp/shots_var"
var soldiers: Array = []
var cam: Camera3D
var pnj40: bool = false

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	if a.size() > 0:
		out = a[0]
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
	sun.light_energy = 1.0
	sun.shadow_enabled = true
	add_child(sun)
	var fl: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(40, 40)
	fl.mesh = pm
	var fm: StandardMaterial3D = StandardMaterial3D.new()
	fm.albedo_color = Color(0.45, 0.38, 0.28)
	fl.material_override = fm
	add_child(fl)
	var sb: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	cs.shape = WorldBoundaryShape3D.new()
	sb.add_child(cs)
	add_child(sb)
	cam = Camera3D.new()
	cam.fov = 40
	add_child(cam)
	var qual: bool = a.size() > 1 and a[1] == "qualites"
	var models: Array = ["soldat_complet_v9", "soldat_pc_leger_v9", "soldat_android_normal_v9", "soldat_android_leger_v9"]
	var q40: bool = a.size() > 1 and (a[1] == "quarante" or a[1] == "pnj40")
	pnj40 = a.size() > 1 and a[1] == "pnj40"
	var n: int = 4 if qual else (40 if q40 else 8)
	for i in n:
		var s: Soldat = Soldat.new()
		s.model_path = "res://ASSETS/models/characters/soldat/%s.glb" % (models[i] if qual else "soldat_complet_v9")
		s.variant = 2 if qual else i
		s.position = Vector3((i - (n - 1) * 0.5) * (1.3 if n == 4 else 1.0), 0.0, 0.0)
		if q40:
			s.model_path = "res://ASSETS/models/characters/soldat/soldat_pc_leger_v9.glb"
			s.variant = i + 1
			s.position = Vector3(((i % 10) - 4.5) * 0.95 + (0.45 if (i / 10) % 2 == 1 else 0.0), 0.0, -float(i / 10) * 1.6)
		add_child(s)
		s.rotation.y = PI
		soldiers.append(s)
		if OS.has_environment("SANS_CORPS"):
			for mi in s.model.find_children("Humain*", "MeshInstance3D", true, false):
				mi.visible = false
	_run.call_deferred()

func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, name])
	print("SHOT ", name)

func _run() -> void:
	var kk: int = 0
	for s in soldiers:
		if pnj40 and not s.animator.pnj_anims.is_empty():
			s.animator.go(s.animator.pnj_anims[kk % s.animator.pnj_anims.size()])
		else:
			s.animator.go("debout_arme" if s.animator.has_hand_anims else "Move")
		kk += 1
	await get_tree().create_timer(1.5).timeout
	cam.position = Vector3(0, 1.3, 7.8)
	cam.look_at(Vector3(0, 0.95, 0))
	await _shot("rang_face")
	if soldiers.size() == 40:
		cam.fov = 38
		cam.position = Vector3(0, 3.2, 9.5)
		cam.look_at(Vector3(0, 0.6, -2.4))
		await _shot("pnj_40" if pnj40 else "quarante_soldats")
		print("FIN OK")
		get_tree().quit()
		return
	if soldiers.size() == 4:
		cam.position = Vector3(0, 1.4, 4.2)
		cam.look_at(Vector3(0, 1.0, 0))
		await _shot("qualites_face")
		cam.position = Vector3(0, 1.5, -4.2)
		cam.look_at(Vector3(0, 1.0, 0))
		await _shot("qualites_dos")
		print("FIN OK")
		get_tree().quit()
		return
	for i in [0, 1, 2, 3, 4, 5, 6, 7]:
		var sk: Skeleton3D = soldiers[i].model.find_children("*", "Skeleton3D", true, false)[0]
		var hb: int = sk.find_bone("Head")
		var ht: Transform3D = sk.global_transform * sk.get_bone_global_pose(hb)
		var hp: Vector3 = ht.origin + ht.basis.y.normalized() * 0.09
		var fw: Vector3 = ht.basis.z.normalized()
		cam.fov = 30
		cam.position = hp + fw * 0.75 + Vector3(0, 0.03, 0)
		cam.look_at(hp)
		await _shot("visage_%d" % i)
		cam.position = hp + (fw * 0.6 + ht.basis.x.normalized() * -0.45)
		cam.look_at(hp)
		await _shot("profil_%d" % i)
		cam.fov = 40
	cam.position = soldiers[2].global_position + Vector3(0.6, 0.35, 1.2)
	cam.look_at(soldiers[2].global_position + Vector3(0, 0.1, 0))
	await _shot("rangers")
	cam.position = Vector3(4, 1.6, -5)
	cam.look_at(Vector3(0, 1.0, 0))
	await _shot("rang_dos")
	for k in soldiers.size():
		soldiers[k].animator.go(["accroupi_arme", "debout_tir", "accroupi_tir", "debout_arme"][k % 4])
	await get_tree().create_timer(1.5).timeout
	cam.position = Vector3(-3, 1.4, 6)
	cam.look_at(Vector3(0, 0.8, 0))
	await _shot("rang_actions")
	print("FIN OK")
	get_tree().quit()
