extends Node3D
## Contrôle visuel héros original / copie mains ZBuilder : godot --path . res://outils/controle_mains.tscn -- DOSSIER
var out := "/tmp/ctrl"
var cam: Camera3D
const MODELES := {"orig": "res://models/heros_complet_peau_corrigee.glb", "copie": "res://models/heros_mains_zbuilder.glb"}
const CAS := [["stand_ready", 0.4, "ak_detaille"], ["stand_fire", 0.1, "ak_detaille"], ["crouch_ready", 0.4, "ak_detaille"], ["stand_machete", 0.4, "machette"], ["idle", 1.0, "ak_detaille"]]

func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: out = a[0]
	DirAccess.make_dir_recursive_absolute(out)
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color(0.55, 0.58, 0.6)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.6, 0.6, 0.6); env.environment.ambient_light_energy = 0.6
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-45, 30, 0); sun.light_energy = 1.3; sun.shadow_enabled = true; add_child(sun)
	var sol := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(6, 6); sol.mesh = pm; add_child(sol)
	cam = Camera3D.new(); cam.fov = 35; add_child(cam); cam.make_current()
	_run.call_deferred()

func _shot(n: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, n])

func _bone(s: SoldierVisual, n: String) -> Vector3:
	return s.skeleton.global_transform * s.skeleton.get_bone_global_pose(s.skeleton.find_bone(n)).origin

func _vise(p: Vector3, t: Vector3) -> void:
	cam.position = p; cam.look_at(t)

func _run() -> void:
	for k in MODELES:
		var s := SoldierVisual.new(); add_child(s)
		s.setup(load(MODELES[k]))
		for c in CAS:
			s.set_weapon(c[2]); s.current = ""; s.play(c[0], 0.0, 1.0)
			s.anim.seek(c[1], true); s.anim.speed_scale = 0.0
			for i in 4: await get_tree().process_frame
			var n: String = "%s_%s" % [k, c[0]]
			var h := _bone(s, "Head").y
			var mid := Vector3(0, h * 0.55, 0)
			# Godot : le personnage regarde -Z
			_vise(Vector3(0, h * 0.6, -4.2), mid); await _shot(n + "_face")
			_vise(Vector3(4.2, h * 0.6, 0), mid); await _shot(n + "_profil")
			_vise(Vector3(0, h * 0.6, 4.2), mid); await _shot(n + "_dos")
			for S in ["Right", "Left"]:
				var hc := (_bone(s, S + "Hand") + _bone(s, S + "HandMiddle1")) * 0.5
				_vise(hc + Vector3(0.0, 0.12, -0.32), hc); await _shot(n + "_main" + S + "_a")
				_vise(hc + Vector3(0.32 if S == "Left" else -0.32, 0.05, 0.0), hc); await _shot(n + "_main" + S + "_b")
			print("SHOT ", n, " tete ", snappedf(h, 0.01), " pieds ", snappedf(min(_bone(s, "LeftToeBase").y, _bone(s, "RightToeBase").y), 0.001))
		s.queue_free()
		await get_tree().process_frame
	print("FIN OK")
	get_tree().quit()
