extends Node3D
## Gros plans des articulations (épaules, aisselles, coudes, genoux) dans les poses extrêmes.
## Arguments : DOSSIER MODELE VARIANTES(ex 0,9,30) [magenta]
## « magenta » : le corps est rendu en magenta pur (sans lumière) ; tout magenta visible sous un vêtement = peau qui traverse.
var out: String = "/tmp/shots_art"
var cam: Camera3D
var model: String = "soldat_complet_v9"
var variants: Array = [0]
var magenta: bool = false
var noms_fardc: Array = []
var seulement: Array = []
const STATES_ARMES: Array = [["debout_marche", 0.0], ["debout_marche", 0.5], ["debout_course", 0.25], ["debout_course", 0.75],
	["debout_saut", 0.3], ["debout_saut", 0.5], ["couche_arme", 0.0], ["couche_rampe", 0.0], ["couche_rampe", 0.25], ["couche_rampe", 0.5], ["couche_rampe", 0.75]]
var states_list: Array = []
const PNJ27: Array[String] = ["Courir", "Courir_2", "Marche_peur", "Marche_triste", "Marche_prudente", "Boiter", "Blesse_ventre",
	"Fuir_bagage", "Ramper", "Pleurer_debout", "Pleurer_2", "Peur", "Panique", "Triste", "Parler", "Parler_agite", "Dispute",
	"Faire_signe", "Appeler", "Se_baisser", "Se_cacher", "Assis_sol", "Consoler_genou", "Chute_face", "Se_relever",
	"Pleurer_genoux", "Pleurer_sol"]
const STATES_PNJ: Array = [["Panique", 0.3], ["Peur", 0.4], ["Courir", 0.3], ["Fuir_bagage", 0.5], ["Se_cacher", 0.5], ["Se_baisser", 0.9],
	["Parler_agite", 0.4], ["Dispute", 0.5], ["Pleurer_debout", 0.5], ["Pleurer_genoux", 0.5], ["Pleurer_sol", 0.5], ["Assis_sol", 0.5],
	["Ramper", 0.3], ["Chute_face", 0.9], ["Blesse_ventre", 0.4], ["Faire_signe", 0.4], ["couche_rampe", 0.25], ["couche_rampe", 0.75]]
const STATES: Array = [["debout_arme", 0.0], ["debout_tir", 0.0], ["debout_changer_arme", 0.5], ["debout_machette", 0.5],
	["accroupi_arme", 0.0], ["accroupi_tir", 0.0], ["accroupi_marche", 0.3], ["accroupi_marche", 0.8], ["accroupi_changer_arme", 0.5], ["accroupi_machette", 0.5],
	["Run", 0.25], ["Run", 0.75], ["Jump", 0.4], ["ProneIdle", 0.0], ["ProneCrawl", 0.25], ["ProneCrawl", 0.75], ["ProneFire", 0.3],
	["StandToProne", 0.5], ["ProneToStand", 0.5], ["CoverLow", 0.3], ["Dive", 0.6], ["Death", 0.9]]
## os, côté (+1 = gauche du soldat = +X), décalage vertical de la cible, direction caméra (repère soldat : +Z = devant)
const JOINTS: Array = [["RightUpperArm", "epaule_d", Vector3(-1, 0.3, 0.6), 0.0], ["LeftUpperArm", "epaule_g", Vector3(1, 0.3, 0.6), 0.0],
	["RightUpperArm", "aisselle_d", Vector3(-0.9, -0.6, 0.5), -0.07], ["LeftUpperArm", "aisselle_g", Vector3(0.9, -0.6, 0.5), -0.07],
	["RightLowerArm", "coude_d", Vector3(-1, 0.2, -0.4), 0.0], ["LeftLowerArm", "coude_g", Vector3(1, 0.2, -0.4), 0.0],
	["RightLowerLeg", "genou_d", Vector3(-0.6, 0.2, 1), 0.0], ["LeftLowerLeg", "genou_g", Vector3(0.6, 0.2, 1), 0.0],
	["Hips", "bassin_dos", Vector3(0, 0.3, -1), 0.0],
	["Hips", "corps", Vector3(-0.9, 0.35, 0.9), 0.15], ["Hips", "corps_cote", Vector3(-1, 0.15, 0.0), 0.1],
	["RightHand", "main_d", Vector3(-0.6, 0.4, 0.8), 0.0], ["LeftHand", "main_g", Vector3(0.6, 0.4, 0.8), 0.0]]

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	if a.size() > 0: out = a[0]
	if a.size() > 1: model = a[1]
	if a.size() > 2 and a[2] == "fardc":
		noms_fardc = SoldatFardc.noms()
		variants = range(noms_fardc.size())
	elif a.size() > 2:
		variants = []
		for x in a[2].split(","): variants.append(int(x))
	magenta = a.size() > 3 and a[3] == "magenta"
	states_list = STATES_ARMES if (a.size() > 4 and a[4] == "armes") else (STATES_PNJ if (a.size() > 4 and a[4] == "pnj") else STATES)
	if a.size() > 4 and (a[4] == "pnj27" or a[4] == "tout"):
		states_list = (STATES + STATES_ARMES) if a[4] == "tout" else []
		for n in PNJ27:
			states_list.append([n, 0.3])
			states_list.append([n, 0.75])
		states_list.append(["couche_rampe", 0.25])
		states_list.append(["couche_rampe", 0.75])
	DirAccess.make_dir_recursive_absolute(out)
	var env: WorldEnvironment = WorldEnvironment.new()
	var e: Environment = Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.62, 0.68, 0.74)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.75, 0.75, 0.8)
	e.ambient_light_energy = 0.45
	env.environment = e
	add_child(env)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 30, 0)
	add_child(sun)
	var sb: StaticBody3D = StaticBody3D.new()
	var cs: CollisionShape3D = CollisionShape3D.new()
	cs.shape = WorldBoundaryShape3D.new()
	sb.add_child(cs)
	add_child(sb)
	var fl: MeshInstance3D = MeshInstance3D.new()
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(200, 200)
	fl.mesh = pm
	add_child(fl)
	cam = Camera3D.new()
	cam.fov = 40
	cam.near = 0.02
	add_child(cam)
	_run.call_deferred()

func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, name])

func _run() -> void:
	for v in variants:
		var s: Soldat = Soldat.new()
		s.model_path = "res://ASSETS/models/characters/soldat/%s.glb" % model
		s.variant = v
		if not noms_fardc.is_empty():
			s.fardc = noms_fardc[v]
		add_child(s)
		await get_tree().create_timer(0.3).timeout
		var sk: Skeleton3D = s.model.find_children("*", "Skeleton3D", true, false)[0]
		if magenta:
			var mm: ShaderMaterial = ShaderMaterial.new()
			var sh: Shader = Shader.new()
			sh.code = "shader_type spatial;\nrender_mode unshaded;\nuniform sampler2D m : filter_nearest;\nvoid fragment(){ ALBEDO = texture(m, UV).r > 0.5 ? vec3(1.0, 0.0, 1.0) : vec3(0.12, 0.1, 0.09); }"
			mm.shader = sh
			mm.set_shader_parameter("m", load("res://outils/masque_couvert.png"))
			for mi in s.model.find_children("Humain*", "MeshInstance3D", true, false):
				(mi as MeshInstance3D).set_surface_override_material(0, mm)
		var ap: AnimationPlayer = s.model.find_children("*", "AnimationPlayer", true, false)[0]
		for st in states_list:
			if not ap.has_animation(st[0]):
				print("absente ", st[0])
				continue
			s.animator.tree.active = false
			s.animator.set_process(false)
			ap.play(st[0])
			ap.seek(ap.get_animation(st[0]).length * st[1], true)
			ap.pause()
			if s.animator.weapon != null:
				s.animator.weapon.visible = not s.animator.pnj_anims.has(st[0])
			s.position = Vector3.ZERO
			s.velocity = Vector3.ZERO
			s.set_physics_process(false)
			await get_tree().process_frame
			await get_tree().process_frame
			var M: Transform3D = sk.global_transform
			for jt in JOINTS:
				if OS.has_environment("ARTICULATIONS") and not (OS.get_environment("ARTICULATIONS").split(",") as Array).has(jt[1]):
					continue
				var b: int = sk.find_bone(jt[0])
				var bt: Transform3D = M * sk.get_bone_global_pose(b)
				var tgt: Vector3 = bt.origin + Vector3(0, jt[3], 0)
				var dir: Vector3 = (M.basis * (jt[2] as Vector3)).normalized()
				cam.position = tgt + dir * (2.4 if String(jt[1]).begins_with("corps") else 0.85)
				cam.look_at(tgt)
				var pre: String = ("f_" + String(noms_fardc[v])) if not noms_fardc.is_empty() else "v%02d" % v
				await _shot("%s_%s_%02d_%s" % [pre, st[0], int(st[1] * 100), jt[1]])
		s.queue_free()
		await get_tree().process_frame
	print("FIN OK")
	get_tree().quit()
