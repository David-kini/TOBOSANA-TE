extends Node3D
## Captures réelles dans Godot du système d'animation du soldat.
## Lancer (pas en --headless) : godot --path . --fixed-fps 30 res://TESTS/soldat_anim_render.tscn -- --out=REPORTS/screens/soldat [--seq]
## Sans --seq : une capture par état (planche). Avec --seq : une séquence d'images (enchaînement des transitions) pour faire un GIF.

var out_dir: String = "res://REPORTS/screens/soldat"
var seq: bool = false
var soldat: Soldat
var cam: Camera3D
var frame_i: int = 0
var errors: Array[String] = []
var log_lines: Array[String] = []

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out_dir = a.substr(6)
		if a == "--seq": seq = true
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out_dir) if out_dir.begins_with("res://") else out_dir)
	_scene()
	soldat = Soldat.new()
	add_child(soldat)
	await get_tree().physics_frame
	if not ("--only-machette" in OS.get_cmdline_user_args()):
		await _run()
	if not seq:
		await _run_weapons()
	_write_log()
	get_tree().quit()

func _scene() -> void:
	var env: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.70, 0.74, 0.78)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.75, 0.78)
	e.ambient_light_energy = 0.6
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e
	add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.light_energy = 1.6
	sun.shadow_enabled = true
	add_child(sun)
	var ground: StaticBody3D = StaticBody3D.new()
	var mi: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(40, 40)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_color = Color(0.30, 0.27, 0.21)
	pm.material = mat
	mi.mesh = pm
	ground.add_child(mi)
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(40, 1, 40)
	cs.shape = bs
	cs.position.y = -0.5
	ground.add_child(cs)
	add_child(ground)
	cam = Camera3D.new()
	cam.fov = 40.0
	add_child(cam)

func _frame_cam() -> void:
	var p: Vector3 = soldat.global_position
	cam.global_position = p + Vector3(-2.4, 1.45, -3.3)
	cam.look_at(p + Vector3(0, 0.85, 0))

func _wait(sec: float, capture_every: int = 0) -> void:
	var n: int = int(round(sec * 30.0))
	for i in n:
		await get_tree().process_frame
		_frame_cam()
		if capture_every > 0 and i % capture_every == 0:
			await _shot("seq_%04d" % frame_i)
			frame_i += 1

func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	var p: String = out_dir.path_join(name + ".png")
	var err: Error = img.save_png(p)
	if err != OK:
		errors.append("capture %s : erreur %d" % [p, err])

func _go(state: String, speed: float = 0.0) -> void:
	soldat.move_dir = Vector3(0, 0, -speed) if speed > 0.0 else Vector3.ZERO
	soldat.animator.go(state)
	log_lines.append("%.2fs -> %s (vitesse %.2f)" % [Time.get_ticks_msec() / 1000.0, state, speed])

func _check(state: String) -> void:
	var c: String = soldat.animator.current()
	if c != state:
		errors.append("état attendu %s, obtenu %s" % [state, c])

func _run() -> void:
	var ce: int = 2 if seq else 0
	var plan: Array = [
		["Move", 0.0, 1.5, "01_Idle"], ["Move", 1.24, 1.6, "02_Walk"], ["Move", 3.45, 1.4, "03_Run"], ["Move", 0.0, 0.8, ""],
		["Crouch", 0.0, 1.2, "04_CrouchIdle"], ["Crouch", 0.66, 1.6, "05_CrouchWalk"], ["Hide", 0.0, 1.6, "06_Hide"],
		["Move", 0.0, 0.8, ""], ["WeaponRest", 0.0, 1.6, "07_WeaponRest"], ["CinematicAim", 0.0, 1.0, "08_CinematicAim"],
		["CinematicFire", 0.0, 0.1, "09_CinematicFire"], ["CinematicAim", 0.0, 0.6, ""], ["HitReaction", 0.0, 0.25, "10_HitReaction"],
		["Move", 0.0, 0.8, ""], ["TurnLeft", 0.0, 0.45, "11_TurnLeft"], ["Move", 0.0, 0.6, ""], ["TurnRight", 0.0, 0.45, "12_TurnRight"],
		["Move", 0.0, 0.6, ""], ["Vault", 0.0, 2.2, "13_Vault"], ["Move", 0.0, 2.2, ""], ["Fall", 0.0, 1.8, "14_Fall"],
		["GetUp", 0.0, 1.0, "15_GetUp"], ["Move", 0.0, 1.2, ""], ["Sleep", 0.0, 1.6, "16_Sleep"], ["Move", 0.0, 1.0, "17_Retour_Idle"],
		["CoverStand", 0.0, 1.4, "22_CoverStand"], ["CoverPeek", 0.0, 1.5, "23_CoverPeek"], ["CoverPeek", 0.0, 1.4, ""], ["CoverStand", 0.0, 1.0, ""],
		["CoverLow", 0.0, 1.6, "24_CoverLow"], ["Move", 0.0, 0.8, ""],
		["Dive", 0.0, 1.6, "18_Dive"], ["Dive", 0.0, 1.4, "27_ProneIdle"], ["ProneFire", 0.0, 0.6, "19_ProneFire"], ["ProneCrawl", 0.0, 1.5, "20_ProneCrawl"],
		["Move", 0.0, 0.9, "25_ProneToStand"], ["Move", 0.0, 1.2, ""], ["ProneCrawl", 0.0, 0.7, "26_StandToProne"], ["ProneCrawl", 0.0, 1.5, ""],
		["Move", 0.0, 2.2, ""], ["Death", 0.0, 4.6, "21_Death"],
	]
	var prev: String = ""
	for si in plan.size():
		var step: Array = plan[si]
		var last_of_state: bool = si == plan.size() - 1 or plan[si + 1][0] != step[0]
		if step[0] != prev:
			_go(step[0], step[1])
		prev = step[0]
		await _wait(step[2], ce)
		if step[3] != "" and not seq:
			await _shot(step[3])
		if last_of_state and step[0] in ["Move", "Crouch", "Hide", "Sleep", "WeaponRest", "CinematicAim", "ProneCrawl", "ProneIdle", "Death", "CoverStand", "CoverLow"]:
			_check(step[0])

## Changement d'arme : chaque arme est photographiée au repos, en visée, en course et accroupie.
func _run_weapons() -> void:
	_go("Move", 0.0)
	await _wait(0.6)
	for id in (["machette"] if "--only-machette" in OS.get_cmdline_user_args() else CharacterAnimator.WEAPON_ORDER):
		if not soldat.animator.set_weapon(id):
			errors.append("arme introuvable : " + id)
			continue
		log_lines.append("arme -> " + id)
		for st in [["Move", 0.0, "idle"], ["CinematicAim", 0.0, "vise"], ["Move", 3.45, "course"], ["Crouch", 0.0, "accroupi"], ["ProneIdle", 0.0, "couche"]]:
			_go(st[0], st[1])
			await _wait(1.3 if st[0] != "ProneIdle" else 2.2)
			await _shot("arme_%s_%s" % [id, st[2]])
		_go("Move", 0.0)
		await _wait(2.0)
		soldat.global_position = Vector3(0, 0.05, 0)
	soldat.animator.set_weapon("fusil_generique")

func _write_log() -> void:
	var f: FileAccess = FileAccess.open(out_dir.path_join("journal.txt"), FileAccess.WRITE)
	for l in log_lines:
		f.store_line(l)
	f.store_line("ERREURS: %d" % errors.size())
	for e in errors:
		f.store_line("  " + e)
	f.close()
	print("ERREURS: ", errors.size())
	for e in errors:
		print("  ", e)
